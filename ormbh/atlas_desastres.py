"""Desastres: conta os registros do Atlas Digital de Desastres (MDR) por município e compara com a ficha.

A ficha diz "desastres reconhecidos" sem informar o período. Por isso o comparador testa várias janelas (tudo desde 1991,
últimos 5, 10, 15, 20 e 30 anos até o último ano do arquivo) e usa a que melhor reproduz a ficha, como nos outros comparadores.
As colunas do arquivo são detectadas pelo nome; o relatório sempre mostra quais foram usadas e as primeiras linhas, para conferir.
"""
import io
import re
import statistics
import tempfile
import unicodedata
from urllib.parse import urljoin

import pandas as pd
import requests

PAGINA = "https://atlasdigital.mdr.gov.br/paginas/downloads.xhtml"
URL_CONHECIDA = "https://atlasdigital.mdr.gov.br/arquivos/2026/BD_Atlas_1991_2025_v1.1_2026.08.06_Consolidado.csv"
UA = {"User-Agent": "ORMBH-conferencia/1.0"}
JANELAS = [("tudo (desde 1991)", None), ("últimos 5 anos", 5), ("últimos 10 anos", 10), ("últimos 15 anos", 15),
           ("últimos 20 anos", 20), ("últimos 30 anos", 30)]


def _n(t):
    return unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower().strip()


def descobrir_url(get=requests.get):
    """Link do CSV consolidado na página de downloads; cai no último endereço conhecido se a página não responder."""
    try:
        r = get(PAGINA, timeout=(8, 30), headers=UA)
        r.raise_for_status()
        links = re.findall(r"""href=["']([^"']+\.csv)["']""", r.text, flags=re.I)
        links = [urljoin(PAGINA, x) for x in links]
        achados = [x for x in links if "atlas" in x.lower() and "consolidado" in x.lower()] or [x for x in links if "atlas" in x.lower()]
        if achados:
            return achados[0]
    except Exception:
        pass
    return URL_CONHECIDA


def detectar_colunas(colunas):
    """{'codigo','municipio','uf','data','ano'} → nome da coluna (ou ausente)."""
    achou = {}
    for c in colunas:
        n = _n(c)
        if "codigo" not in achou and ("ibge" in n or ("cod" in n and "mun" in n)):
            achou["codigo"] = c
        elif "municipio" not in achou and "munic" in n and "cod" not in n:
            achou["municipio"] = c
        elif "uf" not in achou and n in ("uf", "sigla_uf", "sigla uf", "estado"):
            achou["uf"] = c
        elif "ano" not in achou and n in ("ano", "ano_evento", "ano do evento", "ano_registro"):
            achou["ano"] = c
        elif "data" not in achou and "data" in n and ("evento" in n or "registro" in n or "ocorr" in n):
            achou["data"] = c
    if "data" not in achou:
        achou["data"] = next((c for c in colunas if "data" in _n(c)), None) or achou.get("data")
    return {k: v for k, v in achou.items() if v}


def baixar(url, get=requests.get, limite_mb=400):
    """Baixa em arquivo temporário (sem carregar tudo na memória). Devolve o caminho."""
    r = get(url, timeout=(10, 120), headers=UA, stream=True)
    r.raise_for_status()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".csv")
    total = 0
    for pedaco in r.iter_content(1 << 20):
        total += len(pedaco)
        if total > limite_mb * 1024 * 1024:
            raise ValueError("arquivo maior que o limite")
        tmp.write(pedaco)
    tmp.close()
    if parece_html(tmp.name):
        import os
        os.unlink(tmp.name)
        raise ValueError("o servidor devolveu uma página HTML (bloqueio do site) em vez do CSV; baixe o CSV no navegador e coloque em data/atlas_desastres.csv")
    return tmp.name


def parece_html(caminho):
    """True se o início do arquivo é uma página HTML (ex.: 'Request Rejected') e não um CSV."""
    with open(caminho, "rb") as f:
        ini = f.read(400).lstrip(b"\xef\xbb\xbf \r\n\t").lower()
    return ini.startswith((b"<html", b"<!doctype", b"<head", b"<body"))


def _ler_cabecalho(caminho):
    for enc in ("utf-8-sig", "latin-1"):
        try:
            with open(caminho, encoding=enc) as f:
                linha = f.readline()
            sep = ";" if linha.count(";") >= linha.count(",") else ","
            return enc, sep, [c.strip().strip('"') for c in linha.rstrip("\r\n").split(sep)]
        except UnicodeDecodeError:
            continue
    raise ValueError("codificação não reconhecida")


