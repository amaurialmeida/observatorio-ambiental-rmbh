# Áreas de risco (inundação, alagamento e deslizamento)

O painel **não cria** mapas de áreas alagáveis. Ele baixa mapas leves de órgãos oficiais e mostra, com fonte e ano, quais cidades têm mapa. Cidade sem mapa aparece como **sem mapa** (isso não significa "sem risco").

## Como funciona (sem arquivos pesados)
O GitHub baixa os mapas direto da fonte, já simplificados (alvo: poucos MB por cidade), e grava em `data/areas_risco/`. Você não precisa baixar nem subir arquivo grande.

1. GitHub → **Actions** → **Baixar áreas de risco** → *Run workflow* → ação **baixar**.
2. O workflow lê `data/areas_risco/fontes.json`, baixa cada fonte, grava `<id>.geojson` e atualiza `catalogo.json`.
3. Ele escreve `docs/areas_risco_relatorio.md` com o que deu certo, o que falhou e as **classes encontradas** em cada fonte. Se uma fonte falhar, o arquivo anterior é mantido.
4. Feição com classe não reconhecida é descartada e contada (nunca recebe nível por chute). Se o relatório mostrar classes que ficaram de fora, ajuste o campo `mapa` da fonte.

## Fontes configuradas hoje
| Cidade | Fonte | Tipo de acesso |
|---|---|---|
| Contagem | Setorização de risco geológico (SGB/CPRM), serviço ArcGIS da Prefeitura de Contagem | consulta por página, em lat/lon |
| Belo Horizonte | Áreas de risco geológico, portal de dados abertos da PBH (CSV de ~5 MB, atualização 2025) | CSV com geometria em texto |

Atenção: são mapas de **risco geológico** (deslizamento e, conforme a fonte, processos hidrológicos). A Carta de Inundação de BH (2009, e a do Ribeirão Arrudas, 2023) só está visível no BH Map; não há download aberto conhecido. Peça à PBH (Diretoria de Gestão de Águas Urbanas) ou à Defesa Civil de BH o arquivo geográfico.

## Incluir outra cidade
1. Procure o serviço: portal de geoprocessamento da prefeitura (ArcGIS REST), o geoportal do SGB (`geoportal.sgb.gov.br`, serviço "gestaoterritorial/risco", *Setorização de Risco*) ou dados abertos.
2. Rode o workflow com a ação **inspecionar** e a URL. O relatório lista camadas, campos e valores das classes.
3. Acrescente uma entrada em `data/areas_risco/fontes.json` (copie uma existente):
   - `tipo_fonte`: `arcgis` (URL da camada, terminando em `/0`, `/1`...) ou `csv_wkt` (CSV com coluna de geometria em WKT; informe `crs`).
   - `campo_classe` e `mapa`: como cada classe vira nível (1 baixo, 2 médio, 3 alto).
   - `where`: filtro, quando o serviço cobre mais de uma cidade (ex.: `munic='Betim'`).
4. Rode **baixar** de novo.

Opcional, no seu computador: `scripts/importar_areas_risco.py` converte um shapefile ou GeoJSON local (veja `--listar`), mas para mapas grandes prefira o workflow.

## O que o painel faz com os mapas
- **Gestão de Riscos → Áreas de risco**: mapa, fontes e tabela das 50 cidades (com mapa / sem mapa).
- **Exposição de trajeto**: as áreas entram no cálculo sozinhas. Sozinha, a área pesa pouco; com chuva ou aviso no município, pesa muito.
- São áreas **suscetíveis**: não dizem se está alagando agora e não substituem o alerta da Defesa Civil.
