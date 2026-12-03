"""Mapa hexagonal 3D: um hexágono por município da RMBH (pydeck)."""
import math
import unicodedata

import numpy as np
import pandas as pd
import pydeck as pdk
import requests
import streamlit as st

from .config import (CIDADES_MG, HEX_CELULAS, HEX_RAIO_KM, IBGE_MALHAS, LENTES, MUNICIPIOS,
                     ORIGEM_LAT, ORIGEM_LON, VISTAS_MAPA)


def _axial_para_latlon(q, r):
    x = math.sqrt(3) * HEX_RAIO_KM * (q + r / 2)
    y = 1.5 * HEX_RAIO_KM * r
    lat = ORIGEM_LAT + y / 110.574
    lon = ORIGEM_LON + x / (111.320 * math.cos(math.radians(ORIGEM_LAT)))
    return lat, lon


def _poligono_hex(lat, lon, escala=0.95):
    """Vértices do hexágono (lon, lat), com leve folga entre as células."""
    pontos = []
    for i in range(6):
        ang = math.radians(60 * i + 30)
        dx = HEX_RAIO_KM * escala * math.cos(ang)
        dy = HEX_RAIO_KM * escala * math.sin(ang)
        pontos.append([lon + dx / (111.320 * math.cos(math.radians(lat))), lat + dy / 110.574])
    pontos.append(pontos[0])
    return pontos


def construir_hexagonos(dados_ibge):
    """Uma linha por município, com posição da célula e indicadores do IBGE."""
    linhas = []
    for codigo, nome in MUNICIPIOS.items():
        q, r = HEX_CELULAS[nome]
        lat, lon = _axial_para_latlon(q, r)
        linhas.append({"codigo": codigo, "municipio": nome, "q": q, "r": r,
                       "lat": lat, "lon": lon, "poly": _poligono_hex(lat, lon)})
    hexes = pd.DataFrame(linhas)
    campos = ["populacao_2022", "pib_total_mil_reais", "vab_agropecuaria_mil_reais",
              "vab_industria_mil_reais", "vab_servicos_mil_reais", "vab_administracao_mil_reais"]
    base = dados_ibge[["municipio"] + [c for c in campos if c in dados_ibge.columns]]
    hexes = hexes.merge(base, on="municipio", how="left")
    for c in campos:
        if c not in hexes.columns:
            hexes[c] = np.nan
    pop = pd.to_numeric(hexes["populacao_2022"], errors="coerce")
    pib = pd.to_numeric(hexes["pib_total_mil_reais"], errors="coerce")
    hexes["pib_per_capita"] = np.where(pop > 0, pib * 1000 / pop, np.nan)
    hexes = hexes.sort_values("municipio").reset_index(drop=True)
    hexes.insert(0, "hex_id", [f"RMBH-{i:02d}" for i in range(1, len(hexes) + 1)])
    return hexes


@st.cache_data(ttl=2592000, show_spinner=False)
def _baixar_contorno_mg():
    """Contorno de Minas Gerais (IBGE). Uma única requisição leve; falha não é guardada em cache."""
    url = f"{IBGE_MALHAS}/estados/31?formato=application/vnd.geo+json&qualidade=minima"
    resposta = requests.get(url, timeout=(4, 10), headers={"User-Agent": "ORMBH-IA/4.0"})
    resposta.raise_for_status()
    conteudo = resposta.json()
    if not isinstance(conteudo, dict) or conteudo.get("type") not in ("Feature", "FeatureCollection"):
        raise ValueError("Contorno inválido.")
    return conteudo


def carregar_contorno_mg():
    try:
        return _baixar_contorno_mg()
    except Exception:
        return None  # o mapa continua funcionando, apenas sem o traço do contorno


def _rampa_cor(p):
    """Cor contínua (verde-terra) para a posição relativa p entre 0 e 1."""
    paradas = [(0.00, (232, 218, 160)), (0.25, (190, 199, 125)), (0.50, (120, 168, 108)),
               (0.75, (56, 126, 86)), (1.00, (18, 78, 62))]
    p = max(0.0, min(1.0, float(p)))
    for (p0, c0), (p1, c1) in zip(paradas, paradas[1:]):
        if p <= p1:
            t = (p - p0) / (p1 - p0)
            return [int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3)]
    return list(paradas[-1][1])


ROTULOS_CURTOS = {"São Joaquim de Bicas": "S. J. de Bicas", "Taquaraçu de Minas": "Taquaraçu", "Ribeirão das Neves": "R. das Neves",
                  "São José da Lapa": "S. J. da Lapa", "Pedro Leopoldo": "P. Leopoldo", "Belo Horizonte": "Belo Horizonte"}


def _rotulo_ascii(texto):
    """Rótulo sem acentos: o TextLayer só desenha o alfabeto básico. O cursor mostra o nome completo."""
    texto = ROTULOS_CURTOS.get(str(texto), str(texto))
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")


def _fmt_valor(v, unidade):
    if pd.isna(v):
        return "indisponível"
    return f"{v:,.0f}".replace(",", ".") + f" {unidade}"


