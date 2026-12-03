# Fontes de dados

| Dado | Fonte | Como entra no app |
|---|---|---|
| População | IBGE, Censo Demográfico 2022 (SIDRA, tabela 4709) | Consulta automática |
| PIB e valor adicionado (agropecuária, indústria, serviços, administração) | IBGE, PIB dos Municípios 2023 (SIDRA, tabela 5938) | Consulta automática |
| Contorno de Minas Gerais | IBGE, Malhas Territoriais (API v3) | Consulta automática; se falhar, o mapa funciona sem o contorno |
| Chuva e raios | Windy (embed) | Incorporado |
| Fichas municipais | Referência Terra Brasilis / Almanaque (prints) | Transcrição manual em `data/municipios/*.json`, **a conferir uma a uma** |
| Camada operacional (vistorias, focos, PNCD) | Dados demonstrativos | Ainda sem base real |

## Limites conhecidos

- Os valores do Censo são de 2022 e os de PIB, de 2023: não representam o ano corrente.
- A posição de cada hexágono é aproximada (calculada pela localização das sedes municipais).
- Fichas transcritas de prints podem conter erros de leitura até serem conferidas na fonte original.

## Fontes previstas

IBGE (MUNIC, áreas de risco), Atlas Digital de Desastres, CEMADEN, SGB/CPRM, INMET, ANA, IGAM,
INPE (focos de calor), MapBiomas, InfoDengue (Fiocruz) e CNES.
