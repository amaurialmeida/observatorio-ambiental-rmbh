#!/usr/bin/env python3
"""Converte um mapa de áreas de risco (shapefile, .zip de shapefile ou GeoJSON) para o formato do painel.

Rode no SEU computador (precisa de:  pip install pyshp pyproj shapely). Passo a passo:

1) Veja os campos e as classes do arquivo:
     python scripts/importar_areas_risco.py ARQUIVO --listar
2) Converta, dizendo qual campo traz a classe e como ela vira nível (1 baixo, 2 médio, 3 alto):
     python scripts/importar_areas_risco.py ARQUIVO --nome "Carta de suscetibilidade de Betim" --orgao "SGB/CPRM" --ano 2015 \\
        --tipo suscetibilidade --municipio Betim --campo CLASSE --mapa "Alta=3,Média=2,Baixa=1" --url https://rigeo.sgb.gov.br/handle/doc/14917
3) Suba para o GitHub o arquivo novo de data/areas_risco/ e o catalogo.json atualizado.

Sistema de coordenadas: lido do .prj ou do campo crs do GeoJSON. Se não houver, informe --crs (ex.: EPSG:31983).
O resultado é simplificado (--tolerancia-m, padrão 5 m) e reprojetado para latitude/longitude. Feição sem classe mapeada é descartada
(e contada no relatório), nunca recebe um nível por chute.
"""
import argparse
import json
import re
import sys
import tempfile
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))


