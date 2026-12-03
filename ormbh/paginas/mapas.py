"""Mapas de observação: imagem true color e mapa de calor municipal."""
import folium
import numpy as np
import streamlit as st
from folium.plugins import HeatMap
from streamlit_folium import st_folium

from ..metropolitano import municipios_frame


def _base(location, zoom):
    mapa = folium.Map(location=location, zoom_start=zoom, control_scale=True, tiles=None)
    folium.TileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", attr="Esri World Imagery", name="True color / imagem de satélite").add_to(mapa)
    folium.TileLayer("OpenStreetMap", name="Mapa de referência").add_to(mapa)
    folium.LayerControl().add_to(mapa)
    return mapa


def render(*args):
    st.markdown('<div class="section-title">Mapas · True Color e Calor</div>', unsafe_allow_html=True)
    st.write("Camadas de observação inspiradas no projeto de espécies invasoras. A imagem true color é uma base visual; o calor abaixo representa uma lente indicativa de concentração municipal, não uma confirmação de ocorrência.")
    df = municipios_frame()
    tab1, tab2 = st.tabs(["True Color", "Mapa de calor"])
    with tab1:
        mapa = _base([-19.92, -44.0], 8)
        for row in df.itertuples():
            cor = "#2b8051" if row.recorte == "RMBH" else "#d69e2e"
            folium.CircleMarker([row.lat, row.lon], radius=5, color="white", weight=1, fill=True, fill_color=cor, fill_opacity=.9, tooltip=f"{row.municipio} · {row.recorte}").add_to(mapa)
        st_folium(mapa, height=620, use_container_width=True, key="mapa_true_color")
        st.caption("Fonte da base: Esri World Imagery. Pontos municipais: coordenadas aproximadas de visualização.")
    with tab2:
        mapa = _base([-19.92, -44.0], 8)
        # Lente inicial transparente e reproduzível: densidade relativa à posição no recorte.
        pontos = [[r.lat, r.lon, 1.0 if r.recorte == "RMBH" else .7] for r in df.itertuples()]
        HeatMap(pontos, radius=28, blur=24, min_opacity=.35, gradient={.15: "#1b3a1e", .4: "#3d7a45", .65: "#f5a623", .85: "#e8340a", 1: "#ffffff"}, name="Intensidade territorial").add_to(mapa)
        for row in df.itertuples():
            folium.CircleMarker([row.lat, row.lon], radius=3, color="white", fill=True, fill_color="#fff", fill_opacity=.85, tooltip=row.municipio).add_to(mapa)
        st_folium(mapa, height=620, use_container_width=True, key="mapa_calor")
        st.warning("O mapa de calor desta primeira entrega é uma lente de contexto territorial. Quando uma fonte temática for conectada, substitua o peso dos pontos pelos dados observados da camada.")
