"""Qualidade do ar modelada pelo CAMS via Open-Meteo.

Este módulo não transforma o modelo em medição de estação. A origem e o tipo
(modelo) seguem junto com cada linha para a interface e para exportações.
"""
from __future__ import annotations

import requests
import streamlit as st

from .config import COORDENADAS_MUNICIPIOS, MUNICIPIOS

AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


@st.cache_data(ttl=1800, show_spinner=False)
def qualidade_ar_cams(lat: float, lon: float):
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "us_aqi,pm2_5,pm10,ozone,nitrogen_dioxide",
        "domains": "cams_global",
        "timezone": "GMT",
    }
    try:
        response = requests.get(AIR_URL, params=params, timeout=(5, 15), headers={"User-Agent": "ORMBH-IA/7.1"})
        response.raise_for_status()
        current = response.json().get("current") or {}
        return {
            "AQI US (modelo)": current.get("us_aqi"),
            "PM2.5 (µg/m³)": current.get("pm2_5"),
            "PM10 (µg/m³)": current.get("pm10"),
            "Ozônio (µg/m³)": current.get("ozone"),
            "NO₂ (µg/m³)": current.get("nitrogen_dioxide"),
            "Atualizado": current.get("time"),
            "Fonte": "CAMS global · Open-Meteo",
            "Tipo": "Modelo, não estação",
        }
    except Exception:
        return None


def faixa_aqi(valor):
    if valor is None:
        return "Sem dado", "#64748b"
    try:
        valor = float(valor)
    except (TypeError, ValueError):
        return "Sem dado", "#64748b"
    if valor <= 50:
        return "Bom", "#2e9d59"
    if valor <= 100:
        return "Moderado", "#d6a629"
    if valor <= 150:
        return "Insalubre para sensíveis", "#e5792f"
    if valor <= 200:
        return "Insalubre", "#d64545"
    if valor <= 300:
        return "Muito insalubre", "#8c4a9e"
    return "Perigoso", "#7f1d1d"


def qualidade_ar_rows(nomes=None):
    selecionados = nomes or list(COORDENADAS_MUNICIPIOS)
    rows = []
    for nome in selecionados:
        lat, lon = COORDENADAS_MUNICIPIOS[nome]
        leitura = qualidade_ar_cams(lat, lon) or {}
        aqi = leitura.get("AQI US (modelo)")
        faixa, _ = faixa_aqi(aqi)
        rows.append({
            "Município": nome,
            "Recorte": "RMBH" if nome in MUNICIPIOS.values() else "Colar",
            **leitura,
            "Faixa AQI": faixa,
        })
    return rows
