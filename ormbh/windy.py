"""Mapa fixo de chuva e raios na RMBH + Colar, sem geolocalização do navegador."""
import html
import streamlit as st
import streamlit.components.v1 as components


LAT, LON = -19.84, -44.02


def exibir_windy(layer="radar"):
    url = (
        "https://embed.windy.com/embed2.html?"
        f"lat={LAT}&lon={LON}&detailLat={LAT}&detailLon={LON}"
        "&width=1200&height=760&zoom=8&level=surface"
        f"&overlay={layer}&product=ecmwf&calendar=now&type=map"
        "&location=coordinates&metricWind=km%2Fh&metricTemp=%C2%B0C&radarRange=-1"
    )
    # components.html cria um iframe sem o atributo allow="geolocation".
    # Assim, o Windy permanece centrado no recorte do projeto e não abre o prompt
    # Permitir/Não permitir para quem acessa de outra região do mundo.
    frame = f"""
    <iframe src="{html.escape(url, quote=True)}"
      style="width:100%;height:650px;border:0;border-radius:10px;"
      loading="lazy" referrerpolicy="no-referrer-when-downgrade"
      allow="fullscreen"></iframe>
    """
    components.html(frame, height=660, scrolling=False)
