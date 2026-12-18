"""Preparação & Resposta · Observado agora: medições de rios e chuva (ANA, Cemaden), IGAM e MapBiomas (Fogo e Alerta)."""
import html

import pandas as pd
import pydeck as pdk
import streamlit as st

from .. import observado, saude
from ..risco import com_reserva
from .gestao_riscos import ESTADO_ROTULO, _faixa_emergencia

COR = {"recente": [47, 158, 111, 230], "desatualizada": [217, 162, 27, 230], "sem leitura": [122, 135, 148, 200], "hora no futuro (confira)": [122, 135, 148, 200]}


@st.cache_data(ttl=600, show_spinner=False)
def _ana():
    return observado.ana()


@st.cache_data(ttl=600, show_spinner=False)
def _cemaden():
    return observado.cemaden()


def _chip(chave, rotulo):
    est, _ = saude.estado(chave)
    txt, cor = ESTADO_ROTULO[est]
    st.markdown(f'<span class="gr-chip" style="--c:{cor}"><i></i>{html.escape(rotulo)}: <b>{txt}</b></span>', unsafe_allow_html=True)


def _mapa(linhas, chave_pt):
    """Estações no mapa (Leaflet): cor pela situação da leitura; toque ou passe o mouse para ver nome, rio e valores."""
    import folium
    from ..mapa_base import mostrar, novo_mapa, rotulo_html
    pts = [l for l in linhas if l.get("lat") is not None and l.get("lon") is not None]
    if not pts:
        st.info("Nenhuma estação com coordenadas para mostrar no mapa.")
        return
    mapa = novo_mapa([p["lat"] for p in pts], [p["lon"] for p in pts])
    estacoes = folium.FeatureGroup(name="Estações", show=True)
    nomes = folium.FeatureGroup(name="Nomes das estações", show=False)
    for l in pts:
        c = COR.get(l["situacao"], COR["sem leitura"])
        rgb = f"rgb({c[0]},{c[1]},{c[2]})"
        det = [f"<b>{html.escape(str(l['nome']))}</b>", f"Situação: {html.escape(str(l['situacao']))}"]
        for rot, chave in (("Rio", "rio"), ("Cidade", "cidade"), ("Operadora", "operadora"), ("Tipo", "tipo"), ("Hora informada", "hora_texto")):
            if l.get(chave):
                det.append(f"{rot}: {html.escape(str(l[chave]))}")
        if l.get("ultima"):
            det.append(f"Última leitura: {_hora(l['ultima'])}")
        if l.get("nivel") is not None:
            det.append(f"Nível (valor da estação): {l['nivel']}")
        if l.get(chave_pt) is not None:
            det.append(f"Chuva: {l[chave_pt]} mm")
        folium.CircleMarker(location=[l["lat"], l["lon"]], radius=9, color="#1b1b1b", weight=1.5, fill=True, fill_color=rgb, fill_opacity=0.95,
                            tooltip=folium.Tooltip("<br>".join(det[:3]), sticky=True),
                            popup=folium.Popup("<div style='font-family:Arial,sans-serif;min-width:200px'>" + "<br>".join(det) + "</div>", max_width=320)).add_to(estacoes)
        folium.Marker(location=[l["lat"], l["lon"]], icon=rotulo_html(html.escape(str(l["nome"])))).add_to(nomes)
    estacoes.add_to(mapa)
    nomes.add_to(mapa)
    mostrar(mapa, f"obs_mapa_{chave_pt}", 420)
    st.caption("Verde = leitura recente (até 6 h) · amarelo = desatualizada · cinza = sem leitura. Toque num ponto para ver os dados. "
               "No botão de camadas (canto superior direito) dá para trocar a base e mostrar os nomes das estações.")


def _hora(dt):
    return saude.hora_br(dt) if dt else "—"


def _aba_ana():
    dados, quando, reserva = com_reserva("ana_tel", _ana)
    _chip("ana_tel", "ANA · telemetria")
    if dados is None:
        st.warning("A telemetria da ANA não respondeu agora. Isso não quer dizer que os rios estão normais: consulte o site da ANA e a Defesa Civil (199).")
        return
    if reserva:
        st.info(f"Mostrando a última leitura boa, de {_hora(quando)}.")
    if not dados:
        st.info("A ANA respondeu, mas não listou estações telemétricas ativas dentro da região.")
        return
    recentes = sum(1 for e in dados if e["situacao"] == "recente")
    igam = sum(1 for e in dados if "IGAM" in (e.get("operadora") or "").upper())
    c1, c2, c3 = st.columns(3)
    c1.metric("Estações na região", len(dados))
    c2.metric("Com leitura recente (até 6 h)", recentes)
    c3.metric("Operadas pelo IGAM", igam if any(e.get("operadora") for e in dados) else "—")
    _mapa(dados, "chuva_24h")
    tab = pd.DataFrame([{"Estação": e["nome"], "Município": e.get("municipio") or (f"perto de {e['municipio_ref']}" if e.get("municipio_ref") else "—"),
                         "Rio": e.get("rio") or "—", "Operadora": e.get("operadora") or "—", "Última leitura": _hora(e["ultima"]), "Situação": e["situacao"],
                         "Nível (valor da estação)": e["nivel"], "Chuva 24 h (mm)": e["chuva_24h"]} for e in sorted(dados, key=lambda e: (e["situacao"] != "recente", e["nome"]))])
    st.dataframe(tab, hide_index=True, width="stretch")
    st.caption("Medições brutas das estações telemétricas, sem validação. Nível: valor e unidade como informados pela estação (em geral centímetros). "
               "Chuva 24 h = soma das leituras das últimas 24 h. Estação sem leitura recente aparece como tal: nada é completado. "
               "Estas leituras não têm cota de alerta ligada ao painel; para cheia e inundação siga a Defesa Civil.")


