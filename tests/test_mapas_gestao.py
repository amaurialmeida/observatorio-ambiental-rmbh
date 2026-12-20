"""Os três mapas da Gestão de Riscos precisam mostrar conteúdo (Leaflet), não só pontos cinzas."""
import random
from pathlib import Path

from shapely.geometry import Polygon
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]


def _tela(visao):
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Gestão de Riscos"
    at.session_state["visao_Gestão de Riscos"] = visao
    return at.run()


def test_mapa_base_tem_camadas_e_enquadra_pontos():
    import folium
    from ormbh.mapa_base import novo_mapa, rotulo_html
    m = novo_mapa([-20.0, -19.8], [-44.1, -43.9])
    folium.Marker([-19.9, -44.0], icon=rotulo_html("Betim")).add_to(m)
    h = m.get_root().render()
    assert "Esri World Imagery" in h and "OpenStreetMap" in h and "Betim" in h


def test_focos_no_mapa_tem_pontos_com_cor(monkeypatch):
    import ormbh.paginas.gestao_geo as pg
    random.seed(5)
    pts = [(-19.90 + random.random() * .01, -43.90 + random.random() * .01, 4.0) for _ in range(5)] + [(-19.5, -43.5, 1.0)]
    monkeypatch.setattr(pg, "chave_firms", lambda: "chave")
    monkeypatch.setattr(pg, "focos_pontos_cache", lambda c: pts)
    monkeypatch.setattr(pg, "carregar_malhas_50", lambda: [])
    html = {}
    from ormbh import mapa_base
    orig = mapa_base.mostrar
    monkeypatch.setattr(mapa_base, "mostrar", lambda m, key, altura=460: html.update(h=m.get_root().render()) or orig(m, key, altura))
    at = _tela("Focos agrupados (DBSCAN)")
    assert not at.exception, [e.value[:300] for e in at.exception]
    assert "#d63a2f" in html["h"] and "#f08c32" in html["h"] and "Foco isolado" in html["h"]


def test_areas_no_mapa_com_poligonos_e_resumo(monkeypatch):
    import ormbh.paginas.gestao_geo as pg
    g = Polygon([(-44.10, -19.95), (-44.09, -19.95), (-44.09, -19.94), (-44.10, -19.94)])
    areas = [{"geom": g, "nivel": 3, "nome": "Morro Teste", "fonte": "SGB", "municipios": ["Betim"]},
             {"geom": g, "nivel": None, "nome": "Sem classe", "fonte": "SGB", "municipios": ["Contagem"]}]
    cat = [{"arquivo": "sgb.geojson", "nome": "SGB teste", "orgao": "SGB", "ano": 2024, "tipo": "geológico", "municipios": ["Betim", "Contagem"], "url": ""}]
    monkeypatch.setattr(pg, "_areas_instaladas", lambda: (areas, cat, []))
    html = {}
    from ormbh import mapa_base
    orig = mapa_base.mostrar
    monkeypatch.setattr(mapa_base, "mostrar", lambda m, key, altura=460: html.update(h=m.get_root().render()) or orig(m, key, altura))
    at = _tela("Áreas de risco")
    assert not at.exception, [e.value[:300] for e in at.exception]
    assert "Morro Teste" in html["h"] and "#d63a2f" in html["h"] and "#5b8fd6" in html["h"]
    assert any(len(d.value) == 2 for d in at.dataframe if "Município" in d.value.columns)


def test_menu_mostra_os_novos_nomes_e_icones_que_rodam_no_windows_10():
    from ormbh import navegacao as nv
    rot = {n: nv._rotulo(n) for n in nv.SECOES}
    assert "Painel de Risco Integrado" in rot["Risco & Vulnerabilidade"]
    assert "Preparação & Resposta" in rot["Gestão de Riscos"]
    assert "Olhar de Satélite" in rot["Focos de Risco & Desmatamento"] and "🛰" in rot["Focos de Risco & Desmatamento"]
    assert "Chuva, Calor & Tempo Real" in rot["Clima & Recursos Hídricos"] and "🌦" in rot["Clima & Recursos Hídricos"]
    assert "Monitor El Niño 2026-27" in rot["Previsão El Niño"]
    assert "Boletins & Relatórios" in rot["Relatórios"]
    assert "Painel Geral" in rot["Painel Geral"] and "Configurações" in rot["Configurações"]


def test_tabela_dos_municipios_tem_titulos_em_portugues():
    import pandas as pd
    from ormbh.tabela_bonita import renomear, tabela_html
    df = pd.DataFrame({"hex_id": ["H1"], "municipio": ["Betim"], "recorte": ["RMBH"], "populacao_2022": [411846.0], "pib_per_capita": [127752.4244]})
    h = tabela_html(df)
    assert "População (Censo 2022)" in h and "411.846" in h and "127.752" in h and "populacao_2022" not in h
    assert list(renomear(df).columns)[3] == "População (Censo 2022)"


def test_informado_botao_enviar_abre_aviso_sem_enviar_nada():
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Análise de Dados"
    at.run()
    at.segmented_control[0].set_value("Informado pelo município").run()
    assert not at.exception, [e.value[:300] for e in at.exception]
    botao = at.button(key="informado_enviar")
    assert botao.label.startswith("Enviar formulário de ")
    botao.click().run()
    assert not at.exception, [e.value[:300] for e in at.exception]
    texto = " ".join(m.value for m in at.markdown)
    assert "estudando maneiras" in texto and "de forma segura" in texto


def test_indicadores_e_urbano_sem_nomes_de_variavel():
    for visao in ("Indicadores Municipais", "Observatório Urbano"):
        at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
        at.session_state["nav_principal"] = "Análise de Dados"
        at.run()
        at.segmented_control[0].set_value(visao).run()
        assert not at.exception, [e.value[:300] for e in at.exception]
        texto = " ".join(m.value for m in at.markdown)
        assert "populacao_2022" not in texto and "pib_total_mil_reais" not in texto and "vab_agropecuaria" not in texto


def test_busca_de_municipio_no_monitoramento_territorial():
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Monitoramento Territorial"
    at.session_state["visao_Monitoramento Territorial"] = "Mapa Hexagonal"
    at.run()
    assert not at.exception, [e.value[:300] for e in at.exception]
    caixa = at.selectbox(key="municipio_perfil_hex")
    assert "Buscar município" in caixa.label and "Pedro Leopoldo" in caixa.options
    caixa.select("Pedro Leopoldo").run()
    assert not at.exception, [e.value[:300] for e in at.exception]
    assert at.session_state["municipio_perfil_hex"] == "Pedro Leopoldo"
