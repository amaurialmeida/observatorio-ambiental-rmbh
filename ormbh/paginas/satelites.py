"""Central de Satélites e Território de Minas Gerais."""
from datetime import datetime, timezone

import folium
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

from .. import saude, visibilidade
from ..config import COORDENADAS_MUNICIPIOS
from ..imagery import buscar_cenas_sentinel, data_legivel
from ..metropolitano import previsao_open_meteo, status_weather


def _iframe(url, height=650):
    components.html(f'<iframe src="{url}" style="width:100%;height:{height}px;border:0;border-radius:10px" loading="lazy" allow="fullscreen"></iframe>', height=height + 10, scrolling=False)


@st.cache_data(ttl=900, show_spinner=False)
def _firms_csv(key, sensor, days):
    url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{sensor}/-51,-23,-39,-14/{days}"
    response = requests.get(url, timeout=(8, 30), headers={"User-Agent": "ORMBH-IA/7.1"})
    response.raise_for_status()
    from io import StringIO
    return pd.read_csv(StringIO(response.text))


def _mapa_firms(df):
    mapa = folium.Map(location=[-19.6, -44.0], zoom_start=7, tiles="OpenStreetMap", control_scale=True)
    for row in df.itertuples(index=False):
        try:
            lat, lon = float(row.latitude), float(row.longitude)
        except Exception:
            continue
        data = getattr(row, "acq_date", "")
        hora = getattr(row, "acq_time", "")
        confianca = getattr(row, "confidence", "N/D")
        sensor = getattr(row, "instrument", "FIRMS")
        popup = f"<b>Foco térmico</b><br>Sensor: {sensor}<br>Data UTC: {data} {hora}<br>Confiança: {confianca}<br><small>Detecção não confirma isoladamente um incêndio.</small>"
        folium.CircleMarker([lat, lon], radius=4, color="#e74c3c", fill=True, fill_color="#ff6b35", fill_opacity=.78, tooltip="Foco térmico · NASA FIRMS", popup=folium.Popup(popup, max_width=280)).add_to(mapa)
    return mapa


def _mapa_cenas(cenas):
    mapa = folium.Map(location=[-19.85, -44.02], zoom_start=9, tiles="OpenStreetMap", control_scale=True)
    for cena in cenas:
        geometria = cena.get("geometria")
        if not geometria:
            continue
        nuvens = cena.get("nuvens")
        nuvens_txt = "N/D" if nuvens is None else f"{float(nuvens):.1f}%"
        folium.GeoJson(
            geometria,
            name=cena.get("id", "Cena Sentinel-2"),
            style_function=lambda feature: {"color": "#2f855a", "weight": 2, "fillOpacity": 0.08},
            highlight_function=lambda feature: {"color": "#f59e0b", "weight": 4, "fillOpacity": 0.18},
            tooltip=f"{cena.get('id')} · nuvens: {nuvens_txt}",
        ).add_to(mapa)
    folium.LayerControl(collapsed=False).add_to(mapa)
    return mapa


def _render_imagery_recente():
    st.subheader("Imagery recente · Sentinel-2 L2A")
    st.write("Cenas que intersectam o recorte RMBH + Colar. O catálogo mostra metadados e preview; o raster completo não é baixado pelo aplicativo.")
    c1, c2 = st.columns(2)
    with c1:
        cloud_max = st.slider("Cobertura máxima de nuvens", 0, 100, 60, 5, key="imagery_cloud_ormbh")
    with c2:
        dias = st.selectbox("Janela de busca", [30, 60, 90, 180], index=2, format_func=lambda x: f"Últimos {x} dias", key="imagery_days_ormbh")
    try:
        cenas = buscar_cenas_sentinel(cloud_max, dias, 12)
    except Exception as exc:
        st.warning(f"Catálogo Sentinel-2 indisponível nesta tentativa: {exc}")
        st.caption("A camada NASA GIBS continua disponível na aba NASA Worldview.")
        return
    if not cenas:
        st.info("Nenhuma cena Sentinel-2 encontrada com esse limite de nuvens e período.")
        return
    labels = [f"{c['id']} · {data_legivel(c['data'])} · nuvens {('N/D' if c['nuvens'] is None else f'{float(c['nuvens']):.1f}%')}" for c in cenas]
    escolha = st.selectbox("Cena em destaque", range(len(cenas)), format_func=lambda i: labels[i], key="imagery_scene_ormbh")
    cena = cenas[escolha]
    st_folium(_mapa_cenas(cenas), height=510, use_container_width=True, returned_objects=[], key="imagery_map_ormbh")
    c1, c2 = st.columns([1, 2])
    with c1:
        if cena.get("thumbnail"):
            st.image(cena["thumbnail"], caption="Preview fornecido pelo catálogo STAC", width="stretch")
    with c2:
        nuvens = "N/D" if cena.get("nuvens") is None else f"{float(cena['nuvens']):.1f}%"
        st.markdown(f"**Cena:** `{cena['id']}`  \n**Aquisição:** {data_legivel(cena['data'])}  \n**Cobertura de nuvens:** {nuvens}")
        if cena.get("visual"):
            st.markdown(f"[Abrir COG True Color original ↗]({cena['visual']})")
        st.caption("Fonte: Sentinel-2 L2A COGs · Element 84 Earth Search. Contém dados modificados Copernicus Sentinel.")


