"""Dados observados (ANA, Cemaden/SGB). O formato das respostas é o da documentação pública, não de resposta real:
estes testes garantem o comportamento do leitor (tolerância, nada estimado), não que o formato real seja idêntico."""
from datetime import datetime, timedelta, timezone

import pytest
from streamlit.testing.v1 import AppTest

from conftest import RAIZ
from ormbh import observado as ob

AGORA = datetime(2026, 12, 13, 15, 0, tzinfo=timezone.utc)  # 12:00 em Brasília


class R:
    def __init__(self, texto="", dados=None):
        self.text, self.dados = texto, dados
    def raise_for_status(self): pass
    def json(self): return self.dados


LISTA = """<?xml version="1.0" encoding="utf-8"?><DataSet xmlns="http://MRCS/">
<Table><CodEstacao>40050000</CodEstacao><NomeEstacao>Ponte Teste</NomeEstacao><Latitude>-19.95</Latitude><Longitude>-44.20</Longitude><NomeRio>Rio Paraopeba</NomeRio><Operadora>IGAM</Operadora></Table>
<Table><CodEstacao>40050001</CodEstacao><NomeEstacao>Longe</NomeEstacao><Latitude>-10.00</Latitude><Longitude>-40.00</Longitude></Table>
<Table><CodEstacao>40050000</CodEstacao><NomeEstacao>Duplicada</NomeEstacao><Latitude>-19.95</Latitude><Longitude>-44.20</Longitude></Table></DataSet>"""


def _dados(linhas):
    corpo = "".join(f"<Table><CodEstacao>40050000</CodEstacao><DataHora>{d}</DataHora><Nivel>{n}</Nivel><Chuva>{c}</Chuva></Table>" for d, n, c in linhas)
    return f"<DataSet>{corpo}</DataSet>"


def test_xml_com_doctype_e_recusado():
    with pytest.raises(ValueError):
        ob.ler_xml('<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><x><y>1</y><z>2</z></x>')


def test_estacoes_ana_filtra_regiao_e_deduplica():
    ests = ob.estacoes_ana(lambda *a, **k: R(LISTA))
    assert [e["codigo"] for e in ests] == ["40050000"]
    e = ests[0]
    assert e["operadora"] == "IGAM" and e["rio"] == "Rio Paraopeba" and e["municipio_ref"] in ("Betim", "Mário Campos", "São Joaquim de Bicas", "Ibirité", "Sarzedo")


def test_leituras_ana_ultima_chuva24h_e_nada_estimado():
    linhas = [("13/12/2026 08:00:00", "120", "1.5"), ("13/12/2026 09:00:00", "125", "2.5"), ("11/12/2026 09:00:00", "90", "30"),
              ("13/12/2026 11:00:00", "", "0")]
    r = ob.leituras_ana("40050000", AGORA, lambda *a, **k: R(_dados(linhas)))
    assert r["ultima"] == datetime(2026, 12, 13, 11, 0, tzinfo=ob.BRT)
    assert r["nivel"] == 125 and r["nivel_em"] == datetime(2026, 12, 13, 9, 0, tzinfo=ob.BRT)   # nível vazio não é repetido nem estimado
    assert r["chuva_24h"] == 4.0                                                                # 1,5 + 2,5 + 0; os 30 mm de 2 dias atrás ficam fora
    vazio = ob.leituras_ana("40050000", AGORA, lambda *a, **k: R("<DataSet></DataSet>"))
    assert vazio["ultima"] is None and vazio["chuva_24h"] is None and vazio["n"] == 0


def test_leituras_ana_tenta_segundo_formato_de_data():
    chamadas = []

    def get(url, params=None, **k):
        chamadas.append(params["dataInicio"])
        return R("<DataSet></DataSet>" if "/" in params["dataInicio"] else _dados([("2026-12-13 11:00:00", "100", "1")]))
    r = ob.leituras_ana("40050000", AGORA, get)
    assert len(chamadas) == 2 and "/" in chamadas[0] and "-" in chamadas[1] and r["nivel"] == 100


