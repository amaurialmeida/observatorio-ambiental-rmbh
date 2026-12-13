"""DBSCAN, exposição de trajeto, GeoJSON de áreas, busca de rotas e as duas telas (tudo com dados simulados)."""
import json
import random
from datetime import date, datetime, timezone

import pytest
from streamlit.testing.v1 import AppTest

from conftest import RAIZ
from ormbh import geo_risco as geo
from ormbh import rotas as rt

HOJE = date(2026, 12, 12)


def quadrado(x0, y0, x1, y1):
    return {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}


# duas "cidades" lado a lado: A (oeste) e B (leste)
MALHAS = [{"municipio": "Cidade A", "geo": quadrado(-44.10, -20.00, -44.00, -19.90)},
          {"municipio": "Cidade B", "geo": quadrado(-44.00, -20.00, -43.90, -19.90)}]
INDICE = geo.indice_malhas(MALHAS)


def clima(a=0.0, b=0.0):
    return {"Cidade A": {"peso": a, "motivos": ["chuva prevista até amanhã: 60 mm/dia"] if a else []},
            "Cidade B": {"peso": b, "motivos": ["aviso do INMET: Chuvas Intensas (Perigo, vigente)"] if b else []}}


# ---------- DBSCAN ----------
def test_dbscan_separa_grupos_e_ruido():
    xy = [(0, 0), (100, 0), (0, 100), (5000, 5000), (5100, 5000), (5000, 5100), (20000, 20000)]
    assert geo.dbscan(xy, 300, 3) == [0, 0, 0, 1, 1, 1, -1]


def test_dbscan_minimo_e_vazio():
    assert geo.dbscan([(0, 0), (10, 0)], 50, 3) == [-1, -1]
    assert geo.dbscan([], 50, 3) == []


def test_borda_alcancada_por_nucleo_entra_no_grupo():
    # 3 pontos juntos formam núcleo; o 4º está só perto de um deles (ponto de borda)
    assert geo.dbscan([(0, 0), (50, 0), (0, 50), (250, 0)], 210, 3)[3] == 0


def test_agrupar_focos_com_coordenadas_reais():
    random.seed(3)
    a = [(-19.90 + random.random() * .01, -43.90 + random.random() * .01, 5.0) for _ in range(6)]
    b = [(-20.10 + random.random() * .01, -44.20 + random.random() * .01, None) for _ in range(4)]
    sozinho = [(-19.50, -43.50, 2.0)]
    grupos, ruido = geo.agrupar_focos(a + b + sozinho, eps_km=3, min_pts=3)
    assert [g["n"] for g in grupos] == [6, 4] and [g["id"] for g in grupos] == [1, 2] and len(ruido) == 1
    assert grupos[0]["frp_total"] == 30.0 and grupos[1]["frp_total"] is None
    assert abs(grupos[0]["centro"][0] + 19.895) < .01 and len(grupos[0]["casco"]) >= 4
    assert geo.agrupar_focos([], 3, 3) == ([], [])


def test_municipios_do_agrupamento():
    pts = [(-19.95, -44.05, 1.0)] * 3 + [(-19.95, -43.95, 1.0)]
    g = {"pontos": pts}
    assert geo.municipios_do_agrupamento(g, INDICE) == {"Cidade A": 3, "Cidade B": 1}
    assert geo.municipio_do_ponto(-30, -30, INDICE) is None


# ---------- clima ----------
def test_pesos_clima_usa_aviso_e_chuva_e_nao_inventa():
    from ormbh.risco import nivel_chuva
    chuva = {"Cidade A": {"dias": [(HOJE, 60.0, True), (date(2026, 12, 20), 90.0, True)]}, "Cidade B": {"dias": [(HOJE, 2.0, True)]}}
    r = geo.pesos_clima(["Cidade A", "Cidade B"], chuva, None, HOJE, nivel_chuva)
    assert r["Cidade A"]["peso"] > 0 and "chuva prevista" in r["Cidade A"]["motivos"][0]
    assert r["Cidade A"]["chuva_mm"] == 60.0  # só hoje e amanhã contam, não o dia 20
    assert r["Cidade B"]["peso"] == 0
    assert geo.pesos_clima(["Cidade A"], None, None, HOJE, nivel_chuva)["Cidade A"]["peso"] == 0  # sem fonte: não contribui


