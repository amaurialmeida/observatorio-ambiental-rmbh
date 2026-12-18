"""Preparação & Resposta · Exposição de trajeto e Focos de calor agrupados (DBSCAN).

Conceito inspirado em ferramentas de "risco de trajeto" (origem → destino) e em análise espacial, adaptado à Defesa Civil.
O resultado é uma ESTIMATIVA DE EXPOSIÇÃO GEOGRÁFICA para comparar alternativas. Não é garantia de segurança da rota,
não emite alerta e não substitui INMET, Cemaden e Defesa Civil (199).
"""
import html

import pandas as pd
import pydeck as pdk

# Mapa-base próprio (o estilo "light" do pydeck depende de serviço externo e saía como tela roxa no celular).
BASE_MAPA = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"


def _base():
    return pdk.Layer("TileLayer", id="base", data=BASE_MAPA, min_zoom=0, max_zoom=19, tile_size=256, pickable=False)


def _zoom_para(lats, lons):
    """Zoom aproximado para caber todos os pontos numa tela de ~700 px."""
    import math
    dlat = max(max(lats) - min(lats), 0.005)
    dlon = max(max(lons) - min(lons), 0.005)
    return max(5.0, min(14.0, math.log2(360 / max(dlon * 1.4, dlat * 2.0)) - 0.3))
import streamlit as st

from .. import areas_risco as ar_mod
from .. import geo_risco as geo
from .. import pontos_referencia as pontos_ref
from .. import rotas as rt
from .. import saude
from ..alertas import avisos_cache
from ..config import MUNICIPIOS_TODOS
from ..fichas import carregar_ficha
from ..malhas import carregar_malhas_50
from ..risco import aviso_limiares, chave_firms, chuva_cache, com_reserva, focos_pontos_cache, nivel_chuva
from .gestao_riscos import _faixa_emergencia

COR_FAIXA = {"sem exposição estimada": [47, 158, 111], "baixa": [217, 162, 27], "média": [229, 122, 31], "alta": [214, 58, 47]}
AVISO = ("**Estimativa de exposição, não garantia de segurança.** O índice compara alternativas com os dados que o painel tem agora "
         "(avisos do INMET, chuva prevista e as camadas que você enviar). Ele não sabe de bloqueios, obras, alagamentos em curso nem do estado real das vias. "
         "Os pesos são provisórios, em validação com a Defesa Civil. Em risco, ligue 199.")


def _min(s):
    return f"{round(s / 60)} min"


def _km(m):
    return f"{m / 1000:.1f} km".replace(".", ",")


@st.cache_resource(ttl=3600, show_spinner=False)
def _areas_instaladas():
    return ar_mod.carregar()


@st.cache_data(ttl=86400, show_spinner=False)
def _busca(texto):
    return rt.geocodificar(texto)


def _ponto(rotulo, chave):
    """Escolhe o ponto numa lista de lugares conhecidos ou busca por endereço/coordenadas. Devolve (lat, lon, nome) ou None."""
    modo = st.radio(rotulo, ["Lista de pontos conhecidos", "Buscar endereço ou coordenadas"], horizontal=True, key=f"gr_{chave}_modo")
    if modo.startswith("Lista"):
        itens = pontos_ref.lista()
        k = st.selectbox("Ponto", range(len(itens)), index=None, placeholder="Digite para filtrar: Savassi, Mineirão, Betim...",
                         format_func=lambda n: f"{pontos_ref.rotulo(itens[n])}", key=f"gr_{chave}_lista", label_visibility="collapsed")
        if k is None:
            return None
        p = itens[k]
        return p[2], p[3], pontos_ref.rotulo(p)
    texto = st.text_input("Endereço", key=f"gr_{chave}_txt", label_visibility="collapsed",
                          placeholder="Ex.: Rua da Bahia, Belo Horizonte  ·  ou  -19.92, -43.94")
    if not texto.strip():
        return None
    try:
        achados = _busca(texto.strip())
    except rt.ErroRota as e:
        st.warning(str(e) + " Você também pode escolher um ponto na lista.")
        return None
    i = st.selectbox("Resultado", range(len(achados)), format_func=lambda k: achados[k][0][:110], key=f"gr_{chave}_sel", label_visibility="collapsed") \
        if len(achados) > 1 else 0
    nome, lat, lon = achados[i]
    return lat, lon, nome


