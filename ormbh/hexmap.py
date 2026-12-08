"""Atlas hexagonal da RMBH + Colar com grade equal-area de 25 km.

A geometria segue a ideia do Terra Brasilis: a grade é construída em uma
projeção equivalente, cada célula mede 25 km entre faces opostas e os
indicadores municipais são repartidos pela área de interseção.
"""
from __future__ import annotations

import math
import unicodedata

import numpy as np
import pandas as pd
import pydeck as pdk
import requests
import streamlit as st
from pyproj import Transformer
from shapely.geometry import Polygon, shape
from shapely.ops import transform, unary_union

from .config import IBGE_MALHAS, LENTES, VISTAS_MAPA
from .malhas import carregar_malhas_50
from .risco import COR_SEM_DADOS, CORES_NIVEL, LENTES_RISCO, texto_tooltip

# Albers cônica equivalente, adequada para Minas Gerais e para a RMBH.
# Mesma família de Albers equivalente usada no gerador da referência Terra Brasilis.
_PROJ_AEA = "+proj=aea +lat_1=-2 +lat_2=-22 +lat_0=-12 +lon_0=-54 +datum=WGS84 +units=m +no_defs"
_WGS84_TO_AEA = Transformer.from_crs("EPSG:4326", _PROJ_AEA, always_xy=True).transform
_AEA_TO_WGS84 = Transformer.from_crs(_PROJ_AEA, "EPSG:4326", always_xy=True).transform
_HEX_DIAMETER_M = 25_000.0
_HEX_RADIUS_M = _HEX_DIAMETER_M / math.sqrt(3.0)


def _hex_polygon(cx: float, cy: float) -> Polygon:
    """Hexágono com 25 km entre faces opostas, em Albers (metros)."""
    points = [
        (cx + _HEX_RADIUS_M * math.cos(math.radians(30 + i * 60)),
         cy + _HEX_RADIUS_M * math.sin(math.radians(30 + i * 60)))
        for i in range(6)
    ]
    return Polygon(points + [points[0]])


@st.cache_data(ttl=86400, show_spinner=False)
def _geometrias_municipais():
    """Retorna as 50 malhas do IBGE projetadas em metros."""
    itens = carregar_malhas_50()
    resultado = []
    for item in itens:
        try:
            geojson = item["geo"]
            if isinstance(geojson, dict) and geojson.get("type") == "FeatureCollection":
                geom = unary_union([shape(feature["geometry"]) for feature in geojson.get("features", [])])
            else:
                geom = shape(geojson.get("geometry", geojson) if isinstance(geojson, dict) else geojson)
            projetada = transform(_WGS84_TO_AEA, geom)
            if not projetada.is_empty and projetada.area > 0:
                resultado.append({"codigo": item["codigo"], "municipio": item["municipio"], "geom": projetada})
        except Exception:
            continue
    return resultado


def _grade_hexagonal(geometrias):
    uniao = unary_union([item["geom"] for item in geometrias])
    minx, miny, maxx, maxy = uniao.bounds
    passo_x = math.sqrt(3.0) * _HEX_RADIUS_M
    passo_y = 1.5 * _HEX_RADIUS_M
    candidatos = []
    for row, cy in enumerate(np.arange(miny - 1.5 * _HEX_RADIUS_M, maxy + 1.5 * _HEX_RADIUS_M, passo_y)):
        deslocamento = passo_x / 2 if row % 2 else 0.0
        for cx in np.arange(minx - passo_x, maxx + passo_x, passo_x):
            poly = _hex_polygon(cx + deslocamento, cy)
            if poly.intersects(uniao):
                candidatos.append(poly)
    return candidatos


