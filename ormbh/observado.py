"""Dados OBSERVADOS (medições) de rios e chuva: ANA (telemetria) e Cemaden (pluviômetros, cópia publicada pelo SGB).

Sem Streamlit aqui, para poder testar. Regras:
- É medição bruta de estação, sem validação: pode haver sensor com defeito, estação parada ou leitura atrasada.
  Nada é completado nem estimado: estação sem leitura recente aparece como tal.
- O formato das respostas da ANA e do Cemaden foi lido da documentação pública, ainda não de uma resposta real
  (o ambiente de desenvolvimento não alcança esses sites). Por isso o leitor é tolerante e o workflow
  "Sondar fontes observadas" confere as respostas reais e gera um relatório.
"""
import math
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import requests

from .config import COORDENADAS_MUNICIPIOS

ANA = "https://telemetriaws1.ana.gov.br/ServiceANA.asmx"
CEMADEN = "https://geoportal.sgb.gov.br/server/rest/services/Cemaden/MapServer/0/query"
UA = {"User-Agent": "ORMBH-IA/observado (+https://github.com/amaurialmeida/observatorio-ambiental-rmbh)"}
BBOX = (-44.55, -20.45, -43.35, -19.15)  # lon_min, lat_min, lon_max, lat_max (RMBH + Colar)
BRT = timezone(timedelta(hours=-3))
MAX_ESTACOES = 60
LIMITE_RECENTE_H = 6


# ------------------------------------------------------------------ utilidades
def ler_xml(texto):
    """Linhas (dicts com chaves em minúsculas) de uma resposta XML da ANA. Recusa DOCTYPE/ENTITY (proteção contra XML malicioso)."""
    if re.search(r"<!(DOCTYPE|ENTITY)", texto, re.I):
        raise ValueError("resposta XML recusada (declara DOCTYPE/ENTITY)")
    raiz = ET.fromstring(texto)
    linhas = []
    dentro_do_esquema = set()
    for sch in raiz.iter():
        if str(sch.tag).lower().endswith("}schema") or str(sch.tag).lower() == "schema":
            dentro_do_esquema.update(id(x) for x in sch.iter())
    for el in raiz.iter():
        if id(el) in dentro_do_esquema:
            continue
        filhos = list(el)
        if len(filhos) >= 2 and all(len(f) == 0 for f in filhos):
            linhas.append({re.sub(r"^\{.*\}", "", f.tag).lower(): (f.text or "").strip() for f in filhos})
    return linhas


def _campo(d, *nomes):
    for n in nomes:
        v = d.get(n)
        if v not in (None, ""):
            return v
    return None


def _num(txt):
    try:
        v = float(str(txt).replace(",", "."))
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def parse_dt(txt, fuso=BRT):
    """datetime com fuso a partir dos formatos comuns; None se não entender."""
    if not txt:
        return None
    t = str(txt).strip().replace("T", " ")
    t = re.sub(r"(\.\d+)?(Z|[+-]\d\d:?\d\d)?$", lambda m: m.group(2) or "", t) if re.search(r"\d\d:\d\d:\d\d\.\d+", t) else t
    for f in ("%Y-%m-%d %H:%M:%S%z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%Y-%m-%d%z", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            d = datetime.strptime(t.replace("Z", "+0000"), f)
            return d if d.tzinfo else d.replace(tzinfo=fuso)
        except ValueError:
            continue
    return None


def idade_horas(dt, agora):
    return None if dt is None else (agora - dt).total_seconds() / 3600


def situacao_leitura(idade):
    if idade is None:
        return "sem leitura"
    if idade < 0:
        return "hora no futuro (confira)"
    return "recente" if idade <= LIMITE_RECENTE_H else "desatualizada"


def dentro(lat, lon):
    return lat is not None and lon is not None and BBOX[1] <= lat <= BBOX[3] and BBOX[0] <= lon <= BBOX[2]


def municipio_mais_proximo(lat, lon, limite_km=25):
    """Município (entre os 50) com o centro mais próximo, se estiver a até limite_km. É só uma referência de localização."""
    melhor, dmin = None, None
    for nome, (la, lo) in COORDENADAS_MUNICIPIOS.items():
        d = 111.0 * math.hypot(lat - la, (lon - lo) * math.cos(math.radians(lat)))
        if dmin is None or d < dmin:
            melhor, dmin = nome, d
    return melhor if dmin is not None and dmin <= limite_km else None


# ------------------------------------------------------------------ ANA
def estacoes_ana(get=requests.get):
    """Estações telemétricas ativas da ANA dentro da região. [{codigo, nome, lat, lon, rio, operadora, municipio, municipio_ref}]."""
    r, ultimo = None, None
    for tentativa in range(3):  # o servidor da ANA às vezes devolve 504; a lista costuma vir na tentativa seguinte
        try:
            r = get(f"{ANA}/ListaEstacoesTelemetricas", params={"statusEstacoes": "0", "origem": ""}, headers=UA, timeout=(10, 90))
            r.raise_for_status()
            linhas = ler_xml(r.text)
            break
        except (requests.RequestException, ValueError, ET.ParseError) as e:
            r, ultimo = None, e
            if tentativa < 2:
                time.sleep(4 * (tentativa + 1))
    if r is None:
        raise ultimo
    saida = []
    for d in linhas:
        cod = _campo(d, "codestacao", "codigoestacao", "codigo")
        lat, lon = _num(_campo(d, "latitude", "lat")), _num(_campo(d, "longitude", "lon", "long"))
        if not cod or not dentro(lat, lon):
            continue
        saida.append({"codigo": cod, "nome": _campo(d, "nomeestacao", "nome", "nmestacao") or cod, "lat": lat, "lon": lon,
                      "rio": _campo(d, "nomerio", "rio", "nmrio"), "operadora": _campo(d, "operadora", "sgoper", "responsavel", "sigla_operadora", "entidade"),
                      "municipio": _campo(d, "municipio", "nmmunicipio", "nomemunicipio"), "municipio_ref": municipio_mais_proximo(lat, lon)})
    if len({e["codigo"] for e in saida}) != len(saida):
        vistos, unicos = set(), []
        for e in saida:
            if e["codigo"] not in vistos:
                vistos.add(e["codigo"])
                unicos.append(e)
        saida = unicos
    return saida


def leituras_ana(codigo, agora, get=requests.get):
    """Última leitura e chuva acumulada nas últimas 24 h de uma estação. Campos ausentes ficam None."""
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):  # a documentação pública não fixa o formato da data: tenta os dois
        r = get(f"{ANA}/DadosHidrometeorologicos", headers=UA, timeout=(10, 40), params={
            "codEstacao": codigo, "dataInicio": (agora - timedelta(days=2)).astimezone(BRT).strftime(formato), "dataFim": agora.astimezone(BRT).strftime(formato)})
        r.raise_for_status()
        linhas = [d for d in ler_xml(r.text) if _campo(d, "datahora", "data_hora", "data")]
        if linhas:
            break
    pontos = []
    for d in linhas:
        dt = parse_dt(_campo(d, "datahora", "data_hora", "data"))
        if dt and dt <= agora + timedelta(hours=1):
            pontos.append((dt, _num(_campo(d, "nivel", "cota")), _num(_campo(d, "chuva", "precipitacao")), _num(_campo(d, "vazao"))))
    if not pontos:
        return {"ultima": None, "nivel": None, "vazao": None, "chuva_24h": None, "n": 0}
    pontos.sort(key=lambda p: p[0])
    ultima = pontos[-1]
    ult_nivel = next((p for p in reversed(pontos) if p[1] is not None), None)
    chuvas = [p[2] for p in pontos if p[2] is not None and p[0] >= agora - timedelta(hours=24)]
    return {"ultima": ultima[0], "nivel": ult_nivel[1] if ult_nivel else None, "nivel_em": ult_nivel[0] if ult_nivel else None,
            "vazao": ultima[3], "chuva_24h": round(sum(chuvas), 1) if chuvas else None, "n": len(pontos)}


