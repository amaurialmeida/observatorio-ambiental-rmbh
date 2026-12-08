"""Converte fichas no formato antigo (com "nome.json": { ... }) para o formato v2 e valida as 50 fichas.

Uso (na raiz do repositório):
    python scripts/converter_fichas.py            # só mostra o que faria
    python scripts/converter_fichas.py --aplicar  # grava os arquivos convertidos
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ormbh.config import MUNICIPIOS, MUNICIPIOS_TODOS  # noqa: E402
from ormbh.fichas import slug  # noqa: E402
from ormbh.legado import converter_formato_antigo, eh_formato_antigo, ler_json_tolerante  # noqa: E402

PASTA = RAIZ / "data" / "municipios"


def main(aplicar=False):
    problemas = 0
    for codigo, nome in MUNICIPIOS_TODOS.items():
        arq = PASTA / f"{slug(nome)}.json"
        recorte = "RMBH" if codigo in MUNICIPIOS else "Colar"
        if not arq.exists():
            print(f"✗ {nome} ({recorte}): arquivo {arq.name} não existe"); problemas += 1; continue
        try:
            ficha = ler_json_tolerante(arq.read_text(encoding="utf-8"))
        except ValueError as erro:
            print(f"✗ {nome} ({recorte}): JSON ilegível ({erro})"); problemas += 1; continue
        antigo = eh_formato_antigo(ficha)
        if antigo:
            ficha = converter_formato_antigo(ficha)
        if str(ficha.get("codigo")) != codigo:
            print(f"✗ {nome}: código {ficha.get('codigo')} no arquivo ≠ {codigo} no config"); problemas += 1
        if antigo:
            print(f"↻ {nome} ({recorte}): formato antigo → v2 ({ficha.get('status')})")
            if aplicar:
                arq.write_text(json.dumps(ficha, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            print(f"✓ {nome} ({recorte}): {ficha.get('status', '?')}")
    print(f"\n{len(MUNICIPIOS_TODOS) - problemas} de {len(MUNICIPIOS_TODOS)} fichas OK" + ("" if aplicar else " (nada foi gravado; use --aplicar)"))
    return problemas


if __name__ == "__main__":
    sys.exit(1 if main("--aplicar" in sys.argv) else 0)
