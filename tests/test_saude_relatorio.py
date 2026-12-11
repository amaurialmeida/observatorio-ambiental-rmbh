"""Saúde das fontes, horário de Brasília e relatório em PDF."""
import datetime as dt
from io import BytesIO

import pytest
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

from conftest import RAIZ, Resp, falso_get
from ormbh import relatorio, saude
from ormbh.alertas import buscar_avisos
from ormbh.fichas import carregar_ficha
from ormbh.risco import buscar_ar, buscar_chuva, buscar_dengue

UTC = dt.timezone.utc


def _texto(pdf):
    return " ".join(p.extract_text() for p in PdfReader(BytesIO(pdf)).pages)


def test_hora_brasilia_nao_usa_relogio_do_servidor():
    assert saude.hora_br(dt.datetime(2026, 12, 10, 15, 30, tzinfo=UTC)) == "10/12/2026 12:30"
    assert saude.hora_br(dt.datetime(2026, 12, 10, 2, 5, tzinfo=UTC), com_data=False) == "23:05"
    assert saude.hora_br(None) == "—"


def test_estado_das_fontes():
    saude.limpar()
    assert saude.estado("chuva")[0] == "sem_consulta"
    saude.registrar("chuva", True)
    assert saude.estado("chuva")[0] == "ok"
    saude.registrar("chuva", False, "Timeout")
    assert saude.estado("chuva")[0] == "reserva"
    saude.registrar("dengue", False, "Timeout")
    assert saude.estado("dengue")[0] == "falha"
    saude.registrar("chuva", True)
    assert saude.estado("chuva")[0] == "ok"


def test_com_reserva_registra_sucesso_e_falha():
    from ormbh.risco import com_reserva
    saude.limpar()
    com_reserva("teste_ok", lambda: 1)
    assert saude.estado("teste_ok")[0] == "ok"

    def quebra():
        raise ValueError("x")
    com_reserva("teste_falha", quebra)
    assert saude.estado("teste_falha")[0] == "falha"


def test_testar_fontes_com_rede_falsa():
    saude.limpar()
    def get(url, params=None, **_):
        if "dengue" in url:
            raise TimeoutError("lento")
        return Resp({})
    res = {r["chave"]: r for r in saude.testar_fontes(get)}
    assert res["chuva"]["ok"] and res["ar"]["ok"] and res["avisos_inmet"]["ok"]
    assert not res["dengue"]["ok"] and res["dengue"]["mensagem"] == "TimeoutError"
    assert saude.estado("dengue")[0] == "falha"


def test_rodape_aparece_em_toda_tela_e_fala_de_brasilia():
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Relatórios"
    at.run()
    assert not at.exception
    assert any("horário de Brasília" in c.value for c in at.caption)


@pytest.fixture
def dados():
    chuva = buscar_chuva(falso_get)
    dengue = buscar_dengue(falso_get)
    ar = buscar_ar(falso_get)
    avisos = buscar_avisos(falso_get)
    return chuva, dengue, ar, avisos


def test_pdf_municipio_completo(dados):
    chuva, dengue, ar, avisos = dados
    horas = {"chuva": saude.agora(), "dengue": saude.agora()}
    pdf = relatorio.pdf_municipio("Belo Horizonte", carregar_ficha("Belo Horizonte"), chuva, dengue, ar, {"Belo Horizonte": {"n": 4}}, avisos, horas)
    t = _texto(pdf)
    assert pdf[:4] == b"%PDF"
    assert "Belo Horizonte" in t and "Limiares em validação" in t and "Não substitui os avisos oficiais" in t
    assert "horário de Brasília" in t and "2.315.560" in t
    assert "Perigo" in t  # aviso do INMET simulado cobre BH


