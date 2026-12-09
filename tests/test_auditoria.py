"""A auditoria precisa ENCONTRAR erros plantados (senão um relatório "limpo" não vale nada) e as 50 fichas reais não podem ter ERRO."""
import copy
import json

from conftest import RAIZ
from ormbh import auditoria
from ormbh.config import MUNICIPIOS_TODOS
from ormbh.fichas import carregar_ficha, slug


def _todas():
    return {n: carregar_ficha(n) or {} for n in MUNICIPIOS_TODOS.values()}


def _auto(nome):
    arq = RAIZ / "data" / "auto" / f"{slug(nome)}.json"
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}


def test_fichas_reais_sem_erro_de_coerencia():
    fichas = _todas()
    est = auditoria.estatisticas(fichas)
    erros = [(n, c, m) for n, f in fichas.items() for g, c, m in auditoria.auditar(n, f, _auto(n), est) if g == "ERRO"]
    assert not erros, erros


def _plantar(**mudancas):
    fichas = _todas()
    est = auditoria.estatisticas(fichas)
    f = copy.deepcopy(fichas["Betim"])
    f.update(mudancas)
    return [(g, c) for g, c, _ in auditoria.auditar("Betim", f, _auto("Betim"), est)]


def test_detecta_densidade_errada():
    assert ("ERRO", "densidade") in _plantar(densidade=12000.0)


def test_detecta_soma_de_fe_errada():
    fe = dict(_todas()["Betim"]["fe"]); fe["Católicos"] = 70.0
    assert ("ERRO", "fe") in _plantar(fe=fe)


def test_detecta_percentual_impossivel():
    assert ("ERRO", "esgoto") in _plantar(esgoto=190.8)


def test_detecta_populacao_diferente_do_ibge():
    assert ("ERRO", "populacao") in _plantar(populacao=311846)


def test_detecta_valor_fora_do_padrao_do_conjunto():
    assert any(c == "idade_mediana" for _, c in _plantar(idade_mediana=58))