def test_pesos_clima_com_aviso_vigente_e_proximo():
    from datetime import datetime as dt
    av = [{"id": "1", "evento": "Chuvas Intensas", "grau": 2, "grau_nome": "Perigo", "inicio": dt(2026, 12, 12), "fim": None,
           "quando": "hoje", "encerrado": False, "codigos": ["310000"], "texto": ""},
          {"id": "2", "evento": "Tempestade", "grau": 3, "grau_nome": "Grande Perigo", "inicio": None, "fim": None,
           "quando": "futuro", "encerrado": False, "codigos": ["310001"], "texto": ""}]
    av[0]["codigos"], av[1]["codigos"] = ["310670"], ["311860"]  # Betim e Contagem
    r = geo.pesos_clima(["Betim", "Contagem"], None, av, HOJE, lambda mm: 0)
    assert round(r["Betim"]["peso"], 2) == 0.67 and r["Contagem"]["peso"] == 0.5  # grau 3 × metade (ainda não começou)


# ---------- áreas enviadas ----------
def _geojson(*feicoes):
    return json.dumps({"type": "FeatureCollection", "features": list(feicoes)}).encode()


def _f(geom, **props):
    return {"type": "Feature", "geometry": geom, "properties": props}


def test_ler_areas_valida():
    ok = _f(quadrado(-44.05, -19.97, -44.03, -19.95), nome="Córrego X", nivel=3)
    fora = _f(quadrado(-50, -10, -49, -9))
    ponto = _f({"type": "Point", "coordinates": [-44, -19.9]})
    areas, av = geo.ler_areas(_geojson(ok, fora, ponto))
    assert len(areas) == 1 and areas[0]["nome"] == "Córrego X" and areas[0]["nivel"] == 3
    assert any("fora da região" in a for a in av) and any("não são polígonos" in a for a in av)
    assert geo.ler_areas(b"isto nao e json")[0] == []
    assert geo.ler_areas(json.dumps({"type": "FeatureCollection", "features": []}).encode())[0] == []
    assert "5 MB" in geo.ler_areas(b" " * (geo.MAX_BYTES_GEOJSON + 1))[1][0]


# ---------- exposição ----------
ROTA_A = [(-44.09, -19.95), (-44.01, -19.95)]            # só na cidade A
ROTA_B = [(-44.09, -19.95), (-44.05, -19.92), (-44.01, -19.95)]


def test_rota_sem_camadas_tem_exposicao_zero():
    e = geo.exposicao(ROTA_A, INDICE, clima())
    assert e["indice"] == 0 and e["km_exposto"] == 0 and e["trechos"][0]["faixa"] == "sem exposição estimada"
    assert 8.0 < e["distancia_km"] < 8.9 and e["por_municipio"][0][0] == "Cidade A"


def test_clima_do_municipio_pesa_nos_trechos():
    e = geo.exposicao([(-44.05, -19.95), (-43.95, -19.95)], INDICE, clima(a=1.0, b=0.0))
    assert 45 < e["indice"] < 55  # metade da rota em A (peso 1), metade em B (peso 0)
    assert {t["faixa"] for t in e["trechos"]} == {"alta", "sem exposição estimada"}
    assert any("chuva prevista" in m for m in e["motivos"])


def test_area_sozinha_pesa_pouco_e_com_chuva_pesa_muito():
    area = [{"nome": "Beira do córrego", "geom": shape_q(-44.06, -19.96, -44.04, -19.94), "nivel": None}]
    seco = geo.exposicao(ROTA_A, INDICE, clima(0, 0), area)
    chuvoso = geo.exposicao(ROTA_A, INDICE, clima(1.0, 0), area)
    assert 0 < seco["indice"] < chuvoso["indice"]
    assert any("sem chuva ou aviso" in m for m in seco["motivos"]) and any("com chuva ou aviso" in m for m in chuvoso["motivos"])


def shape_q(*b):
    from shapely.geometry import box
    return box(*b)


def test_alternativa_que_desvia_da_area_tem_menor_indice():
    area = [{"nome": "Ponto de alagamento", "geom": shape_q(-44.06, -19.96, -44.04, -19.94), "nivel": 3}]
    rotas = [{"coords": ROTA_A, "dist_m": 8500, "dur_s": 600}, {"coords": ROTA_B, "dist_m": 9800, "dur_s": 700}]
    for r in rotas:
        r["exp"] = geo.exposicao(r["coords"], INDICE, clima(a=0.7), area)
    assert geo.melhor(rotas) == 1  # a rota que desvia vence, mesmo sendo mais longa
    assert rotas[0]["exp"]["indice"] > rotas[1]["exp"]["indice"]
    assert geo.melhor([]) is None


