#!/usr/bin/env python3
"""Lista as tabelas do IBGE (Censo 2022 e outras) que podem conferir os campos das fichas e grava docs/tabelas_ibge_candidatas.md.

Por que existe: o código de cada tabela do SIDRA precisa ser confirmado na fonte antes de comparar números. Este script consulta
o catálogo oficial do IBGE (API de Agregados) e mostra, para cada campo da ficha, as tabelas cujo nome combina com ele,
com os níveis geográficos disponíveis (precisa ter "N6" = município).

Uso:  python scripts/explorar_sidra.py        (ou pelo GitHub: Actions → "Explorar tabelas do IBGE" → Run workflow)
"""
import sys
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
URL = "https://servicodados.ibge.gov.br/api/v3/agregados"

# campo da ficha → palavras que devem aparecer no nome da tabela (todas, sem acento e em minúsculas)
BUSCAS = {
    "area_km2 / densidade": [["densidade", "area"], ["area da unidade territorial"]],
    "alfabetizacao": [["alfabetiz"]],
    "esgoto": [["esgot"]],
    "agua": [["abastecimento", "agua"]],
    "idade_mediana": [["idade mediana"], ["mediana", "idade"]],
    "fe (religião)": [["religi"]],
    "indigenas / quilombolas": [["indigena"], ["quilombola"]],
    "superior (escolaridade)": [["nivel de instrucao"], ["curso superior"], ["ensino superior"]],
    "renda_pessoa": [["rendimento nominal mensal"]],
    "pib_per_capita": [["pib", "per capita"], ["produto interno bruto dos municipios"]],
}


def sem_acento(t):
    import unicodedata
    return unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()


def catalogo(get=requests.get):
    r = get(URL, timeout=60, headers={"User-Agent": "ORMBH-explorador/1.0"})
    r.raise_for_status()
    achados = []
    for pesquisa in r.json():
        for ag in pesquisa.get("agregados", []):
            achados.append((str(ag.get("id")), str(ag.get("nome")), str(pesquisa.get("nome") or pesquisa.get("id"))))
    return achados


def niveis(tab_id, get=requests.get):
    try:
        r = get(f"{URL}/{tab_id}/metadados", timeout=40, headers={"User-Agent": "ORMBH-explorador/1.0"})
        r.raise_for_status()
        meta = r.json()
        nv = (meta.get("nivelTerritorial") or {}).get("Administrativo", [])
        per = ", ".join(str(p) for p in (meta.get("periodicidade") or {}).values()) if isinstance(meta.get("periodicidade"), dict) else ""
        return nv, per
    except Exception:
        return None, ""


def main(get=requests.get, saida=None):
    todos = catalogo(get)
    linhas = ["# Tabelas do IBGE candidatas para conferir as fichas", "",
              "Gerado pelo catálogo oficial (API de Agregados). Só interessam as que têm nível **N6** (município). "
              "Escolha a tabela do **Censo Demográfico 2022** quando houver; confirme o nome abaixo antes de usar.", ""]
    for campo, grupos in BUSCAS.items():
        linhas += [f"## {campo}", ""]
        vistos = []
        for grupo in grupos:
            for tid, nome, pesq in todos:
                n = sem_acento(nome)
                if all(p in n for p in grupo) and tid not in [v[0] for v in vistos]:
                    vistos.append((tid, nome, pesq))
        if not vistos:
            linhas += ["Nenhuma tabela encontrada pelo nome.", ""]
            continue
        for tid, nome, pesq in vistos[:25]:
            nv, _ = niveis(tid, get)
            tem6 = "N6 sim" if nv and "N6" in nv else ("N6 não" if nv is not None else "níveis não consultados")
            linhas.append(f"- **{tid}** · {nome} · _{pesq}_ · {tem6}")
        linhas.append("")
    destino = saida or (RAIZ / "docs" / "tabelas_ibge_candidatas.md")
    Path(destino).write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("gravado:", destino)


if __name__ == "__main__":
    sys.exit(main())
