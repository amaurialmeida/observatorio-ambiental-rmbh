
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import pydeck as pdk
from datetime import datetime

# =========================================================
# ORMBH-IA
# Observatório da Região Metropolitana de Belo Horizonte
# e Inteligência Ambiental
# =========================================================

st.set_page_config(
    page_title="ORMBH-IA | Observatório Ambiental",
    page_icon="🌎",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================================
# MUNICÍPIOS DA REGIÃO METROPOLITANA DE BELO HORIZONTE
# Coordenadas aproximadas dos centros municipais
# =========================================================

MUNICIPIOS = {
    "Baldim": (-19.283, -43.959),
    "Belo Horizonte": (-19.916, -43.934),
    "Betim": (-19.967, -44.198),
    "Brumadinho": (-20.143, -44.200),
    "Caeté": (-19.883, -43.669),
    "Capim Branco": (-19.547, -44.130),
    "Confins": (-19.632, -43.991),
    "Contagem": (-19.932, -44.053),
    "Esmeraldas": (-19.762, -44.314),
    "Florestal": (-19.888, -44.432),
    "Ibirité": (-20.025, -44.058),
    "Igarapé": (-20.070, -44.302),
    "Itaguara": (-20.394, -44.487),
    "Itatiaiuçu": (-20.199, -44.421),
    "Jaboticatubas": (-19.514, -43.743),
    "Juatuba": (-19.951, -44.343),
    "Lagoa Santa": (-19.630, -43.896),
    "Mário Campos": (-20.058, -44.186),
    "Mateus Leme": (-19.986, -44.427),
    "Matozinhos": (-19.557, -44.081),
    "Nova Lima": (-19.985, -43.846),
    "Nova União": (-19.688, -43.581),
    "Pedro Leopoldo": (-19.618, -44.043),
    "Raposos": (-19.967, -43.805),
    "Ribeirão das Neves": (-19.767, -44.086),
    "Rio Acima": (-20.087, -43.789),
    "Rio Manso": (-20.267, -44.307),
    "Sabará": (-19.886, -43.806),
    "Santa Luzia": (-19.770, -43.851),
    "São Joaquim de Bicas": (-20.049, -44.273),
    "São José da Lapa": (-19.698, -43.958),
    "Sarzedo": (-20.035, -44.145),
    "Taquaraçu de Minas": (-19.665, -43.672),
    "Vespasiano": (-19.692, -43.923)
}

# =========================================================
# IDENTIDADE VISUAL
# =========================================================

st.markdown("""
<style>
    .stApp {
        background-color: #ffffff;
        color: #24352d;
    }

    [data-testid="stSidebar"] {
        background-color: #174d35;
    }

    [data-testid="stSidebar"] * {
        color: #ffffff !important;
    }

    [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] {
        background-color: white;
    }

    [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] * {
        color: #24352d !important;
    }

    .main-title {
        font-size: 32px;
        font-weight: 800;
        color: #174d35;
        margin-bottom: 0;
    }

    .subtitle {
        color: #718078;
        font-size: 14px;
        margin-top: 4px;
    }

    .section-title {
        font-size: 22px;
        font-weight: 750;
        color: #174d35;
        margin-top: 12px;
    }

    .info-card {
        background: #f4f8f5;
        border: 1px solid #e0e9e3;
        border-radius: 12px;
        padding: 18px;
        min-height: 105px;
    }

    .info-label {
        font-size: 12px;
        color: #718078;
        text-transform: uppercase;
        font-weight: 700;
    }

    .info-value {
        font-size: 23px;
        font-weight: 800;
        color: #174d35;
        margin-top: 8px;
    }

    .status-note {
        background: #f4f8f5;
        border-left: 4px solid #2e8b57;
        padding: 12px 15px;
        border-radius: 5px;
        color: #344b3d;
        font-size: 13px;
    }

    div.stButton > button {
        background-color: #237447;
        color: white;
        border-radius: 8px;
        border: none;
    }

    div.stButton > button:hover {
        background-color: #174d35;
        color: white;
    }

    footer {
        visibility: hidden;
    }
</style>
""", unsafe_allow_html=True)

# =========================================================
# FUNÇÕES
# =========================================================

def windy_map(layer="radar"):
    """
    Incorpora o Windy Embed na região metropolitana.
    radar = radar e raios
    rain = previsão de chuva
    """

    lat = -19.84
    lon = -44.02

    url = (
        "https://embed.windy.com/embed2.html?"
        f"lat={lat}&lon={lon}"
        f"&detailLat={lat}&detailLon={lon}"
        "&width=1200&height=760"
        "&zoom=8"
        "&level=surface"
        f"&overlay={layer}"
        "&product=ecmwf"
        "&menu="
        "&message="
        "&marker="
        "&calendar=now"
        "&type=map"
        "&location=coordinates"
        "&detail="
        "&metricWind=km%2Fh"
        "&metricTemp=%C2%B0C"
        "&radarRange=-1"
    )

    components.iframe(
        url,
        height=650,
        scrolling=False
    )


def metric_card(label, value, description=""):
    st.markdown(
        f"""
        <div class="info-card">
            <div class="info-label">{label}</div>
            <div class="info-value">{value}</div>
            <div style="font-size:12px;color:#718078;">
                {description}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def create_municipality_map(selected=None):
    data = []

    for municipio, coords in MUNICIPIOS.items():
        lat, lon = coords

        data.append({
            "municipio": municipio,
            "latitude": lat,
            "longitude": lon,
            "cor": [35, 130, 80, 190]
        })

    df = pd.DataFrame(data)

    if selected and selected in MUNICIPIOS:
        lat, lon = MUNICIPIOS[selected]

        selected_data = pd.DataFrame([{
            "municipio": selected,
            "latitude": lat,
            "longitude": lon,
            "cor": [230, 140, 40, 230]
        }])

        df = pd.concat(
            [df[df["municipio"] != selected], selected_data],
            ignore_index=True
        )

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=df,
        get_position=["longitude", "latitude"],
        get_fill_color="cor",
        get_radius=1100,
        pickable=True,
        auto_highlight=True
    )

    view_state = pdk.ViewState(
        latitude=-19.84,
        longitude=-44.02,
        zoom=8,
        pitch=0
    )

    deck = pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        tooltip={"text": "{municipio}"}
    )

    st.pydeck_chart(deck, use_container_width=True)


# =========================================================
# ESTADO DA APLICAÇÃO
# =========================================================

if "ocorrencias" not in st.session_state:
    st.session_state.ocorrencias = pd.DataFrame(
        columns=[
            "data",
            "municipio",
            "categoria",
            "descricao",
            "fonte"
        ]
    )

# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.markdown("## 🌎 ORMBH-IA")
    st.markdown("**OBSERVATÓRIO AMBIENTAL**")

    st.caption(
        "Região Metropolitana de Belo Horizonte"
    )

    st.divider()

    st.markdown("### Navegação")

    lente = st.selectbox(
        "Lente temática",
        [
            "Visão Geral",
            "Chuva & Trovão",
            "Eventos Extremos",
            "Indicadores Ambientais",
            "Território & Municípios",
            "Ocorrências",
            "Importar Dados"
        ]
    )

    st.divider()

    st.markdown("### Recorte territorial")

    municipio = st.selectbox(
        "Município",
        ["Toda a RMBH"] + sorted(MUNICIPIOS.keys())
    )

    st.divider()

    st.markdown("### Sobre o observatório")

    st.caption(
        "Uma plataforma experimental de inteligência "
        "territorial e ambiental para apoiar a compreensão "
        "dos riscos e impactos ambientais na RMBH."
    )

    st.caption("ORMBH-IA | Versão 1.0")


# =========================================================
# CABEÇALHO
# =========================================================

st.markdown(
    '<div class="main-title">ORMBH-IA</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'OBSERVATÓRIO DA REGIÃO METROPOLITANA DE BELO HORIZONTE '
    '| INTELIGÊNCIA AMBIENTAL'
    '</div>',
    unsafe_allow_html=True
)

st.divider()

# =========================================================
# VISÃO GERAL
# =========================================================

if lente == "Visão Geral":

    st.markdown(
        '<div class="section-title">'
        'Panorama Metropolitano'
        '</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Uma visão integrada do território, dos eventos "
        "ambientais e dos indicadores municipais."
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card(
            "Municípios",
            "34",
            "Composição metropolitana"
        )

    with c2:
        metric_card(
            "Ocorrências",
            str(len(st.session_state.ocorrencias)),
            "Registros nesta sessão"
        )

    with c3:
        metric_card(
            "Indicadores",
            "Aguardando base",
            "Integração de dados"
        )

    with c4:
        metric_card(
            "Monitoramento",
            "Ativo",
            "Visualização territorial"
        )

    st.markdown("### Território metropolitano")

    create_municipality_map(
        None if municipio == "Toda a RMBH" else municipio
    )

    st.markdown(
        """
        <div class="status-note">
        <b>Nota:</b> os pontos representam localizações
        aproximadas dos centros municipais. Não representam
        limites territoriais oficiais.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### Lentes de monitoramento")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("#### 🌧️ Chuva & Trovão")
        st.write(
            "Acompanhamento de radar, raios e previsão "
            "meteorológica."
        )

    with col2:
        st.markdown("#### 🌪️ Eventos Extremos")
        st.write(
            "Registro e acompanhamento de eventos "
            "meteorológicos e ambientais."
        )

    with col3:
        st.markdown("#### 🌱 Indicadores")
        st.write(
            "Organização de indicadores ambientais "
            "e territoriais."
        )


# =========================================================
# CHUVA & TROVÃO
# =========================================================

elif lente == "Chuva & Trovão":

    st.markdown(
        '<div class="section-title">'
        '🌧️ Chuva & Trovão'
        '</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Monitoramento meteorológico da Região Metropolitana "
        "de Belo Horizonte por meio do Windy."
    )

    st.info(
        "O mapa abaixo utiliza o Windy Embed, a mesma tecnologia "
        "de incorporação utilizada no projeto Greenlog."
    )

    tipo_mapa = st.radio(
        "Selecione a visualização meteorológica",
        [
            "Radar & Raios — Observação",
            "Chuva & Trovão — Previsão"
        ],
        horizontal=True
    )

    if tipo_mapa == "Radar & Raios — Observação":
        st.markdown("#### Radar meteorológico e descargas elétricas")

        st.caption(
            "Visualização de radar e raios conforme a cobertura "
            "e disponibilidade dos provedores do Windy."
        )

        windy_map("radar")

    else:
        st.markdown("#### Previsão de chuva")

        st.caption(
            "Visualização de previsão meteorológica baseada "
            "em modelos numéricos."
        )

        windy_map("rain")

    st.markdown(
        """
        <div class="status-note">
        <b>Importante:</b> radar e raios são informações de
        observação, enquanto a camada de chuva apresenta
        previsão meteorológica. A disponibilidade e a
        atualização dos dados variam conforme a cobertura
        regional. Este mapa não substitui alertas oficiais
        da Defesa Civil, INMET ou CEMADEN.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("### Área de monitoramento")

    st.write(
        "Centro aproximado do enquadramento: Região Metropolitana "
        "de Belo Horizonte."
    )

    create_municipality_map(
        None if municipio == "Toda a RMBH" else municipio
    )


# =========================================================
# EVENTOS EXTREMOS
# =========================================================

elif lente == "Eventos Extremos":

    st.markdown(
        '<div class="section-title">'
        '🌪️ Eventos Extremos'
        '</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Painel para acompanhamento e registro de eventos "
        "ambientais e meteorológicos."
    )

    categorias = [
        "Chuva intensa",
        "Enchente",
        "Inundação",
        "Enxurrada",
        "Deslizamento",
        "Vendaval",
        "Granizo",
        "Tempestade",
        "Descarga elétrica",
        "Seca",
        "Incêndio florestal",
        "Outro"
    ]

    st.markdown("### Categorias monitoradas")

    cols = st.columns(3)

    for i, categoria in enumerate(categorias):
        with cols[i % 3]:
            st.markdown(f"- {categoria}")

    st.markdown("### Registros cadastrados")

    if not st.session_state.ocorrencias.empty:

        dados = st.session_state.ocorrencias.copy()

        if municipio != "Toda a RMBH":
            dados = dados[
                dados["municipio"] == municipio
            ]

        st.dataframe(
            dados,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            "Ainda não existem ocorrências cadastradas."
        )


# =========================================================
# INDICADORES AMBIENTAIS
# =========================================================

elif lente == "Indicadores Ambientais":

    st.markdown(
        '<div class="section-title">'
        '🌱 Indicadores Ambientais'
        '</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Área destinada à integração de indicadores "
        "ambientais, climáticos e territoriais."
    )

    indicadores = [
        ("Clima", "Precipitação, temperatura e anomalias"),
        ("Hidrologia", "Rios, reservatórios e disponibilidade hídrica"),
        ("Vegetação", "Cobertura vegetal e uso do solo"),
        ("Fogo", "Focos de calor e queimadas"),
        ("Território", "População, urbanização e vulnerabilidade"),
        ("Desastres", "Histórico de ocorrências e impactos")
    ]

    for titulo, descricao in indicadores:
        with st.container(border=True):
            st.markdown(f"**{titulo}**")
            st.write(descricao)
            st.caption("Aguardando integração de dados.")

    st.warning(
        "Os indicadores ainda não estão conectados a uma base "
        "de dados. Nenhum valor foi estimado ou inventado."
    )


# =========================================================
# TERRITÓRIO E MUNICÍPIOS
# =========================================================

elif lente == "Território & Municípios":

    st.markdown(
        '<div class="section-title">'
        '🏙️ Território & Municípios'
        '</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Exploração territorial dos municípios integrantes "
        "da Região Metropolitana de Belo Horizonte."
    )

    create_municipality_map(
        None if municipio == "Toda a RMBH" else municipio
    )

    st.markdown("### Diretório municipal")

    tabela = pd.DataFrame([
        {
            "Município": nome,
            "Latitude": coordenadas[0],
            "Longitude": coordenadas[1]
        }
        for nome, coordenadas in MUNICIPIOS.items()
    ])

    if municipio != "Toda a RMBH":
        tabela = tabela[
            tabela["Município"] == municipio
        ]

    st.dataframe(
        tabela,
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# OCORRÊNCIAS
# =========================================================

elif lente == "Ocorrências":

    st.markdown(
        '<div class="section-title">'
        '📋 Registro de Ocorrências'
        '</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Formulário experimental para registrar eventos "
        "ambientais observados nos municípios da RMBH."
    )

    with st.form("form_ocorrencia"):

        col1, col2 = st.columns(2)

        with col1:
            data_evento = st.date_input(
                "Data do evento",
                value=datetime.today().date()
            )

            municipio_evento = st.selectbox(
                "Município",
                sorted(MUNICIPIOS.keys())
            )

        with col2:
            categoria = st.selectbox(
                "Categoria",
                [
                    "Chuva intensa",
                    "Enchente",
                    "Inundação",
                    "Enxurrada",
                    "Deslizamento",
                    "Vendaval",
                    "Granizo",
                    "Tempestade",
                    "Descarga elétrica",
                    "Seca",
                    "Incêndio florestal",
                    "Outro"
                ]
            )

            fonte = st.text_input(
                "Fonte ou link de referência",
                placeholder="https://..."
            )

        descricao = st.text_area(
            "Descrição da ocorrência",
            placeholder=(
                "Descreva o evento, local, impactos "
                "e informações disponíveis."
            )
        )

        enviar = st.form_submit_button(
            "Registrar ocorrência"
        )

        if enviar:

            if not descricao.strip():
                st.error(
                    "Informe uma descrição antes de registrar."
                )

            else:

                novo = pd.DataFrame([{
                    "data": str(data_evento),
                    "municipio": municipio_evento,
                    "categoria": categoria,
                    "descricao": descricao,
                    "fonte": fonte
                }])

                st.session_state.ocorrencias = pd.concat(
                    [
                        st.session_state.ocorrencias,
                        novo
                    ],
                    ignore_index=True
                )

                st.success(
                    "Ocorrência registrada nesta sessão."
                )

    st.divider()

    st.markdown("### Histórico de ocorrências")

    if not st.session_state.ocorrencias.empty:

        st.dataframe(
            st.session_state.ocorrencias,
            use_container_width=True,
            hide_index=True
        )

        csv = st.session_state.ocorrencias.to_csv(
            index=False
        ).encode("utf-8-sig")

        st.download_button(
            "⬇️ Exportar ocorrências em CSV",
            data=csv,
            file_name="ormbh_ocorrencias.csv",
            mime="text/csv"
        )

    else:
        st.info("Nenhuma ocorrência registrada nesta sessão.")


# =========================================================
# IMPORTAÇÃO DE DADOS
# =========================================================

elif lente == "Importar Dados":

    st.markdown(
        '<div class="section-title">'
        '📂 Importação de Dados'
        '</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Importe arquivos CSV para visualizar e analisar "
        "dados ambientais e municipais."
    )

    arquivo = st.file_uploader(
        "Selecione um arquivo CSV",
        type=["csv"]
    )

    if arquivo is not None:

        try:
            df = pd.read_csv(arquivo)

            st.success("Arquivo carregado com sucesso.")

            st.markdown("### Pré-visualização")

            st.dataframe(
                df.head(100),
                use_container_width=True
            )

            st.markdown("### Informações do arquivo")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Linhas",
                len(df)
            )

            col2.metric(
                "Colunas",
                len(df.columns)
            )

            col3.metric(
                "Valores ausentes",
                int(df.isna().sum().sum())
            )

            st.markdown("### Estatísticas descritivas")

            st.dataframe(
                df.describe(include="all").transpose(),
                use_container_width=True
            )

        except Exception as erro:
            st.error(
                f"Não foi possível ler o arquivo: {erro}"
            )


# =========================================================
# RODAPÉ
# =========================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center;color:#84938a;font-size:12px;">
        <b>ORMBH-IA</b><br>
        Observatório da Região Metropolitana de Belo Horizonte
        e Inteligência Ambiental<br>
        Plataforma experimental de inteligência territorial.
    </div>
    """,
    unsafe_allow_html=True
)
