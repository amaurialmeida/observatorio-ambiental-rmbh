# Navegação: menu verde, 10 seções, nenhuma página removida

Cada seção tem um seletor no topo; só a visão escolhida é executada.

| Seção | Visões |
|---|---|
| 📌 Painel Geral | Painel Geral (dashboard) · Dados municipais |
| 🗺️ Monitoramento Territorial | Mapa de Cidades · Mapa Hexagonal |
| 🚨 Risco & Vulnerabilidade | Painel de Risco |
| 🔥 Focos de Risco & Desmatamento | Território · Minas Gerais · Central de Satélites · Antes e depois · Sentinel-2 |
| 💧 Clima & Recursos Hídricos | Chuva & Trovão · Temperatura · Mapa de calor · Monitoramento em Tempo Real |
| 🌊 Previsão El Niño | Previsão El Niño 2026–2027 |
| 🌿 Áreas Protegidas & Biodiversidade | True Color |
| 📊 Análise de Dados | Indicadores Municipais · Observatório Urbano |
| 📄 Relatórios | Notícias RMBH + Colar · Caderno de Eventos |
| ⚙️ Configurações | Dados e Fontes · Administração |

## Painel Geral: só dados reais
Os cartões, o ranking e os gráficos usam fontes reais: Open-Meteo (chuva e ar, modelo), InfoDengue, NASA FIRMS (com chave) e as fichas municipais (cobertura do solo, MapBiomas). Quando uma fonte não responde, o campo mostra "—" e um aviso. Nenhum número de exemplo.

Para mudar a organização, edite `SECOES` em `ormbh/navegacao.py`.
Limites: a porcentagem de nuvens é da cena inteira, não da cidade; o satélite passa a cada 2 a 5 dias; a imagem não mede dano nem substitui vistoria.

## Mapa operacional do Painel Geral
Controles acima do mapa: **Base** (Satélite ou Terreno), **Camada** (Fronteiras, Dengue, Chuva, Queimadas, Qualidade do ar), **Bolhas de temperatura** (azul = mais frias, amarelo = medianas, vermelho = mais quentes, relativo às 50 cidades) e **3D**. A cor de cada município segue os mesmos níveis (Baixo, Atenção, Alto, Crítico) do Painel de Risco; cinza é "sem dados". O mapa usa pydeck (o mesmo do Mapa Hexagonal) com imagens Esri e fronteiras do IBGE. A camada de queimadas precisa da chave `FIRMS_MAP_KEY`.
