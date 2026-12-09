"""Mapa de navegação do menu verde: 9 seções do novo layout + Previsão El Niño.

Nada foi removido: cada seção tem um seletor que mostra UMA visão por vez (só a escolhida é executada,
o que evita consultar todas as fontes a cada clique). Para mover uma página de seção, mova a linha
("Nome da visão", função).
"""
import streamlit as st

from .paginas import (alertas, antes_depois, caderno, cidades, chuva, el_nino, fontes, indicadores, informado, mapa, mapas,
                      monitoramento, panorama, panorama_dados, risco, satelites, urbano)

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
        ("Notícias RMBH + Colar", caderno.noticias),
        ("Caderno de Eventos", caderno.render),
    ],
    "Configurações": [
        ("Dados e Fontes", fontes.render),
        ("Administração", caderno.administracao),
    ],
}

RODAPE = {}
ICONES = {
    "Painel Geral": "📌",
    "Alertas Oficiais": "🔔",
    "Monitoramento Territorial": "🗺️",
    "Risco & Vulnerabilidade": "🚨",
    "Focos de Risco & Desmatamento": "🔥",
    "Clima & Recursos Hídricos": "💧",
    "Previsão El Niño": "🌊",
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
    """Mostra o seletor de visões da seção e executa só a visão escolhida."""
    visoes = SECOES.get(secao, SECOES["Painel Geral"])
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
    dict(visoes)[escolha](*argumentos)
