"""Histórico de risco, resumo diário em PDF, visualizador de PDF e mapas de áreas de risco."""
import json
from datetime import date, datetime, timezone
from io import BytesIO

import pytest
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

from conftest import RAIZ
from ormbh import areas_risco as ar
from ormbh import alertas, historico, pdf_visualizar, relatorio, risco
from ormbh.config import MUNICIPIOS_TODOS

NOMES = sorted(MUNICIPIOS_TODOS.values())


def _dados():
    return risco.buscar_chuva(), risco.buscar_dengue(), risco.buscar_ar(), None, alertas.buscar_avisos()


def _texto(pdf):
    return " ".join(p.extract_text() for p in PdfReader(BytesIO(pdf)).pages)


# ------------------------------------------------------------------ histórico
def test_historico_grava_sem_duplicar_e_deixa_fonte_ausente_em_branco(tmp_path):
    chuva, dengue, ar_, focos, avisos = _dados()
    arq = tmp_path / "r.csv"
    historico.gravar(historico.linhas_do_dia(date(2026, 12, 10), NOMES, chuva, dengue, ar_, focos, avisos), arq)
    n = historico.gravar(historico.linhas_do_dia(date(2026, 12, 10), NOMES, chuva, dengue, ar_, focos, avisos), arq)
    assert n == 50
    df = historico.carregar(arq)
    assert len(df) == 50 and df["focos_48h"].isna().all()           # focos sem fonte: vazio, não zero
    assert df["chuva_max_mm"].notna().all()
    # fonte de chuva fora do ar: campo vazio, prioridade vem das outras
    historico.gravar(historico.linhas_do_dia(date(2026, 12, 11), NOMES, None, dengue, ar_, focos, avisos), arq)
    df = historico.carregar(arq)
    assert df[df["data"] == date(2026, 12, 11)]["chuva_max_mm"].isna().all()
    assert len(df) == 100


def test_historico_mudancas_e_contagem(tmp_path):
    arq = tmp_path / "r.csv"
    base = {"municipio": "Betim"}
    def linha(dia, mun, pr):
        return {"data": dia, "municipio": mun, "prioridade": pr}
    historico.gravar([linha("2026-12-10", "Betim", 1), linha("2026-12-10", "Contagem", 3), linha("2026-12-10", "Sabará", "")], arq)
    assert historico.mudancas(historico.carregar(arq)) is None   # um dia só
    historico.gravar([linha("2026-12-11", "Betim", 3), linha("2026-12-11", "Contagem", 2), linha("2026-12-11", "Sabará", 1)], arq)
    df = historico.carregar(arq)
    ant, atu, sobe, desce = historico.mudancas(df)
    assert (ant, atu) == (date(2026, 12, 10), date(2026, 12, 11))
    assert sobe == [("Betim", 1, 3)] and desce == [("Contagem", 3, 2)]    # Sabará não tinha dado ontem: não compara
    c = historico.contagem_por_dia(df)
    assert list(c["Sem dado"]) == [1, 0] and list(c["Crítico"]) == [1, 1]


# ------------------------------------------------------------------ resumo em PDF
def test_resumo_diario_pdf_tem_o_essencial_e_nao_inventa():
    chuva, dengue, ar_, focos, avisos = _dados()
    mud = (date(2026, 12, 10), date(2026, 12, 11), [("Betim", 1, 3)], [])
    pdf = relatorio.pdf_resumo_diario(NOMES, chuva, dengue, ar_, focos, avisos, {}, mud)
    t = _texto(pdf)
    for trecho in ("Resumo diário", "Panorama", "Subiram de nível", "Betim (Atenção → Crítico)", "Avisos do INMET", "não traz dados pessoais", "199"):
        assert trecho in t, trecho
    assert "None" not in t
    sem = relatorio.pdf_resumo_diario(NOMES, None, None, None, None, None, {})
    t2 = _texto(sem)
    assert "indisponível" in t2 and "Ainda não há dois dias" in t2 and "None" not in t2


def test_visualizador_gera_png_e_nao_quebra_com_lixo():
    pdf = relatorio.pdf_resumo_diario(NOMES, None, None, None, None, None, {})
    imgs = pdf_visualizar.paginas_png(pdf)
    assert imgs and imgs[0][:8] == b"\x89PNG\r\n\x1a\n"
    assert pdf_visualizar.paginas_png(b"isto nao e pdf") == []