def _aba_cemaden():
    dados, quando, reserva = com_reserva("cemaden", _cemaden)
    _chip("cemaden", "Cemaden · pluviômetros (cópia do SGB)")
    if dados is None:
        st.warning("A consulta aos pluviômetros do Cemaden não respondeu agora. Consulte o Cemaden e a Defesa Civil (199).")
        return
    if reserva:
        st.info(f"Mostrando a última leitura boa, de {_hora(quando)}.")
    if not dados:
        st.info("Esta cópia do Cemaden publicada pelo SGB não traz pluviômetros da região: em 16/12/2026 ela tinha só 242 registros antigos (2019) de outro estado. "
                "Isso não significa que não haja pluviômetros na RMBH. Consulte o Cemaden (mapa interativo) e a Defesa Civil (199).")
        return
    recentes = sum(1 for e in dados if e["situacao"] == "recente")
    c1, c2 = st.columns(2)
    c1.metric("Estações na região", len(dados))
    c2.metric("Com leitura recente (até 6 h)", recentes)
    _mapa(dados, "chuva")
    tab = pd.DataFrame([{"Estação": e["nome"], "Cidade": e.get("cidade") or "—", "Tipo": e.get("tipo") or "—", "Hora informada": e.get("hora_texto") or "—",
                         "Situação": e["situacao"], "Chuva informada (mm)": e["chuva"]} for e in sorted(dados, key=lambda e: (e["situacao"] != "recente", e["nome"] or ""))])
    st.dataframe(tab, hide_index=True, width="stretch")
    st.caption("Esta é uma **cópia publicada pelo SGB**, não o canal oficial do Cemaden. A fonte não diz o período da chuva (se é de 1 h ou acumulada) nem o fuso da hora; "
               "por isso o painel mostra os valores como vêm e não os soma nem os compara com limiares. Confira no site do Cemaden.")


def _aba_igam():
    st.markdown("**IGAM / SIMGE (Minas Gerais)**")
    st.write("Não encontrei uma API pública do IGAM com dados hidrológicos em tempo real. O sistema de gestão do monitoramento do IGAM (SIGMA) aparece como "
             "**em desenvolvimento** nos documentos públicos da ANA, e a Sala de Situação do IGAM divulga boletins, não dados para consulta automática. "
             "Por isso o painel não finge uma integração.")
    st.write("O que já cobre parte disso: **estações operadas pelo IGAM que também transmitem à ANA** aparecem na aba da ANA (coluna *Operadora*), "
             "quando a ANA informa a operadora.")
    st.markdown("- [Sala de Situação de Recursos Hídricos (IGAM/MG)](https://www.mg.gov.br/riodoce/pagina/sala-de-situacao-de-recursos-hidricos)")
    st.caption("Se o IGAM abrir uma API ou enviar os dados, a fonte entra aqui com o mesmo padrão (estado, hora, nada estimado).")


def _aba_mapbiomas():
    st.markdown("**MapBiomas Fogo e MapBiomas Alerta**")
    st.write("Estas duas fontes **ainda não estão ligadas** ao painel, por razões verificáveis:")
    st.markdown(
        "- **MapBiomas Alerta** (desmatamento validado, não é fogo): a API é GraphQL e **exige login com token**. Para ligar, é preciso uma conta no MapBiomas Alerta e "
        "dois segredos (`MAPBIOMAS_ALERTA_EMAIL`, `MAPBIOMAS_ALERTA_SENHA`). [Documentação da API](https://plataforma.alerta.mapbiomas.org/api/docs/index.html).\n"
        "- **MapBiomas Fogo** (área queimada, mensal e anual): é um produto de **mapas e estatísticas por período**, não um fluxo ao vivo, e não achei uma API simples. "
        "[Página do método e produtos](https://brasil.mapbiomas.org/en/metodo-mapbiomas-fogo/).")
    st.write("Para fogo **ao vivo**, o painel já usa os focos de calor da NASA (FIRMS), em Situação agora e Focos agrupados.")
    st.caption("O workflow “Sondar fontes observadas” (GitHub → Actions) testa estas fontes com a rede real e gera um relatório; com ele a integração é feita sem adivinhar.")


def render(*_a, **_k):
    st.markdown('<div class="section-title">Preparação & Resposta · Observado agora</div>', unsafe_allow_html=True)
    _faixa_emergencia()
    st.write("Medições de estações (o que **foi medido**), diferentes da previsão. Servem para conferir o que está acontecendo, não para prever. "
             "São dados brutos de terceiros: sensor com defeito e atraso de transmissão acontecem.")
    a, b, c, d = st.tabs(["ANA · rios e chuva", "Cemaden · pluviômetros", "IGAM", "MapBiomas Fogo e Alerta"])
    with a:
        _aba_ana()
    with b:
        _aba_cemaden()
    with c:
        _aba_igam()
    with d:
        _aba_mapbiomas()
