"""Página: Mapa Hexagonal."""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from .. import saude
from ..config import LENTES, VISTAS_MAPA
from ..fichas import contar_fichas, diagnostico_fichas, exibir_perfil_municipal
from ..hexmap import construir_hexagonos, exibir_mapa_hexagonal
from ..recorte import nomes_do_recorte, recorte_de, seletor_recorte
from ..tabela_bonita import renomear, tabela_html
from ..risco import LENTES_RISCO, NIVEIS, acrescentar_risco, aviso_limiares, legenda_niveis_html


ICONE_LENTE = {
    "População": "groups", "PIB": "payments", "PIB por habitante": "account_balance_wallet", "Indústria": "factory",
    "Serviços": "storefront", "Agropecuária": "agriculture", "Administração pública": "account_balance",
    "Dengue · nível de alerta": "pest_control", "Chuva · máx. diário previsto": "rainy", "Ar · AQI (modelo)": "air",
    "Fogo · focos em 48 h": "local_fire_department",
}


def _rotulo_lente(nome):
    return f":material/{ICONE_LENTE[nome]}: {nome}" if nome in ICONE_LENTE else nome


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):
    # As lentes passam para a linha de baixo quando faltam pixels, em vez de ficarem cortadas com degradê (mesmo jeito do Painel Geral).
    st.markdown("<style>[data-testid='stButtonGroup'],[data-testid='stButtonGroup'] > div{display:flex !important;flex-wrap:wrap !important;"
                "overflow:visible !important;-webkit-mask-image:none !important;mask-image:none !important;height:auto !important;"
                "max-width:100% !important;gap:.35rem !important}[data-testid='stButtonGroup'] *{overflow:visible}</style>", unsafe_allow_html=True)
    st.markdown('<div class="section-title">Atlas de Inteligência Territorial · RMBH</div>', unsafe_allow_html=True)
    st.write("50 hexágonos de terra inspirados no Terra Brasilis, um para cada cidade: 34 da RMBH e 16 do Colar. "
             "Filtre o recorte, troque a lente e clique em uma célula para abrir o perfil municipal.")

    try:
        hexes = construir_hexagonos(dados_ibge)
        filtro = seletor_recorte("recorte_hex")
        opcoes_municipios = nomes_do_recorte(filtro)
        hexes = hexes[hexes["municipio"].isin(opcoes_municipios)].reset_index(drop=True)
        hexes.insert(2, "recorte", hexes["municipio"].map(recorte_de))
        padrao = municipio_selecionado if municipio_selecionado in opcoes_municipios else (
            "Belo Horizonte" if "Belo Horizonte" in opcoes_municipios else opcoes_municipios[0])
        if st.session_state.get("municipio_perfil_hex") not in opcoes_municipios:
            st.session_state["municipio_perfil_hex"] = padrao
        problemas = diagnostico_fichas()
        if problemas:
            st.warning("Fichas que não puderam ser lidas: " + "; ".join(f"{n} ({m})" for n, m in problemas))

        busca = st.container()  # barra de busca no topo; preenchida depois do clique no mapa (o clique também troca o município)
        todas_lentes = list(LENTES) + list(LENTES_RISCO)
        c_mapa, c_perfil = st.columns([2.25, 1], gap="medium")
        with c_mapa:
            try:
                lente = st.pills("Lente temática", todas_lentes, default="População", key="lente_hex", format_func=_rotulo_lente)
            except Exception:
                lente = st.radio("Lente temática", todas_lentes, horizontal=True, key="lente_hex_radio", format_func=_rotulo_lente)
            lente = lente or "População"
            risco = lente in LENTES_RISCO
            meta = None
            if risco:
                hexes, meta = acrescentar_risco(hexes, lente)
            try:
                vista = st.segmented_control("Enquadramento", list(VISTAS_MAPA), default="Minas Gerais", key="vista_hex")
            except Exception:
                vista = st.radio("Enquadramento", list(VISTAS_MAPA), horizontal=True, key="vista_hex_radio")
            vista = vista or "Minas Gerais"
            mostrar_nomes = st.toggle("Mostrar nomes dos municípios", value=True, key="nomes_hex") if vista == "Grande BH" else False
            if risco:
                if meta.get("sem_chave"):
                    st.warning("A lente de focos de calor precisa da chave gratuita da NASA FIRMS (FIRMS_MAP_KEY nos Secrets do Streamlit). Sem ela, os hexágonos ficam cinza.")
                    st.markdown("[Solicitar a chave gratuita ↗](https://firms.modaps.eosdis.nasa.gov/api/map_key/)")
                elif meta["indisponivel"]:
                    st.warning("Fonte indisponível agora. Nenhum valor foi estimado: os hexágonos ficam cinza.")
                elif meta["reserva"]:
                    st.warning(f"A fonte não respondeu. Mostrando o último resultado, de {saude.hora_br(meta['quando'])}.")
                st.markdown("<div class='map-legend'>" + legenda_niveis_html().replace("</span><span", "</span>　<span") + "　|　Âmbar: município em foco　|　Clique em um hexágono para abrir o perfil</div>", unsafe_allow_html=True)
                aviso_limiares(curto=True)
            else:
                st.markdown("<div class='map-legend'>▰ Menor valor　▰ Médio　▰ Maior valor　|　Âmbar: município em foco　|　Clique em um hexágono para abrir o perfil</div>", unsafe_allow_html=True)

            clicado = exibir_mapa_hexagonal(hexes, lente, vista, st.session_state["municipio_perfil_hex"], mostrar_nomes)
            if clicado and clicado != st.session_state.get("_ultimo_clique_hex"):
                st.session_state["_ultimo_clique_hex"] = clicado
                if clicado in opcoes_municipios and clicado != st.session_state["municipio_perfil_hex"]:
                    st.session_state["municipio_perfil_hex"] = clicado
                    st.rerun()

            fichas = contar_fichas(None if filtro == "Todos" else filtro)
            c1, c2 = st.columns(2)
            c1.metric("Células hexagonais", len(hexes), "25 km entre faces")
            c2.metric("Fichas municipais", f"{fichas['completo']} de {len(hexes)}",
                      f"{fichas['parcial']} parciais · {fichas['aguardando']} aguardando")
            if risco:
                cfg = LENTES_RISCO[lente]
                nota = {"ar": "Qualidade do ar: estimativa do modelo CAMS (via Open-Meteo), não medição de estação; faixas do AQI americano. ",
                        "focos": "Focos: detecções de satélite VIIRS (NOAA-20 e NOAA-21) nas últimas 48 h, contadas dentro do limite de cada município; "
                                 "confiança baixa descartada. Zero focos não garante ausência de fogo (nuvens, hora da passagem). Faixas aproximadas (1, 3 e 10 focos). "}.get(cfg["fonte"], "")
                st.caption(nota + "Dengue: InfoDengue (Fiocruz/FGV), semana epidemiológica mais recente; as últimas semanas costumam ser revisadas. "
                           "Chuva: previsão do modelo Open-Meteo, não é medição; níveis aproximados (20, 50 e 100 mm/dia). "
                           "RMBH e Colar estão incluídos. O alerta oficial é do INMET, do Cemaden e da Defesa Civil.")
        with c_perfil:
            with busca:
                nome_perfil = st.selectbox(":material/search: Buscar município", opcoes_municipios, key="municipio_perfil_hex",
                                           help="Clique e digite as primeiras letras (por exemplo, \"Pedr\"): a lista mostra só os nomes que combinam. "
                                                "O mapa e o perfil passam para o município escolhido.")
            with st.container(height=900, border=False):
                exibir_perfil_municipal(nome_perfil, dados_ibge)
        coluna_lente = LENTES_RISCO[lente]["valor"] if risco else LENTES[lente][0]
        st.markdown("#### Dados por município")
        if risco and cfg["fonte"] == "dengue":
            colunas_tab = ["hex_id", "municipio", "recorte", "dengue_nivel", "dengue_inc", "dengue_casos", "dengue_se", "dengue_tend"]
        elif risco and cfg["fonte"] == "ar":
            colunas_tab = ["hex_id", "municipio", "recorte", "ar_nivel", "ar_aqi", "ar_pm25", "ar_pm10"]
        elif risco and cfg["fonte"] == "focos":
            colunas_tab = ["hex_id", "municipio", "recorte", "focos_nivel", "focos_n", "focos_frp"]
        elif risco:
            colunas_tab = ["hex_id", "municipio", "recorte", "chuva_nivel", "chuva_max_dia", "chuva_prev_mm", "chuva_passado_mm"]
        else:
            colunas_tab = ["hex_id", "municipio", "recorte", "populacao_2022", "pib_total_mil_reais", "pib_per_capita",
                           "vab_industria_mil_reais", "vab_servicos_mil_reais", "vab_agropecuaria_mil_reais",
                           "vab_administracao_mil_reais"]
        tabela_hex = hexes[colunas_tab].sort_values(coluna_lente, ascending=False, na_position="last")
        if risco:
            nivel_col = LENTES_RISCO[lente]["nivel"]
            tabela_hex[nivel_col] = tabela_hex[nivel_col].map(lambda n: NIVEIS[int(n)] if pd.notna(n) else "sem dados")
            if "dengue_se" in tabela_hex:
                tabela_hex["dengue_se"] = tabela_hex["dengue_se"].map(lambda v: str(int(v)) if pd.notna(v) else "—")
        st.markdown(tabela_html(tabela_hex), unsafe_allow_html=True)
        csv_hex = renomear(tabela_hex).to_csv(index=False).encode("utf-8-sig")
        st.download_button(":material/download: Exportar indicadores por município", data=csv_hex,
                           file_name="ormbh_hexagonos_municipios.csv", mime="text/csv")
    except Exception as erro:
        st.error("Não foi possível construir o Atlas Hexagonal.")
        st.exception(erro)

    st.markdown("<div class='source-note'><b>Metodologia:</b> o atlas usa Albers equivalente e 25 km entre faces opostas. Cada uma das 50 malhas oficiais do IBGE recebe exatamente um hexágono próprio, posicionado no ponto representativo do município; assim nenhuma cidade é repetida ou ocultada. Nas lentes de valor, a cor e a altura mostram a posição relativa dentro do grupo exibido (todos, RMBH ou Colar).</div>", unsafe_allow_html=True)
