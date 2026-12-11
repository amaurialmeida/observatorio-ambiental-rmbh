"""Abre TODAS as telas do menu e exige que nenhuma levante exceção (fontes simuladas)."""
import pytest
from streamlit.testing.v1 import AppTest

from conftest import RAIZ
from ormbh import navegacao

VISOES = [(s, n) for s, vs in navegacao.SECOES.items() for n, _ in vs]


@pytest.mark.parametrize("secao,visao", VISOES, ids=[f"{s} | {n}" for s, n in VISOES])
def test_tela_abre_sem_erro(secao, visao):
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = secao
    at.session_state[f"visao_{secao}"] = visao
    at.run()
    assert not at.exception, [e.value[:200] for e in at.exception]


def test_painel_geral_nao_mostra_numeros_inventados():
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.run()
    html = " ".join(m.value for m in at.markdown)
    for inventado in ("196", "220", "142", "82%"):
        assert f'dash-value">{inventado}' not in html


def test_dados_e_fontes_padrao_creditos():
    from streamlit.testing.v1 import AppTest
    import ormbh.paginas.fontes as f
    from ormbh.paginas import fontes
    assert not hasattr(fontes, "importar_dados_externos")
    html = f._html_fontes() + f._html_rodape()
    for termo in ("IBGE", "INMET", "MAPBIOMAS", "ATLAS DIGITAL", "Portfólio", "MIT", "CC BY 4.0", "199"):
        assert termo in html
