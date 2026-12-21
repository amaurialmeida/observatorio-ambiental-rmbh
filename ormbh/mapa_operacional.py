"""Mapa operacional do Painel Geral.

O modo 2D usa Folium/Leaflet para oferecer controle de camadas, bases Esri e
pop-ups clicáveis nas 50 cidades. O modo 3D continua usando pydeck, preservando
a tecnologia já existente para extrusão das fronteiras e elevação relativa.
"""
from __future__ import annotations

from html import escape

import folium
import pydeck as pdk
import streamlit as st
from streamlit_folium import st_folium

from .malhas import carregar_malhas_50, cor_municipio
from . import saude
from .metropolitano import previsao_open_meteo, status_weather
from .recorte import recorte_de
from .risco import (
    COR_SEM_DADOS,
    CORES_NIVEL,
    NIVEIS,
    aviso_limiares,
    com_reserva,
    nivel_ar,
    nivel_chuva,
    nivel_focos,
    temp_cache,
    ultima_semana,
)

# Mantém as duas bases solicitadas no botão de camadas do mapa 2D.
TILES = {
    "True color / imagem de satélite": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    "Mapa de referência": "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
}
# O pydeck usa rótulos curtos internamente para não alterar a interface atual.
TILES_3D = {
    "Satélite": TILES["True color / imagem de satélite"],
    "Terreno": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
}
CAMADAS = ["Fronteiras", "Dengue", "Chuva", "Queimadas", "Ar"]
# Ícones Material (:material/...) vêm da fonte do próprio Streamlit e aparecem igual no Chrome do Windows 10 e no Android.
# Emojis recentes (mosquito, tubo de ensaio, cubo) não existem nas fontes do Windows 10.
ROTULO_CAMADA = {
    "Fronteiras": ":material/border_outer: Fronteiras",
    "Dengue": ":material/pest_control: Dengue",
    "Chuva": ":material/water_drop: Chuva (mm)",
    "Queimadas": ":material/local_fire_department: Queimadas",
    "Ar": ":material/air: Qualidade do ar",
}
ROTULO_BASE = {"Satélite": ":material/satellite_alt: Satélite", "Terreno": ":material/terrain: Terreno"}
FONTE_CAMADA = {
    "Dengue": "Nível de alerta do InfoDengue na semana mais recente.",
    "Chuva": "Maior chuva diária prevista nos próximos 7 dias (Open-Meteo, modelo). Faixas: 20, 50 e 100 mm/dia.",
    "Queimadas": "Focos de calor VIIRS (NASA FIRMS) nas últimas 48 h dentro de cada município. 1, 3 e 10 focos separam os níveis. Zero focos não garante ausência de fogo.",
    "Ar": "AQI americano estimado pelo modelo CAMS (Open-Meteo), não medição de estação.",
}


def _hex_rgb(h):
    h = h.lstrip("#")
    return [int(h[i : i + 2], 16) for i in (0, 2, 4)]


def _cor_temp(valor, minimo, maximo):
    """Azul (frio) → amarelo (mediano) → vermelho (quente), relativo ao conjunto."""
    p = 0.5 if minimo == maximo else (valor - minimo) / (maximo - minimo)
    if p < 0.5:
        q, a, b = p * 2, (30, 110, 220), (245, 205, 60)
    else:
        q, a, b = (p - 0.5) * 2, (245, 205, 60), (215, 45, 45)
    return [round(x + (y - x) * q) for x, y in zip(a, b)]


@st.cache_data(ttl=86400, show_spinner=False)
def _base_geometrias():
    """Uma feição por município, com o ponto representativo dentro da fronteira."""
    from shapely.geometry import shape
    from shapely.ops import unary_union
    from .risco import _poligonos

    saida = []
    for item in carregar_malhas_50():
        geoms = _poligonos(item["geo"])
        if not geoms:
            continue
        uniao = unary_union(geoms)
        ponto = uniao.representative_point()
        saida.append(
            {
                "nome": item["municipio"],
                "geometry": uniao.__geo_interface__,
                "ponto": [ponto.x, ponto.y],
            }
        )
    return saida


