#!/usr/bin/env python3
"""Confere as fichas com fontes oficiais além do SIDRA: quilombolas e indígenas (Censo 2022), desastres (Atlas Digital)
e inspeciona o arquivo municipal do MapBiomas. Grava docs/CONFERENCIA_FONTES_ORIGINAIS.md, docs/conferencia_fontes_originais.csv
e docs/mapbiomas_inspecao.md. Nada nas fichas é alterado: o relatório só aponta divergências para você conferir.

Uso: python scripts/conferir_fontes_originais.py   (ou GitHub: Actions → "Conferir fontes originais" → Run workflow)
"""
import csv
import sys
from datetime import date
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ormbh import atlas_desastres, mapbiomas_inspecao, oficial_grupos  # noqa: E402
from ormbh.config import MUNICIPIOS_TODOS  # noqa: E402
from ormbh.fichas import carregar_ficha  # noqa: E402


def conferir_desastres(fichas, codigos, get=requests.get):
    nomes = list(codigos)
    try:
        local = next((c for c in (RAIZ / "data" / "atlas_desastres.csv", RAIZ / "docs" / "atlas_desastres.csv") if c.exists()), None)
        if local:
            caminho = str(local)  # CSV baixado por você no navegador (o site bloqueia o robô)
        else:
            url = atlas_desastres.descobrir_url(get)
            caminho = atlas_desastres.baixar(url, get)
        df, diag = atlas_desastres.carregar(caminho, {c: n for n, c in codigos.items()}, nomes)
    except Exception as e:
        return dict(chave="desastres", rotulo="Desastres reconhecidos (Atlas Digital)", tabela="Atlas Digital", comparados=0,
                    divergentes=[], nota=None, categorias=None, motivo=f"erro ao baixar ou ler: {e.__class__.__name__}: {str(e)[:100]}"), None
    if df is None:
        return dict(chave="desastres", rotulo="Desastres reconhecidos (Atlas Digital)", tabela="Atlas Digital", comparados=0,
                    divergentes=[], nota=None, categorias=None,
                    motivo="não achei as colunas de município ou de data/ano; veja as colunas do arquivo abaixo"), diag
    contagens, ultimo = atlas_desastres.contagens_por_janela(df, nomes)
    return atlas_desastres.comparar(fichas, contagens, ultimo, diag), diag


def escrever(resultados, diag_atlas, destino=RAIZ / "docs"):
    destino = Path(destino)
    md = [f"# Conferência com fontes originais · {date.today().strftime('%d/%m/%Y')}", "",
          "Compara as fichas com o Censo 2022 (quilombolas e indígenas) e com o Atlas Digital de Desastres. O que não casou de forma "
          "única aparece como **não conferido**, com o motivo. Nenhuma ficha foi alterada.", "",
          "| Campo | Fonte | Comparados | Divergentes | Situação |", "|---|---|---|---|---|"]
    for r in resultados:
        sit = (f"não conferido: {r['motivo']}" if r["motivo"] else "ok" if not r["divergentes"] else "conferir as cidades abaixo")
        if r["motivo"] and r.get("alternativas"):
            sit += " · testadas: " + "; ".join(f"{n} ({m:.2f})" for n, m in r["alternativas"])
        md.append(f"| {r['rotulo']} | {r['tabela']} | {r['comparados']} | {len(r['divergentes'])} | {sit} |")
    for r in resultados:
        if r.get("nota"):
            md += ["", f"### {r['rotulo']}", f"Fonte: {r['nota']}."]
            if r.get("alternativas"):
                md.append("Alternativas testadas (mediana da diferença): " + "; ".join(f"{n} {m:.2f}" for n, m in r["alternativas"]) + ".")
        if r["divergentes"]:
            md += ["", "| Município | Ficha | Fonte | Diferença |", "|---|---|---|---|"]
            md += [f"| {n} | {f:g} | {o:.2f} | {d:+.2f} |" for n, f, o, d in r["divergentes"]]
    if diag_atlas:
        md += ["", "## Atlas Digital · diagnóstico do arquivo", "",
               f"Linhas lidas: {diag_atlas['linhas']} · separador “{diag_atlas['separador']}” · codificação {diag_atlas['codificacao']}", "",
               "Colunas do arquivo: " + ", ".join(f"`{c}`" for c in diag_atlas["colunas"]), "",
               "Colunas usadas: " + (", ".join(f"{k} → `{v}`" for k, v in diag_atlas["detectadas"].items()) or "nenhuma"), ""]
        if diag_atlas.get("amostra"):
            md += ["Primeiras linhas (colunas usadas):", "", "```"] + [str(l) for l in diag_atlas["amostra"]] + ["```"]
    (destino / "CONFERENCIA_FONTES_ORIGINAIS.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with open(destino / "conferencia_fontes_originais.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["municipio", "campo", "ficha", "fonte", "diferenca", "valor_correto_na_fonte_original", "conferido_por_amauri"])
        for r in resultados:
            for n, f, o, d in r["divergentes"]:
                w.writerow([n, r["chave"], f, round(o, 2), round(d, 2), "", ""])


def main(get=requests.get):
    fichas = {n: carregar_ficha(n) or {} for n in MUNICIPIOS_TODOS.values()}
    cods = {n: c for c, n in MUNICIPIOS_TODOS.items()}
    resultados, _ = oficial_grupos.executar(fichas, cods, get)
    r, diag = conferir_desastres(fichas, cods, get)
    resultados.append(r)
    escrever(resultados, diag)
    try:
        texto = mapbiomas_inspecao.inspecionar(get)
    except Exception as e:
        texto = f"# MapBiomas · inspeção\n\nNão foi possível consultar a página agora ({e.__class__.__name__}).\n"
    (RAIZ / "docs" / "mapbiomas_inspecao.md").write_text(texto, encoding="utf-8")
    for r in resultados:
        print(r["chave"], "·", r["motivo"] or f"{r['comparados']} comparados, {len(r['divergentes'])} divergentes")


if __name__ == "__main__":
    main()
