"""ORMBH-IA | Observatório Ambiental da Região Metropolitana de Belo Horizonte.

Ponto de entrada do app Streamlit: configura a página, monta o menu e chama cada página.
O código está organizado no pacote `ormbh/` (veja README.md).
"""
import streamlit as st

from ormbh.config import MUNICIPIOS_TODOS, VERSAO
from ormbh.estilo import aplicar_estilo
from ormbh.ibge import carregar_dados_ibge
from ormbh import navegacao

st.set_page_config(
    page_title="ORMBH-IA | Inteligência Territorial",
    page_icon="🌎",
    layout="wide",
    initial_sidebar_state="expanded"
)

aplicar_estilo()


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("## 🌎 ORMBH-IA")
    st.markdown("**OBSERVATÓRIO AMBIENTAL**")
    st.caption("Região Metropolitana de Belo Horizonte")

    st.divider()

    navegacao.menu()

    st.divider()

    municipio_selecionado = st.selectbox(
        "Município",
        ["Toda a RMBH + Colar"] + sorted(MUNICIPIOS_TODOS.values())
    )

    st.divider()

    if st.button(
        "↻ Atualizar dados oficiais",
        use_container_width=True
    ):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    navegacao.menu_rodape()

    st.caption(f"Versão {VERSAO} | Dados públicos e indicadores territoriais")


# ============================================================
# CABEÇALHO
# ============================================================

st.markdown(
    '<div class="ormbh-title">ORMBH-IA</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="ormbh-subtitle">'
    'OBSERVATÓRIO DA REGIÃO METROPOLITANA DE BELO HORIZONTE '
    '| INTELIGÊNCIA AMBIENTAL'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ============================================================
# CARREGAMENTO DOS DADOS IBGE
# ============================================================

with st.spinner("Consultando dados oficiais do IBGE..."):
    dados_ibge, fontes_ibge, erros_ibge = carregar_dados_ibge()

total_populacao = dados_ibge[
    "populacao_2022"
].sum(min_count=1)

total_pib = dados_ibge[
    "pib_total_mil_reais"
].sum(min_count=1)


st.caption("Apoio à decisão e à pesquisa. Não substitui os avisos oficiais do INMET, do Cemaden e da Defesa Civil "
           "(telefone 199). Números marcados como transcritos ainda estão em verificação.")

navegacao.exibir(navegacao.secao_ativa(), dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado)


# ============================================================
# RODAPÉ
# ============================================================

st.divider()

st.markdown(
    """
    <div style="
        text-align:center;
        color:#819087;
        font-size:12px;
        padding:10px;
    ">
        <b>ORMBH-IA</b><br>
        Observatório da Região Metropolitana de Belo Horizonte
        e Inteligência Ambiental<br>
        Dados públicos | Pesquisa | Inteligência territorial
    </div>
    """,
    unsafe_allow_html=True
)