def _niveis_camada(camada, chuva, dengue, ar, focos):
    """{município: (nível 0-3 ou None, texto do tooltip)} da camada escolhida."""
    r = {}
    if camada == "Dengue":
        for nome, serie in (dengue or {}).items():
            s = ultima_semana(serie)
            if s:
                n = min(max(int(s["nivel"]) - 1, 0), 3)
                inc = s.get("inc")
                r[nome] = (
                    n,
                    f"Dengue · SE {s.get('se')}: {s.get('casos')} casos"
                    + (f" · {inc:.0f}/100 mil" if inc is not None else "")
                    + f" · nível {NIVEIS[n]}",
                )
    elif camada == "Chuva":
        for nome, c in (chuva or {}).items():
            n = nivel_chuva(c["max_dia_mm"])
            r[nome] = (n, f"Chuva máx. diária prevista: {c['max_dia_mm']:.0f} mm · {NIVEIS[n]}")
    elif camada == "Queimadas":
        for nome, f in (focos or {}).items():
            n = nivel_focos(f["n"])
            r[nome] = (n, f"Focos de calor (48 h): {f['n']} · {NIVEIS[n]}")
    elif camada == "Ar":
        for nome, a in (ar or {}).items():
            n = nivel_ar(a["aqi"])
            r[nome] = (n, f"Qualidade do ar (modelo): AQI {a['aqi']:.0f} · {NIVEIS[n]}")
    return r


def _legenda_niveis():
    chips = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:5px;margin-right:14px;font-size:12px;color:#cfe2da">'
        f'<i style="width:11px;height:11px;border-radius:3px;background:rgb({c[0]},{c[1]},{c[2]});display:inline-block"></i>{n}</span>'
        for n, c in zip(NIVEIS, CORES_NIVEL)
    )
    cinza = (
        f'<span style="display:inline-flex;align-items:center;gap:5px;font-size:12px;color:#cfe2da">'
        f'<i style="width:11px;height:11px;border-radius:3px;background:rgb({COR_SEM_DADOS[0]},{COR_SEM_DADOS[1]},{COR_SEM_DADOS[2]});display:inline-block"></i>Sem dados</span>'
    )
    return f'<div style="margin:6px 0">{chips}{cinza}</div>'


def _legenda_temp(minimo, maximo):
    return (
        '<div style="margin:6px 0;font-size:12px;color:#cfe2da;display:flex;align-items:center;gap:8px">'
        f"<span>{minimo:.0f} °C</span>"
        '<span style="flex:0 0 140px;height:8px;border-radius:6px;background:linear-gradient(90deg,rgb(30,110,220),rgb(245,205,60),rgb(215,45,45))"></span>'
        f'<span>{maximo:.0f} °C</span><span style="color:#88a79c">bolhas: temperatura atual, relativa ao conjunto</span></div>'
    )


def _escolha(rotulo, opcoes, padrao, chave, formato=None, quebra=False):
    """quebra=True usa botões que passam para a linha de baixo quando faltar espaço (nenhum fica escondido no celular nem no Windows)."""
    try:
        if quebra:
            v = st.pills(rotulo, opcoes, default=padrao, key=chave, format_func=formato or str, label_visibility="collapsed")
            return v or padrao
        v = st.segmented_control(rotulo, opcoes, default=padrao, key=chave, format_func=formato or str, label_visibility="collapsed")
    except Exception:
        v = st.radio(rotulo, opcoes, horizontal=True, key=chave + "_r", format_func=formato or str, label_visibility="collapsed")
    return v or padrao


