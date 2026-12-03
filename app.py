import json
from pathlib import Path

import pandas as pd
import pydeck as pdk
import plotly.express as px
import streamlit as st

# ============================================================
# ORMBH-IA | Observatório da Região Metropolitana de Belo Horizonte
# Protótipo visual: estrutura pronta para receber dados oficiais.
# Não apresenta indicadores ou ocorrências fictícias como reais.
# ============================================================

st.set_page_config(
    page_title="ORMBH-IA | Inteligência Ambiental",
    page_icon="🌎",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Identidade visual ----------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
    :root {
        --bg: #08111d;
        --panel: #101d2b;
        --panel2: #142436;
        --line: rgba(148, 163, 184, .16);
        --muted: #91a4b8;
        --text: #e8f0f7;
        --green: #36d399;
        --cyan: #54c8e8;
        --amber: #f5bd55;
    }
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: radial-gradient(circle at 75% 0%, #132b3b 0, #08111d 42%); color: var(--text); }
    [data-testid="stSidebar"] { background: #0b1724; border-right: 1px solid var(--line); }
    [data-testid="stHeader"] { background: rgba(8,17,29,.85); }
    h1, h2, h3 { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -.03em; }
    .brand { font-family: 'Space Grotesk'; font-size: 1.05rem; font-weight: 700; letter-spacing: .08em; color: #eaf5ff; }
    .brand span { color: var(--green); }
    .eyebrow { color: var(--green); font-size: .72rem; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; }
    .subtle { color: var(--muted); }
    .metric-card {
        background: linear-gradient(145deg, rgba(20,36,54,.96), rgba(13,27,42,.96));
        border: 1px solid var(--line); border-radius: 14px; padding: 15px 17px;
        min-height: 112px;
    }
    .metric-label { color: #9fb1c3; font-size: .76rem; text-transform: uppercase; letter-spacing: .08em; }
    .metric-value { color: #f2f7fb; font-family: 'Space Grotesk'; font-size: 1.55rem; font-weight: 700; margin-top: 8px; }
    .metric-note { color: #8297aa; font-size: .75rem; margin-top: 2px; }
    .section-title { font-family: 'Space Grotesk'; font-size: 1.05rem; font-weight: 600; margin: .2rem 0 .7rem; }
    .panel {
        background: rgba(16,29,43,.88); border: 1px solid var(--line);
        border-radius: 14px; padding: 16px 18px;
    }
    .tag {
        display:inline-block; padding:4px 9px; border-radius:999px;
        background:rgba(54,211,153,.12); color:#62e6b2; border:1px solid rgba(54,211,153,.22);
        font-size:.68rem; font-weight:700; letter-spacing:.06em;
    }
    .notice {
        border:1px solid rgba(245,189,85,.28); background:rgba(245,189,85,.08);
        color:#e9d5a7; padding:10px 13px; border-radius:10px; font-size:.82rem;
    }
    .stSelectbox label, .stMultiSelect label, .stRadio label, .stFileUploader label { color:#c4d1dd !important; }
    div[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:10px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Cadastro inicial ----------
# Os códigos IBGE são identificadores; não são indicadores ambientais.
MUNICIPIOS = {
    "Belo Horizonte": "3106200",
    "Betim": "3106705",
    "Brumadinho": "3109006",
    "Contagem": "3118601",
    "Ibirité": "3129806",
    "Nova Lima": "3144805",
    "Ribeirão das Neves": "3154606",
    "Sabará": "3156700",
    "Santa Luzia": "3157807",
    "Vespasiano": "3171204",
}

LENTES = {
    "Visão geral": "Indicadores territoriais e ambientais",
    "Inundações": "Hidrografia, áreas inundáveis e registros de ocorrências",
    "Movimentos de massa": "Relevo, declividade e áreas suscetíveis",
    "Calor extremo": "Temperatura de superfície e cobertura vegetal",
    "Cobertura do solo": "Uso e cobertura da terra e mudanças territoriais",
    "Eventos climáticos": "Chuva, estiagem, tempestades e vendavais",
    "Infraestrutura e vulnerabilidade": "Equipamentos e população potencialmente exposta",
}

# ---------- Cabeçalho ----------
top1, top2 = st.columns([3, 1])
with top1:
    st.markdown('<div class="brand">ORMBH<span>·</span>IA</div>', unsafe_allow_html=True)
    st.markdown("## Observatório da Região Metropolitana de Belo Horizonte")
    st.markdown('<div class="subtle">Inteligência ambiental · Monitoramento climático · Análise territorial</div>', unsafe_allow_html=True)
with top2:
    st.markdown("<div style='text-align:right;padding-top:8px'><span class='tag'>PROTÓTIPO V1.0</span><br><br><span class='subtle'>Projeto-piloto metropolitano</span></div>", unsafe_allow_html=True)

st.markdown("---")

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("### 🌐 Explorador territorial")
    municipio = st.selectbox("Município", list(MUNICIPIOS.keys()), index=0)
    lente = st.selectbox("Lente temática", list(LENTES.keys()))
    st.caption(LENTES[lente])
    st.markdown("---")
    st.markdown("### Camadas de dados")
    show_boundary = st.checkbox("Limite municipal (GeoJSON)", value=True)
    show_events = st.checkbox("Ocorrências georreferenciadas (CSV)", value=True)
    st.markdown("---")
    st.markdown("### Carregar dados")
    geojson_file = st.file_uploader("Limites / células em GeoJSON", type=["geojson", "json"])
    events_file = st.file_uploader("Ocorrências em CSV", type=["csv"])
    indicators_file = st.file_uploader("Indicadores municipais em CSV", type=["csv"])
    st.caption("Os arquivos carregados são usados somente nesta sessão do protótipo.")

# ---------- Carregamento seguro dos arquivos ----------
geojson_data = None
events = pd.DataFrame()
indicators = pd.DataFrame()
upload_errors = []

if geojson_file is not None:
    try:
        geojson_data = json.loads(geojson_file.getvalue().decode("utf-8"))
    except Exception as exc:
        upload_errors.append(f"GeoJSON inválido: {exc}")

if events_file is not None:
    try:
        events = pd.read_csv(events_file)
        required = {"latitude", "longitude"}
        if not required.issubset(events.columns):
            upload_errors.append("O CSV de ocorrências precisa conter as colunas latitude e longitude.")
            events = pd.DataFrame()
    except Exception as exc:
        upload_errors.append(f"CSV de ocorrências inválido: {exc}")

if indicators_file is not None:
    try:
        indicators = pd.read_csv(indicators_file)
    except Exception as exc:
        upload_errors.append(f"CSV de indicadores inválido: {exc}")

for err in upload_errors:
    st.error(err)

# ---------- Dados municipais vindos do CSV, quando disponíveis ----------
municipal_row = None
if not indicators.empty:
    if "municipio" in indicators.columns:
        match = indicators[indicators["municipio"].astype(str).str.casefold() == municipio.casefold()]
        if not match.empty:
            municipal_row = match.iloc[0]

def display_value(row, column, suffix=""):
    if row is None or column not in row.index or pd.isna(row[column]):
        return "Aguardando dado"
    value = row[column]
    if isinstance(value, (int, float)):
        value = f"{value:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{value}{suffix}"

# ---------- Métricas ----------
st.markdown(f'<div class="eyebrow">{lente.upper()} · FICHA MUNICIPAL</div>', unsafe_allow_html=True)
st.markdown(f"### {municipio} <span style='font-size:.8rem;color:#91a4b8;font-weight:400'>· Minas Gerais, Brasil</span>", unsafe_allow_html=True)
st.caption(f"Código IBGE: {MUNICIPIOS[municipio]}  |  Escopo inicial: município-piloto")

metric_defs = [
    ("População", "populacao", " habitantes"),
    ("Área territorial", "area_km2", " km²"),
    ("Densidade", "densidade_hab_km2", " hab./km²"),
    ("IDHM", "idhm", ""),
]
cols = st.columns(4)
for col, (label, key, suffix) in zip(cols, metric_defs):
    with col:
        st.markdown(
            f"""<div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{display_value(municipal_row, key, suffix)}</div>
            <div class="metric-note">Fonte e ano a validar na base oficial</div>
            </div>""",
            unsafe_allow_html=True,
        )

st.markdown("<br>", unsafe_allow_html=True)

# ---------- Mapa e painel lateral ----------
map_col, info_col = st.columns([1.85, 1], gap="large")

with map_col:
    st.markdown('<div class="section-title">Explorador geoespacial</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtle" style="font-size:.8rem;margin-bottom:8px">Selecione camadas e explore os dados territoriais disponíveis.</div>', unsafe_allow_html=True)

    layers = []
    if geojson_data is not None and show_boundary:
        layers.append(
            pdk.Layer(
                "GeoJsonLayer",
                data=geojson_data,
                stroked=True,
                filled=True,
                get_fill_color=[54, 211, 153, 35],
                get_line_color=[54, 211, 153, 210],
                line_width_min_pixels=2,
                pickable=True,
                auto_highlight=True,
            )
        )

    if not events.empty and show_events:
        event_data = events.copy()
        event_data["latitude"] = pd.to_numeric(event_data["latitude"], errors="coerce")
        event_data["longitude"] = pd.to_numeric(event_data["longitude"], errors="coerce")
        event_data = event_data.dropna(subset=["latitude", "longitude"])
        if not event_data.empty:
            layers.append(
                pdk.Layer(
                    "ScatterplotLayer",
                    data=event_data,
                    get_position="[longitude, latitude]",
                    get_radius=500,
                    get_fill_color=[245, 189, 85, 190],
                    get_line_color=[255, 255, 255, 180],
                    line_width_min_pixels=1,
                    pickable=True,
                )
            )

    view_state = pdk.ViewState(latitude=-19.92, longitude=-43.94, zoom=9.2, pitch=35)
    deck = pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
        tooltip={"text": "{name}\n{tipo}\n{data}"},
    )
    st.pydeck_chart(deck, use_container_width=True, height=510)

    if geojson_data is None and events.empty:
        st.info(
            "Mapa-base centralizado na RMBH. Para exibir limites municipais, células ou ocorrências reais, "
            "carregue um GeoJSON e/ou CSV na barra lateral. Nenhuma área de risco fictícia é desenhada."
        )

with info_col:
    st.markdown('<div class="section-title">Inteligência territorial</div>', unsafe_allow_html=True)
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("**Indicadores socioeconômicos**")
    for label, key in [
        ("Renda per capita", "renda_per_capita"),
        ("Esgotamento sanitário", "esgoto_adequado_pct"),
        ("Abastecimento de água", "agua_rede_pct"),
        ("Cobertura vegetal", "vegetacao_pct"),
    ]:
        st.markdown(f"<div style='display:flex;justify-content:space-between;border-bottom:1px solid rgba(148,163,184,.12);padding:8px 0'><span class='subtle'>{label}</span><b>{display_value(municipal_row, key)}</b></div>", unsafe_allow_html=True)
    st.markdown("<br>**Situação da base**", unsafe_allow_html=True)
    st.markdown(f"<span class='tag'>{'INDICADORES CARREGADOS' if municipal_row is not None else 'AGUARDANDO BASE OFICIAL'}</span>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown("**Camada temática selecionada**")
    st.markdown(f"<div style='font-size:1.15rem;font-weight:700;color:#54c8e8'>{lente}</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='subtle' style='font-size:.82rem;margin-top:6px'>{LENTES[lente]}</div>", unsafe_allow_html=True)
    st.markdown("<br><span class='subtle' style='font-size:.75rem'>Indicadores de risco somente serão exibidos após integração e validação das fontes oficiais.</span>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# ---------- Análise e histórico ----------
st.markdown("---")
left, right = st.columns([1.2, 1], gap="large")

with left:
    st.markdown('<div class="section-title">Indicadores disponíveis na base</div>', unsafe_allow_html=True)
    if municipal_row is not None:
        visible = pd.DataFrame(
            [{"Indicador": c, "Valor": municipal_row[c]} for c in indicators.columns if c != "municipio" and pd.notna(municipal_row[c])]
        )
        st.dataframe(visible, use_container_width=True, hide_index=True)
    else:
        st.markdown(
            '<div class="panel"><span class="subtle">Ainda não há indicadores municipais carregados para este município. '
            'A estrutura está pronta para receber um CSV documentado.</span></div>',
            unsafe_allow_html=True,
        )

with right:
    st.markdown('<div class="section-title">Registro de ocorrências</div>', unsafe_allow_html=True)
    if not events.empty:
        st.dataframe(events, use_container_width=True, hide_index=True)
    else:
        st.markdown(
            '<div class="panel"><span class="subtle">Nenhuma ocorrência foi carregada nesta sessão. '
            'O observatório não presume que ausência de registros signifique ausência de eventos.</span></div>',
            unsafe_allow_html=True,
        )

# ---------- Rodapé metodológico ----------
st.markdown("---")
st.markdown(
    """
    <div class="subtle" style="font-size:.75rem;line-height:1.6">
    <b>ORMBH-IA · Protótipo de arquitetura visual.</b><br>
    Esta versão não constitui sistema operacional de alerta, previsão ou classificação oficial de risco.
    Indicadores e camadas devem trazer fonte, data de referência, escala espacial, metodologia e limitações.
    Os dados enviados pelos carregadores são temporários e não são gravados em banco de dados.
    </div>
    """,
    unsafe_allow_html=True,
)
