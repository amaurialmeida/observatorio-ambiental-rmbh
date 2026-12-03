"""Dados e consultas leves para o recorte RMBH + Colar Metropolitano."""
from datetime import datetime

import pandas as pd
import requests
import streamlit as st

from .config import COLAR_MUNICIPIOS, COORDENADAS_MUNICIPIOS, MUNICIPIOS, MUNICIPIOS_TODOS


def municipios_frame():
    rows = []
    for codigo, nome in MUNICIPIOS_TODOS.items():
        lat, lon = COORDENADAS_MUNICIPIOS[nome]
        rows.append({"codigo": codigo, "municipio": nome, "recorte": "RMBH" if codigo in MUNICIPIOS else "Colar", "lat": lat, "lon": lon})
    return pd.DataFrame(rows).sort_values(["recorte", "municipio"]).reset_index(drop=True)


@st.cache_data(ttl=600, show_spinner=False)
def previsao_open_meteo(lat, lon):
    """Consulta gratuita sem chave; retorna None quando o serviço não responde."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {"latitude": lat, "longitude": lon, "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,weather_code", "timezone": "America/Sao_Paulo"}
    try:
        r = requests.get(url, params=params, timeout=(4, 12), headers={"User-Agent": "ORMBH-IA/5.0"})
        r.raise_for_status()
        data = r.json().get("current", {})
        return {"temperatura": data.get("temperature_2m"), "umidade": data.get("relative_humidity_2m"), "chuva": data.get("precipitation"), "vento": data.get("wind_speed_10m"), "codigo": data.get("weather_code"), "atualizado": data.get("time")}
    except Exception:
        return None


def status_weather(code):
    if code is None:
        return "Sem leitura"
    if code in (95, 96, 99):
        return "Tempestade"
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
        return "Chuva"
    if code in (71, 73, 75, 77, 85, 86):
        return "Precipitação sólida"
    if code in (1, 2, 3):
        return "Nublado"
    return "Estável"


def weather_rows(names=None):
    selected = names or list(COORDENADAS_MUNICIPIOS)
    rows = []
    for nome in selected:
        lat, lon = COORDENADAS_MUNICIPIOS[nome]
        now = previsao_open_meteo(lat, lon)
        rows.append({"Município": nome, "Recorte": "RMBH" if nome in MUNICIPIOS.values() else "Colar", "Latitude": lat, "Longitude": lon, "Temperatura (°C)": now.get("temperatura") if now else None, "Chuva (mm)": now.get("chuva") if now else None, "Vento (km/h)": now.get("vento") if now else None, "Umidade (%)": now.get("umidade") if now else None, "Condição": status_weather(now.get("codigo")) if now else "Sem leitura", "Atualizado": now.get("atualizado") if now else None})
    return pd.DataFrame(rows)
