#!/usr/bin/env python3
"""Baixa, direto da internet, mapas leves de áreas de risco e grava em data/areas_risco/ (sem você mexer em arquivos pesados).

Roda no GitHub Actions (workflow "Baixar áreas de risco"), que alcança os sites oficiais. As fontes ficam em data/areas_risco/fontes.json.
Duas ações:
  python scripts/baixar_areas_risco.py baixar                 baixa todas as fontes de fontes.json
  python scripts/baixar_areas_risco.py inspecionar URL        lista camadas, campos e classes de um serviço ArcGIS (ou as 1ªs linhas de um CSV)
Gera docs/areas_risco_relatorio.md com o que deu certo e o que falhou. Se uma fonte falhar, o arquivo anterior é mantido.
Regras: feição sem classe reconhecida é descartada e contada (nunca recebe nível por chute); nada fora da RMBH é gravado;
as classes encontradas aparecem no relatório para você (ou eu) conferir o mapeamento.
"""
import csv
import json
import re
import sys
import unicodedata
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

from importar_areas_risco import converter, slug  # noqa: E402
from ormbh import areas_risco as ar  # noqa: E402
from ormbh import geo_risco as geo  # noqa: E402

UA = {"User-Agent": "ORMBH-IA/areas-risco (+https://github.com/amaurialmeida/observatorio-ambiental-rmbh)"}
LIMITE_MB = 20
PASTA = RAIZ / "data" / "areas_risco"


_CSV_CACHE = {}


def _norm(t):
    """Nome de município sem acento, sem sufixo ' (MG)' e em minúsculas, para comparar."""
    t = re.sub(r"\s*\([A-Za-z]{2}\)\s*$", "", str(t or ""))
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode("ascii").strip().lower()


class Falha(Exception):
    pass


# --------------------------------------------------------------------------- leitura das fontes
def feicoes_arcgis(url, where="1=1", get=requests.get, pagina=1000, max_paginas=60):
    """Todas as feições (em lat/lon) de uma camada ArcGIS REST, página por página. url termina em /<id da camada>."""
    saida, deslocamento = [], 0
    for _ in range(max_paginas):
        r = get(url.rstrip("/") + "/query", headers=UA, timeout=(10, 90), params={
            "where": where, "outFields": "*", "returnGeometry": "true", "outSR": 4326, "f": "geojson",
            "resultOffset": deslocamento, "resultRecordCount": pagina, "maxAllowableOffset": 0.00005, "geometryPrecision": 5})
        r.raise_for_status()
        d = r.json()
        if isinstance(d, dict) and d.get("error"):
            raise Falha(f"o serviço recusou a consulta: {str(d['error'])[:150]}")
        fs = d.get("features") if isinstance(d, dict) else None
        if fs is None:
            raise Falha("a resposta não é um GeoJSON de feições (f=geojson pode não ser aceito neste serviço)")
        saida += fs
        if len(fs) < pagina and not d.get("exceededTransferLimit"):
            return saida
        if not fs:
            return saida
        deslocamento += len(fs)
    raise Falha("mais páginas do que o limite de segurança")


def feicoes_csv_wkt(url, campo_geom, get=requests.get, limite_mb=60):
    """Feições de um CSV com uma coluna de geometria em WKT (como o portal de dados abertos da PBH)."""
    from shapely import wkt
    from shapely.geometry import mapping
    local = Path(__file__).resolve().parent.parent / "data" / "areas_risco" / "origem" / Path(url).name
    if local.exists():  # plano B: arquivo baixado à mão e colocado em data/areas_risco/origem/ (útil se o portal estiver fora do ar)
        _CSV_CACHE[url] = local.read_text(encoding="utf-8-sig", errors="replace")
    if url in _CSV_CACHE:  # várias fontes (inundação, escorregamento) usam o mesmo arquivo: baixa uma vez só
        texto = _CSV_CACHE[url]
    else:
        ultimo = None
        for tentativa in range(3):  # o portal da PBH às vezes demora mais de 2 min para começar a responder
            try:
                r = get(url, headers=UA, timeout=(15, 300), stream=True)
                r.raise_for_status()
                corpo, total = [], 0
                for pedaco in r.iter_content(1 << 20):
                    total += len(pedaco)
                    if total > limite_mb * 1024 * 1024:
                        raise Falha("CSV maior que o limite")
                    corpo.append(pedaco)
                texto = b"".join(corpo).decode("utf-8-sig", errors="replace")
                _CSV_CACHE[url] = texto
                break
            except requests.RequestException as e:
                ultimo = e
                if tentativa < 2:
                    time.sleep(5 * (tentativa + 1))
        else:
            raise ultimo
    csv.field_size_limit(10**8)
    cabeca = texto.split("\n", 1)[0]  # o separador vem do cabeçalho (o WKT das linhas tem vírgulas)
    leitor = csv.DictReader(texto.splitlines(), delimiter=";" if cabeca.count(";") > cabeca.count(",") else ",")
    if campo_geom not in (leitor.fieldnames or []):
        raise Falha(f"coluna {campo_geom!r} não existe; colunas: {leitor.fieldnames}")
    saida = []
    for linha in leitor:
        try:
            g = wkt.loads(linha[campo_geom])
        except Exception:
            continue
        props = {k: v for k, v in linha.items() if k != campo_geom}
        saida.append({"type": "Feature", "geometry": mapping(g), "properties": props})
    return saida


