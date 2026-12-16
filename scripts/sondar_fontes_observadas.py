#!/usr/bin/env python3
"""Sonda com a rede real as fontes observadas (ANA, Cemaden/SGB, MapBiomas Alerta e Fogo) e escreve docs/fontes_observadas_relatorio.md.

Roda no GitHub Actions (workflow "Sondar fontes observadas"). Mostra o que cada fonte devolve de verdade (formato, campos, datas),
para ajustar a integração sem adivinhar. Nunca imprime senha ou token.
Segredos opcionais do repositório: MAPBIOMAS_ALERTA_EMAIL e MAPBIOMAS_ALERTA_SENHA.
"""
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ormbh import observado as ob  # noqa: E402

SEGREDOS = [os.environ.get(k, "") for k in ("MAPBIOMAS_ALERTA_EMAIL", "MAPBIOMAS_ALERTA_SENHA")]


def _limpa(t):
    t = str(t)
    for s in SEGREDOS:
        if s:
            t = t.replace(s, "***")
    return t


def bloco(titulo, linhas):
    return [f"## {titulo}", ""] + [_limpa(l) for l in linhas] + [""]


def sonda_ana():
    out = []
    try:
        r = requests.get(f"{ob.ANA}/ListaEstacoesTelemetricas", params={"statusEstacoes": "0", "origem": ""}, headers=ob.UA, timeout=(10, 90))
        out.append(f"Lista de estações: HTTP {r.status_code}, {len(r.text)} caracteres.")
        out += ["```", r.text[:700].replace("```", "'''"), "```"]
        linhas = ob.ler_xml(r.text)
        out.append(f"Linhas lidas: {len(linhas)}. Campos da 1ª linha: {sorted(linhas[0]) if linhas else '—'}")
        ests = ob.estacoes_ana()
        out.append(f"Estações dentro da região (bbox): **{len(ests)}**. Operadoras vistas: {sorted({e['operadora'] for e in ests if e['operadora']})[:15]}")
        out.append("Amostra: " + "; ".join(f"{e['codigo']} {e['nome']} ({e['rio']}, {e['municipio'] or e['municipio_ref']})" for e in ests[:6]))
        agora = datetime.now(timezone.utc)
        pref = sorted(ests, key=lambda e: (0 if re.search(r"IGAM|SGB|CPRM|ANA", e["operadora"] or "") else 1, 0 if e["rio"] else 1))[:14]
        com_dado, mostradas = 0, 0
        for e in pref:
            rr = requests.get(f"{ob.ANA}/DadosHidrometeorologicos", headers=ob.UA, timeout=(10, 60), params={
                "codEstacao": e["codigo"], "dataInicio": (agora - timedelta(days=3)).astimezone(ob.BRT).strftime("%d/%m/%Y"),
                "dataFim": agora.astimezone(ob.BRT).strftime("%d/%m/%Y")})
            ls = ob.ler_xml(rr.text) if rr.ok and "<" in rr.text else []
            if ls:
                com_dado += 1
            if ls and mostradas < 2:
                mostradas += 1
                out.append(f"- Estação {e['codigo']} {e['nome']} ({e['operadora']}): HTTP {rr.status_code}, {len(ls)} linhas. 1ª linha: {ls[0]}")
                out.append(f"  - Leitura interpretada: {ob.leituras_ana(e['codigo'], agora)}")
            elif not ls and mostradas == 0 and e is pref[0]:
                corpo = rr.text.split("</xs:schema>")[-1][:300]
                out.append(f"- Estação {e['codigo']}: HTTP {rr.status_code}, sem linhas. Depois do esquema: {corpo!r}")
        out.append(f"Estações testadas: {len(pref)}. Com leituras nos últimos 3 dias: **{com_dado}**.")
    except Exception as e:
        out.append(f"FALHOU: {e.__class__.__name__}: {str(e)[:300]}")
    return bloco("ANA · telemetria", out)