def test_empate_escolhe_a_mais_curta():
    r = [{"exp": {"indice": 10}, "dist_m": 900}, {"exp": {"indice": 10}, "dist_m": 800}]
    assert geo.melhor(r) == 1


def test_focos_perto_da_rota_pesam():
    grupo = {"id": 1, "casco": [(-44.052, -19.952), (-44.048, -19.952), (-44.048, -19.948), (-44.052, -19.948), (-44.052, -19.952)]}
    e = geo.exposicao(ROTA_A, INDICE, clima(), None, [grupo])
    assert e["indice"] > 0 and e["camadas_km"]["focos"] > 0 and any("focos de calor" in m for m in e["motivos"])


def test_rota_fora_das_malhas_nao_quebra():
    e = geo.exposicao([(-43.5, -19.5), (-43.4, -19.5)], INDICE, clima(1, 1))
    assert e["indice"] == 0 and e["por_municipio"][0][0] == "fora das malhas"


# ---------- rotas e busca ----------
class R:
    def __init__(self, j):
        self.j = j

    def raise_for_status(self):
        pass

    def json(self):
        return self.j


def test_ler_coordenada():
    assert rt.ler_coordenada("-19.92, -43.94") == (-19.92, -43.94)
    assert rt.ler_coordenada("-19,92 -43,94") == (-19.92, -43.94)
    assert rt.ler_coordenada("Hospital X") is None and rt.ler_coordenada("95, 10") is None


def test_geocodificar_e_erros():
    ach = rt.geocodificar("Hospital X", lambda *a, **k: R([{"display_name": "Hospital X, BH", "lat": "-19.9", "lon": "-43.9"}]))
    assert ach == [("Hospital X, BH", -19.9, -43.9)]
    assert rt.geocodificar("-19.9, -43.9")[0][1:] == (-19.9, -43.9)  # coordenada não chama a rede
    with pytest.raises(rt.ErroRota, match="Nenhum lugar"):
        rt.geocodificar("xyzxyz", lambda *a, **k: R([]))
    def cai(*a, **k):
        raise TimeoutError()
    with pytest.raises(rt.ErroRota, match="não respondeu"):
        rt.geocodificar("Hospital X", cai)
    with pytest.raises(rt.ErroRota):
        rt.geocodificar("ab")


def test_rotas_osrm():
    j = {"code": "Ok", "routes": [{"distance": 8500, "duration": 600, "geometry": {"coordinates": [[-44.09, -19.95], [-44.01, -19.95]]}},
                                   {"distance": 9800, "duration": 700, "geometry": {"coordinates": [[-44.09, -19.95], [-44.01, -19.95]]}}]}
    visto = {}
    def get(url, **k):
        visto["url"], visto["p"] = url, k["params"]
        return R(j)
    r = rt.rotas((-19.95, -44.09), (-19.95, -44.01), "De carro", get)
    assert len(r) == 2 and r[0]["dist_m"] == 8500 and r[0]["coords"][0] == (-44.09, -19.95)
    assert "-44.090000,-19.950000;-44.010000,-19.950000" in visto["url"] and visto["p"]["alternatives"] == "true"
    with pytest.raises(rt.ErroRota, match="Não encontrei caminho"):
        rt.rotas((0, 0), (1, 1), "A pé", lambda *a, **k: R({"code": "NoRoute", "routes": []}))
    with pytest.raises(rt.ErroRota, match="desconhecido"):
        rt.rotas((0, 0), (1, 1), "De foguete")


# ---------- telas ----------
def _tela(visao):
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Gestão de Riscos"
    at.session_state["visao_Gestão de Riscos"] = visao
    return at.run()


def test_tela_trajeto_abre_com_aviso_e_botao_desligado():
    at = _tela("Exposição de trajeto")
    assert not at.exception
    assert any("Estimativa de exposição, não garantia de segurança" in i.value for i in at.info)
    assert at.button(key="gr_calcular").disabled