@st.cache_data(ttl=600, show_spinner=False)
def _leituras_temperatura():
    """Busca leituras atuais para as 50 cidades, reaproveitando o cache por município."""
    dados = {}
    from .config import COORDENADAS_MUNICIPIOS

    for nome, (lat, lon) in COORDENADAS_MUNICIPIOS.items():
        leitura = previsao_open_meteo(lat, lon) or {}
        dados[nome] = {
            "lat": lat,
            "lon": lon,
            "temperatura": leitura.get("temperatura"),
            "umidade": leitura.get("umidade"),
            "chuva": leitura.get("chuva"),
            "vento": leitura.get("vento"),
            "condicao": status_weather(leitura.get("codigo")),
            "atualizado": leitura.get("atualizado"),
        }
    saude.registrar_lote("temp", sum(1 for d in dados.values() if d["temperatura"] is not None), len(dados))
    return dados


def _fmt(v, unidade=""):
    if v is None:
        return "N/D"
    try:
        return f"{float(v):.1f} {unidade}".strip()
    except (TypeError, ValueError):
        return escape(str(v))


def _popup_meteorologico(nome, leitura):
    return (
        f"<div style='font-family:Arial,sans-serif;min-width:190px'>"
        f"<b style='font-size:15px'>{escape(nome)}</b><br>"
        f"Temperatura: {_fmt(leitura.get('temperatura'), '°C')}<br>"
        f"Umidade: {_fmt(leitura.get('umidade'), '%')}<br>"
        f"Chuva: {_fmt(leitura.get('chuva'), 'mm')}<br>"
        f"Vento: {_fmt(leitura.get('vento'), 'km/h')}<br>"
        f"Condição: {escape(str(leitura.get('condicao') or 'N/D'))}"
        f"</div>"
    )


_CSS_3D = "<style>" + "".join(
    f".ext{k}{{filter:{' '.join(['drop-shadow(0 3px 0 rgba(6,24,18,.95))'] * (1 + 2 * k))} drop-shadow(0 6px 5px rgba(0,0,0,.55));transition:filter .6s ease}}"
    for k in range(5)) + ".leaflet-overlay-pane svg{overflow:visible}</style>"


