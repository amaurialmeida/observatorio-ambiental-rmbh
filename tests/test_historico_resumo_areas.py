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
