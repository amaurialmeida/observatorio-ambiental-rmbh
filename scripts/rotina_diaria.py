#!/usr/bin/env python3
"""Rotina diária: consulta as fontes, grava o histórico de risco e gera o resumo diário em PDF.

Roda todo dia no GitHub Actions (.github/workflows/rotina-diaria.yml) e também à mão:  python scripts/rotina_diaria.py
Grava (só se pelo menos uma fonte respondeu):
  data/historico/risco.csv        uma linha por município por dia (fonte que não respondeu fica em branco)
  data/resumo/resumo_diario.pdf   resumo mais recente
  data/resumo/AAAA-MM-DD.pdf      cópia do dia (guarda só os últimos 14)
  data/resumo/meta.json           hora da geração e fontes que responderam
FIRMS_MAP_KEY vem do ambiente (secret do repositório). Nada é estimado.
"""
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ormbh import historico, relatorio, risco, saude  # noqa: E402
from ormbh.alertas import buscar_avisos  # noqa: E402
from ormbh.config import MUNICIPIOS_TODOS  # noqa: E402

GUARDAR_DIAS = 14


def _tentar(nome, funcao):
    try:
        return funcao(), True
    except Exception as e:
        print(f"  {nome}: indisponível ({e.__class__.__name__}: {str(e)[:100]})")
        return None, False


def consultar():
    from ormbh.malhas import carregar_malhas_50
    chave = os.environ.get("FIRMS_MAP_KEY", "").strip()
    chuva, ok_c = _tentar("chuva", risco.buscar_chuva)
    dengue, ok_d = _tentar("dengue", risco.buscar_dengue)
    ar, ok_a = _tentar("ar", risco.buscar_ar)
    avisos, ok_v = _tentar("avisos_inmet", buscar_avisos)
    focos, ok_f = (None, False)
    if chave:
        focos, ok_f = _tentar("focos", lambda: risco.buscar_focos(chave, carregar_malhas_50()))
    else:
        print("  focos: sem FIRMS_MAP_KEY")
    return dict(chuva=chuva, dengue=dengue, ar=ar, focos=focos, avisos=avisos), \
        {"chuva": ok_c, "dengue": ok_d, "ar": ok_a, "focos": ok_f, "avisos_inmet": ok_v}


def executar(dados, ok, raiz=RAIZ, agora=None):
    """Grava histórico e PDF. Devolve True se gravou."""
    if not any(ok.values()):
        print("Nenhuma fonte respondeu: nada foi gravado.")
        return False
    agora = agora or saude.agora()
    dia = agora.astimezone(saude.FUSO).date()
    nomes = sorted(MUNICIPIOS_TODOS.values())
    horas = {k: agora for k, v in ok.items() if v}
    hist_csv = raiz / "data" / "historico" / "risco.csv"
    historico.gravar(historico.linhas_do_dia(dia, nomes, dados["chuva"], dados["dengue"], dados["ar"], dados["focos"], dados["avisos"]), hist_csv)
    mud = historico.mudancas(historico.carregar(hist_csv), dia)
    pdf = relatorio.pdf_resumo_diario(nomes, dados["chuva"], dados["dengue"], dados["ar"], dados["focos"], dados["avisos"], horas, mud, agora)
    pasta = raiz / "data" / "resumo"
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "resumo_diario.pdf").write_bytes(pdf)
    (pasta / f"{dia.isoformat()}.pdf").write_bytes(pdf)
    for velho in sorted(pasta.glob("????-??-??.pdf"))[:-GUARDAR_DIAS]:
        velho.unlink()
    (pasta / "meta.json").write_text(json.dumps({"gerado_em": agora.isoformat(), "dia": dia.isoformat(), "fontes_ok": ok}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Gravado: histórico de {dia} e resumo diário ({len(pdf) // 1024} KB). Fontes: {ok}")
    return True


if __name__ == "__main__":
    dados, ok = consultar()
    sys.exit(0 if executar(dados, ok) else 1)
