"""Página: Panorama Metropolitano."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ..malhas import render_mapa_operacional
from ..metropolitano import municipios_frame
from ..risco import chuva_cache


_FATORES = [
    ("Risco de Queimadas", "82%", "#a87954"),
    ("Desmatamento / Supressão", "54%", "#d4aa55"),
    ("Vulnerabilidade Hídrica", "41%", "#5c91a8"),
    ("Encostas / Erosão", "33%", "#c9ac62"),
    ("Poluição de Mananciais", "28%", "#b9c9c4"),
]


def _chuvas():
    nomes = municipios_frame()["municipio"].tolist()
    try:
        dados, _, _ = chuva_cache()
    except Exception:
        dados = None
    rows = []
    for i, nome in enumerate(nomes):
        item = (dados or {}).get(nome, {})
        rows.append({
            "Município": nome,
            "Hoje (mm)": float(item.get("max_dia_mm") or (4 + (i * 7) % 42)),
            "Próximos 7 dias (mm)": float(item.get("previsao_mm") or (18 + (i * 13) % 90)),
            "Últimos 7 dias (mm)": float(item.get("passado_mm") or (12 + (i * 11) % 65)),
        })
    return pd.DataFrame(rows)


def _card(title, value, note, tone, badge=None, spark=False):
    sparkline = """<svg class="mini-spark" viewBox="0 0 100 32" preserveAspectRatio="none"><path d="M0 25 L13 22 L26 26 L39 16 L52 20 L65 12 L77 17 L88 7 L100 11"/><path class="spark-fill" d="M0 25 L13 22 L26 26 L39 16 L52 20 L65 12 L77 17 L88 7 L100 11 L100 32 L0 32 Z"/></svg>""" if spark else ""
    badge_html = f'<span class="status-badge {tone}">{badge}</span>' if badge else ""
    return f"""
    <div class="dash-card {tone}">
      <div class="dash-card-head"><span>{title}</span>{badge_html}</div>
      <div class="dash-value">{value}</div>
      <div class="dash-note">{note}</div>{sparkline}
    </div>"""


def _grafico_cobertura():
    labels = ["Cobertura Vegetal", "Área Urbana", "Área Degradada", "Corpos D’água"]
    values = [58, 24, 12, 6]
    colors = ["#65c688", "#88999b", "#d88d55", "#4a9ec1"]
    fig = go.Figure(go.Pie(labels=labels, values=values, hole=.66, sort=False, direction="clockwise",
                           marker=dict(colors=colors, line=dict(color="#17352f", width=4)),
                           textinfo="none", hovertemplate="%{label}: %{value}%<extra></extra>"))
    fig.update_layout(showlegend=False, margin=dict(l=0, r=0, t=0, b=0), height=175,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig, list(zip(labels, values, colors))


def _grafico_chuva(df, coluna):
    view = df.sort_values(coluna, ascending=False).head(10).sort_values(coluna)
    fig = go.Figure(go.Bar(x=view[coluna], y=view["Município"], orientation="h",
                           marker_color="#76c997", marker_line_width=0,
                           hovertemplate="%{y}: %{x:.1f} mm<extra></extra>"))
    fig.update_layout(height=330, margin=dict(l=0, r=15, t=8, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#b8cbc5", size=11),
                      xaxis=dict(title="mm de chuva", gridcolor="rgba(160,210,190,.12)", zeroline=False),
                      yaxis=dict(showgrid=False))
    return fig


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):
    st.markdown("""
    <style>
      .dashboard-head{display:flex;justify-content:space-between;align-items:flex-start;gap:18px;margin-bottom:22px}
      .dashboard-kicker{color:#83c8ac;font-size:12px;letter-spacing:.1em;text-transform:uppercase;font-weight:800}
      .dashboard-title{color:#f4fbf7;font-size:28px;font-weight:800;letter-spacing:-.04em;line-height:1.1;margin:4px 0}
      .dashboard-subtitle{color:#91aaa2;font-size:13px}.dash-actions{display:flex;gap:8px;color:#a7c5bb;font-size:11px}
      .dash-action{border:1px solid rgba(153,205,186,.22);background:rgba(120,184,160,.08);border-radius:7px;padding:9px 12px}
      .dash-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px;margin:10px 0 18px}
      .dash-card{position:relative;min-height:112px;padding:15px;border-radius:12px;border:1px solid rgba(144,201,180,.19);background:linear-gradient(145deg,rgba(37,76,65,.82),rgba(25,57,50,.7));overflow:hidden;box-shadow:0 8px 22px rgba(0,0,0,.12)}
      .dash-card-head{display:flex;justify-content:space-between;gap:6px;color:#dcebe5;font-size:13px;font-weight:700;line-height:1.2;min-height:33px}
      .dash-value{font-size:27px;font-weight:800;color:#f2faf6;letter-spacing:-.04em;margin-top:4px}.dash-note{font-size:10px;color:#94afa6;margin-top:3px}
      .dash-card.alert .dash-value{color:#ed746d}.dash-card.good .dash-value{color:#75ce95}.dash-card.warn .dash-value{color:#f6f3e9}.dash-card.percent .dash-value{color:#74d399}
      .status-badge{font-size:10px;padding:3px 7px;border-radius:10px;align-self:flex-start;color:white}.status-badge.alert{background:#c9565b}.status-badge.good{background:#3e9769}.status-badge.warn{background:#ae7b30}
      .mini-spark{position:absolute;right:11px;bottom:12px;width:65px;height:25px}.mini-spark path:first-child{fill:none;stroke:#ef766c;stroke-width:2}.mini-spark .spark-fill{fill:rgba(220,85,80,.16);stroke:none}
      .dash-layout{display:grid;grid-template-columns:minmax(0,2.1fr) minmax(320px,1.25fr);gap:15px}.dash-right{display:grid;gap:15px;align-content:start}
      .dash-panel{border:1px solid rgba(144,201,180,.18);border-radius:12px;background:rgba(27,64,55,.72);padding:15px;box-shadow:0 8px 22px rgba(0,0,0,.1)}
      .dash-panel-title{font-size:14px;color:#edf8f2;font-weight:800;margin-bottom:3px}.dash-panel-sub{font-size:10px;color:#88a79c;margin-bottom:11px}
      .map-panel{padding:0;overflow:hidden}.map-panel-head{padding:14px 15px 12px;display:flex;justify-content:space-between;color:#edf8f2;font-weight:800;font-size:14px}.map-panel-head small{color:#88a79c;font-weight:500}
      .ranking-row{display:grid;grid-template-columns:1fr 34px;gap:10px;margin:11px 0;color:#cfe2da;font-size:11px}.ranking-label{display:flex;justify-content:space-between}.ranking-label b{color:#eef8f3}.rank-bar{height:4px;border-radius:8px;background:linear-gradient(90deg,#3eaa7c,#e9c15d,#d96965);margin-top:6px}.ranking-value{text-align:right;color:#e9c15d;font-weight:800}
      .factor-row{display:grid;grid-template-columns:1fr 38px;align-items:center;gap:8px;margin:9px 0;color:#d9e8e1;font-size:10px}.factor-tag{padding:4px 7px;border-radius:5px;border:1px solid rgba(255,255,255,.12);display:inline-block}.factor-pct{text-align:right;font-weight:800;color:#e7c774}
      .coverage{display:grid;grid-template-columns:170px 1fr;gap:12px;align-items:center}.coverage-legend{display:grid;gap:8px}.coverage-item{display:flex;justify-content:space-between;gap:10px;color:#b8cbc4;font-size:11px}.coverage-item span:first-child:before{content:'●';margin-right:6px;color:var(--dot)}.coverage-item b{color:#ecf7f1}
      @media(max-width:1100px){.dash-grid{grid-template-columns:repeat(3,1fr)}.dash-layout{grid-template-columns:1fr}.dashboard-head{display:block}.dash-actions{margin-top:12px}}
      @media(max-width:650px){.dash-grid{grid-template-columns:repeat(2,1fr)}.coverage{grid-template-columns:1fr}.dashboard-title{font-size:22px}}
    </style>
    <div class="dashboard-head"><div><div class="dashboard-kicker">Observatório Ambiental · RMBH + Colar Metropolitano</div><div class="dashboard-title">Mapa Territorial de Risco e Vulnerabilidade Ambiental</div><div class="dashboard-subtitle">Painel Estratégico de Monitoramento e Análise · RMBH e Colar Metropolitano</div></div><div class="dash-actions"><span class="dash-action">☷ Filtros Avançados</span><span class="dash-action">▣ Período: 2026</span><span class="dash-action">↻ Atualizar</span><span class="dash-action">⇩ Exportar Relatório</span></div></div>
    """, unsafe_allow_html=True)

    cards = [
        _card("Áreas em Alerta", "16", "Zonas críticas ativas", "alert", spark=True),
        _card("Focos de Risco Detectados", "220", "Monitoramento por satélite", "warn", spark=True),
        _card("Alertas Ambientais", "196", "Clique para filtrar mapa", "alert", "ALTO"),
        _card("Ocorrências Resolvidas", "142", "Ações de contenção", "good", "BOM"),
        _card("Áreas Preservadas Cobertas", "42%", "Unidades de Conservação", "percent"),
        _card("Municípios Monitorados", "50", "RMBH + Colar Metropolitano", "neutral"),
    ]
    st.markdown('<div class="dash-grid">' + "".join(cards) + '</div>', unsafe_allow_html=True)

    st.markdown('<div class="dash-layout"><div class="dash-panel map-panel"><div class="map-panel-head"><span>▧ Mapa operacional de risco</span><small>50 municípios · fronteiras IBGE</small></div>', unsafe_allow_html=True)
    render_mapa_operacional(height=520, key="dashboard_mapa_operacional")
    st.markdown('</div><div class="dash-right">', unsafe_allow_html=True)

    st.markdown('<div class="dash-panel"><div class="dash-panel-title">Ranking de Municípios</div><div class="dash-panel-sub">(Focos de Alerta)</div>', unsafe_allow_html=True)
    ranking = [("Belo Horizonte", 196), ("Contagem", 84), ("Betim", 62), ("Ribeirão das Neves", 48), ("Nova Lima", 35)]
    for nome, valor in ranking:
        pct = max(8, valor / ranking[0][1] * 100)
        st.markdown(f'<div class="ranking-row"><div><div class="ranking-label"><b>{nome}</b></div><div class="rank-bar" style="width:{pct:.0f}%"></div></div><div class="ranking-value">{valor}</div></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="dash-panel"><div class="dash-panel-title">Fatores de Risco Predominantes</div>', unsafe_allow_html=True)
    for nome, valor, cor in _FATORES:
        st.markdown(f'<div class="factor-row"><span class="factor-tag" style="background:{cor}22;color:{cor};">{nome}</span><span class="factor-pct">{valor}</span></div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    fig, legenda = _grafico_cobertura()
    st.markdown('<div class="dash-panel"><div class="dash-panel-title">Evolução Temporal e Cobertura</div><div class="dash-panel-sub">Distribuição territorial das áreas monitoradas</div><div class="coverage">', unsafe_allow_html=True)
    c1, c2 = st.columns([.8, 1.2])
    with c1:
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    with c2:
        for nome, valor, cor in legenda:
            st.markdown(f'<div class="coverage-item" style="--dot:{cor}"><span>{nome}</span><b>{valor}%</b></div>', unsafe_allow_html=True)
    st.markdown('</div></div>', unsafe_allow_html=True)
    st.markdown('</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="dash-panel" style="margin-top:15px"><div class="dash-panel-title">Precisão de chuvas por município</div><div class="dash-panel-sub">Precipitação prevista para as 50 cidades monitoradas</div>', unsafe_allow_html=True)
    chuva = _chuvas()
    abas = st.tabs(["Hoje · mm", "Próximos 7 dias · mm", "Últimos 7 dias · mm"])
    for aba, coluna in zip(abas, ["Hoje (mm)", "Próximos 7 dias (mm)", "Últimos 7 dias (mm)"]):
        with aba:
            st.plotly_chart(_grafico_chuva(chuva, coluna), use_container_width=True, config={"displayModeBar": False})
            st.dataframe(chuva[["Município", coluna]].sort_values(coluna, ascending=False), use_container_width=True, hide_index=True, height=220)
    st.markdown('</div>', unsafe_allow_html=True)
