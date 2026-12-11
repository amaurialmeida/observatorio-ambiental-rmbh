"""Página: Dados e Fontes — no padrão "Fontes & Créditos" dos demais observatórios de Amauri Almeida."""
from html import escape

import streamlit as st

# (sigla, nome, descrição, link, cor da borda/etiqueta, usada em)
FONTES = [
    ("IBGE", "IBGE — Censo Demográfico 2022, PIB dos Municípios e Malhas Territoriais",
     "População, PIB, renda, religião e limites dos 50 municípios (SIDRA 4709 e 5938; malhas territoriais).",
     "https://sidra.ibge.gov.br/tabela/4709", "#217c73"),
    ("INMET", "INMET — Avisos meteorológicos",
     "Avisos oficiais ativos por município (Tempestade, Chuvas Intensas etc.), com vigência e severidade.",
     "https://alertas2.inmet.gov.br/", "#3d83d8"),
    ("OPEN-METEO", "Open-Meteo — Previsão, temperatura e qualidade do ar",
     "Chuva prevista, temperatura atual e índice de qualidade do ar (AQI). Uso gratuito não comercial, com atribuição.",
     "https://open-meteo.com/", "#27a57a"),
    ("INFODENGUE", "InfoDengue — Fiocruz / FGV",
     "Níveis de alerta de dengue por município, atualizados semanalmente.",
     "https://info.dengue.mat.br/", "#d95f67"),
    ("NASA FIRMS", "NASA FIRMS — Focos de calor",
     "Focos de calor detectados por satélite nas últimas 48 horas na região.",
     "https://firms.modaps.eosdis.nasa.gov/", "#e5a72d"),
    ("MAPBIOMAS", "MapBiomas — Cobertura e uso da terra",
     "Estatísticas municipais de cobertura do solo, usadas como referência nas fichas.",
     "https://brasil.mapbiomas.org/downloads/estatisticas/", "#4f9d5d"),
    ("ATLAS DIGITAL", "Atlas Digital de Desastres no Brasil — MDR",
     "Registros históricos de desastres por município, usados como referência nas fichas.",
     "https://atlasdigital.mdr.gov.br/paginas/downloads.xhtml", "#b86a3b"),
    ("ANEEL", "ANEEL — Dados Abertos",
     "Dados abertos do setor elétrico (barragens e geração).",
     "https://dadosabertos.aneel.gov.br/", "#8a6fd1"),
    ("ANA", "ANA — Agência Nacional de Águas e Saneamento Básico",
     "Referência nacional para recursos hídricos.",
     "https://www.gov.br/ana/pt-br", "#2f8fb5"),
    ("IGAM", "IGAM — Instituto Mineiro de Gestão das Águas",
     "Referência estadual para recursos hídricos em Minas Gerais.",
     "https://www.igam.mg.gov.br/", "#2f8fb5"),
    ("ESRI · SENTINEL · OSM", "Esri, Copernicus Sentinel e OpenStreetMap — mapas e imagens",
     "Imagens de satélite e mapas-base. OpenStreetMap: © colaboradores (ODbL).",
     "https://www.openstreetmap.org/copyright", "#6b7f8c"),
]

TECNOLOGIAS = ["Python 3.12+", "Streamlit", "Plotly", "Folium", "PyDeck", "Pandas", "NumPy",
               "ReportLab", "GitHub Actions", "Open-Meteo API", "InfoDengue API", "NASA FIRMS API"]

PORTFOLIO = "https://amaurialmeida.github.io/environmental-portfolio/"
GITHUB_PERFIL = "https://github.com/amaurialmeida"
GITHUB_PROJETO = "https://github.com/amaurialmeida/observatorio-ambiental-rmbh"

