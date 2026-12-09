"""Avisos meteorológicos vigentes do INMET para os 50 municípios (RMBH + Colar).

IMPORTANTE (o que esta fonte é e o que não é):
- O INMET emite AVISOS (previsão de tempo severo, em 3 graus: Perigo Potencial, Perigo, Grande Perigo).
- Os ALERTAS que chegam ao celular (Cell Broadcast "Alerta severo" e SMS 40199) são emitidos pela Defesa Civil.
  Não existe fonte pública e aberta desses alertas por município; este módulo NÃO os recebe nem os simula.
- A fonte usada é o backend público do portal do INMET (https://apiprevmet3.inmet.gov.br/avisos/ativos).
  Não é uma API documentada: os nomes de campos são lidos de forma tolerante e, se a estrutura mudar, a página
  avisa em vez de mostrar zero avisos (zero só aparece quando a fonte respondeu e nenhum aviso cobre a cidade).
"""
import re
from datetime import datetime, timezone

import requests
import streamlit as st

from .config import MUNICIPIOS_TODOS

URL_AVISOS = "https://apiprevmet3.inmet.gov.br/avisos/ativos"
URL_PORTAL = "https://alertas2.inmet.gov.br/"
GRAUS = ["Perigo Potencial", "Perigo", "Grande Perigo"]       # 1, 2, 3
CORES = {1: "#e6c200", 2: "#f08a24", 3: "#d63a2f"}             # amarelo, laranja, vermelho (cores do INMET)
_POR_CODIGO6 = {c[:6]: n for c, n in MUNICIPIOS_TODOS.items()}


class EstruturaInesperada(Exception):
    """A resposta do INMET não tem o formato conhecido (envelope hoje/futuro)."""


def _texto(v):
    return "" if v is None else str(v).strip()


def _primeiro(d, *chaves):
    for c in chaves:
        if c in d and d[c] not in (None, ""):
            return d[c]
    return None


def _grau(valor, cor=None):
    """Converte severidade (texto, número 6/7/8 ou 1/2/3, ou cor) em 1, 2 ou 3. 0 = não identificado."""
    t = _texto(valor).lower()
    if "grande" in t:
        return 3
    if "potencial" in t:
        return 1
    if t == "perigo":
        return 2
    if t.isdigit():
        n = int(t)
        return {6: 1, 7: 2, 8: 3, 1: 1, 2: 2, 3: 3}.get(n, 0)
    c = _texto(cor).lower()
    if c:
        if "ff0000" in c or "red" in c or "verm" in c:
            return 3
        if "orange" in c or "laranja" in c or "ffa5" in c or "ff8" in c:
            return 2
        if "yellow" in c or "amarel" in c or "ffff" in c or "ffe" in c:
            return 1
    return 0


def _codigos(aviso):
    """Códigos IBGE do aviso, de 'geocodes' (lista ou texto) ou, como reserva, de 'municipios' ("Nome - UF (3106200)")."""
    bruto = _primeiro(aviso, "geocodes", "geocode", "codigos_ibge")
    texto = ""
    if isinstance(bruto, (list, tuple, set)):
        texto = " ".join(_texto(x) for x in bruto)
    elif bruto is not None:
        texto = _texto(bruto)
    achados = set(re.findall(r"\d{7}", texto))
    if not achados and texto:
        achados = set(re.findall(r"\d{6,7}", texto))
    if not achados:
        extra = _primeiro(aviso, "municipios", "municipio")
        if isinstance(extra, (list, tuple, set)):
            extra = " ".join(_texto(x) for x in extra)
        achados = set(re.findall(r"\((\d{7})\)", _texto(extra)))
    return {c[:6] for c in achados}


def _data(valor):
    """Interpreta a data. O INMET entrega horário de Brasília mesmo quando vem com 'Z' (ver README do projeto)."""
    t = _texto(valor)
    if not t:
        return None
    t = t.replace("Z", "").replace("T", " ")
    t = re.sub(r"[+-]\d\d:?\d\d$", "", t).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(t, fmt)
        except ValueError:
            continue
    return None


def _data_hora(data, hora):
    """Alguns avisos trazem data e hora em campos separados."""
    d = _texto(data)
    h = _texto(hora)
    return _data(f"{d} {h}".strip()) if d else None


