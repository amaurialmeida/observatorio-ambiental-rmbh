"""Lê os formulários PDF preenchidos pelas prefeituras e grava data/prefeituras/<município>.json.

Uso (na raiz do repositório):
    python scripts/importar_formularios.py pasta_com_pdfs/            # mostra o que importaria
    python scripts/importar_formularios.py pasta_com_pdfs/ --aplicar  # grava os arquivos

Requer: pypdf (pip install pypdf). Nome, e-mail e telefone do responsável NÃO são gravados (o repositório é público).
Revise cada registro antes de publicar: o valor entra no painel com a etiqueta "Informado pelo município".
"""
import json
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from pypdf import PdfReader  # noqa: E402

from ormbh.prefeituras import PASTA, ROTULOS, caminho, montar_registro  # noqa: E402


def ler_pdf(arq):
    campos = PdfReader(str(arq)).get_fields() or {}
    return {nome: (info.get("/V") if isinstance(info, dict) else None) for nome, info in campos.items()}


def main(pasta, aplicar=False):
    pdfs = sorted(Path(pasta).glob("*.pdf"))
    if not pdfs:
        print("Nenhum PDF encontrado em", pasta)
        return 1
    ok = 0
    for arq in pdfs:
        try:
            reg = montar_registro(ler_pdf(arq))
        except Exception as e:  # PDF corrompido ou sem formulário
            print(f"ERRO  {arq.name}: {e}")
            continue
        if reg is None:
            print(f"IGNORADO  {arq.name}: município não selecionado ou fora da lista dos 50")
            continue
        reg["importado_em"] = date.today().isoformat()
        n, total = len(reg["campos"]), len(ROTULOS) - 2
        print(f"{'GRAVA ' if aplicar else 'OK    '} {reg['municipio']}: {n} campos preenchidos de {total}  ({arq.name})")
        if aplicar:
            PASTA.mkdir(parents=True, exist_ok=True)
            caminho(reg["municipio"]).write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
        ok += 1
    print(f"\n{ok} de {len(pdfs)} formulário(s) válidos." + ("" if aplicar else " Use --aplicar para gravar."))
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(args[0], "--aplicar" in sys.argv))
