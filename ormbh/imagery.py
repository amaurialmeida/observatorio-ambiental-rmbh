"""Catálogo leve de imagery recente para o recorte RMBH + Colar.

A consulta retorna metadados e thumbnails; não baixa rasters completos. Isso
mantém o Streamlit leve e deixa a visualização original/COG como opção externa.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import requests
import streamlit as st

STAC_SEARCH_URL = "https://earth-search.aws.element84.com/v1/search"
RMBH_COLAR_BBOX = (-44.95, -20.55, -43.25, -19.15)


@st.cache_data(ttl=1800, show_spinner=False)
def buscar_cenas_sentinel(cloud_max: int = 60, dias: int = 90, limite: int = 12):
    """Busca cenas Sentinel-2 L2A que intersectam o recorte metropolitano."""
    agora = datetime.now(timezone.utc)
    inicio = agora - timedelta(days=max(1, min(int(dias), 365)))
    payload = {
        "collections": ["sentinel-2-l2a"],
        "bbox": list(RMBH_COLAR_BBOX),
        "datetime": f"{inicio.isoformat().replace('+00:00', 'Z')}/{agora.isoformat().replace('+00:00', 'Z')}",
        "limit": max(1, min(int(limite), 50)),
        "query": {"eo:cloud_cover": {"lt": max(1, min(int(cloud_max) + 1, 101))}},
        "sortby": [{"field": "properties.datetime", "direction": "desc"}],
    }
    response = requests.post(
        STAC_SEARCH_URL,
        json=payload,
        timeout=(6, 25),
        headers={"User-Agent": "ORMBH-IA/7.1"},
    )
    response.raise_for_status()
    features = response.json().get("features", [])
    cenas = []
    for feature in features:
        props = feature.get("properties") or {}
        assets = feature.get("assets") or {}
        dt = props.get("datetime") or props.get("start_datetime")
        cenas.append(
            {
                "id": feature.get("id", "Cena Sentinel-2"),
                "data": dt,
                "nuvens": props.get("eo:cloud_cover"),
                "geometria": feature.get("geometry"),
                "thumbnail": (assets.get("thumbnail") or {}).get("href"),
                "visual": (assets.get("visual") or {}).get("href"),
                "catalogo": STAC_SEARCH_URL,
            }
        )
    return cenas


def data_legivel(valor):
    if not valor:
        return "Data não informada"
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00")).astimezone(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    except ValueError:
        return str(valor)
