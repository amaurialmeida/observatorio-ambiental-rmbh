"""Observatório Ambiental Urbano: visão integrada dos 50 municípios (34 RMBH + 16 Colar)."""
import streamlit as st

from ..fichas import contar_fichas, exibir_perfil_municipal
from ..metropolitano import municipios_frame
from ..tabela_bonita import tabela_html
from ..recorte import nomes_do_recorte, seletor_recorte


def render(dados_ibge, *args):
    st.markdown('<div class="section-title">Observatório Ambiental Urbano</div>', unsafe_allow_html=True)
    st.write("Leitura integrada da Região Metropolitana de Belo Horizonte e do Colar Metropolitano. "
             "Dados ainda não disponíveis permanecem sem estimativa.")
    frame = municipios_frame()
    fichas = contar_fichas()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Território monitorado", "50 municípios", "34 RMBH + 16 Colar")
    c2.metric("RMBH", "34", "núcleo metropolitano")
    c3.metric("Colar", "16", "integração regional")
    c4.metric("Fichas completas", f"{fichas['completo']} de 50", f"{fichas['parcial']} parciais · {fichas['aguardando']} aguardando")

    filtro = seletor_recorte("recorte_urbano")
    nomes = nomes_do_recorte(filtro)
    visivel = frame[frame["municipio"].isin(nomes)]
    st.markdown("### Distribuição territorial")
    mostrada = visivel[["municipio", "recorte", "lat", "lon"]].copy().reset_index(drop=True)
    for c in ("lat", "lon"):
        mostrada[c] = mostrada[c].map(lambda v: f"{v:.4f}".replace(".", ",") if v == v else "—")
    st.markdown(tabela_html(mostrada, altura=420), unsafe_allow_html=True)
    st.download_button(":material/download: Exportar cadastro dos municípios exibidos", visivel.to_csv(index=False).encode("utf-8-sig"),
                       "ormbh_municipios.csv", "text/csv")
    st.markdown("### Ficha municipal")
    padrao = nomes.index("Belo Horizonte") if "Belo Horizonte" in nomes else 0
    nome = st.selectbox("Abrir painel lateral de município", nomes, index=padrao, key=f"urbano_{filtro}")
    exibir_perfil_municipal(nome, dados_ibge)
