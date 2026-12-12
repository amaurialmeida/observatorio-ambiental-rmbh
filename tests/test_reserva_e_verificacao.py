"""Reserva em disco e verificação semanal das fontes (com rede falsa)."""
import json
import os
from datetime import datetime, timezone

import pytest

from ormbh import reserva, risco


@pytest.fixture(autouse=True)
def pasta_temporaria(tmp_path, monkeypatch):
    monkeypatch.setenv("ORMBH_RESERVA_DIR", str(tmp_path / "res"))
    reserva._ULTIMA_GRAVACAO.clear()
    risco._ULTIMO.clear()
    yield
    risco._ULTIMO.clear()


def test_grava_e_le():
    agora = datetime.now(timezone.utc)
    assert reserva.gravar("chuva", {"a": 1}, agora)
    dados, quando = reserva.ler("chuva")
    assert dados == {"a": 1} and quando == agora


def test_expira_depois_de_6_horas():
    reserva.gravar("chuva", [1], datetime.now(timezone.utc))
    assert reserva.ler("chuva", agora=os.path.getmtime(reserva._arquivo("chuva")) + reserva.IDADE_MAXIMA_S + 1) is None


def test_arquivo_corrompido_e_ignorado():
    reserva.gravar("ar", [1], datetime.now(timezone.utc))
    reserva._arquivo("ar").write_bytes(b"lixo")
    assert reserva.ler("ar") is None


def test_permissao_600():
    reserva.gravar("temp", [1], datetime.now(timezone.utc))
    assert oct(reserva._arquivo("temp").stat().st_mode & 0o777) == "0o600"


def test_nome_de_arquivo_nao_escapa_da_pasta():
    assert reserva._arquivo("../../x").parent == reserva.pasta()


def test_com_reserva_usa_o_disco_apos_reinicio():
    dados, _, usou_reserva = risco.com_reserva("dengue", lambda: {"ok": 1})
    assert dados == {"ok": 1} and not usou_reserva
    risco._ULTIMO.clear()  # simula reinício do servidor
    from ormbh import saude
    saude.limpar()

    def cai():
        raise RuntimeError("fora do ar")
    dados, quando, usou_reserva = risco.com_reserva("dengue", cai)
    assert dados == {"ok": 1} and usou_reserva and quando is not None
    from ormbh import saude
    assert saude.estado("dengue")[0] == "reserva"  # a tela diz "cópia da última leitura boa", não "indisponível"


def test_sem_disco_e_sem_memoria_devolve_none():
    assert risco.com_reserva("focos", lambda: 1 / 0) == (None, None, True)


# ---------- verificação semanal ----------
class Resp:
    def __init__(self, corpo, texto=""):
        self._c, self.text, self.status_code = corpo, texto, 200

    def raise_for_status(self):
        pass

    def json(self):
        return self._c


def _get_ok(url, params=None, **_):
    if "air-quality" in url:
        return Resp({"current": {"us_aqi": 40}})
    if "open-meteo" in url and params and "daily" in params:
        return Resp({"daily": {"precipitation_sum": [0.0]}})
    if "open-meteo" in url:
        return Resp({"current": {"temperature_2m": 25.0}})
    if "dengue" in url:
        return Resp([{"nivel": 1}])
    if "inmet" in url:
        return Resp({"hoje": []})
    return Resp(None, "latitude,longitude\n1,2")


def test_verificacao_tudo_certo(monkeypatch):
    from scripts import verificar_fontes_reais as v
    monkeypatch.setenv("FIRMS_MAP_KEY", "chave")
    res = v.verificar(get=_get_ok, pausa=0)
    assert [x["ok"] for x in res] == [True] * 6
    assert "✅" in v.relatorio(res)


def test_verificacao_pega_formato_novo_e_queda(monkeypatch):
    from scripts import verificar_fontes_reais as v
    monkeypatch.delenv("FIRMS_MAP_KEY", raising=False)

    def get(url, params=None, **k):
        if "dengue" in url:
            return Resp({"mudou": 1})
        if "inmet" in url:
            raise TimeoutError()
        return _get_ok(url, params)
    res = {x["chave"]: x for x in v.verificar(get=get, pausa=0)}
    assert res["dengue"]["ok"] is False and "formato" in res["dengue"]["mensagem"]
    assert res["avisos_inmet"]["ok"] is False and res["avisos_inmet"]["mensagem"] == "TimeoutError"
    assert res["focos"]["ok"] is None  # sem chave: não testada, não conta como falha
    assert res["chuva"]["ok"] is True
