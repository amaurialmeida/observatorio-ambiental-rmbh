"""Preparação & Resposta · Histórico de risco (evolução dos níveis por dia, a partir da rotina diária)."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .. import historico, saude
from ..config import MUNICIPIOS_TODOS
from ..risco import aviso_limiares
from .gestao_riscos import _faixa_emergencia

TODAS = "Todas as cidades (contagem por nível)"
COR = {"Baixo": "#4caf7d", "Atenção": "#e0c341", "Alto": "#e08a2e", "Crítico": "#d64541", "Sem dado": "#6b7b76"}


@st.cache_data(ttl=600, show_spinner=False)
def _df():
    return historico.carregar()


def render(*_a, **_k):
    st.markdown('<div class="section-title">Preparação & Resposta · Histórico de risco</div>', unsafe_allow_html=True)
    _faixa_emergencia()
    st.write("Como o nível de risco de cada cidade evoluiu dia a dia. Um registro é gravado todo dia de manhã pela rotina automática "
             "(chuva prevista, dengue, qualidade do ar, focos de calor e avisos do INMET). **Dia sem registro é dia sem dado**, não é dia sem risco.")
    aviso_limiares()
    df = _df()
    n_dias = historico.dias_com_registro(df)
    if df.empty:
        st.info("Ainda não há registros. O histórico começa quando a rotina diária rodar pela primeira vez "
                "(GitHub → Actions → “Rotina diária” → Run workflow). Nada foi estimado para o passado.")
        return
    primeiro, ultimo = df["data"].min(), df["data"].max()
    c1, c2, c3 = st.columns(3)
    c1.metric("Dias registrados", n_dias)
    c2.metric("Primeiro registro", primeiro.strftime("%d/%m/%Y"))
    c3.metric("Último registro", ultimo.strftime("%d/%m/%Y"))
    if (saude.agora().astimezone(saude.FUSO).date() - ultimo).days >= 3:
        st.warning("O último registro tem 3 dias ou mais. Verifique se a rotina diária está rodando (GitHub → Actions).")

    opcoes = [TODAS] + sorted(MUNICIPIOS_TODOS.values())
    esc = st.selectbox("O que ver", opcoes, key="hist_alvo")
    janela = st.radio("Período", ["30 dias", "90 dias", "Tudo"], horizontal=True, key="hist_janela")
    dias = {"30 dias": 30, "90 dias": 90}.get(janela)
    corte = ultimo - pd.Timedelta(days=dias).to_pytimedelta() if dias else None
    d = df if corte is None else df[df["data"] >= corte]

    if esc == TODAS:
        cont = historico.contagem_por_dia(d)
        fig = go.Figure()
        for nome in ["Crítico", "Alto", "Atenção", "Baixo", "Sem dado"]:
            fig.add_bar(x=[str(x) for x in cont["data"]], y=cont[nome], name=nome, marker_color=COR[nome])
        fig.update_layout(barmode="stack", height=360, margin=dict(l=8, r=8, t=24, b=8), yaxis_title="cidades", legend_orientation="h",
                          title="Número de cidades por nível de prioridade, por dia")
        st.plotly_chart(fig, width="stretch")
        st.caption("Prioridade = o maior entre os níveis de chuva, dengue, ar e focos. Não é um índice composto validado.")
        mud = historico.mudancas(df)
        if mud:
            ant, atu, sobe, desce = mud
            st.markdown(f"**Mudanças entre {ant.strftime('%d/%m')} e {atu.strftime('%d/%m')}**")
            nm = lambda i: historico.NOMES_NIVEL[i]
            st.write("Subiram: " + ("; ".join(f"{m} ({nm(a)} → {nm(b)})" for m, a, b in sobe) or "nenhuma"))
            st.write("Desceram: " + ("; ".join(f"{m} ({nm(a)} → {nm(b)})" for m, a, b in desce) or "nenhuma"))
        tabela = cont.rename(columns={"data": "Data"})
        st.dataframe(tabela.sort_values("Data", ascending=False), hide_index=True, width="stretch")
    else:
        g = historico.ordenar_por_dia(d, esc)
        x = [str(v) for v in g["data"]]
        fig = go.Figure()
        fig.add_scatter(x=x, y=g["prioridade"], mode="lines+markers", name="Prioridade", line=dict(shape="hv", color="#e08a2e"))
        fig.update_layout(height=260, margin=dict(l=8, r=8, t=24, b=8), title=f"{esc} · nível de prioridade (0 Baixo · 1 Atenção · 2 Alto · 3 Crítico)",
                          yaxis=dict(range=[-0.2, 3.2], dtick=1))
        st.plotly_chart(fig, width="stretch")
        a, b = st.columns(2)
        with a:
            f1 = go.Figure(go.Bar(x=x, y=g["chuva_max_mm"], marker_color="#4a90c8"))
            f1.update_layout(height=240, margin=dict(l=8, r=8, t=24, b=8), title="Maior chuva diária prevista (mm)")
            st.plotly_chart(f1, width="stretch")
        with b:
            f2 = go.Figure(go.Bar(x=x, y=g["dengue_casos"], marker_color="#c0392b"))
            f2.update_layout(height=240, margin=dict(l=8, r=8, t=24, b=8), title="Dengue: casos na última semana")
            st.plotly_chart(f2, width="stretch")
        st.caption("Barras ausentes = a fonte não respondeu naquele dia (nada foi estimado).")
        mostra = g.rename(columns={"data": "Data", "prioridade": "Prioridade", "chuva_max_mm": "Chuva máx. (mm)", "dengue_casos": "Dengue (casos)",
                                   "aqi": "AQI", "focos_48h": "Focos 48 h", "avisos": "Avisos INMET"})[
            ["Data", "Prioridade", "Chuva máx. (mm)", "Dengue (casos)", "AQI", "Focos 48 h", "Avisos INMET"]]
        st.dataframe(mostra.sort_values("Data", ascending=False), hide_index=True, width="stretch")
    st.download_button("Baixar histórico completo (CSV)", df.to_csv(index=False).encode("utf-8"), file_name="historico_risco_rmbh.csv",
                       mime="text/csv", icon=":material/download:", key="hist_baixar")
