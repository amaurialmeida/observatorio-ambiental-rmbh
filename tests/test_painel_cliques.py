"""Painel Geral: ranking e fatores abrem o mapa certo; ícones sem emoji recente."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parent.parent


def _app():
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60)
    at.session_state["nav_principal"] = "Painel Geral"
    return at.run()


def test_clicar_no_ranking_troca_para_chuva_e_destaca_a_cidade():
    at = _app()
    assert not at.exception, at.exception
    botoes = [b for b in at.button if b.key and b.key.startswith("rank_")]
    assert botoes, "o ranking devia ter botões"
    cidade = botoes[0].key.removeprefix("rank_")
    botoes[0].click().run()
    assert not at.exception, at.exception
    assert at.session_state["mapa_op_camada"] == "Chuva"
    assert at.session_state["mapa_op_cidade"] == cidade


def test_clicar_em_fator_abre_o_mapa_do_fator():
    at = _app()
    esperado = {"fator_Dengue": "Dengue", "fator_Ar": "Ar", "fator_Queimadas": "Queimadas", "fator_Chuva": "Chuva"}
    for chave, camada in esperado.items():
        b = next(b for b in at.button if b.key == chave)
        b.click().run()
        assert not at.exception, at.exception
        assert at.session_state["mapa_op_camada"] == camada
        assert at.session_state["mapa_op_cidade"] is None


def test_icones_nao_usam_emoji_que_o_windows_10_nao_tem():
    from ormbh import mapa_operacional as m, risco
    texto = " ".join(m.ROTULO_CAMADA.values()) + " ".join(m.ROTULO_BASE.values()) + risco.TEXTO_LIMIARES
    for emoji in ("🦟", "🧪", "🧊", "🌡"):
        assert emoji not in texto


def test_mapa_3d_com_nomes_nao_quebra():
    at = _app()
    at.toggle(key="mapa_op_3d").set_value(True).run()
    assert not at.exception, at.exception
    at.toggle(key="mapa_op_bolhas").set_value(True).run()
    assert not at.exception, at.exception
