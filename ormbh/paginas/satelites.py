"""Central de Satélites e Território de Minas Gerais."""
from datetime import datetime, timezone

import folium
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
from folium.plugins import HeatMap
from streamlit_folium import st_folium

from ..config import COORDENADAS_MUNICIPIOS, MUNICIPIOS
from ..malhas import carregar_malhas_50, cor_municipio
from ..metropolitano import previsao_open_meteo, status_weather


def _iframe(url, height=650):
    components.html(f'<iframe src="{url}" style="width:100%;height:{height}px;border:0;border-radius:10px" loading="lazy" allow="fullscreen"></iframe>', height=height + 10, scrolling=False)


@st.cache_data(ttl=900, show_spinner=False)
def _firms_csv(key, sensor, days):
    url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{sensor}/-51,-23,-39,-14/{days}"
    response = requests.get(url, timeout=(8, 30), headers={"User-Agent": "ORMBH-IA/6.0"})
    response.raise_for_status()
    from io import StringIO
    return pd.read_csv(StringIO(response.text))


def _mapa_firms(df):
    mapa = folium.Map(location=[-19.6, -44.0], zoom_start=7, tiles="OpenStreetMap", control_scale=True)
    for row in df.head(3000).itertuples(index=False):
        try:
            lat, lon = float(row.latitude), float(row.longitude)
        except Exception:
            continue
        folium.CircleMarker([lat, lon], radius=4, color="#e74c3c", fill=True, fill_color="#ff6b35", fill_opacity=.78, tooltip="Foco térmico · NASA FIRMS").add_to(mapa)
    return mapa


