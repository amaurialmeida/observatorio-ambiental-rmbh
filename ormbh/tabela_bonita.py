"""Tabela dos municípios com títulos em português e visual que combina com o painel (sem nomes de variável)."""
import html

import numpy as np
import pandas as pd

from .risco import CORES_NIVEL, NIVEIS

TITULOS = {
    "hex_id": "Hexágono", "codigo": "Código IBGE", "lat": "Latitude", "lon": "Longitude", "municipio": "Município", "recorte": "Recorte",
    "populacao_2022": "População (Censo 2022)", "pib_total_mil_reais": "PIB total 2023 (R$ mil)", "pib_per_capita": "PIB por habitante (R$)",
    "vab_industria_mil_reais": "Indústria (VAB 2021, R$ mil)", "vab_servicos_mil_reais": "Serviços (VAB 2021, R$ mil)",
    "vab_agropecuaria_mil_reais": "Agropecuária (VAB 2021, R$ mil)", "vab_administracao_mil_reais": "Administração pública (VAB 2021, R$ mil)",
    "dengue_nivel": "Nível de alerta", "dengue_inc": "Incidência (casos por 100 mil)", "dengue_casos": "Casos na semana",
    "dengue_se": "Semana epidemiológica", "dengue_tend": "Tendência",
    "ar_nivel": "Nível de alerta", "ar_aqi": "AQI (escala dos EUA)", "ar_pm25": "PM2,5 (µg/m³)", "ar_pm10": "PM10 (µg/m³)",
    "focos_nivel": "Nível de alerta", "focos_n": "Focos em 48 h", "focos_frp": "Maior potência do fogo (MW)",
    "chuva_nivel": "Nível de alerta", "chuva_max_dia": "Maior chuva diária prevista (mm)", "chuva_prev_mm": "Chuva prevista (mm)",
    "chuva_passado_mm": "Chuva dos últimos dias (mm)",
}
_COLUNAS_NIVEL = {"dengue_nivel", "ar_nivel", "focos_nivel", "chuva_nivel"}
_INTEIRAS = {"populacao_2022", "pib_total_mil_reais", "pib_per_capita", "vab_industria_mil_reais", "vab_servicos_mil_reais",
             "vab_agropecuaria_mil_reais", "vab_administracao_mil_reais", "dengue_casos", "ar_aqi", "focos_n"}
_ROTULO_TEND = {1: "subindo", 0: "estável", -1: "caindo"}


def _num(v, casas=0):
    s = f"{v:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def valor_formatado(col, v):
    if v is None or (isinstance(v, float) and np.isnan(v)) or (not isinstance(v, str) and pd.isna(v)):
        return "—"
    if isinstance(v, str):
        return v
    if isinstance(v, (int, np.integer)) and not isinstance(v, bool):
        return _num(v, 0)
    if col in _INTEIRAS:
        return _num(v, 0)
    if col == "dengue_tend":
        return _ROTULO_TEND.get(int(v), str(v)) if float(v).is_integer() else _num(v, 1)
    if col == "dengue_se":
        return str(int(v))
    return _num(v, 1)


def renomear(df):
    """Mesma tabela com títulos em português (usada no CSV exportado)."""
    return df.rename(columns={c: TITULOS.get(c, c) for c in df.columns})


def tabela_html(df, altura=430):
    """df com as colunas internas; devolve HTML com rolagem e cabeçalho fixo."""
    cab = "".join(f"<th>{html.escape(TITULOS.get(c, c))}</th>" for c in df.columns)
    cor_nivel = {n: "#%02x%02x%02x" % tuple(c[:3]) for n, c in zip(NIVEIS, CORES_NIVEL)}
    linhas = []
    for _, r in df.iterrows():
        cels = []
        for c in df.columns:
            v = r[c]
            txt = html.escape(valor_formatado(c, v))
            if c in _COLUNAS_NIVEL and isinstance(v, str) and v in cor_nivel:
                cels.append(f"<td><span class='pt' style='background:{cor_nivel[v]}'></span>{txt}</td>")
            elif c in ("hex_id", "municipio", "recorte", "codigo") or c in _COLUNAS_NIVEL or df[c].dtype == object or isinstance(v, str):
                cels.append(f"<td class='tx'>{txt}</td>")
            else:
                cels.append(f"<td class='nm'>{txt}</td>")
        linhas.append("<tr>" + "".join(cels) + "</tr>")
    css = (f"<style>.tb-ormbh{{max-height:{altura}px;overflow:auto;border:1px solid rgba(150,210,185,.25);border-radius:10px;margin:.3rem 0 .6rem}}"
           ".tb-ormbh table{border-collapse:collapse;width:100%;font-size:.88rem;color:#e6f2ec}"
           ".tb-ormbh th{position:sticky;top:0;background:#0f3d31;color:#bfe6d4;text-align:left;font-weight:700;padding:.6rem .75rem;"
           "border-bottom:2px solid rgba(150,210,185,.4);white-space:nowrap;z-index:1}"
           ".tb-ormbh td{padding:.5rem .75rem;border-bottom:1px solid rgba(150,210,185,.12);white-space:nowrap}"
           ".tb-ormbh td.nm{text-align:right;font-variant-numeric:tabular-nums}"
           ".tb-ormbh td.tx{text-align:left}"
           ".tb-ormbh tbody tr:nth-child(even){background:rgba(255,255,255,.04)}"
           ".tb-ormbh tbody tr:hover{background:rgba(120,220,180,.12)}"
           ".tb-ormbh .pt{display:inline-block;width:.7rem;height:.7rem;border-radius:50%;margin-right:.45rem;vertical-align:middle;border:1px solid rgba(255,255,255,.5)}</style>")
    return css + f"<div class='tb-ormbh'><table><thead><tr>{cab}</tr></thead><tbody>{''.join(linhas)}</tbody></table></div>"
