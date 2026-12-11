#!/usr/bin/env python3
"""Compara as 50 fichas com o IBGE e grava docs/CONFERENCIA_OFICIAL.md, docs/conferencia_oficial.csv e docs/metadados_ibge.md.

Uso:  python scripts/conferir_oficial.py   (ou GitHub: Actions → "Conferir fichas com o IBGE" → Run workflow)
"""
import csv
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ormbh import oficial  # noqa: E402
from ormbh.config import MUNICIPIOS_TODOS  # noqa: E402
from ormbh.fichas import carregar_ficha  # noqa: E402


def escrever(resultados, dump, destino=RAIZ / "docs"):
    destino = Path(destino)
    md = [f"# Conferência das fichas com o IBGE · {date.today().strftime('%d/%m/%Y')}", "",
          "Compara os campos que o IBGE publica por município. Variáveis e categorias foram escolhidas pelo nome nos metadados oficiais; "
          "o que não casou de forma única aparece como **não conferido**, com o motivo.", "",
          "| Campo | Tabela | Comparados | Divergentes | Situação |", "|---|---|---|---|---|"]
    for r in resultados:
        if r["motivo"]:
            sit = f"não conferido: {r['motivo']}" + (" · testadas: " + "; ".join(f"{n} ({m:.1f})" for n, m in r["alternativas"]) if r.get("alternativas") else "")
        elif r.get("sistematica") is not None:
            sit = f"provável diferença de definição (mediana da diferença {r['sistematica']:+.2f}); confira a categoria usada"
        else:
            sit = "ok" if not r["divergentes"] else "conferir as cidades abaixo"
        md.append(f"| {r['rotulo']} | {r['tabela']} | {r['comparados']} | {len(r['divergentes'])} | {sit} |")
    for r in resultados:
        if r.get("nota"):
            extra = f" · numerador: “{r['categorias']}”" if r.get("categorias") else ""
            if r.get("alternativas"):
                extra += " (testadas, com a mediana da diferença: " + "; ".join(f"“{n}” {m:.1f}" for n, m in r["alternativas"]) + ")"
            md += ["", f"### {r['rotulo']}", f"Fonte: tabela {r['tabela']}, {r['nota']}{extra}."]
        if r["divergentes"] and r.get("sistematica") is None:
            md += ["", "| Município | Ficha | IBGE | Diferença |", "|---|---|---|---|"]
            md += [f"| {n} | {f:g} | {o:.1f} | {d:+.1f} |" for n, f, o, d in r["divergentes"]]
    md += ["", "## Não conferíveis aqui (confira na fonte original)", "", "| Campo | Fonte |", "|---|---|"]
    md += [f"| {rot} | {fonte} |" for _, rot, fonte in oficial.NAO_CONFERIVEIS]
    (destino / "CONFERENCIA_OFICIAL.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with open(destino / "conferencia_oficial.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["municipio", "campo", "ficha", "ibge", "diferenca", "valor_correto_na_fonte_original", "conferido_por_amauri"])
        for r in resultados:
            for n, f, o, d in r["divergentes"]:
                w.writerow([n, r["chave"], f, round(o, 2), round(d, 2), "", ""])
    meta = ["# Metadados das tabelas consultadas (para diagnóstico)", ""]
    for tab, m in dump.items():
        per = m.get("periodicidade")
        meta += [f"## Tabela {tab}: {m.get('nome')}", f"Periodicidade: {per}", "", "Variáveis:"]
        meta += [f"- {v.get('id')}: {v.get('nome')}" for v in m.get("variaveis") or []]
        for c in m.get("classificacoes") or []:
            cats = "; ".join(f"{k.get('id')}={k.get('nome')}" for k in (c.get("categorias") or [])[:40])
            meta += ["", f"Classificação {c.get('id')} · {c.get('nome')}: {cats}"]
        meta.append("")
    (destino / "metadados_ibge.md").write_text("\n".join(meta), encoding="utf-8")


def main():
    fichas = {n: carregar_ficha(n) or {} for n in MUNICIPIOS_TODOS.values()}
    cods = {n: c for c, n in MUNICIPIOS_TODOS.items()}
    resultados, dump = oficial.executar(fichas, cods)
    extra, dump2 = oficial.executar_busca(fichas, cods)
    resultados += extra
    dump.update(dump2)
    escrever(resultados, dump)
    for r in resultados:
        print(r["chave"], "·", r["motivo"] or f"{r['comparados']} comparados, {len(r['divergentes'])} divergentes")


if __name__ == "__main__":
    main()
