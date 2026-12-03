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
# Versão 3.1 — Atlas territorial + malhas resilientes + grade hexagonal de 25 km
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

# UTM 23S (SIRGAS 2000): projeção métrica adequada à RMBH.
# Permite construir hexágonos com dimensão física consistente.
METRIC_CRS = "EPSG:31983"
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
# CAMADA OPERACIONAL DO PAINEL EXECUTIVO
# ------------------------------------------------------------
# Estes números são o contrato visual demonstrativo para a futura base
# operacional de vistorias. A metodologia deixa claro quando a camada
# ainda não está conectada a uma fonte oficial de ocorrências.
OPERACAO_DEMO = {
    "vistorias": 16,
    "focos": 220,
    "focos_ativos": 196,
    "focos_resolvidos": 10,
    "sla_vencidos": 0,
    "grupos_vulneraveis": 32,
    "ranking_bairros": [("Sem bairro informado", 196), ("Santa Luzia", 0), ("Colinos", 0)],
    "pncd": {"Inspecionados": 23, "Com foco": 13, "Pendentes": 17},
    "depositos": {"A1": (16, 7), "A2": (4, 3), "B": (2, 1), "C": (1, 0)},
    "fatores": [("Risco alimentar", 8), ("Depósito químico", 6), ("Lixo acumulado", 6),
                ("Criador de animais", 5), ("Resíduos orgânicos", 4),
                ("Animais com sinais de LV", 4), ("Risco de moradia", 2),
                ("Caixa d'água destampada", 2)],
}


