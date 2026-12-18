"""Malhas oficiais do IBGE e mapa municipal do ORMBH-IA."""

from __future__ import annotations

import requests
import streamlit as st
import folium
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from streamlit_folium import st_folium

from .config import MUNICIPIOS_TODOS
from .metropolitano import municipios_frame

IBGE_MALHA_URL = "https://servicodados.ibge.gov.br/api/v3/malhas/municipios/{codigo}?formato=application/vnd.geo+json"

# Paleta fixa: cores únicas, organizadas em pares complementares próximos.
CORES_MUNICIPIOS = [
    "#00A86B", "#FF6B35", "#0066CC", "#FFB000", "#C0392B", "#2E8B57",
    "#F4D03F", "#7D3C98", "#16A085", "#E67E22", "#3498DB", "#D35400",
    "#8E44AD", "#27AE60", "#E74C3C", "#1ABC9C", "#F39C12", "#5B2C6F",
    "#2C3E50", "#E91E63", "#00ACC1", "#FF7043", "#3949AB", "#9CCC65",
    "#6D4C41", "#26A69A", "#8D6E63", "#42A5F5", "#AB47BC", "#FFA726",
    "#00897B", "#EF5350", "#7E57C2", "#66BB6A", "#EC407A", "#29B6F6",
    "#FFCA28", "#5C6BC0", "#D81B60", "#43A047", "#FB8C00", "#039BE5",
    "#8E24AA", "#00BFA5", "#F4511E", "#5E35B1", "#7CB342", "#C0CA33",
    "#6A1B9A", "#00838F",
]


def cor_municipio(nome: str) -> str:
    nomes = sorted(MUNICIPIOS_TODOS.values())
    return CORES_MUNICIPIOS[nomes.index(nome) % len(CORES_MUNICIPIOS)]


@st.cache_data(ttl=86400, show_spinner=False)
def carregar_malha(codigo: str):
    """Baixa a geometria municipal uma vez por dia e retorna GeoJSON."""
    try:
        response = requests.get(IBGE_MALHA_URL.format(codigo=codigo), timeout=(4, 12), headers={"User-Agent": "ORMBH-IA/6.0"})
        response.raise_for_status()
        return response.json()
    except Exception:
        return None


@st.cache_data(ttl=86400, show_spinner=False)
def carregar_malhas_50():
    def baixar(item):
        codigo, nome = item
        for tentativa in range(3):
            try:
                response = requests.get(IBGE_MALHA_URL.format(codigo=codigo), timeout=(5, 20), headers={"User-Agent": "ORMBH-IA/6.0"})
                response.raise_for_status()
                return {"codigo": codigo, "municipio": nome, "geo": response.json()}
            except Exception:
                if tentativa < 2:
                    time.sleep(0.6 * (tentativa + 1))
        return None
    rows = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(baixar, item) for item in MUNICIPIOS_TODOS.items()]
        for future in as_completed(futures):
            item = future.result()
            if item:
                rows.append(item)
    return sorted(rows, key=lambda item: item["municipio"])


def _ponto_do_municipio(geo):
    """Ponto dentro do município (lat, lon) para colocar o nome; None se a geometria não puder ser lida."""
    try:
        from shapely.geometry import shape
        g = geo
        if g.get("type") == "FeatureCollection":
            g = g["features"][0]
        if g.get("type") == "Feature":
            g = g["geometry"]
        p = shape(g).representative_point()
        return p.y, p.x
    except Exception:
        return None