def sonda_cemaden():
    out = []
    try:
        base = {"outFields": "*", "f": "json"}

        def consulta(rotulo, **extra):
            try:
                r = requests.get(ob.CEMADEN, headers=ob.UA, timeout=(10, 90), params={**base, **extra})
                out.append(f"- {rotulo}: HTTP {r.status_code}")
                return r.json()
            except Exception as e:
                out.append(f"- {rotulo}: FALHOU {e.__class__.__name__}: {str(e)[:150]}")
                return {}
        for rot, w in (("total de estações (where 1=1)", "1=1"), ("com uf='MG'", "uf='MG'")):
            d = consulta(rot, where=w, returnCountOnly="true")
            out.append(f"  - contagem: {d.get('count')}")
        d = consulta("3 estações de exemplo", where="1=1", resultRecordCount=3, returnGeometry="true", outSR=4326)
        out.append("  - campos: " + ", ".join(f"{c.get('name')}({c.get('type', '').replace('esriFieldType', '')})" for c in d.get("fields", [])))
        for f in (d.get("features") or [])[:3]:
            out.append(f"  - exemplo: {str(f.get('attributes'))[:600]} geometria: {str(f.get('geometry'))[:120]}")
        d = consulta("valores distintos de uf", where="1=1", outFields="uf", returnGeometry="false", returnDistinctValues="true")
        out.append("  - ufs: " + ", ".join(sorted({str((f.get('attributes') or {}).get('uf')) for f in d.get("features", [])})))
        ests = ob.cemaden()
        out.append(f"Leitura pelo painel: estações dentro da região: **{len(ests)}**. Situações: { {s: sum(1 for e in ests if e['situacao'] == s) for s in {e['situacao'] for e in ests}} }")
        out.append("Amostra de horas informadas: " + "; ".join(f"{e['nome']}: {e['hora_texto']} (chuva {e['chuva']})" for e in ests[:6]))
    except Exception as e:
        out.append(f"FALHOU: {e.__class__.__name__}: {str(e)[:300]}")
    # Teste de leitura do canal do próprio Cemaden (mapa interativo). Só diagnóstico: o painel não usa isto.
    for url in ("http://sjc.salvar.cemaden.gov.br/resources/graficos/interativo/getJson2.php?uf=MG",
                "https://sjc.salvar.cemaden.gov.br/resources/graficos/interativo/getJson2.php?uf=MG"):
        try:
            r = requests.get(url, headers=ob.UA, timeout=(10, 60))
            corpo = r.text
            out.append(f"- Canal do Cemaden {url}: HTTP {r.status_code}, {len(corpo)} caracteres. Início: {corpo[:700]!r}")
            try:
                j = r.json()
                itens = j if isinstance(j, list) else (j.get("estacoes") or j.get("features") or [])
                out.append(f"  - JSON válido, {len(itens)} itens. 1º: {str(itens[0])[:500] if itens else '—'}")
            except ValueError:
                pass
            break
        except Exception as e:
            out.append(f"- Canal do Cemaden {url}: FALHOU {e.__class__.__name__}: {str(e)[:150]}")
    return bloco("Cemaden (cópia publicada pelo SGB)", out)


def sonda_alerta():
    email, senha = (os.environ.get("MAPBIOMAS_ALERTA_EMAIL", ""), os.environ.get("MAPBIOMAS_ALERTA_SENHA", ""))
    url = "https://plataforma.alerta.mapbiomas.org/api/v2/graphql"
    if not (email and senha):
        return bloco("MapBiomas Alerta", ["Segredos `MAPBIOMAS_ALERTA_EMAIL` e `MAPBIOMAS_ALERTA_SENHA` não configurados: login não testado.",
                                          "Para testar: crie uma conta em https://plataforma.alerta.mapbiomas.org, guarde os dois valores nos Secrets do GitHub (Actions) e rode de novo."])
    out = []
    try:
        r = requests.post(url, json={"query": "mutation($e:String!,$p:String!){ signIn(email:$e, password:$p){ token } }", "variables": {"e": email, "p": senha}}, timeout=(10, 60))
        d = r.json()
        token = (((d.get("data") or {}).get("signIn")) or {}).get("token")
        out.append(f"Login: HTTP {r.status_code}, token {'recebido' if token else 'NÃO recebido'}. Erros: {str(d.get('errors'))[:300] if d.get('errors') else 'nenhum'}")
        if token:
            h = {"Authorization": f"Bearer {token}"}
            q = requests.post(url, headers=h, json={"query": "{ __schema { queryType { fields { name } } } }"}, timeout=(10, 60)).json()
            out.append("Consultas disponíveis: " + ", ".join(f["name"] for f in (((q.get("data") or {}).get("__schema") or {}).get("queryType") or {}).get("fields", [])))
            dr = requests.post(url, headers=h, json={"query": "{ alertDateRange { startDate endDate } lastAlertPublication }"}, timeout=(10, 60)).json()
            out.append(f"Período e última publicação: {str(dr)[:300]}")
    except Exception as e:
        out.append(f"FALHOU: {e.__class__.__name__}: {str(e)[:300]}")
    return bloco("MapBiomas Alerta (GraphQL)", out)


def sonda_fogo():
    out = []
    try:
        pag = "https://brasil.mapbiomas.org/en/metodo-mapbiomas-fogo/"
        r = requests.get(pag, headers=ob.UA, timeout=(10, 60))
        links = []
        for h in re.findall(r"""href=["']([^"']+)["']""", r.text, flags=re.I):
            if re.search(r"fogo|fire|burn", h, re.I) or re.search(r"\.(xlsx|csv|zip|tif|geojson)(\?|$)", h, re.I):
                if h not in links:
                    links.append(h)
        out.append(f"HTTP {r.status_code}. Links ligados a fogo ou a arquivos de dados ({len(links)}):")
        out += [f"- {l}" for l in links[:40]]
    except Exception as e:
        out.append(f"FALHOU: {e.__class__.__name__}: {str(e)[:300]}")
    return bloco("MapBiomas Fogo (página do método e produtos)", out)


def principal():
    md = [f"# Fontes observadas · sonda de {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')} UTC", ""]
    for f in (sonda_ana, sonda_cemaden, sonda_alerta, sonda_fogo):
        md += f()
    destino = RAIZ / "docs" / "fontes_observadas_relatorio.md"
    destino.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
