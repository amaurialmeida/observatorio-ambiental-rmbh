"""Painel executivo operacional (camada demonstrativa, ainda sem base real de vistorias)."""
import pandas as pd
import streamlit as st


# ------------------------------------------------------------
# CAMADA OPERACIONAL DO PAINEL EXECUTIVO
# ------------------------------------------------------------
# Estes números são o contrato visual demonstrativo para a futura base
# operacional de vistorias. A metodologia deixa claro quando a camada
# ainda não está conectada a uma fonte oficial de ocorrências.
OPERACAO_DEMO = {
    "vistorias": 16,
    "focos": 220,
    "focos_ativos": 196,
    "focos_resolvidos": 10,
    "sla_vencidos": 0,
    "grupos_vulneraveis": 32,
    "ranking_bairros": [("Sem bairro informado", 196), ("Santa Luzia", 0), ("Colinos", 0)],
    "pncd": {"Inspecionados": 23, "Com foco": 13, "Pendentes": 17},
    "depositos": {"A1": (16, 7), "A2": (4, 3), "B": (2, 1), "C": (1, 0)},
    "fatores": [("Risco alimentar", 8), ("Depósito químico", 6), ("Lixo acumulado", 6),
                ("Criador de animais", 5), ("Resíduos orgânicos", 4),
                ("Animais com sinais de LV", 4), ("Risco de moradia", 2),
                ("Caixa d'água destampada", 2)],
}