CSS = """
<style>
.fc-label{font-size:.65rem;font-weight:800;letter-spacing:.2em;text-transform:uppercase;color:var(--teal-700,#217c73);margin-bottom:.3rem;}
.fc-title{font-size:1.6rem;font-weight:800;color:var(--ink,#eef8f3);margin-bottom:1.1rem;}
.fc-card{display:flex;gap:16px;align-items:flex-start;background:rgba(27,64,55,.82);border:1px solid var(--line,rgba(144,201,180,.18));
 border-left:4px solid var(--c);border-radius:14px;padding:1rem 1.2rem;margin-bottom:.8rem;}
.fc-sigla{flex:0 0 auto;min-width:96px;text-align:center;background:var(--c);color:#fff;font-weight:800;font-size:.68rem;
 padding:8px 10px;border-radius:8px;letter-spacing:.04em;}
.fc-nome{color:var(--ink,#eef8f3);font-weight:700;font-size:.95rem;margin-bottom:.2rem;}
.fc-nome a{color:inherit;text-decoration:none;border-bottom:1px dotted var(--muted,#91aaa2);}
.fc-desc{color:var(--muted,#91aaa2);font-size:.85rem;line-height:1.45;}
.fc-chips{display:flex;gap:8px;flex-wrap:wrap;margin:.4rem 0 1.4rem;}
.fc-chip{background:var(--teal-700,#217c73);color:#fff;font-size:.68rem;padding:4px 10px;border-radius:4px;font-weight:700;}
.fc-rodape{background:var(--teal-800,#103d35);border:1px solid var(--line,rgba(144,201,180,.18));border-radius:18px;padding:1.8rem;
 text-align:center;color:rgba(255,255,255,.82);margin-top:2rem;}
.fc-rodape h4{color:#d8f3e6;font-size:1.15rem;margin:0 0 .5rem;}
.fc-rodape p{font-size:.85rem;line-height:1.55;margin:.3rem 0;}
.fc-rodape a{color:#d8f3e6;font-weight:700;margin:0 .6rem;}
.fc-aviso{font-size:.78rem;opacity:.75;}
@media (max-width:640px){.fc-card{flex-direction:column;gap:8px}.fc-sigla{min-width:0;align-self:flex-start}}
</style>
"""


def _html_fontes():
    cartoes = []
    for sigla, nome, desc, url, cor in FONTES:
        cartoes.append(
            f'<div class="fc-card" style="--c:{cor}"><div class="fc-sigla">{escape(sigla)}</div><div>'
            f'<div class="fc-nome"><a href="{escape(url)}" target="_blank" rel="noopener">{escape(nome)}</a></div>'
            f'<div class="fc-desc">{escape(desc)}</div></div></div>'
        )
    return "".join(cartoes)


def _html_rodape():
    return (
        '<div class="fc-rodape"><h4>Amauri Almeida de Souza Junior</h4>'
        '<p>Pesquisador em meio ambiente · Observatório Ambiental RMBH (50 municípios da Grande BH e Colar Metropolitano), '
        'apoio à preparação para o El Niño 2026–2027.</p>'
        f'<p><a href="{PORTFOLIO}" target="_blank" rel="noopener">Portfólio</a>'
        f'<a href="{GITHUB_PERFIL}" target="_blank" rel="noopener">GitHub</a>'
        f'<a href="{GITHUB_PROJETO}" target="_blank" rel="noopener">Código do projeto</a></p>'
        '<p>Código: licença MIT · Textos, documentos e dados próprios: CC BY 4.0. Dados de terceiros mantêm a licença de cada fonte.</p>'
        '<p class="fc-aviso">Ferramenta de apoio à decisão e à pesquisa. Não substitui os avisos oficiais do INMET, '
        'do Cemaden e da Defesa Civil (199). Limiares de risco em validação.</p>'
        '<p class="fc-aviso">© 2026 · Observatório Ambiental RMBH · Brasil</p></div>'
    )


def render(dados_ibge=None, fontes_ibge=None, erros_ibge=None, total_populacao=None, total_pib=None,
           municipio_selecionado=None):
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="fc-label">Fontes científicas e oficiais</div>'
                '<div class="fc-title">Fontes &amp; Créditos</div>', unsafe_allow_html=True)
    st.markdown(_html_fontes(), unsafe_allow_html=True)

    st.markdown('<div class="fc-label" style="margin-top:1.4rem">Tecnologias utilizadas</div>', unsafe_allow_html=True)
    st.markdown('<div class="fc-chips">' + "".join(f'<span class="fc-chip">{escape(t)}</span>' for t in TECNOLOGIAS)
                + "</div>", unsafe_allow_html=True)

    st.markdown(_html_rodape(), unsafe_allow_html=True)