def test_ana_uma_estacao_falha_e_as_outras_seguem():
    def get(url, params=None, **k):
        if url.endswith("ListaEstacoesTelemetricas"):
            return R(LISTA.replace("<Table><CodEstacao>40050001", "<Table><CodEstacao>40050002").replace("-10.00", "-19.90").replace("-40.00", "-43.95"))
        if params["codEstacao"] == "40050002":
            raise ConnectionError("x")
        return R(_dados([("13/12/2026 11:30:00", "10", "0")]))
    lista = ob.ana(get, AGORA)
    por = {e["codigo"]: e for e in lista}
    assert por["40050000"]["situacao"] == "recente" and por["40050002"]["situacao"] == "sem leitura" and por["40050002"]["erro"] == "ConnectionError"


def test_situacao_por_idade():
    assert ob.situacao_leitura(1) == "recente" and ob.situacao_leitura(30) == "desatualizada"
    assert ob.situacao_leitura(None) == "sem leitura" and "futuro" in ob.situacao_leitura(-3)


def test_cemaden_filtra_regiao_e_nao_chuta_fuso():
    feats = [{"attributes": {"codestacao": "310620601A", "nome": "BH-Teste", "tipo": "Pluviômetro", "cidade": "Belo Horizonte", "uf": "MG",
                             "latitude": -19.92, "longitude": -43.94, "chuva": 3.2, "dataHora": "2026-12-13 14:00:00"}},
             {"attributes": {"codestacao": "X", "nome": "Fora", "latitude": -5.0, "longitude": -40.0, "chuva": 1, "dataHora": "2026-12-13 14:00:00"}},
             {"attributes": {"codestacao": "Y", "nome": "SemHora", "latitude": -19.9, "longitude": -43.9, "chuva": None, "dataHora": None}}]
    e = ob.cemaden(lambda *a, **k: R(dados={"features": feats}), AGORA)
    assert [x["nome"] for x in e] == ["BH-Teste", "SemHora"]
    assert e[0]["situacao"] == "recente" and e[0]["chuva"] == 3.2 and e[1]["situacao"] == "sem leitura" and e[1]["chuva"] is None
    with pytest.raises(ValueError):
        ob.cemaden(lambda *a, **k: R(dados={"error": {"code": 400}}), AGORA)


def test_tela_observado_com_fontes_simuladas(monkeypatch):
    from ormbh.paginas import observado as pg
    ana = [{"codigo": "1", "nome": "Ponte Teste", "lat": -19.95, "lon": -44.2, "rio": "Paraopeba", "operadora": "IGAM", "municipio": None, "municipio_ref": "Betim",
            "ultima": AGORA, "nivel": 120.0, "vazao": None, "chuva_24h": 4.0, "n": 5, "erro": None, "idade_h": 0.5, "situacao": "recente"}]
    monkeypatch.setattr(pg.observado, "ana", lambda *a, **k: ana)
    def cem_falha(*a, **k):
        raise ConnectionError("fora")
    monkeypatch.setattr(pg.observado, "cemaden", cem_falha)
    pg._ana.clear(), pg._cemaden.clear()
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Gestão de Riscos"
    at.run()
    at.segmented_control[0].set_value("Observado agora").run()
    assert not at.exception, at.exception
    txt = " ".join(m.value for m in at.markdown) + " ".join(w.value for w in at.warning) + " ".join(c.value for c in at.caption)
    assert "Operadas pelo IGAM" in " ".join(str(m.label) for m in at.metric)
    assert "não respondeu agora" in txt            # Cemaden fora do ar: aviso dentro da aba, sem estimar
    assert "SIGMA" in txt and "exige login" in txt  # IGAM e MapBiomas explicados com honestidade


def test_fonte_so_da_aba_nao_acende_a_faixa_vermelha_de_todas_as_telas():
    from ormbh import saude
    saude.registrar("ana_tel", False, "ConnectionError")
    saude.registrar("cemaden", False, "ConnectionError")
    fora, reserva = saude.fontes_com_problema()
    assert "Rios e chuva observados" not in fora and "Pluviômetros observados" not in fora


def test_ler_xml_ignora_o_esquema_e_le_as_linhas():
    xml = ('<DataSet xmlns="http://MRCS/"><xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"><xs:element name="a"/><xs:element name="b"/></xs:schema>'
           '<diffgr><Table><CodEstacao>1</CodEstacao><NomeEstacao>X</NomeEstacao></Table></diffgr></DataSet>')
    from ormbh import observado as ob
    linhas = ob.ler_xml(xml)
    assert linhas == [{"codestacao": "1", "nomeestacao": "X"}]