def _rampa_cor(p):
    paradas = [(0.00, (36, 99, 235)), (0.35, (52, 180, 160)), (0.62, (245, 190, 66)), (1.00, (205, 48, 44))]
    p = max(0.0, min(1.0, float(p)))
    for (p0, c0), (p1, c1) in zip(paradas, paradas[1:]):
        if p <= p1:
            t = (p - p0) / (p1 - p0)
            return [int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3)]
    return list(paradas[-1][1])


def _rotulo_ascii(texto):
    return unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")


def _fmt_valor(v, unidade):
    if pd.isna(v):
        return "N/D"
    return f"{v:,.0f}".replace(",", ".") + f" {unidade}"


@st.cache_data(ttl=86400, show_spinner="Construindo 50 hexágonos municipais…")
def _construir_grade_area(dados_ibge):
    """Cria exatamente uma célula de 25 km para cada município.

    A primeira versão recortava uma grade contínua e usava o município
    dominante como rótulo. Isso era tecnicamente útil para agregação espacial,
    mas visualmente repetia municípios e ocultava cidades. Para o atlas
    municipal solicitado, cada malha oficial recebe uma célula própria no seu
    ponto representativo e conserva os indicadores daquele município.
    """
    geometrias = _geometrias_municipais()
    if not geometrias:
        raise RuntimeError("As malhas oficiais do IBGE não puderam ser carregadas.")
    base = dados_ibge.copy()
    if "municipio" not in base.columns:
        base = pd.DataFrame(columns=["municipio"])
    campos = ["populacao_2022", "pib_total_mil_reais", "vab_agropecuaria_mil_reais", "vab_industria_mil_reais", "vab_servicos_mil_reais", "vab_administracao_mil_reais"]
    for campo in campos:
        if campo not in base.columns:
            base[campo] = np.nan
    base = base.set_index("municipio", drop=False)
    linhas = []
    for idx, item in enumerate(sorted(geometrias, key=lambda x: x["municipio"]), 1):
        # representative_point sempre fica dentro da malha, inclusive em
        # municípios com geometrias multiparte ou formato irregular.
        ponto = item["geom"].representative_point()
        hexgeom = _hex_polygon(ponto.x, ponto.y)
        wgs = transform(_AEA_TO_WGS84, hexgeom)
        coords = [[float(x), float(y)] for x, y in wgs.exterior.coords]
        registro = base.loc[item["municipio"]] if item["municipio"] in base.index else {}
        row = {"hex_id": f"RMBH-H{idx:02d}", "codigo": item["codigo"], "municipio": item["municipio"], "municipios": item["municipio"], "n_municipios": 1, "lat": float(wgs.centroid.y), "lon": float(wgs.centroid.x), "poly": coords, "area_km2": hexgeom.area / 1_000_000}
        for campo in campos:
            row[campo] = pd.to_numeric(registro.get(campo), errors="coerce") if hasattr(registro, "get") else np.nan
        linhas.append(row)
    hexes = pd.DataFrame(linhas)
    if hexes.empty:
        raise RuntimeError("A interseção das malhas com a grade não gerou células.")
    pop = pd.to_numeric(hexes["populacao_2022"], errors="coerce")
    pib = pd.to_numeric(hexes["pib_total_mil_reais"], errors="coerce")
    hexes["pib_per_capita"] = np.where(pop > 0, pib * 1000 / pop, np.nan)
    return hexes


def construir_hexagonos(dados_ibge):
    """Constrói exatamente 50 células, uma para cada município do recorte."""
    return _construir_grade_area(dados_ibge).copy()


@st.cache_data(ttl=2592000, show_spinner=False)
def _baixar_contorno_mg():
    url = f"{IBGE_MALHAS}/estados/31?formato=application/vnd.geo+json&qualidade=minima"
    resposta = requests.get(url, timeout=(4, 10), headers={"User-Agent": "ORMBH-IA/7.0"})
    resposta.raise_for_status()
    return resposta.json()


def carregar_contorno_mg():
    try:
        return _baixar_contorno_mg()
    except Exception:
        return None