def carregar(caminho, codigos, nomes_uf_mg):
    """DataFrame com codigo, municipio, ano das linhas das cidades alvo, mais o diagnóstico das colunas.

    codigos: {código IBGE de 7 dígitos: nome}; nomes_uf_mg: usado se o arquivo não trouxer código."""
    if parece_html(caminho):
        raise ValueError("o arquivo é uma página HTML, não um CSV (provável bloqueio do site)")
    enc, sep, cols = _ler_cabecalho(caminho)
    det = detectar_colunas(cols)
    diag = {"colunas": cols, "detectadas": det, "linhas": 0, "separador": sep, "codificacao": enc}
    if "codigo" not in det and "municipio" not in det:
        return None, diag
    if "ano" not in det and "data" not in det:
        return None, diag
    usar = [v for k, v in det.items() if k in ("codigo", "municipio", "uf", "ano", "data")]
    base6 = {c[:6]: n for c, n in codigos.items()}
    por_nome = {_n(n): n for n in nomes_uf_mg}
    partes, amostra = [], None
    for lote in pd.read_csv(caminho, sep=sep, encoding=enc, usecols=usar, dtype=str, chunksize=200_000, low_memory=False):
        diag["linhas"] += len(lote)
        if amostra is None:
            amostra = lote.head(3)
        if "codigo" in det:
            cod = lote[det["codigo"]].fillna("").str.replace(r"\D", "", regex=True).str[:6]
            lote = lote[cod.isin(base6)].assign(municipio_ficha=cod.map(base6))
        else:
            nm = lote[det["municipio"]].fillna("").map(_n)
            if "uf" in det:
                lote = lote[lote[det["uf"]].fillna("").str.upper().str.strip() == "MG"]
                nm = lote[det["municipio"]].fillna("").map(_n)
            lote = lote[nm.isin(por_nome)].assign(municipio_ficha=nm.map(por_nome))
        if "ano" in det:
            ano = pd.to_numeric(lote[det["ano"]], errors="coerce")
        else:
            ano = pd.to_datetime(lote[det["data"]], errors="coerce", dayfirst=True).dt.year
        partes.append(pd.DataFrame({"municipio": lote["municipio_ficha"].values, "ano": ano.values}))
    diag["amostra"] = amostra.to_dict("records") if amostra is not None else []
    df = pd.concat(partes, ignore_index=True) if partes else pd.DataFrame(columns=["municipio", "ano"])
    return df.dropna(subset=["ano"]).astype({"ano": int}), diag


def contagens_por_janela(df, todos_nomes):
    """{janela: {município: nº de registros}}; municípios sem registro contam 0 (o arquivo só lista quem teve desastre)."""
    ultimo = int(df["ano"].max())
    saida = {}
    for rotulo, anos in JANELAS:
        parte = df if anos is None else df[df["ano"] > ultimo - anos]
        c = parte.groupby("municipio").size().to_dict()
        saida[rotulo] = {n: int(c.get(n, 0)) for n in todos_nomes}
    return saida, ultimo


def comparar(fichas, contagens, ultimo, diag):
    r = dict(chave="desastres", rotulo="Desastres reconhecidos (nº de registros no Atlas Digital)", tabela="Atlas Digital de Desastres",
             comparados=0, divergentes=[], nota=None, motivo=None, categorias=None)
    tentativas = []
    for rotulo, cont in contagens.items():
        pares = [(fichas[n].get("desastres"), v) for n, v in cont.items()
                 if isinstance((fichas.get(n) or {}).get("desastres"), (int, float)) and not isinstance(fichas[n]["desastres"], bool)]
        if pares:
            tentativas.append((statistics.median(abs(f - o) for f, o in pares), rotulo))
    tentativas.sort()
    r["alternativas"] = [(rot, m) for m, rot in tentativas]
    if not tentativas:
        r["motivo"] = "nenhuma ficha tem o campo “desastres” preenchido"
        return r
    if tentativas[0][0] > 1:
        r["motivo"] = "nenhuma janela de tempo reproduz os valores das fichas (mediana da diferença > 1 registro)"
        return r
    m, rotulo = tentativas[0]
    r["categorias"] = rotulo
    r["nota"] = (f"contagem de linhas do arquivo por município, janela “{rotulo}” até {ultimo} (mediana da diferença {m:g}); "
                 f"{diag['linhas']} linhas lidas")
    for n, v in contagens[rotulo].items():
        fv = (fichas.get(n) or {}).get("desastres")
        if isinstance(fv, (int, float)) and not isinstance(fv, bool):
            r["comparados"] += 1
            if abs(fv - v) >= 1:
                r["divergentes"].append((n, fv, float(v), fv - v))
    r["divergentes"].sort(key=lambda x: -abs(x[3]))
    return r
