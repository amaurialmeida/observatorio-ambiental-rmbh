#!/usr/bin/env python3
"""Sonda as FONTES ORIGINAIS dos campos que o IBGE (SIDRA) não confere e grava docs/fontes_originais_candidatas.md.

Campos: emprego formal (RAIS), IDHM (Atlas do Desenvolvimento Humano), cobertura do solo (MapBiomas), desastres (S2iD / Atlas Digital),
CFEM (ANM) e população indígena/quilombola (Censo 2022). Para cada fonte o script registra se a página responde, o tipo do conteúdo
e os links de arquivos de dados (.csv, .xlsx, .zip, .json) que ela oferece. NÃO baixa bases inteiras e NÃO compara números ainda:
o objetivo é descobrir, com segurança, qual arquivo ou API usar, para só então escrever o comparador (como foi feito com o IBGE).

Uso:  python scripts/explorar_fontes_originais.py   (ou pelo GitHub: Actions → "Explorar fontes originais" → Run workflow)
Nenhuma chave é usada. Cada requisição lê no máximo 400 KB.
"""
import re
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "docs" / "fontes_originais_candidatas.md"
IBGE = "https://servicodados.ibge.gov.br/api/v3/agregados"
LEITURA_MAX = 400_000
CAB = {"User-Agent": "ORMBH-explorador/1.0 (voluntario; observatorio-ambiental-rmbh)"}
EXT = re.compile(r"""href=["']([^"'#]+\.(?:csv|xlsx?|zip|json|ods|7z|parquet)(?:\?[^"']*)?)["']""", re.I)

# campo da ficha -> [(rótulo, url)]
FONTES = {
    "empregos_formais, ocupacoes (RAIS)": [
        ("PDET · microdados RAIS e Novo Caged", "http://pdet.mte.gov.br/microdados-rais-e-caged"),
        ("PDET · bases estatísticas RAIS", "http://pdet.mte.gov.br/rais"),
        ("dados.gov.br · RAIS", "https://dados.gov.br/dados/conjuntos-dados/relacao-anual-de-informacoes-sociais-rais"),
    ],
    "idhm (Atlas do Desenvolvimento Humano)": [
        ("Atlas Brasil · início", "http://www.atlasbrasil.org.br/"),
        ("Atlas Brasil · acervo (bases)", "http://www.atlasbrasil.org.br/acervo/biblioteca"),
        ("PNUD Brasil · Atlas", "https://www.undp.org/pt/brazil/desenvolvimento-humano-e-idh"),
    ],
    "cobertura, floresta_perdida_pct (MapBiomas)": [
        ("MapBiomas · estatísticas (downloads)", "https://brasil.mapbiomas.org/downloads/estatisticas/"),
        ("MapBiomas · coleções", "https://brasil.mapbiomas.org/colecoes-mapbiomas/"),
        ("MapBiomas · plataforma de estatísticas", "https://plataforma.brasil.mapbiomas.org/"),
    ],
    "desastres (S2iD / Atlas Digital de Desastres)": [
        ("Atlas Digital · downloads", "https://atlasdigital.mdr.gov.br/paginas/downloads.xhtml"),
        ("S2iD · relatórios", "https://s2id.mi.gov.br/"),
        ("dados.gov.br · desastres", "https://dados.gov.br/dados/conjuntos-dados/atlas-digital-de-desastres-no-brasil"),
    ],
    "mineracao_cfem (ANM)": [
        ("ANM · dados abertos", "https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-de-mineracao"),
        ("ANM · CFEM arrecadação (dados.gov.br)", "https://dados.gov.br/dados/conjuntos-dados/cfem-arrecadacao"),
        ("ANM · portal de dados abertos", "https://app.anm.gov.br/dadosabertos/"),
    ],
}
# buscas no catálogo do IBGE (API de Agregados, funciona no GitHub Actions)
BUSCAS_IBGE = {
    "pessoas quilombolas (Censo 2022)": [["quilombola"], ["populacao", "quilombola"]],
    "pessoas indígenas (Censo 2022)": [["indigena"], ["populacao", "indigena"]],
    "emprego: pessoal ocupado (CEMPRE, substituto parcial da RAIS)": [["pessoal ocupado"], ["cadastro central de empresas"]],
}


def sem_acento(t):
    return unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()