# --------------------------------------------------------------------------- uma fonte
def processar(fonte, get=requests.get, pasta=PASTA):
    """Baixa e grava uma fonte. Devolve um dict de relatório; levanta Falha se não puder gravar."""
    import pyproj
    kind = fonte.get("tipo_fonte")
    if kind == "arcgis":
        feicoes = feicoes_arcgis(fonte["url"], fonte.get("where", "1=1"), get)
        crs = pyproj.CRS.from_epsg(4326)
    elif kind == "csv_wkt":
        feicoes = feicoes_csv_wkt(fonte["url"], fonte["campo_geom"], get)
        crs = pyproj.CRS.from_user_input(fonte.get("crs", "EPSG:31983"))
    else:
        raise Falha(f"tipo_fonte desconhecido: {kind!r}")
    if not feicoes:
        raise Falha("a fonte não devolveu nenhuma feição")
    colunas = sorted((feicoes[0].get("properties") or {}).keys())
    filtro = fonte.get("filtro")  # {"campo": ..., "valores": [...]}: fica só com um tipo de risco (ex.: só inundações)
    if filtro:
        quer = {str(v).strip().lower() for v in filtro["valores"]}
        feicoes = [f for f in feicoes if str((f.get("properties") or {}).get(filtro["campo"], "")).strip().lower() in quer]
        if not feicoes:
            raise Falha(f"o filtro {filtro['valores']} não encontrou nenhuma feição em {filtro['campo']!r}")
    cobertos = list(fonte["municipios"])
    cm = fonte.get("campo_municipio")  # serviço nacional: fica só com os municípios do painel e declara só os que de fato apareceram
    if cm:
        quer = {_norm(n): n for n in fonte["municipios"]}
        achou = {}
        mantidas = []
        for f in feicoes:
            n = quer.get(_norm((f.get("properties") or {}).get(cm)))
            if n:
                achou[n] = achou.get(n, 0) + 1
                mantidas.append(f)
        feicoes = mantidas
        if not feicoes:
            raise Falha(f"nenhum município do painel apareceu no campo {cm!r}")
        cobertos = sorted(achou)
    campo = fonte.get("campo_classe")
    classes = Counter(str((f.get("properties") or {}).get(campo, "")).strip() for f in feicoes) if campo else Counter()
    mapa = {k.lower(): int(v) for k, v in (fonte.get("mapa") or {}).items()}
    tol = 5.0
    while True:
        gj, est = converter(feicoes, crs, campo, mapa, fonte.get("campo_nome"), tol)
        texto = json.dumps(gj, ensure_ascii=False, separators=(",", ":"))
        if len(texto.encode("utf-8")) <= LIMITE_MB * 1024 * 1024 or tol >= 40:
            break
        tol *= 2
    if not gj["features"]:
        raise Falha(f"nenhuma feição ficou depois de aplicar as classes. Classes encontradas: {dict(classes)}")
    # validação geográfica: nada pode cair fora da região (CRS errado é o erro mais comum)
    conteudo = texto.encode("utf-8")
    areas, av = geo.ler_areas(conteudo, max_bytes=LIMITE_MB * 1024 * 1024 + 1, max_feicoes=ar.MAX_FEICOES)
    if len(areas) < 0.9 * len(gj["features"]):
        raise Falha(f"{len(gj['features']) - len(areas)} de {len(gj['features'])} feições caíram fora da RMBH: confira o sistema de coordenadas (crs). {av}")
    nome_arq = f"{slug(fonte['id'])}.geojson"
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / nome_arq).write_text(texto, encoding="utf-8")
    ar.registrar({"arquivo": nome_arq, "nome": fonte["nome"], "orgao": fonte["orgao"], "ano": str(fonte.get("ano", "")), "tipo": fonte["tipo"],
                  "municipios": cobertos, "url": fonte.get("url_pagina") or fonte["url"], "classes": mapa,
                  "baixado_em": datetime.now(timezone.utc).strftime("%Y-%m-%d")}, pasta)
    return {"id": fonte["id"], "arquivo": nome_arq, "kb": len(conteudo) // 1024, "classes_encontradas": dict(classes), "colunas": colunas, "municipios_cobertos": cobertos, **est}


def baixar(fontes, get=requests.get, pasta=PASTA):
    """Processa todas as fontes. Devolve [(fonte, resultado_ou_None, erro_ou_None)]."""
    _CSV_CACHE.clear()
    saida = []
    for f in fontes:
        try:
            saida.append((f, processar(f, get, pasta), None))
        except Exception as e:
            saida.append((f, None, f"{e.__class__.__name__}: {str(e)[:300]}"))
    return saida


# --------------------------------------------------------------------------- inspeção
def inspecionar(url, get=requests.get):
    """Texto (markdown) com camadas, campos e classes prováveis de um serviço ArcGIS REST, ou as primeiras linhas de um CSV."""
    linhas = [f"### {url}", ""]
    try:
        if url.lower().split("?")[0].endswith(".csv"):
            r = get(url, headers=UA, timeout=(10, 90), stream=True)
            r.raise_for_status()
            ini = next(r.iter_content(4000)).decode("utf-8-sig", errors="replace")
            return "\n".join(linhas + ["CSV: primeiras linhas (geometria cortada):", "```"] + [l[:200] for l in ini.splitlines()[:6]] + ["```", ""])
        base = url.split("?")[0].rstrip("/")
        r = get(base, params={"f": "json"}, headers=UA, timeout=(10, 60))
        r.raise_for_status()
        d = r.json()
        if d.get("error"):
            return "\n".join(linhas + [f"O serviço recusou: {d['error']}", ""])
        camadas = d.get("layers") or ([{"id": d.get("id"), "name": d.get("name")}] if "fields" in d else [])
        linhas.append(f"Serviço: {d.get('serviceDescription') or d.get('name') or '—'} · consulta aceita: {d.get('capabilities', '—')}")
        for c in camadas[:40]:
            lid = c["id"]
            alvo = base if "fields" in d else f"{base}/{lid}"
            info = d if "fields" in d else get(alvo, params={"f": "json"}, headers=UA, timeout=(10, 60)).json()
            campos = [f["name"] for f in info.get("fields", [])]
            try:
                n = get(alvo + "/query", params={"where": "1=1", "returnCountOnly": "true", "f": "json"}, headers=UA, timeout=(10, 60)).json().get("count", "?")
            except Exception:
                n = "?"
            linhas.append(f"- **Camada {lid} · {c.get('name')}** · {info.get('geometryType', '—')} · {n} feições · limite por consulta {info.get('maxRecordCount', '?')}")
            linhas.append(f"  - Campos: {', '.join(campos[:40])}")
            for campo in [f["name"] for f in info.get("fields", []) if any(p in f["name"].lower() for p in ("risco", "grau", "classe", "tipolog", "munic", "proces", "uf"))][:6]:
                try:
                    dist = get(alvo + "/query", params={"where": "1=1", "outFields": campo, "returnDistinctValues": "true", "returnGeometry": "false", "f": "json"},
                               headers=UA, timeout=(10, 60)).json()
                    vals = [str(x["attributes"].get(campo)) for x in dist.get("features", [])][:25]
                    linhas.append(f"  - Valores de `{campo}`: {', '.join(vals)}")
                except Exception:
                    pass
    except Exception as e:
        linhas.append(f"Falha ao consultar: {e.__class__.__name__}: {str(e)[:200]}")
    return "\n".join(linhas + [""])


# --------------------------------------------------------------------------- relatório
def relatorio(resultados, inspecoes=()):
    md = [f"# Áreas de risco · relatório de {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')} UTC", ""]
    if resultados:
        md += ["| Fonte | Situação | Detalhes |", "|---|---|---|"]
        for f, r, erro in resultados:
            if erro:
                md.append(f"| {f['nome']} | FALHOU (arquivo anterior mantido) | {erro} |")
            else:
                md.append(f"| {f['nome']} | ok | {r['gravadas']} áreas gravadas, {r['kb']} KB, {r['sem_classe']} sem classe reconhecida |")
        md.append("")
        for f, r, erro in resultados:
            if r:
                md.append(f"Classes encontradas em **{f['nome']}**: {r['classes_encontradas']}")
                md.append(f"Colunas da fonte: {r.get('colunas')}")
                if f.get("campo_municipio"):
                    md.append(f"Municípios do painel com áreas nesta fonte: {len(r['municipios_cobertos'])} de {len(f['municipios'])}: {', '.join(r['municipios_cobertos'])}")
        md.append("")
    for t in inspecoes:
        md.append(t)
    return "\n".join(md)


def principal(argv):
    acao = argv[1] if len(argv) > 1 else "baixar"
    destino = RAIZ / "docs" / "areas_risco_relatorio.md"
    destino.parent.mkdir(exist_ok=True)
    if acao == "inspecionar":
        if len(argv) < 3:
            raise SystemExit("Uso: baixar_areas_risco.py inspecionar URL [URL ...]")
        destino.write_text(relatorio([], [inspecionar(u) for u in argv[2:]]), encoding="utf-8")
        print(destino.read_text(encoding="utf-8"))
        return 0
    arq = PASTA / "fontes.json"
    fontes = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else []
    res = baixar(fontes)
    destino.write_text(relatorio(res), encoding="utf-8")
    print(destino.read_text(encoding="utf-8"))
    return 0 if (not res or any(r for _, r, _ in res)) else 1


if __name__ == "__main__":
    sys.exit(principal(sys.argv))
