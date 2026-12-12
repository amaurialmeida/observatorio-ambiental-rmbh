"""Quilombolas, indígenas (SIDRA simulado), desastres (CSV do Atlas simulado) e inspeção do MapBiomas (xlsx simulado)."""
import io

import pytest

from ormbh import atlas_desastres, mapbiomas_inspecao, oficial_grupos

COD = {"Betim": "3106705", "Contagem": "3118601", "Belo Horizonte": "3106200"}


class R:
    def __init__(self, j=None, texto="", conteudo=b""):
        self.j, self.text, self._c = j, texto, conteudo

    def raise_for_status(self):
        pass

    def json(self):
        return self.j

    def iter_content(self, n):
        for i in range(0, len(self._c), n):
            yield self._c[i:i + n]


def tot(i):
    return {"id": i, "nome": "Total"}


def _meta(tab):
    base = {"nome": f"tabela {tab}", "periodicidade": {"fim": 2022}, "nivelTerritorial": {"Administrativo": ["N6"]}}
    if tab == "10089":  # grupo como categoria de classificação
        return {**base, "variaveis": [{"id": 93, "nome": "População residente"}],
                "classificacoes": [{"id": "86", "nome": "Condição de quilombola", "categorias": [tot(1), {"id": 2, "nome": "Quilombola"}]}]}
    if tab == "9605":  # indígenas: cor ou raça
        return {**base, "variaveis": [{"id": 93, "nome": "Pessoas residentes"}],
                "classificacoes": [{"id": "86", "nome": "Cor ou raça", "categorias": [tot(1), {"id": 2, "nome": "Branca"}, {"id": 5, "nome": "Indígena"}]}]}
    raise AssertionError(tab)


def _serie(vals):
    return [{"resultados": [{"series": [{"localidade": {"id": c}, "serie": {"2022": str(v)}} for c, v in vals.items()]}]}]


def fake(url, **k):
    if url.rstrip("/").endswith("/agregados"):
        return R([{"pesquisa": "Censo", "agregados": [{"id": "10089", "nome": "População residente, total e quilombola"},
                                                      {"id": "9605", "nome": "Pessoas por cor ou raça indígena"}]}])
    if url.endswith("/metadados"):
        return R(_meta(url.split("/")[-2]))
    tab = url.split("/agregados/")[1].split("/")[0]
    total = {"3106705": 1000.0, "3118601": 2000.0, "3106200": 5000.0}
    pct = {"10089": {"3106705": 0.0, "3118601": 1.0, "3106200": 0.5}, "9605": {"3106705": 0.2, "3118601": 0.3, "3106200": 0.4}}[tab]
    grupo = "[2]" in url if tab == "10089" else "[5]" in url
    return R(_serie({c: (total[c] * pct[c] / 100 if grupo else total[c]) for c in total}))


def _fichas(quilombolas, indigenas):
    return {n: {"quilombolas": quilombolas[n], "indigenas": indigenas[n], "desastres": 0} for n in COD}


def test_quilombolas_e_indigenas_batem_e_apontam_divergencia():
    fichas = _fichas({"Betim": 0, "Contagem": 1.0, "Belo Horizonte": 2.5}, {"Betim": 0.2, "Contagem": 0.3, "Belo Horizonte": 0.4})
    res, dump = oficial_grupos.executar(fichas, COD, fake)
    por = {r["chave"]: r for r in res}
    assert por["indigenas"]["motivo"] is None and por["indigenas"]["comparados"] == 3 and por["indigenas"]["divergentes"] == []
    q = por["quilombolas"]
    assert q["motivo"] is None and q["tabela"] == "10089"
    assert [d[0] for d in q["divergentes"]] == ["Belo Horizonte"]  # ficha 2,5% contra 0,5% no Censo


def test_nao_confere_quando_nada_reproduz():
    fichas = _fichas({n: 9.0 for n in COD}, {n: 9.0 for n in COD})
    res, _ = oficial_grupos.executar(fichas, COD, fake)
    assert all(r["motivo"] and "0,5 ponto" in r["motivo"] for r in res)


def test_catalogo_fora_do_ar_nao_derruba():
    def cai(url, **k):
        if url.rstrip("/").endswith("/agregados"):
            raise ConnectionError()
        return fake(url, **k)
    res, _ = oficial_grupos.executar(_fichas({n: 0 for n in COD}, {n: 0.2 for n in COD}), COD, cai)
    assert len(res) == 2  # as tabelas fixas ainda são tentadas


# ---------- Atlas Digital ----------
CSV = ("Protocolo;Cod_IBGE;Nome_Municipio;Sigla_UF;Data_Evento;Descricao_Tipologia\n"
       "1;3106705;Betim;MG;10/01/2024;Chuvas\n"
       "2;3106705;Betim;MG;05/02/2022;Chuvas\n"
       "3;3106705;Betim;MG;05/02/2005;Chuvas\n"
       "4;3118601;Contagem;MG;01/03/2020;Estiagem\n"
       "5;3550308;São Paulo;SP;01/03/2020;Chuvas\n").encode("latin-1")


