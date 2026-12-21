"""Página: Panorama Metropolitano."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ..config import MUNICIPIOS_TODOS
from ..fichas import carregar_ficha
from .. import mapa_operacional, saude, visibilidade
from ..alertas import avisos_cache, por_municipio, resumo
from ..risco import aviso_limiares, ar_cache, chave_firms, chuva_cache, com_reserva, dengue_cache, focos_cache
from .risco import _tabela


def _card(title, value, note, tone, badge=None, spark=False):
    sparkline = """<svg class="mini-spark" viewBox="0 0 100 32" preserveAspectRatio="none"><path d="M0 25 L13 22 L26 26 L39 16 L52 20 L65 12 L77 17 L88 7 L100 11"/><path class="spark-fill" d="M0 25 L13 22 L26 26 L39 16 L52 20 L65 12 L77 17 L88 7 L100 11 L100 32 L0 32 Z"/></svg>""" if spark else ""
    badge_html = f'<span class="status-badge {tone}">{badge}</span>' if badge else ""
    return f"""
    <div class="dash-card {tone}">
      <div class="dash-card-head"><span>{title}</span>{badge_html}</div>
      <div class="dash-value">{value}</div>
      <div class="dash-note">{note}</div>{sparkline}
    </div>"""


_CORES_COBERTURA = {"Floresta": "#65c688", "Cerrado e campos": "#9ccf6b", "Pasto": "#d4aa55", "Lavoura": "#d88d55",
                    "Silvicultura": "#4f9a7a", "Cidade": "#88999b", "Água": "#4a9ec1"}


def _cobertura_media():
    """Cobertura do solo (MapBiomas, das fichas) média dos municípios, ponderada pela área. {classe: %} ou None."""
    soma, peso_total, n = {}, 0.0, 0
    for nome in MUNICIPIOS_TODOS.values():
        f = carregar_ficha(nome) or {}
        cob = f.get("cobertura")
        if not cob:
            continue
        peso = float(f.get("area_km2") or 1)
        peso_total += peso
        n += 1
        for classe, pct in cob.items():
            soma[classe] = soma.get(classe, 0.0) + float(pct) * peso
    if not n or not peso_total:
        return None, 0
    tot = sum(soma.values())
    return {c: round(v / tot * 100, 1) for c, v in soma.items()}, n


def _grafico_cobertura(valores):
    labels = list(valores)
    values = [valores[k] for k in labels]
    colors = [_CORES_COBERTURA.get(k, "#b9c9c4") for k in labels]
    fig = go.Figure(go.Pie(labels=labels, values=values, hole=.66, sort=False, direction="clockwise",
                           marker=dict(colors=colors, line=dict(color="#17352f", width=4)),
                           textinfo="none", hovertemplate="%{label}: %{value}%<extra></extra>"))
    fig.update_layout(showlegend=False, margin=dict(l=0, r=0, t=0, b=0), height=175,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig, list(zip(labels, values, colors))


def _grafico_chuva(df, coluna):
    """Barras com o nome do município e o valor escritos sempre (branco, negrito) sobre o início de cada barra; sem precisar passar o mouse."""
    view = df.dropna(subset=[coluna]).sort_values(coluna, ascending=False).head(10).sort_values(coluna)
    maximo = float(view[coluna].max()) if len(view) else 1.0
    fig = go.Figure(go.Bar(x=view[coluna], y=view["Município"], orientation="h",
                           marker_color="#2f8f63", marker_line_width=0,
                           hovertemplate="%{y}: %{x:.1f} mm<extra></extra>"))
    for nome, valor in zip(view["Município"], view[coluna]):
        fig.add_annotation(x=0, y=nome, xref="x", yref="y", xanchor="left", yanchor="middle", showarrow=False, xshift=8,
                           text=f"<b>{nome} · {valor:.1f} mm</b>".replace(".", ","), font=dict(color="#ffffff", size=14))
    fig.update_layout(height=380, margin=dict(l=0, r=15, t=8, b=45), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#ffffff", size=13), bargap=0.22,
                      xaxis=dict(title=dict(text="<b>mm de chuva</b>", font=dict(color="#ffffff", size=13)), tickfont=dict(color="#ffffff", size=12),
                                 gridcolor="rgba(160,210,190,.18)", zeroline=False, range=[0, maximo * 1.05 if maximo else 1]),
                      yaxis=dict(showgrid=False, showticklabels=False))
    return fig


def _num(v, dec=0):
    return "—" if v is None else f"{v:,.{dec}f}".replace(",", ".")


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):
    hora = "Atualizado " + saude.hora_br(saude.agora()) + " (Brasília)"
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
      [data-testid="stVerticalBlockBorderWrapper"]{border:1px solid rgba(144,201,180,.18)!important;border-radius:12px!important;background:rgba(27,64,55,.72)!important;box-shadow:0 8px 22px rgba(0,0,0,.1)}
      @media(max-width:1100px){.dash-grid{grid-template-columns:repeat(3,1fr)}.dash-layout{grid-template-columns:1fr}.dashboard-head{display:block}.dash-actions{margin-top:12px}}
      @media(max-width:650px){.dash-grid{grid-template-columns:repeat(2,1fr)}.coverage{grid-template-columns:1fr}.dashboard-title{font-size:22px}}
    </style>
    <div class="dashboard-head"><div><div class="dashboard-kicker">Observatório Ambiental · RMBH + Colar Metropolitano</div><div class="dashboard-title">Mapa Territorial de Risco e Vulnerabilidade Ambiental</div><div class="dashboard-subtitle">Painel Estratégico de Monitoramento e Análise · RMBH e Colar Metropolitano</div></div><div class="dash-actions"><span class="dash-action" id="ormbh-hora">__HORA__</span></div></div>
    """.replace("__HORA__", hora), unsafe_allow_html=True)

    chuva, q_chuva, _ = com_reserva("chuva", chuva_cache)
    dengue, q_den, _ = com_reserva("dengue", dengue_cache)
    ar, q_ar, _ = com_reserva("ar", ar_cache)
    chave = chave_firms()
    focos = com_reserva("focos", lambda: focos_cache(chave))[0] if chave else None
    nomes = sorted(MUNICIPIOS_TODOS.values())
    tab = _tabela(chuva, dengue, nomes)

    em_alerta = int((tab["_prio"] >= 2).sum()) if (chuva or dengue) else None
    if chuva:
        cidade_chuva, c_top = max(chuva.items(), key=lambda kv: kv[1]["max_dia_mm"])
    casos = None
    if dengue:
        from ..risco import ultima_semana
        sem = [ultima_semana(s) for s in dengue.values()]
        casos = sum(x["casos"] for x in sem if x and x["casos"] is not None)
    pior_ar = max(ar.items(), key=lambda kv: kv[1]["aqi"]) if ar else None
    total_focos = sum(v["n"] for v in focos.values()) if focos else None

    cards = [
        _card("Municípios em alerta", _num(em_alerta), "Chuva ou dengue em nível Alto/Crítico",
              "alert" if em_alerta else "good"),
        _card("Focos de calor · 48 h", _num(total_focos),
              "NASA FIRMS (VIIRS)" if focos is not None else ("Chave FIRMS não configurada" if not chave else "Fonte indisponível"),
              "warn"),
        _card("Chuva máx. prevista", f"{c_top['max_dia_mm']:.0f} mm" if chuva else "—",
              f"1 dia · {cidade_chuva}" if chuva else "Fonte indisponível", "alert" if chuva and c_top["max_dia_mm"] >= 50 else "warn"),
        _card("Dengue · última semana", _num(casos), "Casos notificados · InfoDengue" if dengue else "Fonte indisponível", "warn"),
        _card("Pior qualidade do ar", f"AQI {pior_ar[1]['aqi']:.0f}" if pior_ar else "—",
              f"{pior_ar[0]} · modelo CAMS" if pior_ar else "Fonte indisponível", "percent"),
        _card("Municípios monitorados", "50", "34 RMBH + 16 Colar Metropolitano", "neutral"),
    ]
    st.markdown('<div class="dash-grid">' + "".join(cards) + '</div>', unsafe_allow_html=True)
    avisos = com_reserva("avisos_inmet", avisos_cache)[0]
    if avisos is not None:
        r_av = resumo(por_municipio(avisos))
        st.caption(f"🔔 Avisos do INMET agora: {r_av['municipios_com_aviso']} de 50 cidades com aviso "
                   f"({r_av['por_grau'][3]} em Grande Perigo, {r_av['por_grau'][2]} em Perigo). Detalhes em Alertas Oficiais.")
    else:
        st.caption("🔔 Avisos do INMET indisponíveis agora. Isso não significa ausência de avisos.")

    camada_nova = st.session_state.pop("_mapa_aviso", None)
    if camada_nova:
        rot = {"Chuva": "Chuva (mm)", "Dengue": "Dengue", "Ar": "Qualidade do ar", "Queimadas": "Queimadas"}.get(camada_nova, camada_nova)
        st.toast(f"Mapa trocado para {rot}. Ele fica acima ou ao lado desta lista.")

    esq, dir_ = st.columns([2.1, 1.25], gap="medium")
    with esq:
        with st.container(border=True):
            st.markdown('<div class="dash-panel-title">▧ Mapa operacional de risco</div>'
                        '<div class="dash-panel-sub">50 municípios · fronteiras IBGE · escolha a base e a camada de dados</div>',
                        unsafe_allow_html=True)
            if visibilidade.visivel("bloco:painel_geral/mapa_operacional", "o mapa operacional"):
                mapa_operacional.render(chuva, dengue, ar, focos, bool(chave))
    with dir_:
        with st.container(border=True):
            linhas = ""
            top = tab.dropna(subset=["Máx. diário previsto (mm)"]).sort_values("Máx. diário previsto (mm)", ascending=False).head(5)
            if top.empty:
                linhas = '<div class="dash-panel-sub">Sem dados de chuva agora. Nenhum valor foi estimado.</div>'
            else:
                maior = float(top["Máx. diário previsto (mm)"].iloc[0]) or 1.0
                linhas = None
            st.markdown('<div class="dash-panel-title">Ranking de Municípios</div>'
                        '<div class="dash-panel-sub">Maior chuva diária prevista (mm) nos próximos 7 dias · toque em uma cidade para vê-la no mapa de chuva</div>'
                        + (linhas or ""), unsafe_allow_html=True)
            if linhas is None:
                for _, r in top.iterrows():
                    v = float(r["Máx. diário previsto (mm)"])
                    nome = r["Município"]
                    st.button(f"{nome}  ·  {v:.0f} mm", key=f"rank_{nome}", width="stretch", on_click=mapa_operacional.abrir_camada, args=("Chuva", nome))
                    st.markdown(f'<div class="rank-bar" style="width:{max(8, v / maior * 100):.0f}%;margin:-6px 0 8px 2px"></div>', unsafe_allow_html=True)

        with st.container(border=True):
            fatores = [
                ("Chuva forte (≥ 50 mm/dia)", sum(1 for v in (chuva or {}).values() if v["max_dia_mm"] >= 50) if chuva else None, "#5c91a8"),
                ("Dengue em alerta (nível 3 ou 4)", int((tab["Nível dengue"].isin(["Alto", "Crítico"])).sum()) if dengue else None, "#d4aa55"),
                ("Ar ruim (AQI > 100)", sum(1 for v in (ar or {}).values() if v["aqi"] > 100) if ar else None, "#a87954"),
                ("Focos de calor detectados", sum(1 for v in (focos or {}).values() if v["n"] > 0) if focos is not None else None, "#d88d55"),
            ]
            st.markdown('<div class="dash-panel-title">Alertas ativos por fator</div>'
                        '<div class="dash-panel-sub">Número de municípios em cada situação, agora · toque para abrir o mapa correspondente</div>',
                        unsafe_allow_html=True)
            camada_do_fator = {"Chuva forte": "Chuva", "Dengue em alerta": "Dengue", "Ar ruim": "Ar", "Focos de calor": "Queimadas"}
            for nome, valor, cor in fatores:
                camada = next(c for k, c in camada_do_fator.items() if nome.startswith(k))
                st.button(f"{nome}:  {_num(valor)}", key=f"fator_{camada}", width="stretch", on_click=mapa_operacional.abrir_camada, args=(camada, None))

        with st.container(border=True):
            cobertura, n_fichas = _cobertura_media()
            st.markdown('<div class="dash-panel-title">Cobertura do solo</div>'
                        '<div class="dash-panel-sub">MapBiomas 2025 · média ponderada pela área das fichas (transcritas, em verificação)</div>',
                        unsafe_allow_html=True)
            if cobertura:
                fig, legenda = _grafico_cobertura(cobertura)
                c1, c2 = st.columns([.8, 1.2])
                with c1:
                    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
                with c2:
                    st.markdown("".join(f'<div class="coverage-item" style="--dot:{cor}"><span>{nome}</span><b>{valor}%</b></div>'
                                        for nome, valor, cor in legenda), unsafe_allow_html=True)
                    st.caption(f"{n_fichas} de 50 fichas com cobertura preenchida.")
            else:
                st.caption("Ainda não há fichas com cobertura do solo preenchida.")

    with st.container(border=True):
        st.markdown('<div class="dash-panel-title">Chuva por município</div>'
                    '<div class="dash-panel-sub">Open-Meteo (modelo): 7 dias passados e 7 dias de previsão, 50 cidades</div>',
                    unsafe_allow_html=True)
        if chuva is None:
            st.warning("Previsão de chuva indisponível agora (Open-Meteo não respondeu). Nenhum valor foi estimado.")
        else:
            colunas = {"Máx. diário previsto (mm)": "Máx. diária prevista · mm", "Previsão 7 dias (mm)": "Próximos 7 dias · mm",
                       "Chuva 7 dias passados (mm)": "Últimos 7 dias · mm"}
            abas = st.tabs(list(colunas.values()))
            for aba, (coluna, rotulo) in zip(abas, colunas.items()):
                with aba:
                    st.plotly_chart(_grafico_chuva(tab, coluna), width="stretch", config={"displayModeBar": False}, theme=None)
                    st.dataframe(tab[["Município", coluna]].sort_values(coluna, ascending=False), width="stretch", hide_index=True, height=220)
    aviso_limiares(curto=True)
    st.caption("Indicativo para apoio à decisão. O alerta oficial é o do INMET, do Cemaden e da Defesa Civil.")