def ana(get=requests.get, agora=None):
    """Estações da região com a última leitura de cada uma. Levanta erro se a lista de estações não puder ser lida."""
    agora = agora or datetime.now(timezone.utc)
    ests = estacoes_ana(get)[:MAX_ESTACOES]

    def uma(e):
        try:
            return {**e, **leituras_ana(e["codigo"], agora, get), "erro": None}
        except Exception as exc:
            return {**e, "ultima": None, "nivel": None, "vazao": None, "chuva_24h": None, "n": 0, "erro": exc.__class__.__name__}
    with ThreadPoolExecutor(max_workers=8) as ex:
        lista = list(ex.map(uma, ests))
    for e in lista:
        e["idade_h"] = idade_horas(e["ultima"], agora)
        e["situacao"] = situacao_leitura(e["idade_h"])
    return lista


# ------------------------------------------------------------------ Cemaden (cópia publicada pelo SGB)
def cemaden(get=requests.get, agora=None):
    """Estações do Cemaden em Minas Gerais dentro da região, com chuva e hora informadas. Levanta erro se a consulta falhar."""
    agora = agora or datetime.now(timezone.utc)
    params = {"where": "uf='MG'", "outFields": "*", "returnGeometry": "false", "f": "json", "resultRecordCount": 2000,
              "geometry": f"{BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]}", "geometryType": "esriGeometryEnvelope", "inSR": 4326, "spatialRel": "esriSpatialRelIntersects"}
    d, ultimo = None, None
    for tentativa in range(3):  # o serviço do SGB às vezes responde 503 "Wait timeout": tenta de novo
        try:
            r = get(CEMADEN, headers=UA, timeout=(10, 90), params=params)
            r.raise_for_status()
            d = r.json()
            if isinstance(d, dict) and d.get("error"):
                raise ValueError(f"o serviço recusou a consulta: {str(d['error'])[:120]}")
            break
        except (requests.RequestException, ValueError) as e:
            ultimo, d = e, None
            if tentativa < 2:
                time.sleep(3 * (tentativa + 1))
    if d is None:
        raise ultimo
    saida = []
    for f in (d.get("features") or []):
        a = {k.lower(): v for k, v in (f.get("attributes") or {}).items()}
        lat, lon = _num(a.get("latitude")), _num(a.get("longitude"))
        if not dentro(lat, lon):
            continue
        txt = a.get("datahora")
        dt_utc, dt_brt = parse_dt(txt, timezone.utc), parse_dt(txt, BRT)
        idades = [x for x in (idade_horas(dt_utc, agora), idade_horas(dt_brt, agora)) if x is not None]
        idade = min(idades, key=abs) if idades else None  # a fonte não diz o fuso: vale a leitura mais favorável
        saida.append({"codigo": a.get("codestacao"), "nome": a.get("nome") or a.get("codestacao"), "tipo": a.get("tipo"), "cidade": a.get("cidade"),
                      "lat": lat, "lon": lon, "chuva": _num(a.get("chuva")), "hora_texto": txt, "idade_h": idade, "situacao": situacao_leitura(idade)})
    return saida
