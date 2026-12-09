# Navegação: 8 seções, nenhuma página removida

O menu lateral tem 7 seções principais e 1 no rodapé ("Sistema"). Dentro de cada seção, um seletor no topo escolhe a visão; **só a visão escolhida é executada**, para não consultar todas as fontes a cada clique.

| Seção | Visões | Era (menu antigo) |
|---|---|---|
| 🌎 Visão geral | Panorama Metropolitano | Panorama Metropolitano |
| 🚨 Painel de Risco | Painel de Risco | Painel de Risco |
| 🗺️ Mapas | Mapa Hexagonal · Mapa de Cidades · True Color · Território · Minas Gerais | Mapa Hexagonal · Mapa de Cidades · Mapas True Color & Calor (aba True Color) · Território · Minas Gerais |
| 🏙️ Municípios | Observatório Urbano · Indicadores Municipais | Observatório Urbano · Indicadores Municipais |
| 🛰️ Tempo e Satélites | Chuva & Trovão · Temperatura · Mapa de calor · Monitoramento em Tempo Real · Central de Satélites · Antes e depois · Sentinel-2 | Chuva & Trovão · Mapas True Color & Calor (aba Mapa de calor) · Monitoramento em Tempo Real · Central de Satélites |
| 📰 Notícias e Eventos | Notícias RMBH + Colar · Caderno de Eventos | Notícias RMBH + Colar · Caderno de Eventos |
| 🌊 Previsão El Niño | Previsão El Niño 2026–2027 | Previsão El Niño 2026–2027 |
| ⚙️ Dados e Administração (rodapé) | Dados e Fontes · Administração | Dados e Fontes · Administração |

## Como mudar a organização
Tudo está em `ormbh/navegacao.py`, nos dicionários `SECOES` e `RODAPE`. Para mover uma página de seção, basta mover a linha `("Nome", função)`. Nenhuma página precisa ser reescrita.

## Antes e depois · Sentinel-2 (visão nova em Tempo e Satélites)
Escolha o município, a data do evento e o tamanho da área (6, 10 ou 20 km). O app busca no catálogo público Earth Search as cenas Sentinel-2 anteriores e posteriores ao evento, sugere as de menor nuvem e mais próximas da data, e mostra o recorte da cidade lado a lado, em cores reais (10 m). Lê só a janela da cidade, sem baixar a cena inteira. Usa a biblioteca `rasterio` (já incluída no `requirements.txt`).
Limites: a porcentagem de nuvens é da cena inteira, não da cidade; o satélite passa a cada 2 a 5 dias; a imagem não mede dano nem substitui vistoria.

## Mapa operacional do Painel Geral
Controles acima do mapa: **Base** (Satélite ou Terreno), **Camada** (Fronteiras, Dengue, Chuva, Queimadas, Qualidade do ar), **Bolhas de temperatura** (azul = mais frias, amarelo = medianas, vermelho = mais quentes, relativo às 50 cidades) e **3D**. A cor de cada município segue os mesmos níveis (Baixo, Atenção, Alto, Crítico) do Painel de Risco; cinza é "sem dados". O mapa usa pydeck (o mesmo do Mapa Hexagonal) com imagens Esri e fronteiras do IBGE. A camada de queimadas precisa da chave `FIRMS_MAP_KEY`.


## Acréscimos (Alertas Oficiais e Informado pelo município)
- **Alertas Oficiais** (seção própria, logo após o Painel Geral): avisos do INMET nas 50 cidades.
- **Análise de Dados → Informado pelo município**: dados declarados pelas prefeituras.
Veja `docs/ALERTAS_E_FORMULARIO.md`.
