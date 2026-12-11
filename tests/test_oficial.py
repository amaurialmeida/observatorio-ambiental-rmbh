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
                                    "categorias": [tot(40), {"id": 41, "nome": "Rede geral ou pluvial"},
                                                   {"id": 42, "nome": "Rede geral, rede pluvial ou fossa ligada à rede"}]}]}
    if tab == "10103":
        return {**base, "periodicidade": {"fim": 2010}, "variaveis": [{"id": 8, "nome": "Domicílios particulares permanentes ocupados"}], "classificacoes": []}
    if tab == "9515":
        return {**base, "nivelTerritorial": {"Administrativo": ["N1"]}, "variaveis": [{"id": 9, "nome": "Idade mediana"}], "classificacoes": []}
    if tab == "5938":
        return {**base, "periodicidade": {"fim": 2023}, "classificacoes": [],
                "variaveis": [{"id": 37, "nome": "Produto Interno Bruto a preços correntes"},
                              {"id": 497, "nome": "Participação do produto interno bruto a preços correntes no produto interno bruto a preços correntes da unidade da federação"}]}
    raise AssertionError(tab)


VALS = {("4714", 615): {"3106705": 343.9, "3118601": 195.3, "3106200": 331.4},
        ("4714", 616): {"3106705": 1197.2, "3118601": 3000.0, "3106200": 7167.0},
        ("10091", 1): {"3106705": 96.4, "3118601": 97.0, "3106200": 97.5},
        ("5938", 37): {"3106705": 127752 * 411846 / 1000, "3118601": 40000 * 100000 / 1000, "3106200": 50000 * 2300000 / 1000}}


def fake(url, **k):
    if url.endswith("/metadados"):
        return R(_meta(url.split("/")[-2]))
    tab = url.split("/agregados/")[1].split("/")[0]
    var = int(url.split("/variaveis/")[1].split("?")[0])
    if tab == "10105":  # esgoto: a ficha segue "rede geral ou pluvial" (id 41), a outra categoria dá valores mais altos
        base = {"3106705": 90.8, "3118601": 95.0, "3106200": 98.0}
        v = {c: (x if "[41]" in url else (x + 6.0 if "[42]" in url else 100.0)) for c, x in base.items()}
        return R([{"resultados": [{"series": [{"localidade": {"id": c}, "serie": {"2022": str(x)}} for c, x in v.items()]}]}])
    if tab == "10199":
        v = {"3106705": 14.9, "3118601": 20.0, "3106200": 30.0} if "[21]" in url else {"3106705": 100.0, "3118601": 100.0, "3106200": 100.0}
    else:
        v = VALS.get((tab, var), {})
    per = "2023" if tab == "5938" else "2022"
    return R([{"resultados": [{"series": [{"localidade": {"id": c}, "serie": {per: str(x)}} for c, x in v.items()]}]}])


FICHAS = {"Betim": {"area_km2": 344, "densidade": 1197.2, "alfabetizacao": 96.4, "superior": 14.9, "esgoto": 90.8, "populacao": 411846,
                    "pib_per_capita": 127752, "anos": {"pib": 2023}},
          "Contagem": {"area_km2": 195, "densidade": 3000, "alfabetizacao": 91.0, "superior": 20.0, "esgoto": 95.0, "populacao": 100000,
                       "pib_per_capita": 40000},
          "Belo Horizonte": {"area_km2": 331, "densidade": 7167, "alfabetizacao": 97.5, "superior": 30.0, "esgoto": 98.0,
                             "populacao": 2300000, "pib_per_capita": 50000}}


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


def test_esgoto_testa_as_duas_categorias_e_usa_a_que_a_ficha_segue():
    r, _ = _res()
    assert not r["esgoto"]["motivo"] and r["esgoto"]["categorias"] == "Rede geral ou pluvial"
    assert len(r["esgoto"]["alternativas"]) == 2 and not r["esgoto"]["divergentes"]


def test_pib_per_capita_derivado_do_pib_total():
    r, _ = _res()
    assert r["pib_per_capita"]["comparados"] == 3 and not r["pib_per_capita"]["divergentes"]


def test_nao_adivinha_categoria_ambigua_quando_nao_e_multi():
    meta = _meta("10105")
    assert len([k for k in meta["classificacoes"][0]["categorias"] if k["nome"].lower().startswith("rede geral")]) == 2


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


# ---------- busca automática (renda e religião) ----------
CIDADES = {"3106705": "Betim", "3118601": "Contagem", "3106200": "Belo Horizonte"}
REL_CATS = [{"id": 1, "nome": "Total"}, {"id": 2, "nome": "Católica Apostólica Romana"}, {"id": 3, "nome": "Evangélicas"},
            {"id": 4, "nome": "Espírita"}, {"id": 5, "nome": "Umbanda e Candomblé"}, {"id": 6, "nome": "Sem religião"}, {"id": 7, "nome": "Sem declaração"}]
