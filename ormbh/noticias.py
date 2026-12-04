"""Carregamento do cache local de notícias RMBH + Colar."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
NEWS_PATH = ROOT / "data" / "noticias_rmbh.json"


@st.cache_data(ttl=900, show_spinner=False)
def carregar_noticias():
    """Lê o JSON atualizado pelo fetch_news.py; tenta uma coleta quando está vazio."""
    try:
        payload = json.loads(NEWS_PATH.read_text(encoding="utf-8"))
    except Exception:
        payload = {"updated": None, "items": []}
    if not payload.get("items"):
        try:
            from scripts import fetch_news
            fetch_news.main(NEWS_PATH)
            payload = json.loads(NEWS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return payload.get("items", []), payload.get("updated")


def idade_atualizacao(value):
    if not value:
        return "sem atualização registrada"
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        mins = max(0, int((datetime.now(timezone.utc) - dt).total_seconds() / 60))
        if mins < 60:
            return f"há {mins} min"
        return f"há {mins // 60} h"
    except Exception:
        return value
