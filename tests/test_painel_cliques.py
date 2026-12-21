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


def test_niveis_sem_emoji_colorido_e_com_cor_na_celula():
    import pandas as pd
    from ormbh import risco
    for emoji in ("🟢", "🟡", "🟠", "🔴"):
        assert emoji not in " ".join(risco.SELOS)
    df = pd.DataFrame({"Prioridade": ["Baixo", "Atenção", "Alto", "Crítico", "—"]})
    html = risco.estilo_niveis(df, ["Prioridade"]).to_html()
    assert html.count("background-color") >= 4
    assert "&#9679;" in risco.legenda_niveis_html()


def test_tela_risco_e_saude_das_fontes_abrem_sem_erro():
    for secao in ("Risco & Vulnerabilidade",):
        at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60)
        at.session_state["nav_principal"] = secao
        at.run()
        assert not at.exception, at.exception


def test_mapa_de_fronteiras_tem_botao_de_camadas_recolhido_e_nomes(monkeypatch):
    import json
    from conftest import _malhas_falsas
    from ormbh import malhas
    monkeypatch.setattr(malhas, "carregar_malhas_50", _malhas_falsas)
    mapa, presentes, total = malhas.mapa_fronteiras()
    html = mapa.get_root().render()
    assert presentes > 0
    for nome in ("Nomes dos municípios", "Fronteiras dos municípios", "True color / imagem de satélite", "OpenStreetMap"):
        assert json.dumps(nome) in html, nome
    assert '"collapsed": true' in html
    assert html.count("L.control.layers") == 1
    assert "text-shadow" in html and html.count("Belo Horizonte") >= 3  # nome escrito no mapa, além do balão e do aviso


def test_clique_no_ranking_marca_o_botao_de_chuva_nos_botoes_de_camada():
    from streamlit.testing.v1 import AppTest
    from pathlib import Path
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=180).run()
    botoes = [b for b in at.button if str(b.key).startswith("rank_")]
    assert botoes
    botoes[0].click().run()
    assert not at.exception, [e.value[:300] for e in at.exception]
    assert at.session_state["mapa_op_camada"] == "Chuva"
    assert any(g.value == "Chuva" for g in at.get("button_group"))
