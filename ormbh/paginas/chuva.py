"""Página: Chuva & Trovão."""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from ..windy import exibir_windy


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):

    st.markdown(
        '<div class="section-title">'
        '🌧️ Chuva & Trovão'
        '</div>',
        unsafe_allow_html=True
    )

    tipo = st.radio(
        "Camada meteorológica",
        [
            "Radar & Raios — Observação",
            "Chuva — Previsão"
        ],
        horizontal=True
    )

    if tipo == "Radar & Raios — Observação":
        exibir_windy("radar")
    else:
        exibir_windy("rain")

    st.markdown(
        """
        <div class="source-note">
        O Windy Embed apresenta visualizações de radar e previsão.
        A cobertura e a atualização dos dados variam por região.
        Consulte sempre INMET, CEMADEN e Defesa Civil para alertas
        oficiais.
        </div>
        """,
        unsafe_allow_html=True
    )
