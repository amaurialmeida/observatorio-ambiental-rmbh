"""Motor transparente de cenários municipais para El Niño 2026–2027.

Importante: isto não substitui uma previsão oficial nem finge ser um XGBoost/LSTM
retreinado localmente. Cada município recebe uma instância parametrizada por
recorte territorial, posição geográfica, urbanização operacional e exposição
qualitativa. Os coeficientes são cenários interpretáveis e devem ser recalibrados
quando séries municipais observadas forem conectadas.
"""
from dataclasses import dataclass
import math

import numpy as np
import pandas as pd

from .config import MUNICIPIOS, MUNICIPIOS_TODOS
from .metropolitano import municipios_frame

MESES = ["Dez/26", "Jan/27", "Fev/27", "Mar/27", "Abr/27", "Mai/27", "Jun/27", "Jul/27", "Ago/27", "Set/27", "Out/27", "Nov/27"]

def _classe(nome, lat, lon, recorte):
    if nome in {"Belo Horizonte", "Contagem", "Betim", "Ibirité", "Ribeirão das Neves", "Santa Luzia", "Vespasiano", "Sabará"}:
        return "Conurbação central"
    if lat < -20.05:
        return "Centro-sul montanhoso"
    if lon < -44.35:
        return "Oeste metropolitano"
    if lat > -19.55:
        return "Norte metropolitano"
    return "Eixo metropolitano"


def _fatores(nome, classe, recorte):
    # Fatores relativos, não medições. Servem para tornar as diferenças explícitas.
    urbanos = {"Belo Horizonte": 1.00, "Contagem": .95, "Betim": .90, "Ibirité": .88, "Ribeirão das Neves": .86, "Santa Luzia": .82, "Vespasiano": .78, "Sabará": .76}
    altitude = {"Centro-sul montanhoso": 1.12, "Conurbação central": .92, "Oeste metropolitano": 1.00, "Norte metropolitano": .88, "Eixo metropolitano": 1.03}
    return {
        "ilha_calor": urbanos.get(nome, .55 if recorte == "Colar" else .65),
        "relevo": altitude.get(classe, 1.0),
        "exposicao": 1.08 if classe in ("Centro-sul montanhoso", "Oeste metropolitano") else .96,
    }


def _categoria(x):
    if x >= 1.55: return "Muito acima"
    if x >= .75: return "Acima"
    if x <= -.75: return "Abaixo"
    return "Próximo do normal"


def gerar_cenarios():
    base = municipios_frame()
    rows = []
    for r in base.itertuples(index=False):
        classe = _classe(r.municipio, r.lat, r.lon, r.recorte)
        f = _fatores(r.municipio, classe, r.recorte)
        # Índice global de referência alinhado ao consenso ENSO descrito nas fontes.
        enso = np.array([1.75, 1.95, 1.70, 1.35, 1.05, .78, .48, .28, .18, .12, .08, .05])
        # Sul/serra: maior sensibilidade de chuva; norte: maior sinal térmico e irregularidade.
        norte = 1.0 if classe == "Norte metropolitano" else 0.0
        serra = 1.0 if classe == "Centro-sul montanhoso" else 0.0
        central = 1.0 if classe == "Conurbação central" else 0.0
        chuva = enso * (0.78 + .18 * f["exposicao"] + .10 * serra) - .10 * norte
        temp = enso * (0.62 + .30 * f["ilha_calor"] + .08 * norte)
        extremo = np.clip(0.45 * enso + .22 * f["ilha_calor"] + .18 * f["exposicao"], 0, 2.0)
        risco = np.clip(0.50 * (chuva / 1.75) + 0.30 * (temp / 1.75) + .20 * extremo, 0, 1.5)
        pico_chuva = float(np.max(chuva)); pico_temp = float(np.max(temp)); pico_risco = float(np.max(risco))
        rows.append({
            "codigo": r.codigo, "municipio": r.municipio, "recorte": r.recorte, "lat": r.lat, "lon": r.lon,
            "classe": classe, "ilha_calor": f["ilha_calor"], "relevo": f["relevo"], "exposicao": f["exposicao"],
            "chuva_pico": pico_chuva, "temperatura_pico": pico_temp, "risco_pico": pico_risco,
            "chuva_status": _categoria(pico_chuva), "temp_status": _categoria(pico_temp),
            "risco_status": "Alto" if pico_risco >= 1.0 else "Moderado" if pico_risco >= .68 else "Baixo",
            "chuva_serie": chuva.tolist(), "temp_serie": temp.tolist(), "risco_serie": risco.tolist(),
        })
    return pd.DataFrame(rows)


def explicacao(row):
    return (
        f"{row['municipio']} está no grupo {row['classe']}. O cenário combina o sinal ENSO global "
        f"com fatores territoriais relativos: relevo {row['relevo']:.2f}, exposição hidroclimática "
        f"{row['exposicao']:.2f} e pressão de ilha de calor {row['ilha_calor']:.2f}. "
        f"O resultado é um cenário de {row['risco_status'].lower()} risco, não um alerta oficial."
    )
