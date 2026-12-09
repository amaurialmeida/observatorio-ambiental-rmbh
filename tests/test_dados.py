"""Fichas, nomes dos municípios, avisos do INMET e formulário das prefeituras."""
import pytest

from conftest import falso_get
from ormbh import alertas, fichas, prefeituras
from ormbh.config import COLAR_MUNICIPIOS, MUNICIPIOS, MUNICIPIOS_TODOS


def test_ha_50_municipios_sendo_34_e_16():
    assert (len(MUNICIPIOS), len(COLAR_MUNICIPIOS), len(MUNICIPIOS_TODOS)) == (34, 16, 50)


def test_nome_correto_da_varginha():
    assert MUNICIPIOS_TODOS["3163102"] == "São José da Varginha"


@pytest.mark.parametrize("nome", sorted(MUNICIPIOS_TODOS.values()))
def test_ficha_existe_e_carrega(nome):
    assert fichas.carregar_ficha(nome) is not None, f"ficha de {nome} não carregou (nome do arquivo ou JSON inválido)"


def test_avisos_inmet_por_municipio():
    mapa = alertas.por_municipio(alertas.buscar_avisos(falso_get))
    assert mapa["Belo Horizonte"] and mapa["Betim"] and not mapa["Baldim"]


@pytest.mark.parametrize("corpo", [{"x": 1}, [1], {"hoje": [{"evento": "A", "severidade": "Perigo"}], "futuro": []}])
def test_estrutura_inesperada_do_inmet_nao_vira_zero_avisos(corpo):
    class R:
        def raise_for_status(self): pass
        def json(self): return corpo
    with pytest.raises(alertas.EstruturaInesperada):
        alertas.buscar_avisos(lambda *a, **k: R())


def test_formulario_nao_guarda_dados_pessoais():
    reg = prefeituras.montar_registro({"municipio": "Betim", "abrigos_n": "8", "contato": "a@b.com", "nome_responsavel": "Fulano"})
    assert reg["campos"] == {"abrigos_n": 8}
    assert prefeituras.montar_registro({"municipio": "Selecione"}) is None
