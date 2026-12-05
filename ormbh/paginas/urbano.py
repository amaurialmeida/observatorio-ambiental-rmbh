"""Observatório Ambiental Urbano: visão integrada dos 50 municípios."""
import streamlit as st

from ..config import MUNICIPIOS, MUNICIPIOS_TODOS
from ..fichas import exibir_perfil_municipal
from ..metropolitano import municipios_frame


def render(dados_ibge, *args):
    st.markdown('<div class="section-title">Observatório Ambiental Urbano</div>', unsafe_allow_html=True)
    st.write("Leitura integrada da Região Metropolitana de Belo Horizonte e do Colar Metropolitano. Os indicadores municipais do núcleo vêm do IBGE; dados ainda não disponíveis permanecem sem estimativa.")
    frame = municipios_frame()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Território monitorado", "50 municípios", "34 RMBH + 16 Colar")
    c2.metric("RMBH", "34", "núcleo metropolitano")
    c3.metric("Colar", "16", "integração regional")
    c4.metric("Fichas municipais", "34", "estrutura JSON ativa")
    st.markdown("### Distribuição territorial")
    st.dataframe(frame[["municipio", "recorte", "lat", "lon"]].rename(columns={"municipio": "Município", "recorte": "Recorte", "lat": "Latitude", "lon": "Longitude"}), use_container_width=True, hide_index=True)
    st.download_button("⬇️ Exportar cadastro dos 50 municípios", frame.to_csv(index=False).encode("utf-8-sig"), "ormbh_50_municipios.csv", "text/csv")
    st.markdown("### Ficha municipal")
    nome = st.selectbox("Abrir painel lateral de município", sorted(MUNICIPIOS_TODOS.values()), index=sorted(MUNICIPIOS_TODOS.values()).index("Belo Horizonte"))
    if nome in MUNICIPIOS.values():
        exibir_perfil_municipal(nome, dados_ibge)
    else:
        st.info("O cadastro territorial do Colar já está disponível. A ficha detalhada será preenchida conforme fontes municipais e estaduais forem conferidas.")
        row = frame[frame["municipio"] == nome].iloc[0]
        st.metric("Recorte", row["recorte"])
        st.metric("Coordenada de visualização", f"{row['lat']:.4f}, {row['lon']:.4f}")