def render(*args):
    st.markdown('<div class="section-title">Central de Satélites · Satellite Intelligence Center</div>', unsafe_allow_html=True)
    st.write("Três instrumentos complementares para observação ambiental, além do Windy como camada meteorológica auxiliar: atmosfera, focos de calor e imagem global.")
    tab_goes, tab_firms, tab_worldview, tab_windy, tab_sources = st.tabs(["🛰️ GOES-19 · Atmosfera", "🔥 NASA FIRMS · Focos", "🌎 NASA Worldview · GIBS", "🌧️ Windy · Meteorologia", "Fontes"])
    with tab_goes:
        st.subheader("GOES-19 / GOES East")
        st.caption("NOAA/NESDIS · Advanced Baseline Imager · atualização nominal de 10 minutos")
        c1, c2, c3 = st.columns(3)
        with c1:
            sector = st.selectbox("Setor", ["América do Sul — Sul", "América do Sul — Norte"], key="goes_sector_ormbh")
        with c2:
            product = st.selectbox("Produto espectral", ["GeoColor · Dia / noite", "Infravermelho · Banda 13", "Vapor d'água · Banda 08", "Visível · Banda 02"], key="goes_product_ormbh")
        with c3:
            window = st.selectbox("Janela", ["2 horas · 12 imagens", "4 horas · 24 imagens"], key="goes_window_ormbh")
        bands = {"GeoColor · Dia / noite": "GEOCOLOR", "Infravermelho · Banda 13": "13", "Vapor d'água · Banda 08": "08", "Visível · Banda 02": "02"}
        sector_code = "ssa" if sector.endswith("Sul") else "nsa"
        count = 12 if window.startswith("2") else 24
        url = f"https://www.goes.noaa.gov/sector_band.php?band={bands[product]}&length={count}&sat=G19&sector={sector_code}"
        _iframe(url, 760)
        st.info("Produto de observação e pesquisa. Não substitui avisos do INMET, CEMADEN ou Defesa Civil.")
        st.markdown(f"[Abrir visualizador original da NOAA ↗]({url})")
    with tab_firms:
        st.subheader("NASA FIRMS · Active Fires")
        st.write("Detecções térmicas dentro do retângulo de Minas Gerais. Um foco de calor não confirma, isoladamente, um incêndio.")
        try:
            key = str(st.secrets.get("FIRMS_MAP_KEY", "")).strip()
        except Exception:
            key = ""
        sensor_labels = {"VIIRS NOAA-20": "VIIRS_NOAA20_NRT", "VIIRS NOAA-21": "VIIRS_NOAA21_NRT", "VIIRS Suomi-NPP": "VIIRS_SNPP_NRT", "MODIS Terra/Aqua": "MODIS_NRT"}
        c1, c2 = st.columns(2)
        with c1: sensor_label = st.selectbox("Sensor", list(sensor_labels), key="firms_sensor_ormbh")
        with c2: days_label = st.selectbox("Janela", ["Últimas 24 horas", "Últimos 2 dias", "Últimos 5 dias"], key="firms_days_ormbh")
        if not key:
            st.warning("Configure FIRMS_MAP_KEY nos Secrets do Streamlit para ativar as detecções ao vivo.")
            st.markdown("[Solicitar MAP_KEY gratuita na NASA FIRMS ↗](https://firms.modaps.eosdis.nasa.gov/api/map_key/)")
        else:
            try:
                days = {"Últimas 24 horas": 1, "Últimos 2 dias": 2, "Últimos 5 dias": 5}[days_label]
                df = _firms_csv(key, sensor_labels[sensor_label], days)
                st_folium(_mapa_firms(df), height=590, use_container_width=True, returned_objects=[], key="firms_map_ormbh")
                st.metric("Detecções recebidas", len(df))
                st.download_button("⬇️ Baixar detecções CSV", df.to_csv(index=False).encode("utf-8"), "ormbh_firms.csv", "text/csv")
            except Exception as exc:
                st.error(f"Não foi possível consultar a NASA FIRMS nesta tentativa: {exc}")
        st.caption("Fonte: NASA LANCE FIRMS · Near Real-Time. Horários em UTC e dados sujeitos a latência, nuvens e revisão.")
    with tab_worldview:
        st.subheader("NASA Worldview · GIBS")
        products = {"VIIRS Suomi-NPP · True Color": "VIIRS_SNPP_CorrectedReflectance_TrueColor", "VIIRS NOAA-20 · True Color": "VIIRS_NOAA20_CorrectedReflectance_TrueColor", "VIIRS NOAA-21 · True Color": "VIIRS_NOAA21_CorrectedReflectance_TrueColor", "MODIS Terra · True Color": "MODIS_Terra_CorrectedReflectance_TrueColor", "MODIS Terra · Aerossóis": "MODIS_Terra_Aerosol"}
        product_label = st.selectbox("Camada NASA GIBS", list(products), key="worldview_product_ormbh")
        obs_date = st.date_input("Data de observação (UTC)", value=datetime.now(timezone.utc).date(), max_value=datetime.now(timezone.utc).date(), key="worldview_date_ormbh")
        mapa = folium.Map(location=[-19.6, -44.0], zoom_start=6, tiles="OpenStreetMap", control_scale=True)
        folium.WmsTileLayer(url="https://gibs.earthdata.nasa.gov/wms/epsg3857/best/wms.cgi", layers=products[product_label], name=f"NASA GIBS · {product_label}", fmt="image/jpeg", transparent=False, version="1.1.1", attr="NASA GIBS", time=obs_date.isoformat(), overlay=True, control=True, show=True).add_to(mapa)
        folium.LayerControl(collapsed=False).add_to(mapa)
        st_folium(mapa, height=650, use_container_width=True, returned_objects=[], key="worldview_map_ormbh")
        st.caption(f"NASA GIBS · {product_label} · {obs_date.isoformat()}")
    with tab_windy:
        st.subheader("Windy · camada meteorológica auxiliar")
        _iframe("https://embed.windy.com/embed2.html?lat=-19.6&lon=-44.0&detailLat=-19.6&detailLon=-44.0&zoom=6&level=surface&overlay=satellite&product=ecmwf&calendar=now&type=map&location=coordinates", 650)
    with tab_sources:
        for name, url, desc in [("INPE · DSAT", "https://www.cptec.inpe.br/dsat/", "Produtos e imagens meteorológicas"), ("INPE · TerraBrasilis", "https://terrabrasilis.dpi.inpe.br/", "Uso da terra e observação geoespacial"), ("CEMADEN", "https://www.gov.br/cemaden/pt-br/assuntos/mapa-interativo", "Chuva, radar e risco de desastres"), ("INMET", "https://alertas2.inmet.gov.br/", "Avisos meteorológicos oficiais"), ("NOAA GOES", "https://www.goes.noaa.gov/", "Satélite geoestacionário GOES-19"), ("NASA FIRMS", "https://firms.modaps.eosdis.nasa.gov/", "Focos de calor"), ("NASA Worldview", "https://worldview.earthdata.nasa.gov/", "Imagens globais")]:
            st.markdown(f"<div class='source-note'><b>{name}</b><br>{desc}<br><a href='{url}' target='_blank'>Abrir fonte ↗</a></div>", unsafe_allow_html=True)


