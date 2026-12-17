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

from . import reserva, saude
from .config import COORDENADAS_MUNICIPIOS, MUNICIPIOS_TODOS

OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
INFODENGUE = "https://info.dengue.mat.br/api/alertcity"
NIVEIS = ["Baixo", "Atenção", "Alto", "Crítico"]
# Sem emoji: 🟢🟡🟠 (Unicode 12) viram quadrado no Chrome do Windows 10. A cor vem do estilo da célula (estilo_niveis).
SELOS = ["Baixo", "Atenção", "Alto", "Crítico"]
LIMITES_CHUVA_DIA = (20, 50, 100)  # mm/dia: Atenção, Alto, Crítico

_ULTIMO = {}  # último resultado bom por fonte: {"chuva": (dados, datahora)}


TEXTO_LIMIARES = (":material/science: **Limiares em validação.** As faixas de chuva (20, 50 e 100 mm/dia), qualidade do ar (AQI 50, 100 e 150) e focos de calor "
                  "(1, 3 e 10 em 48 h) são referências provisórias, ainda não validadas pela Defesa Civil. Dengue usa os níveis do InfoDengue. "
                  "Não use estas faixas como critério de decisão.")


def estilo_niveis(df, colunas, cores=None):
    """Pinta as células cujo texto é um nível (Baixo/Atenção/Alto/Crítico). Funciona em qualquer navegador, sem emoji."""
    cores = cores or {n: c for n, c in zip(NIVEIS, CORES_NIVEL)}

    def pinta(v):
        c = cores.get(v)
        if not c:
            return ""
        return f"background-color: rgb({c[0]},{c[1]},{c[2]}); color: {'#ffffff' if v in ('Crítico',) else '#14201a'}; font-weight: 600"
    sty = df.style
    aplicar = getattr(sty, "map", None) or sty.applymap
    return aplicar(pinta, subset=[c for c in colunas if c in df.columns])


def legenda_niveis_html():
    """Legenda de níveis com bolinhas desenhadas em CSS (sem emoji)."""
    itens = "".join(f"<span style='white-space:nowrap'><span style='color:rgb({c[0]},{c[1]},{c[2]});font-size:15px'>&#9679;</span> {n}</span>"
                    for n, c in zip(NIVEIS, CORES_NIVEL))
    return itens + "<span style='white-space:nowrap'><span style='color:#94a3b8;font-size:15px'>&#9679;</span> Sem dados</span>"


def aviso_limiares(curto=False):
    """Etiqueta fixa mostrada onde os níveis de risco aparecem."""
    st.caption(":material/science: Limiares em validação com a Defesa Civil (referências provisórias)." if curto else TEXTO_LIMIARES)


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
    nomes = [n for n in MUNICIPIOS_TODOS.values() if n in COORDENADAS_MUNICIPIOS]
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
    codigos = {n: c for c, n in MUNICIPIOS_TODOS.items()}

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


# ---------------------------------------------------------------------------
# Qualidade do ar (modelo CAMS via Open-Meteo) e focos de calor (NASA FIRMS)
# ---------------------------------------------------------------------------
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
FIRMS_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
FIRMS_BBOX = "-45.2,-20.7,-43.0,-19.0"  # oeste,sul,leste,norte: RMBH + Colar com folga
FIRMS_SENSORES = ("VIIRS_NOAA20_NRT", "VIIRS_NOAA21_NRT")
FIRMS_DIAS = 2
LIMITES_AQI = (50, 100, 150)       # AQI US: Atenção acima de 50, Alto acima de 100, Crítico acima de 150
LIMITES_FOCOS = (1, 3, 10)         # focos em 48 h: Atenção ≥1, Alto ≥3, Crítico ≥10 (referência aproximada)


class SemChave(Exception):
    """A chave gratuita da NASA FIRMS não foi configurada."""


def nivel_ar(aqi):
    """0-3 a partir do AQI US (modelo)."""
    if aqi is None:
        return None
    return sum(aqi > lim for lim in LIMITES_AQI)


def nivel_focos(n):
    """0-3 a partir do número de focos nas últimas 48 h."""
    if n is None:
        return None
    return sum(n >= lim for lim in LIMITES_FOCOS)