def _camada_clima(nomes, hoje):
    chuva, q_chuva, _ = com_reserva("chuva", chuva_cache)
    avisos, q_av, _ = com_reserva("avisos_inmet", avisos_cache)
    return geo.pesos_clima(nomes, chuva, avisos, hoje, nivel_chuva), chuva is not None, avisos is not None


def trajeto(dados_ibge=None, fontes_ibge=None, erros_ibge=None, total_populacao=None, total_pib=None, municipio_selecionado=None):
    st.markdown('<div class="section-title">Preparação & Resposta · Exposição de trajeto</div>', unsafe_allow_html=True)
    _faixa_emergencia()
    st.info(AVISO)
    st.caption("Os textos de origem e destino são enviados ao OpenStreetMap (busca de endereços e rotas). Nada é guardado neste painel. "
               "Não digite o endereço residencial de outra pessoa; use unidades de saúde, escolas, bairros ou pontos de referência.")
    c1, c2 = st.columns(2)
    with c1:
        origem = _ponto("Origem (A)", "origem")
    with c2:
        destino = _ponto("Destino (B)", "destino")
    perfil = st.radio("Como a pessoa vai se deslocar", list(rt.PERFIS), horizontal=True, key="gr_perfil")
    with st.expander("Camada opcional: áreas sujeitas a alagamento ou deslizamento (GeoJSON)"):
        _inst, _cat, _av = _areas_instaladas()
        if _cat:
            com, tot = ar_mod.resumo_cobertura(ar_mod.cobertura(_cat, sorted(MUNICIPIOS_TODOS.values())))
            st.success(f"Mapas oficiais instalados no painel: {len(_cat)} arquivo(s), cobrindo {com} de {tot} cidades. Eles entram no cálculo automaticamente "
                       f"(veja Preparação & Resposta → Áreas de risco).")
        else:
            st.info("Nenhum mapa de áreas de risco está instalado no painel ainda (veja Preparação & Resposta → Áreas de risco). Sem ele, o índice só reflete o clima.")
        st.write("Se quiser, envie também polígonos de áreas de risco **validados por você ou pela Defesa Civil** (GeoJSON). "
                 "Se cada feição tiver a propriedade `nivel` (1, 2 ou 3) e `nome`, elas são usadas. Esse envio vale só para este cálculo.")
        arq = st.file_uploader("GeoJSON de áreas", type=["geojson", "json"], key="gr_areas")
    usar_focos = st.checkbox("Considerar agrupamentos de focos de calor das últimas 48 h", value=False, key="gr_usar_focos",
                             disabled=not chave_firms(), help="Precisa da chave da NASA FIRMS configurada.")

    if st.button("Calcular exposição", type="primary", icon=":material/route:", disabled=not (origem and destino), key="gr_calcular"):
        areas, av_areas = ([], [])
        inst, cat_inst, av_inst = _areas_instaladas()
        areas, av_areas = list(inst), list(av_inst)
        if arq is not None:
            a_up, av_up = geo.ler_areas(arq.getvalue())
            areas += a_up
            av_areas += av_up
        try:
            with st.spinner("Buscando rotas e consultando as fontes..."):
                alternativas = rt.rotas(origem[:2], destino[:2], perfil)
                areas = geo.perto_da_rota(areas, [r["coords"] for r in alternativas])
                malhas = carregar_malhas_50()
                if not malhas:
                    raise rt.ErroRota("Os limites municipais do IBGE não carregaram agora. Tente de novo em instantes.")
                indice = geo.indice_malhas(malhas)
                hoje = saude.agora().astimezone(saude.FUSO).date()
                clima, tem_chuva, tem_avisos = _camada_clima(sorted(MUNICIPIOS_TODOS.values()), hoje)
                grupos = []
                if usar_focos and chave_firms():
                    pts, _, _ = com_reserva("focos", lambda: focos_pontos_cache(chave_firms()))
                    grupos = geo.agrupar_focos(pts, 3, 3)[0] if pts else []
                rotas_ok = []
                for r in alternativas:
                    r["exp"] = geo.exposicao(r["coords"], indice, clima, areas, grupos)
                    rotas_ok.append(r)
        except rt.ErroRota as e:
            st.error(str(e))
            st.session_state.pop("gr_trajeto", None)
        else:
            st.session_state["gr_trajeto"] = {"rotas": rotas_ok, "melhor": geo.melhor(rotas_ok), "areas": areas, "avisos_areas": av_areas,
                                              "tem_chuva": tem_chuva, "tem_avisos": tem_avisos, "origem": origem, "destino": destino,
                                              "perfil": perfil, "grupos": len(grupos), "quando": saude.agora()}
    res = st.session_state.get("gr_trajeto")
    if not res:
        st.caption("Informe origem e destino e clique em Calcular exposição.")
        return
    for a in res["avisos_areas"]:
        st.warning(a)
    if not res["tem_avisos"]:
        st.warning("Avisos do INMET indisponíveis agora: o índice não os considera. Isso não significa que não haja aviso.")
    if not res["tem_chuva"]:
        st.warning("Previsão de chuva indisponível agora: o índice não a considera.")
    rotas_r, i_melhor = res["rotas"], res["melhor"]
    ordem = list(range(len(rotas_r)))
    rotulos = {i: f"Rota {i + 1}" + (" · menor exposição estimada" if i == i_melhor else "") for i in ordem}
    cols = st.columns(len(ordem))
    for i, col in zip(ordem, cols):
        e = rotas_r[i]["exp"]
        with col:
            st.markdown(f"**{rotulos[i]}**")
            st.metric("Índice de exposição (0–100)", f"{e['indice']:.0f}".replace(".", ","), delta_arrow="off")
            st.caption(f"{_km(rotas_r[i]['dist_m'])} · {_min(rotas_r[i]['dur_s'])} · {e['km_exposto']:.1f} km em área com exposição".replace(".", ","))
    if len(ordem) > 1 and i_melhor is not None:
        pior = max(ordem, key=lambda k: rotas_r[k]["exp"]["indice"])
        if rotas_r[pior]["exp"]["indice"] - rotas_r[i_melhor]["exp"]["indice"] < 3:
            st.caption("As rotas têm exposição estimada praticamente igual com os dados atuais. "
                       + ("Nenhuma delas se distingue pelas áreas enviadas." if res["areas"] else
                          "Sem a camada de áreas sujeitas a alagamento, isso é esperado: só o clima dos municípios entra na conta."))
        else:
            dm = (rotas_r[i_melhor]["dur_s"] - rotas_r[pior]["dur_s"]) / 60
            st.caption(f"A rota {i_melhor + 1} tem a menor exposição estimada; ela leva {abs(dm):.0f} min {'a mais' if dm > 0 else 'a menos'} que a de maior exposição.")
    ver = st.radio("Mostrar no mapa", ordem, format_func=lambda i: rotulos[i], horizontal=True, index=i_melhor or 0, key="gr_ver_rota")
    _mapa_rota(res, ver)
    e = rotas_r[ver]["exp"]
    st.markdown("**Por que esta rota tem esse índice**")
    if e["motivos"]:
        st.markdown("\n".join(f"- {m}" for m in e["motivos"][:12]))
    else:
        st.markdown("- Nenhuma camada indica exposição ao longo desta rota agora.")
    st.dataframe(pd.DataFrame(e["por_municipio"], columns=["Município", "Km na rota", "Peso máximo (0–1)"]), hide_index=True, width="stretch")
    st.caption(f"Calculado em {saude.hora_br(res['quando'])} (horário de Brasília). Peso de cada trecho = maior entre clima do município, área sujeita enviada (pesa mais com chuva ou aviso) "
               f"e perto de agrupamento de focos. Índice = média dos pesos ao longo da rota × 100.")
    aviso_limiares(curto=True)


