"""Dados municipais (tabela e totais). Mantido da versão anterior do Panorama; agora é uma visão do Painel Geral.

Página: Panorama Metropolitano."""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from ..recorte import nomes_do_recorte, seletor_recorte


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):

    st.markdown(
        '<div class="section-title">'
        'Panorama Metropolitano'
        '</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Primeira camada de inteligência territorial "
        "com dados oficiais do IBGE."
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Municípios",
        "50",
        "34 RMBH + 16 Colar"
    )

    c2.metric(
        "População — Censo 2022",
        (
            f"{total_populacao:,.0f}".replace(",", ".")
            if pd.notna(total_populacao)
            else "Indisponível"
        ),
        "IBGE"
    )

    c3.metric(
        "PIB agregado — 2023",
        (
            f"R$ {total_pib / 1_000_000:,.2f} bi"
            if pd.notna(total_pib)
            else "Indisponível"
        ),
        "Valores em mil reais na origem"
    )

    c4.metric(
        "Grade territorial",
        "50 hexágonos",
        "Um por município"
    )

    st.markdown("### Dados municipais")
    filtro = seletor_recorte("recorte_panorama")

    colunas = [
        "municipio",
        "populacao_2022",
        "pib_total_mil_reais",
        "vab_agropecuaria_mil_reais",
        "vab_industria_mil_reais",
        "vab_servicos_mil_reais",
        "vab_administracao_mil_reais"
    ]

    tabela = dados_ibge[colunas].copy()

    tabela = tabela.rename(columns={
        "municipio": "Município",
        "populacao_2022": "População 2022",
        "pib_total_mil_reais": "PIB 2023 (R$ mil)",
        "vab_agropecuaria_mil_reais": "Agropecuária (R$ mil)",
        "vab_industria_mil_reais": "Indústria (R$ mil)",
        "vab_servicos_mil_reais": "Serviços (R$ mil)",
        "vab_administracao_mil_reais": "Administração (R$ mil)"
    })

    if municipio_selecionado not in ("Toda a RMBH", "Toda a RMBH + Colar"):
        tabela = tabela[
            tabela["Município"] == municipio_selecionado
        ]
    else:
        tabela = tabela[tabela["Município"].isin(nomes_do_recorte(filtro))]

    st.dataframe(
        tabela,
        use_container_width=True,
        hide_index=True
    )

    st.markdown("### Fontes consultadas")

    for fonte in fontes_ibge:
        st.success(fonte)

    if erros_ibge:
        with st.expander("Ver avisos de integração"):
            for erro in erros_ibge:
                st.warning(erro)

    st.markdown(
        """
        <div class="source-note">
        Os dados do Censo são de 2022 e os dados do PIB são de 2023.
        Não representam valores do ano corrente.
        </div>
        """,
        unsafe_allow_html=True
    )
