"""Página: Dados e Fontes."""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from ..importacao import importar_dados_externos


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):

    importar_dados_externos()

    st.divider()

    st.markdown("### Fontes oficiais do ORMBH-IA")

    fontes = [
        (
            "IBGE — Censo Demográfico 2022",
            "https://sidra.ibge.gov.br/tabela/4709"
        ),
        (
            "IBGE — PIB dos Municípios",
            "https://sidra.ibge.gov.br/tabela/5938"
        ),
        (
            "IBGE — Malhas Territoriais",
            "https://www.ibge.gov.br/geociencias/"
            "organizacao-do-territorio/malhas-territoriais.html"
        ),
        (
            "MapBiomas — Estatísticas",
            "https://brasil.mapbiomas.org/downloads/estatisticas/"
        ),
        (
            "Atlas Digital de Desastres",
            "https://atlasdigital.mdr.gov.br/paginas/downloads.xhtml"
        ),
        (
            "ANEEL — Dados Abertos",
            "https://dadosabertos.aneel.gov.br/"
        ),
        (
            "ANA — Agência Nacional de Águas",
            "https://www.gov.br/ana/pt-br"
        ),
        (
            "IGAM — Instituto Mineiro de Gestão das Águas",
            "https://www.igam.mg.gov.br/"
        )
    ]

    for nome, url in fontes:
        st.markdown(f"- [{nome}]({url})")
