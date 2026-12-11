# 🌎 ORMBH-IA — Observatório Ambiental RMBH

[![Streamlit App](https://img.shields.io/badge/Streamlit-Live_App-FF4B4B?logo=streamlit&logoColor=white)](https://observatorio-ambiental-rmbh.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Status](https://img.shields.io/badge/Status-In_development-orange)]()

🌐 **Languages:** English | [Português](README.pt-BR.md) | [Español](README.es.md)

**Environmental observatory for the Belo Horizonte Metropolitan Region (RMBH)** — volunteer project in development
Updated Dec 2026 · **Author:** Amauri Almeida de Souza Junior

---

## ❓ Purpose

> A territorial intelligence panel for the 50 municipalities (34 RMBH + 16 Colar) of the Belo Horizonte Metropolitan Region, built from official public data, designed to support preparedness for El Niño 2026–2027 (Civil Defense first, with health/dengue as an extra layer).

---

## 📊 Data Summary

| Indicator | Value |
|---|---|
| Municipalities | 50: 34 RMBH + 16 Colar (one hexagon each) |
| Official data | IBGE Census 2022 and Municipal GDP 2023, queried live (SIDRA) |
| Municipal profiles (fichas) | 50 of 50 filled (34 RMBH complete; Colar partly verified) |
| Map | 3D hexagon map: Brazil → Minas Gerais → Greater BH |
| App language | Portuguese |

---

## 🖥️ Features

- **Panorama:** metropolitan totals and municipal table (IBGE).
- **Hexagonal Map:** one 3D hexagon per municipality; lenses for population, GDP, GDP per capita and sector value added; click a hexagon to open the municipal profile.
- **Municipal Indicators:** comparisons and rankings.
- **Rain & Lightning:** Windy radar and forecast.
- **Data & Sources:** external table import and source list.

---

## 🔬 Methodology

1. Each municipality is a same-size hexagon (10 km across); size does not represent real area. Position follows the approximate location of the municipal seat.
2. Height and colour show the relative rank among the 34 municipalities; real values appear on hover. No spatial estimates.
3. Official data are fetched in parallel from IBGE SIDRA, matched by municipality name + state; if a source fails the app shows "unavailable" instead of stopping.
4. Municipal profiles are JSON files in `data/municipios/`; only filled sections are shown and nothing is estimated.

---

## 📁 Repository structure

```
observatorio-ambiental-rmbh/
├── app.py                    # ponto de entrada: página, menu e roteamento
├── ormbh/                    # código do projeto
│   ├── config.py             # 34 municípios, URLs oficiais, parâmetros do mapa
│   ├── ibge.py               # consulta ao SIDRA (Censo 2022, PIB 2023)
│   ├── hexmap.py             # mapa hexagonal 3D (pydeck)
│   ├── fichas.py             # leitura das fichas e painel de perfil
│   ├── operacional.py        # painel executivo (demonstrativo)
│   ├── windy.py              # chuva e raios
│   ├── importacao.py         # importação de tabelas externas
│   ├── estilo.py             # identidade visual (CSS)
│   └── paginas/              # uma página por arquivo
├── data/municipios/          # 1 ficha JSON por município (34) + _modelo.json
├── docs/                     # metodologia, fontes, como preencher fichas, roadmap
├── assets/prints/            # prints de referência (opcional)
├── .streamlit/config.toml    # tema
└── requirements.txt
```

---

## ▶️ Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## ✍️ Adding a municipal profile

Copy `data/municipios/_modelo.json`, fill only what has a source, set `status`, `atualizado_em` and `fonte`. Full guide: [`docs/FICHAS.md`](docs/FICHAS.md).

## 🗺️ Roadmap

See [`docs/ROADMAP.md`](docs/ROADMAP.md): Civil Defense layers (risk areas, disasters, rain stations), dengue by municipality, and a local-data spreadsheet template. Sources and limits: [`docs/FONTES.md`](docs/FONTES.md).

---

## ⚠️ Notes

- Census values are from 2022 and GDP from 2023; they are not current-year figures.
- Profiles transcribed from screenshots may contain reading errors until checked against the original sources.
- El Niño does not affect all of Minas Gerais uniformly: data are presented as risk scenarios, not as a forecast.

## 📜 License

Source code: [MIT](LICENSE). Texts, documents and the project's own data: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Third-party data keep their providers' terms. Details in [LICENSES.md](LICENSES.md).
