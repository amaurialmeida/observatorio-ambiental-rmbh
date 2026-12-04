# Como preencher a ficha de um município

1. Copie `data/municipios/_modelo.json` ou abra o arquivo do município (`data/municipios/<nome-sem-acento>.json`).
2. Preencha **só o que tiver fonte**. Apague (ou deixe de fora) os campos sem dado. Não estime nem complete de cabeça.
3. Atualize os campos de controle:
   - `status`: `completo` (todas as seções planejadas), `parcial` (algumas) ou `aguardando` (vazia);
   - `atualizado_em`: data no formato `AAAA-MM-DD`;
   - `fonte`: de onde vieram os números e seus anos-base (ex.: "IBGE Censo 2022; MapBiomas 2024").
4. Rode o app (`streamlit run app.py`), abra **Mapa Hexagonal**, escolha o município e confira o painel.
5. Faça o commit. O contador "Fichas completas" do mapa atualiza sozinho.

## Campos aceitos

Valores em reais ficam **por extenso** (ex.: "R$ 24,1 mi" → `24100000`); o app abrevia na tela. Contagens como no print.
Tudo é opcional: o que faltar simplesmente não aparece.

| Campo | Tipo | Exemplo |
|---|---|---|
| `populacao`, `area_km2`, `densidade` | número | `7492`, `556`, `13.5` |
| `rendimentos` | objeto: `comida_reais`, `producao_reais`, `ouro_reais`, `ciencia`, `energia_mw`, `cultura` | `{"comida_reais": 24100000, "ciencia": 25}` |
| `colheita` | produto → valor em R$ | `{"Leite": 10900000}` |
| `mineracao_cfem` | objeto: `substancia`, `valor_reais` | `{"substancia": "Ferro", "valor_reais": 112600000}` |
| `energia_mw` | instalação → MW | `{"Gabriel Passos": 57}` |
| `universidades` | instituição → matrículas | `{"PUC Minas": 41876}` |
| `distritos`, `maravilhas` | lista de textos | `["Polo Industrial"]` |
| `empregos_formais`, `destaque_cidadaos` | número, texto | `146977`, "1 em cada 3 …" |
| `ocupacoes` | lista de `[setor, empregos, participação %, multiplicador ou null]` | `["Comércio", 1972, 25.8, null]` |
| `renda_pessoa`, `superior`, `alfabetizacao`, `esgoto`, `agua`, `idade_mediana`, `idhm`, `indigenas`, `quilombolas`, `desastres` | número | `1122`, `9.4`, `92.4` |
| `fe`, `cobertura`, `economia` | classe → % | `{"Floresta": 26.9}` |
| `floresta_perdida_pct` | número | `33.3` |
| `pib_per_capita` | número (R$) | `17635` |
| `anos` | objeto com os anos-base | `{"colheita": 2025, "pib": 2023}` |
| `referencia_br` | médias do Brasil usadas nas setas ▲/▼ | `{"renda_pessoa": 1639}` |
| `fonte`, `codigo`, `status`, `atualizado_em` | controle | |

Campos extras (por exemplo, dados de Defesa Civil para o El Niño) podem ser acrescentados no futuro;
veja `docs/ROADMAP.md`.