def mapa_fronteiras(height=650, key="mapa_fronteiras"):
    df = municipios_frame()
    # Mesmo botão de camadas (recolhido, canto superior direito) do mapa operacional do Painel Geral.
    mapa = folium.Map(location=[-19.90, -44.03], zoom_start=9, control_scale=True, tiles=None)
    folium.TileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
                     attr="Esri World Street Map", name="Mapa de referência (Esri)", overlay=False, control=True, show=True).add_to(mapa)
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap", overlay=False, control=True, show=False).add_to(mapa)
    folium.TileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                     attr="Esri World Imagery", name="True color / imagem de satélite", overlay=False, control=True, show=False).add_to(mapa)
    presentes = {item["codigo"]: item for item in carregar_malhas_50()}
    fronteiras = folium.FeatureGroup(name="Fronteiras dos municípios", show=True)
    nomes = folium.FeatureGroup(name="Nomes dos municípios", show=True)
    for row in df.itertuples(index=False):
        item = presentes.get(row.codigo)
        if not item:
            continue
        cor = cor_municipio(row.municipio)
        recorte = row.recorte
        folium.GeoJson(
            item["geo"],
            name=row.municipio,
            style_function=lambda feature, cor=cor: {"color": cor, "weight": 3, "opacity": 1.0, "fillColor": cor, "fillOpacity": 0.12},
            highlight_function=lambda feature, cor=cor: {"color": cor, "weight": 5, "opacity": 1.0, "fillColor": cor, "fillOpacity": 0.28},
            tooltip=folium.Tooltip(f"<b>{row.municipio}</b><br>Recorte: {recorte}", sticky=True),
            popup=folium.Popup(f"<b>{row.municipio}</b><br>Recorte: {recorte}<br>Fonte: IBGE · Malhas municipais", max_width=280),
        ).add_to(fronteiras)
        ponto = _ponto_do_municipio(item["geo"])
        if ponto:
            folium.Marker(
                location=list(ponto),
                icon=folium.DivIcon(
                    icon_size=(120, 14), icon_anchor=(60, 7),
                    html=("<div style='width:120px;text-align:center;font:700 10px Arial,sans-serif;color:#1b1b1b;white-space:nowrap;"
                          "text-shadow:-1px -1px 2px #fff,1px -1px 2px #fff,-1px 1px 2px #fff,1px 1px 2px #fff;pointer-events:none'>"
                          f"{row.municipio}</div>")),
            ).add_to(nomes)
    fronteiras.add_to(mapa)
    nomes.add_to(mapa)
    folium.LayerControl(collapsed=True, position="topright").add_to(mapa)
    return mapa, len(presentes), len(df)


def render_mapa_fronteiras(height=650, key="mapa_fronteiras"):
    mapa, presentes, total = mapa_fronteiras(height, key)
    event = st_folium(mapa, height=height, use_container_width=True, key=key, returned_objects=[])
    st.caption(f"{presentes} de {total} municípios desenhados com malhas oficiais do IBGE. As cores são identificadores visuais e não representam risco.")
    return event


def mapa_operacional():
    """Mapa fixo do dashboard: imagem Esri, somente fronteiras e sem seletor de cidade."""
    df = municipios_frame()
    mapa = folium.Map(
        location=[-19.90, -44.03],
        zoom_start=9,
        control_scale=False,
        tiles=None,
        zoom_control=True,
    )
    folium.TileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Esri World Imagery",
        overlay=False,
        control=False,
    ).add_to(mapa)
    presentes = {item["codigo"]: item for item in carregar_malhas_50()}
    for row in df.itertuples(index=False):
        item = presentes.get(row.codigo)
        if not item:
            continue
        cor = cor_municipio(row.municipio)
        folium.GeoJson(
            item["geo"],
            name=row.municipio,
            style_function=lambda feature, cor=cor: {
                "color": "#d8f3e6",
                "weight": 1.25,
                "opacity": .9,
                "fillColor": cor,
                "fillOpacity": .22,
            },
            highlight_function=lambda feature, cor=cor: {
                "color": "#ffffff",
                "weight": 2.5,
                "opacity": 1,
                "fillColor": cor,
                "fillOpacity": .42,
            },
            tooltip=folium.Tooltip(row.municipio, sticky=True),
        ).add_to(mapa)
    return mapa


def render_mapa_operacional(height=520, key="mapa_operacional"):
    """Renderiza o mapa do dashboard sem controles de cidade ou seleção de base."""
    mapa = mapa_operacional()
    return st_folium(mapa, height=height, use_container_width=True, key=key, returned_objects=[])