def test_rotina_diaria_grava_e_poda(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("rotina", RAIZ / "scripts" / "rotina_diaria.py")
    rot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rot)
    chuva, dengue, ar_, focos, avisos = _dados()
    dados = dict(chuva=chuva, dengue=dengue, ar=ar_, focos=None, avisos=avisos)
    ok = {"chuva": True, "dengue": True, "ar": True, "focos": False, "avisos_inmet": True}
    pasta = tmp_path / "data" / "resumo"
    pasta.mkdir(parents=True)
    for i in range(1, 21):
        (pasta / f"2026-11-{i:02d}.pdf").write_bytes(b"x")
    assert rot.executar(dados, ok, tmp_path, datetime(2026, 12, 12, 8, 30, tzinfo=timezone.utc)) is True
    assert (pasta / "resumo_diario.pdf").read_bytes()[:4] == b"%PDF" and (pasta / "2026-12-12.pdf").exists()
    assert len(list(pasta.glob("????-??-??.pdf"))) == rot.GUARDAR_DIAS
    meta = json.loads((pasta / "meta.json").read_text(encoding="utf-8"))
    assert meta["dia"] == "2026-12-12" and meta["fontes_ok"]["focos"] is False
    assert len(historico.carregar(tmp_path / "data" / "historico" / "risco.csv")) == 50
    # nenhuma fonte respondeu: não grava nada
    vazio = tmp_path / "vazio"
    assert rot.executar({k: None for k in dados}, {k: False for k in ok}, vazio) is False
    assert not (vazio / "data").exists()


# ------------------------------------------------------------------ áreas de risco
def _geojson(x0=-44.20, y0=-19.98, d=0.01, nivel=3):
    anel = [[x0, y0], [x0 + d, y0], [x0 + d, y0 + d], [x0, y0 + d], [x0, y0]]
    return json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [anel]}, "properties": {"nivel": nivel, "nome": "Córrego X"}}]})


def test_catalogo_cobertura_e_arquivo_ausente(tmp_path):
    (tmp_path / "betim.geojson").write_text(_geojson(), encoding="utf-8")
    (tmp_path / "catalogo.json").write_text(json.dumps([
        {"arquivo": "betim.geojson", "nome": "Carta de Betim", "ano": "2015", "tipo": "suscetibilidade", "municipios": ["Betim"]},
        {"arquivo": "../fora.geojson", "nome": "Sumiu", "municipios": ["Contagem"]},
        {"arquivo": "sem_municipio.geojson"}, "lixo"]), encoding="utf-8")
    areas, cat, avisos = ar.carregar(tmp_path)
    assert len(areas) == 1 and areas[0]["fonte"] == "Carta de Betim" and areas[0]["nivel"] == 3
    assert len(cat) == 1 and any("não encontrado" in a for a in avisos)
    linhas = ar.cobertura(cat, NOMES)
    assert ar.resumo_cobertura(linhas) == (1, 50)
    assert next(l for l in linhas if l["Município"] == "Contagem")["Situação"] == "sem mapa"
    assert ar.carregar(tmp_path / "nao_existe")[1] == []


def test_importador_geojson_e_shapefile_utm(tmp_path):
    pytest.importorskip("shapefile")
    import importlib.util
    import pyproj
    import shapefile
    spec = importlib.util.spec_from_file_location("imp", RAIZ / "scripts" / "importar_areas_risco.py")
    imp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(imp)
    to_utm = pyproj.Transformer.from_crs(4326, 31983, always_xy=True)
    x, y = to_utm.transform(-43.94, -19.92)
    w = shapefile.Writer(str(tmp_path / "risco"), shapeType=shapefile.POLYGON)
    w.field("CLASSE", "C", 20)
    for cls, dx in (("Alta", 0), ("Média", 500), ("Baixa", 1000), ("Outra", 1500)):
        w.record(cls)
        w.poly([[[x + dx, y], [x + dx + 300, y], [x + dx + 300, y + 300], [x + dx, y + 300], [x + dx, y]]])
    w.close()
    (tmp_path / "risco.prj").write_text(pyproj.CRS.from_epsg(31983).to_wkt(), encoding="utf-8")
    feic, crs = imp.ler_entrada(tmp_path / "risco.shp")
    gj, est = imp.converter(feic, crs, "CLASSE", {"alta": 3, "média": 2, "baixa": 1}, None)
    assert est["gravadas"] == 3 and est["sem_classe"] == 1       # classe não mapeada é descartada, nunca chutada
    xs = [c[0] for f in gj["features"] for c in f["geometry"]["coordinates"][0]]
    assert all(-43.96 < v < -43.90 for v in xs)                 # reprojetou para graus
    assert sorted(f["properties"]["nivel"] for f in gj["features"]) == [1, 2, 3]
    # fluxo completo pela linha de comando
    saida = tmp_path / "areas"
    rc = imp.principal([str(tmp_path / "risco.shp"), "--nome", "Teste BH", "--orgao", "Teste", "--ano", "2026", "--tipo", "inundação",
                        "--municipio", "Belo Horizonte", "--campo", "CLASSE", "--mapa", "Alta=3,Média=2,Baixa=1", "--saida", str(saida)])
    assert rc == 0
    areas, cat, av = ar.carregar(saida)
    assert len(areas) == 3 and cat[0]["municipios"] == ["Belo Horizonte"] and not av
    with pytest.raises(SystemExit):                              # sem CRS conhecido não adivinha
        imp.converter(feic, None, "CLASSE", {"alta": 3}, None)


