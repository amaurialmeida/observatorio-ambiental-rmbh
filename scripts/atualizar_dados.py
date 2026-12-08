#!/usr/bin/env python3
"""Atualiza a camada automática de dados oficiais (data/auto/).

Consulta o SIDRA/IBGE e grava, por município, população (Censo 2022) e a composição
econômica (valor adicionado 2023). A ficha em data/municipios/ continua sendo o valor fixo:
se a consulta falhar ou o número parecer errado, NADA é gravado e o valor anterior vale.

Uso (na raiz do repositório):  python scripts/atualizar_dados.py
Saída: data/auto/<slug>.json, data/auto/_relatorio.md (ficha x oficial) e data/auto/_status.json.
"""
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from ormbh.config import IBGE_SIDRA, MUNICIPIOS_TODOS as MUNICIPIOS  # noqa: E402  (50 = RMBH + Colar)

FICHAS = RAIZ / "data" / "municipios"
AUTO = RAIZ / "data" / "auto"

# Faixas de segurança: acima disso o valor é tratado como erro de consulta e descartado.
LIMITE_SALTO_AUTO = 0.25      # variação máxima contra o valor automático anterior
LIMITE_VS_FICHA = (0.5, 2.0)  # razão aceitável oficial/ficha (população)
SETORES = {"Agropecuária": 513, "Indústria": 517, "Serviços": 6575, "Administração pública": 525}


def slug(nome):
    t = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def norm(texto):
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", t).strip().lower()


def numero(v):
    """Converte o campo V do SIDRA. A API usa ponto decimal; só trata vírgula se ela aparecer."""
    t = str(v).strip()
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None  # "-", "...", "X" etc. = sem dado


def sidra(tabela, variavel, periodo, get=requests.get):
    """Devolve {nome normalizado: (código IBGE, valor)} dos municípios de MG."""
    url = f"{IBGE_SIDRA}/t/{tabela}/n6/in%20n3%2031/v/{variavel}/p/{periodo}"
    ultimo = None
    for _ in range(3):
        try:
            r = get(url, timeout=(10, 60), headers={"User-Agent": "ORMBH-atualizador/1.0"})
            r.raise_for_status()
            linhas = r.json()
            break
        except Exception as e:  # rede, HTTP ou JSON inválido
            ultimo, linhas = e, None
    if not linhas or len(linhas) < 2:
        raise RuntimeError(f"SIDRA sem dados (tabela {tabela}, variável {variavel}): {ultimo}")
    cab = linhas[0]
    c_cod = next((k for k, d in cab.items() if "Município (Código)" in str(d)), "D1C")
    c_nome = next((k for k, d in cab.items() if str(d).strip() == "Município"), "D1N")
    saida = {}
    for l in linhas[1:]:
        nome = str(l.get(c_nome, ""))
        if not nome.strip().endswith("- MG"):
            continue
        valor = numero(l.get("V"))
        if valor is None or valor <= 0:
            continue
        saida[norm(re.sub(r"\s*-\s*MG\s*$", "", nome))] = (str(l[c_cod]).zfill(7), valor)
    return saida


def ler(caminho):
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def principal(get=requests.get, hoje=None):
    hoje = hoje or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    AUTO.mkdir(parents=True, exist_ok=True)
    erros, avisos = [], []
    try:
        pop = sidra(4709, 93, 2022, get)
    except Exception as e:
        pop = {}
        erros.append(f"população: {e}")
    vab = {}
    for setor, var in SETORES.items():
        try:
            vab[setor] = sidra(5938, var, 2023, get)
        except Exception as e:
            erros.append(f"VAB {setor}: {e}")

    if not pop and not vab:
        # Nada respondeu: não mexe em nenhum arquivo e deixa o workflow vermelho.
        print(json.dumps({"executado_em": hoje, "municipios_atualizados": 0, "erros": erros}, ensure_ascii=False))
        return {"municipios_atualizados": 0, "erros": erros}

    escritos, linhas_rel = 0, []
    for codigo, nome in MUNICIPIOS.items():
        chave = norm(nome)
        ficha = ler(FICHAS / f"{slug(nome)}.json") or {}
        antigo = ler(AUTO / f"{slug(nome)}.json") or {}
        campos = {}

        if chave in pop:
            cod_sidra, v = pop[chave]
            if cod_sidra != codigo:
                avisos.append(f"{nome}: código no config.py ({codigo}) difere do SIDRA ({cod_sidra})")
            v = round(v)
            ant = (antigo.get("campos", {}).get("populacao") or {}).get("valor")
            fv = ficha.get("populacao")
            if ant and abs(v - ant) / ant > LIMITE_SALTO_AUTO:
                avisos.append(f"{nome}: população oficial saltou {ant} → {v}; descartada")
            elif fv and not (LIMITE_VS_FICHA[0] <= v / fv <= LIMITE_VS_FICHA[1]):
                avisos.append(f"{nome}: população oficial {v} muito distante da ficha {fv}; descartada")
            else:
                campos["populacao"] = {"valor": v, "ano": 2022, "fonte": "IBGE · SIDRA, Censo 2022 (tabela 4709)"}
                if fv and fv != v:
                    linhas_rel.append(f"| {nome} | população | {fv:,.0f} | {v:,.0f} |".replace(",", "."))
        elif pop:
            avisos.append(f"{nome}: não encontrado na tabela 4709")

        if vab and all(chave in vab.get(s, {}) for s in SETORES):
            partes = {s: vab[s][chave][1] for s in SETORES}
            total = sum(partes.values())
            econ = {s: round(100 * v / total, 1) for s, v in partes.items()}
            campos["economia"] = {"valor": econ, "ano": 2023, "fonte": "IBGE · SIDRA, PIB dos Municípios (tabela 5938), valor adicionado"}
            fe = ficha.get("economia") or {}
            dif = [s for s in SETORES if s in fe and abs(fe[s] - econ[s]) > 0.5]
            if dif:
                linhas_rel.append(f"| {nome} | economia ({', '.join(dif)}) | "
                                  + " / ".join(f"{fe[s]}" for s in dif) + " | " + " / ".join(f"{econ[s]}" for s in dif) + " |")

        if not campos:
            continue
        for c in campos.values():
            c["consultado_em"] = hoje
        novo = {"municipio": nome, "codigo": codigo, "campos": campos}
        # Mantém campos antigos que a consulta de hoje não conseguiu refazer.
        for k, v in (antigo.get("campos") or {}).items():
            novo["campos"].setdefault(k, v)
        (AUTO / f"{slug(nome)}.json").write_text(json.dumps(novo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        escritos += 1

    rel = ["# Ficha (transcrita dos prints) x valor oficial", "",
           "Só aparecem diferenças: população com qualquer diferença; economia com mais de 0,5 ponto.", "",
           "| Município | Campo | Ficha | Oficial |", "|---|---|---|---|"] + (linhas_rel or ["| — | nenhuma diferença | | |"])
    if avisos:
        rel += ["", "## Avisos", ""] + [f"- {a}" for a in avisos]
    (AUTO / "_relatorio.md").write_text("\n".join(rel) + "\n", encoding="utf-8")
    status = {"executado_em": hoje, "municipios_atualizados": escritos, "erros": erros, "avisos": len(avisos)}
    (AUTO / "_status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(status, ensure_ascii=False))
    return status


if __name__ == "__main__":
    s = principal()
    # Falha total (nenhuma consulta respondeu) deixa o workflow vermelho, sem gravar nada novo.
    sys.exit(1 if s["municipios_atualizados"] == 0 else 0)
