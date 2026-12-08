
## Lentes de risco no Mapa Hexagonal

Além das lentes econômicas, o Mapa Hexagonal tem duas lentes de risco: **Dengue · nível de alerta** e **Chuva · máx. diário previsto**.

- A cor segue faixas fixas (verde, amarelo, laranja, vermelho), e não a posição relativa entre os municípios. Cinza = sem dado.
- Dengue: nível do InfoDengue na semana mais recente. Chuva: maior chuva diária prevista nos próximos 7 dias.
- Entram os 50 municípios (34 da RMBH + 16 do Colar). Se uma cidade não responder, ela fica cinza, sem estimativa.
- Se a fonte falhar, o mapa mostra o último resultado bom com a hora, ou fica cinza com o aviso. Nada é estimado.

## Lentes de qualidade do ar e focos de calor (v7.2)

- **Ar · AQI (modelo):** concentração estimada pelo modelo CAMS (via Open-Meteo), uma única consulta para as 50 cidades. Faixas do AQI americano: até 50 Baixo, até 100 Atenção, até 150 Alto, acima Crítico. **É modelo, não medição de estação.**
- **Fogo · focos em 48 h:** detecções VIIRS (NOAA-20 e NOAA-21) da NASA FIRMS, contadas dentro do limite de cada município pela malha oficial do IBGE. Focos de confiança baixa são descartados. Faixas aproximadas: 1, 3 e 10 focos. Zero focos não garante ausência de fogo (nuvens, hora da passagem do satélite).
- A lente de fogo precisa da chave gratuita `FIRMS_MAP_KEY` nos Secrets do Streamlit. Sem ela, o mapa mostra o aviso e fica cinza.