def exibir_painel_operacional():
    """Exibe a camada executiva inspirada no Layout1, sem substituir o atlas original."""
    st.markdown("""
    <style>
    .exec-card { background:#fff; border:1px solid #e4ebed; border-radius:13px; padding:16px; min-height:112px; box-shadow:0 2px 8px rgba(28,58,68,.035); }
    .exec-label { color:#7a8a90; font-size:12px; line-height:1.3; margin-bottom:10px; }
    .exec-value { color:#15242a; font-size:29px; font-weight:800; letter-spacing:-1px; }
    .exec-note { color:#4c9a79; font-size:11px; margin-top:6px; }
    .exec-alert { background:#fffafa; border-color:#f2c9c1; }.exec-alert .exec-value { color:#bd3c42; }
    .exec-blue { border-top:3px solid #4b8fd7; }.exec-green { border-top:3px solid #2e9c79; }
    .exec-red { border-top:3px solid #e56869; }.exec-gold { border-top:3px solid #ddb043; }
    .exec-box { background:#fff; border:1px solid #e4ebed; border-radius:13px; padding:16px; }
    .exec-title { font-size:15px; font-weight:750; color:#193239; }
    .exec-muted { color:#849399; font-size:12px; }
    .exec-rank { display:flex; align-items:center; gap:9px; border-bottom:1px solid #eef2f2; padding:10px 0; font-size:13px; }
    .exec-rank:last-child { border-bottom:0; }.exec-rank-num { width:23px; height:23px; border-radius:50%; background:#eef3f3; display:flex; align-items:center; justify-content:center; font-weight:700; font-size:11px; }.exec-rank-num.top { background:#f2c332; color:#5e4a00; }.exec-rank-name { flex:1; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }.exec-count { color:#87969a; }.exec-count.hot { color:#c04b4e; background:#fff0ee; padding:4px 7px; border-radius:7px; font-weight:700; }
    .exec-pill { display:inline-block; color:#a66b26; background:#fff6e7; border:1px solid #f1dfbd; border-radius:8px; padding:7px 9px; margin:4px 4px 0 0; font-size:12px; }
    </style>
    """, unsafe_allow_html=True)

    cards = [
        ("Vistorias realizadas", OPERACAO_DEMO["vistorias"], "período selecionado", "exec-blue", False),
        ("Focos registrados", OPERACAO_DEMO["focos"], "total no período", "exec-blue", False),
        ("Focos ativos", OPERACAO_DEMO["focos_ativos"], "clique para filtrar mapa", "exec-red", True),
        ("Focos resolvidos", OPERACAO_DEMO["focos_resolvidos"], "clique para filtrar mapa", "exec-green", False),
        ("SLA vencidos", OPERACAO_DEMO["sla_vencidos"], "dentro do prazo", "exec-gold", False),
        ("Grupos vulneráveis", OPERACAO_DEMO["grupos_vulneraveis"], "clique para filtrar mapa", "exec-gold", False),
    ]
    cols = st.columns(6, gap="small")
    for col, (label, value, note, tone, alert) in zip(cols, cards):
        with col:
            cls = f"exec-card {tone}" + (" exec-alert" if alert else "")
            st.markdown(f"<div class='{cls}'><div class='exec-label'>{label}</div><div class='exec-value'>{value}</div><div class='exec-note'>{note}</div></div>", unsafe_allow_html=True)

    mapa, lateral = st.columns([2.2, 1], gap="medium")
    with mapa:
        st.markdown("<div class='exec-box'><div class='exec-title'>◈ Mapa operacional de risco <span class='exec-muted' style='float:right'>216 pontos · camada demonstrativa</span></div>", unsafe_allow_html=True)
        # Mantém o mapa real do projeto logo abaixo; esta área é o resumo operacional.
        st.markdown("<div style='height:115px;margin-top:12px;border-radius:9px;background:linear-gradient(135deg,#e9f1e8,#c6dec9);position:relative;overflow:hidden;background-image:repeating-linear-gradient(35deg,transparent 0 48px,rgba(54,102,73,.10) 49px 50px)'><div style='padding:12px;background:rgba(255,255,255,.9);display:inline-block;border-radius:8px;font-weight:700;font-size:12px'>Risco territorial agregado<br><span style='color:#4d9d6b'>● Baixo</span>　<span style='color:#ef9b50'>● Alto</span>　<span style='color:#df5d55'>● Crítico</span></div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with lateral:
        st.markdown("<div class='exec-box'><div class='exec-title'>Ranking de bairros <span class='exec-muted' style='float:right'>focos ativos</span></div>", unsafe_allow_html=True)
        for i, (bairro, total) in enumerate(OPERACAO_DEMO["ranking_bairros"], 1):
            hot = " hot" if i == 1 else ""
            top = " top" if i == 1 else ""
            st.markdown(f"<div class='exec-rank'><span class='exec-rank-num{top}'>{i}</span><span class='exec-rank-name'>{bairro}</span><span class='exec-count{hot}'>{total}</span></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    c1, c2 = st.columns([1.15, 1], gap="medium")
    with c1:
        st.markdown("<div class='exec-box'><div class='exec-title'>Depósitos PNCD por tipo</div><div class='exec-muted'>Inspecionados e identificados com foco</div>", unsafe_allow_html=True)
        deposito = pd.DataFrame([{"Tipo": tipo, "Inspecionados": vals[0], "Com foco": vals[1]} for tipo, vals in OPERACAO_DEMO["depositos"].items()])
        deposito = deposito.set_index("Tipo")
        st.bar_chart(deposito, color=["#4a86d7", "#db5a5f"], height=180)
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        st.markdown("<div class='exec-box'><div class='exec-title'>Fatores de risco predominantes</div><div class='exec-muted'>Ocorrências classificadas no período</div><div style='margin-top:9px'>", unsafe_allow_html=True)
        st.markdown("".join(f"<span class='exec-pill'><b>{nome}</b> · {total}</span>" for nome, total in OPERACAO_DEMO["fatores"]), unsafe_allow_html=True)
        st.markdown("</div></div>", unsafe_allow_html=True)

    st.caption("Camada operacional demonstrativa pronta para integração com uma base real de vistorias, focos e PNCD. Os módulos territoriais oficiais do projeto original permanecem abaixo e nas demais abas.")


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

    .profile-kicker { color:#b29b53; font-size:10px; letter-spacing:1.6px; font-weight:800; }
    .profile-name { color:#173b31; font-family:Georgia,serif; font-size:30px; line-height:1.1; margin:4px 0 12px; }
    div[data-testid="stMetric"] { background:#f5f3e8; border:1px solid #e8e1c7; }
    .map-legend { background:#f5f0d8; border:1px solid #e4d9aa; padding:10px 12px; border-radius:8px; color:#34483a; font-size:12px; }
    footer { visibility: hidden; }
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
    """Localiza o código IBGE em diferentes versões do GeoJSON do IBGE."""
    propriedades = feature.get("properties") or {}
    chaves_prioritarias = (
        "codarea", "CD_MUN", "CD_GEOCMU", "geocodigo",
        "CD_GEOCODI", "codigo", "id"
    )

    valores = [propriedades.get(chave) for chave in chaves_prioritarias]
    valores.extend(propriedades.values())
    valores.append(feature.get("id"))

    for valor in valores:
        if valor is None:
            continue
        codigo = re.sub(r"\D", "", str(valor))
        if len(codigo) >= 7:
            candidato = codigo[-7:]
            if candidato in MUNICIPIOS:
                return candidato
    return None


@st.cache_data(ttl=2592000, show_spinner=False)
def carregar_malhas_rmbh():
    """Obtém e valida as 34 malhas; usa consulta estadual e retries individuais."""
    sessao = requests.Session()
    sessao.headers.update({"User-Agent": "ORMBH-IA/3.1 (dados públicos; contato: projeto)"})

    def requisitar_geojson(url, tentativas=3):
        ultimo_erro = None
        for tentativa in range(tentativas):
            try:
                resposta = sessao.get(url, timeout=(15, 75))
                resposta.raise_for_status()
                conteudo = resposta.json()
                if isinstance(conteudo, dict) and conteudo.get("type") in ("Feature", "FeatureCollection"):
                    return conteudo
                raise ValueError("Resposta do IBGE não contém GeoJSON válido.")
            except (requests.RequestException, ValueError) as erro:
                ultimo_erro = erro
                if tentativa < tentativas - 1:
                    import time
                    time.sleep(1.5 * (tentativa + 1))
        raise RuntimeError(str(ultimo_erro))

    features_por_codigo = {}
    erros = []

    # 1) Prioriza a consulta estadual, que evita 34 chamadas separadas.
    urls_estaduais = [
        f"{IBGE_MALHAS}/estados/31?intrarregiao=municipio&formato=application/vnd.geo+json&qualidade=minima",
        f"{IBGE_MALHAS}/estados/31?intrarregiao=municipio&formato=application/vnd.geo+json&qualidade=intermediaria",
    ]
    for url_estado in urls_estaduais:
        try:
            geojson = requisitar_geojson(url_estado, tentativas=2)
            lista = geojson.get("features", []) if geojson.get("type") == "FeatureCollection" else [geojson]
            for feature in lista:
                codigo = extrair_codigo_feature(feature)
                if codigo in MUNICIPIOS and feature.get("geometry"):
                    features_por_codigo[codigo] = feature
            if set(MUNICIPIOS).issubset(features_por_codigo):
                break
        except Exception as erro:
            erros.append(f"consulta estadual: {erro}")

    # 2) Consulta individual apenas para códigos ainda ausentes.
    faltantes = set(MUNICIPIOS) - set(features_por_codigo)
    for codigo in sorted(faltantes):
        urls = [
            f"{IBGE_MALHAS}/municipios/{codigo}?formato=application/vnd.geo+json&qualidade=minima",
            f"{IBGE_MALHAS}/municipios/{codigo}?formato=application/vnd.geo+json&qualidade=intermediaria",
            f"{IBGE_MALHAS}/municipios/{codigo}?formato=application/geo+json&qualidade=minima",
        ]
        obtido = False
        for url in urls:
            try:
                geojson = requisitar_geojson(url, tentativas=3)
                lista = geojson.get("features", []) if geojson.get("type") == "FeatureCollection" else [geojson]
                for feature in lista:
                    codigo_feature = extrair_codigo_feature(feature) or codigo
                    if codigo_feature == codigo and feature.get("geometry"):
                        features_por_codigo[codigo] = feature
                        obtido = True
                        break
                if obtido:
                    break
            except Exception as erro:
                ultimo_erro = erro
        if not obtido:
            erros.append(f"{MUNICIPIOS[codigo]} ({codigo}): {ultimo_erro}")

    faltantes = set(MUNICIPIOS) - set(features_por_codigo)
    if faltantes:
        nomes = ", ".join(f"{MUNICIPIOS[c]} ({c})" for c in sorted(faltantes))
        detalhe = "; ".join(erros[-8:])
        raise RuntimeError(
            "Não foi possível obter todas as 34 malhas municipais. "
            f"Municípios pendentes: {nomes}. Detalhes: {detalhe}"
        )

    linhas = []
    for codigo, feature in features_por_codigo.items():
        geometria = shape(feature["geometry"])
        if geometria.is_empty or not geometria.is_valid:
            geometria = geometria.buffer(0)
        if geometria.is_empty:
            raise ValueError(f"Geometria inválida para {MUNICIPIOS[codigo]} ({codigo}).")
        linhas.append({
            "codigo": codigo,
            "municipio": MUNICIPIOS[codigo],
            "geometry": geometria,
        })

    geometrias = gpd.GeoDataFrame(linhas, geometry="geometry", crs=DISPLAY_CRS)
    geometrias = geometrias.sort_values("municipio").reset_index(drop=True)
    if len(geometrias) != 34:
        raise RuntimeError(f"Esperadas 34 malhas municipais; recebidas {len(geometrias)}.")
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
    Cria a grade em projeção métrica local.
    Intersecta os hexágonos com os 34 municípios.
    Distribui população e PIB pela fração de área.
    """

    municipios = carregar_malhas_rmbh()
    municipios = municipios.to_crs(METRIC_CRS)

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
        crs=METRIC_CRS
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

    municipios = municipios.to_crs(METRIC_CRS)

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
        crs=METRIC_CRS
    )

    resultado = resultado.rename(columns={
        "populacao_2022": "populacao_estimada",
        "pib_total_mil_reais": "pib_estimado_mil_reais"
    })

    return resultado.to_crs(DISPLAY_CRS), municipios.to_crs(DISPLAY_CRS)


# ============================================================
# MAPA HEXAGONAL
# ============================================================

# Dados detalhados de Belo Horizonte transcritos da referência enviada
# pelo usuário (Terra Brasilis / Almanaque). Não são uma consulta automática.
PERFIL_REFERENCIA = {
    "Belo Horizonte": {
        "codigo": "3106200", "populacao": 2315560, "area_km2": 331,
        "densidade": 6995.6, "empregos_formais": 1729215,
        "renda_pessoa": 2749, "superior": 32.9, "alfabetizacao": 97.8,
        "esgoto": 97.0, "agua": 99.3, "idade_mediana": 38,
        "idhm": 0.810, "desastres": 3,
        "cobertura": {"Floresta": 5.0, "Cerrado e campos": 6.1, "Pasto": 2.6, "Cidade": 82.8},
        "economia": {"Agropecuária": 0.0, "Indústria": 17.5, "Serviços": 68.6, "Administração pública": 13.8},
        "fe": {"Católicos": 53.1, "Evangélicos": 27.3, "Espíritas": 3.9, "Matriz africana": 0.8, "Sem religião": 9.8, "Outras": 5.1},
        "colheita": {"Leite": 886000, "Alface": 154000, "Ovos de galinha": 74000},
        "universidades": {"PUC Minas": 41876, "UEMG": 20325, "Universidade Fumec": 3706},
        "energia_mw": {"Contagem": 19, "Ativas Data Center": 4, "Horizonte Têxtil": 3, "Vilma Alimentos": 3, "Hospital Mater Dei - Contorno I": 2, "Hospital Mater Dei - Contorno II": 2, "BH - Santa Efigênia": 2, "Espírito Santo": 1, "Central Mineirão": 1},
        "maravilhas": ["UFMG", "Conjunto Arquitetônico da Pampulha"],
        "ocupacoes": [
            ("Educação", 305100, 17.6, 2.7),
            ("Serviços administrativos", 239800, 13.9, 1.3),
            ("Comércio", 221600, 12.8, None),
            ("Administração pública", 191900, 11.1, None),
            ("Construção", 140800, 8.1, 1.7),
            ("Saúde", 129300, 7.5, None),
            ("Serviços técnicos e científicos", 111100, 6.4, 1.5),
            ("Hotéis e restaurantes", 63400, 3.7, None),
        ],
        "producao_bilhoes": 16.1, "ouro_bilhoes": 130.2,
        "ciencia_mil": 173.1, "energia_total_mw": 38,
        "cultura_mil": 14.2, "comida_milhoes": 4.4,
        "pib_per_capita": 56227,
        "recursos_cfem": "Areia de fundição — R$ 3.236",
        "fonte": "Referência Terra Brasilis / Almanaque enviada pelo usuário; anos-base variam por indicador.",
    }
}


def cor_por_valor(serie):
    valores = pd.to_numeric(serie, errors="coerce").fillna(0)
    if valores.max() == valores.min():
        return [[91, 139, 104, 205] for _ in valores]
    percentis = valores.rank(pct=True)
    cores = []
    for p in percentis:
        # Paleta temática inspirada no mapa de biomas da referência.
        if p < .25:
            cores.append([224, 211, 151, 220])
        elif p < .50:
            cores.append([177, 190, 123, 225])
        elif p < .75:
            cores.append([103, 157, 105, 230])
        else:
            cores.append([43, 112, 76, 235])
    return cores


def exibir_mapa_hexagonal(hexagonos, municipios, indicador):
    mapa = hexagonos.copy()
    colunas_indicador = {
        "População estimada": ("populacao_estimada", "pessoas"),
        "PIB estimado": ("pib_estimado_mil_reais", "R$ mil"),
        "Indústria": ("vab_industria_mil_reais", "R$ mil"),
        "Serviços": ("vab_servicos_mil_reais", "R$ mil"),
        "Agropecuária": ("vab_agropecuaria_mil_reais", "R$ mil"),
        "Administração pública": ("vab_administracao_mil_reais", "R$ mil"),
    }
    coluna, unidade = colunas_indicador[indicador]
    mapa["fill_color"] = cor_por_valor(mapa[coluna])
    mapa["populacao_estimada"] = mapa["populacao_estimada"].fillna(0)
    mapa["pib_estimado_mil_reais"] = mapa["pib_estimado_mil_reais"].fillna(0)

    geo_hex = json.loads(mapa.to_json())
    geo_municipios = json.loads(municipios.to_json())
    camada_hex = pdk.Layer(
        "GeoJsonLayer", data=geo_hex, id="grade-hexagonal", pickable=True,
        stroked=True, filled=True, get_fill_color="properties.fill_color",
        get_line_color=[248, 239, 194, 235], get_line_width=55,
        line_width_min_pixels=1, auto_highlight=True,
    )
    camada_municipios = pdk.Layer(
        "GeoJsonLayer", data=geo_municipios, id="limites-municipais",
        pickable=True, stroked=True, filled=False,
        get_line_color=[37, 76, 56, 240], get_line_width=130,
        line_width_min_pixels=2,
    )
    deck = pdk.Deck(
        layers=[camada_hex, camada_municipios],
        initial_view_state=pdk.ViewState(latitude=-19.84, longitude=-44.02, zoom=8.0, pitch=0),
        map_style="https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json",
        tooltip={"html": "<b>{hex_id}</b><br/>Municípios: {municipios}<br/>População estimada: {populacao_estimada}<br/>PIB estimado (R$ mil): {pib_estimado_mil_reais}",
                 "style": {"backgroundColor": "#172b28", "color": "#f7f1d7"}},
    )
    try:
        selecao = st.pydeck_chart(deck, use_container_width=True, height=690,
                                  on_select="rerun", selection_mode="single-object")
        objetos = (selecao or {}).get("selection", {}).get("objects", {})
        selecionados = objetos.get("grade-hexagonal", []) if isinstance(objetos, dict) else []
        if selecionados:
            st.session_state["hex_selecionado"] = selecionados[0].get("hex_id")
    except Exception:
        # Compatibilidade com versões do Streamlit sem seleção de objetos no PyDeck.
        st.pydeck_chart(deck, use_container_width=True, height=690)
    st.caption(f"Camada: {indicador} · Unidade: {unidade} · Grade de 25 km entre faces opostas. Passe o cursor sobre uma célula para consultar os valores.")


def _fmt_int(valor):
    return f"{valor:,.0f}".replace(",", ".") if pd.notna(valor) else "—"


def _fmt_brl(valor):
    return "R$ " + _fmt_int(valor)


def exibir_perfil_municipal(nome, dados_ibge, municipios_geo):
    """Painel lateral de perfil municipal; mostra só dados disponíveis."""
    st.markdown(f"<div class='profile-kicker'>★ MUNICÍPIO · MINAS GERAIS</div><div class='profile-name'>{nome}</div>", unsafe_allow_html=True)
    linha = dados_ibge[dados_ibge["municipio"] == nome]
    perfil = PERFIL_REFERENCIA.get(nome)
    if perfil:
        st.markdown(f"**{_fmt_int(perfil['populacao'])} habitantes** · {perfil['area_km2']} km² · {_fmt_int(perfil['densidade'])}/km²")
        st.caption("Perfil detalhado conforme referência fornecida · indicadores com anos-base distintos")
        a, b = st.columns(2)
        a.metric("Produção", f"R$ {perfil['producao_bilhoes']} bi")
        b.metric("Ouro", f"R$ {perfil['ouro_bilhoes']} bi")
        a, b = st.columns(2)
        a.metric("Ciência", f"{perfil['ciencia_mil']} mil")
        b.metric("Energia", f"{perfil['energia_total_mw']} MW")
        a, b = st.columns(2)
        a.metric("Cultura", f"{perfil['cultura_mil']} mil")
        b.metric("Comida", f"R$ {perfil['comida_milhoes']} mi")
        st.markdown("#### Maravilhas")
        st.write(" · ".join(perfil["maravilhas"]))
        st.markdown("#### Colheita · produção 2025")
        for produto, valor in perfil["colheita"].items():
            st.write(f"{produto}: **{_fmt_brl(valor)}**")
        st.markdown("#### Educação e infraestrutura")
        for instituicao, matriculas in perfil["universidades"].items():
            st.write(f"🎓 {instituicao}: **{_fmt_int(matriculas)} matrículas**")
        st.markdown("#### Energia · instalações listadas")
        for unidade, mw in perfil["energia_mw"].items():
            st.write(f"⚡ {unidade}: **{mw} MW**")
        st.markdown("#### Cidadãos · empregos formais (2024)")
        st.metric("Empregos formais", _fmt_int(perfil["empregos_formais"]))
        ocup = pd.DataFrame(perfil["ocupacoes"], columns=["Setor", "Empregos", "Participação (%)", "Multiplicador informado"])
        st.dataframe(ocup, hide_index=True, use_container_width=True)
        st.markdown("#### Comodidades")
        c1, c2 = st.columns(2)
        c1.metric("Renda por pessoa", _fmt_brl(perfil["renda_pessoa"]))
        c2.metric("Ensino superior (25+)", f"{perfil['superior']}%")
        c1.metric("Alfabetização", f"{perfil['alfabetizacao']}%")
        c2.metric("Esgoto adequado", f"{perfil['esgoto']}%")
        c1.metric("Água da rede", f"{perfil['agua']}%")
        c2.metric("IDHM (2010)", f"{perfil['idhm']:.3f}")
        st.markdown("#### Cobertura do solo · MapBiomas 2025")
        cobertura = pd.DataFrame({"Classe": list(perfil["cobertura"].keys()), "Área (%)": list(perfil["cobertura"].values())})
        fig = px.bar(cobertura, x="Área (%)", y="Classe", orientation="h", color="Classe", title="Cobertura informada")
        fig.update_layout(height=230, showlegend=False, margin=dict(l=0, r=0, t=40, b=0))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("#### Economia · PIB 2023")
        econ = pd.DataFrame({"Setor": list(perfil["economia"].keys()), "Participação (%)": list(perfil["economia"].values())})
        fig = px.pie(econ, names="Setor", values="Participação (%)", hole=.55)
        fig.update_layout(height=260, margin=dict(l=0, r=0, t=15, b=0))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("#### Recursos e mineração")
        st.write(perfil["recursos_cfem"])
        st.caption(perfil["fonte"])
    else:
        st.info("O painel detalhado deste município será preenchido conforme as bases oficiais e os arquivos complementares forem integrados. Nenhum indicador municipal foi estimado ou inventado para esta ficha.")
        if not linha.empty:
            reg = linha.iloc[0]
            st.markdown("#### Indicadores IBGE disponíveis")
            st.metric("População · Censo 2022", _fmt_int(reg.get("populacao_2022", np.nan)))
            pib = reg.get("pib_total_mil_reais", np.nan)
            st.metric("PIB · 2023", f"R$ {_fmt_int(pib)} mil" if pd.notna(pib) else "Indisponível")
            for rotulo, campo in [("Agropecuária", "vab_agropecuaria_mil_reais"), ("Indústria", "vab_industria_mil_reais"), ("Serviços", "vab_servicos_mil_reais"), ("Administração pública", "vab_administracao_mil_reais")]:
                valor = reg.get(campo, np.nan)
                st.write(f"{rotulo}: **{_fmt_brl(valor)} mil**" if pd.notna(valor) else f"{rotulo}: —")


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

    st.caption("Versão 3.0 | Dados públicos e indicadores territoriais")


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

    exibir_painel_operacional()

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
    st.markdown('<div class="section-title">Atlas de Inteligência Territorial · RMBH</div>', unsafe_allow_html=True)
    st.write("Explore a grade hexagonal, compare indicadores e consulte o perfil de cada município em um painel lateral.")

    try:
        with st.spinner("Obtendo malhas oficiais do IBGE e construindo a grade hexagonal..."):
            hexagonos, municipios_geo = calcular_indicadores_hexagonais(dados_ibge)

        c_mapa, c_perfil = st.columns([2.25, 1], gap="medium")
        with c_mapa:
            indicador = st.selectbox("Camada temática", [
                "População estimada", "PIB estimado", "Indústria", "Serviços", "Agropecuária", "Administração pública"
            ], key="camada_hexagonal")
            st.markdown("<div class='map-legend'>▰ Baixa intensidade　▰ Média　▰ Alta　|　Contorno verde: limites municipais　|　Clique em uma célula para seleção quando suportado pelo Streamlit</div>", unsafe_allow_html=True)
            exibir_mapa_hexagonal(hexagonos, municipios_geo, indicador)
            st.metric("Células hexagonais", len(hexagonos), "Grade regular · 25 km entre faces opostas")
            st.markdown("#### Dados por hexágono")
            colunas_hex = ["hex_id", "municipios", "area_intersecao_km2", "populacao_estimada", "pib_estimado_mil_reais"]
            st.dataframe(hexagonos[colunas_hex], use_container_width=True, hide_index=True)
            csv_hex = hexagonos[colunas_hex].to_csv(index=False).encode("utf-8-sig")
            st.download_button("⬇️ Exportar indicadores hexagonais", data=csv_hex,
                               file_name="ormbh_hexagonos_25km.csv", mime="text/csv")
        with c_perfil:
            opcoes_municipios = sorted(MUNICIPIOS.values())
            indice = opcoes_municipios.index(municipio_selecionado) if municipio_selecionado in opcoes_municipios else opcoes_municipios.index("Belo Horizonte")
            nome_perfil = st.selectbox("Município em foco", opcoes_municipios, index=indice, key="municipio_perfil_hex")
            exibir_perfil_municipal(nome_perfil, dados_ibge, municipios_geo)
    except Exception as erro:
        st.error("Não foi possível construir o Atlas Hexagonal.")
        st.exception(erro)

    st.markdown("<div class='source-note'><b>Metodologia:</b> os indicadores municipais do IBGE são distribuídos pelas células conforme a proporção de área de cada município que intersecta o hexágono. São estimativas espaciais, não medições locais. A ficha detalhada de Belo Horizonte reproduz os dados encaminhados pelo usuário e mantém seus anos-base e fonte declarados.</div>", unsafe_allow_html=True)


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
