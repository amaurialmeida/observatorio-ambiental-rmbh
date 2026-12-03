"""Painel premium de cenários municipais El Niño 2026–2027."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from ..el_nino import MESES, explicacao, gerar_cenarios


def _css():
    st.markdown("""
    <style>
    .enso-hero{background:linear-gradient(135deg,#041a35 0%,#0b4777 52%,#087f8c 100%);border-radius:22px;padding:34px 38px 28px;color:#fff;margin-bottom:18px;position:relative;overflow:hidden;box-shadow:0 12px 30px rgba(4,26,53,.18)}
    .enso-hero:after{content:'〰';position:absolute;right:25px;top:-32px;font-size:170px;color:rgba(255,255,255,.10);font-weight:900;transform:rotate(-12deg)}
    .enso-kicker{font:700 11px 'DM Mono',monospace;letter-spacing:2px;color:#ffd166;text-transform:uppercase}.enso-title{font:900 42px Georgia,serif;line-height:1.05;margin:10px 0}.enso-sub{color:#d8effa;max-width:760px;line-height:1.6;font-size:15px}.enso-badge{display:inline-block;border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:6px 12px;margin:16px 6px 0 0;font:500 11px 'DM Mono',monospace;color:#fff;background:rgba(255,255,255,.10)}
    .enso-note{background:#eef8fc;border-left:5px solid #0b7da1;border-radius:9px;padding:14px 16px;color:#163b52;margin:10px 0 18px}.enso-card{background:#fff;border-radius:14px;padding:14px 16px;border-top:4px solid #0b7da1;box-shadow:0 3px 14px rgba(15,55,75,.08)}
    .risk-high{color:#b42318;font-weight:800}.risk-med{color:#a15c00;font-weight:800}.risk-low{color:#176b45;font-weight:800}
    </style>
    """, unsafe_allow_html=True)


def _chart_series(row, metric, title, color):
    vals = row[metric]
    fig = go.Figure(go.Scatter(x=MESES, y=vals, mode="lines+markers", line=dict(color=color, width=3), marker=dict(size=8), fill="tozeroy", fillcolor=color.replace(")", ",0.10)") if color.startswith("rgba") else "rgba(11,125,161,.10)", hovertemplate="%{x}: %{y:.2f}<extra></extra>"))
    fig.update_layout(title=title, height=300, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(6,58,100,.025)", margin=dict(l=20,r=20,t=45,b=25), xaxis=dict(showgrid=False), yaxis=dict(showgrid=True,gridcolor="#d7edf5"))
    return fig


def render(*args):
    _css()
    df = gerar_cenarios()
    st.markdown("""
    <div class="enso-hero"><div class="enso-kicker">PREVISÃO MUNICIPAL · ENSO 2026–2027 · RMBH + COLAR</div>
    <div class="enso-title">El Niño em 50 cidades</div>
    <div class="enso-sub">Um painel de cenários territoriais para transformar o sinal climático global em perguntas concretas para cada município: onde o calor urbano pode ser mais relevante, onde a chuva intensa merece atenção e como a incerteza muda entre os grupos territoriais.</div>
    <span class="enso-badge">50 instâncias municipais</span><span class="enso-badge">12 meses · Dez/26–Nov/27</span><span class="enso-badge">Cenário explicável</span><span class="enso-badge">Sem alerta automático</span></div>
    """, unsafe_allow_html=True)
    st.markdown("<div class='enso-note'><b>Como ler:</b> esta aba replica a experiência do projeto El Niño 2026, mas adapta o modelo para 50 cenários municipais. Ela não apresenta um XGBoost/LSTM treinado novamente nem substitui INMET, CEMADEN, Defesa Civil ou previsão oficial. Os índices abaixo são cenários relativos e transparentes, feitos para planejamento e comparação.</div>", unsafe_allow_html=True)
    tab1, tab2, tab3, tab4 = st.tabs(["Visão geral", "50 cidades", "Perfil municipal", "Método e limites"])
    with tab1:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Municípios processados", "50", "34 RMBH + 16 Colar")
        c2.metric("Meses projetados", "12", "dez/2026 a nov/2027")
        c3.metric("Maior atenção territorial", f"{int((df['risco_status']=='Alto').sum())}", "cenários de risco alto")
        c4.metric("Sinal ENSO de referência", "+1,95 °C", "pico do cenário global")
        st.markdown("### Mapa municipal de cenário")
        mapa = df.copy(); mapa["cor"] = mapa["risco_status"].map({"Alto":[190,57,45,220],"Moderado":[230,145,35,220],"Baixo":[35,128,81,220]}); mapa["tooltip"] = mapa.apply(lambda r: f"{r.municipio} · risco {r.risco_status}", axis=1)
        deck = pdk.Deck(layers=[pdk.Layer("ScatterplotLayer", data=mapa, get_position="[lon, lat]", get_radius=8500, get_fill_color="cor", get_line_color=[255,255,255,220], line_width_min_pixels=1, pickable=True, auto_highlight=True)], initial_view_state=pdk.ViewState(latitude=-19.92, longitude=-44.05, zoom=8.0), map_style="https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json", tooltip={"text":"{tooltip}"})
        st.pydeck_chart(deck, use_container_width=True, height=560)
        st.caption("Verde = baixo · âmbar = moderado · vermelho = alto. A cor é um cenário comparativo, não classificação oficial de risco.")
        st.markdown("### Distribuição dos cenários")
        dist = df.groupby(["recorte", "risco_status"]).size().reset_index(name="municípios")
        fig = go.Figure()
        for status, cor in [("Baixo","#238051"),("Moderado","#e69e2e"),("Alto","#be392d")]:
            sub = dist[dist.risco_status == status]; fig.add_trace(go.Bar(x=sub.recorte, y=sub.municípios, name=status, marker_color=cor))
        fig.update_layout(barmode="stack", height=330, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(6,58,100,.025)", margin=dict(t=25,b=25,l=20,r=20), yaxis=dict(title="Municípios"))
        st.plotly_chart(fig, use_container_width=True)
    with tab2:
        st.markdown("### Ranking de atenção do cenário")
        filtro = st.multiselect("Recorte", ["RMBH", "Colar"], default=["RMBH", "Colar"])
        view = df[df.recorte.isin(filtro)].copy().sort_values("risco_pico", ascending=False)
        table = view[["municipio","recorte","classe","chuva_status","temp_status","risco_status","risco_pico"]].rename(columns={"municipio":"Município","recorte":"Recorte","classe":"Grupo territorial","chuva_status":"Chuva","temp_status":"Temperatura","risco_status":"Risco do cenário","risco_pico":"Índice máximo"})
        st.dataframe(table, use_container_width=True, hide_index=True)
        st.download_button("⬇️ Baixar os 50 cenários em CSV", df.drop(columns=["chuva_serie","temp_serie","risco_serie"]).to_csv(index=False).encode("utf-8-sig"), "el_nino_cenarios_50_municipios.csv", "text/csv")
    with tab3:
        nome = st.selectbox("Escolha uma cidade", sorted(df.municipio), index=sorted(df.municipio).index("Belo Horizonte"))
        row = df[df.municipio == nome].iloc[0]
        st.markdown(f"<div class='enso-card'><div class='enso-kicker'>PERFIL MUNICIPAL · {row['recorte']}</div><h2>{row['municipio']}</h2><p>{explicacao(row)}</p></div>", unsafe_allow_html=True)
        a,b,c = st.columns(3); a.metric("Risco do cenário", row.risco_status); b.metric("Pico chuva relativa", f"{row.chuva_pico:.2f}"); c.metric("Pico térmico relativo", f"{row.temperatura_pico:.2f}")
        left, right = st.columns(2)
        with left: st.plotly_chart(_chart_series(row, "chuva_serie", "Sinal relativo de chuva intensa", "#0b7da1"), use_container_width=True)
        with right: st.plotly_chart(_chart_series(row, "temp_serie", "Sinal relativo de temperatura", "#c0392b"), use_container_width=True)
        st.markdown("### O que observar na cidade")
        st.info("Use este perfil para organizar perguntas locais: drenagem e encostas para o sinal de chuva; saúde, conforto térmico e energia para o sinal de temperatura; e atualização constante pelos órgãos oficiais.")
    with tab4:
        st.markdown("### Pipeline adaptado do projeto El Niño 2026")
        steps = [("1", "Sinal global ENSO", "Cenário mensal de referência para Niño 3.4 entre dezembro de 2026 e novembro de 2027."), ("2", "Caracterização territorial", "Cada cidade recebe grupo territorial, recorte RMBH/Colar, fator de relevo, exposição e ilha de calor operacional."), ("3", "50 instâncias", "O mesmo pipeline é executado uma vez para cada município, mantendo os parâmetros visíveis e exportáveis."), ("4", "Interpretação", "Os resultados viram categorias de chuva, temperatura e risco, sempre acompanhadas de incerteza e aviso metodológico."), ("5", "Verificação futura", "As séries observadas de INMET, CEMADEN, ANA e Defesa Civil poderão recalibrar e validar os cenários sem reescrever a navegação.")]
        for n, title, text in steps:
            st.markdown(f"<div class='enso-note'><b>{n}. {title}</b><br>{text}</div>", unsafe_allow_html=True)
        st.markdown("### Limitações honestas")
        st.warning("O repositório de referência descreve XGBoost + LSTM, mas não contém código treinável nem pesos do modelo. Por isso, esta versão não chama de ML uma fórmula que não foi treinada. Ela entrega uma camada de cenário municipal explicável e pronta para receber treinamento real quando houver séries históricas municipais consistentes.")
        st.markdown("### Fontes para a próxima calibração")
        st.markdown("[NOAA CPC · ENSO Diagnostic Discussion](https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso_advisory/ensodisc.shtml)  \n[INMET · Painel El Niño 2026–2027](https://portal.inmet.gov.br/uploads/notastecnicas/Painel-El-Ni%C3%B1o-6-Edi%C3%A7%C3%A3o.pdf)  \n[IRI · ENSO Forecast](https://iri.columbia.edu/our-expertise/climate/forecasts/enso/current/)  \n[Open-Meteo · dados meteorológicos atuais](https://open-meteo.com/)")
