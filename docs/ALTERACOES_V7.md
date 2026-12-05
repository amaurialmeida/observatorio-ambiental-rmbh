# ORMBH-IA v7.0 — Grade equal-area e território dinâmico

A aba **Mapa Hexagonal** foi reestruturada para as 50 cidades da RMBH + Colar. A grade usa Albers cônica equivalente, seguindo a referência técnica do Terra Brasilis, com 25 km entre faces opostas. As malhas municipais são obtidas do IBGE e reprojetadas antes da interseção; cada célula conserva todos os municípios que atravessa e os indicadores são repartidos pela fração de área ocupada. A cor e a extrusão continuam mostrando a posição relativa da lente selecionada.

A aba **Território · Minas Gerais** deixou de usar bolhas sem significado. Ela usa as coordenadas dos 50 municípios e leituras atuais do Open-Meteo, com temperatura em graus Celsius, condição, umidade, chuva e vento no popup e na tabela. A escala é azul para a menor temperatura observada, amarelo no centro e vermelho para a maior. A base cartográfica padrão passou a ser OpenStreetMap; mapas que precisam de imagem usam Esri World Imagery ou World Street Map. CartoDB/Carto Positron foi removido para evitar o erro `API Key Required`; ele era apenas um estilo visual claro de mapa-base, não uma fonte dos indicadores.

A aba **Central de Satélites** também passou a usar OpenStreetMap como base do mapa FIRMS e do mapa GIBS. Se `FIRMS_MAP_KEY` não estiver nos Secrets, a interface mostra instruções e não renderiza um mapa quebrado. Quando a chave está presente, os focos continuam sendo consultados na API oficial da NASA e exibidos com os dados retornados.

A aba **Indicadores Municipais** consulta a tabela 5938 do IBGE/SIDRA para o PIB total de 2023 e para os componentes VAB de 2021. Os códigos usados são 513 (agropecuária), 517 (indústria), 525 (administração, defesa, educação e saúde públicas e seguridade social) e 6575 (serviços exclusive essa administração). A escolha de 2021 é intencional: na resposta oficial consultada, os componentes de 2022 e 2023 retornam `...`, enquanto 2021 tem valores numéricos. `N/D` significa indisponibilidade ou ausência oficial; não são criadas estimativas.

## Fontes

- Terra Brasilis: https://github.com/letsdata/terra-brasilis
- IBGE SIDRA, tabela 5938: https://sidra.ibge.gov.br/tabela/5938
- API SIDRA: https://apisidra.ibge.gov.br/values
- IBGE Censo 2022, tabela 4709: https://sidra.ibge.gov.br/tabela/4709
- IBGE malhas municipais: https://servicodados.ibge.gov.br/api/v3/malhas
- Open-Meteo: https://open-meteo.com/
- NASA FIRMS: https://firms.modaps.eosdis.nasa.gov/
- NASA GIBS/Worldview: https://worldview.earthdata.nasa.gov/

## Validação realizada

A versão foi compilada com `python3 -m compileall -q app.py ormbh scripts`. Foram confirmados 50 municípios na configuração, 50 malhas oficiais, 50 cenários El Niño, 50 linhas IBGE, 50 valores preenchidos em cada componente VAB e 45 células equal-area que intersectam o recorte. O servidor Streamlit respondeu `ok` no endpoint de health check. O número de células é menor que 50 porque a grade é espacial: uma célula de 25 km pode conter partes de vários municípios e os municípios maiores ocupam mais de uma célula.
