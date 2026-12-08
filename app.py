"""ORMBH-IA | Observatório Ambiental da Região Metropolitana de Belo Horizonte.

Ponto de entrada do app Streamlit: configura a página, monta o menu e chama cada página.
O código está organizado no pacote `ormbh/` (veja README.md).
"""
import streamlit as st

from ormbh.config import MUNICIPIOS_TODOS, VERSAO
from ormbh.estilo import aplicar_estilo
from ormbh.ibge import carregar_dados_ibge
from ormbh.paginas import cidades, caderno, chuva, el_nino, fontes, indicadores, mapas, mapa, monitoramento, panorama, risco, satelites, urbano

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

    pagina = st.radio(
        "Navegação",
        [
            "Panorama Metropolitano",
            "Painel de Risco",
            "Observatório Urbano",
            "Mapa Hexagonal",
            "Mapa de Cidades",
            "Mapas True Color & Calor",
            "Indicadores Municipais",
            "Chuva & Trovão",
            "Monitoramento em Tempo Real",
            "Previsão El Niño 2026–2027",
            "Caderno de Eventos",
            "Notícias RMBH + Colar",
            "Central de Satélites",
            "Território · Minas Gerais",
            "Administração",
            "Dados e Fontes"
        ]
    )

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


PAGINAS = {
    "Panorama Metropolitano": panorama,
    "Painel de Risco": risco,
    "Observatório Urbano": urbano,
    "Mapa Hexagonal": mapa,
    "Mapa de Cidades": cidades,
    "Mapas True Color & Calor": mapas,
    "Indicadores Municipais": indicadores,
    "Chuva & Trovão": chuva,
    "Monitoramento em Tempo Real": monitoramento,
    "Previsão El Niño 2026–2027": el_nino,
    "Caderno de Eventos": caderno,
    "Notícias RMBH + Colar": caderno,
    "Central de Satélites": satelites,
    "Território · Minas Gerais": satelites,
    "Administração": caderno,
    "Dados e Fontes": fontes,
}

st.caption("Apoio à decisão e à pesquisa. Não substitui os avisos oficiais do INMET, do Cemaden e da Defesa Civil "
           "(telefone 199). Números marcados como transcritos ainda estão em verificação.")

if pagina == "Notícias RMBH + Colar":
    PAGINAS[pagina].noticias(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado)
elif pagina == "Território · Minas Gerais":
    PAGINAS[pagina].territorio(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado)
elif pagina == "Administração":
    PAGINAS[pagina].administracao(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado)
else:
    PAGINAS[pagina].render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado)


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