def slug(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") or "areas"


def _ler_shapefile(caminho, crs_forcado):
    import shapefile
    import pyproj
    r = shapefile.Reader(str(caminho), encodingErrors="replace")
    crs = crs_forcado
    prj = Path(caminho).with_suffix(".prj")
    if not crs and prj.exists():
        try:
            crs = pyproj.CRS.from_wkt(prj.read_text(errors="ignore"))
        except Exception:
            crs = None
    feicoes = []
    for sr in r.iterShapeRecords():
        try:
            geom = sr.shape.__geo_interface__
        except Exception:
            continue
        feicoes.append({"type": "Feature", "geometry": geom, "properties": sr.record.as_dict()})
    return feicoes, crs


def _ler_geojson(caminho, crs_forcado):
    import pyproj
    dados = json.loads(Path(caminho).read_text(encoding="utf-8-sig"))
    crs = crs_forcado
    nome = ((dados.get("crs") or {}).get("properties") or {}).get("name") if isinstance(dados, dict) else None
    if not crs and nome:
        m = re.search(r"EPSG[:：]+(\d+)", nome) or re.search(r"(CRS84)", nome)
        crs = pyproj.CRS.from_epsg(4326) if (m and m.group(1) == "CRS84") else (pyproj.CRS.from_epsg(int(m.group(1))) if m else None)
    feicoes = dados["features"] if dados.get("type") == "FeatureCollection" else [dados]
    return feicoes, crs or pyproj.CRS.from_epsg(4326)


def ler_entrada(arq, crs_txt=None):
    import pyproj
    arq = Path(arq)
    crs_forcado = pyproj.CRS.from_user_input(crs_txt) if crs_txt else None
    if arq.suffix.lower() == ".zip":
        pasta = Path(tempfile.mkdtemp(prefix="areas_"))
        with zipfile.ZipFile(arq) as z:
            for info in z.infolist():
                destino = Path(info.filename).name  # ignora subpastas e caminhos suspeitos
                if destino.lower().endswith((".shp", ".dbf", ".shx", ".prj", ".cpg")):
                    (pasta / destino).write_bytes(z.read(info))
        shps = sorted(pasta.glob("*.shp"))
        if not shps:
            raise SystemExit("O .zip não tem arquivo .shp.")
        arq = shps[0]
    if arq.suffix.lower() == ".shp":
        return _ler_shapefile(arq, crs_forcado)
    if arq.suffix.lower() in (".geojson", ".json"):
        return _ler_geojson(arq, crs_forcado)
    raise SystemExit("Formato não suportado: use .shp, .zip (shapefile) ou .geojson.")


def listar(feicoes):
    campos = Counter()
    for f in feicoes:
        for k in (f.get("properties") or {}):
            campos[k] += 1
    print(f"{len(feicoes)} feições. Campos encontrados:")
    for k in campos:
        vals = Counter(str((f.get("properties") or {}).get(k)) for f in feicoes)
        amostra = ", ".join(f"{v} ({n})" for v, n in vals.most_common(6))
        print(f"  {k}: {len(vals)} valores distintos · {amostra}")


def converter(feicoes, crs, campo, mapa, campo_nome, tol_m=5.0):
    """(GeoJSON dict, estatísticas). mapa = {classe em minúsculas: nível}."""
    import pyproj
    from shapely.geometry import mapping, shape
    from shapely.ops import transform
    destino = pyproj.CRS.from_epsg(4326)
    t = None if (crs is None or crs == destino) else pyproj.Transformer.from_crs(crs, destino, always_xy=True).transform
    if crs is None:
        raise SystemExit("Não achei o sistema de coordenadas. Informe --crs (ex.: EPSG:31983).")
    saida, descartadas, sem_classe, invalidas = [], 0, 0, 0
    for f in feicoes:
        try:
            g = shape(f["geometry"])
            if g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon"):
                raise ValueError
            if not g.is_valid:
                g = g.buffer(0)
            if t:
                g = transform(t, g)
        except Exception:
            invalidas += 1
            continue
        props = f.get("properties") or {}
        nivel = None
        if campo:
            nivel = mapa.get(str(props.get(campo, "")).strip().lower())
            if nivel is None:
                sem_classe += 1
                continue
        tol_graus = tol_m / 111_000
        g = g.simplify(tol_graus, preserve_topology=True)
        if g.is_empty:
            descartadas += 1
            continue
        nome = str(props.get(campo_nome) or "área de risco")[:60] if campo_nome else "área de risco"
        gj = mapping(g)
        gj = json.loads(json.dumps(gj, default=lambda x: x), parse_float=lambda s: round(float(s), 5))
        saida.append({"type": "Feature", "geometry": gj, "properties": {"nivel": nivel, "nome": nome}})
    return {"type": "FeatureCollection", "features": saida}, {"lidas": len(feicoes), "gravadas": len(saida), "sem_classe": sem_classe, "invalidas": invalidas, "vazias": descartadas}


def principal(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivo")
    ap.add_argument("--listar", action="store_true", help="só mostra campos e classes")
    ap.add_argument("--nome"), ap.add_argument("--orgao"), ap.add_argument("--ano"), ap.add_argument("--url", default="")
    ap.add_argument("--tipo", choices=["inundação", "alagamento", "deslizamento", "suscetibilidade"])
    ap.add_argument("--municipio", action="append", help="repita para cada município coberto pelo arquivo")
    ap.add_argument("--campo", help="campo com a classe (ex.: CLASSE)")
    ap.add_argument("--mapa", help='ex.: "Alta=3,Média=2,Baixa=1"')
    ap.add_argument("--campo-nome", help="campo com o nome da área (opcional)")
    ap.add_argument("--crs"), ap.add_argument("--tolerancia-m", type=float, default=5.0)
    ap.add_argument("--saida", default=str(RAIZ / "data" / "areas_risco"))
    a = ap.parse_args(argv)
    feicoes, crs = ler_entrada(a.arquivo, a.crs)
    if a.listar:
        listar(feicoes)
        return 0
    falta = [n for n, v in (("--nome", a.nome), ("--orgao", a.orgao), ("--ano", a.ano), ("--tipo", a.tipo), ("--municipio", a.municipio)) if not v]
    if falta:
        raise SystemExit("Faltam: " + ", ".join(falta) + "  (rode antes com --listar para ver os campos)")
    mapa = {}
    if a.mapa:
        for par in a.mapa.split(","):
            k, _, v = par.partition("=")
            if v.strip() not in ("1", "2", "3"):
                raise SystemExit(f"Nível inválido em --mapa: {par!r} (use 1, 2 ou 3)")
            mapa[k.strip().lower()] = int(v)
    if a.campo and not mapa:
        raise SystemExit("Com --campo é preciso informar --mapa.")
    gj, est = converter(feicoes, crs, a.campo, mapa, a.campo_nome, a.tolerancia_m)
    if not gj["features"]:
        raise SystemExit(f"Nada a gravar: {est}")
    from ormbh import areas_risco as ar
    nome_arq = f"{slug(a.municipio[0] if len(a.municipio) == 1 else a.nome)}-{slug(a.tipo)}.geojson"
    saida = Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)
    (saida / nome_arq).write_text(json.dumps(gj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    ar.registrar({"arquivo": nome_arq, "nome": a.nome, "orgao": a.orgao, "ano": str(a.ano), "tipo": a.tipo, "municipios": a.municipio,
                  "url": a.url, "classes": {k: v for k, v in mapa.items()}}, saida)
    kb = (saida / nome_arq).stat().st_size // 1024
    print(f"Gravado {nome_arq} ({kb} KB). {est}")
    if kb > 20000:
        print("ATENÇÃO: arquivo grande; aumente --tolerancia-m (ex.: 15) para reduzir.")
    if est["sem_classe"]:
        print(f"ATENÇÃO: {est['sem_classe']} feições ficaram de fora por classe não mapeada (veja --listar).")
    print("Agora suba para o GitHub: data/areas_risco/" + nome_arq + " e data/areas_risco/catalogo.json")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
