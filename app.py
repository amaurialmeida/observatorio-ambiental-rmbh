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

    st.markdown(
        """
        <div class="ormbh-brand">
            <div class="ormbh-brand-mark">✦</div>
            <div>
                <div class="ormbh-brand-name">ORMBH-IA</div>
                <div class="ormbh-brand-sub">OBSERVATÓRIO AMBIENTAL</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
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
        width="stretch"
    ):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    navegacao.menu_rodape()

    st.caption(f"Versão {VERSAO} | Dados públicos e indicadores territoriais")


# ============================================================
# CABEÇALHO
# ============================================================

st.markdown('<div class="page-kicker">Inteligência territorial · dados oficiais</div>', unsafe_allow_html=True)
st.markdown('<div class="ormbh-title">Observatório Ambiental da RMBH</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="ormbh-subtitle">Painel estratégico para leitura do território e apoio à decisão.</div>',
    unsafe_allow_html=True,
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

st.markdown(
    """
    <div class="lgpd-selo" role="note" aria-label="Privacidade e LGPD">
      <svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true" style="flex:0 0 auto">
        <path d="M12 2 4 5v6c0 5 3.4 9.4 8 11 4.6-1.6 8-6 8-11V5l-8-3z" fill="#2f9e6f"/>
        <path d="m8.5 12.2 2.4 2.4 4.7-4.9" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
      <span><b>LGPD</b> · Este painel não coleta, não guarda nem divulga dados pessoais de cidadãos: usa só dados públicos, agregados por município.<br>
      Registros e rotas que você digita ficam apenas na sua sessão.</span>
    </div>
    <style>
    .lgpd-selo{display:flex;align-items:center;gap:10px;justify-content:center;max-width:760px;margin:2px auto 18px;padding:8px 14px;
      border:1px solid rgba(47,158,111,.45);border-radius:999px;background:rgba(47,158,111,.10);color:#9db3a9;font-size:12px;line-height:1.35;text-align:left}
    .lgpd-selo b{color:#7fd6ae}
    @media (max-width:640px){.lgpd-selo{border-radius:14px}}
    </style>
    """,
    unsafe_allow_html=True,
)
