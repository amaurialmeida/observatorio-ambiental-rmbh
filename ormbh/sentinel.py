"""Antes e depois com Sentinel-2 L2A (cores reais, 10 m), sem chave de acesso.

Busca cenas no catálogo público Earth Search (Element 84) e lê só a janela da cidade do arquivo
COG `visual` (TCI), sem baixar a cena inteira. As funções não dependem do Streamlit.
Contém dados modificados Copernicus Sentinel.
"""
from __future__ import annotations

import io
import math
from datetime import date, datetime, timedelta, timezone

import requests

STAC_SEARCH_URL = "https://earth-search.aws.element84.com/v1/search"


def _data(valor):
    return datetime.fromisoformat(str(valor).replace("Z", "+00:00")).astimezone(timezone.utc)


def buscar_cenas_ponto(lat, lon, inicio, fim, nuvens_max=40, post=requests.post):
    """Cenas Sentinel-2 L2A que cobrem o ponto entre as datas `inicio` e `fim` (objetos date), com nuvens < nuvens_max (%).

    Devolve [{"id", "data" (datetime UTC), "nuvens", "visual" (URL do COG)}].
    """
    payload = {
        "collections": ["sentinel-2-l2a"],
        "intersects": {"type": "Point", "coordinates": [lon, lat]},
        "datetime": f"{inicio.isoformat()}T00:00:00Z/{fim.isoformat()}T23:59:59Z",
        "limit": 50,
        "query": {"eo:cloud_cover": {"lt": min(max(int(nuvens_max), 0) + 1, 101)}},
        "sortby": [{"field": "properties.datetime", "direction": "desc"}],
    }
    r = post(STAC_SEARCH_URL, json=payload, timeout=(8, 30), headers={"User-Agent": "ORMBH-IA/7.2"})
    r.raise_for_status()
    cenas = []
    for f in r.json().get("features", []):
        p = f.get("properties") or {}
        href = ((f.get("assets") or {}).get("visual") or {}).get("href")
        quando = p.get("datetime") or p.get("start_datetime")
        if not href or not quando:
            continue
        cenas.append({"id": f.get("id"), "data": _data(quando), "nuvens": p.get("eo:cloud_cover"), "visual": href})
    return cenas


def ordenar_cenas(cenas, data_evento, lado):
    """Separa e ordena as cenas de um lado do evento ('antes' ou 'depois'); a melhor vem primeiro.

    Pontuação: nuvens da cena (%) + 0,5 por dia de distância do evento. Antes = dias anteriores ao evento;
    depois = do dia do evento em diante.
    """
    saida = []
    for c in cenas:
        d = c["data"].date()
        if lado == "antes" and d >= data_evento:
            continue
        if lado == "depois" and d < data_evento:
            continue
        dist = abs((d - data_evento).days)
        nuv = c["nuvens"] if c["nuvens"] is not None else 100
        saida.append({**c, "dist_dias": dist, "pontos": nuv + 0.5 * dist})
    return sorted(saida, key=lambda c: c["pontos"])


def limites_area(lat, lon, lado_km):
    """(oeste, sul, leste, norte) de um quadrado de `lado_km` centrado no ponto."""
    dlat = (lado_km / 2) / 111.32
    dlon = (lado_km / 2) / (111.32 * math.cos(math.radians(lat)))
    return lon - dlon, lat - dlat, lon + dlon, lat + dlat


def recortar_visual(href, lat, lon, lado_km=10, max_px=900):
    """Lê só a janela da cidade do COG de cores reais. Devolve (png_bytes, fração_sem_dado).

    A janela é sempre a mesma área geográfica (leitura 'boundless'), para o antes e o depois alinharem.
    Fração sem dado alta = a cidade está na borda da cena.
    """
    import numpy as np
    import rasterio
    from PIL import Image
    from rasterio.enums import Resampling
    from rasterio.warp import transform_bounds
    from rasterio.windows import from_bounds

    env = rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
                       GDAL_HTTP_MAX_RETRY="3", GDAL_HTTP_RETRY_DELAY="1", GDAL_HTTP_TIMEOUT="25")
    with env, rasterio.open(href) as src:
        caixa = transform_bounds("EPSG:4326", src.crs, *limites_area(lat, lon, lado_km))
        janela = from_bounds(*caixa, transform=src.transform)
        lado_px = int(min(max_px, max(janela.width, janela.height)))
        if lado_px < 16:
            raise ValueError("área pequena demais")
        dados = src.read([1, 2, 3], window=janela, boundless=True, fill_value=0,
                         out_shape=(3, lado_px, lado_px), resampling=Resampling.bilinear)
    imagem = np.moveaxis(dados, 0, -1).astype("uint8")
    vazio = float((imagem.sum(axis=2) == 0).mean())
    buf = io.BytesIO()
    Image.fromarray(imagem).save(buf, format="PNG", optimize=True)
    return buf.getvalue(), vazio


def link_eo_browser(lat, lon, dia):
    """Atalho para abrir o mesmo local e dia no EO Browser (Sentinel Hub)."""
    d = dia.isoformat() if isinstance(dia, (date, datetime)) else str(dia)
    return (f"https://apps.sentinel-hub.com/eo-browser/?zoom=12&lat={lat:.4f}&lng={lon:.4f}"
            f"&themeId=DEFAULT-THEME&datasetId=S2L2A&fromTime={d}T00:00:00.000Z&toTime={d}T23:59:59.999Z")