def buscar_ar(get=requests.get):
    """Qualidade do ar atual (modelo CAMS global) dos 50 municípios, em lotes de 17 coordenadas.

    Devolve {município: {"aqi", "pm25", "pm10", "hora"}}. É modelo, não medição de estação.
    """
    nomes = [n for n in MUNICIPIOS_TODOS.values() if n in COORDENADAS_MUNICIPIOS]
    saida = {}
    for i in range(0, len(nomes), 17):
        lote = nomes[i:i + 17]
        params = {"latitude": ",".join(str(COORDENADAS_MUNICIPIOS[n][0]) for n in lote),
                  "longitude": ",".join(str(COORDENADAS_MUNICIPIOS[n][1]) for n in lote),
                  "current": "us_aqi,pm2_5,pm10", "domains": "cams_global", "timezone": "GMT"}
        r = get(AIR_URL, params=params, timeout=(10, 45))
        r.raise_for_status()
        dados = r.json()
        if isinstance(dados, dict):
            dados = [dados]
        if len(dados) != len(lote):
            raise ValueError("Open-Meteo (ar) devolveu um número inesperado de locais")
        for nome, d in zip(lote, dados):
            c = d.get("current") or {}
            if c.get("us_aqi") is None:
                continue
            saida[nome] = {"aqi": float(c["us_aqi"]), "pm25": c.get("pm2_5"), "pm10": c.get("pm10"),
                           "hora": c.get("time")}
    if not saida:
        raise ValueError("Open-Meteo (ar) sem dados")
    return saida


def buscar_temperatura(get=requests.get):
    """Temperatura atual (°C, modelo/estação mais próxima do Open-Meteo) dos 50 municípios, em lotes de 17."""
    nomes = [n for n in MUNICIPIOS_TODOS.values() if n in COORDENADAS_MUNICIPIOS]
    saida = {}
    for i in range(0, len(nomes), 17):
        lote = nomes[i:i + 17]
        params = {"latitude": ",".join(str(COORDENADAS_MUNICIPIOS[n][0]) for n in lote),
                  "longitude": ",".join(str(COORDENADAS_MUNICIPIOS[n][1]) for n in lote),
                  "current": "temperature_2m", "timezone": "GMT"}
        r = get("https://api.open-meteo.com/v1/forecast", params=params, timeout=(10, 45))
        r.raise_for_status()
        dados = r.json()
        if isinstance(dados, dict):
            dados = [dados]
        if len(dados) != len(lote):
            raise ValueError("Open-Meteo (temperatura) devolveu um número inesperado de locais")
        for nome, d in zip(lote, dados):
            t = (d.get("current") or {}).get("temperature_2m")
            if t is not None:
                saida[nome] = float(t)
    if not saida:
        raise ValueError("Open-Meteo (temperatura) sem dados")
    return saida


def _poligonos(geo):
    """Lista de geometrias shapely de um GeoJSON do IBGE (FeatureCollection, Feature ou geometria)."""
    from shapely.geometry import shape
    if not isinstance(geo, dict):
        return []
    if geo.get("type") == "FeatureCollection":
        return [shape(f["geometry"]) for f in geo.get("features", []) if f.get("geometry")]
    if geo.get("type") == "Feature":
        return [shape(geo["geometry"])] if geo.get("geometry") else []
    return [shape(geo)] if geo.get("type") else []


def contar_focos(pontos, malhas):
    """Conta focos por município. pontos: [(lat, lon, frp)]; malhas: [{"municipio", "geo"}].

    Devolve {município: {"n": int, "frp_max": float|None}} para todo município com malha (zero incluído).
    """
    from shapely.geometry import Point
    from shapely.prepared import prep
    saida = {}
    for m in malhas:
        polis = [(g.bounds, prep(g)) for g in _poligonos(m.get("geo"))]
        if not polis:
            continue
        dentro = []
        for lat, lon, frp in pontos:
            for (x0, y0, x1, y1), pg in polis:
                if x0 <= lon <= x1 and y0 <= lat <= y1 and pg.contains(Point(lon, lat)):
                    dentro.append(frp)
                    break
        valores = [f for f in dentro if f is not None]
        saida[m["municipio"]] = {"n": len(dentro), "frp_max": max(valores) if valores else None}
    return saida