def test_tela_trajeto_calcula_com_servicos_simulados(monkeypatch):
    import ormbh.malhas as malhas_mod
    import ormbh.paginas.gestao_geo as pg
    monkeypatch.setattr(pg, "carregar_malhas_50", lambda: MALHAS)
    monkeypatch.setattr(pg.rt, "geocodificar", lambda t, get=None: [(t, -19.95, -44.09 if t.startswith("A") else -44.01)])
    monkeypatch.setattr(pg.rt, "rotas", lambda o, d, p, get=None: [{"coords": ROTA_A, "dist_m": 8500, "dur_s": 600}, {"coords": ROTA_B, "dist_m": 9800, "dur_s": 700}])
    pg._busca.clear()
    at = _tela("Exposição de trajeto")
    at.radio(key="gr_origem_modo").set_value("Buscar endereço ou coordenadas").run()
    at.radio(key="gr_destino_modo").set_value("Buscar endereço ou coordenadas").run()
    at.text_input(key="gr_origem_txt").set_value("A origem")
    at.text_input(key="gr_destino_txt").set_value("B destino")
    at.run()
    at.button(key="gr_calcular").click().run()
    assert not at.exception, [e.value[:300] for e in at.exception]
    res = at.session_state["gr_trajeto"]
    assert len(res["rotas"]) == 2 and res["melhor"] in (0, 1)
    html = " ".join(m.value for m in at.markdown)
    assert "Rota 1" in html and "Por que esta rota" in html
    assert any("Índice de exposição" in m.label for m in at.metric)


def test_tela_trajeto_erro_de_rota_vira_mensagem(monkeypatch):
    import ormbh.paginas.gestao_geo as pg
    monkeypatch.setattr(pg.rt, "geocodificar", lambda t, get=None: [(t, -19.95, -44.0)])
    def cai(*a, **k):
        raise rt.ErroRota("O serviço de rotas não respondeu agora (TimeoutError). Tente de novo em alguns minutos.")
    monkeypatch.setattr(pg.rt, "rotas", cai)
    pg._busca.clear()
    at = _tela("Exposição de trajeto")
    at.radio(key="gr_origem_modo").set_value("Buscar endereço ou coordenadas").run()
    at.radio(key="gr_destino_modo").set_value("Buscar endereço ou coordenadas").run()
    at.text_input(key="gr_origem_txt").set_value("Aqui")
    at.text_input(key="gr_destino_txt").set_value("Ali")
    at.run()
    at.button(key="gr_calcular").click().run()
    assert not at.exception and any("serviço de rotas não respondeu" in e.value for e in at.error)


def test_tela_dbscan_sem_chave_avisa():
    at = _tela("Focos agrupados (DBSCAN)")
    assert not at.exception
    assert any("FIRMS_MAP_KEY" in w.value for w in at.warning)


def test_tela_dbscan_com_focos(monkeypatch):
    import ormbh.paginas.gestao_geo as pg
    random.seed(5)
    pts = [(-19.90 + random.random() * .01, -43.90 + random.random() * .01, 4.0) for _ in range(5)] + [(-19.5, -43.5, 1.0)]
    monkeypatch.setattr(pg, "chave_firms", lambda: "chave")
    monkeypatch.setattr(pg, "focos_pontos_cache", lambda c: pts)
    monkeypatch.setattr(pg, "carregar_malhas_50", lambda: [])
    at = _tela("Focos agrupados (DBSCAN)")
    assert not at.exception, [e.value[:300] for e in at.exception]
    valores = {m.label: m.value for m in at.metric}
    assert valores["Focos nas últimas 48 h"] == "6" and valores["Grupos encontrados"] == "1" and valores["Focos isolados"] == "1"


def test_pontos_de_referencia_sao_validos():
    from ormbh import pontos_referencia as pr
    nomes = [pr.rotulo(p) for p in pr.PONTOS]
    assert len(nomes) == len(set(nomes)) >= 40
    for cidade, nome, lat, lon, grupo in pr.PONTOS:
        assert -20.3 < lat < -19.4 and -44.5 < lon < -43.6, nome
        assert grupo in pr.GRUPOS
    assert any("Savassi" in n for n in nomes) and any("Mineirão" in n for n in nomes)


def test_busca_tenta_de_novo_com_minas_gerais():
    chamadas = []

    class R:
        def __init__(self, dados): self.dados = dados
        def raise_for_status(self): pass
        def json(self): return self.dados

    def get(url, params=None, **k):
        chamadas.append(params["q"])
        return R([] if len(chamadas) == 1 else [{"display_name": "Rua X, BH", "lat": "-19.9", "lon": "-43.9"}])
    r = rt.geocodificar("Rua X", get)
    assert chamadas == ["Rua X", "Rua X, Minas Gerais"] and r[0][1] == -19.9


def test_escolher_ponto_da_lista_libera_o_calculo():
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Gestão de Riscos"
    at.run()
    at.segmented_control[0].set_value("Exposição de trajeto").run() if at.segmented_control else None
    sel = [x for x in at.selectbox if x.key in ("gr_origem_lista", "gr_destino_lista")]
    assert len(sel) == 2
    sel[0].set_value(0).run()
    at.selectbox(key="gr_destino_lista").set_value(3).run()
    assert not at.button(key="gr_calcular").disabled