def exibir_mapa_hexagonal(hexes, lente, vista, municipio_foco, mostrar_nomes=True):
    """Mapa 3D (pydeck): um hexágono por município; altura e cor = posição relativa na lente."""
    coluna, unidade, _ = LENTES[lente]
    dados = hexes.copy()
    valores = pd.to_numeric(dados[coluna], errors="coerce")
    pct = valores.rank(pct=True).fillna(0.0)
    dados["color"] = [_rampa_cor(p) + [235] if pd.notna(v) else [150, 150, 150, 200] for p, v in zip(pct, valores)]
    dados.loc[dados["municipio"] == municipio_foco, "color"] = pd.Series([[255, 176, 32, 250]] * int((dados["municipio"] == municipio_foco).sum()), index=dados.index[dados["municipio"] == municipio_foco])
    dados["elev"] = (1200 + 9500 * pct).round(0)
    dados["tip"] = [f"{n}\n{lente}: {_fmt_valor(v, unidade)}" for n, v in zip(dados["municipio"], valores)]
    dados["label_pos"] = [[lo, la, e + 400] for lo, la, e in zip(dados["lon"], dados["lat"], dados["elev"])]
    dados["rotulo"] = dados["municipio"].apply(_rotulo_ascii)
    registros = dados[["codigo", "municipio", "rotulo", "poly", "color", "elev", "tip", "label_pos"]].to_dict("records")

    camadas = []
    contorno = carregar_contorno_mg()
    if contorno is not None:
        camadas.append(pdk.Layer("GeoJsonLayer", id="contorno-mg", data=contorno, stroked=True, filled=True,
                                 get_fill_color=[255, 255, 255, 18], get_line_color=[168, 92, 30, 230],
                                 get_line_width=900, line_width_min_pixels=2, pickable=False))
    if vista != "Grande BH":
        ctx = [{"nome": _rotulo_ascii(n), "pos": [lo, la]} for n, (la, lo) in CIDADES_MG.items()]
        camadas.append(pdk.Layer("ScatterplotLayer", id="cidades-mg", data=ctx, get_position="pos", get_radius=5500,
                                 get_fill_color=[90, 90, 90, 200], pickable=False))
        if vista == "Minas Gerais":
            camadas.append(pdk.Layer("TextLayer", id="rotulos-cidades", data=ctx, get_position="pos", get_text="nome",
                                     get_size=11, get_color=[60, 60, 60, 230], get_pixel_offset=[0, -10], pickable=False))
    camadas.append(pdk.Layer("PolygonLayer", id="hex", data=registros, get_polygon="poly", get_fill_color="color",
                             get_elevation="elev", extruded=True, wireframe=False, stroked=False,
                             pickable=True, auto_highlight=True, opacity=0.95))
    foco = dados[dados["municipio"] == municipio_foco]
    if not foco.empty:
        camadas.append(pdk.Layer("PolygonLayer", id="hex-foco", data=[{"poly": foco.iloc[0]["poly"]}],
                                 get_polygon="poly", filled=False, stroked=True,
                                 get_line_color=[255, 176, 32, 255], get_line_width=260,
                                 line_width_min_pixels=3, pickable=False))
    if vista == "Grande BH":
        if mostrar_nomes:
          camadas.append(pdk.Layer("TextLayer", id="rotulos-hex", data=registros, get_position="label_pos",
                                   get_text="rotulo", get_size=11, get_color=[255, 255, 255, 255],
                                   outline_width=4, outline_color=[10, 30, 22, 235], font_settings={"sdf": True, "fontSize": 64, "radius": 14, "buffer": 8},
                                   get_pixel_offset=[0, 0], pickable=False))
    else:
        camadas.append(pdk.Layer("ScatterplotLayer", id="anel-rmbh",
                                 data=[{"pos": [ORIGEM_LON, ORIGEM_LAT]}], get_position="pos",
                                 get_radius=70000, stroked=True, filled=False,
                                 get_line_color=[255, 176, 32, 220], line_width_min_pixels=2, pickable=False))

    v = VISTAS_MAPA[vista]
    deck = pdk.Deck(
        layers=camadas,
        initial_view_state=pdk.ViewState(latitude=v["latitude"], longitude=v["longitude"], zoom=v["zoom"],
                                         pitch=v["pitch"], bearing=0),
        map_style="https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json",
        tooltip={"text": "{tip}"},
    )
    escolhido = None
    try:
        evento = st.pydeck_chart(deck, height=640, on_select="rerun", selection_mode="single-object",
                                 key=f"mapa_rmbh_{vista}")
        objetos = (evento.selection.objects or {}).get("hex") if evento is not None else None
        if objetos:
            escolhido = objetos[0].get("municipio")
    except Exception:
        # Streamlit sem seleção de objetos no PyDeck: mantém o mapa, sem clique.
        st.pydeck_chart(deck, height=640)
    st.caption(f"Lente: {lente} · altura e cor = posição relativa entre os 34 municípios · valores reais no cursor.")
    return escolhido
