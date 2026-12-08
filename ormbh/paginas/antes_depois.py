"""Antes e depois com Sentinel-2: compara a mesma área da cidade em duas datas, ao redor de um evento."""
from datetime import date, timedelta

import streamlit as st

from ..config import COORDENADAS_MUNICIPIOS, MUNICIPIOS_TODOS
from .. import sentinel


@st.cache_data(ttl=1800, show_spinner=False)
def _cenas(lat, lon, inicio, fim, nuvens):
    return sentinel.buscar_cenas_ponto(lat, lon, inicio, fim, nuvens)


@st.cache_data(ttl=3600, max_entries=40, show_spinner=False)
def _recorte(href, lat, lon, lado_km):
    return sentinel.recortar_visual(href, lat, lon, lado_km)


def _rotulo(c):
    nuv = "N/D" if c["nuvens"] is None else f"{float(c['nuvens']):.0f}%"
    return f"{c['data'].strftime('%d/%m/%Y')} · nuvens da cena {nuv} · {c['dist_dias']} dia(s) do evento"


def _imagem(titulo, cena, lat, lon, lado_km):
    st.markdown(f"**{titulo}** · {cena['data'].strftime('%d/%m/%Y')}")
    try:
        png, vazio = _recorte(cena["visual"], lat, lon, lado_km)
    except Exception as erro:
        st.warning(f"Não foi possível ler a imagem desta cena agora ({type(erro).__name__}). Tente outra cena.")
        return
    st.image(png, use_container_width=True)
    if vazio > 0.15:
        st.warning(f"{vazio:.0%} da área está fora desta cena (borda do satélite). Escolha outra cena para comparar melhor.")
    st.download_button("⬇️ Baixar imagem", png, f"sentinel2_{cena['data'].strftime('%Y%m%d')}.png", "image/png",
                       key=f"dl_{titulo}_{cena['id']}")
    st.caption(f"Cena {cena['id']}")


def render(dados_ibge=None, fontes_ibge=None, erros_ibge=None, total_populacao=None, total_pib=None,
           municipio_selecionado=None):
    st.markdown('<div class="section-title">Antes e depois · Sentinel-2</div>', unsafe_allow_html=True)
    st.write("Compare a mesma área de uma cidade antes e depois de um evento, como uma chuva forte, um deslizamento ou um incêndio. "
             "As imagens são em cores reais (10 m por pixel) e vêm do satélite Sentinel-2.")

    nomes = sorted(MUNICIPIOS_TODOS.values())
    padrao = municipio_selecionado if municipio_selecionado in nomes else "Belo Horizonte"
    c1, c2, c3 = st.columns(3)
    with c1:
        cidade = st.selectbox("Município", nomes, index=nomes.index(padrao), key="sent_cidade")
    with c2:
        evento = st.date_input("Data do evento", value=date.today() - timedelta(days=7), max_value=date.today(), key="sent_evento")
    with c3:
        lado = st.selectbox("Tamanho da área", [6, 10, 20], index=1, format_func=lambda k: f"{k} × {k} km", key="sent_lado")
    with st.expander("Ajustes da busca"):
        a, b, c = st.columns(3)
        nuvens = a.slider("Nuvens máximas na cena (%)", 0, 100, 40, 5, key="sent_nuvens")
        dias_antes = b.selectbox("Procurar antes (dias)", [30, 45, 60, 90], index=1, key="sent_dantes")
        dias_depois = c.selectbox("Procurar depois (dias)", [15, 30, 45], index=1, key="sent_ddepois")

    lat, lon = COORDENADAS_MUNICIPIOS[cidade]
    if st.button("Buscar imagens", type="primary", key="sent_buscar"):
        st.session_state["sent_busca"] = {"cidade": cidade, "evento": evento, "lado": lado, "nuvens": nuvens,
                                          "antes": dias_antes, "depois": dias_depois}
    busca = st.session_state.get("sent_busca")
    if not busca:
        st.info("Escolha o município e a data do evento e clique em **Buscar imagens**.")
    else:
        lat, lon = COORDENADAS_MUNICIPIOS[busca["cidade"]]
        ev = busca["evento"]
        st.markdown(f"##### {busca['cidade']} · evento em {ev.strftime('%d/%m/%Y')} · área {busca['lado']} × {busca['lado']} km")
        fim = min(ev + timedelta(days=busca["depois"]), date.today())
        try:
            cenas = _cenas(lat, lon, ev - timedelta(days=busca["antes"]), fim, busca["nuvens"])
        except Exception as erro:
            st.warning(f"O catálogo Sentinel-2 não respondeu agora ({type(erro).__name__}). Nada foi estimado.")
            cenas = None
        if cenas is not None:
            antes, depois = sentinel.ordenar_cenas(cenas, ev, "antes"), sentinel.ordenar_cenas(cenas, ev, "depois")
            if not antes or not depois:
                lado_vazio = "antes" if not antes else "depois"
                st.info(f"Não há cena {lado_vazio} do evento com até {busca['nuvens']}% de nuvens nesse período. "
                        "Aumente o limite de nuvens ou a janela de busca. O Sentinel-2 passa a cada 2 a 5 dias, "
                        "e eventos muito recentes ainda podem não ter imagem.")
            else:
                s1, s2 = st.columns(2)
                with s1:
                    ia = st.selectbox("Cena de antes", range(len(antes)), format_func=lambda i: _rotulo(antes[i]), key="sent_ia")
                with s2:
                    idp = st.selectbox("Cena de depois", range(len(depois)), format_func=lambda i: _rotulo(depois[i]), key="sent_idp")
                col_a, col_d = st.columns(2)
                with col_a:
                    _imagem("Antes", antes[ia], lat, lon, busca["lado"])
                with col_d:
                    _imagem("Depois", depois[idp], lat, lon, busca["lado"])
                st.markdown(f"[Abrir o mesmo local no EO Browser ↗]({sentinel.link_eo_browser(lat, lon, depois[idp]['data'].date())})")

    st.markdown("<div class='source-note'><b>Como ler:</b> a cena é escolhida pela menor cobertura de nuvens e pela proximidade da data. "
                "A porcentagem de nuvens vale para a cena inteira, não para a sua cidade: confira a imagem. "
                "A comparação visual não mede dano nem substitui vistoria da Defesa Civil.<br>"
                "Fonte: Sentinel-2 L2A (ESA/Copernicus) via catálogo Earth Search, Element 84. Contém dados modificados Copernicus Sentinel.</div>",
                unsafe_allow_html=True)
