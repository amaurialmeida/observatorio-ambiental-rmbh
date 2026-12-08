# Fontes de dados

| Dado | Fonte | Como entra no app |
|---|---|---|
| População | IBGE, Censo Demográfico 2022 (SIDRA, tabela 4709) | Consulta automática |
| PIB e valor adicionado (agropecuária, indústria, serviços, administração) | IBGE, PIB dos Municípios 2023 (SIDRA, tabela 5938) | Consulta automática |
| Contorno de Minas Gerais | IBGE, Malhas Territoriais (API v3) | Consulta automática; se falhar, o mapa funciona sem o contorno |
| Chuva e raios | Windy (embed) | Incorporado |
| Meteorologia atual | Open-Meteo | Consulta por município; modelo público, não pluviômetro |
| Imagery recente Sentinel-2 | Earth Search / Element 84, Sentinel-2 L2A COGs | Catálogo STAC, footprints e preview no recorte RMBH + Colar |
| Imagens globais | NASA GIBS / Worldview | Camadas WMS selecionáveis por data |
| Focos térmicos | NASA FIRMS | VIIRS NOAA-20, VIIRS NOAA-21 e MODIS NRT; requer `FIRMS_MAP_KEY` |
| Qualidade do ar modelada | CAMS global via Open-Meteo | AQI, PM2.5, PM10, ozônio e NO₂; não é medição de estação |
| Fichas municipais | Referência Terra Brasilis / Almanaque (prints) | Transcrição manual em `data/municipios/*.json`, **a conferir uma a uma** |
| Camada operacional (vistorias, focos, PNCD) | Dados demonstrativos | Ainda sem base real |

## Limites conhecidos

- Os valores do Censo são de 2022 e os de PIB, de 2023: não representam o ano corrente.
- A posição de cada hexágono é aproximada (calculada pela localização das sedes municipais).
- Fichas transcritas de prints podem conter erros de leitura até serem conferidas na fonte original.
- A cobertura de nuvens do Sentinel-2 é metadado da cena e o preview não substitui análise radiométrica.
- CAMS é modelo atmosférico; não deve ser apresentado como estação ou medição local.
- FIRMS retorna detecções térmicas, não confirmação isolada de incêndio. A atribuição municipal por malha IBGE ainda está planejada.

## Fontes previstas

IBGE (MUNIC, áreas de risco), Atlas Digital de Desastres, CEMADEN, SGB/CPRM, INMET, ANA, IGAM,
INPE (focos de calor), MapBiomas, InfoDengue (Fiocruz), CNES e OpenAQ (estações de qualidade do ar, após validação de cobertura).

## Atribuições adicionais

- Earth Search / Element 84 e dados modificados Copernicus Sentinel: [Earth Search](https://earth-search.aws.element84.com/v1/) e [aviso legal Sentinel](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice).
- NASA GIBS/Worldview: [GIBS](https://gibs.earthdata.nasa.gov/).
- NASA FIRMS: [FIRMS](https://firms.modaps.eosdis.nasa.gov/).
- CAMS/Open-Meteo: [Air Quality API](https://open-meteo.com/en/docs/air-quality-api).
