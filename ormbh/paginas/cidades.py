"""Mapa municipal por fronteiras oficiais do IBGE."""
import streamlit as st

from ..config import MUNICIPIOS_TODOS
from ..fichas import exibir_perfil_municipal
from ..malhas import cor_municipio, render_mapa_fronteiras
from ..metropolitano import municipios_frame


def render(dados_ibge, *args):
    st.markdown('<div class="section-title">Mapa de Cidades · Fronteiras municipais</div>', unsafe_allow_html=True)
    st.write("Cada município é exibido pela sua fronteira oficial do IBGE. Não há pontos circulares: a cor identifica a cidade e permanece exclusiva em todo o recorte RMBH + Colar.")
    with st.expander("Como interpretar as cores", expanded=False):
        st.info("As cores são apenas identificadores visuais. Elas foram distribuídas em pares complementares próximos, como verde/laranja, azul/amarelo, vermelho/verde e amarelo/roxo.")
    render_mapa_fronteiras(height=650, key="mapa_cidades_fronteiras")
    st.divider()
    df = municipios_frame()
    col_map, col_side = st.columns([2.2, 1], gap="medium")
    with col_map:
        tabela = df[["municipio", "recorte"]].copy()
        tabela["cor"] = tabela["municipio"].map(cor_municipio)
        tabela = tabela.rename(columns={"municipio": "Município", "recorte": "Recorte", "cor": "Cor da fronteira"})
        st.dataframe(tabela, use_container_width=True, hide_index=True)
    with col_side:
        nomes = sorted(MUNICIPIOS_TODOS.values())
        nome = st.selectbox("Município em foco", nomes, index=nomes.index("Belo Horizonte"), key="cidade_foco_select")
        recorte = df.loc[df["municipio"] == nome, "recorte"].iloc[0]
        st.markdown(f"<div class='profile-kicker'>★ MUNICÍPIO · {recorte}</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='profile-name'>{nome}</div>", unsafe_allow_html=True)
        st.color_picker("Cor da fronteira", cor_municipio(nome), disabled=True, key=f"cor_{nome}")
        if nome in dados_ibge["municipio"].values:
            exibir_perfil_municipal(nome, dados_ibge)
        else:
            st.info("Ficha detalhada em preparação. Nenhum indicador foi estimado.")
