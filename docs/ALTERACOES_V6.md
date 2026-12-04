# ORMBH-IA 6.0 — alterações

## Mapas

- `Mapa de Cidades` deixou de usar pontos circulares.
- Cada município RMBH + Colar usa a malha oficial do IBGE.
- Cada uma das 50 cidades possui uma cor de fronteira exclusiva.
- A aba `Previsão El Niño 2026–2027` reutiliza o mesmo mapa de fronteiras na visão geral.

## Chuva & Trovão

O mapa Windy é carregado em um iframe fixo no centro da RMBH + Colar, sem `allow="geolocation"`. A aba não solicita a localização do navegador e não altera o recorte conforme o país do visitante.

## Notícias RMBH + Colar

- O coletor está em `scripts/fetch_news.py`.
- O cache é salvo em `data/noticias_rmbh.json`.
- A coleta considera feeds brasileiros e Google News como fallback.
- A inclusão exige menção a um município, RMBH, Colar Metropolitano ou Grande BH e a um tema ambiental.
- A página atualiza o cache a cada 15 minutos e possui atualização manual.
- `.github/workflows/update-news.yml` agenda a coleta a cada hora quando o projeto estiver conectado ao GitHub.

## Central de Satélites

A central agora possui módulos separados para:

1. GOES-19 / NOAA-NESDIS;
2. NASA FIRMS;
3. NASA Worldview / GIBS;
4. Windy como camada meteorológica auxiliar;
5. fontes oficiais brasileiras.

Para ativar o FIRMS ao vivo, adicionar `FIRMS_MAP_KEY` aos Secrets do Streamlit.

## Território · Minas Gerais

A aba foi substituída pelo painel territorial com enquadramento fixo em Minas Gerais, contorno estadual do IBGE, seleção de período e lentes de municípios monitorados, sinais meteorológicos e focos de calor.

## Administração

A página não abre mais diretamente. É necessário configurar:

```toml
ADMIN_PASSWORD = "uma-senha-forte"
```

nos Secrets do Streamlit. A senha não deve ser gravada no repositório.

## Dados municipais

Foram garantidos arquivos JSON para os 50 municípios em `data/municipios/`. Os arquivos criados a partir de `_modelo.json` permanecem com status `parcial` e devem ser abastecidos gradualmente com fontes oficiais.
