"""Última atualização e saúde das fontes.

- Todas as horas mostradas ao usuário são de Brasília (America/Sao_Paulo), não do relógio do servidor
  (o Streamlit Cloud roda em UTC, o que antes deslocava as horas em 3 h).
- `registrar` guarda, por fonte, a última consulta que funcionou e a última que falhou.
- `testar_fontes` faz uma consulta mínima em cada fonte (botão "Testar agora").
- Nada aqui estima dado: se a fonte não respondeu, o painel diz que não respondeu.
"""
import json
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import streamlit as st

try:
    from zoneinfo import ZoneInfo
    FUSO = ZoneInfo("America/Sao_Paulo")
except Exception:  # sem banco de fusos: Brasília é UTC-3 o ano todo desde 2019
    FUSO = timezone(timedelta(hours=-3))

RAIZ = Path(__file__).resolve().parent.parent
STATUS_AUTO = RAIZ / "data" / "auto" / "_status.json"
NOTICIAS = RAIZ / "data" / "noticias_rmbh.json"

# chave -> (nome, provedor, o que alimenta, quanto tempo o app reaproveita a resposta)
FONTES = {
    "chuva": ("Chuva (previsão)", "Open-Meteo", "Painel Geral, Painel de Risco, mapas", "30 min"),
    "temp": ("Temperatura atual", "Open-Meteo", "Bolhas de temperatura, mapa de calor", "30 min"),
    "ar": ("Qualidade do ar", "Open-Meteo / CAMS", "Painel Geral, mapa operacional", "30 min"),
    "dengue": ("Dengue", "InfoDengue (Fiocruz/FGV)", "Painel Geral, Painel de Risco", "6 h"),
    "focos": ("Focos de calor", "NASA FIRMS (VIIRS)", "Painel Geral, mapa operacional", "30 min"),
    "avisos_inmet": ("Avisos meteorológicos", "INMET", "Alertas Oficiais, Painel Geral", "5 min"),
    "ana_tel": ("Rios e chuva observados", "ANA (telemetria)", "Preparação & Resposta · Observado agora", "10 min"),
    "cemaden": ("Pluviômetros observados", "Cemaden (cópia do SGB)", "Preparação & Resposta · Observado agora", "10 min"),
}
# Fontes opcionais de uma aba só: se falharem, avisam dentro da aba, não na faixa vermelha de todas as telas.
SO_NA_ABA = {"ana_tel", "cemaden"}

_REG = {}
_TRAVA = threading.Lock()


def agora():
    return datetime.now(timezone.utc)


def hora_br(dt, com_data=True):
    """Texto 'dd/mm/aaaa HH:MM' em horário de Brasília. Aceita datetime com ou sem fuso (sem fuso = UTC)."""
    if dt is None:
        return "—"
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(FUSO).strftime("%d/%m/%Y %H:%M" if com_data else "%H:%M")


def registrar(chave, ok, detalhe=""):
    with _TRAVA:
        r = _REG.setdefault(chave, {"ultimo_ok": None, "ultima_falha": None, "ultima_tentativa": None, "detalhe": ""})
        r["ultima_tentativa"] = agora()
        if ok:
            r["ultimo_ok"] = r["ultima_tentativa"]
            r["detalhe"] = ""
        else:
            r["ultima_falha"] = r["ultima_tentativa"]
            r["detalhe"] = str(detalhe)[:200]


def registrar_lote(chave, n_ok, n_total):
    """Fonte consultada cidade a cidade (ex.: temperatura das 50 cidades). Funciona se ao menos uma respondeu;
    quando só parte respondeu, a observação diz quantas."""
    registrar(chave, n_ok > 0, "nenhuma cidade respondeu" if n_ok == 0 else "")
    if 0 < n_ok < n_total:
        with _TRAVA:
            _REG[chave]["detalhe"] = f"{n_ok} de {n_total} cidades responderam"


def registrar_reserva_em_disco(chave, quando):
    """O servidor reiniciou e a fonte falhou: o último resultado bom veio do disco. Marca a hora dele como último sucesso,
    para a tela dizer "cópia da última leitura boa" em vez de "indisponível"."""
    with _TRAVA:
        r = _REG.setdefault(chave, {"ultimo_ok": None, "ultima_falha": None, "ultima_tentativa": None, "detalhe": ""})
        if r["ultimo_ok"] is None:
            r["ultimo_ok"] = quando


def limpar():
    with _TRAVA:
        _REG.clear()


def estado(chave):
    """('ok' | 'reserva' | 'falha' | 'sem_consulta', registro)"""
    r = _REG.get(chave)
    if not r or not r["ultima_tentativa"]:
        return "sem_consulta", r
    if r["ultima_falha"] and (not r["ultimo_ok"] or r["ultima_falha"] >= r["ultimo_ok"]):
        return ("reserva" if r["ultimo_ok"] else "falha"), r
    return "ok", r


ROTULO_ESTADO = {"ok": "Respondeu", "reserva": "Falhou agora; usando último resultado bom",
                 "falha": "Sem resposta", "sem_consulta": "Ainda não consultada nesta sessão do servidor"}


def _ler_json(caminho):
    try:
        return json.loads(Path(caminho).read_text(encoding="utf-8"))
    except Exception:
        return None


