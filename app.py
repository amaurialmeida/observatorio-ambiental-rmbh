
import json
import math
import re
import unicodedata
from datetime import datetime

import geopandas as gpd
import numpy as np
import pandas as pd
import plotly.express as px
import pydeck as pdk
import requests
import streamlit as st
import streamlit.components.v1 as components
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union


# ============================================================
# ORMBH-IA | OBSERVATÓRIO AMBIENTAL DA RMBH
# Versão 2.0 — IBGE + grade hexagonal de 25 km
# ============================================================

st.set_page_config(
    page_title="ORMBH-IA | Inteligência Territorial",
    page_icon="🌎",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ------------------------------------------------------------
# CONFIGURAÇÕES
# ------------------------------------------------------------

IBGE_SIDRA = "https://apisidra.ibge.gov.br/values"
IBGE_MALHAS = "https://servicodados.ibge.gov.br/api/v3/malhas"

# EPSG:6933 = projeção global de áreas iguais.
# O tamanho da grade é calculado em metros nessa projeção.
EQUAL_AREA_CRS = "EPSG:6933"
DISPLAY_CRS = "EPSG:4326"

HEX_WIDTH_KM = 25
HEX_SIDE_M = (HEX_WIDTH_KM * 1000) / math.sqrt(3)

# ------------------------------------------------------------
# 34 MUNICÍPIOS DA RMBH
# Código oficial IBGE de sete dígitos
# ------------------------------------------------------------

MUNICIPIOS = {
    "3105000": "Baldim",
    "3106200": "Belo Horizonte",
    "3106705": "Betim",
    "3109006": "Brumadinho",
    "3110004": "Caeté",
    "3112505": "Capim Branco",
    "3117876": "Confins",
    "3118601": "Contagem",
    "3124104": "Esmeraldas",
    "3126000": "Florestal",
    "3129806": "Ibirité",
    "3130101": "Igarapé",
    "3132206": "Itaguara",
    "3133709": "Itatiaiuçu",
    "3134608": "Jaboticatubas",
    "3136652": "Juatuba",
    "3137601": "Lagoa Santa",
    "3140158": "Mário Campos",
    "3140703": "Mateus Leme",
    "3141107": "Matozinhos",
    "3144805": "Nova Lima",
    "3136603": "Nova União",
    "3149309": "Pedro Leopoldo",
    "3153905": "Raposos",
    "3154606": "Ribeirão das Neves",
    "3154804": "Rio Acima",
    "3155306": "Rio Manso",
    "3156700": "Sabará",
    "3157807": "Santa Luzia",
    "3162922": "São Joaquim de Bicas",
    "3162955": "São José da Lapa",
    "3165537": "Sarzedo",
    "3168309": "Taquaraçu de Minas",
    "3171204": "Vespasiano",
}

# ------------------------------------------------------------
# IDENTIDADE VISUAL
# ------------------------------------------------------------

st.markdown("""
<style>
    .stApp {
        background: #ffffff;
        color: #26372e;
    }

    [data-testid="stSidebar"] {
        background: #174d35;
    }

    [data-testid="stSidebar"] * {
        color: #ffffff;
    }

    [data-testid="stSidebar"] input {
        color: #26372e !important;
    }

    .ormbh-title {
        font-size: 34px;
        font-weight: 850;
        color: #174d35;
        letter-spacing: -1px;
        margin-bottom: 0;
    }

    .ormbh-subtitle {
        color: #718078;
        font-size: 12px;
        letter-spacing: 1.4px;
        font-weight: 650;
    }

    .section-title {
        font-size: 22px;
        color: #174d35;
        font-weight: 750;
    }

    .source-note {
        background: #f1f7f3;
        border-left: 4px solid #2b8051;
        padding: 12px 15px;
        border-radius: 6px;
        font-size: 13px;
        color: #405347;
    }

    .small-muted {
        color: #77857d;
        font-size: 12px;
    }

    div[data-testid="stMetric"] {
        background: #f4f8f5;
        padding: 14px;
        border-radius: 10px;
        border: 1px solid #e2ebe5;
    }

    div.stButton > button {
        background: #237447;
        color: white;
        border: 0;
        border-radius: 8px;
    }

    div.stButton > button:hover {
        background: #174d35;
        color: white;
    }

    footer {
        visibility: hidden;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def normalizar_texto(valor):
    """Remove acentos e padroniza nomes para cruzamento."""
    texto = str(valor).strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]", "", texto)


def converter_numero(valor):
    """Converte números do SIDRA e arquivos CSV."""
    if pd.isna(valor):
        return np.nan

    texto = str(valor).strip()

    if texto in ("", "-", "...", "X"):
        return np.nan

    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")

    try:
        return float(texto)
    except ValueError:
        return np.nan


def sidra_consultar(tabela, variavel, periodo):
    """
    Consulta uma variável do SIDRA para todos os municípios.
    Retorna código IBGE, nome e valor.
    """

    url = (
        f"{IBGE_SIDRA}/t/{tabela}"
        f"/n6/all"
        f"/v/{variavel}"
        f"/p/{periodo}"
    )

    resposta = requests.get(
        url,
        timeout=90,
        headers={"User-Agent": "ORMBH-IA/2.0"}
    )

    resposta.raise_for_status()
    linhas = resposta.json()

    if len(linhas) <= 1:
        raise ValueError(
            f"SIDRA não retornou dados para tabela {tabela}."
        )

    cabecalho = linhas[0]
    dados = pd.DataFrame(linhas[1:])

    # Identifica as colunas pela descrição retornada pelo SIDRA.
    codigo_coluna = next(
        (
            chave for chave, descricao in cabecalho.items()
            if "Município (Código)" in str(descricao)
        ),
        "D1C"
    )

    nome_coluna = next(
        (
            chave for chave, descricao in cabecalho.items()
            if str(descricao).strip() == "Município"
        ),
        "D1N"
    )

    valor_coluna = "V"

    if codigo_coluna not in dados.columns:
        raise ValueError(
            "Não foi possível identificar o código municipal no SIDRA."
        )

    resultado = pd.DataFrame({
        "codigo": (
            dados[codigo_coluna]
            .astype(str)
            .str.replace(r"\.0$", "", regex=True)
            .str.zfill(7)
        ),
        "nome_sidra": dados[nome_coluna],
        "valor": dados[valor_coluna].apply(converter_numero)
    })

    return resultado


# ============================================================
# IBGE — CENSO 2022 E PIB MUNICIPAL 2023
# ============================================================

@st.cache_data(ttl=86400, show_spinner=False)
def carregar_dados_ibge():
    """
    Dados automáticos:
    Censo 2022: tabela 4709, variável 93.
    PIB 2023: tabela 5938.
    """

    base = pd.DataFrame({
        "codigo": list(MUNICIPIOS.keys()),
        "municipio": list(MUNICIPIOS.values())
    })

    fontes = []
    erros = []

    # Censo Demográfico 2022
    try:
        populacao = sidra_consultar(
            tabela=4709,
            variavel=93,
            periodo=2022
        )

        populacao = populacao.rename(
            columns={"valor": "populacao_2022"}
        )

        base = base.merge(
            populacao[["codigo", "populacao_2022"]],
            on="codigo",
            how="left"
        )

        fontes.append("IBGE Censo 2022")

    except Exception as erro:
        base["populacao_2022"] = np.nan
        erros.append(f"Censo 2022: {erro}")

    # PIB municipal 2023
    variaveis_pib = {
        37: "pib_total_mil_reais",
        513: "vab_agropecuaria_mil_reais",
        517: "vab_industria_mil_reais",
        525: "vab_administracao_mil_reais",
        6575: "vab_servicos_mil_reais"
    }

    for codigo_variavel, nome_coluna in variaveis_pib.items():
        try:
            dados = sidra_consultar(
                tabela=5938,
                variavel=codigo_variavel,
                periodo=2023
            )

            dados = dados.rename(
                columns={"valor": nome_coluna}
            )

            base = base.merge(
                dados[["codigo", nome_coluna]],
                on="codigo",
                how="left"
            )

            if "IBGE PIB 2023" not in fontes:
                fontes.append("IBGE PIB 2023")

        except Exception as erro:
            base[nome_coluna] = np.nan
            erros.append(f"{nome_coluna}: {erro}")

    return base, fontes, erros


# ============================================================
# MALHAS MUNICIPAIS OFICIAIS DO IBGE
# ============================================================

def extrair_codigo_feature(feature):
    """Tenta localizar o código IBGE na propriedade do GeoJSON."""

    propriedades = feature.get("properties", {})

    possiveis = [
        "codarea",
        "CD_MUN",
        "CD_GEOCMU",
        "geocodigo",
        "id"
    ]

    for chave in possiveis:
        valor = propriedades.get(chave)

        if valor is None:
            continue

        codigo = re.sub(r"\D", "", str(valor))

        if len(codigo) >= 7:
            return codigo[-7:]

    valor = feature.get("id")

    if valor is not None:
        codigo = re.sub(r"\D", "", str(valor))

        if len(codigo) >= 7:
            return codigo[-7:]

    return None


@st.cache_data(ttl=2592000, show_spinner=False)
def carregar_malhas_rmbh():
    geometrias = gpd.GeoDataFrame(
        [
            {
                "codigo": item["codigo"],
                "municipio": item["municipio"],
                "geometry": shape(item["geometry"])
            }
            for item in linhas
        ],
        geometry="geometry",
        crs=DISPLAY_CRS
    )

    return geometrias
    """
    Busca as geometrias municipais na API de malhas do IBGE.
    Primeiro tenta obter os municípios de MG em uma consulta.
    Se necessário, consulta município por município.
    """

    features = []

    url_estado = (
        f"{IBGE_MALHAS}/estados/31"
        "?intrarregiao=municipio"
        "&formato=application/vnd.geo+json"
        "&qualidade=minima"
    )

    try:
        resposta = requests.get(url_estado, timeout=90)
        resposta.raise_for_status()
        geojson = resposta.json()

        if geojson.get("type") == "FeatureCollection":
            features = geojson.get("features", [])

    except Exception:
        features = []

    # Se a consulta estadual não trouxer os 34 municípios,
    # busca cada geometria individualmente.
    codigos_encontrados = {
        extrair_codigo_feature(f)
        for f in features
    }

    if not set(MUNICIPIOS.keys()).issubset(codigos_encontrados):

        features = []

        for codigo in MUNICIPIOS.keys():

            url = (
                f"{IBGE_MALHAS}/municipios/{codigo}"
                "?formato=application/vnd.geo+json"
                "&qualidade=minima"
            )

            resposta = requests.get(url, timeout=40)
            resposta.raise_for_status()
            geojson = resposta.json()

            if geojson.get("type") == "Feature":
                features.append(geojson)

            elif geojson.get("type") == "FeatureCollection":
                features.extend(geojson.get("features", []))

    linhas = []

    for feature in features:
        codigo = extrair_codigo_feature(feature)

        if codigo not in MUNICIPIOS:
            continue

        linhas.append({
            "codigo": codigo,
            "municipio": MUNICIPIOS[codigo],
            "geometry": feature["geometry"]
        })

    if not linhas:
        raise ValueError(
            "O IBGE não retornou geometrias municipais válidas."
        )

    geometrias = gpd.GeoDataFrame(
        linhas,
        geometry=gpd.GeoSeries.from_wkb(
            gpd.GeoSeries.from_geojson(
                pd.Series([
                    json.dumps(item["geometry"])
                    for item in linhas
                ])
            ).to_wkb()
        ),
        crs=DISPLAY_CRS
    )

    geometrias = geometrias.drop_duplicates(
        subset=["codigo"]
    )

    faltantes = set(MUNICIPIOS.keys()) - set(geometrias["codigo"])

    if faltantes:
        raise ValueError(
            "Malhas ausentes para: "
            + ", ".join(MUNICIPIOS[c] for c in sorted(faltantes))
        )

    return geometrias


# ============================================================
# GRADE HEXAGONAL DE 25 KM
# ============================================================

def criar_hexagono(cx, cy, lado):
    """
    Hexágono regular com distância entre faces opostas
    igual a 25 km.
    """

    pontos = []

    for i in range(6):
        angulo = math.radians(i * 60)

        x = cx + lado * math.cos(angulo)
        y = cy + lado * math.sin(angulo)

        pontos.append((x, y))

    return Polygon(pontos)


@st.cache_data(ttl=2592000, show_spinner=False)
def construir_grade_hexagonal():
    """
    Cria a grade em projeção de áreas iguais.
    Intersecta os hexágonos com os 34 municípios.
    Distribui população e PIB pela fração de área.
    """

    municipios = carregar_malhas_rmbh()
    municipios = municipios.to_crs(EQUAL_AREA_CRS)

    minx, miny, maxx, maxy = municipios.total_bounds

    lado = HEX_SIDE_M
    passo_x = 1.5 * lado
    passo_y = math.sqrt(3) * lado

    hexagonos = []

    x = minx - 2 * lado
    coluna = 0

    while x <= maxx + 2 * lado:

        deslocamento_y = (
            passo_y / 2 if coluna % 2 else 0
        )

        y = miny - 2 * lado + deslocamento_y

        while y <= maxy + 2 * lado:

            poligono = criar_hexagono(x, y, lado)

            if poligono.intersects(
                unary_union(municipios.geometry)
            ):
                hexagonos.append(poligono)

            y += passo_y

        x += passo_x
        coluna += 1

    grade = gpd.GeoDataFrame(
        {
            "hex_id": [
                f"RMBH-{i:03d}"
                for i in range(1, len(hexagonos) + 1)
            ],
            "geometry": hexagonos
        },
        crs=EQUAL_AREA_CRS
    )

    return municipios, grade


# ============================================================
# DISTRIBUIÇÃO DOS INDICADORES NOS HEXÁGONOS
# ============================================================

@st.cache_data(ttl=86400, show_spinner=False)
def calcular_indicadores_hexagonais(dados_ibge):
    """
    Distribui totais municipais pela área ocupada
    de cada município dentro de cada hexágono.

    Os valores resultantes são estimativas espaciais.
    """

    municipios, grade = construir_grade_hexagonal()

    municipios = municipios.merge(
        dados_ibge,
        on=["codigo", "municipio"],
        how="left"
    )

    municipios = municipios.to_crs(EQUAL_AREA_CRS)

    resultados = []

    campos = [
        "populacao_2022",
        "pib_total_mil_reais",
        "vab_agropecuaria_mil_reais",
        "vab_industria_mil_reais",
        "vab_administracao_mil_reais",
        "vab_servicos_mil_reais"
    ]

    for _, hexagono in grade.iterrows():

        acumulado = {
            campo: 0.0 for campo in campos
        }

        municipios_presentes = []
        area_intersecao_total = 0.0

        for _, municipio in municipios.iterrows():

            intersecao = hexagono.geometry.intersection(
                municipio.geometry
            )

            if intersecao.is_empty:
                continue

            area_intersecao = intersecao.area

            if area_intersecao <= 0:
                continue

            area_municipal = municipio.geometry.area

            if area_municipal <= 0:
                continue

            fracao = area_intersecao / area_municipal

            area_intersecao_total += area_intersecao
            municipios_presentes.append(municipio["municipio"])

            for campo in campos:

                valor = municipio.get(campo)

                if pd.notna(valor):
                    acumulado[campo] += float(valor) * fracao

        resultados.append({
            "hex_id": hexagono["hex_id"],
            "municipios": ", ".join(municipios_presentes),
            "area_intersecao_km2": area_intersecao_total / 1_000_000,
            **acumulado,
            "geometry": hexagono.geometry
        })

    resultado = gpd.GeoDataFrame(
        resultados,
        geometry="geometry",
        crs=EQUAL_AREA_CRS
    )

    resultado = resultado.rename(columns={
        "populacao_2022": "populacao_estimada",
        "pib_total_mil_reais": "pib_estimado_mil_reais"
    })

    return resultado.to_crs(DISPLAY_CRS), municipios.to_crs(DISPLAY_CRS)


# ============================================================
# MAPA HEXAGONAL
# ============================================================

def cor_por_valor(serie):
    """Gera uma escala de cor conforme o valor do indicador."""

    valores = pd.to_numeric(
        serie,
        errors="coerce"
    ).fillna(0)

    if valores.max() == valores.min():
        return [[90, 150, 110, 170] for _ in valores]

    percentis = valores.rank(pct=True)

    cores = []

    for p in percentis:
        vermelho = int(225 - 100 * p)
        verde = int(245 - 75 * p)
        azul = int(225 - 155 * p)

        cores.append([
            vermelho,
            verde,
            azul,
            190
        ])

    return cores


def exibir_mapa_hexagonal(hexagonos, municipios, indicador):

    mapa = hexagonos.copy()

    if indicador == "População estimada":
        coluna = "populacao_estimada"
        unidade = "pessoas"

    else:
        coluna = "pib_estimado_mil_reais"
        unidade = "R$ mil"

    mapa["fill_color"] = cor_por_valor(
        mapa[coluna]
    )

    geo_hex = json.loads(
        mapa.to_json()
    )

    geo_municipios = json.loads(
        municipios.to_json()
    )

    camada_hex = pdk.Layer(
        "GeoJsonLayer",
        data=geo_hex,
        pickable=True,
        stroked=True,
        filled=True,
        get_fill_color="properties.fill_color",
        get_line_color=[255, 255, 255, 210],
        get_line_width=45,
        line_width_min_pixels=1,
        auto_highlight=True
    )

    camada_municipios = pdk.Layer(
        "GeoJsonLayer",
        data=geo_municipios,
        pickable=True,
        stroked=True,
        filled=False,
        get_line_color=[25, 85, 55, 220],
        get_line_width=100,
        line_width_min_pixels=2
    )

    view = pdk.ViewState(
        latitude=-19.84,
        longitude=-44.02,
        zoom=8,
        pitch=0
    )

    deck = pdk.Deck(
        layers=[
            camada_hex,
            camada_municipios
        ],
        initial_view_state=view,
        map_style=(
            "https://basemaps.cartocdn.com/"
            "gl/positron-gl-style/style.json"
        ),
        tooltip={
            "html": (
                "<b>{hex_id}</b><br/>"
                "Municípios: {municipios}<br/>"
                "População estimada: {populacao_estimada}<br/>"
                "PIB estimado: {pib_estimado_mil_reais}"
            ),
            "style": {
                "backgroundColor": "#174d35",
                "color": "white"
            }
        }
    )

    st.pydeck_chart(
        deck,
        use_container_width=True,
        height=650
    )

    st.caption(
        f"Indicador exibido: {indicador}. "
        "Os valores dos hexágonos são estimativas por "
        "interseção de área municipal."
    )


# ============================================================
# WINDY — CHUVA E TROVÃO
# ============================================================

def exibir_windy(layer="radar"):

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
        "&calendar=now"
        "&type=map"
        "&location=coordinates"
        "&metricWind=km%2Fh"
        "&metricTemp=%C2%B0C"
        "&radarRange=-1"
    )

    components.iframe(
        url,
        height=650,
        scrolling=False
    )


# ============================================================
# IMPORTAÇÃO DE DADOS EXTERNOS
# ============================================================

def carregar_arquivo_tabela(arquivo):
    nome = arquivo.name.lower()

    if nome.endswith(".xlsx"):
        return pd.read_excel(arquivo)

    if nome.endswith(".csv"):
        try:
            return pd.read_csv(
                arquivo,
                sep=None,
                engine="python",
                encoding="utf-8-sig"
            )
        except UnicodeDecodeError:
            arquivo.seek(0)

            return pd.read_csv(
                arquivo,
                sep=None,
                engine="python",
                encoding="latin-1"
            )

    raise ValueError("Formato de arquivo não suportado.")


def importar_dados_externos():
    st.markdown(
        '<div class="section-title">Bases complementares</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Importe os arquivos oficiais do MapBiomas e do "
        "Atlas Digital de Desastres para iniciar a integração."
    )

    st.markdown("### MapBiomas — Coleção 11")

    st.caption(
        "Estatísticas municipais de cobertura e uso da terra. "
        "A base oficial pode ser obtida na página de estatísticas."
    )

    arquivo_mapbiomas = st.file_uploader(
        "Arquivo municipal MapBiomas (CSV ou XLSX)",
        type=["csv", "xlsx"],
        key="mapbiomas"
    )

    if arquivo_mapbiomas is not None:
        try:
            df_mapbiomas = carregar_arquivo_tabela(
                arquivo_mapbiomas
            )

            st.success(
                f"MapBiomas carregado: {len(df_mapbiomas)} registros."
            )

            st.dataframe(
                df_mapbiomas.head(100),
                use_container_width=True
            )

            st.download_button(
                "Baixar cópia da tabela",
                data=df_mapbiomas.to_csv(
                    index=False
                ).encode("utf-8-sig"),
                file_name="ormbh_mapbiomas_importado.csv",
                mime="text/csv"
            )

        except Exception as erro:
            st.error(f"Erro ao ler MapBiomas: {erro}")

    st.divider()

    st.markdown("### Atlas Digital de Desastres")

    st.caption(
        "Importe a base CSV corrigida disponível no portal do MIDR."
    )

    arquivo_atlas = st.file_uploader(
        "Base do Atlas de Desastres (CSV ou XLSX)",
        type=["csv", "xlsx"],
        key="atlas"
    )

    if arquivo_atlas is not None:
        try:
            df_atlas = carregar_arquivo_tabela(
                arquivo_atlas
            )

            st.success(
                f"Atlas carregado: {len(df_atlas)} registros."
            )

            st.dataframe(
                df_atlas.head(100),
                use_container_width=True
            )

            st.download_button(
                "Baixar cópia da tabela",
                data=df_atlas.to_csv(
                    index=False
                ).encode("utf-8-sig"),
                file_name="ormbh_atlas_desastres.csv",
                mime="text/csv"
            )

        except Exception as erro:
            st.error(f"Erro ao ler Atlas: {erro}")

    st.markdown(
        """
        <div class="source-note">
        As importações acima são pré-visualizações nesta versão.
        Ainda não são incorporadas automaticamente aos valores
        hexagonais. Isso exige identificar e validar os campos
        municipais, temporais e temáticos de cada arquivo.
        </div>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("## 🌎 ORMBH-IA")
    st.markdown("**OBSERVATÓRIO AMBIENTAL**")
    st.caption("Região Metropolitana de Belo Horizonte")

    st.divider()

    pagina = st.radio(
        "Navegação",
        [
            "Panorama Metropolitano",
            "Mapa Hexagonal",
            "Indicadores Municipais",
            "Chuva & Trovão",
            "Dados e Fontes"
        ]
    )

    st.divider()

    municipio_selecionado = st.selectbox(
        "Município",
        ["Toda a RMBH"] + sorted(MUNICIPIOS.values())
    )

    st.divider()

    if st.button(
        "↻ Atualizar dados oficiais",
        use_container_width=True
    ):
        st.cache_data.clear()
        st.rerun()

    st.caption("Versão 2.0 | Dados públicos")


# ============================================================
# CABEÇALHO
# ============================================================

st.markdown(
    '<div class="ormbh-title">ORMBH-IA</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="ormbh-subtitle">'
    'OBSERVATÓRIO DA REGIÃO METROPOLITANA DE BELO HORIZONTE '
    '| INTELIGÊNCIA AMBIENTAL'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ============================================================
# CARREGAMENTO DOS DADOS IBGE
# ============================================================

with st.spinner("Consultando dados oficiais do IBGE..."):
    dados_ibge, fontes_ibge, erros_ibge = carregar_dados_ibge()

total_populacao = dados_ibge[
    "populacao_2022"
].sum(min_count=1)

total_pib = dados_ibge[
    "pib_total_mil_reais"
].sum(min_count=1)


# ============================================================
# PANORAMA METROPOLITANO
# ============================================================

if pagina == "Panorama Metropolitano":

    st.markdown(
        '<div class="section-title">'
        'Panorama Metropolitano'
        '</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Primeira camada de inteligência territorial "
        "com dados oficiais do IBGE."
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Municípios",
        "34",
        "Recorte metropolitano"
    )

    c2.metric(
        "População — Censo 2022",
        (
            f"{total_populacao:,.0f}".replace(",", ".")
            if pd.notna(total_populacao)
            else "Indisponível"
        ),
        "IBGE"
    )

    c3.metric(
        "PIB agregado — 2023",
        (
            f"R$ {total_pib / 1_000_000:,.2f} bi"
            if pd.notna(total_pib)
            else "Indisponível"
        ),
        "Valores em mil reais na origem"
    )

    c4.metric(
        "Grade territorial",
        "25 km",
        "Distância entre faces opostas"
    )

    st.markdown("### Dados municipais")

    colunas = [
        "municipio",
        "populacao_2022",
        "pib_total_mil_reais",
        "vab_agropecuaria_mil_reais",
        "vab_industria_mil_reais",
        "vab_servicos_mil_reais",
        "vab_administracao_mil_reais"
    ]

    tabela = dados_ibge[colunas].copy()

    tabela = tabela.rename(columns={
        "municipio": "Município",
        "populacao_2022": "População 2022",
        "pib_total_mil_reais": "PIB 2023 (R$ mil)",
        "vab_agropecuaria_mil_reais": "Agropecuária (R$ mil)",
        "vab_industria_mil_reais": "Indústria (R$ mil)",
        "vab_servicos_mil_reais": "Serviços (R$ mil)",
        "vab_administracao_mil_reais": "Administração (R$ mil)"
    })

    if municipio_selecionado != "Toda a RMBH":
        tabela = tabela[
            tabela["Município"] == municipio_selecionado
        ]

    st.dataframe(
        tabela,
        use_container_width=True,
        hide_index=True
    )

    st.markdown("### Fontes consultadas")

    for fonte in fontes_ibge:
        st.success(fonte)

    if erros_ibge:
        with st.expander("Ver avisos de integração"):
            for erro in erros_ibge:
                st.warning(erro)

    st.markdown(
        """
        <div class="source-note">
        Os dados do Censo são de 2022 e os dados do PIB são de 2023.
        Não representam valores do ano corrente.
        </div>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# MAPA HEXAGONAL
# ============================================================

elif pagina == "Mapa Hexagonal":

    st.markdown(
        '<div class="section-title">'
        'Grade Hexagonal Metropolitana'
        '</div>',
        unsafe_allow_html=True
    )

    st.write(
        "Unidades territoriais regulares de 25 km entre faces "
        "opostas, construídas em projeção de áreas iguais."
    )

    indicador = st.selectbox(
        "Indicador para colorir os hexágonos",
        [
            "População estimada",
            "PIB estimado"
        ]
    )

    try:

        with st.spinner(
            "Obtendo malhas do IBGE e construindo a grade..."
        ):
            hexagonos, municipios_geo = (
                calcular_indicadores_hexagonais(
                    dados_ibge
                )
            )

        if municipio_selecionado != "Toda a RMBH":
            st.info(
                f"Filtro municipal selecionado: "
                f"{municipio_selecionado}. "
                "A grade representa a RMBH completa."
            )

        st.markdown("### Mapa territorial")

        exibir_mapa_hexagonal(
            hexagonos,
            municipios_geo,
            indicador
        )

        st.metric(
            "Hexágonos gerados",
            len(hexagonos)
        )

        st.markdown("### Dados por hexágono")

        colunas_hex = [
            "hex_id",
            "municipios",
            "area_intersecao_km2",
            "populacao_estimada",
            "pib_estimado_mil_reais"
        ]

        st.dataframe(
            hexagonos[colunas_hex],
            use_container_width=True,
            hide_index=True
        )

        csv_hex = hexagonos[
            colunas_hex
        ].to_csv(index=False).encode("utf-8-sig")

        st.download_button(
            "⬇️ Exportar indicadores hexagonais",
            data=csv_hex,
            file_name="ormbh_hexagonos_25km.csv",
            mime="text/csv"
        )

        st.markdown(
            """
            <div class="source-note">
            <b>Metodologia:</b> os valores municipais são
            distribuídos entre as células pela proporção da área
            municipal que intersecta cada hexágono. Os resultados
            são estimativas espaciais, não medições locais.
            </div>
            """,
            unsafe_allow_html=True
        )

    except Exception as erro:
        st.error(
            "Não foi possível construir a grade hexagonal."
        )

        st.exception(erro)


# ============================================================
# INDICADORES MUNICIPAIS
# ============================================================

elif pagina == "Indicadores Municipais":

    st.markdown(
        '<div class="section-title">'
        'Indicadores Municipais'
        '</div>',
        unsafe_allow_html=True
    )

    dados = dados_ibge.copy()

    if municipio_selecionado != "Toda a RMBH":
        dados = dados[
            dados["municipio"] == municipio_selecionado
        ]

    st.markdown("### Perfil populacional e econômico")

    st.dataframe(
        dados,
        use_container_width=True,
        hide_index=True
    )

    if len(dados) > 1:

        st.markdown("### PIB municipal — 2023")

        grafico = dados.dropna(
            subset=["pib_total_mil_reais"]
        ).sort_values(
            "pib_total_mil_reais",
            ascending=True
        )

        if not grafico.empty:
            fig = px.bar(
                grafico,
                x="pib_total_mil_reais",
                y="municipio",
                orientation="h",
                title="PIB municipal (R$ mil)",
                labels={
                    "pib_total_mil_reais": "PIB (R$ mil)",
                    "municipio": "Município"
                }
            )

            fig.update_layout(
                plot_bgcolor="white",
                paper_bgcolor="white",
                font_color="#26372e"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    st.markdown("### Composição econômica")

    campos_economia = {
        "Agropecuária": "vab_agropecuaria_mil_reais",
        "Indústria": "vab_industria_mil_reais",
        "Serviços": "vab_servicos_mil_reais",
        "Administração pública": "vab_administracao_mil_reais"
    }

    if len(dados) == 1:

        linha = dados.iloc[0]

        valores = []

        for nome, coluna in campos_economia.items():
            valor = linha.get(coluna)

            if pd.notna(valor) and valor > 0:
                valores.append({
                    "Setor": nome,
                    "Valor (R$ mil)": valor
                })

        if valores:
            fig = px.pie(
                pd.DataFrame(valores),
                names="Setor",
                values="Valor (R$ mil)",
                hole=0.55
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

    st.caption(
        "Fonte: IBGE/SIDRA. Censo 2022 e PIB dos Municípios 2023."
    )


# ============================================================
# CHUVA E TROVÃO
# ============================================================

elif pagina == "Chuva & Trovão":

    st.markdown(
        '<div class="section-title">'
        '🌧️ Chuva & Trovão'
        '</div>',
        unsafe_allow_html=True
    )

    tipo = st.radio(
        "Camada meteorológica",
        [
            "Radar & Raios — Observação",
            "Chuva — Previsão"
        ],
        horizontal=True
    )

    if tipo == "Radar & Raios — Observação":
        exibir_windy("radar")
    else:
        exibir_windy("rain")

    st.markdown(
        """
        <div class="source-note">
        O Windy Embed apresenta visualizações de radar e previsão.
        A cobertura e a atualização dos dados variam por região.
        Consulte sempre INMET, CEMADEN e Defesa Civil para alertas
        oficiais.
        </div>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# DADOS E FONTES
# ============================================================

elif pagina == "Dados e Fontes":

    importar_dados_externos()

    st.divider()

    st.markdown("### Fontes oficiais do ORMBH-IA")

    fontes = [
        (
            "IBGE — Censo Demográfico 2022",
            "https://sidra.ibge.gov.br/tabela/4709"
        ),
        (
            "IBGE — PIB dos Municípios",
            "https://sidra.ibge.gov.br/tabela/5938"
        ),
        (
            "IBGE — Malhas Territoriais",
            "https://www.ibge.gov.br/geociencias/"
            "organizacao-do-territorio/malhas-territoriais.html"
        ),
        (
            "MapBiomas — Estatísticas",
            "https://brasil.mapbiomas.org/downloads/estatisticas/"
        ),
        (
            "Atlas Digital de Desastres",
            "https://atlasdigital.mdr.gov.br/paginas/downloads.xhtml"
        ),
        (
            "ANEEL — Dados Abertos",
            "https://dadosabertos.aneel.gov.br/"
        ),
        (
            "ANA — Agência Nacional de Águas",
            "https://www.gov.br/ana/pt-br"
        ),
        (
            "IGAM — Instituto Mineiro de Gestão das Águas",
            "https://www.igam.mg.gov.br/"
        )
    ]

    for nome, url in fontes:
        st.markdown(f"- [{nome}]({url})")


# ============================================================
# RODAPÉ
# ============================================================

st.divider()

st.markdown(
    """
    <div style="
        text-align:center;
        color:#819087;
        font-size:12px;
        padding:10px;
    ">
        <b>ORMBH-IA</b><br>
        Observatório da Região Metropolitana de Belo Horizonte
        e Inteligência Ambiental<br>
        Dados públicos | Pesquisa | Inteligência territorial
    </div>
    """,
    unsafe_allow_html=True
)
