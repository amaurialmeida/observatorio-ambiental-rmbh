"""Geoprocessamento do painel de Gestão de Riscos (sem Streamlit, para poder testar).

1. DBSCAN: agrupa focos de calor próximos (implementado aqui, sem dependência nova; milhares de pontos são triviais).
2. Exposição de trajeto: percorre uma rota em passos de ~100 m e atribui a cada passo um peso de 0 a 1 a partir de camadas:
   - clima do município (aviso do INMET e chuva prevista);
   - áreas sujeitas a alagamento ou deslizamento enviadas pelo usuário (GeoJSON validado por ele): sozinhas pesam pouco e
     passam a pesar muito quando há chuva ou aviso no município;
   - agrupamentos de focos de calor.
   O índice (0–100) é a média ponderada ao longo da rota. É uma ESTIMATIVA DE EXPOSIÇÃO GEOGRÁFICA para comparar alternativas,
   não uma previsão nem uma garantia de segurança. Os pesos são provisórios, em validação com a Defesa Civil.
"""
import json
import math
import re
from datetime import timedelta

import numpy as np
from shapely.geometry import LineString, MultiPoint, Point, shape
from shapely.prepared import prep

LAT0 = -19.9
KX = 111_320 * math.cos(math.radians(LAT0))   # metros por grau de longitude
KY = 110_574                                  # metros por grau de latitude
PASSO_M = 100
BBOX = (-45.6, -21.3, -42.5, -18.5)           # oeste, sul, leste, norte (RMBH + Colar com folga)
MAX_BYTES_GEOJSON = 5 * 1024 * 1024
MAX_FEICOES = 5000

PESO_AVISO = {1: 1 / 3, 2: 2 / 3, 3: 1.0}
PESO_AVISO_PROXIMO = 0.5                      # aviso que ainda não começou vale metade
PESO_BASE_AREA = {None: 0.4, 1: 0.4, 2: 0.6, 3: 0.8}
PESO_FOCOS = 0.6
RAIO_FOCOS_M = 1000
FAIXAS = [(0, "sem exposição estimada"), (1 / 3, "baixa"), (2 / 3, "média"), (1.01, "alta")]


def para_m(lon, lat):
    return lon * KX, lat * KY


def para_graus(x, y):
    return x / KX, y / KY


# ---------------------------------------------------------------- DBSCAN
def dbscan(xy, eps_m, min_pts):
    """Rótulos (0, 1, 2...; -1 = ruído) para pontos em metros. Vizinhança inclui o próprio ponto, como no DBSCAN clássico."""
    p = np.asarray(xy, dtype=float).reshape(-1, 2)
    n = len(p)
    if n == 0:
        return []
    d = np.sqrt(((p[:, None, :] - p[None, :, :]) ** 2).sum(axis=2))
    vizinhos = [np.flatnonzero(d[i] <= eps_m) for i in range(n)]
    nucleo = np.array([len(v) >= min_pts for v in vizinhos])
    rot = np.full(n, -1)
    atual = 0
    for i in range(n):
        if rot[i] != -1 or not nucleo[i]:
            continue
        rot[i] = atual
        fila = list(vizinhos[i])
        while fila:
            j = fila.pop()
            if rot[j] == -1:
                rot[j] = atual
                if nucleo[j]:
                    fila.extend(k for k in vizinhos[j] if rot[k] == -1)
        atual += 1
    return rot.tolist()