def pontos_focos(chave, get=requests.get):
    """Focos de calor VIIRS (NOAA-20 e NOAA-21) das últimas 48 h: [(lat, lon, frp)]. Confiança baixa ('l') é descartada.

    Exige a chave gratuita da NASA FIRMS. Levanta ValueError se nenhum sensor responder."""
    import csv
    import io
    if not chave:
        raise SemChave("FIRMS_MAP_KEY não configurada")
    pontos, respondeu = [], 0
    for sensor in FIRMS_SENSORES:
        try:
            r = get(f"{FIRMS_URL}/{chave}/{sensor}/{FIRMS_BBOX}/{FIRMS_DIAS}", timeout=(10, 45))
            r.raise_for_status()
            linhas = list(csv.DictReader(io.StringIO(r.text)))
            if linhas and "latitude" not in linhas[0]:
                raise ValueError("resposta inesperada da FIRMS")
        except Exception:
            continue
        respondeu += 1
        for l in linhas:
            if str(l.get("confidence", "")).strip().lower() in ("l", "low"):
                continue
            try:
                frp = float(l["frp"]) if l.get("frp") not in (None, "") else None
                pontos.append((float(l["latitude"]), float(l["longitude"]), frp))
            except (KeyError, ValueError):
                continue
    if not respondeu:
        raise ValueError("NASA FIRMS sem resposta")
    return pontos


def buscar_focos(chave, malhas, get=requests.get):
    """Focos de calor das últimas 48 h contados por município (ver pontos_focos)."""
    return contar_focos(pontos_focos(chave, get), malhas)


def chave_firms():
    try:
        return str(st.secrets.get("FIRMS_MAP_KEY", "")).strip()
    except Exception:
        return ""


def com_reserva(chave, funcao):
    """Executa a consulta; se falhar, devolve o último resultado bom da sessão do servidor.

    Retorna (dados_ou_None, datahora_UTC_ou_None, é_reserva). Nunca levanta erro.
    """
    try:
        dados = funcao()
        _ULTIMO[chave] = (dados, _agora())
        saude.registrar(chave, True)
        reserva.gravar(chave, dados, _ULTIMO[chave][1])
        return dados, _ULTIMO[chave][1], False
    except Exception as exc:
        saude.registrar(chave, False, exc.__class__.__name__)
        if chave not in _ULTIMO:  # o servidor acabou de reiniciar: tenta a cópia em disco
            guardado = reserva.ler(chave)
            if guardado:
                _ULTIMO[chave] = guardado
                saude.registrar_reserva_em_disco(chave, guardado[1])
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


@st.cache_data(ttl=1800, show_spinner=False)
def ar_cache():
    return buscar_ar()


@st.cache_data(ttl=1800, show_spinner=False)
def temp_cache():
    return buscar_temperatura()


@st.cache_data(ttl=1800, show_spinner=False)
def focos_cache(chave):
    from .malhas import carregar_malhas_50
    return buscar_focos(chave, carregar_malhas_50())


@st.cache_data(ttl=1800, show_spinner=False)
def focos_pontos_cache(chave):
    return pontos_focos(chave)


# Lentes de risco do Mapa Hexagonal: cor por NÍVEL (faixas fixas), não por posição relativa.
CORES_NIVEL = [[76, 175, 80, 235], [242, 201, 76, 235], [240, 140, 50, 240], [205, 48, 44, 245]]
COR_SEM_DADOS = [150, 150, 150, 190]
LENTES_RISCO = {
    "Dengue · nível de alerta": {"fonte": "dengue", "nivel": "dengue_nivel", "valor": "dengue_inc",
                                  "unidade": "casos/100 mil"},
    "Chuva · máx. diário previsto": {"fonte": "chuva", "nivel": "chuva_nivel", "valor": "chuva_max_dia",
                                      "unidade": "mm"},
    "Ar · AQI (modelo)": {"fonte": "ar", "nivel": "ar_nivel", "valor": "ar_aqi", "unidade": "AQI US"},
    "Fogo · focos em 48 h": {"fonte": "focos", "nivel": "focos_nivel", "valor": "focos_n", "unidade": "focos"},
}
COLUNAS_RISCO = {
    "dengue": ["dengue_nivel", "dengue_inc", "dengue_casos", "dengue_se", "dengue_tend"],
    "chuva": ["chuva_nivel", "chuva_max_dia", "chuva_prev_mm", "chuva_passado_mm"],
    "ar": ["ar_nivel", "ar_aqi", "ar_pm25", "ar_pm10"],
    "focos": ["focos_nivel", "focos_n", "focos_frp"],
}


