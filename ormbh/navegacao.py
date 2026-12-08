"""Mapa de navegação: 7 seções no menu + 1 no rodapé, com as 16 páginas originais como visões internas.

Nada foi removido: cada seção tem um seletor que mostra UMA visão por vez (só a escolhida é executada,
o que evita consultar todas as fontes a cada clique).
"""
import streamlit as st

from .paginas import antes_depois, cidades, caderno, chuva, el_nino, fontes, indicadores, mapas, mapa, monitoramento, panorama, risco, satelites, urbano

# seção -> lista de (nome da visão, função). Todas recebem os mesmos 6 argumentos do app.
SECOES = {
    "Visão geral": [("Panorama Metropolitano", panorama.render)],
    "Painel de Risco": [("Painel de Risco", risco.render)],
    "Mapas": [
        ("Mapa Hexagonal", mapa.render),
        ("Mapa de Cidades", cidades.render),
        ("True Color", mapas.true_color),
        ("Território · Minas Gerais", satelites.territorio),
    ],
    "Municípios": [
        ("Observatório Urbano", urbano.render),
        ("Indicadores Municipais", indicadores.render),
    ],
    "Tempo e Satélites": [
        ("Chuva & Trovão", chuva.render),
        ("Temperatura · Mapa de calor", mapas.calor),
        ("Monitoramento em Tempo Real", monitoramento.render),
        ("Central de Satélites", satelites.render),
        ("Antes e depois · Sentinel-2", antes_depois.render),
    ],
    "Notícias e Eventos": [
        ("Notícias RMBH + Colar", caderno.noticias),
        ("Caderno de Eventos", caderno.render),
    ],
    "Previsão El Niño": [("Previsão El Niño 2026–2027", el_nino.render)],
}
RODAPE = {
    "Dados e Administração": [
        ("Dados e Fontes", fontes.render),
        ("Administração", caderno.administracao),
    ],
}
ICONES = {"Visão geral": "🌎", "Painel de Risco": "🚨", "Mapas": "🗺️", "Municípios": "🏙️",
          "Tempo e Satélites": "🛰️", "Notícias e Eventos": "📰", "Previsão El Niño": "🌊",
          "Dados e Administração": "⚙️"}


def _rotulo(nome):
    return f"{ICONES.get(nome, '')} {nome}".strip()


def _ao_escolher_principal():
    st.session_state["nav_rodape"] = None


def _ao_escolher_rodape():
    st.session_state["nav_principal"] = None


def menu():
    """Desenha o menu na barra lateral (chamar dentro de `with st.sidebar`). Devolve o nome da seção ativa."""
    principais = list(SECOES)
    st.radio("Navegação", principais, format_func=_rotulo, key="nav_principal", on_change=_ao_escolher_principal)
    return principais


def menu_rodape():
    """Seções de sistema, no fim do menu. Deve ser chamada depois de `menu()`."""
    st.caption("Sistema")
    st.radio("Sistema", list(RODAPE), index=None, format_func=_rotulo, key="nav_rodape",
             label_visibility="collapsed", on_change=_ao_escolher_rodape)


def secao_ativa():
    return st.session_state.get("nav_rodape") or st.session_state.get("nav_principal") or "Visão geral"


def exibir(secao, *argumentos):
    """Mostra o seletor de visões da seção e executa só a visão escolhida."""
    visoes = {**SECOES, **RODAPE}[secao]
    if len(visoes) > 1:
        nomes = [n for n, _ in visoes]
        try:
            escolha = st.segmented_control("Visão", nomes, default=nomes[0], key=f"visao_{secao}",
                                           label_visibility="collapsed")
        except Exception:
            escolha = st.radio("Visão", nomes, horizontal=True, key=f"visao_radio_{secao}",
                               label_visibility="collapsed")
        escolha = escolha or nomes[0]
    else:
        escolha = visoes[0][0]
    funcao = dict(visoes)[escolha]
    funcao(*argumentos)
