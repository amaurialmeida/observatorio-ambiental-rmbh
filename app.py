import json
import math
import re
import unicodedata
from datetime import datetime

from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import plotly.express as px
import pydeck as pdk
import requests
import streamlit as st
import streamlit.components.v1 as components


# ============================================================
# ORMBH-IA | OBSERVATÓRIO AMBIENTAL DA RMBH
# Versão 4.0 — Atlas territorial 3D: um hexágono por município, zoom Brasil → Minas → Grande BH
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
    div[data-testid="stMetricValue"] { font-size: 1.35rem; }
    div[data-testid="stMetricValue"] > div { white-space: normal; overflow: visible; text-overflow: clip; }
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

    caminho = f"{IBGE_SIDRA}/t/{tabela}/{{territorio}}/v/{variavel}/p/{periodo}"
    linhas = None
    ultimo_erro = None
    # Tenta só Minas Gerais (resposta leve) e, se falhar, o país inteiro.
    for territorio in ("n6/in%20n3%2031", "n6/all"):
        for _ in range(2):
            try:
                resposta = requests.get(
                    caminho.format(territorio=territorio),
                    timeout=(10, 45),
                    headers={"User-Agent": "ORMBH-IA/4.0"}
                )
                resposta.raise_for_status()
                linhas = resposta.json()
                break
            except Exception as erro:
                ultimo_erro = erro
        if linhas:
            break
    if not linhas:
        raise RuntimeError(f"SIDRA indisponível: {ultimo_erro}")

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

    # Cruzamento por nome + UF (mais seguro que depender só do código).
    resultado["em_mg"] = resultado["nome_sidra"].astype(str).str.strip().str.endswith("- MG")
    resultado["chave"] = (
        resultado["nome_sidra"].astype(str)
        .str.replace(r"\s*-\s*[A-Z]{2}\s*$", "", regex=True)
        .apply(normalizar_texto)
    )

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
    As consultas rodam em paralelo; falhas isoladas viram avisos, não travam o app.
    """

    base = pd.DataFrame({
        "codigo": list(MUNICIPIOS.keys()),
        "municipio": list(MUNICIPIOS.values())
    })
    base["chave"] = base["municipio"].apply(normalizar_texto)

    consultas = {
        "populacao_2022": (4709, 93, 2022),
        "pib_total_mil_reais": (5938, 37, 2023),
        "vab_agropecuaria_mil_reais": (5938, 513, 2023),
        "vab_industria_mil_reais": (5938, 517, 2023),
        "vab_administracao_mil_reais": (5938, 525, 2023),
        "vab_servicos_mil_reais": (5938, 6575, 2023),
    }

    def buscar(item):
        coluna, (tabela, variavel, periodo) = item
        try:
            return coluna, sidra_consultar(tabela, variavel, periodo), None
        except Exception as erro:
            return coluna, None, str(erro)

    with ThreadPoolExecutor(max_workers=6) as pool:
        resultados = list(pool.map(buscar, consultas.items()))

    fontes, erros = [], []
    for coluna, dados, erro in resultados:
        if dados is None:
            base[coluna] = np.nan
            erros.append(f"{coluna}: {erro}")
            continue
        por_nome = (dados[dados["em_mg"]].drop_duplicates("chave")
                    .set_index("chave")["valor"])
        por_codigo = dados.drop_duplicates("codigo").set_index("codigo")["valor"]
        valores = base["chave"].map(por_nome)
        base[coluna] = valores.fillna(base["codigo"].map(por_codigo))
        fonte = "IBGE Censo 2022" if coluna == "populacao_2022" else "IBGE PIB 2023"
        if fonte not in fontes:
            fontes.append(fonte)

    return base.drop(columns=["chave"]), fontes, erros


# ============================================================
# MALHA HEXAGONAL — UM HEXÁGONO POR MUNICÍPIO
# ============================================================
# Não depende de download de malhas: cada município ocupa uma célula
# hexagonal de mesmo tamanho. A célula foi posicionada o mais perto possível
# da sede municipal (coordenadas aproximadas) por um ajuste de menor
# deslocamento total, preservando a vizinhança geográfica.

HEX_LARGURA_KM = 10.0                       # distância entre faces opostas
HEX_RAIO_KM = HEX_LARGURA_KM / math.sqrt(3)  # raio (centro → vértice)
ORIGEM_LAT, ORIGEM_LON = -19.85, -44.02

# Coordenadas axiais (q, r) da célula de cada município (grade de pontas para cima).
HEX_CELULAS = {
    "Baldim": (-3, 7),
    "Belo Horizonte": (1, -1),
    "Betim": (-1, -2),
    "Brumadinho": (0, -4),
    "Caeté": (4, 0),
    "Capim Branco": (-3, 4),
    "Confins": (-1, 3),
    "Contagem": (0, -1),
    "Esmeraldas": (-4, 1),
    "Florestal": (-4, -1),
    "Ibirité": (1, -2),
    "Igarapé": (-1, -3),
    "Itaguara": (-1, -7),
    "Itatiaiuçu": (-2, -4),
    "Jaboticatubas": (1, 4),
    "Juatuba": (-3, -1),
    "Lagoa Santa": (0, 3),
    "Mário Campos": (0, -3),
    "Mateus Leme": (-3, -2),
    "Matozinhos": (-2, 4),
    "Nova Lima": (3, -2),
    "Nova União": (4, 2),
    "Pedro Leopoldo": (-2, 3),
    "Raposos": (3, -1),
    "Ribeirão das Neves": (-1, 1),
    "Rio Acima": (4, -3),
    "Rio Manso": (0, -6),
    "Sabará": (2, 0),
    "Santa Luzia": (1, 1),
    "São Joaquim de Bicas": (-2, -2),
    "São José da Lapa": (-1, 2),
    "Sarzedo": (0, -2),
    "Taquaraçu de Minas": (2, 3),
    "Vespasiano": (0, 2),
}

# Cidades de referência para orientação no mapa do estado (posições aproximadas).
CIDADES_MG = {
    "Uberlândia": (-18.92, -48.28), "Uberaba": (-19.75, -47.93),
    "Juiz de Fora": (-21.76, -43.35), "Montes Claros": (-16.73, -43.86),
    "Governador Valadares": (-18.85, -41.95), "Ipatinga": (-19.47, -42.54),
    "Divinópolis": (-20.14, -44.89), "Poços de Caldas": (-21.79, -46.56),
    "Varginha": (-21.55, -45.43), "Teófilo Otoni": (-17.86, -41.51),
    "Diamantina": (-18.24, -43.60), "Patos de Minas": (-18.58, -46.52),
    "Pouso Alegre": (-22.23, -45.94), "Barbacena": (-21.23, -43.77),
    "Ouro Preto": (-20.39, -43.50), "Sete Lagoas": (-19.46, -44.25),
}

VISTAS_MAPA = {
    "Minas Gerais": dict(latitude=-18.6, longitude=-44.6, zoom=6.2, pitch=30),
    "Grande BH": dict(latitude=-19.9, longitude=-44.02, zoom=9.5, pitch=40),
    "Brasil": dict(latitude=-14.5, longitude=-50.5, zoom=3.6, pitch=25),
}

LENTES = {
    "População": ("populacao_2022", "habitantes", "int"),
    "PIB": ("pib_total_mil_reais", "R$ mil", "int"),
    "PIB por habitante": ("pib_per_capita", "R$ por habitante", "int"),
    "Indústria": ("vab_industria_mil_reais", "R$ mil", "int"),
    "Serviços": ("vab_servicos_mil_reais", "R$ mil", "int"),
    "Agropecuária": ("vab_agropecuaria_mil_reais", "R$ mil", "int"),
    "Administração pública": ("vab_administracao_mil_reais", "R$ mil", "int"),
}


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


def _fmt_int(valor):
    return f"{valor:,.0f}".replace(",", ".") if pd.notna(valor) else "—"


def _fmt_brl(valor):
    return "R$ " + _fmt_int(valor)


def exibir_perfil_municipal(nome, dados_ibge):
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

    st.caption("Versão 4.0 | Dados públicos e indicadores territoriais")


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
        "34 hexágonos",
        "Um por município"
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
    st.write("Um hexágono por município da Região Metropolitana. Use o zoom do mapa, incline com o botão direito do mouse, "
             "troque a lente e clique em um hexágono para abrir o perfil do município.")

    try:
        hexes = construir_hexagonos(dados_ibge)
        opcoes_municipios = sorted(MUNICIPIOS.values())
        st.session_state.setdefault(
            "municipio_perfil_hex",
            municipio_selecionado if municipio_selecionado in opcoes_municipios else "Belo Horizonte")

        c_mapa, c_perfil = st.columns([2.25, 1], gap="medium")
        with c_mapa:
            try:
                lente = st.pills("Lente temática", list(LENTES), default="População", key="lente_hex")
            except Exception:
                lente = st.radio("Lente temática", list(LENTES), horizontal=True, key="lente_hex_radio")
            lente = lente or "População"
            try:
                vista = st.segmented_control("Enquadramento", list(VISTAS_MAPA), default="Minas Gerais", key="vista_hex")
            except Exception:
                vista = st.radio("Enquadramento", list(VISTAS_MAPA), horizontal=True, key="vista_hex_radio")
            vista = vista or "Minas Gerais"
            mostrar_nomes = st.toggle("Mostrar nomes dos municípios", value=True, key="nomes_hex") if vista == "Grande BH" else False
            st.markdown("<div class='map-legend'>▰ Menor valor　▰ Médio　▰ Maior valor　|　Âmbar: município em foco　|　Clique em um hexágono para abrir o perfil</div>", unsafe_allow_html=True)

            clicado = exibir_mapa_hexagonal(hexes, lente, vista, st.session_state["municipio_perfil_hex"], mostrar_nomes)
            if clicado and clicado != st.session_state.get("_ultimo_clique_hex"):
                st.session_state["_ultimo_clique_hex"] = clicado
                if clicado in opcoes_municipios and clicado != st.session_state["municipio_perfil_hex"]:
                    st.session_state["municipio_perfil_hex"] = clicado
                    st.rerun()

            st.metric("Células hexagonais", len(hexes), "1 hexágono por município")
            coluna_lente = LENTES[lente][0]
            st.markdown("#### Dados por município")
            colunas_tab = ["hex_id", "municipio", "populacao_2022", "pib_total_mil_reais", "pib_per_capita",
                           "vab_industria_mil_reais", "vab_servicos_mil_reais", "vab_agropecuaria_mil_reais",
                           "vab_administracao_mil_reais"]
            tabela_hex = hexes[colunas_tab].sort_values(coluna_lente, ascending=False, na_position="last")
            st.dataframe(tabela_hex, use_container_width=True, hide_index=True)
            csv_hex = tabela_hex.to_csv(index=False).encode("utf-8-sig")
            st.download_button("⬇️ Exportar indicadores por município", data=csv_hex,
                               file_name="ormbh_hexagonos_municipios.csv", mime="text/csv")
        with c_perfil:
            nome_perfil = st.selectbox("Município em foco", opcoes_municipios, key="municipio_perfil_hex")
            exibir_perfil_municipal(nome_perfil, dados_ibge)
    except Exception as erro:
        st.error("Não foi possível construir o Atlas Hexagonal.")
        st.exception(erro)

    st.markdown("<div class='source-note'><b>Metodologia:</b> cada município é representado por um hexágono de mesmo tamanho (10 km entre faces opostas); o tamanho não representa a área real. A posição de cada célula foi calculada a partir da localização aproximada da sede, mantendo a vizinhança geográfica. Altura e cor mostram a posição relativa do município na lente escolhida; os valores são os oficiais do IBGE (Censo 2022 e PIB dos Municípios 2023), sem estimativas espaciais. A ficha detalhada de Belo Horizonte reproduz os dados encaminhados pelo usuário e mantém seus anos-base e fonte declarados.</div>", unsafe_allow_html=True)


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
