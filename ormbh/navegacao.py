"""Mapa de navegação do menu verde: 9 seções do novo layout + Previsão El Niño.

Nada foi removido: cada seção tem um seletor que mostra UMA visão por vez (só a escolhida é executada,
o que evita consultar todas as fontes a cada clique). Para mover uma página de seção, mova a linha
("Nome da visão", função).
"""
import streamlit as st

from . import saude, visibilidade
from .paginas import (alertas, antes_depois, caderno, cidades, chuva, el_nino, fontes, gestao_geo, gestao_riscos, historico_risco, indicadores, informado, mapa, mapas,
                      monitoramento, observado as observado_pg, panorama, panorama_dados, relatorio, resumo_diario, risco, saude_fontes, satelites, urbano)

SECOES = {
    "Painel Geral": [
        ("Painel Geral", panorama.render),
        ("Dados municipais", panorama_dados.render),
    ],
    "Alertas Oficiais": [("Avisos do INMET · 50 cidades", alertas.render)],
    "Monitoramento Territorial": [
        ("Mapa de Cidades", cidades.render),
        ("Mapa Hexagonal", mapa.render),
    ],
    "Risco & Vulnerabilidade": [("Painel de Risco", risco.render)],
    "Gestão de Riscos": [
        ("Situação agora", gestao_riscos.situacao),
        ("Observado agora", observado_pg.render),
        ("Registro de riscos", gestao_riscos.registro),
        ("Áreas de risco", gestao_geo.areas_de_risco),
        ("Histórico de risco", historico_risco.render),
        ("Exposição de trajeto", gestao_geo.trajeto),
        ("Focos agrupados (DBSCAN)", gestao_geo.focos_agrupados),
        ("Prepare-se & Contatos", gestao_riscos.prepare_se),
    ],
    "Focos de Risco & Desmatamento": [
        ("Território · Minas Gerais", satelites.territorio),
        ("Central de Satélites", satelites.render),
        ("Antes e depois · Sentinel-2", antes_depois.render),
    ],
    "Clima & Recursos Hídricos": [
        ("Chuva & Trovão", chuva.render),
        ("Temperatura · Mapa de calor", mapas.calor),
        ("Monitoramento em Tempo Real", monitoramento.render),
    ],
    "Previsão El Niño": [("Previsão El Niño 2026–2027", el_nino.render)],
    "Áreas Protegidas & Biodiversidade": [("True Color", mapas.true_color)],
    "Análise de Dados": [
        ("Indicadores Municipais", indicadores.render),
        ("Observatório Urbano", urbano.render),
        ("Informado pelo município", informado.render),
    ],
    "Relatórios": [
        ("Resumo diário", resumo_diario.render),
        ("Notícias RMBH + Colar", caderno.noticias),
        ("Caderno de Eventos", caderno.render),
        ("Exportar relatório (PDF)", relatorio.render),
    ],
    "Configurações": [
        ("Dados e Fontes", fontes.render),
        ("Saúde das fontes", saude_fontes.render),
        ("Administração", caderno.administracao),
    ],
}

RODAPE = {}
ICONES = {
    "Painel Geral": "📌",
    "Alertas Oficiais": "🔔",
    "Monitoramento Territorial": "🗺️",
    "Risco & Vulnerabilidade": "🚨",
    "Gestão de Riscos": "🛡️",
    "Focos de Risco & Desmatamento": "🛰️",
    "Clima & Recursos Hídricos": "🌦️",
    "Previsão El Niño": "🌊",
    "Áreas Protegidas & Biodiversidade": "🌿",
    "Análise de Dados": "📊",
    "Relatórios": "📄",
    "Configurações": "⚙️",
}


# Nome mostrado no menu. As chaves (nomes internos) não mudam, para não perder o que o admin já ocultou ou configurou.
NOMES_EXIBIDOS = {
    "Risco & Vulnerabilidade": "Painel de Risco Integrado",
    "Gestão de Riscos": "Preparação & Resposta",
    "Focos de Risco & Desmatamento": "Olhar de Satélite",
    "Clima & Recursos Hídricos": "Chuva, Calor & Tempo Real",
    "Previsão El Niño": "Monitor El Niño 2026-27",
    "Relatórios": "Boletins & Relatórios",
}


def _rotulo(nome):
    return f"{ICONES.get(nome, '')}  {NOMES_EXIBIDOS.get(nome, nome)}".strip()


def _secao_aparece(nome):
    """Seção visível ao público: não oculta e com ao menos uma visão visível."""
    if visibilidade.eh_admin():
        return True
    if not visibilidade.aparece(f"secao:{nome}"):
        return False
    return any(visibilidade.aparece(f"visao:{nome}/{v}") for v, _ in SECOES[nome])


def _secoes_visiveis():
    return [n for n in SECOES if _secao_aparece(n)] or ["Configurações"]


def _rotulo_admin(nome):
    sufixo = " (oculta)" if visibilidade.eh_admin() and visibilidade.oculto(f"secao:{nome}") else ""
    return _rotulo(nome) + sufixo


def menu():
    principais = _secoes_visiveis()
    if st.session_state.get("nav_principal") not in principais:
        st.session_state.pop("nav_principal", None)
    st.radio("Navegação", principais, format_func=_rotulo_admin, key="nav_principal")
    return principais


def menu_rodape():
    return None


def secao_ativa():
    atual = st.session_state.get("nav_principal") or "Painel Geral"
    return atual if atual in _secoes_visiveis() else _secoes_visiveis()[0]


def exibir(secao, *argumentos):
    """Mostra o seletor de visões da seção e executa só a visão escolhida."""
    todas = SECOES.get(secao, SECOES["Painel Geral"])
    admin = visibilidade.eh_admin()
    visoes = [(n, f) for n, f in todas if visibilidade.aparece(f"visao:{secao}/{n}")] or todas[:1]
    nomes = [n for n, _ in visoes]

    def fmt(n):
        return f"{n} (oculta)" if admin and visibilidade.oculto(f"visao:{secao}/{n}") else n

    if len(visoes) > 1:
        try:
            escolha = st.segmented_control("Visão", nomes, default=nomes[0], key=f"visao_{secao}", format_func=fmt,
                                           label_visibility="collapsed")
        except Exception:
            escolha = st.radio("Visão", nomes, horizontal=True, key=f"visao_radio_{secao}", format_func=fmt,
                               label_visibility="collapsed")
        escolha = escolha or nomes[0]
    else:
        escolha = nomes[0]
    if admin:
        with st.expander("Visibilidade desta seção e visão (administrador)", icon=":material/visibility:"):
            visibilidade.botao(f"secao:{secao}", "a seção inteira")
            visibilidade.botao(f"visao:{secao}/{escolha}", f"a visão “{escolha}”")
    visibilidade.instalar()
    visibilidade.iniciar_contexto(secao, escolha)
    if admin and f"visao:{secao}/{escolha}" not in visibilidade.PROTEGIDOS:
        visibilidade.chave_botoes_inline()
    aviso = st.empty()  # preenchido depois da visão, quando já se sabe quais fontes responderam
    try:
        dict(visoes)[escolha](*argumentos)
    finally:
        visibilidade.encerrar_contexto()
    with aviso.container():
        saude.aviso_fontes()
    saude.rodape()
