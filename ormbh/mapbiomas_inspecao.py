"""MapBiomas: acha os arquivos de estatísticas e descreve a estrutura do de cobertura por município.

Nesta etapa NÃO se compara nenhum número: a estrutura do arquivo (abas, colunas, nomes das classes) precisa ser vista antes,
para que o mapeamento das classes da ficha (Floresta, Pasto, Cidade, Água...) para as do MapBiomas seja feito sem adivinhar.
"""
import re
import tempfile
from urllib.parse import urljoin

import requests

PAGINA = "https://brasil.mapbiomas.org/downloads/estatisticas/"
UA = {"User-Agent": "ORMBH-conferencia/1.0"}


def links_xlsx(get=requests.get):
    r = get(PAGINA, timeout=(8, 30), headers=UA)
    r.raise_for_status()
    vistos, saida = set(), []
    for m in re.findall(r"""href=["']([^"']+\.xlsx)["']""", r.text, flags=re.I):
        u = urljoin(PAGINA, m)
        if u not in vistos:
            vistos.add(u)
            saida.append(u)
    return saida


def eh_cobertura_municipal(url):
    n = url.upper()
    return "COVERAGE" in n and ("MUNICIP" in n) and not any(x in n for x in ("IRRIGATION", "MINED"))


def descrever_xlsx(url, get=requests.get, limite_mb=300):
    from openpyxl import load_workbook
    r = get(url, timeout=(10, 180), headers=UA, stream=True)
    r.raise_for_status()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
    total = 0
    for p in r.iter_content(1 << 20):
        total += len(p)
        if total > limite_mb * 1024 * 1024:
            raise ValueError("arquivo maior que o limite")
        tmp.write(p)
    tmp.close()
    wb = load_workbook(tmp.name, read_only=True, data_only=True)
    abas = []
    for ws in wb.worksheets[:6]:
        linhas = []
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            linhas.append(["" if v is None else str(v)[:40] for v in row[:14]])
            if i >= 4:
                break
        abas.append({"nome": ws.title, "linhas": linhas})
    wb.close()
    return {"mb": round(total / 1048576, 1), "abas": abas}


def relatorio(links, candidatos, descricoes, erros):
    md = ["# MapBiomas · inspeção dos arquivos de estatísticas", "",
          f"A página de downloads tem {len(links)} arquivos .xlsx. Nenhum número foi comparado ainda.", ""]
    if not candidatos:
        md += ["**Nenhum arquivo de cobertura por município foi encontrado na página.** Os nomes dos arquivos encontrados:", ""]
        md += [f"- {u.rsplit('/', 1)[-1]}" for u in links]
        md += ["", "A cobertura por município pode estar na plataforma de estatísticas (download dinâmico). "
                   "Se você baixar o arquivo municipal no navegador e enviar, eu escrevo o comparador a partir dele."]
    for u in candidatos:
        md += [f"## {u.rsplit('/', 1)[-1]}", ""]
        if u in erros:
            md += [f"Não foi possível ler: {erros[u]}", ""]
            continue
        d = descricoes[u]
        md += [f"Tamanho: {d['mb']} MB.", ""]
        for a in d["abas"]:
            md += [f"### Aba “{a['nome']}” (primeiras linhas)", "", "```"]
            md += [" | ".join(l) for l in a["linhas"]]
            md += ["```", ""]
    return "\n".join(md) + "\n"


def inspecionar(get=requests.get, max_arquivos=2):
    links = links_xlsx(get)
    candidatos = [u for u in links if eh_cobertura_municipal(u)][:max_arquivos]
    descricoes, erros = {}, {}
    for u in candidatos:
        try:
            descricoes[u] = descrever_xlsx(u, get)
        except Exception as e:
            erros[u] = f"{e.__class__.__name__}: {str(e)[:100]}"
    return relatorio(links, candidatos, descricoes, erros)
