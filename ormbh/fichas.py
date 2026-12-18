"""Fichas municipais: leitura dos JSON em data/municipios/ e painel lateral de perfil.

Cada município tem um arquivo `data/municipios/<slug>.json`. A ficha só mostra as seções
que existirem no arquivo; o que não foi preenchido simplesmente não aparece (nada é estimado).
Veja docs/FICHAS.md para o formato e `data/municipios/_modelo.json` para um arquivo em branco.
"""
import json
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from .config import COLAR_MUNICIPIOS, MUNICIPIOS, MUNICIPIOS_TODOS
from .legado import converter_formato_antigo, eh_formato_antigo, ler_json_tolerante, limpar

PASTA_FICHAS = Path(__file__).resolve().parent.parent / "data" / "municipios"
PASTA_AUTO = Path(__file__).resolve().parent.parent / "data" / "auto"

STATUS_ROTULOS = {"completo": "Ficha completa", "parcial": "Ficha parcial", "aguardando": "Aguardando dados"}


def slug(nome):
    """'São José da Lapa' → 'sao-jose-da-lapa' (nome do arquivo da ficha)."""
    texto = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")


def _data_br(iso):
    try:
        a, m, d = str(iso).split("-")
        return f"{d}/{m}/{a}"
    except ValueError:
        return str(iso)


def _aplicar_auto(ficha, auto):
    """Sobrepõe à ficha (valor fixo) os dados oficiais de data/auto/, só se passarem na validação.

    Se o arquivo não existir ou o valor for inválido, a ficha segue valendo sem alteração.
    """
    campos = (auto or {}).get("campos") or {}
    origem = {}
    pop = campos.get("populacao") or {}
    valor = pop.get("valor")
    if isinstance(valor, (int, float)) and valor > 0:
        ficha["populacao"] = valor
        area = ficha.get("area_km2")
        if isinstance(area, (int, float)) and area > 0:
            ficha["densidade"] = round(valor / area, 1)
        origem["populacao"] = pop
    econ = campos.get("economia") or {}
    partes = econ.get("valor")
    if (isinstance(partes, dict) and partes and all(isinstance(v, (int, float)) for v in partes.values())
            and 95 <= sum(partes.values()) <= 105):
        ficha["economia"] = partes
        origem["economia"] = econ
    if origem:
        ficha["_origem"] = origem
    return ficha


def _ler_ficha_arquivo(caminho):
    """Lê um arquivo de ficha. Aceita o formato atual e o antigo (convertido na leitura); None se ilegível."""
    try:
        ficha = ler_json_tolerante(caminho.read_text(encoding="utf-8"))
        if eh_formato_antigo(ficha):
            ficha = converter_formato_antigo(ficha)
        return limpar(ficha)
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def diagnostico_fichas():
    """Lista dos municípios cuja ficha não existe ou não pôde ser lida: [(nome, motivo)]."""
    problemas = []
    for nome in MUNICIPIOS_TODOS.values():
        caminho = PASTA_FICHAS / f"{slug(nome)}.json"
        if not caminho.exists():
            problemas.append((nome, f"arquivo {caminho.name} não encontrado"))
        elif _ler_ficha_arquivo(caminho) is None:
            problemas.append((nome, f"arquivo {caminho.name} ilegível"))
    return problemas


def recorte(nome):
    """'RMBH' (34 municípios) ou 'Colar' (16)."""
    return "RMBH" if nome in MUNICIPIOS.values() else "Colar"


def contar_fichas(recorte_filtro=None):
    """Quantas fichas há em cada status. recorte_filtro: None (todas), 'RMBH' ou 'Colar'."""
    contagem = {"completo": 0, "parcial": 0, "aguardando": 0}
    fonte = {"RMBH": MUNICIPIOS, "Colar": COLAR_MUNICIPIOS}.get(recorte_filtro, MUNICIPIOS_TODOS)
    for nome in fonte.values():
        ficha = carregar_ficha(nome) or {}
        status = ficha.get("status", "aguardando")
        contagem[status if status in contagem else "aguardando"] += 1
    return contagem