def render(*args):
    st.markdown('<div class="section-title">Central de Satélites · Satellite Intelligence Center</div>', unsafe_allow_html=True)
    st.write("Instrumentos complementares para observação ambiental, com fontes identificadas, cache e aviso quando a leitura é modelada ou preliminar.")
    rotulos = ["🛰️ GOES-19 · Atmosfera", "🔥 NASA FIRMS · Focos", "🌎 NASA Worldview · GIBS", "🗺️ Imagery recente", "🌧️ Windy · Meteorologia", "Fontes"]
    tab_goes, tab_firms, tab_worldview, tab_imagery, tab_windy, tab_sources = st.tabs(rotulos)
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
        sensor_labels = {"VIIRS NOAA-20": "VIIRS_NOAA20_NRT", "VIIRS NOAA-21": "VIIRS_NOAA21_NRT", "MODIS Terra/Aqua": "MODIS_NRT"}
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
        st.caption("Fontes operacionais: VIIRS NOAA-20, VIIRS NOAA-21 e MODIS NRT. Horários em UTC; dados sujeitos a latência, nuvens e revisão.")
    with tab_worldview:
        st.subheader("NASA Worldview · GIBS")
        products = {"VIIRS NOAA-20 · True Color": "VIIRS_NOAA20_CorrectedReflectance_TrueColor", "VIIRS NOAA-21 · True Color": "VIIRS_NOAA21_CorrectedReflectance_TrueColor", "MODIS Terra · True Color": "MODIS_Terra_CorrectedReflectance_TrueColor", "MODIS Terra · Aerossóis": "MODIS_Terra_Aerosol"}
        product_label = st.selectbox("Camada NASA GIBS", list(products), key="worldview_product_ormbh")
        obs_date = st.date_input("Data de observação (UTC)", value=datetime.now(timezone.utc).date(), max_value=datetime.now(timezone.utc).date(), key="worldview_date_ormbh")
        mapa = folium.Map(location=[-19.6, -44.0], zoom_start=6, tiles="OpenStreetMap", control_scale=True)
        folium.WmsTileLayer(url="https://gibs.earthdata.nasa.gov/wms/epsg3857/best/wms.cgi", layers=products[product_label], name=f"NASA GIBS · {product_label}", fmt="image/jpeg", transparent=False, version="1.1.1", attr="NASA GIBS", time=obs_date.isoformat(), overlay=True, control=True, show=True).add_to(mapa)
        folium.LayerControl(collapsed=False).add_to(mapa)
        st_folium(mapa, height=650, use_container_width=True, returned_objects=[], key="worldview_map_ormbh")
        st.caption(f"NASA GIBS · {product_label} · {obs_date.isoformat()}")
    with tab_imagery:
        _render_imagery_recente()
    with tab_windy:
        st.subheader("Windy · camada meteorológica auxiliar")
        _iframe("https://embed.windy.com/embed2.html?lat=-19.6&lon=-44.0&detailLat=-19.6&detailLon=-44.0&zoom=6&level=surface&overlay=satellite&product=ecmwf&calendar=now&type=map&location=coordinates", 650)
    with tab_sources:
        for name, url, desc in [("INPE · DSAT", "https://www.cptec.inpe.br/dsat/", "Produtos e imagens meteorológicas"), ("INPE · TerraBrasilis", "https://terrabrasilis.dpi.inpe.br/", "Uso da terra e observação geoespacial"), ("CEMADEN", "https://www.gov.br/cemaden/pt-br/assuntos/mapa-interativo", "Chuva, radar e risco de desastres"), ("INMET", "https://alertas2.inmet.gov.br/", "Avisos meteorológicos oficiais"), ("NOAA GOES", "https://www.goes.noaa.gov/", "Satélite geoestacionário GOES-19"), ("NASA FIRMS", "https://firms.modaps.eosdis.nasa.gov/", "Focos de calor"), ("NASA Worldview", "https://worldview.earthdata.nasa.gov/", "Imagens globais"), ("Element 84 Earth Search", "https://earth-search.aws.element84.com/v1/", "Catálogo STAC Sentinel-2")]:
            st.markdown(f"<div class='source-note'><b>{name}</b><br>{desc}<br><a href='{url}' target='_blank'>Abrir fonte ↗</a></div>", unsafe_allow_html=True)


