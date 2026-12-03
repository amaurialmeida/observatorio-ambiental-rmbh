"""Importação de tabelas externas (CSV/XLSX) para cruzar com os municípios da RMBH."""
import re

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from .config import MUNICIPIOS
from .ibge import converter_numero, normalizar_texto


# ============================================================
# IMPORTAÇÃO DE DADOS EXTERNOS
# ============================================================

def carregar_arquivo_tabela(arquivo):
    nome = arquivo.name.lower()

    if nome.endswith(".xlsx"):
        return pd.read_excel(arquivo)

    if nome.endswith(".csv"):
        try:
            return pd.read_csv(
                arquivo,
                sep=None,
                engine="python",
                encoding="utf-8-sig"
            )
        except UnicodeDecodeError:
            arquivo.seek(0)

            return pd.read_csv(
                arquivo,
                sep=None,
                engine="python",
                encoding="latin-1"
            )

    raise ValueError("Formato de arquivo não suportado.")


def importar_dados_externos():
    st.markdown(
        '<div class="section-title">Bases complementares</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Importe os arquivos oficiais do MapBiomas e do "
        "Atlas Digital de Desastres para iniciar a integração."
    )

    st.markdown("### MapBiomas — Coleção 11")

    st.caption(
        "Estatísticas municipais de cobertura e uso da terra. "
        "A base oficial pode ser obtida na página de estatísticas."
    )

    arquivo_mapbiomas = st.file_uploader(
        "Arquivo municipal MapBiomas (CSV ou XLSX)",
        type=["csv", "xlsx"],
        key="mapbiomas"
    )

    if arquivo_mapbiomas is not None:
        try:
            df_mapbiomas = carregar_arquivo_tabela(
                arquivo_mapbiomas
            )

            st.success(
                f"MapBiomas carregado: {len(df_mapbiomas)} registros."
            )

            st.dataframe(
                df_mapbiomas.head(100),
                use_container_width=True
            )

            st.download_button(
                "Baixar cópia da tabela",
                data=df_mapbiomas.to_csv(
                    index=False
                ).encode("utf-8-sig"),
                file_name="ormbh_mapbiomas_importado.csv",
                mime="text/csv"
            )

        except Exception as erro:
            st.error(f"Erro ao ler MapBiomas: {erro}")

    st.divider()

    st.markdown("### Atlas Digital de Desastres")

    st.caption(
        "Importe a base CSV corrigida disponível no portal do MIDR."
    )

    arquivo_atlas = st.file_uploader(
        "Base do Atlas de Desastres (CSV ou XLSX)",
        type=["csv", "xlsx"],
        key="atlas"
    )

    if arquivo_atlas is not None:
        try:
            df_atlas = carregar_arquivo_tabela(
                arquivo_atlas
            )

            st.success(
                f"Atlas carregado: {len(df_atlas)} registros."
            )

            st.dataframe(
                df_atlas.head(100),
                use_container_width=True
            )

            st.download_button(
                "Baixar cópia da tabela",
                data=df_atlas.to_csv(
                    index=False
                ).encode("utf-8-sig"),
                file_name="ormbh_atlas_desastres.csv",
                mime="text/csv"
            )

        except Exception as erro:
            st.error(f"Erro ao ler Atlas: {erro}")

    st.markdown(
        """
        <div class="source-note">
        As importações acima são pré-visualizações nesta versão.
        Ainda não são incorporadas automaticamente aos valores
        hexagonais. Isso exige identificar e validar os campos
        municipais, temporais e temáticos de cada arquivo.
        </div>
        """,
        unsafe_allow_html=True
    )
