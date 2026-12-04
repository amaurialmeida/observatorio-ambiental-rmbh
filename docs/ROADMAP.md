# Roadmap — preparação para o El Niño 2026–2027

Prioridade: **Defesa Civil** (chuva, enchente e deslizamento), com **saúde (dengue)** como camada extra.

## Já feito
- [x] Mapa hexagonal 3D, um hexágono por município da RMBH (pydeck)
- [x] Dados do IBGE (Censo 2022 e PIB 2023) para os 34 municípios
- [x] Ficha de Belo Horizonte e estrutura de fichas em JSON para os demais municípios
- [x] Repositório organizado em módulos, com documentação
- [x] Cadastro visual dos 34 municípios da RMBH + 16 do Colar Metropolitano
- [x] Mapa de cidades com bolhas, seleção e painel de perfil municipal
- [x] Mapas True Color e HeatMap com Folium
- [x] Monitoramento meteorológico atual por Open-Meteo, com fallback sem estimativa
- [x] Caderno de Eventos, Notícias do Brasil, Central de Satélites, Território e Administração
- [x] Aba El Niño 2026–2027 com 50 instâncias municipais, mapa, ranking, perfis e exportação

## Em andamento
- [ ] Fichas dos outros 29 municípios, em ordem alfabética (feitas: Baldim, Belo Horizonte, Betim, Brumadinho, Caeté)
- [ ] Conferência dos números de cada ficha na fonte original

## Próximos passos
- [ ] Lentes do mapa: população em área de risco, desastres registrados, domicílios sem esgoto/água/coleta
- [ ] Dengue por município (casos e incidência por 100 mil habitantes, com nível de alerta)
- [ ] Chuva e rios: estações do INMET, CEMADEN e ANA próximas de cada município
- [ ] Planilha-modelo (34 linhas) para dados locais: Defesa Civil municipal, plano de contingência, abrigos
- [ ] Seção "El Niño 2026–2027" nas fichas, com fonte e ano em cada número
- [ ] Tecnologias de outros projetos do portfólio (alertas, linha do tempo, painéis)
- [ ] Persistência completa do Caderno via Supabase Auth + RLS
- [ ] Camada GeoJSON de Minas Gerais para máscara cartográfica rígida nos mapas externos
- [ ] Qualidade do ar por estação oficial, após definir fonte e cobertura para o recorte municipal
- [ ] Treinar e validar modelo municipal real com séries históricas de INMET/CEMADEN/ANA e observações locais

## Princípios
- Nada é estimado: onde não há dado, o app mostra "sem dado".
- Toda informação traz fonte e ano.
- O El Niño não tem efeito uniforme em Minas Gerais: os dados são apresentados como cenários de risco, não como previsão.
