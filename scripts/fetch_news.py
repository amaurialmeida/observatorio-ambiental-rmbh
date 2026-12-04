#!/usr/bin/env python3
"""Atualiza notícias da RMBH + Colar em data/noticias_rmbh.json.

A coleta usa RSS público e, quando necessário, GDELT como fallback. A regra de
inclusão exige menção a Belo Horizonte, RMBH, Colar ou a um dos 50 municípios.
Notícias são mídia, não confirmação oficial de alerta.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "data" / "noticias_rmbh.json"

FEEDS = [
    ("Agência Brasil", "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml"),
    ("Agência Brasil · Meio Ambiente", "https://agenciabrasil.ebc.com.br/rss/meio-ambiente/feed.xml"),
    ("G1 Minas", "https://g1.globo.com/rss/g1/minas-gerais/"),
    ("O Tempo", "https://www.otempo.com.br/rss"),
    ("Estado de Minas", "https://www.em.com.br/rss"),
    ("Hoje em Dia", "https://www.hojeemdia.com.br/rss"),
    ("Google News · RMBH", "https://news.google.com/rss/search?q=%28Belo+Horizonte+OR+RMBH+OR+Betim+OR+Contagem%29+%28chuva+OR+enchente+OR+tempestade+OR+clima+OR+queimada+OR+deslizamento%29&hl=pt-BR&gl=BR&ceid=BR%3Apt-419"),
]

MUNICIPIOS = [
    "Baldim", "Belo Horizonte", "Betim", "Brumadinho", "Caeté", "Capim Branco", "Confins", "Contagem",
    "Esmeraldas", "Florestal", "Ibirité", "Igarapé", "Itaguara", "Itatiaiuçu", "Jaboticatubas", "Juatuba",
    "Lagoa Santa", "Mário Campos", "Mateus Leme", "Matozinhos", "Nova Lima", "Nova União", "Pedro Leopoldo",
    "Raposos", "Ribeirão das Neves", "Rio Acima", "Rio Manso", "Sabará", "Santa Luzia", "São Joaquim de Bicas",
    "São José da Lapa", "Sarzedo", "Taquaraçu de Minas", "Vespasiano", "Barão de Cocais", "Belo Vale", "Bonfim",
    "Fortuna de Minas", "Funilândia", "Inhaúma", "Itabirito", "Itaúna", "Moeda", "Pará de Minas",
    "Prudente de Morais", "Santa Bárbara", "São Gonçalo do Rio Abaixo", "São José de Varginha", "Sete Lagoas",
    "Bom Jesus do Amparo",
]
TERMS = MUNICIPIOS + ["RMBH", "Região Metropolitana de Belo Horizonte", "Colar Metropolitano", "Grande BH"]
TERM_RE = re.compile("|".join(re.escape(t) for t in sorted(TERMS, key=len, reverse=True)), re.I)
TOPIC_RE = re.compile(r"chuva|enchente|alag|inunda|tempest|raio|clima|calor|seca|queim|fogo|incênd|desliz|rio|água|meio ambiente|ambiental|polui|qualidade do ar|barragem|erosão|dengue", re.I)
EXCLUDE_RE = re.compile(r"ônibus|assassin|homic|julgad|morto|morte|roubo|furto|prisão|polícia|crime|rival", re.I)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ORMBH-IA news bot/1.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        return response.read()


def parse_date(value: str | None):
    if not value:
        return None
    try:
        dt = parsedate_to_datetime(value)
    except Exception:
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def parse_feed(data: bytes, source: str):
    root = ET.fromstring(data)
    rows = []
    for element in root.iter():
        if element.tag.split("}")[-1] not in ("item", "entry"):
            continue
        title, link, summary, date = "", "", "", None
        for child in element:
            tag = child.tag.split("}")[-1]
            text = (child.text or "").strip()
            if tag == "title":
                title = text
            elif tag == "link":
                link = (child.attrib.get("href") or text or link).strip()
            elif tag in ("description", "summary", "content"):
                summary = text
            elif tag in ("pubDate", "published", "updated", "date") and date is None:
                date = parse_date(text)
        if title and link:
            clean = re.sub(r"<[^>]+>", " ", f"{title} {summary}")
            if TERM_RE.search(clean) and TOPIC_RE.search(clean) and not EXCLUDE_RE.search(clean):
                rows.append({"source": source, "title": re.sub(r"\s+", " ", title), "url": link, "date": date.isoformat() if date else None})
    return rows


def gdelt_rows():
    query = '("Belo Horizonte" OR RMBH OR "Região Metropolitana de Belo Horizonte" OR Betim OR Contagem OR "Nova Lima") AND (chuva OR enchente OR alagamento OR tempestade OR clima OR calor OR seca OR queimada OR incêndio OR deslizamento OR rio OR ambiental)'
    params = {"query": query, "mode": "artlist", "format": "json", "maxrecords": 50, "sort": "HybridRel", "timespan": "7d"}
    url = "https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(params)
    try:
        data = json.loads(fetch(url).decode("utf-8"))
        rows = []
        for item in data.get("articles", []):
            title = item.get("title") or ""
            link = item.get("url") or ""
            if title and link and TERM_RE.search(title):
                rows.append({"source": item.get("domain") or "GDELT", "title": title, "url": link, "date": item.get("seendate")})
        return rows
    except Exception:
        return []


def main(out_path: str | Path = DEFAULT_OUT):
    out_path = Path(out_path)
    previous = {}
    if out_path.exists():
        try:
            previous = {item.get("url"): item for item in json.loads(out_path.read_text(encoding="utf-8")).get("items", [])}
        except Exception:
            previous = {}
    rows, seen = [], set()
    for source, url in FEEDS:
        try:
            for row in parse_feed(fetch(url), source):
                if row["url"] not in seen:
                    seen.add(row["url"])
                    row["updated"] = datetime.now(timezone.utc).isoformat()
                    rows.append(row)
        except Exception as exc:
            print(f"skip {source}: {exc}", file=sys.stderr)
    if not rows:
        rows = gdelt_rows()
    cutoff = datetime.now(timezone.utc) - timedelta(days=120)
    rows = [row for row in rows if not row.get("date") or parse_date(row["date"]) is None or parse_date(row["date"]) >= cutoff]
    rows.sort(key=lambda item: item.get("date") or "", reverse=True)
    rows = rows[:60]
    if rows:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps({"updated": datetime.now(timezone.utc).isoformat(), "items": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{len(rows)} notícias gravadas em {out_path}")
    elif previous:
        print("nenhuma notícia nova; mantendo cache anterior", file=sys.stderr)
    else:
        print("nenhuma notícia encontrada", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT))