def test_perto_da_rota_filtra():
    from ormbh import geo_risco as geo
    a, _ = geo.ler_areas(_geojson(-44.20, -19.98))
    longe, _ = geo.ler_areas(_geojson(-43.00, -19.00))
    rota = [[(-44.19, -19.97), (-44.15, -19.95)]]
    assert len(geo.perto_da_rota(a + longe, rota)) == 1


# ------------------------------------------------------------------ telas
def test_telas_novas_abrem_e_resumo_mostra_pdf_da_rotina(tmp_path, monkeypatch):
    from ormbh.paginas import resumo_diario as rd
    pdf = relatorio.pdf_resumo_diario(NOMES, None, None, None, None, None, {})
    (tmp_path / "resumo_diario.pdf").write_bytes(pdf)
    (tmp_path / "meta.json").write_text(json.dumps({"gerado_em": datetime.now(timezone.utc).isoformat(), "dia": "2026-12-12",
                                                    "fontes_ok": {"chuva": True, "focos": False}}), encoding="utf-8")
    monkeypatch.setattr(rd, "PASTA", tmp_path)
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Relatórios"
    at.run()
    at.segmented_control[0].set_value("Resumo diário").run()
    assert not at.exception
    assert len(at.get("imgdata")) >= 1 or "Resumo da rotina automática" in " ".join(c.value for c in at.caption)
    assert not [e for e in at.error]


# ------------------------------------------------------------------ download das áreas (sem rede)
def _modulo_baixar():
    import importlib.util
    spec = importlib.util.spec_from_file_location("baixar", RAIZ / "scripts" / "baixar_areas_risco.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _feicao(x0, y0, grau, d=0.002):
    anel = [[x0, y0], [x0 + d, y0], [x0 + d, y0 + d], [x0, y0 + d], [x0, y0]]
    return {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [anel]}, "properties": {"grau_risco": grau, "local": f"Vila {grau}"}}


class _R:
    def __init__(self, dados=None, texto=""):
        self.dados, self.texto = dados, texto
    def raise_for_status(self): pass
    def json(self): return self.dados
    def iter_content(self, n): yield self.texto.encode("utf-8")


def test_baixar_arcgis_pagina_mapeia_classes_e_descarta_desconhecidas(tmp_path):
    b = _modulo_baixar()
    todas = [_feicao(-44.05 + i * 0.003, -19.93, "Alto") for i in range(5)] + [_feicao(-44.0, -19.9, "Muito Alto"), _feicao(-44.0, -19.91, "Médio"), _feicao(-44.0, -19.92, "Zumbi")]
    chamadas = []

    def get(url, params=None, **k):
        chamadas.append(params["resultOffset"])
        lote = todas[params["resultOffset"]: params["resultOffset"] + params["resultRecordCount"]]
        return _R({"type": "FeatureCollection", "features": lote, "exceededTransferLimit": len(lote) == params["resultRecordCount"]})
    fonte = {"id": "teste-x", "nome": "Teste X", "orgao": "Órgão", "tipo": "suscetibilidade", "municipios": ["Contagem"], "tipo_fonte": "arcgis",
             "url": "https://exemplo/FeatureServer/0", "campo_classe": "grau_risco", "campo_nome": "local",
             "mapa": {"Médio": 2, "Alto": 3, "Muito Alto": 3}}
    b.feicoes_arcgis.__defaults__ = ("1=1", get, 3, 60)          # páginas de 3 para forçar a paginação
    res = b.baixar([fonte], get, tmp_path)
    f, r, erro = res[0]
    assert erro is None and r["gravadas"] == 7 and r["sem_classe"] == 1 and chamadas == [0, 3, 6]
    areas, cat, av = ar.carregar(tmp_path)
    assert len(areas) == 7 and sorted({a["nivel"] for a in areas}) == [2, 3] and cat[0]["municipios"] == ["Contagem"]
    rel = b.relatorio(res)
    assert "Zumbi" in rel and "ok" in rel