def agrupar_focos(pontos, eps_km=3.0, min_pts=3):
    """pontos: [(lat, lon, frp)] → (agrupamentos, ruído). Agrupamento: id, n, frp_total, frp_max, centro, casco (lon/lat), pontos."""
    if not pontos:
        return [], []
    xy = [para_m(lon, lat) for lat, lon, _ in pontos]
    rot = dbscan(xy, eps_km * 1000, min_pts)
    grupos, ruido = {}, []
    for pt, q, r in zip(pontos, xy, rot):
        (ruido.append(pt) if r == -1 else grupos.setdefault(r, []).append((pt, q)))
    saida = []
    for itens in grupos.values():
        pts = [i[0] for i in itens]
        qs = [i[1] for i in itens]
        frps = [p[2] for p in pts if p[2] is not None]
        casco = MultiPoint(qs).convex_hull.buffer(300)
        cx, cy = np.mean([q[0] for q in qs]), np.mean([q[1] for q in qs])
        saida.append({"n": len(pts), "frp_total": round(sum(frps), 1) if frps else None, "frp_max": max(frps) if frps else None,
                      "centro": (float(cy / KY), float(cx / KX)),
                      "casco": [para_graus(x, y) for x, y in casco.exterior.coords], "pontos": pts})
    saida.sort(key=lambda g: (-g["n"], -(g["frp_total"] or 0)))
    for i, g in enumerate(saida, start=1):
        g["id"] = i
    return saida, ruido


# ---------------------------------------------------------------- malhas e municípios
def indice_malhas(malhas):
    """[(nome, bounds, geometria preparada)] a partir de [{"municipio","geo"}] (GeoJSON do IBGE)."""
    from .risco import _poligonos
    saida = []
    for m in malhas or []:
        for g in _poligonos(m.get("geo")):
            saida.append((m["municipio"], g.bounds, prep(g)))
    return saida


def municipio_do_ponto(lon, lat, indice):
    pt = Point(lon, lat)
    for nome, (x0, y0, x1, y1), pg in indice:
        if x0 <= lon <= x1 and y0 <= lat <= y1 and pg.contains(pt):
            return nome
    return None


def municipios_do_agrupamento(g, indice):
    """{município: nº de focos do agrupamento dentro dele}."""
    cont = {}
    for lat, lon, _ in g["pontos"]:
        nome = municipio_do_ponto(lon, lat, indice)
        if nome:
            cont[nome] = cont.get(nome, 0) + 1
    return dict(sorted(cont.items(), key=lambda x: -x[1]))


# ---------------------------------------------------------------- clima por município
def pesos_clima(nomes, chuva, avisos, hoje, nivel_chuva):
    """{município: {"peso", "motivos", "chuva_mm", "chuva_n", "aviso_grau"}}. Fonte ausente (None) não conta como zero:
    simplesmente não contribui, e o motivo diz que faltou dado."""
    from .alertas import por_municipio
    lista = por_municipio(avisos) if avisos is not None else {}
    saida = {}
    for nome in nomes:
        peso, motivos, mm, n, grau = 0.0, [], None, None, 0
        for a in lista.get(nome, []):
            if a.get("encerrado"):
                continue
            w = PESO_AVISO.get(a["grau"], 0) * (1 if a["quando"] == "hoje" else PESO_AVISO_PROXIMO)
            if w > peso:
                peso = w
            grau = max(grau, a["grau"])
            motivos.append(f"aviso do INMET: {a['evento']} ({a['grau_nome']}, {'vigente' if a['quando'] == 'hoje' else 'próximo'})")
        c = (chuva or {}).get(nome) if chuva is not None else None
        if c:
            dias = [v for d, v, prev in c["dias"] if prev and d in (hoje, hoje + timedelta(days=1))]
            mm = max(dias) if dias else None
            if mm is not None:
                n = nivel_chuva(mm)
                if n:
                    peso = max(peso, n / 3)
                    motivos.append(f"chuva prevista até amanhã: {mm:.0f} mm/dia")
        saida[nome] = {"peso": peso, "motivos": motivos, "chuva_mm": mm, "chuva_n": n, "aviso_grau": grau}
    return saida