def _render_2d(feicoes, camada, niveis, base, bolhas, altura, key, avisos, cidade=None, em_3d=False):
    """Mapa Leaflet com LayerControl, bases Esri/OSM e pop-ups reais. Com em_3d, os municípios ganham altura (extrusão por sombras CSS),
    sem WebGL, e por isso aparecem em qualquer navegador."""
    mapa = folium.Map(location=[-19.90, -44.03], zoom_start=8.6, control_scale=True, tiles=None)
    if em_3d:
        mapa.get_root().header.add_child(folium.Element(_CSS_3D))
    folium.TileLayer(
        tiles=TILES["True color / imagem de satélite"],
        attr="Esri World Imagery",
        name="True color / imagem de satélite",
        overlay=False,
        control=True,
        show=base == "Satélite",
    ).add_to(mapa)
    folium.TileLayer(
        tiles=TILES["Mapa de referência"],
        attr="OpenStreetMap",
        name="Mapa de referência",
        overlay=False,
        control=True,
        show=base == "Terreno",
    ).add_to(mapa)

    fronteiras = folium.FeatureGroup(name="Fronteiras dos municípios", show=True)
    for f in feicoes:
        nome = f["nome"]
        if camada == "Fronteiras":
            cor = cor_municipio(nome)
            tip = f"{nome} · {recorte_de(nome)}"
        else:
            nivel, tip = niveis.get(nome, (None, "Sem dados desta fonte"))
            cor = "#64748b" if nivel is None else "#%02x%02x%02x" % tuple(CORES_NIVEL[nivel][:3])
        alt = 2 if camada == "Fronteiras" else (1 + nivel if nivel is not None else 0)
        folium.GeoJson(
            f["geometry"],
            name=nome,
            style_function=lambda _feature, fill=cor, a=alt: {"color": "#d8f3e6", "weight": 1.3, "fillColor": fill, "fillOpacity": 0.62 if not em_3d else 0.85,
                                                              **({"className": f"ext{a}"} if em_3d else {})},
            highlight_function=lambda _feature: {"color": "#ffffff", "weight": 3, "fillOpacity": 0.78},
            tooltip=folium.Tooltip(f"<b>{escape(nome)}</b><br>" + escape(str(tip)).replace("\n", "<br>")),
        ).add_to(fronteiras)
    fronteiras.add_to(mapa)

    # Nome de cada município em negrito, fonte pequena, com contorno escuro para ler sobre satélite e mapa claro.
    nomes_fg = folium.FeatureGroup(name="Nomes dos municípios", show=True)
    for f in feicoes:
        folium.Marker(
            location=[f["ponto"][1], f["ponto"][0]],
            icon=folium.DivIcon(
                icon_size=(120, 14), icon_anchor=(60, 7),
                html=("<div style='width:120px;text-align:center;font:700 10px Arial,sans-serif;color:#fff;white-space:nowrap;"
                      "text-shadow:-1px -1px 2px #000,1px -1px 2px #000,-1px 1px 2px #000,1px 1px 2px #000;pointer-events:none'>"
                      f"{escape(f['nome'])}</div>")),
        ).add_to(nomes_fg)
    nomes_fg.add_to(mapa)

    # Município escolhido no Painel Geral: o mapa enquadra a cidade e abre o balão com os dados da camada.
    alvo = next((f for f in feicoes if f["nome"] == cidade), None) if cidade else None
    if alvo:
        from shapely.geometry import shape
        minx, miny, maxx, maxy = shape(alvo["geometry"]).bounds
        mapa.fit_bounds([[miny, minx], [maxy, maxx]], max_zoom=11)
        _, texto = niveis.get(cidade, (None, "Sem dados desta fonte"))
        folium.CircleMarker(
            location=[alvo["ponto"][1], alvo["ponto"][0]], radius=12, color="#ffd54a", weight=3, fill=False,
            popup=folium.Popup(f"<div style='font-family:Arial,sans-serif;min-width:200px'><b style='font-size:15px'>{escape(cidade)}</b><br>"
                               f"{escape(str(texto))}</div>", max_width=300, show=True),
        ).add_to(mapa)

    if bolhas:
        leituras = _leituras_temperatura()
        bolhas_fg = folium.FeatureGroup(name="Bolhas de temperatura", show=True)
        valores = [v["temperatura"] for v in leituras.values() if v.get("temperatura") is not None]
        minimo, maximo = (min(valores), max(valores)) if valores else (0, 1)
        for f in feicoes:
            nome = f["nome"]
            leitura = leituras.get(nome, {})
            temperatura = leitura.get("temperatura")
            if temperatura is None:
                continue
            cor_rgb = _cor_temp(temperatura, minimo, maximo)
            cor = "#%02x%02x%02x" % tuple(cor_rgb)
            folium.CircleMarker(
                location=[f["ponto"][1], f["ponto"][0]],
                radius=9,
                color="#ffffff",
                weight=1.5,
                fill=True,
                fill_color=cor,
                fill_opacity=0.92,
                tooltip=f"{nome} · {temperatura:.1f} °C",
                popup=folium.Popup(_popup_meteorologico(nome, leitura), max_width=280),
            ).add_to(bolhas_fg)
        bolhas_fg.add_to(mapa)
        if valores:
            st.markdown(_legenda_temp(minimo, maximo), unsafe_allow_html=True)
        else:
            avisos.append("A temperatura não respondeu agora. As bolhas não foram desenhadas; nada foi estimado.")

    # Recolhido por padrão: aparece apenas o ícone cinza de camadas, como no mapa 6.
    # Ao clicar/abrir, o usuário vê as duas bases, as fronteiras e, quando ativa,
    # a camada de bolhas; o controle pode ser recolhido novamente pelo próprio Leaflet.
    folium.LayerControl(collapsed=True, position="topright").add_to(mapa)
    st_folium(mapa, height=altura, use_container_width=True, returned_objects=[], key=f"{key}_leaflet_{base}_{int(bolhas)}_{camada}_{cidade or ''}_{int(em_3d)}")


