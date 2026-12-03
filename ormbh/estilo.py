"""Identidade visual (CSS) do app."""
import streamlit as st

CSS = """
<style>
    .stApp {
        background: #ffffff;
        color: #26372e;
    }

    [data-testid="stSidebar"] {
        background: #174d35;
    }

    [data-testid="stSidebar"] * {
        color: #ffffff;
    }

    [data-testid="stSidebar"] input {
        color: #26372e !important;
    }

    .ormbh-title {
        font-size: 34px;
        font-weight: 850;
        color: #174d35;
        letter-spacing: -1px;
        margin-bottom: 0;
    }

    .ormbh-subtitle {
        color: #718078;
        font-size: 12px;
        letter-spacing: 1.4px;
        font-weight: 650;
    }

    .section-title {
        font-size: 22px;
        color: #174d35;
        font-weight: 750;
    }

    .source-note {
        background: #f1f7f3;
        border-left: 4px solid #2b8051;
        padding: 12px 15px;
        border-radius: 6px;
        font-size: 13px;
        color: #405347;
    }

    .small-muted {
        color: #77857d;
        font-size: 12px;
    }

    div[data-testid="stMetric"] {
        background: #f4f8f5;
        padding: 14px;
        border-radius: 10px;
        border: 1px solid #e2ebe5;
    }

    div.stButton > button {
        background: #237447;
        color: white;
        border: 0;
        border-radius: 8px;
    }

    div.stButton > button:hover {
        background: #174d35;
        color: white;
    }

    .profile-kicker { color:#b29b53; font-size:10px; letter-spacing:1.6px; font-weight:800; }
    .profile-name { color:#173b31; font-family:Georgia,serif; font-size:30px; line-height:1.1; margin:4px 0 12px; }
    div[data-testid="stMetric"] { background:#f5f3e8; border:1px solid #e8e1c7; }
    .map-legend { background:#f5f0d8; border:1px solid #e4d9aa; padding:10px 12px; border-radius:8px; color:#34483a; font-size:12px; }
    div[data-testid="stMetricValue"] { font-size: 1.35rem; }
    div[data-testid="stMetricValue"] > div { white-space: normal; overflow: visible; text-overflow: clip; }
    footer { visibility: hidden; }
</style>
"""


def aplicar_estilo():
    st.markdown(CSS, unsafe_allow_html=True)
