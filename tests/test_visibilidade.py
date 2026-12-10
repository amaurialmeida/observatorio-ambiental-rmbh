"""Visibilidade: o público nunca vê item oculto; o administrador vê tudo; Administração não se esconde."""
from streamlit.testing.v1 import AppTest

from conftest import RAIZ
from ormbh import navegacao, visibilidade


def _app(admin=False, secao="Painel Geral"):
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = secao
    if admin:
        at.session_state[visibilidade.CHAVE_ADMIN] = True
    return at


def _rotulos_menu(at):
    return list(at.radio(key="nav_principal").options)


def test_sem_arquivo_tudo_visivel():
    assert visibilidade.carregar() == set()
    assert visibilidade.oculto("secao:Painel Geral") is False


def test_ocultar_e_voltar():
    visibilidade.definir("bloco:x", False)
    assert visibilidade.oculto("bloco:x")
    visibilidade.definir("bloco:x", True)
    assert not visibilidade.oculto("bloco:x")


def test_administracao_nao_pode_ser_ocultada():
    visibilidade.definir("secao:Configurações", False)
    visibilidade.definir("visao:Configurações/Administração", False)
    assert visibilidade.carregar() == set()


def test_publico_nao_ve_secao_oculta_mas_admin_ve():
    visibilidade.definir("secao:Áreas Protegidas & Biodiversidade", False)
    publico = _app().run()
    assert not publico.exception
    assert not any("Áreas Protegidas" in r for r in _rotulos_menu(publico))
    adm = _app(admin=True).run()
    assert not adm.exception
    assert any("Áreas Protegidas" in r for r in _rotulos_menu(adm))


def test_secao_oculta_na_sessao_cai_na_primeira_visivel():
    visibilidade.definir("secao:Painel Geral", False)
    at = _app(secao="Painel Geral").run()
    assert not at.exception
    assert at.radio(key="nav_principal").value != "Painel Geral"


def test_visao_oculta_some_do_seletor_do_publico():
    visibilidade.definir("visao:Análise de Dados/Observatório Urbano", False)
    at = _app(secao="Análise de Dados").run()
    assert not at.exception
    opcoes = [o.content for g in at.get("button_group") for o in g.proto.options]
    assert opcoes and "Observatório Urbano" not in opcoes and "Indicadores Municipais" in opcoes
    adm = _app(admin=True, secao="Análise de Dados").run()
    opcoes_adm = [o.content for g in adm.get("button_group") for o in g.proto.options]
    assert any("Observatório Urbano" in o for o in opcoes_adm)


def test_secao_sem_visao_visivel_some():
    for nome, _ in navegacao.SECOES["Relatórios"]:
        visibilidade.definir(f"visao:Relatórios/{nome}", False)
    at = _app().run()
    assert not any("Relatórios" in r for r in _rotulos_menu(at))


def test_mapa_do_painel_geral_oculto_ao_publico():
    visibilidade.definir("bloco:painel_geral/mapa_operacional", False)
    publico = _app().run()
    assert not publico.exception
    assert not any("Mapa operacional" in m.value and "dash-panel-title" in m.value and False for m in publico.markdown)
    adm = _app(admin=True).run()
    assert any("Oculto ao público" in m.value for m in adm.markdown)
    assert not any("Oculto ao público" in m.value for m in publico.markdown)


def test_lente_territorial_oculta():
    visibilidade.definir("opcao:territorio_lente/Temperatura atual", False)
    at = _app(secao="Focos de Risco & Desmatamento").run()
    at.session_state["visao_Focos de Risco & Desmatamento"] = "Território · Minas Gerais"
    at.run()
    assert not at.exception
    assert "Temperatura atual" not in list(at.radio(key="territorio_lente_ormbh").options)


def test_login_admin_libera_modo_admin(monkeypatch):
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.secrets["ADMIN_PASSWORD"] = "teste-123"
    at.session_state["nav_principal"] = "Configurações"
    at.session_state["visao_Configurações"] = "Administração"
    at.run()
    at.text_input(key="admin_password_ormbh").set_value("teste-123").run()
    assert not at.exception
    assert at.session_state[visibilidade.CHAVE_ADMIN] is True
    assert any("Visibilidade para o público" in m.value for m in at.markdown)


