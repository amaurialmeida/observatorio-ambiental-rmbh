# ORMBH-IA v7.1 — imagery recente e qualidade do ar modelada

A Central de Satélites recebeu a seção **Imagery recente · Sentinel-2 L2A**. A busca usa o catálogo STAC público Earth Search/Element 84, limitada ao retângulo RMBH + Colar, com filtro de cobertura de nuvens, data de aquisição, footprints, thumbnail e link para o COG True Color. A aplicação consulta metadados e preview; não baixa o raster completo.

A operação FIRMS foi ajustada para utilizar VIIRS NOAA-20, VIIRS NOAA-21 e MODIS NRT. Suomi-NPP deixou de aparecer como fonte operacional. A consulta continua dependendo de `FIRMS_MAP_KEY`; na ausência da chave, a tela apresenta instruções e não renderiza um mapa quebrado. Os popups exibem sensor, data, horário UTC e confiança quando esses campos são retornados.

O Monitoramento Ambiental passou a consultar qualidade do ar modelada pelo CAMS global via Open-Meteo. Os valores de AQI, PM2.5, PM10, ozônio e NO₂ são apresentados como **modelo, não estação**. OpenAQ não foi misturado ao resultado: será uma camada futura, condicionada à validação de estações próximas e de sua cobertura na RMBH + Colar.

## Fontes

- Sentinel-2 L2A COGs / catálogo STAC: https://earth-search.aws.element84.com/v1/
- Copernicus Sentinel Legal Notice: https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice
- NASA GIBS/Worldview: https://gibs.earthdata.nasa.gov/
- NASA FIRMS: https://firms.modaps.eosdis.nasa.gov/
- Open-Meteo Air Quality / CAMS: https://open-meteo.com/en/docs/air-quality-api
- IBGE Malhas Territoriais: https://servicodados.ibge.gov.br/api/v3/malhas

## Limitações

O catálogo STAC pode não possuir cenas sem nuvens para todos os dias. A porcentagem de nuvens é metadado da cena, não uma garantia de céu limpo sobre cada município. O preview não substitui análise radiométrica ou produto oficial de Defesa Civil.

O CAMS é uma estimativa de modelo. Ele não deve ser usado como medição de estação nem como confirmação de conformidade ambiental local. Avisos oficiais continuam sendo responsabilidade dos órgãos competentes.

A consulta FIRMS ainda cobre o retângulo estadual de Minas Gerais. A atribuição de cada foco a um dos 50 municípios será uma próxima melhoria, com cruzamento espacial pelas malhas municipais do IBGE.

## Validação realizada

- Compilação de `app.py` e do pacote `ormbh` concluída sem erro.
- Configuração confirmada com 50 municípios e coordenadas únicas.
- Consulta de teste ao Earth Search retornou cenas Sentinel-2 para o recorte.
- Consulta de teste ao CAMS retornou valores para Belo Horizonte.
