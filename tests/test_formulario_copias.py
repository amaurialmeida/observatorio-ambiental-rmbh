"""Formulário por cidade: município travado, código de controle e alerta de cópia entre cidades."""
import importlib.util
import sys
from io import BytesIO

from pypdf import PdfReader

from conftest import RAIZ
from ormbh import formulario, prefeituras
from ormbh.prefeituras import montar_registro, possiveis_copias, validar_controle


def _campos(pdf):
    return PdfReader(BytesIO(pdf)).get_fields()


def test_pdf_por_cidade_trava_municipio_e_traz_controle():
    f = _campos(formulario.pdf_formulario("Betim"))
    assert f["municipio"]["/V"] == "Betim" and int(f["municipio"]["/Ff"]) & 1   # bit 1 = somente leitura
    assert f["controle"]["/V"] == "3106705-Betim" and int(f["controle"]["/Ff"]) & 1


def test_pdf_em_branco_continua_com_lista_de_municipios():
    f = _campos(formulario.pdf_formulario())
    assert "controle" not in f and f["municipio"]["/Opt"]


def test_municipio_invalido_nao_gera_pdf():
    try:
        formulario.pdf_formulario("Cidade Inventada")
    except ValueError:
        return
    raise AssertionError("deveria recusar")


def test_controle_recusa_municipio_trocado():
    ok, motivo = validar_controle({"municipio": "Betim", "controle": "3106200-Belo Horizonte"})
    assert not ok and "não bate" in motivo
    assert validar_controle({"municipio": "Betim", "controle": "3106705-Betim"})[0]
    ok, motivo = validar_controle({"municipio": "Betim"})   # formulário em branco
    assert ok and "sem código de controle" in motivo


def _reg(nome, **campos):
    return {"municipio": nome, "campos": campos}


def test_detecta_cidade_copiada_de_outra():
    bh = _reg("Belo Horizonte", viaturas=40, barcos=3, geradores=12, sirenes=20, abrigos_n=15, plano_contingencia="Sim", orgao="COMDEC BH")
    betim_copia = _reg("Betim", viaturas=40, barcos=3, geradores=12, sirenes=20, abrigos_n=15, plano_contingencia="Sim", orgao="COMDEC Betim")
    contagem = _reg("Contagem", viaturas=9, barcos=0, geradores=2, sirenes=4, abrigos_n=3, plano_contingencia="Sim")
    achados = possiveis_copias({r["municipio"]: r for r in (bh, betim_copia, contagem)})
    assert [(a, b) for a, b, _ in achados] == [("Belo Horizonte", "Betim")]


def test_nao_acusa_quem_preencheu_pouco():
    a = _reg("Sarzedo", viaturas=2, sirenes=1)
    b = _reg("Ibirité", viaturas=2, sirenes=1)
    assert possiveis_copias({"Sarzedo": a, "Ibirité": b}) == []


def test_importador_recusa_copia_e_arquivo_adulterado(tmp_path, monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location("importar", RAIZ / "scripts" / "importar_formularios.py")
    imp = importlib.util.module_from_spec(spec)
    sys.modules["importar"] = imp
    spec.loader.exec_module(imp)
    monkeypatch.setattr(imp, "PASTA", tmp_path / "gravados")
    monkeypatch.setattr(imp, "caminho", lambda n: tmp_path / "gravados" / f"{n}.json")
    monkeypatch.setattr(imp, "carregar_todos", lambda: {})

    base = {"viaturas": "40", "barcos": "3", "geradores": "12", "sirenes": "20", "abrigos_n": "15", "plano_contingencia": "Sim"}
    def lido(nome, controle, **extra):
        return {"municipio": nome, "controle": controle, **base, **extra}
    pasta = tmp_path / "pdfs"
    pasta.mkdir()
    for n in ("a.pdf", "b.pdf", "c.pdf"):
        (pasta / n).write_bytes(b"%PDF")
    lidos = {
        "a.pdf": lido("Belo Horizonte", "3106200-Belo Horizonte"),
        "b.pdf": lido("Betim", "3106705-Betim"),                    # mesmas respostas de BH: cópia
        "c.pdf": lido("Contagem", "3106200-Belo Horizonte", viaturas="9"),   # município trocado, controle de BH
    }
    monkeypatch.setattr(imp, "ler_pdf", lambda arq: lidos[arq.name])
    imp.main(pasta, aplicar=True)
    saida = capsys.readouterr().out
    assert "RECUSADO  c.pdf" in saida
    assert "ALERTA DE CÓPIA" in saida
    assert "NÃO GRAVA  Belo Horizonte" in saida and "NÃO GRAVA  Betim" in saida
    assert not (tmp_path / "gravados").exists() or not list((tmp_path / "gravados").glob("*.json"))