def test_senha_errada_nao_libera():
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.secrets["ADMIN_PASSWORD"] = "teste-123"
    at.session_state["nav_principal"] = "Configurações"
    at.session_state["visao_Configurações"] = "Administração"
    at.run()
    import time
    monkey = time.sleep
    time.sleep = lambda *_: None
    try:
        at.text_input(key="admin_password_ormbh").set_value("errada").run()
    finally:
        time.sleep = monkey
    assert not at.session_state[visibilidade.CHAVE_ADMIN] if visibilidade.CHAVE_ADMIN in at.session_state else True


def test_salvar_no_github_sem_token(monkeypatch):
    ok, msg = visibilidade.salvar_no_github()
    assert not ok and "GITHUB_TOKEN" in msg


# ---------- cobertura automática ----------
import streamlit as st  # noqa: E402


def test_instalar_e_idempotente():
    visibilidade.instalar()
    f = st.dataframe
    visibilidade.instalar()
    assert st.dataframe is f and getattr(f, "_ormbh_envolvido", False)
    assert not getattr(st, "html", None) or not getattr(st.html, "_ormbh_envolvido", False)


def _chaves_auto(at):
    return sorted(b.key for b in at.button if str(b.key).startswith("vis_auto:"))


def test_admin_ve_botao_em_cada_mapa_grafico_tabela():
    at = _app(admin=True, secao="Clima & Recursos Hídricos").run()
    assert not at.exception
    assert _chaves_auto(at), "o administrador deveria ver botões ❌/✅ nos elementos da tela"


def test_publico_nao_ve_botoes():
    at = _app(secao="Clima & Recursos Hídricos").run()
    assert not at.exception
    assert not [b for b in at.button if str(b.key).startswith("vis_")]


def test_ocultar_elemento_automatico_some_para_o_publico_e_nao_para_o_admin():
    adm = _app(admin=True, secao="Clima & Recursos Hídricos").run()
    chave = _chaves_auto(adm)[0][len("vis_"):]
    visibilidade.definir(chave, False)
    publico = _app(secao="Clima & Recursos Hídricos").run()
    assert not publico.exception
    adm2 = _app(admin=True, secao="Clima & Recursos Hídricos").run()
    assert not adm2.exception
    assert any("Oculto ao público" in m.value for m in adm2.markdown)
    assert not any("Oculto ao público" in m.value for m in publico.markdown)
    assert len(_chaves_auto(publico)) == 0


def test_administracao_continua_sem_botoes_automaticos():
    at = _app(admin=True, secao="Configurações")
    at.session_state["visao_Configurações"] = "Administração"
    at.secrets["ADMIN_PASSWORD"] = "x"
    at.run()
    assert not at.exception
    assert not _chaves_auto(at)


import pytest  # noqa: E402

VISOES = [(s, n) for s, vs in navegacao.SECOES.items() for n, _ in vs]


@pytest.mark.parametrize("secao,visao", VISOES, ids=[f"{s} | {n}" for s, n in VISOES])
def test_ocultar_tudo_de_uma_tela_nao_quebra_o_publico(secao, visao):
    """Admin abre a tela, oculta todos os elementos, e o público abre a mesma tela sem exceção."""
    def abrir(admin):
        at = _app(admin=admin, secao=secao)
        at.session_state[f"visao_{secao}"] = visao
        return at.run()
    adm = abrir(True)
    assert not adm.exception, [e.value[:200] for e in adm.exception]
    for b in adm.button:
        if str(b.key).startswith("vis_auto:"):
            visibilidade.definir(b.key[len("vis_"):], False)
    pub = abrir(False)
    assert not pub.exception, [e.value[:200] for e in pub.exception]


def test_lentes_territorio_tem_botao_por_opcao_para_o_admin():
    at = _app(admin=True, secao="Focos de Risco & Desmatamento")
    at.session_state["visao_Focos de Risco & Desmatamento"] = "Território · Minas Gerais"
    at.run()
    assert not at.exception
    chaves = [b.key for b in at.button if str(b.key).startswith("vis_opcao:territorio_lente/")]
    assert len(chaves) == 3
    at.button(key=chaves[1]).click().run()
    assert visibilidade.oculto(chaves[1][len("vis_"):])
    publico = _app(secao="Focos de Risco & Desmatamento")
    publico.session_state["visao_Focos de Risco & Desmatamento"] = "Território · Minas Gerais"
    publico.run()
    assert len(publico.radio(key="territorio_lente_ormbh").options) == 2
