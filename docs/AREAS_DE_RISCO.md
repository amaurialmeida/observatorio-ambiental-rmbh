# Áreas de risco (inundação e deslizamento)

O painel **não cria** mapas de áreas alagáveis. Ele mostra e usa mapas de órgãos oficiais que você instala em `data/areas_risco/`, sempre com fonte, ano e municípios. Município sem arquivo aparece como **sem mapa** (isso não significa "sem risco").

## Onde procurar (verifique licença e ano)
- **SGB/CPRM**: *Cartas de suscetibilidade a movimentos gravitacionais de massa e inundação*, por município, no RIGEO (https://rigeo.sgb.gov.br). Há arquivos vetoriais (SIG) por município; por exemplo, a de Betim (2015): https://rigeo.sgb.gov.br/handle/doc/14917. Os arquivos são grandes (centenas de MB).
- **Prefeitura de Belo Horizonte**: *Cartas de inundação* (2009; atualização da bacia do Ribeirão Arrudas, 2023), visíveis no BH Map (https://bhmap.pbh.gov.br/v2/mapa/idebhgeo). A página não indica download de dados geográficos: peça o arquivo à PBH (Diretoria de Gestão de Águas Urbanas) ou ao portal de dados abertos.
- **Defesas Civis** municipais e estadual: setorização de risco e manchas de inundação de cada cidade.

## Como instalar um mapa (no seu computador)
1. `pip install pyshp pyproj shapely`
2. Veja os campos e as classes do arquivo:
   `python scripts/importar_areas_risco.py ARQUIVO.zip --listar`
3. Converta (exemplo):
   `python scripts/importar_areas_risco.py ARQUIVO.zip --nome "Carta de suscetibilidade de Betim" --orgao "SGB/CPRM" --ano 2015 --tipo suscetibilidade --municipio Betim --campo CLASSE --mapa "Alta=3,Média=2,Baixa=1" --url https://rigeo.sgb.gov.br/handle/doc/14917`
   - `--campo` é o campo que traz a classe; `--mapa` diz como cada classe vira nível (1 baixo, 2 médio, 3 alto).
   - Feição com classe não mapeada é **descartada** (e contada). Nada recebe nível por chute.
   - Sem `.prj`, informe `--crs EPSG:31983` (ou o código do arquivo).
   - Arquivo grande: aumente `--tolerancia-m` (ex.: 15).
4. Suba para o GitHub `data/areas_risco/<arquivo>.geojson` e `data/areas_risco/catalogo.json`.

## O que o painel faz com eles
- **Gestão de Riscos → Áreas de risco**: mapa, fontes e tabela das 50 cidades (com mapa / sem mapa).
- **Exposição de trajeto**: as áreas instaladas entram no cálculo sozinhas. Sozinha, a área pesa pouco; com chuva ou aviso no município, pesa muito.
- São áreas **suscetíveis**: não dizem se está alagando agora e não substituem o alerta da Defesa Civil.