def atualizacao_fichas():
    """(data da última atualização automática das fichas, nº de municípios) a partir de data/auto/_status.json."""
    s = _ler_json(STATUS_AUTO) or {}
    return s.get("executado_em"), s.get("municipios_atualizados"), s.get("erros") or []


def atualizacao_noticias():
    return (_ler_json(NOTICIAS) or {}).get("updated")


def resumo_linha():
    """Texto curto para o rodapé de cada tela."""
    estados = {k: estado(k)[0] for k in FONTES}
    consultadas = [k for k, e in estados.items() if e != "sem_consulta"]
    ok = [k for k in consultadas if estados[k] == "ok"]
    partes = [f"Página montada em {hora_br(agora())} (horário de Brasília)"]
    if consultadas:
        partes.append(f"fontes ao vivo que responderam: {len(ok)} de {len(consultadas)}")
        ultimos = [estado(k)[1]["ultimo_ok"] for k in ok]
        if ultimos:
            partes.append(f"dado ao vivo mais recente: {hora_br(max(ultimos), False)}")
        problemas = [FONTES[k][0].lower() for k in consultadas if estados[k] != "ok"]
        if problemas:
            partes.append("atenção: " + ", ".join(problemas) + " sem resposta agora")
    else:
        partes.append("esta tela não consulta fontes ao vivo")
    data_fichas, n, erros = atualizacao_fichas()
    if data_fichas:
        partes.append(f"fichas municipais atualizadas em {data_fichas}")
    return " · ".join(partes)


def fontes_com_problema():
    """([sem resposta nenhuma], [falhou agora mas há resultado bom anterior]) entre as fontes já consultadas."""
    estados = {k: estado(k)[0] for k in FONTES if k not in SO_NA_ABA}
    return ([FONTES[k][0] for k, e in estados.items() if e == "falha"],
            [FONTES[k][0] for k, e in estados.items() if e == "reserva"])


def aviso_fontes():
    """Faixa visível no topo da tela quando uma fonte ao vivo não respondeu. Não estima nada no lugar do dado."""
    fora, reserva = fontes_com_problema()
    if fora:
        st.error("**Fonte fora do ar:** " + ", ".join(fora) + ". Os números dessa fonte aparecem como “—”. "
                 "Em caso de risco, consulte os avisos oficiais do INMET, do Cemaden e da Defesa Civil (199).",
                 icon=":material/error:")
    if reserva:
        st.warning("**Atenção:** " + ", ".join(reserva) + " falhou na última consulta; a tela usa o último resultado "
                   "bom, que pode estar desatualizado. Veja a hora em Configurações → Saúde das fontes.",
                   icon=":material/warning:")


def rodape():
    st.caption("🕒 " + resumo_linha() + " · Detalhe em Configurações → Saúde das fontes.")


# ---------- teste ativo ----------
def _sondas():
    """Consulta mínima por fonte: (chave, url, params, cabeçalhos)."""
    try:
        chave_firms = str(st.secrets.get("FIRMS_MAP_KEY", "")).strip()
    except Exception:
        chave_firms = ""
    chave_firms = chave_firms or os.environ.get("FIRMS_MAP_KEY", "").strip()  # teste semanal no GitHub Actions
    sondas = [
        ("chuva", "https://api.open-meteo.com/v1/forecast",
         {"latitude": -19.92, "longitude": -43.94, "daily": "precipitation_sum", "forecast_days": 1, "timezone": "America/Sao_Paulo"}),
        ("temp", "https://api.open-meteo.com/v1/forecast",
         {"latitude": -19.92, "longitude": -43.94, "current": "temperature_2m", "timezone": "America/Sao_Paulo"}),
        ("ar", "https://air-quality-api.open-meteo.com/v1/air-quality",
         {"latitude": -19.92, "longitude": -43.94, "current": "us_aqi"}),
        ("dengue", "https://info.dengue.mat.br/api/alertcity",
         {"geocode": 3106200, "disease": "dengue", "format": "json", "ew_start": 1, "ew_end": 2, "ey_start": datetime.now(FUSO).year, "ey_end": datetime.now(FUSO).year}),
        ("avisos_inmet", "https://apiprevmet3.inmet.gov.br/avisos/ativos", {}),
    ]
    if chave_firms:
        sondas.append(("focos", f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{chave_firms}/VIIRS_NOAA20_NRT/-44.2,-20.0,-43.7,-19.7/1", {}))
    return sondas


def testar_fontes(get=requests.get):
    """Faz uma consulta mínima em cada fonte e devolve [{chave, ok, ms, http, mensagem}]. Também registra o resultado."""
    saida = []
    for chave, url, params in _sondas():
        t0 = time.time()
        try:
            r = get(url, params=params or None, timeout=(5, 15), headers={"User-Agent": "ORMBH-IA/saude"})
            r.raise_for_status()
            ok, msg, cod = True, "respondeu", getattr(r, "status_code", 200)
        except Exception as exc:
            ok, msg, cod = False, exc.__class__.__name__, getattr(getattr(exc, "response", None), "status_code", None)
        registrar(chave, ok, "" if ok else msg)
        saida.append({"chave": chave, "ok": ok, "ms": int((time.time() - t0) * 1000), "http": cod, "mensagem": msg})
    if not any(s["chave"] == "focos" for s in saida):
        saida.append({"chave": "focos", "ok": False, "ms": 0, "http": None, "mensagem": "FIRMS_MAP_KEY não configurada (não testada)"})
    return saida