def exibir_mapa_hexagonal(hexes, lente, vista, municipio_foco, mostrar_nomes=True):
    dados = hexes.copy()
    if lente in LENTES_RISCO:
        # Lente de risco: cor e altura pelo NÍVEL (faixas fixas); cinza quando não há dado.
        niveis = pd.to_numeric(dados[LENTES_RISCO[lente]["nivel"]], errors="coerce")
        dados["color"] = pd.Series([CORES_NIVEL[int(n)] if pd.notna(n) else COR_SEM_DADOS for n in niveis],
                                   index=dados.index, dtype=object)
        dados["elev"] = [200 + 600 * int(n) if pd.notna(n) else 100 for n in niveis]
        dados["tip"] = [texto_tooltip(lente, r) for r in dados.to_dict("records")]
    else:
        coluna, unidade, _ = LENTES[lente]
        valores = pd.to_numeric(dados[coluna], errors="coerce")
        pct = valores.rank(pct=True).fillna(0.0)
        dados["color"] = pd.Series(
            [_rampa_cor(p) + [235] if pd.notna(v) else [150, 150, 150, 190] for p, v in zip(pct, valores)],
            index=dados.index,
            dtype=object,
        )
        dados["elev"] = (200 + 1800 * pct).round(0)
        dados["tip"] = [f"{n}\n{lente}: {_fmt_valor(v, unidade)}\nMunicípios na célula: {ms}" for n, v, ms in zip(dados["municipio"], valores, dados["municipios"])]
    mascara_foco = dados["municipio"] == municipio_foco
    # Series(dtype=object) evita que Pandas interprete cada RGBA como uma
    # linha/coluna de ndarray ao atribuir a uma célula de lista.
    dados.loc[mascara_foco, "color"] = pd.Series(
        [[255, 176, 32, 250]] * int(mascara_foco.sum()),
        index=dados.index[mascara_foco],
        dtype=object,
    )
    dados["label_pos"] = [[lo, la, e + 120] for lo, la, e in zip(dados["lon"], dados["lat"], dados["elev"])]
    dados["rotulo"] = dados["municipio"].apply(_rotulo_ascii)
    registros = dados[["hex_id", "municipio", "rotulo", "poly", "color", "elev", "tip", "label_pos", "municipios", "n_municipios"]].to_dict("records")
    camadas = []
    if vista == "Grande BH" and mostrar_nomes:
        camadas.append(pdk.Layer("TextLayer", id="rotulos-hex", data=registros, get_position="label_pos", get_text="rotulo", get_size=11, get_color=[35, 35, 35, 230], get_pixel_offset=[0, 0], pickable=False))
    camadas.append(pdk.Layer("PolygonLayer", id="hex", data=registros, get_polygon="poly", get_fill_color="color", get_elevation="elev", extruded=True, wireframe=True, stroked=True, get_line_color=[255, 255, 255, 170], get_line_width=40, line_width_min_pixels=1, pickable=True, auto_highlight=True, opacity=0.90))
    v = VISTAS_MAPA["Grande BH" if vista == "Brasil" else vista]
    deck = pdk.Deck(layers=camadas, initial_view_state=pdk.ViewState(latitude=v["latitude"], longitude=v["longitude"], zoom=v["zoom"], pitch=v["pitch"], bearing=0), map_style=None, tooltip={"text": "{tip}"})
    escolhido = None
    try:
        evento = st.pydeck_chart(deck, height=640, on_select="rerun", selection_mode="single-object", key=f"mapa_rmbh_{vista}")
        objetos = (evento.selection.objects or {}).get("hex") if evento is not None else None
        if objetos:
            escolhido = objetos[0].get("municipio")
    except Exception:
        st.pydeck_chart(deck, height=640)
    st.caption(f"{len(dados)} hexágonos municipais · 25 km entre faces opostas · cada hexágono corresponde a uma cidade diferente.")
    return escolhido