def abrir_camada(camada, cidade=None, key="mapa_op"):
    """Usado como on_click no Painel Geral: troca a camada do mapa e, se vier, destaca o município."""
    st.session_state[f"{key}_camada"] = camada
    st.session_state[f"{key}_cidade"] = cidade
    st.session_state["_mapa_aviso"] = camada


def render(chuva, dengue, ar, focos, tem_chave_firms, altura=560, key="mapa_op"):
    """Desenha os controles e o mapa; dados das camadas chegam já consultados pela página."""
    # Os botões de camada passam para a linha de baixo quando faltam pixels, em vez de ficarem cortados com degradê.
    st.markdown("<style>[data-testid='stButtonGroup'],[data-testid='stButtonGroup'] > div{display:flex !important;flex-wrap:wrap !important;"
                "overflow:visible !important;-webkit-mask-image:none !important;mask-image:none !important;height:auto !important;"
                "max-width:100% !important;gap:.35rem !important}[data-testid='stButtonGroup'] *{overflow:visible}</style>", unsafe_allow_html=True)
    c1, c2 = st.columns([1.1, 3])
    with c1:
        base = _escolha("Base do mapa", ["Satélite", "Terreno"], "Satélite", f"{key}_base", lambda b: ROTULO_BASE[b])
    with c2:
        camada = _escolha("Camada de dados", CAMADAS, "Fronteiras", f"{key}_camada", lambda c: ROTULO_CAMADA[c], quebra=True)
    t1, t2, _ = st.columns([1.2, 1, 2])
    bolhas = t1.toggle(":material/thermostat: Bolhas de temperatura", key=f"{key}_bolhas")
    em_3d = t2.toggle(":material/view_in_ar: 3D", key=f"{key}_3d")

    feicoes = _base_geometrias()
    if not feicoes:
        st.warning("As fronteiras do IBGE não carregaram agora. Tente atualizar em instantes.")
        return

    niveis = _niveis_camada(camada, chuva, dengue, ar, focos)
    cidade = st.session_state.get(f"{key}_cidade")
    if cidade:
        a, b = st.columns([4, 1])
        a.caption(f"Município em destaque: **{cidade}**")
        b.button("Limpar", key=f"{key}_limpar", on_click=lambda: st.session_state.update({f"{key}_cidade": None}), width="stretch")
    avisos = []
    if camada == "Queimadas" and not tem_chave_firms:
        avisos.append("A camada de queimadas precisa da chave gratuita da NASA FIRMS (FIRMS_MAP_KEY nos Secrets do Streamlit).")
    elif camada != "Fronteiras" and not niveis:
        avisos.append("Esta fonte não respondeu agora. Os municípios ficam cinza; nada foi estimado.")

    avancado = em_3d and st.checkbox("3D avançado (WebGL, pode ficar em branco em alguns navegadores)", key=f"{key}_3d_avancado")
    if not avancado:
        _render_2d(feicoes, camada, niveis, base, bolhas, altura, key, avisos, cidade, em_3d=em_3d)
        for aviso in avisos:
            st.warning(aviso)
    else:
        alfa = 150 if base == "Satélite" else 170
        registros, elevacao = [], {}
        for f in feicoes:
            nome = f["nome"]
            if camada == "Fronteiras":
                cor, elev, tip = _hex_rgb(cor_municipio(nome)) + [95], 500, f"{nome} · {recorte_de(nome)}"
            else:
                n, texto = niveis.get(nome, (None, "Sem dados desta fonte"))
                cor = (list(CORES_NIVEL[n][:3]) + [alfa]) if n is not None else list(COR_SEM_DADOS[:3]) + [110]
                elev = 300 + 1200 * n if n is not None else 150
                tip = f"{nome}\n{texto}"
            elevacao[nome] = elev
            registros.append({"type": "Feature", "geometry": f["geometry"], "properties": {"fill": cor, "elev": elev, "tip": tip}})
        camadas = [
            # Chão escuro desenhado pelo próprio deck.gl: o 3D não depende de nenhum mapa de fundo externo (que deixava o mapa branco).
            pdk.Layer("PolygonLayer", id="chao", data=[{"p": [[-46.4, -21.8], [-41.6, -21.8], [-41.6, -18.0], [-46.4, -18.0]]}],
                      get_polygon="p", get_fill_color=[15, 50, 42, 255], stroked=False, pickable=False),
            pdk.Layer(
                "GeoJsonLayer",
                id="fronteiras",
                data={"type": "FeatureCollection", "features": registros},
                get_fill_color="properties.fill",
                get_line_color=[35, 55, 48, 230],
                get_line_width=80,
                line_width_min_pixels=1,
                filled=True,
                stroked=True,
                extruded=True,
                elevation_scale=2.5,
                transitions={"getElevation": 1400, "getFillColor": 900},
                wireframe=True,
                get_elevation="properties.elev",
                pickable=True,
                auto_highlight=True,
                highlight_color=[255, 255, 255, 60],
            ),
        ]
        nomes3d = [{"pos": f["ponto"] + [elevacao.get(f["nome"], 0) + 40], "nome": f["nome"]} for f in feicoes]
        camadas.append(pdk.Layer("TextLayer", id="nomes", data=nomes3d, get_position="pos", get_text="nome", get_size=11, size_units="pixels",
                                 get_color=[255, 255, 255, 255], font_weight=700, outline_width=3, outline_color=[0, 0, 0, 230],
                                 get_alignment_baseline="'center'", get_text_anchor="'middle'", billboard=True, pickable=False))
        if bolhas:
            temps = com_reserva("temp", temp_cache)[0]
            if not temps:
                avisos.append("A temperatura não respondeu agora. As bolhas não foram desenhadas; nada foi estimado.")
            else:
                valores = list(temps.values())
                temp_min, temp_max = min(valores), max(valores)
                pts = []
                for f in feicoes:
                    t = temps.get(f["nome"])
                    if t is None:
                        continue
                    pts.append({"pos": f["ponto"] + [elevacao.get(f["nome"], 0) + 80], "cor": _cor_temp(t, temp_min, temp_max) + [245], "tip": f"{f['nome']}\nTemperatura atual: {t:.1f} °C"})
                camadas.append(pdk.Layer("ScatterplotLayer", id="temperatura", data=pts, get_position="pos", get_fill_color="cor", get_radius=1700, radius_min_pixels=6, radius_max_pixels=13, stroked=True, get_line_color=[255, 255, 255, 240], line_width_min_pixels=1.5, pickable=True))
                st.markdown(_legenda_temp(temp_min, temp_max), unsafe_allow_html=True)
        # Sem mapa de fundo: as bases externas (Esri e CARTO) deixavam o 3D branco em alguns navegadores.
        deck = pdk.Deck(layers=camadas, map_style=None, tooltip={"text": "{tip}"}, initial_view_state=pdk.ViewState(latitude=-19.90, longitude=-44.03, zoom=8.6, pitch=55, bearing=-12))
        st.pydeck_chart(deck, height=altura, key=f"{key}_deck_{int(bolhas)}")
        for aviso in avisos:
            st.warning(aviso)

    if camada != "Fronteiras":
        st.markdown(_legenda_niveis(), unsafe_allow_html=True)
    nota = FONTE_CAMADA.get(camada, "Fronteiras oficiais do IBGE; cada cor identifica um município.")
    if em_3d and not avancado:
        st.caption(f"{nota} Modo 3D: a altura de cada município mostra o nível da camada (mais alto = nível maior). Funciona em qualquer navegador. Imagens: Esri. Fronteiras: IBGE.")
    elif em_3d:
        st.caption(f"{nota} 3D avançado: maquete sem mapa de fundo; arraste com o botão direito (ou dois dedos) para girar e inclinar. Fronteiras: IBGE.")
    else:
        st.caption(f"{nota} Imagens: Esri. Fronteiras: IBGE.")
    if camada != "Fronteiras":
        aviso_limiares(curto=True)
