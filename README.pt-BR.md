# 🌎 ORMBH-IA — Observatório Ambiental RMBH

[![Streamlit App](https://img.shields.io/badge/Streamlit-Live_App-FF4B4B?logo=streamlit&logoColor=white)](https://observatorio-ambiental-rmbh.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Status](https://img.shields.io/badge/Status-In_development-orange)]()

🌐 **Idiomas:** [English](README.md) | Português | [Español](README.es.md)

**Observatório ambiental da Região Metropolitana de Belo Horizonte (RMBH)** — projeto voluntário em desenvolvimento
Atualizado em dez/2026 · **Autor:** Amauri Almeida de Souza Junior

---

## ❓ Objetivo

> Um painel de inteligência territorial para os 50 municípios (34 da Região Metropolitana de Belo Horizonte, feito com dados públicos oficiais e pensado para apoiar a preparação para o El Niño 2026–2027 (Defesa Civil em primeiro lugar, com saúde/dengue como camada extra).

---

## 📊 Resumo dos dados

| Indicador | Valor |
|---|---|
| Municípios | 50: 34 da RMBH + 16 do Colar (um hexágono cada) |
| Dados oficiais | IBGE Censo 2022 e PIB dos Municípios 2023, consultados ao vivo (SIDRA) |
| Fichas municipais | 50 de 50 preenchidas (34 da RMBH completas; Colar em conferência) |
| Mapa | Mapa hexagonal 3D: Brasil → Minas Gerais → Grande BH |
| Idioma do app | Português |

---

## 🖥️ Funcionalidades

- **Panorama:** totais metropolitanos e tabela municipal (IBGE).
- **Mapa Hexagonal:** um hexágono 3D por município; lentes de população, PIB, PIB por habitante e valor adicionado por setor; clique em um hexágono para abrir a ficha do município.
- **Indicadores Municipais:** comparações e rankings.
- **Chuva & Trovão:** radar e previsão do Windy.
- **Dados e Fontes:** importação de tabelas externas e lista de fontes.

---

## 🔬 Metodologia

1. Cada município é um hexágono do mesmo tamanho (10 km entre faces); o tamanho não representa a área real. A posição segue a localização aproximada da sede municipal.
2. Altura e cor mostram a posição relativa entre os 34 municípios; os valores reais aparecem ao passar o cursor. Não há estimativas espaciais.
3. Os dados oficiais vêm do SIDRA/IBGE em paralelo, cruzados por nome do município + UF; se uma fonte falhar, o app mostra "indisponível" em vez de travar.
4. As fichas municipais são arquivos JSON em `data/municipios/`; só as seções preenchidas aparecem e nada é estimado.

---

## 📁 Estrutura do repositório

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

## ▶️ Rodar localmente

```bash
pip install -r requirements.txt
streamlit run app.py
```

## ✍️ Como adicionar uma ficha municipal

Copie `data/municipios/_modelo.json`, preencha só o que tiver fonte e ajuste `status`, `atualizado_em` e `fonte`. Guia completo: [`docs/FICHAS.md`](docs/FICHAS.md).

## 🗺️ Roteiro

Veja [`docs/ROADMAP.md`](docs/ROADMAP.md): camadas de Defesa Civil (áreas de risco, desastres, estações de chuva), dengue por município e planilha-modelo para dados locais. Fontes e limites: [`docs/FONTES.md`](docs/FONTES.md).

---

## ⚠️ Observações

- Os valores do Censo são de 2022 e os de PIB, de 2023; não representam o ano corrente.
- Fichas transcritas de prints podem conter erros de leitura até serem conferidas nas fontes originais.
- O El Niño não afeta todo o território de Minas Gerais de forma uniforme: os dados são apresentados como cenários de risco, não como previsão.

## 📜 Licença

Código-fonte: [MIT](LICENSE). Textos, documentos e dados próprios do projeto: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt-br). Dados de terceiros mantêm os termos de cada provedor. Detalhes em [LICENSES.md](LICENSES.md).
