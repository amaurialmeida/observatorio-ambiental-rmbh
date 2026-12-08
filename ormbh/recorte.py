"""Filtro RMBH (34 municípios) × Colar Metropolitano (16), usado em várias páginas."""
import streamlit as st

from .config import COLAR_MUNICIPIOS, MUNICIPIOS, MUNICIPIOS_TODOS

ROTULOS = {
    "Todos": f"Todos ({len(MUNICIPIOS_TODOS)})",
    "RMBH": f"RMBH ({len(MUNICIPIOS)})",
    "Colar": f"Colar ({len(COLAR_MUNICIPIOS)})",
}
_INVERSO = {v: k for k, v in ROTULOS.items()}


def recorte_de(nome):
    """'RMBH' ou 'Colar' para um município."""
    return "RMBH" if nome in MUNICIPIOS.values() else "Colar"


def nomes_do_recorte(recorte):
    """Nomes (ordenados) dos municípios do recorte: 'Todos', 'RMBH' ou 'Colar'."""
    fonte = {"RMBH": MUNICIPIOS, "Colar": COLAR_MUNICIPIOS}.get(recorte, MUNICIPIOS_TODOS)
    return sorted(fonte.values())


def seletor_recorte(chave, rotulo="Recorte territorial"):
    """Mostra o filtro e devolve 'Todos', 'RMBH' ou 'Colar'."""
    opcoes = list(ROTULOS.values())
    escolha = None
    try:
        escolha = st.segmented_control(rotulo, opcoes, default=opcoes[0], key=f"{chave}_seg")
    except Exception:
        escolha = st.radio(rotulo, opcoes, horizontal=True, key=f"{chave}_radio")
    return _INVERSO.get(escolha, "Todos")
