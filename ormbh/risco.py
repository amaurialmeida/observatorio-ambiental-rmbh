"""Painel de Risco: chuva (Open-Meteo) e dengue (InfoDengue) por município.

As funções `buscar_*` não dependem do Streamlit (podem ser testadas à parte).
Nada é estimado: se uma fonte não responder, o campo fica vazio e o painel mostra o último
resultado bom (com a hora) ou "indisponível".

Os limites de chuva são uma referência aproximada, inspirada nos níveis de chuva intensa
do INMET (50 e 100 mm por dia). O alerta oficial é o do INMET, do Cemaden e da Defesa Civil.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone

import numpy as np
import pandas as pd
import requests
import streamlit as st

from .config import COORDENADAS_MUNICIPIOS, MUNICIPIOS

OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
INFODENGUE = "https://info.dengue.mat.br/api/alertcity"
NIVEIS = ["Baixo", "Atenção", "Alto", "Crítico"]
SELOS = ["🟢 Baixo", "🟡 Atenção", "🟠 Alto", "🔴 Crítico"]
LIMITES_CHUVA_DIA = (20, 50, 100)  # mm/dia: Atenção, Alto, Crítico

_ULTIMO = {}  # último resultado bom por fonte: {"chuva": (dados, datahora)}


def nivel_chuva(max_dia_mm):
    """0-3 a partir da maior chuva diária prevista (mm)."""
    if max_dia_mm is None:
        return None
    return sum(max_dia_mm >= lim for lim in LIMITES_CHUVA_DIA)


def _agora():
    return datetime.now(timezone.utc)


def buscar_chuva(get=requests.get, hoje=None):
    """Chuva dos últimos 7 dias e previsão dos próximos 7 (hoje incluído), por município.

    Devolve {município: {"passado_mm", "previsao_mm", "max_dia_mm", "dias": [(data, mm, é_previsão)]}}.
    """
    nomes = [n for n in MUNICIPIOS.values() if n in COORDENADAS_MUNICIPIOS]
    hoje = hoje or date.today()
    saida = {}
    for i in range(0, len(nomes), 17):
        lote = nomes[i:i + 17]
        params = {
            "latitude": ",".join(str(COORDENADAS_MUNICIPIOS[n][0]) for n in lote),
            "longitude": ",".join(str(COORDENADAS_MUNICIPIOS[n][1]) for n in lote),
            "daily": "precipitation_sum", "past_days": 7, "forecast_days": 7,
            "timezone": "America/Sao_Paulo",
        }
        r = get(OPEN_METEO, params=params, timeout=(10, 45))
        r.raise_for_status()
        dados = r.json()
        if isinstance(dados, dict):
            dados = [dados]
        if len(dados) != len(lote):
            raise ValueError("Open-Meteo devolveu um número inesperado de locais")
        for nome, d in zip(lote, dados):
            dias = d["daily"]["time"]
            mm = d["daily"]["precipitation_sum"]
            serie = []
            for dia, v in zip(dias, mm):
                if v is None:
                    continue
                data = date.fromisoformat(dia)
                serie.append((data, float(v), data >= hoje))
            passado = [v for _, v, prev in serie if not prev]
            futuro = [v for _, v, prev in serie if prev]
            if not passado or not futuro:
                continue
            saida[nome] = {"passado_mm": round(sum(passado), 1), "previsao_mm": round(sum(futuro), 1),
                           "max_dia_mm": round(max(futuro), 1), "dias": serie}
    if not saida:
        raise ValueError("Open-Meteo sem dados")
    return saida


def _semana_dengue(nome, codigo, get, hoje):
    ano = hoje.year
    params = {"geocode": codigo, "disease": "dengue", "format": "json",
              "ew_start": 1, "ew_end": 53, "ey_start": ano - 1, "ey_end": ano}
    r = get(INFODENGUE, params=params, timeout=(10, 45))
    r.raise_for_status()
    linhas = r.json()
    if not isinstance(linhas, list) or not linhas:
        return nome, None
    linhas = sorted(linhas, key=lambda x: x.get("data_iniSE", 0))[-12:]
    serie = []
    for l in linhas:
        try:
            ini = datetime.fromtimestamp(int(l["data_iniSE"]) / 1000, tz=timezone.utc).date()
        except (KeyError, TypeError, ValueError):
            continue
        serie.append({"inicio": ini, "se": l.get("SE"), "casos": l.get("casos"),
                      "casos_est": l.get("casos_est"), "inc": l.get("p_inc100k"), "nivel": l.get("nivel")})
    if not serie:
        return nome, None
    return nome, serie


def buscar_dengue(get=requests.get, hoje=None):
    """Últimas 12 semanas do InfoDengue por município: {município: [semanas]}.

    Municípios que não responderem ficam de fora; se nenhum responder, levanta erro.
    """
    hoje = hoje or date.today()
    codigos = {n: c for c, n in MUNICIPIOS.items()}

    def uma(nome):
        try:
            return _semana_dengue(nome, codigos[nome], get, hoje)
        except Exception:
            return nome, None

    with ThreadPoolExecutor(max_workers=6) as pool:
        resultados = list(pool.map(uma, codigos))
    saida = {n: s for n, s in resultados if s}
    if not saida:
        raise ValueError("InfoDengue sem dados")
    return saida


def com_reserva(chave, funcao):
    """Executa a consulta; se falhar, devolve o último resultado bom da sessão do servidor.

    Retorna (dados_ou_None, datahora_UTC_ou_None, é_reserva). Nunca levanta erro.
    """
    try:
        dados = funcao()
        _ULTIMO[chave] = (dados, _agora())
        return dados, _ULTIMO[chave][1], False
    except Exception:
        if chave in _ULTIMO:
            dados, quando = _ULTIMO[chave]
            return dados, quando, True
        return None, None, True


def ultima_semana(serie):
    """Última semana com casos informados (as mais recentes podem vir vazias)."""
    for s in reversed(serie or []):
        if s.get("casos") is not None and s.get("nivel") is not None:
            return s
    return None


def tendencia(serie):
    """Compara os casos estimados das últimas 3 semanas com as 3 anteriores."""
    vals = [s.get("casos_est") if s.get("casos_est") is not None else s.get("casos") for s in (serie or [])]
    vals = [v for v in vals if v is not None]
    if len(vals) < 6:
        return "—"
    atual, anterior = sum(vals[-3:]), sum(vals[-6:-3])
    if anterior == 0:
        return "▲" if atual > 0 else "="
    var = (atual - anterior) / anterior
    return "▲ subindo" if var > 0.15 else ("▼ caindo" if var < -0.15 else "= estável")


# ---------------------------------------------------------------------------
# Consultas com cache (compartilhadas pelo Painel de Risco e pelo Mapa Hexagonal)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=1800, show_spinner=False)
def chuva_cache():
    return buscar_chuva()


@st.cache_data(ttl=21600, show_spinner=False)
def dengue_cache():
    return buscar_dengue()


# Lentes de risco do Mapa Hexagonal: cor por NÍVEL (faixas fixas), não por posição relativa.
CORES_NIVEL = [[76, 175, 80, 235], [242, 201, 76, 235], [240, 140, 50, 240], [205, 48, 44, 245]]
COR_SEM_DADOS = [150, 150, 150, 190]
LENTES_RISCO = {
    "Dengue · nível de alerta": {"fonte": "dengue", "nivel": "dengue_nivel", "valor": "dengue_inc",
                                  "unidade": "casos/100 mil"},
    "Chuva · máx. diário previsto": {"fonte": "chuva", "nivel": "chuva_nivel", "valor": "chuva_max_dia",
                                      "unidade": "mm"},
}
COLUNAS_RISCO = {
    "dengue": ["dengue_nivel", "dengue_inc", "dengue_casos", "dengue_se", "dengue_tend"],
    "chuva": ["chuva_nivel", "chuva_max_dia", "chuva_prev_mm", "chuva_passado_mm"],
}


def acrescentar_risco(hexes, lente):
    """Acrescenta ao quadro de hexágonos as colunas da lente de risco escolhida.

    Só os 34 municípios da RMBH entram (os códigos do Colar ainda não foram conferidos);
    os demais, e qualquer município sem resposta da fonte, ficam sem dado (cinza).
    Devolve (hexes, meta) com meta = {"quando", "reserva", "indisponivel"}.
    """
    cfg = LENTES_RISCO[lente]
    hexes = hexes.copy()
    for col in COLUNAS_RISCO[cfg["fonte"]]:
        hexes[col] = np.nan
    if cfg["fonte"] == "chuva":
        dados, quando, reserva = com_reserva("chuva", chuva_cache)
        for i, nome in hexes["municipio"].items():
            c = (dados or {}).get(nome)
            if c:
                hexes.loc[i, ["chuva_max_dia", "chuva_prev_mm", "chuva_passado_mm"]] = [
                    c["max_dia_mm"], c["previsao_mm"], c["passado_mm"]]
                hexes.loc[i, "chuva_nivel"] = nivel_chuva(c["max_dia_mm"])
    else:
        dados, quando, reserva = com_reserva("dengue", dengue_cache)
        hexes["dengue_tend"] = hexes["dengue_tend"].astype(object)
        for i, nome in hexes["municipio"].items():
            serie = (dados or {}).get(nome)
            sem = ultima_semana(serie)
            if sem:
                try:
                    nivel = min(max(int(sem["nivel"]) - 1, 0), 3)
                except (TypeError, ValueError):
                    continue
                hexes.loc[i, ["dengue_nivel", "dengue_inc", "dengue_casos", "dengue_se"]] = [
                    nivel, sem.get("inc") if sem.get("inc") is not None else np.nan,
                    sem.get("casos") if sem.get("casos") is not None else np.nan, sem.get("se") or np.nan]
                hexes.at[i, "dengue_tend"] = tendencia(serie)
    return hexes, {"quando": quando, "reserva": reserva, "indisponivel": dados is None}


def texto_tooltip(lente, linha):
    """Texto do balão do hexágono para uma lente de risco."""
    nome = linha["municipio"]
    cfg = LENTES_RISCO[lente]
    nivel = linha.get(cfg["nivel"])
    if pd.isna(nivel):
        return f"{nome}\n{lente}\nSem dados desta fonte (RMBH apenas; Colar ainda não incluído)"
    rotulo = NIVEIS[int(nivel)]
    if cfg["fonte"] == "dengue":
        inc = linha.get("dengue_inc")
        casos = linha.get("dengue_casos")
        return (f"{nome}\nDengue · semana {int(linha['dengue_se']) if pd.notna(linha.get('dengue_se')) else '—'}\n"
                f"Nível: {rotulo}\nIncidência: {inc:.1f}/100 mil\nCasos: {int(casos) if pd.notna(casos) else '—'}\n"
                f"Tendência: {linha.get('dengue_tend') or '—'}")
    return (f"{nome}\nMáx. diário previsto: {linha['chuva_max_dia']:.0f} mm\nPrevisão 7 dias: "
            f"{linha['chuva_prev_mm']:.0f} mm\nÚltimos 7 dias: {linha['chuva_passado_mm']:.0f} mm\nNível: {rotulo}")