def sondar(url, get=requests.get):
    """{ok, status, tipo, bytes_lidos, final, links, erro, ms}. Lê no máximo LEITURA_MAX bytes."""
    t0 = time.time()
    try:
        r = get(url, headers=CAB, timeout=(8, 25), stream=True, allow_redirects=True)
        corpo = b""
        for pedaco in r.iter_content(16384):
            corpo += pedaco
            if len(corpo) >= LEITURA_MAX:
                break
        r.close()
        texto = corpo.decode("utf-8", "ignore")
        base = r.url
        links = []
        for m in EXT.findall(texto):
            if m.startswith("//"):
                m = "https:" + m
            elif m.startswith("/"):
                m = re.match(r"https?://[^/]+", base).group(0) + m if re.match(r"https?://[^/]+", base) else m
            if m not in links:
                links.append(m)
        return {"ok": r.status_code < 400, "status": r.status_code, "tipo": r.headers.get("content-type", "?").split(";")[0],
                "bytes": len(corpo), "final": base, "links": links[:300], "erro": "", "ms": int((time.time() - t0) * 1000)}
    except Exception as exc:
        return {"ok": False, "status": None, "tipo": "", "bytes": 0, "final": url, "links": [], "erro": exc.__class__.__name__,
                "ms": int((time.time() - t0) * 1000)}


def catalogo(get=requests.get):
    r = get(IBGE, timeout=60, headers=CAB)
    r.raise_for_status()
    return [(str(a.get("id")), str(a.get("nome")), p.get("pesquisa")) for p in r.json() for a in p.get("agregados", [])]


def buscar_catalogo(todos, grupos, limite=15):
    achados = []
    for ident, nome, pesquisa in todos:
        n = sem_acento(nome)
        if any(all(p in n for p in g) for g in grupos):
            achados.append((ident, nome, pesquisa))
    return achados[:limite]


def niveis(ident, get=requests.get):
    try:
        r = get(f"{IBGE}/{ident}/metadados", timeout=30, headers=CAB)
        r.raise_for_status()
        nt = (r.json().get("nivelTerritorial") or {}).get("Administrativo") or []
        return "N6 sim" if "N6" in nt else "N6 não"
    except Exception:
        return "N6 ?"


def main():
    linhas = ["# Fontes originais candidatas", "",
              f"Gerado em {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')} UTC por `scripts/explorar_fontes_originais.py`. "
              "Só descobre o que responde e quais arquivos existem; nenhum número foi comparado ainda.", ""]
    for campo, itens in FONTES.items():
        linhas += [f"## {campo}", "", "| Fonte | Resposta | Tipo | Observação |", "| --- | --- | --- | --- |"]
        extras = []
        for rotulo, url in itens:
            s = sondar(url)
            resp = f"HTTP {s['status']}" if s["status"] else f"falhou ({s['erro']})"
            obs = f"{s['ms']} ms" + (f" · redireciona para {s['final']}" if s["final"].rstrip('/') != url.rstrip('/') else "")
            linhas.append(f"| [{rotulo}]({url}) | {resp} | {s['tipo'] or '—'} | {obs} |")
            extras += [(rotulo, link) for link in s["links"]]
        if extras:
            linhas += ["", "Arquivos de dados encontrados nessas páginas:", ""]
            vistos = set()
            for rotulo, link in extras:
                if link not in vistos:
                    vistos.add(link)
                    linhas.append(f"- {link}  _(em: {rotulo})_")
        else:
            linhas += ["", "Nenhum link direto de arquivo apareceu no HTML (a página pode montar os links por JavaScript)."]
        linhas.append("")
    try:
        todos = catalogo()
        linhas += ["## Tabelas do IBGE para os campos que faltam no SIDRA", ""]
        for campo, grupos in BUSCAS_IBGE.items():
            linhas += [f"### {campo}", ""]
            achados = buscar_catalogo(todos, grupos)
            if not achados:
                linhas.append("Nenhuma tabela encontrada no catálogo.")
            for ident, nome, pesquisa in achados:
                linhas.append(f"- **{ident}** · {nome} · _{pesquisa}_ · {niveis(ident)}")
            linhas.append("")
    except Exception as exc:
        linhas += ["## Catálogo do IBGE", "", f"Não foi possível consultar o catálogo agora ({exc.__class__.__name__})."]
    SAIDA.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("gravado:", SAIDA)
    return 0


if __name__ == "__main__":
    sys.exit(main())