def exibir_painel_operacional():
    """Exibe a camada executiva inspirada no Layout1, sem substituir o atlas original."""
    st.markdown("""
    <style>
    .exec-card { background:#fff; border:1px solid #e4ebed; border-radius:13px; padding:16px; min-height:112px; box-shadow:0 2px 8px rgba(28,58,68,.035); }
    .exec-label { color:#7a8a90; font-size:12px; line-height:1.3; margin-bottom:10px; }
    .exec-value { color:#15242a; font-size:29px; font-weight:800; letter-spacing:-1px; }
    .exec-note { color:#4c9a79; font-size:11px; margin-top:6px; }
    .exec-alert { background:#fffafa; border-color:#f2c9c1; }.exec-alert .exec-value { color:#bd3c42; }
    .exec-blue { border-top:3px solid #4b8fd7; }.exec-green { border-top:3px solid #2e9c79; }
    .exec-red { border-top:3px solid #e56869; }.exec-gold { border-top:3px solid #ddb043; }
    .exec-box { background:#fff; border:1px solid #e4ebed; border-radius:13px; padding:16px; }
    .exec-title { font-size:15px; font-weight:750; color:#193239; }
    .exec-muted { color:#849399; font-size:12px; }
    .exec-rank { display:flex; align-items:center; gap:9px; border-bottom:1px solid #eef2f2; padding:10px 0; font-size:13px; }
    .exec-rank:last-child { border-bottom:0; }.exec-rank-num { width:23px; height:23px; border-radius:50%; background:#eef3f3; display:flex; align-items:center; justify-content:center; font-weight:700; font-size:11px; }.exec-rank-num.top { background:#f2c332; color:#5e4a00; }.exec-rank-name { flex:1; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }.exec-count { color:#87969a; }.exec-count.hot { color:#c04b4e; background:#fff0ee; padding:4px 7px; border-radius:7px; font-weight:700; }
    .exec-pill { display:inline-block; color:#a66b26; background:#fff6e7; border:1px solid #f1dfbd; border-radius:8px; padding:7px 9px; margin:4px 4px 0 0; font-size:12px; }
    </style>
    """, unsafe_allow_html=True)

    cards = [
        ("Vistorias realizadas", OPERACAO_DEMO["vistorias"], "período selecionado", "exec-blue", False),
        ("Focos registrados", OPERACAO_DEMO["focos"], "total no período", "exec-blue", False),
        ("Focos ativos", OPERACAO_DEMO["focos_ativos"], "clique para filtrar mapa", "exec-red", True),
        ("Focos resolvidos", OPERACAO_DEMO["focos_resolvidos"], "clique para filtrar mapa", "exec-green", False),
        ("SLA vencidos", OPERACAO_DEMO["sla_vencidos"], "dentro do prazo", "exec-gold", False),
        ("Grupos vulneráveis", OPERACAO_DEMO["grupos_vulneraveis"], "clique para filtrar mapa", "exec-gold", False),
    ]
    cols = st.columns(6, gap="small")
    for col, (label, value, note, tone, alert) in zip(cols, cards):
        with col:
            cls = f"exec-card {tone}" + (" exec-alert" if alert else "")
            st.markdown(f"<div class='{cls}'><div class='exec-label'>{label}</div><div class='exec-value'>{value}</div><div class='exec-note'>{note}</div></div>", unsafe_allow_html=True)

    mapa, lateral = st.columns([2.2, 1], gap="medium")
    with mapa:
        st.markdown("<div class='exec-box'><div class='exec-title'>◈ Mapa operacional de risco <span class='exec-muted' style='float:right'>216 pontos · camada demonstrativa</span></div>", unsafe_allow_html=True)
        # Mantém o mapa real do projeto logo abaixo; esta área é o resumo operacional.
        st.markdown("<div style='height:115px;margin-top:12px;border-radius:9px;background:linear-gradient(135deg,#e9f1e8,#c6dec9);position:relative;overflow:hidden;background-image:repeating-linear-gradient(35deg,transparent 0 48px,rgba(54,102,73,.10) 49px 50px)'><div style='padding:12px;background:rgba(255,255,255,.9);display:inline-block;border-radius:8px;font-weight:700;font-size:12px'>Risco territorial agregado<br><span style='color:#4d9d6b'>● Baixo</span>　<span style='color:#ef9b50'>● Alto</span>　<span style='color:#df5d55'>● Crítico</span></div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    with lateral:
        st.markdown("<div class='exec-box'><div class='exec-title'>Ranking de bairros <span class='exec-muted' style='float:right'>focos ativos</span></div>", unsafe_allow_html=True)
        for i, (bairro, total) in enumerate(OPERACAO_DEMO["ranking_bairros"], 1):
            hot = " hot" if i == 1 else ""
            top = " top" if i == 1 else ""
            st.markdown(f"<div class='exec-rank'><span class='exec-rank-num{top}'>{i}</span><span class='exec-rank-name'>{bairro}</span><span class='exec-count{hot}'>{total}</span></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    c1, c2 = st.columns([1.15, 1], gap="medium")
    with c1:
        st.markdown("<div class='exec-box'><div class='exec-title'>Depósitos PNCD por tipo</div><div class='exec-muted'>Inspecionados e identificados com foco</div>", unsafe_allow_html=True)
        deposito = pd.DataFrame([{"Tipo": tipo, "Inspecionados": vals[0], "Com foco": vals[1]} for tipo, vals in OPERACAO_DEMO["depositos"].items()])
        deposito = deposito.set_index("Tipo")
        st.bar_chart(deposito, color=["#4a86d7", "#db5a5f"], height=180)
        st.markdown("</div>", unsafe_allow_html=True)
    with c2:
        st.markdown("<div class='exec-box'><div class='exec-title'>Fatores de risco predominantes</div><div class='exec-muted'>Ocorrências classificadas no período</div><div style='margin-top:9px'>", unsafe_allow_html=True)
        st.markdown("".join(f"<span class='exec-pill'><b>{nome}</b> · {total}</span>" for nome, total in OPERACAO_DEMO["fatores"]), unsafe_allow_html=True)
        st.markdown("</div></div>", unsafe_allow_html=True)

    st.caption("Camada operacional demonstrativa pronta para integração com uma base real de vistorias, focos e PNCD. Os módulos territoriais oficiais do projeto original permanecem abaixo e nas demais abas.")
