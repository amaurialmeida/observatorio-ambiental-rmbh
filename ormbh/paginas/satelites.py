"""Central de satélites e território de Minas Gerais."""
import streamlit as st
import streamlit.components.v1 as components


def _iframe(url, height=620):
    components.iframe(url, height=height, scrolling=False)


def render(*args):
    st.markdown('<div class="section-title">Central de Satélites</div>', unsafe_allow_html=True)
    st.write("Painel de observação inspirado no Signal Brasil Anhanga. O enquadramento inicial está centrado em Minas Gerais; a cobertura global permanece disponível nas fontes originais.")
    tab1, tab2, tab3 = st.tabs(["Imagem e nuvens", "Focos de calor", "Fontes"])
    with tab1:
        _iframe("https://embed.windy.com/embed2.html?lat=-19.6&lon=-44.6&detailLat=-19.6&detailLon=-44.6&width=1200&height=760&zoom=6&level=surface&overlay=satellite&product=ecmwf&calendar=now&type=map&location=coordinates&metricWind=km%2Fh&metricTemp=%C2%B0C", 650)
        st.caption("Windy/ECMWF em janela centrada em Minas Gerais. A imagem exibida é uma camada de observação e previsão, não substitui o órgão oficial.")
    with tab2:
        _iframe("https://queimadas.dgi.inpe.br/queimadas/portal", 650)
        st.caption("INPE Queimadas: consulte focos de calor e produtos oficiais com o mapa de Minas Gerais.")
    with tab3:
        for nome, url, descricao in [("INPE · DSAT", "https://www.cptec.inpe.br/dsat/", "Produtos e imagens meteorológicas"), ("INPE · TerraBrasilis", "https://terrabrasilis.dpi.inpe.br/", "Uso da terra e observação geoespacial"), ("CEMADEN", "https://www.gov.br/cemaden/pt-br/assuntos/mapa-interativo", "Chuva, radar e risco de desastres"), ("INMET", "https://alertas2.inmet.gov.br/", "Avisos meteorológicos oficiais")]:
            st.markdown(f"<div class='source-note'><b>{nome}</b><br>{descricao}<br><a href='{url}' target='_blank'>Abrir fonte ↗</a></div>", unsafe_allow_html=True)


def territorio(*args):
    st.markdown('<div class="section-title">Território · Minas Gerais</div>', unsafe_allow_html=True)
    st.write("Leitura territorial com o mesmo conceito de sinais e focos do Signal Brasil Anhanga, limitada visualmente ao Estado de Minas Gerais e ao recorte municipal do observatório.")
    _iframe("https://embed.windy.com/embed2.html?lat=-19.6&lon=-44.6&detailLat=-19.6&detailLon=-44.6&width=1200&height=760&zoom=6&level=surface&overlay=radar&product=ecmwf&calendar=now&type=map&location=coordinates&metricWind=km%2Fh&metricTemp=%C2%B0C", 650)
    st.warning("O enquadramento é limitado a Minas Gerais, mas a camada externa pode permitir navegação para fora do estado. Para bloqueio cartográfico rígido, a próxima etapa deve usar uma camada GeoJSON de MG com máscara de recorte.")