def test_pdf_nao_inventa_quando_fonte_cai():
    pdf = relatorio.pdf_municipio("Betim", carregar_ficha("Betim"), None, None, None, None, None, {})
    t = _texto(pdf)
    assert t.count("fonte indisponível") >= 4
    assert "ausência de avisos" in t or "NÃO" in t.upper()
    assert "0,0 mm" not in t and " 0 mm" not in t.replace("100 mm","")


def test_pdf_geral_50_cidades(dados):
    chuva, dengue, ar, avisos = dados
    from ormbh.config import MUNICIPIOS_TODOS
    nomes = sorted(MUNICIPIOS_TODOS.values())
    pdf = relatorio.pdf_geral(nomes, chuva, dengue, ar, None, avisos, {})
    t = _texto(pdf)
    assert "50 municípios" in t and "Sarzedo" in t and "Vespasiano" in t
    assert t.count("Brumadinho") >= 1


def test_tela_exportar_gera_pdf():
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Relatórios"
    at.session_state["visao_Relatórios"] = "Exportar relatório (PDF)"
    at.run()
    assert not at.exception
    at.button(key="relatorio_gerar").click().run()
    assert not at.exception, [e.value[:200] for e in at.exception]
    pdf, arquivo, alvo = at.session_state["relatorio_pdf"]
    assert pdf[:4] == b"%PDF" and arquivo.endswith(".pdf")


def test_pdf_tem_graficos_e_nao_preenche_semanas_sem_dado(dados):
    chuva, dengue, ar, avisos = dados
    bh = dict(dengue)
    bh["Betim"] = [{"inicio": dt.date(2026, 11, 1), "se": 202644, "casos": None, "casos_est": None, "inc": None, "nivel": None}]
    pdf = relatorio.pdf_municipio("Betim", carregar_ficha("Betim"), chuva, bh, ar, None, avisos, {})
    t = _texto(pdf)
    assert "Chuva diária" in t
    assert "Dengue · últimas semanas" not in t   # sem nenhum valor na série, não desenha gráfico
    pdf2 = relatorio.pdf_municipio("Contagem", carregar_ficha("Contagem"), chuva, dengue, ar, None, avisos, {})
    assert "Dengue · últimas semanas" in _texto(pdf2)


def test_relatorio_das_cidades_em_alto_ou_critico(dados):
    from ormbh.config import MUNICIPIOS_TODOS
    chuva, dengue, ar, avisos = dados
    nomes = sorted(MUNICIPIOS_TODOS.values())
    pdf, alvo = relatorio.pdf_prioritarias(nomes, carregar_ficha, chuva, dengue, ar, None, avisos, {})
    assert alvo and len(PdfReader(BytesIO(pdf)).pages) > len(alvo)
    assert all(relatorio.situacao(n, chuva, dengue, ar, None, avisos)["prioridade"] >= 2 for n in alvo)
    nada, vazio = relatorio.pdf_prioritarias(nomes, carregar_ficha, None, None, None, None, None, {})
    assert nada is None and vazio == []


def test_temperatura_do_mapa_aparece_na_saude_das_fontes():
    saude.limpar()
    saude.registrar_lote("temp", 50, 50)
    assert saude.estado("temp")[0] == "ok" and saude.estado("temp")[1]["detalhe"] == ""
    saude.registrar_lote("temp", 30, 50)
    assert saude.estado("temp")[0] == "ok" and "30 de 50" in saude.estado("temp")[1]["detalhe"]
    saude.limpar()
    saude.registrar_lote("temp", 0, 50)
    assert saude.estado("temp")[0] == "falha"


def test_abrir_mapa_registra_temperatura():
    import streamlit as st
    st.cache_data.clear()
    saude.limpar()
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Focos de Risco & Desmatamento"
    at.session_state["visao_Focos de Risco & Desmatamento"] = "Território · Minas Gerais"
    at.session_state["territorio_lente_ormbh"] = "Temperatura atual"
    at.run()
    assert not at.exception
    assert saude.estado("temp")[0] in ("ok", "falha")   # foi consultada: deixou de ser "ainda não consultada"
