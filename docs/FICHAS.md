# Ficha de um município


## Campos aceitos

| Campo | Tipo | Exemplo |
|---|---|---|
| `populacao`, `area_km2`, `densidade` | número | `2315560`, `331`, `6995.6` |
| `producao_bilhoes`, `ouro_bilhoes`, `comida_milhoes` | número | `16.1` |
| `ciencia_mil`, `cultura_mil`, `energia_total_mw` | número | `173.1`, `14.2`, `38` |
| `maravilhas` | lista de textos | `["UFMG"]` |
| `colheita` | produto → valor em R$ | `{"Leite": 886000}` |
| `universidades` | instituição → matrículas | `{"PUC Minas": 41876}` |
| `energia_mw` | instalação → MW | `{"Contagem": 19}` |
| `empregos_formais` | número | `1729215` |
| `ocupacoes` | lista de `[setor, empregos, participação %, multiplicador ou null]` | `["Educação", 305100, 17.6, 2.7]` |
| `renda_pessoa`, `superior`, `alfabetizacao`, `esgoto`, `agua`, `idhm` | número | `2749`, `32.9`, `97.8` |
| `cobertura` | classe → % da área | `{"Floresta": 5.0}` |
| `economia` | setor → % do PIB | `{"Serviços": 68.6}` |
| `recursos_cfem` | texto | `"Areia de fundição — R$ 3.236"` |

Campos extras (por exemplo, dados de Defesa Civil para o El Niño) podem ser acrescentados no futuro;
veja `docs/ROADMAP.md`.