# ---------------------------------------------------------------- áreas enviadas pelo usuário
def ler_areas(conteudo, max_bytes=None, max_feicoes=None):
    """(áreas, avisos). áreas = [{"nome","geom","nivel"}]. Aceita GeoJSON de polígonos dentro da região; ignora o resto."""
    max_bytes = max_bytes or MAX_BYTES_GEOJSON
    max_feicoes = max_feicoes or MAX_FEICOES
    if len(conteudo) > max_bytes:
        return [], [f"Arquivo maior que {max_bytes // (1024 * 1024)} MB."]
    try:
        dados = json.loads(conteudo.decode("utf-8-sig") if isinstance(conteudo, bytes) else conteudo)
    except (ValueError, UnicodeDecodeError):
        return [], ["Não consegui ler o arquivo como GeoJSON."]
    feicoes = dados.get("features") if isinstance(dados, dict) and dados.get("type") == "FeatureCollection" else \
        [dados] if isinstance(dados, dict) and dados.get("type") == "Feature" else []
    if not feicoes:
        return [], ["O arquivo não tem feições (esperado: FeatureCollection ou Feature de polígonos)."]
    avisos, areas, fora, invalidas = [], [], 0, 0
    if len(feicoes) > max_feicoes:
        avisos.append(f"Só as primeiras {max_feicoes} feições foram lidas.")
    for f in feicoes[:max_feicoes]:
        try:
            g = shape(f["geometry"])
            if g.geom_type not in ("Polygon", "MultiPolygon") or g.is_empty:
                raise ValueError
            if not g.is_valid:
                g = g.buffer(0)
        except Exception:
            invalidas += 1
            continue
        x0, y0, x1, y1 = g.bounds
        if x0 < BBOX[0] or y0 < BBOX[1] or x1 > BBOX[2] or y1 > BBOX[3]:
            fora += 1
            continue
        props = f.get("properties") or {}
        try:
            nivel = int(props.get("nivel")) if props.get("nivel") is not None else None
            nivel = nivel if nivel in (1, 2, 3) else None
        except (TypeError, ValueError):
            nivel = None
        nome = re.sub(r"[<>]", "", str(props.get("nome") or props.get("name") or "área sem nome"))[:60]
        areas.append({"nome": nome, "geom": g, "nivel": nivel})
    if invalidas:
        avisos.append(f"{invalidas} feição(ões) ignorada(s): não são polígonos válidos.")
    if fora:
        avisos.append(f"{fora} feição(ões) ignorada(s): fora da região da RMBH.")
    return areas, avisos


def perto_da_rota(areas, rotas_coords, margem_graus=0.02):
    """Só as áreas que chegam perto de alguma rota (acelera o cálculo quando há milhares de polígonos)."""
    xs = [c[0] for coords in rotas_coords for c in coords]
    ys = [c[1] for coords in rotas_coords for c in coords]
    if not xs:
        return []
    x0, x1, y0, y1 = min(xs) - margem_graus, max(xs) + margem_graus, min(ys) - margem_graus, max(ys) + margem_graus
    return [a for a in areas if not (a["geom"].bounds[2] < x0 or a["geom"].bounds[0] > x1 or a["geom"].bounds[3] < y0 or a["geom"].bounds[1] > y1)]


# ---------------------------------------------------------------- exposição do trajeto
def _faixa(w):
    return next(rot for lim, rot in FAIXAS if w < lim) if w > 0 else FAIXAS[0][1]


