"""Caderno de Eventos, Notícias RMBH + Colar e Administração protegida."""
import hmac
import html
import re
import time
from datetime import date

import pandas as pd
import streamlit as st

from .. import visibilidade
from ..config import MUNICIPIOS_TODOS
from ..noticias import carregar_noticias, idade_atualizacao

# Eventos verificados. Fica vazio até existir uma base real (Supabase); nada de exemplo aqui,
# para um registro de teste nunca ser confundido com uma ocorrência verdadeira.
EVENTOS = []

INTERVALO_COLETA_S = 600   # mínimo entre coletas manuais de notícias (vale para todos os visitantes)
MAX_TENTATIVAS_SENHA = 5
_ULTIMA_COLETA = {"t": 0.0}


def _txt(valor):
    """Escapa texto vindo de fora antes de entrar em HTML."""
    return html.escape(str(valor if valor is not None else ""), quote=True)


def _url_segura(url):
    """Só aceita http(s); qualquer outra coisa (javascript:, data:) vira '#'."""
    url = str(url or "").strip()
    return html.escape(url, quote=True) if re.match(r"^https?://", url, re.I) else "#"


def render(*args):
    st.markdown('<div class="section-title">Caderno de Eventos</div>', unsafe_allow_html=True)
    st.write("Acervo público de ocorrências ambientais, separado de notícias e de sinais automáticos.")
    if not EVENTOS:
        st.info("Ainda não há eventos verificados cadastrados. Quando houver, eles aparecem aqui com a fonte oficial.")
        return
    eventos = pd.DataFrame(EVENTOS)
    filtro = st.selectbox("Filtrar por município", ["Todos"] + sorted(MUNICIPIOS_TODOS.values()))
    if filtro != "Todos":
        eventos = eventos[eventos["cidade"] == filtro]
    for row in eventos.to_dict("records"):
        st.markdown(f"<div class='source-note'><b>{_txt(row['tipo'])} · {_txt(row['cidade'])}</b><br><strong>{_txt(row['titulo'])}</strong><br>{_txt(row['resumo'])}<br><small>{_txt(row['data'])} · {_txt(row['fonte'])}</small></div>", unsafe_allow_html=True)
    st.download_button("⬇️ Exportar caderno", eventos.to_csv(index=False).encode("utf-8-sig"), "caderno_eventos_ormbh.csv", "text/csv")


def noticias(*args):
    st.markdown('<div class="section-title">Notícias RMBH + Colar</div>', unsafe_allow_html=True)
    st.write("Manchetes coletadas de portais brasileiros e filtradas por menção aos 50 municípios, à RMBH ou ao Colar Metropolitano. Notícias são mídia e não confirmação oficial de alerta.")
    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("↻ Atualizar notícias", width="stretch", key="atualizar_noticias_rmbh"):
            if time.time() - _ULTIMA_COLETA["t"] < INTERVALO_COLETA_S:
                st.info("As notícias foram atualizadas há poucos minutos. Tente de novo em alguns minutos.")
            else:
                _ULTIMA_COLETA["t"] = time.time()
                try:
                    carregar_noticias.clear()
                    from scripts import fetch_news
                    fetch_news.main()
                except Exception:
                    st.warning("Não foi possível atualizar agora. Mostrando o último resultado salvo.")
                else:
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
            f"<div class='source-note'><b>{_txt(item.get('source', 'Portal brasileiro'))}</b> · <small>{_txt(data)}</small><br>"
            f"<strong>{_txt(item.get('title', ''))}</strong><br><a href='{_url_segura(item.get('url'))}' target='_blank' rel='noopener noreferrer'>Abrir notícia ↗</a></div>",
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
    erros = st.session_state.get("admin_tentativas_ormbh", 0)
    if erros >= MAX_TENTATIVAS_SENHA:
        st.error("Muitas tentativas incorretas nesta sessão. Feche e abra o app mais tarde.")
        return
    senha = st.text_input("Senha de administração", type="password", key="admin_password_ormbh")
    if not senha:
        st.info("Informe a senha para acessar os formulários administrativos.")
        return
    if not hmac.compare_digest(senha.encode("utf-8"), senha_configurada.encode("utf-8")):
        st.session_state["admin_tentativas_ormbh"] = erros + 1
        time.sleep(1.5)
        st.error("Senha incorreta.")
        return
    if not visibilidade.eh_admin():
        visibilidade.definir_admin(True)
        st.rerun()  # redesenha o menu já em modo administrador
    st.success("Acesso administrativo autorizado nesta sessão.")
    if st.button("Sair do modo administrador"):
        visibilidade.definir_admin(False)
        st.session_state.pop("admin_password_ormbh", None)
        st.rerun()
    from .. import navegacao
    visibilidade.painel_admin(navegacao.SECOES)
    st.divider()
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
