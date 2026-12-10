"""Gera o formulário PDF editável para as prefeituras.

Uso (na raiz do repositório):
    python scripts/gerar_formulario.py               # formulário em branco (docs/formulario_municipio.pdf)
    python scripts/gerar_formulario.py --cidade Betim   # um formulário travado para a cidade
    python scripts/gerar_formulario.py --todas       # 50 arquivos em docs/formularios/ (um por cidade)
Requer: reportlab (pip install reportlab). Não é necessário para o app: a página "Informado pelo município" gera o PDF na hora.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ormbh.config import MUNICIPIOS_TODOS  # noqa: E402
from ormbh.fichas import slug  # noqa: E402
from ormbh.formulario import pdf_formulario  # noqa: E402


def main(args):
    docs = RAIZ / "docs"
    if "--todas" in args:
        pasta = docs / "formularios"
        pasta.mkdir(parents=True, exist_ok=True)
        for nome in sorted(MUNICIPIOS_TODOS.values()):
            (pasta / f"formulario_{slug(nome)}.pdf").write_bytes(pdf_formulario(nome))
        print("gerados 50 formulários em", pasta)
    elif "--cidade" in args:
        nome = args[args.index("--cidade") + 1]
        saida = docs / f"formulario_{slug(nome)}.pdf"
        saida.write_bytes(pdf_formulario(nome))
        print("gerado:", saida)
    else:
        saida = docs / "formulario_municipio.pdf"
        saida.write_bytes(pdf_formulario())
        print("gerado:", saida)


if __name__ == "__main__":
    main(sys.argv[1:])
