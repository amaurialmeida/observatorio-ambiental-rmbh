"""Identidade visual (CSS) do app."""
import streamlit as st


CSS = """
<style>
    :root {
        --ink: #eef8f3;
        --muted: #91aaa2;
        --line: rgba(144,201,180,.18);
        --canvas: #071f1c;
        --panel: #1b4037;
        --teal-900: #0b2925;
        --teal-800: #103d35;
        --teal-700: #217c73;
        --teal-100: #d8f3e6;
        --blue: #3d83d8;
        --green: #27a57a;
        --amber: #e5a72d;
        --red: #d95f67;
    }

    .stApp {
        background: radial-gradient(circle at 72% -10%, #123b32 0%, var(--canvas) 44%);
        color: var(--ink);
    }

    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stToolbar"] { visibility: visible; }
    [data-testid="stToolbar"] button { color: #d8f3e6 !important; opacity: .95; }
    [data-testid="stSidebarCollapseButton"] button,
    [data-testid="stSidebarCollapsedControl"] button {
        min-width: 44px; min-height: 36px; border-radius: 9px !important;
        color: #d8f3e6 !important; background: rgba(27,64,55,.9) !important;
        border: 1px solid rgba(144,201,180,.24) !important;
    }
    [data-testid="stSidebarCollapseButton"] button svg,
    [data-testid="stSidebarCollapsedControl"] button svg { display: none; }
    [data-testid="stSidebarCollapseButton"] button::after { content: "⬅️ OCULTAR PAINEL"; font-size: 11px; font-weight: 700; }
    [data-testid="stSidebarCollapsedControl"] button::after { content: "VER PAINEL ➡️"; font-size: 11px; font-weight: 700; }
    footer { visibility: hidden; }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d302b 0%, #0a2926 48%, #071f1c 100%);
        border-right: 0;
    }

    [data-testid="stSidebar"] > div:first-child { padding: 1.15rem 0.9rem 1.25rem; }
    [data-testid="stSidebar"] * { color: rgba(255,255,255,.9); }
    [data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.14); margin: 1rem 0; }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { color: rgba(225,245,240,.68); }
    [data-testid="stSidebar"] label p { color: rgba(255,255,255,.62); font-size: .66rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; }
    [data-testid="stSidebar"] [role="radiogroup"] { gap: .2rem; }
    [data-testid="stSidebar"] [role="radiogroup"] input[type="radio"] { display: none; }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        border-radius: 9px;
        padding: .5rem .65rem;
        transition: background .15s ease, color .15s ease;
        margin: 0;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(255,255,255,.09); }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
        background: rgba(151,225,211,.18);
        box-shadow: inset 3px 0 0 #a0e0d0;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label p { color: rgba(255,255,255,.9); font-size: .86rem; font-weight: 650; letter-spacing: 0; text-transform: none; }
    [data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div {
        background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.18); color: white;
    }
    [data-testid="stSidebar"] .stButton button {
        background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.22); color: white;
    }
    [data-testid="stSidebar"] .stButton button:hover { background: rgba(255,255,255,.18); border-color: rgba(255,255,255,.35); }

    [data-testid="stMainBlockContainer"] { padding: 2.1rem 2.2rem 3rem; max-width: 1540px; }
    .ormbh-brand { display:flex; align-items:center; gap:10px; margin: .1rem 0 1.25rem; }
    .ormbh-brand-mark {
        width:34px; height:34px; display:grid; place-items:center; border-radius:10px;
        background: linear-gradient(145deg,#8bd3bc,#2b8d7b); color:#103f45; font-size:18px; box-shadow:0 5px 14px rgba(0,0,0,.14);
    }
    .ormbh-brand-name { color:#fff; font-size:1.05rem; font-weight:800; letter-spacing:.08em; }
    .ormbh-brand-sub { color:rgba(255,255,255,.6); font-size:.58rem; letter-spacing:.16em; margin-top:2px; }

    .page-kicker { color: var(--teal-700); font-size: .68rem; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; margin-bottom: .45rem; }
    .ormbh-title { color: var(--ink); font-size: clamp(1.7rem, 2vw, 2.25rem); font-weight: 800; letter-spacing: -.045em; line-height: 1.08; margin: 0; }
    .ormbh-subtitle { color: var(--muted); font-size: .92rem; margin-top: .45rem; }
    .section-title { color: var(--ink); font-size: 1.45rem; font-weight: 800; letter-spacing: -.035em; }
    .block-container p, .block-container li { color: #a6bbb3; }
    .block-container h3 { color: var(--ink); font-size: 1.08rem; letter-spacing: -.02em; margin-top: 1.8rem; }
    .block-container hr { border-color: var(--line); margin: 1.15rem 0 1.4rem; }

    div[data-testid="stMetric"] {
        background: rgba(27,64,55,.82); border: 1px solid var(--line); border-radius: 14px;
        padding: 1rem 1.1rem; min-height: 112px; box-shadow: 0 5px 18px rgba(24,48,58,.045);
    }
    div[data-testid="stMetricLabel"] p { color: #b1c7bd; font-size: .73rem; font-weight: 700; }
    div[data-testid="stMetricValue"] { color: var(--ink); font-size: 1.45rem; font-weight: 800; letter-spacing: -.04em; }
    div[data-testid="stMetricDelta"] { font-size: .7rem; }

    [data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 14px; overflow: hidden; box-shadow: 0 5px 18px rgba(0,0,0,.14); }
    [data-testid="stExpander"] { background: rgba(27,64,55,.82); border: 1px solid var(--line); border-radius: 12px; }
    .ocultoadmin { background:#3a2a12; color:#ffd89a; border:1px dashed #d9a441; border-radius:8px; padding:6px 10px; font-size:12px; margin:4px 0; }
    .source-note { background: #edf7f3; border: 1px solid #cfe9df; border-left: 4px solid var(--teal-700); padding: 12px 15px; border-radius: 10px; font-size: 13px; color: #48665f; }
    .small-muted { color: var(--muted); font-size: 12px; }

    div.stButton > button, [data-testid="stDownloadButton"] button {
        background: var(--teal-700); color: white; border: 0; border-radius: 9px; font-weight: 700;
    }
    div.stButton > button:hover, [data-testid="stDownloadButton"] button:hover { background: var(--teal-900); color: white; }
    [data-baseweb="tab-list"] { gap: 1.2rem; border-bottom: 1px solid var(--line); }
    [data-baseweb="tab"] { color: var(--muted); font-weight: 700; }
    [aria-selected="true"] { color: var(--teal-700) !important; }
    [data-testid="stSegmentedControl"] { background: #eaf1f2; border-radius: 10px; padding: 3px; }
    [data-testid="stSegmentedControl"] button[aria-checked="true"] { background: white; color: var(--teal-900); box-shadow: 0 2px 7px rgba(24,48,58,.1); }
</style>
"""


def aplicar_estilo():
    st.markdown(CSS, unsafe_allow_html=True)
