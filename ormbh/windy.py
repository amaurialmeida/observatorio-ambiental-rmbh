"""Mapa de chuva e raios (Windy embed)."""
import streamlit as st
import streamlit.components.v1 as components


# ============================================================
# WINDY — CHUVA E TROVÃO
# ============================================================

def exibir_windy(layer="radar"):

    lat = -19.84
    lon = -44.02

    url = (
        "https://embed.windy.com/embed2.html?"
        f"lat={lat}&lon={lon}"
        f"&detailLat={lat}&detailLon={lon}"
        "&width=1200&height=760"
        "&zoom=8"
        "&level=surface"
        f"&overlay={layer}"
        "&product=ecmwf"
        "&calendar=now"
        "&type=map"
        "&location=coordinates"
        "&metricWind=km%2Fh"
        "&metricTemp=%C2%B0C"
        "&radarRange=-1"
    )

    components.iframe(
        url,
        height=650,
        scrolling=False
    )
