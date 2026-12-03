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

from .config import MUNICIPIOS

PASTA_FICHAS = Path(__file__).resolve().parent.parent / "data" / "municipios"

STATUS_ROTULOS = {"completo": "Ficha completa", "parcial": "Ficha parcial", "aguardando": "Aguardando dados"}


def slug(nome):
    """'São José da Lapa' → 'sao-jose-da-lapa' (nome do arquivo da ficha)."""
    texto = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")


@st.cache_data(ttl=300, show_spinner=False)
def carregar_ficha(nome):
    """Lê a ficha do município; devolve None se o arquivo não existir ou estiver inválido."""
    caminho = PASTA_FICHAS / f"{slug(nome)}.json"
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def contar_fichas():
    """Quantas fichas há em cada status (para o indicador de progresso)."""
    contagem = {"completo": 0, "parcial": 0, "aguardando": 0}
    for nome in MUNICIPIOS.values():
        ficha = carregar_ficha(nome) or {}
        status = ficha.get("status", "aguardando")
        contagem[status if status in contagem else "aguardando"] += 1
    return contagem


def _fmt_int(valor):
    return f"{valor:,.0f}".replace(",", ".") if pd.notna(valor) else "—"


def _fmt_brl(valor):
    return "R$ " + _fmt_int(valor)


def _fmt_dec(valor, casas=1):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _tem(ficha, *chaves):
    return any(ficha.get(c) not in (None, "", [], {}) for c in chaves)


def _metricas(pares):
    """Mostra métricas em 2 colunas, só as que têm valor. pares = [(rótulo, texto_ou_None)]."""
    pares = [(r, v) for r, v in pares if v is not None]
    for i in range(0, len(pares), 2):
        colunas = st.columns(2)
        for coluna, (rotulo, valor) in zip(colunas, pares[i:i + 2]):
            coluna.metric(rotulo, valor)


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
        st.write(f"{rotulo}: **{_fmt_brl(valor)} mil**" if pd.notna(valor) else f"{rotulo}: —")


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

    if _tem(ficha, "populacao"):
        partes = [f"**{_fmt_int(ficha['populacao'])} habitantes**"]
        if _tem(ficha, "area_km2"):
            partes.append(f"{_fmt_dec(ficha['area_km2'], 0 if float(ficha['area_km2']).is_integer() else 1)} km²")
        if _tem(ficha, "densidade"):
            partes.append(f"{_fmt_dec(ficha['densidade'])}/km²")
        st.markdown(" · ".join(partes))
    st.caption(f"{STATUS_ROTULOS.get(status, status)} · indicadores com anos-base distintos")

    _metricas([
        ("Produção", f"R$ {ficha['producao_bilhoes']} bi" if _tem(ficha, "producao_bilhoes") else None),
        ("Ouro", f"R$ {ficha['ouro_bilhoes']} bi" if _tem(ficha, "ouro_bilhoes") else None),
        ("Ciência", f"{ficha['ciencia_mil']} mil" if _tem(ficha, "ciencia_mil") else None),
        ("Energia", f"{ficha['energia_total_mw']} MW" if _tem(ficha, "energia_total_mw") else None),
        ("Cultura", f"{ficha['cultura_mil']} mil" if _tem(ficha, "cultura_mil") else None),
        ("Comida", f"R$ {ficha['comida_milhoes']} mi" if _tem(ficha, "comida_milhoes") else None),
    ])

    if _tem(ficha, "maravilhas"):
        st.markdown("#### Maravilhas")
        st.write(" · ".join(ficha["maravilhas"]))
    if _tem(ficha, "colheita"):
        st.markdown("#### Colheita · produção")
        for produto, valor in ficha["colheita"].items():
            st.write(f"{produto}: **{_fmt_brl(valor)}**")
    if _tem(ficha, "universidades"):
        st.markdown("#### Educação e infraestrutura")
        for instituicao, matriculas in ficha["universidades"].items():
            st.write(f"🎓 {instituicao}: **{_fmt_int(matriculas)} matrículas**")
    if _tem(ficha, "energia_mw"):
        st.markdown("#### Energia · instalações listadas")
        for unidade, mw in ficha["energia_mw"].items():
            st.write(f"⚡ {unidade}: **{mw} MW**")
    if _tem(ficha, "empregos_formais", "ocupacoes"):
        st.markdown("#### Cidadãos · empregos formais")
        if _tem(ficha, "empregos_formais"):
            st.metric("Empregos formais", _fmt_int(ficha["empregos_formais"]))
        if _tem(ficha, "ocupacoes"):
            ocup = pd.DataFrame(ficha["ocupacoes"], columns=["Setor", "Empregos", "Participação (%)", "Multiplicador informado"])
            st.dataframe(ocup, hide_index=True, use_container_width=True)
    if _tem(ficha, "renda_pessoa", "superior", "alfabetizacao", "esgoto", "agua", "idhm"):
        st.markdown("#### Comodidades")
        _metricas([
            ("Renda por pessoa", _fmt_brl(ficha["renda_pessoa"]) if _tem(ficha, "renda_pessoa") else None),
            ("Ensino superior (25+)", f"{ficha['superior']}%" if _tem(ficha, "superior") else None),
            ("Alfabetização", f"{ficha['alfabetizacao']}%" if _tem(ficha, "alfabetizacao") else None),
            ("Esgoto adequado", f"{ficha['esgoto']}%" if _tem(ficha, "esgoto") else None),
            ("Água da rede", f"{ficha['agua']}%" if _tem(ficha, "agua") else None),
            ("IDHM (2010)", f"{ficha['idhm']:.3f}" if _tem(ficha, "idhm") else None),
        ])
    if _tem(ficha, "cobertura"):
        st.markdown("#### Cobertura do solo · MapBiomas")
        cobertura = pd.DataFrame({"Classe": list(ficha["cobertura"].keys()), "Área (%)": list(ficha["cobertura"].values())})
        fig = px.bar(cobertura, x="Área (%)", y="Classe", orientation="h", color="Classe", title="Cobertura informada")
        fig.update_layout(height=230, showlegend=False, margin=dict(l=0, r=0, t=40, b=0))
        st.plotly_chart(fig, use_container_width=True)
    if _tem(ficha, "economia"):
        st.markdown("#### Economia · PIB")
        econ = pd.DataFrame({"Setor": list(ficha["economia"].keys()), "Participação (%)": list(ficha["economia"].values())})
        fig = px.pie(econ, names="Setor", values="Participação (%)", hole=.55)
        fig.update_layout(height=260, margin=dict(l=0, r=0, t=15, b=0))
        st.plotly_chart(fig, use_container_width=True)
    if _tem(ficha, "recursos_cfem"):
        st.markdown("#### Recursos e mineração")
        st.write(ficha["recursos_cfem"])
    if _tem(ficha, "fonte"):
        st.caption(ficha["fonte"])
    if status != "completo":
        _bloco_ibge(nome, dados_ibge)