def test_baixar_falha_mantem_arquivo_anterior_e_rejeita_crs_errado(tmp_path):
    b = _modulo_baixar()
    fonte = {"id": "bh", "nome": "BH", "orgao": "PBH", "tipo": "deslizamento", "municipios": ["Belo Horizonte"], "tipo_fonte": "csv_wkt",
             "url": "https://exemplo/x.csv", "campo_geom": "GEOMETRIA", "crs": "EPSG:31983", "campo_classe": "RISCO", "mapa": {"Alto": 3}}
    import pyproj
    x, y = pyproj.Transformer.from_crs(4326, 31983, always_xy=True).transform(-43.94, -19.92)
    wkt = f"POLYGON(({x} {y},{x + 200} {y},{x + 200} {y + 200},{x} {y + 200},{x} {y}))"
    csv_ok = f'ID;RISCO;GEOMETRIA\n1;Alto;"{wkt}"\n'
    res = b.baixar([fonte], lambda *a, **k: _R(texto=csv_ok), tmp_path)
    assert res[0][2] is None, res[0][2]
    antes = (tmp_path / "bh.geojson").read_text(encoding="utf-8")
    # fonte cai: o arquivo anterior fica como estava
    def get_falha(*a, **k):
        raise ConnectionError("fora do ar")
    res = b.baixar([fonte], get_falha, tmp_path)
    assert res[0][1] is None and "ConnectionError" in res[0][2]
    assert (tmp_path / "bh.geojson").read_text(encoding="utf-8") == antes
    # CRS errado (graus lidos como UTM) cai fora da região e NÃO é gravado
    errado = dict(fonte, id="errado", crs="EPSG:4326")
    csv_utm = f'ID;RISCO;GEOMETRIA\n1;Alto;"{wkt}"\n'
    res = b.baixar([errado], lambda *a, **k: _R(texto=csv_utm), tmp_path)
    assert res[0][2] and not (tmp_path / "errado.geojson").exists()


def test_inspecionar_lista_camadas_campos_e_valores():
    b = _modulo_baixar()
    def get(url, params=None, **k):
        p = params or {}
        if url.endswith("/0/query"):
            if p.get("returnCountOnly"):
                return _R({"count": 42})
            return _R({"features": [{"attributes": {"grau_risco": "Alto"}}, {"attributes": {"grau_risco": "Baixo"}}]})
        if url.endswith("/0"):
            return _R({"geometryType": "esriGeometryPolygon", "maxRecordCount": 2000, "fields": [{"name": "grau_risco"}, {"name": "munic"}]})
        return _R({"layers": [{"id": 0, "name": "Setores"}], "capabilities": "Map,Query"})
    t = b.inspecionar("https://exemplo/MapServer", get)
    assert "Setores" in t and "42 feições" in t and "grau_risco" in t and "Alto, Baixo" in t


def test_filtro_separa_inundacao_de_escorregamento(tmp_path):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import baixar_areas_risco as b
    poly = {"type": "Polygon", "coordinates": [[[-43.95, -19.93], [-43.94, -19.93], [-43.94, -19.92], [-43.95, -19.92], [-43.95, -19.93]]]}
    feicoes = [{"type": "Feature", "geometry": poly, "properties": {"TIPO": "RISCO INUNDAÇÕES"}},
               {"type": "Feature", "geometry": poly, "properties": {"TIPO": "RISCO DE EROSÃO E ASSOREAMENTO"}}]
    b.feicoes_arcgis = lambda *a, **k: feicoes
    fonte = {"id": "t-inund", "nome": "T", "orgao": "O", "tipo": "inundação", "municipios": ["Belo Horizonte"], "tipo_fonte": "arcgis",
             "url": "http://x/0", "filtro": {"campo": "TIPO", "valores": ["RISCO INUNDAÇÕES"]}}
    r = b.processar(fonte, pasta=tmp_path)
    assert r["gravadas"] == 1 and "TIPO" in r["colunas"]