REL_PCT = {2: {"3106705": 43.3, "3118601": 45.0, "3106200": 50.0}, 3: {"3106705": 38.9, "3118601": 30.0, "3106200": 25.0},
           4: {"3106705": 1.3, "3118601": 2.0, "3106200": 3.0}, 5: {"3106705": 0.4, "3118601": 0.5, "3106200": 0.6},
           6: {"3106705": 9.9, "3118601": 15.0, "3106200": 14.0}}
RENDA = {"3106705": 1400.0, "3118601": 1700.0, "3106200": 2749.0}


def _api2(url, **k):
    if url.rstrip("/").endswith("/agregados"):
        return R([{"id": "CD", "nome": "Censo", "agregados": [
            {"id": "A1", "nome": "Valor do rendimento nominal médio mensal domiciliar per capita, por sexo"},
            {"id": "A2", "nome": "Valor do rendimento nominal médio mensal de todos os trabalhos, por sexo"},
            {"id": "A3", "nome": "Pessoas de 10 anos ou mais de idade, por religião"},
            {"id": "A4", "nome": "Pessoas indígenas por religião"}]}])
    if url.endswith("/metadados"):
        tab = url.split("/")[-2]
        base = {"nome": tab, "periodicidade": {"fim": 2022}, "nivelTerritorial": {"Administrativo": ["N6"]}}
        if tab in ("A1", "A2"):
            return R({**base, "variaveis": [{"id": 1, "nome": "Valor do rendimento nominal médio mensal"},
                                            {"id": 2, "nome": "Valor do rendimento nominal mediano mensal"}],
                      "classificacoes": [{"id": "2", "nome": "Sexo", "categorias": [{"id": 6794, "nome": "Total"}]}]})
        return R({**base, "variaveis": [{"id": 9, "nome": "Pessoas de 10 anos ou mais de idade"}],
                  "classificacoes": [{"id": "133", "nome": "Religião", "categorias": REL_CATS}]})
    tab = url.split("/agregados/")[1].split("/")[0]
    if tab == "A1":
        v = RENDA
    elif tab == "A2":  # outra definição: valores bem diferentes
        v = {c: x * 1.9 for c, x in RENDA.items()}
    else:
        cat = int(url.split("133[")[1].split("]")[0])
        v = {c: 100.0 for c in CIDADES} if cat == 1 else {c: REL_PCT.get(cat, {c2: 0.0 for c2 in CIDADES})[c] for c in CIDADES}
    return R([{"resultados": [{"series": [{"localidade": {"id": c}, "serie": {"2022": str(x)}} for c, x in v.items()]}]}])


FICHAS2 = {"Betim": {"renda_pessoa": 1400, "fe": {"Católicos": 43.3, "Evangélicos": 38.9, "Espíritas": 1.3, "Matriz africana": 0.4, "Sem religião": 9.9}},
           "Contagem": {"renda_pessoa": 1700, "fe": {"Católicos": 45.0, "Evangélicos": 30.0, "Espíritas": 2.0, "Matriz africana": 0.5, "Sem religião": 15.0}},
           "Belo Horizonte": {"renda_pessoa": 2749, "fe": {"Católicos": 50.0, "Evangélicos": 25.0, "Espíritas": 3.0, "Matriz africana": 0.6, "Sem religião": 14.0}}}
COD2 = {n: c for c, n in CIDADES.items()}


def test_busca_acha_a_tabela_de_renda_que_reproduz_a_definicao_da_ficha():
    res, _ = oficial.executar_busca(FICHAS2, COD2, _api2)
    renda = next(r for r in res if r["chave"] == "renda_pessoa")
    assert not renda["motivo"] and renda["tabela"] == "A1" and renda["comparados"] == 3 and not renda["divergentes"]


def test_busca_renda_acusa_valor_digitado_errado():
    f = {k: dict(v) for k, v in FICHAS2.items()}
    f["Contagem"]["renda_pessoa"] = 1200
    res, _ = oficial.executar_busca(f, COD2, _api2)
    renda = next(r for r in res if r["chave"] == "renda_pessoa")
    assert [d[0] for d in renda["divergentes"]] == ["Contagem"]


def test_busca_religiao_compara_cada_grupo_e_ignora_tabela_indigena():
    res, dump = oficial.executar_busca(FICHAS2, COD2, _api2)
    fe = [r for r in res if r["chave"].startswith("fe:")]
    assert len(fe) == 5 and all(r["comparados"] == 3 and not r["divergentes"] for r in fe)
    assert "A4" not in dump


def test_busca_religiao_acusa_percentual_errado():
    f = {k: {**v, "fe": dict(v["fe"])} for k, v in FICHAS2.items()}
    f["Betim"]["fe"]["Evangélicos"] = 30.0
    res, _ = oficial.executar_busca(f, COD2, _api2)
    ev = next(r for r in res if r["chave"] == "fe:Evangélicos")
    assert [d[0] for d in ev["divergentes"]] == ["Betim"]


def test_busca_sem_catalogo_nao_quebra():
    def cai(url, **k): raise ConnectionError("x")
    res, _ = oficial.executar_busca(FICHAS2, COD2, cai)
    assert all(r["motivo"] for r in res)
