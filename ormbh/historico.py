"""Histórico de risco: um registro por município por dia, gravado pela rotina diária (GitHub Actions).

Sem Streamlit aqui. Regras:
- Fonte que não respondeu naquele dia fica em branco (nunca vira zero nem é estimada).
- Dia sem registro = nenhum dado; o gráfico mostra o buraco.
- Mesmo dia gravado duas vezes substitui as linhas do dia (não duplica).
- Só números agregados por município. Nenhum dado pessoal.
"""
import csv
from datetime import date
from pathlib import Path

import pandas as pd

from .relatorio import situacao
from .risco import nivel_focos

RAIZ = Path(__file__).resolve().parent.parent
CAMINHO = RAIZ / "data" / "historico" / "risco.csv"
COLUNAS = ["data", "municipio", "prioridade", "n_chuva", "chuva_max_mm", "n_dengue", "dengue_casos", "n_ar", "aqi", "n_focos", "focos_48h", "avisos"]
NOMES_NIVEL = ["Baixo", "Atenção", "Alto", "Crítico"]


def _v(x):
    return "" if x is None else x


def linhas_do_dia(dia, nomes, chuva, dengue, ar, focos, avisos):
    """Uma linha por município. Campo sem fonte = vazio."""
    saida = []
    for nome in nomes:
        s = situacao(nome, chuva, dengue, ar, focos, avisos)
        n_focos = (s["focos"]["n"] if s["focos"] else 0) if focos is not None else None
        nivel_f = nivel_focos(n_focos) if n_focos is not None else None
        niveis = [x for x in (s["n_chuva"], s["n_dengue"], s["n_ar"], nivel_f) if x is not None]
        saida.append({
            "data": dia.isoformat(), "municipio": nome, "prioridade": _v(max(niveis) if niveis else None),
            "n_chuva": _v(s["n_chuva"]), "chuva_max_mm": _v(round(s["chuva"]["max_dia_mm"], 1) if s["chuva"] else None),
            "n_dengue": _v(s["n_dengue"]), "dengue_casos": _v(s["dengue"]["casos"] if s["dengue"] else None),
            "n_ar": _v(s["n_ar"]), "aqi": _v(s["ar"]["aqi"] if s["ar"] else None),
            "n_focos": _v(nivel_f), "focos_48h": _v(n_focos),
            "avisos": _v(len(s["avisos"]) if s["avisos"] is not None else None)})
    return saida


def gravar(linhas, caminho=CAMINHO):
    """Acrescenta as linhas; as de datas que já existiam são substituídas. Devolve o total de linhas no arquivo."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    datas = {l["data"] for l in linhas}
    antigas = []
    if caminho.exists():
        with open(caminho, encoding="utf-8", newline="") as f:
            antigas = [l for l in csv.DictReader(f) if l.get("data") not in datas]
    todas = sorted(antigas + [{c: l.get(c, "") for c in COLUNAS} for l in linhas], key=lambda l: (l["data"], l["municipio"]))
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS)
        w.writeheader()
        w.writerows(todas)
    return len(todas)


def carregar(caminho=CAMINHO):
    """DataFrame do histórico (vazio se ainda não há registros)."""
    caminho = Path(caminho)
    if not caminho.exists():
        return pd.DataFrame(columns=COLUNAS)
    try:
        df = pd.read_csv(caminho, encoding="utf-8")
    except Exception:
        return pd.DataFrame(columns=COLUNAS)
    df["data"] = pd.to_datetime(df["data"], errors="coerce").dt.date
    df = df.dropna(subset=["data"])
    for c in COLUNAS[2:]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def contagem_por_dia(df):
    """Para cada dia, quantas cidades em cada prioridade (e sem dado)."""
    if df.empty:
        return pd.DataFrame(columns=["data", "Baixo", "Atenção", "Alto", "Crítico", "Sem dado"])
    linhas = []
    for dia, g in df.groupby("data"):
        p = g["prioridade"]
        linhas.append({"data": dia, **{n: int((p == i).sum()) for i, n in enumerate(NOMES_NIVEL)}, "Sem dado": int(p.isna().sum())})
    return pd.DataFrame(linhas).sort_values("data")


def mudancas(df, dia_atual=None):
    """Compara o dia mais recente com o registro anterior. Devolve (dia_anterior, dia_atual, subiram, desceram, entraram_alto)
    onde as listas são [(município, de, para)] com prioridade numérica. Sem dois dias de registro devolve None."""
    if df.empty:
        return None
    dias = sorted(df["data"].unique())
    if dia_atual is not None:
        dias = [d for d in dias if d <= dia_atual]
    if len(dias) < 2:
        return None
    ant, atu = dias[-2], dias[-1]
    a = df[df["data"] == ant].set_index("municipio")["prioridade"]
    b = df[df["data"] == atu].set_index("municipio")["prioridade"]
    sobe, desce = [], []
    for m in b.index:
        if m in a.index and pd.notna(a[m]) and pd.notna(b[m]) and a[m] != b[m]:
            (sobe if b[m] > a[m] else desce).append((m, int(a[m]), int(b[m])))
    chave = lambda t: (-abs(t[2] - t[1]), t[0])
    return ant, atu, sorted(sobe, key=chave), sorted(desce, key=chave)


def dias_com_registro(df):
    return 0 if df.empty else int(df["data"].nunique())


def ordenar_por_dia(df, municipio):
    return df[df["municipio"] == municipio].sort_values("data")


def hoje():
    from . import saude
    return saude.agora().astimezone(saude.FUSO).date() if hasattr(saude, "FUSO") else date.today()
