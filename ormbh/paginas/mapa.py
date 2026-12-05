"""Página: Mapa Hexagonal."""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from ..config import LENTES, MUNICIPIOS_TODOS, VISTAS_MAPA
from ..fichas import contar_fichas, exibir_perfil_municipal
from ..hexmap import construir_hexagonos, exibir_mapa_hexagonal


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):
    st.markdown('<div class="section-title">Atlas de Inteligência Territorial · RMBH</div>', unsafe_allow_html=True)
    st.write("50 hexágonos de terra inspirados no Terra Brasilis, um para cada cidade da RMBH + Colar. "
             "Use o zoom, troque a lente e clique em uma célula para abrir o perfil municipal.")

    try:
        hexes = construir_hexagonos(dados_ibge)
        opcoes_municipios = sorted(MUNICIPIOS_TODOS.values())
        st.session_state.setdefault(
            "municipio_perfil_hex",
            municipio_selecionado if municipio_selecionado in opcoes_municipios else "Belo Horizonte")

        c_mapa, c_perfil = st.columns([2.25, 1], gap="medium")
        with c_mapa:
            try:
                lente = st.pills("Lente temática", list(LENTES), default="População", key="lente_hex")
            except Exception:
                lente = st.radio("Lente temática", list(LENTES), horizontal=True, key="lente_hex_radio")
            lente = lente or "População"
            try:
                vista = st.segmented_control("Enquadramento", list(VISTAS_MAPA), default="Minas Gerais", key="vista_hex")
            except Exception:
                vista = st.radio("Enquadramento", list(VISTAS_MAPA), horizontal=True, key="vista_hex_radio")
            vista = vista or "Minas Gerais"
            mostrar_nomes = st.toggle("Mostrar nomes dos municípios", value=True, key="nomes_hex") if vista == "Grande BH" else False
            st.markdown("<div class='map-legend'>▰ Menor valor　▰ Médio　▰ Maior valor　|　Âmbar: município em foco　|　Clique em um hexágono para abrir o perfil</div>", unsafe_allow_html=True)

            clicado = exibir_mapa_hexagonal(hexes, lente, vista, st.session_state["municipio_perfil_hex"], mostrar_nomes)
            if clicado and clicado != st.session_state.get("_ultimo_clique_hex"):
                st.session_state["_ultimo_clique_hex"] = clicado
                if clicado in opcoes_municipios and clicado != st.session_state["municipio_perfil_hex"]:
                    st.session_state["municipio_perfil_hex"] = clicado
                    st.rerun()

            fichas = contar_fichas()
            c1, c2 = st.columns(2)
            c1.metric("Células hexagonais", len(hexes), "25 km entre faces")
            c2.metric("Fichas municipais", f"{fichas['completo']} de 50",
                      f"{fichas['parcial']} parciais · {fichas['aguardando']} aguardando")
            coluna_lente = LENTES[lente][0]
            st.markdown("#### Dados por município")
            colunas_tab = ["hex_id", "municipio", "populacao_2022", "pib_total_mil_reais", "pib_per_capita",
                           "vab_industria_mil_reais", "vab_servicos_mil_reais", "vab_agropecuaria_mil_reais",
                           "vab_administracao_mil_reais"]
            tabela_hex = hexes[colunas_tab].sort_values(coluna_lente, ascending=False, na_position="last")
            st.dataframe(tabela_hex, use_container_width=True, hide_index=True)
            csv_hex = tabela_hex.to_csv(index=False).encode("utf-8-sig")
            st.download_button("⬇️ Exportar indicadores por município", data=csv_hex,
                               file_name="ormbh_hexagonos_municipios.csv", mime="text/csv")
        with c_perfil:
            nome_perfil = st.selectbox("Município em foco", opcoes_municipios, key="municipio_perfil_hex")
            exibir_perfil_municipal(nome_perfil, dados_ibge)
    except Exception as erro:
        st.error("Não foi possível construir o Atlas Hexagonal.")
        st.exception(erro)

    st.markdown("<div class='source-note'><b>Metodologia:</b> o atlas usa Albers equivalente e 25 km entre faces opostas. Cada uma das 50 malhas oficiais do IBGE recebe exatamente um hexágono próprio, posicionado no ponto representativo do município; assim nenhuma cidade é repetida ou ocultada. A cor e a altura mostram a posição relativa na lente selecionada.</div>", unsafe_allow_html=True)
