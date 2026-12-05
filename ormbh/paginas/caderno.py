"""Caderno de Eventos, Notícias RMBH + Colar e Administração protegida."""
from datetime import date

import pandas as pd
import streamlit as st

from ..config import MUNICIPIOS_TODOS
from ..noticias import carregar_noticias, idade_atualizacao

EVENTOS_DEMO = [
    {"data": "2026-12-01", "tipo": "Tempestade", "cidade": "Nova Lima", "titulo": "Acompanhamento de chuva intensa", "resumo": "Registro editorial preparado para receber ocorrências verificadas por fonte oficial.", "fonte": "Aguardando fonte oficial"},
    {"data": "2026-11-28", "tipo": "Calor", "cidade": "Belo Horizonte", "titulo": "Observação de temperatura urbana", "resumo": "Sinal de contexto para o monitoramento municipal.", "fonte": "Observatório ORMBH"},
]


def render(*args):
    st.markdown('<div class="section-title">Caderno de Eventos</div>', unsafe_allow_html=True)
    st.write("Acervo público de ocorrências ambientais, separado de notícias e de sinais automáticos.")
    eventos = pd.DataFrame(EVENTOS_DEMO)
    filtro = st.selectbox("Filtrar por município", ["Todos"] + sorted(MUNICIPIOS_TODOS.values()))
    if filtro != "Todos":
        eventos = eventos[eventos["cidade"] == filtro]
    for row in eventos.to_dict("records"):
        st.markdown(f"<div class='source-note'><b>{row['tipo']} · {row['cidade']}</b><br><strong>{row['titulo']}</strong><br>{row['resumo']}<br><small>{row['data']} · {row['fonte']}</small></div>", unsafe_allow_html=True)
    st.download_button("⬇️ Exportar caderno", eventos.to_csv(index=False).encode("utf-8-sig"), "caderno_eventos_ormbh.csv", "text/csv")


def noticias(*args):
    st.markdown('<div class="section-title">Notícias RMBH + Colar</div>', unsafe_allow_html=True)
    st.write("Manchetes coletadas de portais brasileiros e filtradas por menção aos 50 municípios, à RMBH ou ao Colar Metropolitano. Notícias são mídia e não confirmação oficial de alerta.")
    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("↻ Atualizar notícias", use_container_width=True, key="atualizar_noticias_rmbh"):
            carregar_noticias.clear()
            from scripts import fetch_news
            fetch_news.main()
            st.rerun()
    items, updated = carregar_noticias()
    with col2:
        st.caption(f"Cache local: {idade_atualizacao(updated)} · atualização automática a cada 15 minutos")
    if not items:
        st.info("Nenhuma notícia regional foi encontrada nesta sessão. Use o botão para tentar novamente.")
        return
    for item in items:
        data = (item.get("date") or "")[:16].replace("T", " ")
        st.markdown(
            f"<div class='source-note'><b>{item.get('source', 'Portal brasileiro')}</b> · <small>{data}</small><br>"
            f"<strong>{item.get('title', '')}</strong><br><a href='{item.get('url', '#')}' target='_blank'>Abrir notícia ↗</a></div>",
            unsafe_allow_html=True,
        )


def administracao(*args):
    st.markdown('<div class="section-title">Administração</div>', unsafe_allow_html=True)
    st.write("Área protegida para cadastro editorial. Defina `ADMIN_PASSWORD` nos Secrets do Streamlit antes de publicar.")
    try:
        senha_configurada = str(st.secrets.get("ADMIN_PASSWORD", "")).strip()
    except Exception:
        senha_configurada = ""
    if not senha_configurada:
        st.error("Administração bloqueada: o Secret ADMIN_PASSWORD ainda não foi configurado.")
        st.code("ADMIN_PASSWORD = \"uma-senha-forte\"", language="toml")
        return
    senha = st.text_input("Senha de administração", type="password", key="admin_password_ormbh")
    if senha != senha_configurada:
        st.info("Informe a senha para acessar os formulários administrativos.")
        return
    st.success("Acesso administrativo autorizado nesta sessão.")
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
