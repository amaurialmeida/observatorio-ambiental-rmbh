"""Comparador oficial com uma API do IBGE simulada: acha divergência, não se perde com definição diferente e relata o que não casou."""
from ormbh import oficial

COD = {"Betim": "3106705", "Contagem": "3118601", "Belo Horizonte": "3106200"}


class R:
    def __init__(self, j): self.j = j
    def raise_for_status(self): pass
    def json(self): return self.j


def _meta(tab):
    tot = lambda i: {"id": i, "nome": "Total", "nivel": 0}  # noqa: E731
    base = {"nome": f"tabela {tab}", "periodicidade": {"fim": 2022}, "nivelTerritorial": {"Administrativo": ["N1", "N6"]}}
    if tab == "4714":
        return {**base, "variaveis": [{"id": 93, "nome": "População residente"}, {"id": 615, "nome": "Área da unidade territorial"},
                                      {"id": 616, "nome": "Densidade demográfica"}], "classificacoes": []}
    if tab == "10091":
        return {**base, "variaveis": [{"id": 1, "nome": "Taxa de alfabetização"}],
                "classificacoes": [{"id": "2", "nome": "Sexo", "categorias": [tot(10)]}]}
    if tab == "10199":
        return {**base, "variaveis": [{"id": 5, "nome": "Pessoas de 25 anos ou mais de idade"}],
                "classificacoes": [{"id": "11", "nome": "Nível de instrução", "categorias": [tot(20), {"id": 21, "nome": "Superior completo"}]}]}
    if tab == "10105":  # esgoto: duas categorias começam com "rede geral": numerador ambíguo → não conferido
        return {**base, "variaveis": [{"id": 7, "nome": "Domicílios particulares permanentes ocupados"}],
                "classificacoes": [{"id": "30", "nome": "Tipo de esgotamento sanitário",
                                    "categorias": [tot(40), {"id": 41, "nome": "Rede geral ou pluvial"}, {"id": 42, "nome": "Rede geral de esgoto"}]}]}
    if tab == "10103":
        return {**base, "periodicidade": {"fim": 2010}, "variaveis": [{"id": 8, "nome": "Domicílios particulares permanentes ocupados"}], "classificacoes": []}
    if tab == "9515":
        return {**base, "nivelTerritorial": {"Administrativo": ["N1"]}, "variaveis": [{"id": 9, "nome": "Idade mediana"}], "classificacoes": []}
    if tab == "5938":
        return {**base, "periodicidade": {"fim": 2023}, "variaveis": [{"id": 37, "nome": "Produto Interno Bruto per capita"}], "classificacoes": []}
    raise AssertionError(tab)


VALS = {("4714", 615): {"3106705": 343.9, "3118601": 195.3, "3106200": 331.4},
        ("4714", 616): {"3106705": 1197.2, "3118601": 3000.0, "3106200": 7167.0},
        ("10091", 1): {"3106705": 96.4, "3118601": 97.0, "3106200": 97.5},
        ("5938", 37): {"3106705": 127752, "3118601": 40000, "3106200": 50000}}


def fake(url, **k):
    if url.endswith("/metadados"):
        return R(_meta(url.split("/")[-2]))
    tab = url.split("/agregados/")[1].split("/")[0]
    var = int(url.split("/variaveis/")[1].split("?")[0])
    if tab == "10199":
        v = {"3106705": 14.9, "3118601": 20.0, "3106200": 30.0} if "[21]" in url else {"3106705": 100.0, "3118601": 100.0, "3106200": 100.0}
    else:
        v = VALS.get((tab, var), {})
    per = "2023" if tab == "5938" else "2022"
    return R([{"resultados": [{"series": [{"localidade": {"id": c}, "serie": {per: str(x)}} for c, x in v.items()]}]}])


FICHAS = {"Betim": {"area_km2": 344, "densidade": 1197.2, "alfabetizacao": 96.4, "superior": 14.9, "pib_per_capita": 127752, "anos": {"pib": 2023}},
          "Contagem": {"area_km2": 195, "densidade": 3000, "alfabetizacao": 91.0, "superior": 20.0, "pib_per_capita": 40000},
          "Belo Horizonte": {"area_km2": 331, "densidade": 7167, "alfabetizacao": 97.5, "superior": 30.0, "pib_per_capita": 50000}}


def _res():
    res, dump = oficial.executar(FICHAS, COD, fake)
    return {r["chave"]: r for r in res}, dump


def test_tudo_certo_nao_diverge_e_arredondamento_passa():
    r, _ = _res()
    assert r["area_km2"]["comparados"] == 3 and not r["area_km2"]["divergentes"]      # 343.9 × 344
    assert not r["densidade"]["divergentes"] and not r["pib_per_capita"]["divergentes"]
    assert r["superior"]["comparados"] == 3 and not r["superior"]["divergentes"]


def test_acha_valor_digitado_errado():
    r, _ = _res()
    assert [d[0] for d in r["alfabetizacao"]["divergentes"]] == ["Contagem"]          # 91.0 × 97.0


def test_nao_adivinha_categoria_ambigua():
    r, _ = _res()
    assert r["esgoto"]["motivo"] and "ambígua" in r["esgoto"]["motivo"]


def test_tabela_que_nao_e_censo_2022_fica_de_fora():
    r, _ = _res()
    assert "2010" in r["agua"]["motivo"]


def test_tabela_sem_nivel_municipal_fica_de_fora():
    r, _ = _res()
    assert "N6" in r["idade_mediana"]["motivo"]


def test_erro_de_rede_vira_motivo_e_nao_quebra():
    def cai(url, **k): raise ConnectionError("fora do ar")
    res, _ = oficial.executar(FICHAS, COD, cai)
    assert all(x["motivo"] and "fora do ar" in x["motivo"] for x in res)


def test_diferenca_sistematica_de_definicao_nao_acusa_cada_cidade():
    cods = {f"M{i}": f"31{i:05d}" for i in range(30)}
    fichas = {n: {"alfabetizacao": 90.0} for n in cods}
    def api(url, **k):
        if url.endswith("/metadados"): return fake(url)
        return R([{"resultados": [{"series": [{"localidade": {"id": c}, "serie": {"2022": "97.0"}} for c in cods.values()]}]}])
    res, _ = oficial.executar(fichas, cods, api)
    a = next(x for x in res if x["chave"] == "alfabetizacao")
    assert a["sistematica"] is not None and a["sistematica"] < 0