def _mapa_rota(res, ver):
    camadas = [_base()]
    for i, r in enumerate(res["rotas"]):
        if i != ver:
            camadas.append(pdk.Layer("PathLayer", [{"path": [list(c) for c in r["coords"]]}], get_path="path", get_color=[150, 160, 165, 140], get_width=15, width_min_pixels=3, width_max_pixels=5))
    trechos = [{"path": [list(c) for c in t["coords"]], "cor": COR_FAIXA[t["faixa"]] + [235], "tip": "Exposição " + t["faixa"]} for t in res["rotas"][ver]["exp"]["trechos"]]
    camadas.append(pdk.Layer("PathLayer", trechos, get_path="path", get_color="cor", get_width=25, width_min_pixels=5, width_max_pixels=9, pickable=True))
    if res["areas"]:
        dados = []
        for a in res["areas"][:400]:
            g = a["geom"]
            for pol in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
                dados.append({"poly": [list(c) for c in pol.exterior.coords], "tip": a["nome"]})
        camadas.append(pdk.Layer("PolygonLayer", dados, get_polygon="poly", get_fill_color=[60, 120, 220, 70], get_line_color=[60, 120, 220, 200], line_width_min_pixels=1, pickable=True))
    pts = [{"p": [res["origem"][1], res["origem"][0]], "tip": "A · origem", "c": [30, 120, 220]}, {"p": [res["destino"][1], res["destino"][0]], "tip": "B · destino", "c": [120, 60, 200]}]
    camadas.append(pdk.Layer("ScatterplotLayer", pts, get_position="p", get_fill_color="c", get_radius=60, radius_min_pixels=7, radius_max_pixels=12, pickable=True))
    lon = (res["origem"][1] + res["destino"][1]) / 2
    lat = (res["origem"][0] + res["destino"][0]) / 2
    todos = [c for r in res["rotas"] for c in r["coords"]]
    zoom = _zoom_para([c[1] for c in todos], [c[0] for c in todos]) if todos else 11
    st.pydeck_chart(pdk.Deck(layers=camadas, initial_view_state=pdk.ViewState(latitude=lat, longitude=lon, zoom=zoom),
                             tooltip={"text": "{tip}"}, map_style=None), height=460)
    legenda = "".join(f'<span style="display:inline-block;width:12px;height:12px;border-radius:3px;background:rgb({",".join(map(str, c))});margin:0 4px 0 12px"></span>{html.escape(n)}'
                      for n, c in COR_FAIXA.items())
    st.markdown(f'<div style="font-size:.8rem">{legenda}<span style="margin-left:12px;opacity:.7">cinza = outras rotas · azul = áreas enviadas</span></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
def focos_agrupados(dados_ibge=None, fontes_ibge=None, erros_ibge=None, total_populacao=None, total_pib=None, municipio_selecionado=None):
    st.markdown('<div class="section-title">Preparação & Resposta · Focos de calor agrupados (DBSCAN)</div>', unsafe_allow_html=True)
    _faixa_emergencia()
    st.info("O **DBSCAN** liga focos de calor que estão próximos uns dos outros e separa os isolados. Assim aparecem **concentrações** que a contagem por município esconde. "
            "Focos da NASA FIRMS são **detecções por satélite**, não incêndios confirmados, e o resultado muda com os parâmetros. Não é alerta oficial: em fogo, ligue 193.")
    chave = chave_firms()
    if not chave:
        st.warning("A chave gratuita da NASA FIRMS (`FIRMS_MAP_KEY`) não está configurada nos Secrets. Sem ela, esta visão não tem dados.")
        return
    c1, c2 = st.columns(2)
    eps = c1.slider("Distância máxima entre focos do mesmo grupo (km)", 1.0, 10.0, 3.0, 0.5, key="gr_eps")
    minimo = c2.slider("Mínimo de focos para formar um grupo", 2, 10, 3, key="gr_min")
    pts, quando, reserva = com_reserva("focos", lambda: focos_pontos_cache(chave))
    if pts is None:
        st.error("NASA FIRMS indisponível agora. Isso não significa que não há focos.")
        return
    if reserva:
        st.warning(f"A última consulta falhou; mostrando a leitura de {saude.hora_br(quando)}.")
    grupos, ruido = geo.agrupar_focos(pts, eps, minimo)
    malhas = carregar_malhas_50()
    indice = geo.indice_malhas(malhas) if malhas else []
    m1, m2, m3 = st.columns(3)
    m1.metric("Focos nas últimas 48 h", len(pts), delta_arrow="off")
    m2.metric("Grupos encontrados", len(grupos), delta_arrow="off")
    m3.metric("Focos isolados", len(ruido), delta_arrow="off")
    if not pts:
        st.success("A NASA FIRMS não registrou focos de confiança média ou alta na região nas últimas 48 h.")
        return
    linhas = []
    for g in grupos:
        muns = geo.municipios_do_agrupamento(g, indice) if indice else {}
        princ = next(iter(muns), None)
        cob = (carregar_ficha(princ) or {}).get("cobertura") if princ else None
        linhas.append({"Grupo": g["id"], "Focos": g["n"], "FRP somado (MW)": g["frp_total"],
                       "Municípios": ", ".join(f"{n} ({q})" for n, q in muns.items()) or "fora das malhas",
                       "Perfil do município principal (ficha, MapBiomas)": (", ".join(f"{k} {v:g}%" for k, v in cob.items() if v and k in ("Floresta", "Pasto", "Cidade", "Cerrado e campos")) if cob else "—")})
    if linhas:
        st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch")
        st.caption("O perfil de cobertura é do município inteiro (valores das fichas, em verificação), não do local do grupo. FRP = potência radiativa do fogo, medida pelo satélite.")
    else:
        st.info("Nenhum grupo com esses parâmetros: os focos estão dispersos. Aumente a distância ou diminua o mínimo.")
    import folium
    from ..mapa_base import mostrar, novo_mapa
    mapa = novo_mapa([p[0] for p in pts], [p[1] for p in pts])
    em_grupo = {q for g in grupos for q in g["pontos"]}
    fg_grupos = folium.FeatureGroup(name="Grupos (casco dos focos)", show=True)
    for g in grupos:
        folium.Polygon(locations=[(c[1], c[0]) for c in g["casco"]], color="#d63a2f", weight=3, fill=True, fill_color="#d63a2f", fill_opacity=0.25,
                       tooltip=f"Grupo {g['id']} · {g['n']} focos · FRP somado {g['frp_total']} MW").add_to(fg_grupos)
    fg_grupos.add_to(mapa)
    fg_focos = folium.FeatureGroup(name="Focos de calor (48 h)", show=True)
    for lat, lon, frp in pts[:3000]:
        no_grupo = (lat, lon, frp) in em_grupo
        cor = "#d63a2f" if no_grupo else "#f08c32"
        txt = (f"<b>Foco de calor</b><br>{'Em grupo' if no_grupo else 'Isolado'}<br>FRP: {frp if frp is not None else '—'} MW<br>"
               f"Posição: {lat:.4f}, {lon:.4f}<br>Detecção por satélite (NASA FIRMS), não é incêndio confirmado")
        folium.CircleMarker(location=[lat, lon], radius=8, color="#ffffff", weight=2, fill=True, fill_color=cor, fill_opacity=0.95,
                            tooltip=folium.Tooltip(f"{'Foco em grupo' if no_grupo else 'Foco isolado'} · FRP {frp if frp is not None else '—'} MW", sticky=True),
                            popup=folium.Popup(f"<div style='font-family:Arial,sans-serif;min-width:190px'>{txt}</div>", max_width=300)).add_to(fg_focos)
    fg_focos.add_to(mapa)
    mostrar(mapa, "focos_mapa", 460)
    st.caption("Vermelho = focos em grupo; laranja = focos isolados. Cada grupo é o casco convexo dos seus focos. Toque num ponto para ver FRP e posição. "
               f"Fonte: NASA FIRMS (VIIRS NOAA-20 e NOAA-21, confiança baixa descartada) · leitura de {saude.hora_br(quando) if quando else '—'}.")


def areas_de_risco(*_a, **_k):
    st.markdown('<div class="section-title">Preparação & Resposta · Áreas de risco (inundação e deslizamento)</div>', unsafe_allow_html=True)
    _faixa_emergencia()
    st.info("Este painel **não cria** mapas de áreas alagáveis. Ele mostra os mapas de órgãos oficiais que foram instalados aqui, com fonte e ano. "
            "Município sem mapa aparece como **sem mapa**, o que não quer dizer que não tenha área de risco.")
    areas, cat, avisos = _areas_instaladas()
    nomes = sorted(MUNICIPIOS_TODOS.values())
    linhas = ar_mod.cobertura(cat, nomes)
    com, tot = ar_mod.resumo_cobertura(linhas)
    c1, c2, c3 = st.columns(3)
    c1.metric("Cidades com mapa", f"{com} de {tot}")
    c2.metric("Arquivos instalados", len(cat))
    c3.metric("Áreas (polígonos)", f"{len(areas):,}".replace(",", "."))
    for a in avisos[:6]:
        st.warning(a)
    if cat:
        st.markdown("**Fontes instaladas**")
        st.dataframe(pd.DataFrame([{"Fonte": e.get("nome"), "Órgão": e.get("orgao"), "Ano": e.get("ano"), "Tipo": e.get("tipo"),
                                    "Cidades": ", ".join(e["municipios"]), "Link": e.get("url") or "—"} for e in cat]),
                     hide_index=True, width="stretch", column_config={"Link": st.column_config.LinkColumn("Link")})
        escolha = st.selectbox("Ver no mapa", ["Todas as cidades com mapa"] + sorted({m for e in cat for m in e["municipios"]}), key="ar_cidade")
        sel = [a for a in areas if escolha.startswith("Todas") or escolha in a["municipios"]]
        import folium
        from shapely.geometry import mapping
        from ..mapa_base import mostrar, novo_mapa
        COR_NIVEL = {1: "#e8c93a", 2: "#eb8c32", 3: "#d63a2f", None: "#5b8fd6"}
        feicoes, lats, lons = [], [], []
        for a in sel[:4000]:
            g = a["geom"]
            p = g.representative_point()
            lats.append(p.y)
            lons.append(p.x)
            feicoes.append({"type": "Feature", "geometry": mapping(g), "properties": {
                "nivel": a["nivel"], "nome": str(a["nome"] or "Área de risco"), "grau": ar_mod.ROTULO_NIVEL[a["nivel"]].capitalize(),
                "municipios": ", ".join(a["municipios"]), "fonte": str(a["fonte"]), "cor": COR_NIVEL[a["nivel"]]}})
        if feicoes:
            mapa = novo_mapa(lats, lons)
            fg = folium.FeatureGroup(name="Áreas de risco", show=True)
            folium.GeoJson({"type": "FeatureCollection", "features": feicoes},
                           style_function=lambda f: {"color": f["properties"]["cor"], "weight": 2, "fillColor": f["properties"]["cor"], "fillOpacity": 0.45},
                           tooltip=folium.GeoJsonTooltip(fields=["nome", "grau", "municipios", "fonte"], aliases=["Local", "Grau de risco", "Município", "Fonte"], sticky=True)).add_to(fg)
            fg.add_to(mapa)
            # Os setores são pequenos: um ponto colorido garante que apareçam mesmo com o mapa aberto na região toda.
            pontos = folium.FeatureGroup(name="Pontos de destaque", show=True)
            for f, la, lo in list(zip(feicoes, lats, lons))[:1500]:
                pr = f["properties"]
                folium.CircleMarker(location=[la, lo], radius=5, color="#ffffff", weight=1, fill=True, fill_color=pr["cor"], fill_opacity=0.95,
                                    tooltip=f"{pr['nome']} · {pr['grau']} · {pr['municipios']}").add_to(pontos)
            pontos.add_to(mapa)
            mostrar(mapa, f"areas_mapa_{escolha}", 480)
            st.caption("Amarelo = baixo · laranja = médio · vermelho = alto · azul = sem classe. Passe o mouse ou toque para ver local, grau, município e fonte. "
                       "Mostra no máximo 4.000 áreas por vez; escolha uma cidade para ver todas.")
            resumo = {}
            for f in feicoes:
                pr = f["properties"]
                for m in pr["municipios"].split(", "):
                    linha = resumo.setdefault(m, {"Município": m, "Baixo": 0, "Médio": 0, "Alto": 0, "Sem classe": 0})
                    linha[{"Baixo": "Baixo", "Médio": "Médio", "Alto": "Alto"}.get(pr["grau"], "Sem classe")] += 1
            st.markdown("**Áreas por município e grau de risco**")
            tabela = pd.DataFrame(sorted(resumo.values(), key=lambda r: -(r["Alto"] + r["Médio"] + r["Baixo"] + r["Sem classe"])))
            tabela["Total"] = tabela[["Baixo", "Médio", "Alto", "Sem classe"]].sum(axis=1)
            st.dataframe(tabela, hide_index=True, width="stretch", height=300)
        st.caption("Estes mapas indicam áreas **suscetíveis** (por modelagem ou levantamento). Não dizem se está alagando agora, nem substituem o alerta da Defesa Civil.")
    else:
        st.warning("Nenhum mapa instalado ainda. Veja abaixo como instalar.")
    st.markdown("**Cobertura por cidade**")
    st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch", height=320)
    with st.expander("De onde vêm os mapas e como incluir mais cidades"):
        st.markdown(
            "**Sem arquivos pesados.** Os mapas são baixados direto das fontes oficiais pelo GitHub (workflow **Baixar áreas de risco**), "
            "já simplificados. Cada fonte fica registrada em `data/areas_risco/fontes.json`.\n\n"
            "**Fontes já configuradas:** setorização de risco geológico de Contagem (SGB/CPRM, serviço da prefeitura) e áreas de risco "
            "geológico de Belo Horizonte (portal de dados abertos da PBH).\n\n"
            "**Para incluir outra cidade:** rode o workflow com a ação *inspecionar* e a URL do serviço da prefeitura ou do SGB; "
            "ele lista camadas, campos e classes. Depois é só acrescentar uma entrada em `fontes.json`.\n\n"
            "Detalhes em `docs/AREAS_DE_RISCO.md`.")
