"""Caderno de Eventos, Notícias do Brasil e Administração."""
from datetime import date
import re
import xml.etree.ElementTree as ET

import pandas as pd
import requests
import streamlit as st

from ..config import MUNICIPIOS_TODOS

EVENTOS_DEMO = [
    {"data": "2026-12-01", "tipo": "Tempestade", "cidade": "Nova Lima", "titulo": "Acompanhamento de chuva intensa", "resumo": "Registro editorial preparado para receber ocorrências verificadas por fonte oficial.", "fonte": "Aguardando fonte oficial"},
    {"data": "2026-11-28", "tipo": "Calor", "cidade": "Belo Horizonte", "titulo": "Observação de temperatura urbana", "resumo": "Sinal de contexto para o monitoramento municipal.", "fonte": "Observatório ORMBH"},
]
FEEDS = [("Agência Brasil", "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml"), ("((o))eco", "https://oeco.org.br/feed/"), ("ClimaInfo", "https://climainfo.org.br/feed/")]


def _feed(url, fonte):
    try:
        root = ET.fromstring(requests.get(url, timeout=10).content)
        out = []
        for item in root.iter():
            tag = item.tag.split("}")[-1]
            if tag not in ("item", "entry"):
                continue
            vals = {c.tag.split("}")[-1]: (c.text or "").strip() for c in item}
            title = vals.get("title", "")
            link = vals.get("link", "")
            if title:
                out.append({"Fonte": fonte, "Título": re.sub(r"\s+", " ", title), "Link": link})
        return out[:12]
    except Exception:
        return []


def render(*args):
    st.markdown('<div class="section-title">Caderno de Eventos</div>', unsafe_allow_html=True)
    st.write("Acervo público de ocorrências ambientais, separado de notícias e de sinais automáticos. O Supabase pode ser ativado por Secrets sem alterar o funcionamento público desta primeira versão.")
    eventos = pd.DataFrame(EVENTOS_DEMO)
    filtro = st.selectbox("Filtrar por município", ["Todos"] + sorted(MUNICIPIOS_TODOS.values()))
    if filtro != "Todos":
        eventos = eventos[eventos["cidade"] == filtro]
    for row in eventos.to_dict("records"):
        st.markdown(f"<div class='source-note'><b>{row['tipo']} · {row['cidade']}</b><br><strong>{row['titulo']}</strong><br>{row['resumo']}<br><small>{row['data']} · {row['fonte']}</small></div>", unsafe_allow_html=True)
    st.download_button("⬇️ Exportar caderno", eventos.to_csv(index=False).encode("utf-8-sig"), "caderno_eventos_ormbh.csv", "text/csv")


def noticias(*args):
    st.markdown('<div class="section-title">Notícias do Brasil</div>', unsafe_allow_html=True)
    st.write("Descoberta de cobertura jornalística ambiental. Mídia não é confirmação oficial de alerta ou ocorrência.")
    rows = []
    with st.spinner("Consultando feeds RSS..."):
        for fonte, url in FEEDS:
            rows.extend(_feed(url, fonte))
    if not rows:
        st.info("Os feeds não responderam nesta sessão. Consulte as fontes oficiais no menu Dados e Fontes.")
        return
    for row in rows:
        st.markdown(f"<div class='source-note'><b>{row['Fonte']}</b><br>{row['Título']}<br><a href='{row['Link']}' target='_blank'>Abrir fonte ↗</a></div>", unsafe_allow_html=True)


def administracao(*args):
    st.markdown('<div class="section-title">Administração</div>', unsafe_allow_html=True)
    st.write("Área de preparação editorial inspirada no Signal Brasil Anhanga. O cadastro persistente exige Supabase configurado com RLS; sem Secrets, o formulário funciona apenas como validação local.")
    with st.form("novo_evento_ormbh"):
        titulo = st.text_input("Título do evento")
        tipo = st.selectbox("Tipo", ["Tempestade", "Chuva / inundação", "Queimada", "Seca / calor", "Deslizamento", "Outro"])
        cidade = st.selectbox("Município", sorted(MUNICIPIOS_TODOS.values()))
        data = st.date_input("Data", value=date.today())
        resumo = st.text_area("Resumo")
        fonte = st.text_input("URL da fonte")
        if st.form_submit_button("Validar cadastro"):
            if not titulo.strip() or not resumo.strip():
                st.error("Título e resumo são obrigatórios.")
            else:
                st.success(f"Evento validado para {cidade}. Conecte o Supabase para persistir o registro.")
                st.json({"title": titulo.strip(), "event_type": tipo, "city": cidade, "event_date": data.isoformat(), "summary": resumo.strip(), "source_url": fonte.strip() or None})