def territorio(*args):
    st.markdown('<div class="section-title">Território · Minas Gerais</div>', unsafe_allow_html=True)
    st.write("Painel territorial fixo em Minas Gerais. Os pontos representam as 50 cidades monitoradas do recorte RMBH + Colar e usam leitura meteorológica atual, não bolhas aleatórias.")
    lente = st.radio("Lente territorial", ["Municípios monitorados", "Temperatura atual", "Sinais meteorológicos"], horizontal=True, key="territorio_lente_ormbh")
    periodo = st.selectbox("Período de referência", ["Agora", "Últimas 24 horas", "Últimos 3 dias", "Últimos 5 dias"], key="territorio_periodo_ormbh")
    mapa = folium.Map(location=[-18.6, -44.6], zoom_start=6.2, tiles="OpenStreetMap", control_scale=True)
    # Malha do estado de MG (código UF 31) como contorno visual de enquadramento.
    try:
        estado = requests.get("https://servicodados.ibge.gov.br/api/v3/malhas/estados/31?formato=application/vnd.geo+json", timeout=30).json()
        folium.GeoJson(estado, name="Limite de Minas Gerais", style_function=lambda f: {"color": "#f5b84a", "weight": 3, "fillOpacity": 0.03}).add_to(mapa)
    except Exception:
        pass
    rows = []
    for nome, (lat, lon) in COORDENADAS_MUNICIPIOS.items():
        leitura = previsao_open_meteo(lat, lon)
        rows.append({"municipio": nome, "lat": lat, "lon": lon, **(leitura or {})})
    df = pd.DataFrame(rows)
    for coluna in ("temperatura", "umidade", "chuva", "vento", "codigo", "atualizado"):
        if coluna not in df:
            df[coluna] = None
    temps = pd.to_numeric(df.get("temperatura"), errors="coerce")
    lo, hi = temps.min(skipna=True), temps.max(skipna=True)
    def cor_temp(valor):
        if pd.isna(valor):
            return "#64748b"
        p = 0.5 if hi == lo else float((valor - lo) / (hi - lo))
        if p < .5:
            q = p * 2
            rgb = tuple(round(a + (b - a) * q) for a, b in zip((30, 110, 220), (245, 205, 60)))
        else:
            q = (p - .5) * 2
            rgb = tuple(round(a + (b - a) * q) for a, b in zip((245, 205, 60), (215, 45, 45)))
        return "#%02x%02x%02x" % rgb
    for row in df.itertuples(index=False):
        temp = getattr(row, "temperatura", None)
        cond = status_weather(getattr(row, "codigo", None))
        cor = "#55c98a" if lente == "Municípios monitorados" else cor_temp(temp)
        valor = "N/D" if pd.isna(temp) else f"{float(temp):.1f} °C"
        popup = (f"<b>{row.municipio}</b><br>Temperatura: {valor}<br>Condição: {cond}<br>"
                 f"Umidade: {getattr(row, 'umidade', 'N/D') or 'N/D'}%<br>"
                 f"Chuva: {getattr(row, 'chuva', 'N/D') or 'N/D'} mm<br>"
                 f"Vento: {getattr(row, 'vento', 'N/D') or 'N/D'} km/h")
        folium.CircleMarker([row.lat, row.lon], radius=8 if lente != "Municípios monitorados" else 6, color="white", weight=1.2, fill=True, fill_color=cor, fill_opacity=.9, tooltip=f"{row.municipio} · {valor}", popup=folium.Popup(popup, max_width=260)).add_to(mapa)
    folium.LayerControl(collapsed=False).add_to(mapa)
    st_folium(mapa, height=650, use_container_width=True, returned_objects=[], key="territorio_mg_ormbh")
    st.caption(f"Minas Gerais · lente: {lente} · período: {periodo}. Fonte meteorológica: Open-Meteo, sem chave. Azul = menor temperatura observada no recorte; vermelho = maior.")
    if lente != "Municípios monitorados":
        tabela = df[["municipio", "temperatura", "umidade", "chuva", "vento", "codigo"]].copy()
        tabela.columns = ["Município", "Temperatura (°C)", "Umidade (%)", "Chuva (mm)", "Vento (km/h)", "Código"]
        st.dataframe(tabela.sort_values("Temperatura (°C)", ascending=False, na_position="last"), use_container_width=True, hide_index=True)