@st.cache_data(ttl=300, show_spinner=False)
def carregar_ficha(nome):
    """Lê a ficha do município (valor fixo) e aplica por cima a camada automática, se houver.

    Devolve None se o arquivo da ficha não existir ou estiver inválido.
    """
    ficha = _ler_ficha_arquivo(PASTA_FICHAS / f"{slug(nome)}.json")
    if ficha is None:
        return None
    try:
        auto = json.loads((PASTA_AUTO / f"{slug(nome)}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ficha
    try:
        return _aplicar_auto(ficha, auto)
    except Exception:  # camada automática nunca derruba a ficha
        return ficha


def _fmt_int(valor):
    return f"{valor:,.0f}".replace(",", ".") if pd.notna(valor) else "—"


def _num_br(x, casas=1):
    """12.5 → '12,5'; 3.0 → '3' (vírgula decimal, ponto de milhar)."""
    texto = f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return texto[:-2] if casas and texto.endswith(",0" * 1) and casas == 1 else texto


def _brl_curto(v):
    """R$ 2,9 bi · R$ 24,1 mi · R$ 239 mil · R$ 3.236."""
    if v >= 1e9:
        return f"R$ {_num_br(v / 1e9)} bi"
    if v >= 1e6:
        return f"R$ {_num_br(v / 1e6)} mi"
    if v >= 1e4:
        return f"R$ {_num_br(v / 1e3, 0 if v >= 1e5 else 1)} mil"
    return f"R$ {_fmt_int(v)}"


def _cont_curto(v):
    """Contagens: 25 · 6.985 · 173,1 mil."""
    return f"{_num_br(v / 1e3)} mil" if v >= 1e4 else _fmt_int(v)


def _tem(ficha, *chaves):
    return any(ficha.get(c) not in (None, "", [], {}) for c in chaves)


def _metricas(pares):
    """Mostra métricas em 2 colunas, só as que têm valor. pares = [(rótulo, texto_ou_None)]."""
    pares = [(r, v) for r, v in pares if v is not None]
    for i in range(0, len(pares), 2):
        colunas = st.columns(2)
        for coluna, (rotulo, valor) in zip(colunas, pares[i:i + 2]):
            coluna.metric(rotulo, valor)


def _linha_br(rotulo, valor, texto_valor, ref, texto_ref, menor_e_melhor=False):
    """Linha 'rótulo · valor ▲/▼ BR referência' (verde = melhor que o Brasil)."""
    seta = ""
    if ref is not None and valor is not None:
        acima = valor > ref
        bom = (not acima) if menor_e_melhor else acima
        cor = "#2e7d32" if bom else "#c0392b"
        seta = f" <span style='color:{cor};font-size:.85em'>{'▲' if acima else '▼'} BR {texto_ref}</span>"
    st.markdown(f"{rotulo}: **{texto_valor}**{seta}", unsafe_allow_html=True)


CORES_COBERTURA = {"Floresta": "#2d7a4f", "Cerrado e campos": "#a9b857", "Pasto": "#e5cf85", "Lavoura": "#f0a04b",
                   "Silvicultura": "#8a6aa8", "Cidade": "#d9534f", "Água": "#4a90c8"}
CORES_FE = {"Católicos": "#8470c0", "Evangélicos": "#c76a97", "Espíritas": "#4a7fc6", "Matriz africana": "#3aa9a0",
            "Sem religião": "#b8c0bb", "Outras": "#5a6870"}


_TEXTO_CLARO = "#eef6f1"


def _claro(cor):
    h = cor.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (0.299 * r + 0.587 * g + 0.114 * b) > 150


def fundo_transparente(fig, altura, **extra):
    """Gráfico sem o retângulo branco: fundo transparente e letras claras em negrito, legíveis sobre o fundo escuro do painel."""
    fig.update_layout(height=altura, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=_TEXTO_CLARO, size=14, family="Source Sans Pro, Arial, sans-serif"),
                      legend=dict(font=dict(color=_TEXTO_CLARO, size=13), title=None), **extra)


def _barra_empilhada(dados, cores, titulo):
    df = pd.DataFrame({"Classe": list(dados.keys()), "Valor": list(dados.values())})
    df["Linha"] = titulo
    df["Rotulo"] = [f"<b>{_num_br(v)}%</b>" if v >= 8 else "" for v in df["Valor"]]
    fig = px.bar(df, x="Valor", y="Linha", color="Classe", orientation="h", barmode="stack",
                 color_discrete_map=cores, text="Rotulo", custom_data=["Classe"])
    fig.update_traces(textposition="inside", insidetextanchor="middle", textangle=0, textfont=dict(size=15),
                      hovertemplate="%{customdata[0]}: %{x}%<extra></extra>", marker_line=dict(color="rgba(0,0,0,.35)", width=1))
    for tr in fig.data:
        cor = (cores.get(tr.name) or "#888888")
        tr.textfont.color = "#10261e" if _claro(cor) else "#ffffff"
    fundo_transparente(fig, 160, margin=dict(l=0, r=0, t=5, b=0), yaxis_title=None, xaxis_title=None,
                        yaxis=dict(showticklabels=False), xaxis=dict(range=[0, 100], tickfont=dict(color=_TEXTO_CLARO, size=12), gridcolor="rgba(255,255,255,.12)"))
    fig.update_layout(legend=dict(orientation="h", y=-0.35, font=dict(color=_TEXTO_CLARO, size=13), title=None))
    st.plotly_chart(fig, width="stretch", theme=None)


def _bloco_ibge(nome, dados_ibge):
    linha = dados_ibge[dados_ibge["municipio"] == nome]
    if linha.empty:
        return
    reg = linha.iloc[0]
    st.markdown("#### Indicadores IBGE disponíveis")
    st.metric("População · Censo 2022", _fmt_int(reg.get("populacao_2022", np.nan)))
    pib = reg.get("pib_total_mil_reais", np.nan)
    st.metric("PIB · 2023", f"R$ {_fmt_int(pib)} mil" if pd.notna(pib) else "Indisponível")
    for rotulo, campo in [("Agropecuária", "vab_agropecuaria_mil_reais"), ("Indústria", "vab_industria_mil_reais"),
                          ("Serviços", "vab_servicos_mil_reais"), ("Administração pública", "vab_administracao_mil_reais")]:
        valor = reg.get(campo, np.nan)
        st.write(f"{rotulo}: **R$ {_fmt_int(valor)} mil**" if pd.notna(valor) else f"{rotulo}: —")


def exibir_perfil_municipal(nome, dados_ibge):
    """Painel lateral de perfil municipal; mostra só dados disponíveis."""
    st.markdown(f"<div class='profile-kicker'>★ MUNICÍPIO · MINAS GERAIS</div><div class='profile-name'>{nome}</div>",
                unsafe_allow_html=True)
    ficha = carregar_ficha(nome) or {}
    status = ficha.get("status", "aguardando")

    if status == "aguardando" or not ficha:
        st.info("A ficha detalhada deste município ainda está sendo preenchida. "
                "Nenhum indicador foi estimado ou inventado para esta ficha.")
        _bloco_ibge(nome, dados_ibge)
        return

    anos = ficha.get("anos", {})
    br = ficha.get("referencia_br", {})

    if _tem(ficha, "populacao"):
        partes = [f"**{_fmt_int(ficha['populacao'])} habitantes**"]
        if _tem(ficha, "area_km2"):
            partes.append(f"{_fmt_int(ficha['area_km2'])} km²")
        if _tem(ficha, "densidade"):
            partes.append(f"{_num_br(ficha['densidade'])}/km²")
        st.markdown(" · ".join(partes))
    origem = ficha.get("_origem", {})
    if "populacao" in origem:
        o = origem["populacao"]
        st.caption(f"População: dado oficial · {o.get('fonte', 'IBGE')} · confirmado em {_data_br(o.get('consultado_em', ''))}")
    st.caption(f"{STATUS_ROTULOS.get(status, status)} · indicadores com anos-base distintos")

    r = ficha.get("rendimentos", {})
    _metricas([
        ("Comida", _brl_curto(r["comida_reais"]) if "comida_reais" in r else None),
        ("Produção", _brl_curto(r["producao_reais"]) if "producao_reais" in r else None),
        ("Ouro", _brl_curto(r["ouro_reais"]) if "ouro_reais" in r else None),
        ("Ciência", _cont_curto(r["ciencia"]) if "ciencia" in r else None),
        ("Energia", f"{_fmt_int(r['energia_mw'])} MW" if "energia_mw" in r else None),
        ("Cultura", _cont_curto(r["cultura"]) if "cultura" in r else None),
    ])

    if _tem(ficha, "colheita"):
        st.markdown(f"#### Colheita · valor da produção {anos.get('colheita', '')}")
        for produto, valor in ficha["colheita"].items():
            st.write(f"{produto}: **{_brl_curto(valor)}**")
    if _tem(ficha, "mineracao_cfem", "energia_mw", "universidades"):
        st.markdown("#### Recursos e infraestrutura")
        cfem = ficha.get("mineracao_cfem")
        if cfem:
            st.write(f"⛏️ Mineração (CFEM) · {cfem['substancia']}: **{_brl_curto(cfem['valor_reais'])}**")
        for unidade, mw in (ficha.get("energia_mw") or {}).items():
            st.write(f"⚡ {unidade}: **{_fmt_int(mw)} MW**")
        for instituicao, matriculas in (ficha.get("universidades") or {}).items():
            st.write(f"🎓 {instituicao}: **{_fmt_int(matriculas)} matrículas**")
    if _tem(ficha, "distritos"):
        st.markdown("#### Distritos · onde o município se especializou")
        st.write(" · ".join(ficha["distritos"]))
    if _tem(ficha, "maravilhas"):
        st.markdown("#### Maravilhas")
        st.write(" · ".join(ficha["maravilhas"]))
    if _tem(ficha, "empregos_formais", "ocupacoes"):
        st.markdown(f"#### Cidadãos · empregos formais {anos.get('empregos', '')}")
        if _tem(ficha, "empregos_formais"):
            st.metric("Empregos formais", _fmt_int(ficha["empregos_formais"]))
        if _tem(ficha, "destaque_cidadaos"):
            st.info(ficha["destaque_cidadaos"])
        if _tem(ficha, "ocupacoes"):
            ocup = pd.DataFrame(ficha["ocupacoes"], columns=["Setor", "Empregos", "Participação (%)", "× Brasil"])
            from .tabela_bonita import tabela_html
            st.markdown(tabela_html(ocup, altura=360), unsafe_allow_html=True)
    if _tem(ficha, "renda_pessoa", "superior", "alfabetizacao", "esgoto", "agua", "idhm", "idade_mediana"):
        st.markdown("#### Comodidades")
        if _tem(ficha, "renda_pessoa"):
            _linha_br("Renda por pessoa", ficha["renda_pessoa"], f"R$ {_fmt_int(ficha['renda_pessoa'])}",
                      br.get("renda_pessoa"), f"R$ {_fmt_int(br['renda_pessoa'])}" if "renda_pessoa" in br else "")
        for rotulo, campo in [("Curso superior (25+)", "superior"), ("Alfabetização (15+)", "alfabetizacao"),
                              ("Esgoto adequado", "esgoto"), ("Água da rede geral", "agua")]:
            if _tem(ficha, campo):
                _linha_br(rotulo, ficha[campo], f"{_num_br(ficha[campo])}%", br.get(campo),
                          f"{_num_br(br[campo])}%" if campo in br else "")
        if _tem(ficha, "idade_mediana"):
            st.markdown(f"Idade mediana: **{ficha['idade_mediana']} anos**")
        if _tem(ficha, "idhm"):
            _linha_br(f"IDHM ({anos.get('idhm', 2010)})", ficha["idhm"], f"{ficha['idhm']:.3f}".replace(".", ","),
                      br.get("idhm"), f"{br['idhm']:.3f}".replace(".", ",") if "idhm" in br else "")
        for rotulo, campo in [("Indígenas", "indigenas"), ("Quilombolas", "quilombolas")]:
            if ficha.get(campo) is not None:
                st.markdown(f"{rotulo}: **{_num_br(ficha[campo])}%**")
        if ficha.get("desastres") is not None:
            _linha_br("Desastres reconhecidos", ficha["desastres"], str(ficha["desastres"]),
                      br.get("desastres"), str(br["desastres"]) if "desastres" in br else "", menor_e_melhor=True)
    if _tem(ficha, "fe"):
        st.markdown(f"#### Fé · Censo {anos.get('fe', 2022)}")
        _barra_empilhada(ficha["fe"], CORES_FE, "Fé")
    if _tem(ficha, "cobertura"):
        st.markdown(f"#### Cobertura do solo · MapBiomas {anos.get('cobertura', '')}")
        _barra_empilhada(ficha["cobertura"], CORES_COBERTURA, "Solo")
        if _tem(ficha, "floresta_perdida_pct"):
            st.caption(f"Desde 1985, {_num_br(ficha['floresta_perdida_pct'])}% da floresta natural virou outra coisa.")
    if _tem(ficha, "economia", "pib_per_capita"):
        st.markdown(f"#### Economia · PIB {anos.get('pib', '')}")
        if _tem(ficha, "pib_per_capita"):
            _linha_br("PIB por habitante", ficha["pib_per_capita"], f"R$ {_fmt_int(ficha['pib_per_capita'])}",
                      br.get("pib_per_capita"), f"R$ {_fmt_int(br['pib_per_capita'])}" if "pib_per_capita" in br else "")
        if "economia" in origem:
            o = origem["economia"]
            st.caption(f"Composição: dado oficial · {o.get('fonte', 'IBGE')} · confirmado em {_data_br(o.get('consultado_em', ''))}")
        if _tem(ficha, "economia"):
            econ = pd.DataFrame({"Setor": list(ficha["economia"].keys()), "Participação (%)": list(ficha["economia"].values())})
            fig = px.pie(econ, names="Setor", values="Participação (%)", hole=.55,
                         color="Setor", color_discrete_map={"Serviços": "#2f7fd6", "Indústria": "#7fb8ee", "Administração pública": "#e0584f", "Agropecuária": "#f1a9a4"})
            fig.update_traces(texttemplate="<b>%{percent}</b>", textposition="inside", insidetextfont=dict(size=15, color="#ffffff"),
                              marker=dict(line=dict(color="rgba(0,0,0,.35)", width=1)))
            fundo_transparente(fig, 280, margin=dict(l=0, r=0, t=15, b=0))
            st.plotly_chart(fig, width="stretch", theme=None)
    if _tem(ficha, "codigo"):
        st.caption(f"Código IBGE {ficha['codigo']}")
    if _tem(ficha, "fonte"):
        st.caption(ficha["fonte"])
    if status != "completo":
        _bloco_ibge(nome, dados_ibge)
