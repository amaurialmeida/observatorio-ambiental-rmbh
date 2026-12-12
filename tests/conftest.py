"""Ambiente de teste: NENHUMA chamada de rede real. Todas as fontes (IBGE, Open-Meteo, InfoDengue, INMET…) são simuladas."""
import datetime as dt
import random
import sys
import time
from pathlib import Path

import pytest
import requests

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ormbh import alertas, hexmap, malhas, risco  # noqa: E402
from ormbh.config import COORDENADAS_MUNICIPIOS, MUNICIPIOS_TODOS  # noqa: E402

HOJE = dt.date.today()
INMET = {"hoje": [{"id_aviso": 1, "id_sequencia": 1, "evento": "Chuvas Intensas", "severidade": "Perigo",
                   "inicio": "2026-12-08 21:00:00", "fim": "2026-12-09 09:00:00", "geocodes": ["3106200", "3106705"], "encerrado": False}],
         "futuro": []}


class Resp:
    def __init__(self, j):
        self._j, self.status_code = j, 200

    def raise_for_status(self):
        pass

    def json(self):
        return self._j


def falso_get(url, params=None, **_):
    if "apiprevmet3" in url:
        return Resp(INMET)
    if "apisidra" in url:
        random.seed(len(url))
        linhas = [{"D1C": "Município (Código)", "D1N": "Município", "V": "Valor"}]
        linhas += [{"D1C": c, "D1N": f"{n} - MG", "V": str(random.randint(5000, 2000000))} for c, n in MUNICIPIOS_TODOS.items()]
        return Resp(linhas)
    if "open-meteo" in url and "air-quality" in url:
        n = len(str(params["latitude"]).split(","))
        saida = [{"current": {"us_aqi": 30 + j, "pm2_5": 9.0, "pm10": 15.0, "time": "2026-12-08T12:00"}} for j in range(n)]
        return Resp(saida if n > 1 else saida[0])
    if "open-meteo" in url:
        n = len(str(params["latitude"]).split(","))
        dias = [(HOJE + dt.timedelta(days=i)).isoformat() for i in range(-7, 7)]
        saida = []
        for j in range(n):
            mm = [1.0] * 14
            mm[9] = 120.0 if j == 0 else 10.0
            saida.append({"daily": {"time": dias, "precipitation_sum": mm}, "current": {"temperature_2m": 20 + j % 9}})
        return Resp(saida if n > 1 else saida[0])
    if "dengue" in url:
        base = int(dt.datetime(HOJE.year, 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
        return Resp([{"data_iniSE": base + i * 604800000, "SE": 202601 + i, "casos": 10 + i, "casos_est": 12 + i,
                      "p_inc100k": 5.0 + i, "nivel": 1 if i < 8 else 3} for i in range(14)])
    raise requests.ConnectionError("rede bloqueada nos testes")


def _malhas_falsas():
    saida = []
    for cod, nome in MUNICIPIOS_TODOS.items():
        la, lo = COORDENADAS_MUNICIPIOS[nome]
        d = 0.05
        anel = [[lo - d, la - d], [lo + d, la - d], [lo + d, la + d], [lo - d, la + d], [lo - d, la - d]]
        saida.append({"codigo": cod, "municipio": nome, "geo": {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [anel]}}]}})
    return saida


def _geometrias_falsas():
    from shapely.geometry import box
    saida = []
    for cod, nome in MUNICIPIOS_TODOS.items():
        la, lo = COORDENADAS_MUNICIPIOS[nome]
        x, y = hexmap._WGS84_TO_AEA(lo, la)
        saida.append({"municipio": nome, "codigo": cod, "geom": box(x - 8000, y - 8000, x + 8000, y + 8000)})
    return saida


@pytest.fixture(autouse=True, scope="session")
def sem_rede():
    time.sleep = lambda *_: None
    requests.get = falso_get
    risco.buscar_chuva.__defaults__ = (falso_get, None)
    risco.buscar_dengue.__defaults__ = (falso_get, None)
    risco.buscar_ar.__defaults__ = (falso_get,)
    alertas.buscar_avisos.__defaults__ = (falso_get,)
    hexmap._geometrias_municipais = _geometrias_falsas
    malhas.carregar_malhas_50 = _malhas_falsas
    yield


@pytest.fixture(autouse=True)
def _visibilidade_isolada(tmp_path, monkeypatch):
    """Os testes nunca tocam no data/visibilidade.json real."""
    from ormbh import visibilidade
    monkeypatch.setattr(visibilidade, "CAMINHO", tmp_path / "visibilidade.json")


@pytest.fixture(autouse=True)
def _acesso_zerado():
    from ormbh import acesso
    acesso.reiniciar_global()
    yield
    acesso.reiniciar_global()


@pytest.fixture(autouse=True)
def _reserva_em_pasta_temporaria(tmp_path, monkeypatch):
    """Os testes nunca escrevem a reserva no disco de verdade."""
    monkeypatch.setenv("ORMBH_RESERVA_DIR", str(tmp_path / "reserva"))
