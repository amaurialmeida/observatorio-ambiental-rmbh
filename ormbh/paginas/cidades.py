"""Mapa municipal por fronteiras oficiais do IBGE."""
import streamlit as st

from ..fichas import exibir_perfil_municipal
from ..malhas import cor_municipio, render_mapa_fronteiras
from ..metropolitano import municipios_frame
from ..recorte import nomes_do_recorte, seletor_recorte


def render(dados_ibge, *args):
    st.markdown('<div class="section-title">Mapa de Cidades · Fronteiras municipais</div>', unsafe_allow_html=True)
    st.write("Cada município é exibido pela sua fronteira oficial do IBGE. Não há pontos circulares: a cor identifica a cidade e permanece exclusiva em todo o recorte RMBH + Colar.")
    with st.expander("Como interpretar as cores", expanded=False):
        st.info("As cores são apenas identificadores visuais. Elas foram distribuídas em pares complementares próximos, como verde/laranja, azul/amarelo, vermelho/verde e amarelo/roxo.")
    render_mapa_fronteiras(height=650, key="mapa_cidades_fronteiras")
    st.divider()
    df = municipios_frame()
    filtro = seletor_recorte("recorte_cidades")
    nomes = nomes_do_recorte(filtro)
    col_map, col_side = st.columns([2.2, 1], gap="medium")
    with col_map:
        tabela = df[df["municipio"].isin(nomes)][["municipio", "recorte"]].copy()
        tabela["cor"] = tabela["municipio"].map(cor_municipio)
        tabela = tabela.rename(columns={"municipio": "Município", "recorte": "Recorte", "cor": "Cor da fronteira"})
        st.dataframe(tabela, width="stretch", hide_index=True)
    with col_side:
        padrao = nomes.index("Belo Horizonte") if "Belo Horizonte" in nomes else 0
        nome = st.selectbox(":material/search: Buscar município", nomes, index=padrao, key=f"cidade_foco_{filtro}",
                            help="Clique e digite as primeiras letras (por exemplo, \"Pedr\"): a lista mostra só os nomes que combinam.")
        recorte = df.loc[df["municipio"] == nome, "recorte"].iloc[0]
        st.markdown(f"<div class='profile-kicker'>★ MUNICÍPIO · {recorte}</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='profile-name'>{nome}</div>", unsafe_allow_html=True)
        st.color_picker("Cor da fronteira", cor_municipio(nome), disabled=True, key=f"cor_{nome}")
        exibir_perfil_municipal(nome, dados_ibge)
