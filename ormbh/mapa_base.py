"""Mapa Leaflet (folium) comum às telas de Gestão de Riscos: mesmo botão de camadas recolhido do Painel Geral.

Leaflet não depende de WebGL, então os pontos aparecem em qualquer navegador (o desenho em WebGL do pydeck falhou em alguns).
"""
import folium
import streamlit as st
from streamlit_folium import st_folium

ESRI_RUAS = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"
ESRI_SAT = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"


def novo_mapa(lats=None, lons=None, centro=(-19.9, -44.0), zoom=8):
    """Mapa com três bases (referência, OpenStreetMap, satélite). Se vierem coordenadas, enquadra todas."""
    mapa = folium.Map(location=list(centro), zoom_start=zoom, control_scale=True, tiles=None)
    folium.TileLayer(ESRI_RUAS, attr="Esri World Street Map", name="Mapa de referência (Esri)", overlay=False, show=True).add_to(mapa)
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap", overlay=False, show=False).add_to(mapa)
    folium.TileLayer(ESRI_SAT, attr="Esri World Imagery", name="True color / imagem de satélite", overlay=False, show=False).add_to(mapa)
    if lats and lons:
        mapa.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]], padding=(30, 30), max_zoom=13)
    return mapa


def mostrar(mapa, key, altura=460):
    folium.LayerControl(collapsed=True, position="topright").add_to(mapa)
    st_folium(mapa, height=altura, use_container_width=True, key=key, returned_objects=[])


def rotulo_html(texto, claro=False):
    """Texto pequeno em negrito para pôr o nome ao lado de um ponto."""
    cor, sombra = ("#fff", "#000") if claro else ("#1b1b1b", "#fff")
    return folium.DivIcon(icon_size=(130, 14), icon_anchor=(65, -8), html=(
        f"<div style='width:130px;text-align:center;font:700 10px Arial,sans-serif;color:{cor};white-space:nowrap;pointer-events:none;"
        f"text-shadow:-1px -1px 2px {sombra},1px -1px 2px {sombra},-1px 1px 2px {sombra},1px 1px 2px {sombra}'>{texto}</div>"))
