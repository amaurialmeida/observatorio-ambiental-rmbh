#!/usr/bin/env python3
"""Audita as 50 fichas e grava docs/AUDITORIA_FICHAS.md e docs/auditoria_fichas.csv.

Uso (na raiz do repositório):  python scripts/auditar_fichas.py
Não usa a internet: compara com o que já está em data/auto/ (rode antes o workflow "Atualizar dados oficiais").
"""
import csv
import json
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ormbh.auditoria import auditar, estatisticas, impressoes_repetidas  # noqa: E402
from ormbh.config import MUNICIPIOS, MUNICIPIOS_TODOS  # noqa: E402
from ormbh.fichas import carregar_ficha, slug  # noqa: E402

ORDEM = {"ERRO": 0, "CONFERIR": 1, "INFO": 2}


def main():
    fichas = {n: carregar_ficha(n) or {} for n in sorted(MUNICIPIOS_TODOS.values())}
    est = estatisticas({n: f for n, f in fichas.items() if f})
    achados = {}
    for nome, f in fichas.items():
        arq = RAIZ / "data" / "auto" / f"{slug(nome)}.json"
        auto = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
        lista = auditar(nome, f, auto, est) if f else [("ERRO", "ficha", "ficha não carregou")]
        achados[nome] = sorted(lista, key=lambda x: (ORDEM[x[0]], x[1]))
    for a, b in impressoes_repetidas(fichas):
        achados[b].insert(0, ("ERRO", "ficha", f"valores-chave idênticos aos de {a}: possível cópia de ficha"))

    recorte = lambda n: "RMBH" if n in MUNICIPIOS.values() else "Colar"  # noqa: E731
    cont = lambda n, g: sum(1 for x in achados[n] if x[0] == g)  # noqa: E731
    tot = {g: sum(cont(n, g) for n in achados) for g in ORDEM}
    md = [f"# Auditoria das 50 fichas · {date.today().strftime('%d/%m/%Y')}", "",
          "Compara cada ficha consigo mesma (somas, limites, coerência), com as outras 49 e com o valor oficial já baixado do IBGE.",
          "**Não prova que um número plausível esteja certo**: isso só a fonte original confirma. Use a lista como roteiro de conferência.", "",
          f"Total: **{tot['ERRO']} erros**, **{tot['CONFERIR']} para conferir**, {tot['INFO']} informativos.", "",
          "| Município | Recorte | Erros | Conferir | Info |", "|---|---|---|---|---|"]
    ordem = sorted(achados, key=lambda n: (-cont(n, "ERRO"), -cont(n, "CONFERIR"), n))
    md += [f"| {n} | {recorte(n)} | {cont(n, 'ERRO')} | {cont(n, 'CONFERIR')} | {cont(n, 'INFO')} |" for n in ordem]
    md += ["", "## Detalhes", ""]
    for n in ordem:
        if not achados[n]:
            continue
        md += [f"### {n} ({recorte(n)})", ""] + [f"- **{g}** · {c}: {m}" for g, c, m in achados[n]] + [""]
    (RAIZ / "docs" / "AUDITORIA_FICHAS.md").write_text("\n".join(md), encoding="utf-8")
    with open(RAIZ / "docs" / "auditoria_fichas.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["municipio", "recorte", "gravidade", "campo", "mensagem", "conferido_por_amauri", "valor_correto_na_fonte"])
        for n in ordem:
            for g, c, m in achados[n]:
                w.writerow([n, recorte(n), g, c, m, "", ""])
    print(f"erros={tot['ERRO']} conferir={tot['CONFERIR']} info={tot['INFO']} · docs/AUDITORIA_FICHAS.md")


if __name__ == "__main__":
    main()
