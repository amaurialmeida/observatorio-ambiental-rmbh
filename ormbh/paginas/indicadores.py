"""Página: Indicadores Municipais."""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from ..config import MUNICIPIOS


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):

    st.markdown(
        '<div class="section-title">'
        'Indicadores Municipais'
        '</div>',
        unsafe_allow_html=True
    )

    dados = dados_ibge.copy()

    if municipio_selecionado not in ("Toda a RMBH", "Toda a RMBH + Colar"):
        dados = dados[
            dados["municipio"] == municipio_selecionado
        ]

    st.markdown("### Perfil populacional e econômico")

    st.dataframe(
        dados,
        use_container_width=True,
        hide_index=True
    )

    if len(dados) > 1:

        st.markdown("### PIB municipal — 2023")

        grafico = dados.dropna(
            subset=["pib_total_mil_reais"]
        ).sort_values(
            "pib_total_mil_reais",
            ascending=True
        )

        if not grafico.empty:
            fig = px.bar(
                grafico,
                x="pib_total_mil_reais",
                y="municipio",
                orientation="h",
                title="PIB municipal (R$ mil)",
                labels={
                    "pib_total_mil_reais": "PIB (R$ mil)",
                    "municipio": "Município"
                }
            )

            fig.update_layout(
                plot_bgcolor="white",
                paper_bgcolor="white",
                font_color="#26372e"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    st.markdown("### Composição econômica")

    campos_economia = {
        "Agropecuária": "vab_agropecuaria_mil_reais",
        "Indústria": "vab_industria_mil_reais",
        "Serviços": "vab_servicos_mil_reais",
        "Administração pública": "vab_administracao_mil_reais"
    }

    if len(dados) == 1:

        linha = dados.iloc[0]

        valores = []

        for nome, coluna in campos_economia.items():
            valor = linha.get(coluna)

            if pd.notna(valor) and valor > 0:
                valores.append({
                    "Setor": nome,
                    "Valor (R$ mil)": valor
                })

        if valores:
            fig = px.pie(
                pd.DataFrame(valores),
                names="Setor",
                values="Valor (R$ mil)",
                hole=0.55
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    st.caption(
        "Fonte: IBGE/SIDRA. Censo 2022 e PIB dos Municípios 2023."
    )