def amostrar(coords, passo_m=PASSO_M):
    """Pontos (lon, lat) a cada passo_m ao longo da rota, mais o último. Devolve (pontos, comprimento_m)."""
    if len(coords) < 2:
        return list(coords), 0.0
    linha = LineString([para_m(lon, lat) for lon, lat in coords])
    comp = linha.length
    n = max(int(comp // passo_m), 1)
    pts = [linha.interpolate(min(i * comp / n, comp)) for i in range(n + 1)]
    return [para_graus(p.x, p.y) for p in pts], comp


def exposicao(coords, indice, clima, areas=None, agrupamentos=None, passo_m=PASSO_M):
    """Estima a exposição de UMA rota. Devolve dict com índice 0–100, km por faixa, por município, trechos coloridos e motivos."""
    pts, comp = amostrar(coords, passo_m)
    if comp <= 0:
        return {"distancia_km": 0.0, "indice": 0.0, "km_exposto": 0.0, "km_alto": 0.0, "por_municipio": [], "trechos": [], "camadas_km": {}, "motivos": []}
    seg = comp / max(len(pts) - 1, 1)
    areas_p = [(a, prep(a["geom"])) for a in (areas or [])]
    focos_p = [(g, prep(poligono_m(g["casco"]).buffer(RAIO_FOCOS_M))) for g in (agrupamentos or [])]
    pesos, camadas_km, por_mun, motivos = [], {"clima": 0.0, "áreas": 0.0, "focos": 0.0}, {}, set()
    for lon, lat in pts:
        mun = municipio_do_ponto(lon, lat, indice)
        c = clima.get(mun, {"peso": 0.0, "motivos": []}) if mun else {"peso": 0.0, "motivos": []}
        w_clima = c["peso"]
        w, origem = w_clima, "clima"
        if w_clima > 0:
            motivos.update(f"{mun}: {m}" for m in c["motivos"])
        x, y = para_m(lon, lat)
        ponto_g = Point(lon, lat)
        for a, pa in areas_p:
            if pa.contains(ponto_g):
                base = PESO_BASE_AREA[a["nivel"]]
                wa = base + (1 - base) * w_clima
                if wa > w:
                    w, origem = wa, "áreas"
                motivos.add(f"dentro da área “{a['nome']}”" + (" com chuva ou aviso no município" if w_clima > 0 else " (sem chuva ou aviso agora)"))
        for g, pg in focos_p:
            if pg.contains(Point(x, y)) and PESO_FOCOS > w:
                w, origem = PESO_FOCOS, "focos"
                motivos.add(f"perto do agrupamento de focos de calor nº {g['id']}")
        pesos.append(w)
        if w > 0:
            camadas_km[origem] += seg / 1000
        k = por_mun.setdefault(mun or "fora das malhas", {"km": 0.0, "peso": 0.0})
        k["km"] += seg / 1000
        k["peso"] = max(k["peso"], w)
    # trechos contínuos da mesma faixa, para colorir no mapa
    trechos, atual, fx = [], [pts[0]], _faixa(pesos[0])
    for i in range(1, len(pts)):
        f = _faixa(pesos[i])
        atual.append(pts[i])
        if f != fx:
            trechos.append({"coords": atual, "faixa": fx})
            atual, fx = [pts[i]], f
    trechos.append({"coords": atual, "faixa": fx})
    return {
        "distancia_km": comp / 1000, "indice": round(100 * sum(pesos) / len(pesos), 1),
        "km_exposto": round(sum(1 for w in pesos if w > 0) * seg / 1000, 2),
        "km_alto": round(sum(1 for w in pesos if w >= 2 / 3) * seg / 1000, 2),
        "por_municipio": sorted(((n, round(v["km"], 2), v["peso"]) for n, v in por_mun.items()), key=lambda x: -x[1]),
        "trechos": trechos, "camadas_km": {k: round(v, 2) for k, v in camadas_km.items()}, "motivos": sorted(motivos)}


def poligono_m(coords_lonlat):
    """Polígono em metros a partir de coordenadas (lon, lat), para poder usar buffer em metros."""
    from shapely.geometry import Polygon
    return Polygon([para_m(lon, lat) for lon, lat in coords_lonlat])


def melhor(rotas):
    """Posição da rota com menor índice de exposição (empate: a mais curta). None se não houver rotas."""
    if not rotas:
        return None
    return min(range(len(rotas)), key=lambda i: (rotas[i]["exp"]["indice"], rotas[i]["dist_m"]))