def normalizar(aviso, quando):
    """Um aviso do INMET → dicionário padronizado. Devolve None se não for um objeto."""
    if not isinstance(aviso, dict):
        return None
    evento = _texto(_primeiro(aviso, "evento", "descricao", "titulo", "nome")) or "Aviso meteorológico"
    grau = _grau(_primeiro(aviso, "severidade", "severidade_grau", "grau", "nivel"), _primeiro(aviso, "aviso_cor", "cor", "ColorRisk"))
    inicio = _data(_primeiro(aviso, "inicio", "data_inicio", "onset")) or _data_hora(aviso.get("data_inicio"), aviso.get("hora_inicio"))
    fim = _data(_primeiro(aviso, "fim", "data_fim", "expires")) or _data_hora(aviso.get("data_fim"), aviso.get("hora_fim"))
    ident = _texto(_primeiro(aviso, "id_aviso", "id", "identificador"))
    seq = _texto(aviso.get("id_sequencia"))
    return {
        "id": f"{ident}.{seq}" if seq else ident,
        "evento": evento,
        "grau": grau,
        "grau_nome": GRAUS[grau - 1] if grau else "Não identificado",
        "inicio": inicio,
        "fim": fim,
        "quando": quando,
        "encerrado": _texto(aviso.get("encerrado")).lower() in ("1", "true", "sim", "s"),
        "codigos": _codigos(aviso),
        "texto": "" if _texto(aviso.get("descricao")) == evento else _texto(aviso.get("descricao")),
    }


def buscar_avisos(get=requests.get):
    """Baixa e normaliza os avisos. Levanta EstruturaInesperada se o envelope mudou; erros de rede propagam."""
    r = get(URL_AVISOS, timeout=25, headers={"User-Agent": "observatorio-ambiental-rmbh"})
    r.raise_for_status()
    corpo = r.json()
    if not isinstance(corpo, dict) or not ({"hoje", "futuro"} & set(corpo)):
        raise EstruturaInesperada("o INMET não devolveu os grupos 'hoje' e 'futuro'")
    avisos = []
    total_bruto = 0
    for quando in ("hoje", "futuro"):
        lista = corpo.get(quando) or []
        if not isinstance(lista, list):
            raise EstruturaInesperada(f"o grupo '{quando}' não é uma lista")
        total_bruto += len(lista)
        for bruto in lista:
            a = normalizar(bruto, quando)
            if a:
                avisos.append(a)
    # Se há avisos mas nenhum traz códigos de município, a estrutura mudou: não declarar "nenhum aviso" para as cidades.
    if avisos and not any(a["codigos"] for a in avisos):
        raise EstruturaInesperada("os avisos vieram sem os códigos IBGE dos municípios")
    return [a for a in avisos if not a["encerrado"]]


def por_municipio(avisos):
    """{nome do município: [avisos]} só com os 50 municípios do painel (as cidades sem aviso aparecem com lista vazia)."""
    saida = {nome: [] for nome in MUNICIPIOS_TODOS.values()}
    for a in avisos or []:
        for c6 in a["codigos"]:
            nome = _POR_CODIGO6.get(c6)
            if nome:
                saida[nome].append(a)
    for lista in saida.values():
        lista.sort(key=lambda a: (-a["grau"], a["inicio"] or datetime.max))
    return saida


def resumo(mapa):
    """Contagens para os indicadores."""
    com = {n: l for n, l in mapa.items() if l}
    vigentes = {a["id"] for l in com.values() for a in l if a["quando"] == "hoje"}
    futuros = {a["id"] for l in com.values() for a in l if a["quando"] == "futuro"}
    por_grau = {g: sum(1 for l in com.values() if max((x["grau"] for x in l), default=0) == g) for g in (1, 2, 3)}
    return {
        "municipios_com_aviso": len(com),
        "avisos_distintos": len({a["id"] for l in com.values() for a in l}),
        "vigentes": len(vigentes),
        "futuros": len(futuros),
        "por_grau": por_grau,
        "sem_aviso": len(mapa) - len(com),
    }


@st.cache_data(ttl=300, show_spinner=False)
def avisos_cache():
    return buscar_avisos()