def acrescentar_risco(hexes, lente):
    """Acrescenta ao quadro de hexágonos as colunas da lente de risco escolhida.

    Entram os 50 municípios (RMBH + Colar); qualquer município sem resposta da fonte fica sem dado (cinza).
    Devolve (hexes, meta) com meta = {"quando", "reserva", "indisponivel"}.
    """
    cfg = LENTES_RISCO[lente]
    hexes = hexes.copy()
    for col in COLUNAS_RISCO[cfg["fonte"]]:
        hexes[col] = np.nan
    if cfg["fonte"] == "focos":
        chave = chave_firms()
        if not chave:
            return hexes, {"quando": None, "reserva": False, "indisponivel": True, "sem_chave": True}
        dados, quando, reserva = com_reserva("focos", lambda: focos_cache(chave))
        for i, nome in hexes["municipio"].items():
            f = (dados or {}).get(nome)
            if f is not None:
                hexes.loc[i, ["focos_n", "focos_frp", "focos_nivel"]] = [
                    f["n"], f["frp_max"] if f["frp_max"] is not None else np.nan, nivel_focos(f["n"])]
        return hexes, {"quando": quando, "reserva": reserva, "indisponivel": dados is None, "sem_chave": False}
    if cfg["fonte"] == "ar":
        dados, quando, reserva = com_reserva("ar", ar_cache)
        for i, nome in hexes["municipio"].items():
            a = (dados or {}).get(nome)
            if a:
                hexes.loc[i, ["ar_aqi", "ar_pm25", "ar_pm10", "ar_nivel"]] = [
                    a["aqi"], a["pm25"] if a["pm25"] is not None else np.nan,
                    a["pm10"] if a["pm10"] is not None else np.nan, nivel_ar(a["aqi"])]
        return hexes, {"quando": quando, "reserva": reserva, "indisponivel": dados is None, "sem_chave": False}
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
    return hexes, {"quando": quando, "reserva": reserva, "indisponivel": dados is None, "sem_chave": False}


def texto_tooltip(lente, linha):
    """Texto do balão do hexágono para uma lente de risco."""
    nome = linha["municipio"]
    cfg = LENTES_RISCO[lente]
    nivel = linha.get(cfg["nivel"])
    if pd.isna(nivel):
        return f"{nome}\n{lente}\nSem dados desta fonte"
    rotulo = NIVEIS[int(nivel)]
    if cfg["fonte"] == "dengue":
        inc = linha.get("dengue_inc")
        casos = linha.get("dengue_casos")
        return (f"{nome}\nDengue · semana {int(linha['dengue_se']) if pd.notna(linha.get('dengue_se')) else '—'}\n"
                f"Nível: {rotulo}\nIncidência: {inc:.1f}/100 mil\nCasos: {int(casos) if pd.notna(casos) else '—'}\n"
                f"Tendência: {linha.get('dengue_tend') or '—'}")
    if cfg["fonte"] == "ar":
        pm25, pm10 = linha.get("ar_pm25"), linha.get("ar_pm10")
        return (f"{nome}\nQualidade do ar (modelo CAMS)\nAQI US: {linha['ar_aqi']:.0f} · {rotulo}\n"
                f"PM2.5: {'—' if pd.isna(pm25) else f'{pm25:.0f} µg/m³'}\nPM10: {'—' if pd.isna(pm10) else f'{pm10:.0f} µg/m³'}")
    if cfg["fonte"] == "focos":
        frp = linha.get("focos_frp")
        return (f"{nome}\nFocos de calor (últimas 48 h)\nDetecções: {int(linha['focos_n'])} · {rotulo}\n"
                f"Potência máx.: {'—' if pd.isna(frp) else f'{frp:.0f} MW'}")
    return (f"{nome}\nMáx. diário previsto: {linha['chuva_max_dia']:.0f} mm\nPrevisão 7 dias: "
            f"{linha['chuva_prev_mm']:.0f} mm\nÚltimos 7 dias: {linha['chuva_passado_mm']:.0f} mm\nNível: {rotulo}")
