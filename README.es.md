# 🌎 ORMBH-IA — Observatório Ambiental RMBH

[![Streamlit App](https://img.shields.io/badge/Streamlit-Live_App-FF4B4B?logo=streamlit&logoColor=white)](https://observatorio-ambiental-rmbh.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Status](https://img.shields.io/badge/Status-In_development-orange)]()

🌐 **Idiomas:** [English](README.md) | [Português](README.pt-BR.md) | Español

**Observatorio ambiental de la Región Metropolitana de Belo Horizonte (RMBH)** — proyecto voluntario en desarrollo
Actualizado en dic/2026 · **Autor:** Amauri Almeida de Souza Junior

---

## ❓ Objetivo

> Un panel de inteligencia territorial para los 50 municipios (34 RMBH + 16 Collar) de la Región Metropolitana de Belo Horizonte, construido con datos públicos oficiales y pensado para apoyar la preparación ante El Niño 2026–2027 (Defensa Civil primero, con salud/dengue como capa adicional).

---

## 📊 Resumen de datos

| Indicador | Valor |
|---|---|
| Municipios | 50: 34 RMBH + 16 Collar (un hexágono cada uno) |
| Datos oficiales | IBGE Censo 2022 y PIB Municipal 2023, consultados en vivo (SIDRA) |
| Fichas municipales | 50 de 50 cargadas (34 RMBH completas; Collar en verificación) |
| Mapa | Mapa hexagonal 3D: Brasil → Minas Gerais → Gran BH |
| Idioma de la app | Portugués |

---

## 🖥️ Funcionalidades

- **Panorama:** totales metropolitanos y tabla municipal (IBGE).
- **Mapa Hexagonal:** un hexágono 3D por municipio; lentes de población, PIB, PIB por habitante y valor agregado por sector; haga clic en un hexágono para abrir la ficha del municipio.
- **Indicadores Municipales:** comparaciones y rankings.
- **Lluvia y Rayos:** radar y pronóstico de Windy.
- **Datos y Fuentes:** importación de tablas externas y lista de fuentes.

---

## 🔬 Metodología

1. Cada municipio es un hexágono del mismo tamaño (10 km entre caras); el tamaño no representa el área real. La posición sigue la ubicación aproximada de la sede municipal.
2. Altura y color muestran la posición relativa entre los 34 municipios; los valores reales aparecen al pasar el cursor. No hay estimaciones espaciales.
3. Los datos oficiales provienen de SIDRA/IBGE en paralelo, cruzados por nombre del municipio + estado; si una fuente falla, la app muestra "no disponible" en lugar de detenerse.
4. Las fichas municipales son archivos JSON en `data/municipios/`; solo se muestran las secciones completadas y nada se estima.

---

## 📁 Estructura del repositorio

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

## ▶️ Ejecutar localmente

```bash
pip install -r requirements.txt
streamlit run app.py
```

## ✍️ Cómo agregar una ficha municipal

Copie `data/municipios/_modelo.json`, complete solo lo que tenga fuente y ajuste `status`, `atualizado_em` y `fonte`. Guía completa: [`docs/FICHAS.md`](docs/FICHAS.md).

## 🗺️ Hoja de ruta

Vea [`docs/ROADMAP.md`](docs/ROADMAP.md): capas de Defensa Civil (áreas de riesgo, desastres, estaciones de lluvia), dengue por municipio y plantilla de planilla para datos locales. Fuentes y límites: [`docs/FONTES.md`](docs/FONTES.md).

---

## ⚠️ Observaciones

- Los valores del Censo son de 2022 y los de PIB, de 2023; no representan el año en curso.
- Las fichas transcritas de capturas de pantalla pueden tener errores de lectura hasta ser verificadas en las fuentes originales.
- El Niño no afecta de forma uniforme a todo Minas Gerais: los datos se presentan como escenarios de riesgo, no como pronóstico.

## 📜 Licencia

Código fuente: [MIT](LICENSE). Textos, documentos y datos propios del proyecto: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es). Los datos de terceros mantienen los términos de cada proveedor. Detalles en [LICENSES.md](LICENSES.md).
