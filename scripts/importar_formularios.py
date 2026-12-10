"""Lê os formulários PDF preenchidos pelas prefeituras e grava data/prefeituras/<município>.json.

Uso (na raiz do repositório):
    python scripts/importar_formularios.py pasta_com_pdfs/            # mostra o que importaria
    python scripts/importar_formularios.py pasta_com_pdfs/ --aplicar  # grava os arquivos
    (--aceitar-copias grava mesmo com alerta de cópia, depois de você conferir)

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

from ormbh.prefeituras import PASTA, ROTULOS, caminho, carregar_todos, montar_registro, possiveis_copias, validar_controle  # noqa: E402


def ler_pdf(arq):
    campos = PdfReader(str(arq)).get_fields() or {}
    return {nome: (info.get("/V") if isinstance(info, dict) else None) for nome, info in campos.items()}


def main(pasta, aplicar=False, aceitar_copias=False):
    pdfs = sorted(Path(pasta).glob("*.pdf"))
    if not pdfs:
        print("Nenhum PDF encontrado em", pasta)
        return 1
    validos = {}   # município -> (registro, arquivo)
    for arq in pdfs:
        try:
            valores = ler_pdf(arq)
            ok, motivo = validar_controle(valores)
            if not ok:
                print(f"RECUSADO  {arq.name}: {motivo}")
                continue
            reg = montar_registro(valores)
        except Exception as e:  # PDF corrompido ou sem formulário
            print(f"ERRO  {arq.name}: {e}")
            continue
        if reg is None:
            print(f"IGNORADO  {arq.name}: município não selecionado ou fora da lista dos 50")
            continue
        if motivo:
            print(f"ATENÇÃO  {arq.name}: {motivo}")
        if reg["municipio"] in validos:
            print(f"ATENÇÃO  {arq.name}: segundo arquivo de {reg['municipio']}; vale o último ({validos[reg['municipio']][1].name} foi substituído)")
        reg["importado_em"] = date.today().isoformat()
        validos[reg["municipio"]] = (reg, arq)

    # cópia de uma cidade em outra: compara os novos entre si e com o que já está gravado
    todos = {n: r for n, (r, _) in validos.items()}
    ja_gravados = {n: r for n, r in carregar_todos().items() if n not in todos}
    copias = possiveis_copias({**ja_gravados, **todos})
    suspeitos = set()
    for a, b, frac in copias:
        print(f"ALERTA DE CÓPIA  {a} e {b}: {int(frac * 100)}% dos campos numéricos idênticos. Confira com as prefeituras.")
        suspeitos.update(x for x in (a, b) if x in todos)

    gravados = 0
    for nome, (reg, arq) in sorted(validos.items()):
        n, total = len(reg["campos"]), len(ROTULOS) - 2
        if nome in suspeitos and not aceitar_copias:
            print(f"NÃO GRAVA  {nome}: suspeita de cópia (use --aceitar-copias depois de conferir)  ({arq.name})")
            continue
        print(f"{'GRAVA ' if aplicar else 'OK    '} {nome}: {n} campos preenchidos de {total}  ({arq.name})")
        if aplicar:
            PASTA.mkdir(parents=True, exist_ok=True)
            caminho(nome).write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
        gravados += 1
    print(f"\n{gravados} de {len(pdfs)} formulário(s) aceitos." + ("" if aplicar else " Use --aplicar para gravar."))
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(args[0], "--aplicar" in sys.argv, "--aceitar-copias" in sys.argv))