def territorio(*args):
    st.markdown('<div class="section-title">Território · Minas Gerais</div>', unsafe_allow_html=True)
    st.write("Painel territorial fixo em Minas Gerais. Os pontos representam as 50 cidades monitoradas do recorte RMBH + Colar e usam leitura meteorológica atual, não bolhas aleatórias.")
    lentes, fmt_lente = visibilidade.opcoes("territorio_lente", ["Municípios monitorados", "Temperatura atual", "Sinais meteorológicos"])
    if not lentes:
        st.info("Nenhuma lente territorial está disponível no momento.")
        visibilidade.painel_opcoes("territorio_lente", ["Municípios monitorados", "Temperatura atual", "Sinais meteorológicos"])
        return
    lente = st.radio("Lente territorial", lentes, horizontal=True, key="territorio_lente_ormbh", format_func=fmt_lente)
    visibilidade.painel_opcoes("territorio_lente", ["Municípios monitorados", "Temperatura atual", "Sinais meteorológicos"])
    periodo = st.selectbox("Período de referência", ["Agora", "Últimas 24 horas", "Últimos 3 dias", "Últimos 5 dias"], key="territorio_periodo_ormbh")
    mapa = folium.Map(location=[-18.6, -44.6], zoom_start=6.2, tiles="OpenStreetMap", control_scale=True)
    try:
        estado = requests.get("https://servicodados.ibge.gov.br/api/v3/malhas/estados/31?formato=application/vnd.geo+json", timeout=30).json()
        folium.GeoJson(estado, name="Limite de Minas Gerais", style_function=lambda f: {"color": "#f5b84a", "weight": 3, "fillOpacity": 0.03}).add_to(mapa)
    except Exception:
        pass
    rows = []
    for nome, (lat, lon) in COORDENADAS_MUNICIPIOS.items():
        leitura = previsao_open_meteo(lat, lon)
        rows.append({"municipio": nome, "lat": lat, "lon": lon, **(leitura or {})})
    saude.registrar_lote("temp", sum(1 for r in rows if r.get("temperatura") is not None), len(rows))
    df = pd.DataFrame(rows)
    for coluna in ("temperatura", "umidade", "chuva", "vento", "codigo", "atualizado"):
        if coluna not in df:
            df[coluna] = None
    temps = pd.to_numeric(df.get("temperatura"), errors="coerce")
    lo, hi = temps.min(skipna=True), temps.max(skipna=True)
    def cor_temp(valor):
        if pd.isna(valor): return "#64748b"
        p = 0.5 if hi == lo else float((valor - lo) / (hi - lo))
        if p < .5:
            q = p * 2; rgb = tuple(round(a + (b - a) * q) for a, b in zip((30, 110, 220), (245, 205, 60)))
        else:
            q = (p - .5) * 2; rgb = tuple(round(a + (b - a) * q) for a, b in zip((245, 205, 60), (215, 45, 45)))
        return "#%02x%02x%02x" % rgb
    for row in df.itertuples(index=False):
        temp = getattr(row, "temperatura", None); cond = status_weather(getattr(row, "codigo", None)); cor = "#55c98a" if lente == "Municípios monitorados" else cor_temp(temp)
        valor = "N/D" if pd.isna(temp) else f"{float(temp):.1f} °C"
        popup = f"<b>{row.municipio}</b><br>Temperatura: {valor}<br>Condição: {cond}<br>Umidade: {getattr(row, 'umidade', 'N/D') or 'N/D'}%<br>Chuva: {getattr(row, 'chuva', 'N/D') or 'N/D'} mm<br>Vento: {getattr(row, 'vento', 'N/D') or 'N/D'} km/h"
        folium.CircleMarker([row.lat, row.lon], radius=8 if lente != "Municípios monitorados" else 6, color="white", weight=1.2, fill=True, fill_color=cor, fill_opacity=.9, tooltip=f"{row.municipio} · {valor}", popup=folium.Popup(popup, max_width=260)).add_to(mapa)
    folium.LayerControl(collapsed=False).add_to(mapa)
    st_folium(mapa, height=650, use_container_width=True, returned_objects=[], key="territorio_mg_ormbh")
    st.caption(f"Minas Gerais · lente: {lente} · período: {periodo}. Fonte meteorológica: Open-Meteo, sem chave. Azul = menor temperatura observada no recorte; vermelho = maior.")
    if lente != "Municípios monitorados":
        tabela = df[["municipio", "temperatura", "umidade", "chuva", "vento", "codigo"]].copy(); tabela.columns = ["Município", "Temperatura (°C)", "Umidade (%)", "Chuva (mm)", "Vento (km/h)", "Código"]
        st.dataframe(tabela.sort_values("Temperatura (°C)", ascending=False, na_position="last"), width="stretch", hide_index=True)
