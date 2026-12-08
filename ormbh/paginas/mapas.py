"""Mapas de observação: imagem true color e temperatura municipal real."""
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from ..metropolitano import municipios_frame, weather_rows


def _base(location, zoom):
    mapa = folium.Map(location=location, zoom_start=zoom, control_scale=True, tiles=None)
    folium.TileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", attr="Esri World Imagery", name="True color / imagem de satélite").add_to(mapa)
    folium.TileLayer("OpenStreetMap", name="Mapa de referência").add_to(mapa)
    folium.LayerControl().add_to(mapa)
    return mapa


def _cor_temperatura(valor, minimo, maximo):
    if pd.isna(valor):
        return "#64748b"
    p = .5 if minimo == maximo else float((valor - minimo) / (maximo - minimo))
    if p < .5:
        q = p * 2
        rgb = tuple(round(a + (b - a) * q) for a, b in zip((30, 110, 220), (245, 205, 60)))
    else:
        q = (p - .5) * 2
        rgb = tuple(round(a + (b - a) * q) for a, b in zip((245, 205, 60), (215, 45, 45)))
    return "#%02x%02x%02x" % rgb


def true_color(*args):
    st.markdown('<div class="section-title">Mapas · True Color</div>', unsafe_allow_html=True)
    df = municipios_frame()
    mapa = _base([-19.92, -44.0], 8)
    for row in df.itertuples():
        cor = "#2b8051" if row.recorte == "RMBH" else "#d69e2e"
        folium.CircleMarker([row.lat, row.lon], radius=5, color="white", weight=1, fill=True, fill_color=cor, fill_opacity=.9, tooltip=f"{row.municipio} · {row.recorte}").add_to(mapa)
    st_folium(mapa, height=620, use_container_width=True, key="mapa_true_color")
    st.caption("Fonte da base: Esri World Imagery. Pontos municipais: coordenadas aproximadas de visualização.")


def calor(*args):
    st.markdown('<div class="section-title">Temperatura · Mapa de calor</div>', unsafe_allow_html=True)
    st.write("Temperatura atual em Celsius dos 50 municípios: azul para as mais frias, amarelo/laranja para as medianas e vermelho para as mais quentes.")
    mapa = _base([-19.92, -44.0], 8)
    clima = weather_rows()
    temps = pd.to_numeric(clima["Temperatura (°C)"], errors="coerce")
    minimo, maximo = temps.min(skipna=True), temps.max(skipna=True)
    for _, row in clima.iterrows():
        temp = row["Temperatura (°C)"]
        valor = "N/D" if pd.isna(temp) else f"{float(temp):.1f} °C"
        popup = f"<b>{row['Município']}</b><br>Temperatura atual: {valor}<br>Condição: {row['Condição']}<br>Atualizado: {row['Atualizado'] or 'N/D'}"
        folium.CircleMarker([row["Latitude"], row["Longitude"]], radius=10, color="white", weight=1, fill=True, fill_color=_cor_temperatura(temp, minimo, maximo), fill_opacity=.9, tooltip=f"{row['Município']}: {valor}", popup=folium.Popup(popup, max_width=260)).add_to(mapa)
    st_folium(mapa, height=620, use_container_width=True, key="mapa_calor")
    if pd.notna(minimo) and pd.notna(maximo):
        st.caption(f"Temperatura atual observada pelo Open-Meteo: {minimo:.1f} °C (azul) a {maximo:.1f} °C (vermelho).")
    else:
        st.warning("O serviço meteorológico não retornou leituras no momento; os pontos sem leitura aparecem em cinza.")
    st.dataframe(clima[["Município", "Temperatura (°C)", "Condição", "Atualizado"]].sort_values("Temperatura (°C)", ascending=False, na_position="last"), use_container_width=True, hide_index=True)


def render(*args):
    st.markdown('<div class="section-title">Mapas · True Color e Calor</div>', unsafe_allow_html=True)
    st.write("A imagem true color é uma base visual. A lente de calor usa a temperatura atual em Celsius dos 50 municípios, com azul para as menores leituras e vermelho para as maiores.")
    tab1, tab2 = st.tabs(["True Color", "Mapa de calor"])
    with tab1:
        true_color()
    with tab2:
        calor()
