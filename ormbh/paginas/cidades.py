"""Mapa de bolhas dos 50 municípios com seleção e painel lateral."""
import pydeck as pdk
import streamlit as st

from ..config import MUNICIPIOS_TODOS
from ..fichas import exibir_perfil_municipal
from ..metropolitano import municipios_frame


def render(dados_ibge, *args):
    st.markdown('<div class="section-title">Mapa interativo das cidades</div>', unsafe_allow_html=True)
    st.write("Clique em uma bolha para abrir o painel lateral. O destaque em verde representa a RMBH e o âmbar representa o Colar Metropolitano.")
    df = municipios_frame()
    df["cor"] = df["recorte"].map({"RMBH": [35, 128, 81, 220], "Colar": [214, 158, 46, 220]})
    df["tooltip"] = df.apply(lambda r: f"{r.municipio} · {r.recorte}", axis=1)
    deck = pdk.Deck(layers=[pdk.Layer("ScatterplotLayer", data=df, get_position="[lon, lat]", get_radius=7500, get_fill_color="cor", get_line_color=[255,255,255,220], line_width_min_pixels=1, pickable=True, auto_highlight=True)], initial_view_state=pdk.ViewState(latitude=-19.92, longitude=-44.05, zoom=8.2), map_style="https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json", tooltip={"text": "{tooltip}"})
    st.session_state.setdefault("cidade_foco", "Belo Horizonte")
    try:
        event = st.pydeck_chart(deck, height=600, on_select="rerun", selection_mode="single-object", key="mapa_cidades_50")
        objs = (event.selection.objects or {}).get("default", []) if event else []
        if objs and objs[0].get("municipio") in MUNICIPIOS_TODOS.values():
            st.session_state["cidade_foco"] = objs[0]["municipio"]
    except Exception:
        st.pydeck_chart(deck, height=600)
    st.divider()
    col_map, col_side = st.columns([2.2, 1], gap="medium")
    with col_map:
        st.caption("Verde: Região Metropolitana · Âmbar: Colar Metropolitano")
        st.dataframe(df[["municipio", "recorte"]].rename(columns={"municipio":"Município", "recorte":"Recorte"}), use_container_width=True, hide_index=True)
    with col_side:
        nome = st.selectbox("Município em foco", sorted(MUNICIPIOS_TODOS.values()), index=sorted(MUNICIPIOS_TODOS.values()).index(st.session_state["cidade_foco"]), key="cidade_foco_select")
        st.session_state["cidade_foco"] = nome
        if nome in MUNICIPIOS_TODOS.values() and nome in df["municipio"].values:
            if nome in dados_ibge["municipio"].values:
                exibir_perfil_municipal(nome, dados_ibge)
            else:
                row = df[df["municipio"] == nome].iloc[0]
                st.markdown(f"<div class='profile-kicker'>★ MUNICÍPIO · {row['recorte']}</div><div class='profile-name'>{nome}</div>", unsafe_allow_html=True)
                st.info("Ficha detalhada em preparação. Nenhum indicador foi estimado.")
                st.write(f"Coordenada de visualização: **{row['lat']:.4f}, {row['lon']:.4f}**")
