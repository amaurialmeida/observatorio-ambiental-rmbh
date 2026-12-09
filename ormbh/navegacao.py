"""Mapa de navegação: 7 seções no menu + 1 no rodapé, com as 16 páginas originais como visões internas.

Nada foi removido: cada seção tem um seletor que mostra UMA visão por vez (só a escolhida é executada,
o que evita consultar todas as fontes a cada clique).
"""
import streamlit as st

from .paginas import caderno, cidades, chuva, fontes, indicadores, mapas, panorama, risco, satelites


SECOES = {
    "Painel Geral": [("Painel Geral", panorama.render)],
    "Monitoramento Territorial": [("Mapa de Cidades", cidades.render)],
    "Risco & Vulnerabilidade": [("Risco & Vulnerabilidade", risco.render)],
    "Focos de Risco & Desmatamento": [("Focos de Risco & Desmatamento", satelites.territorio)],
    "Clima & Recursos Hídricos": [("Clima & Recursos Hídricos", chuva.render)],
    "Áreas Protegidas & Biodiversidade": [("Áreas Protegidas & Biodiversidade", mapas.true_color)],
    "Análise de Dados": [("Análise de Dados", indicadores.render)],
    "Relatórios": [("Relatórios", caderno.render)],
    "Configurações": [("Configurações", fontes.render)],
}

RODAPE = {}
ICONES = {
    "Painel Geral": "📌",
    "Monitoramento Territorial": "🗺️",
    "Risco & Vulnerabilidade": "🚨",
    "Focos de Risco & Desmatamento": "🔥",
    "Clima & Recursos Hídricos": "💧",
    "Áreas Protegidas & Biodiversidade": "🌿",
    "Análise de Dados": "📊",
    "Relatórios": "📄",
    "Configurações": "⚙️",
}


def _rotulo(nome):
    return f"{ICONES.get(nome, '')}  {nome}".strip()


def menu():
    principais = list(SECOES)
    st.radio("Navegação", principais, format_func=_rotulo, key="nav_principal")
    return principais


def menu_rodape():
    return None


def secao_ativa():
    return st.session_state.get("nav_principal") or "Painel Geral"


def exibir(secao, *argumentos):
    visoes = SECOES.get(secao, SECOES["Painel Geral"])
    dict(visoes)[visoes[0][0]](*argumentos)
    