def test_atlas_detecta_colunas_e_escolhe_a_janela():
    cols = ["Protocolo", "Cod_IBGE", "Nome_Municipio", "Sigla_UF", "Data_Evento", "Descricao_Tipologia"]
    det = atlas_desastres.detectar_colunas(cols)
    assert det["codigo"] == "Cod_IBGE" and det["municipio"] == "Nome_Municipio" and det["data"] == "Data_Evento" and det["uf"] == "Sigla_UF"
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as f:
        f.write(CSV)
    df, diag = atlas_desastres.carregar(f.name, {c: n for n, c in COD.items()}, list(COD))
    assert diag["linhas"] == 5 and len(df) == 4  # a linha de São Paulo fica de fora
    cont, ultimo = atlas_desastres.contagens_por_janela(df, list(COD))
    assert ultimo == 2024 and cont["tudo (desde 1991)"]["Betim"] == 3 and cont["últimos 5 anos"]["Betim"] == 2
    fichas = {"Betim": {"desastres": 3}, "Contagem": {"desastres": 1}, "Belo Horizonte": {"desastres": 4}}
    r = atlas_desastres.comparar(fichas, cont, ultimo, diag)
    assert r["motivo"] is None and r["categorias"] == "tudo (desde 1991)"
    assert [d[0] for d in r["divergentes"]] == ["Belo Horizonte"]  # ficha 4, arquivo 0


def test_atlas_sem_colunas_conhecidas(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("a;b;c\n1;2;3\n", encoding="utf-8")
    df, diag = atlas_desastres.carregar(str(p), {"3106705": "Betim"}, ["Betim"])
    assert df is None and diag["colunas"] == ["a", "b", "c"]


def test_atlas_descobre_o_link_na_pagina():
    html = '<a href="/arquivos/2026/BD_Atlas_1991_2025_Consolidado.csv">csv</a><a href="/arquivos/x.xlsx">x</a>'
    assert atlas_desastres.descobrir_url(lambda *a, **k: R(texto=html)).endswith("BD_Atlas_1991_2025_Consolidado.csv")
    def cai(*a, **k):
        raise ConnectionError()
    assert atlas_desastres.descobrir_url(cai) == atlas_desastres.URL_CONHECIDA


# ---------- MapBiomas ----------
def _xlsx():
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "COVERAGE_11"
    ws.append(["biome", "state", "municipality", "geo_code", "class", "1985", "2024"])
    ws.append(["Cerrado", "MG", "Betim", 3106705, "Forest Formation", 1.5, 2.5])
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def test_mapbiomas_acha_e_descreve_o_arquivo_municipal():
    html = ('<a href="/wp/MAPBIOMAS_BRAZIL-COVERAGE_STATISTIC_COL.11-MUNICIPALITY.xlsx">m</a>'
            '<a href="/wp/MAPBIOMAS-BRAZIL-IRRIGATION-SYSTEMS-MUNICIPALITY-COLLECTION_11.xlsx">i</a>')

    def get(url, **k):
        return R(texto=html, conteudo=_xlsx()) if url.endswith("estatisticas/") else R(conteudo=_xlsx())
    texto = mapbiomas_inspecao.inspecionar(get)
    assert "COVERAGE_11" in texto and "Forest Formation" in texto and "IRRIGATION" not in texto.split("##")[1]


def test_mapbiomas_sem_arquivo_municipal_avisa():
    texto = mapbiomas_inspecao.inspecionar(lambda *a, **k: R(texto='<a href="/a/BIOME_STATE.xlsx">x</a>'))
    assert "Nenhum arquivo de cobertura por município" in texto


def test_relatorio_e_csv_sao_gravados(tmp_path):
    from scripts import conferir_fontes_originais as s
    fichas = _fichas({"Betim": 0, "Contagem": 1.0, "Belo Horizonte": 2.5}, {n: 0.2 for n in COD})
    res, _ = oficial_grupos.executar(fichas, COD, fake)
    s.escrever(res, {"linhas": 5, "separador": ";", "codificacao": "utf-8", "colunas": ["a"], "detectadas": {}, "amostra": []}, tmp_path)
    md = (tmp_path / "CONFERENCIA_FONTES_ORIGINAIS.md").read_text(encoding="utf-8")
    assert "Belo Horizonte" in md and "Nenhuma ficha foi alterada" in md
    assert "Belo Horizonte" in (tmp_path / "conferencia_fontes_originais.csv").read_text(encoding="utf-8-sig")


def test_atlas_html_de_bloqueio_nao_vira_csv(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("<html><head><title>Request Rejected</title></head><body>no</body></html>", encoding="utf-8")
    assert atlas_desastres.parece_html(str(p))
    with pytest.raises(ValueError, match="HTML"):
        atlas_desastres.carregar(str(p), {"3106705": "Betim"}, ["Betim"])


def test_atlas_baixar_recusa_html():
    class R:
        def raise_for_status(self): pass
        def iter_content(self, n): yield b"<html><head><title>Request Rejected</title>"
    with pytest.raises(ValueError, match="bloqueio"):
        atlas_desastres.baixar("http://x", lambda *a, **k: R())
