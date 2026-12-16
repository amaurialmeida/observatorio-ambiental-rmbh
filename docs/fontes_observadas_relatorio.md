# Fontes observadas · sonda de 16/12/2026 12:11 UTC

## ANA · telemetria

Lista de estações: HTTP 504, 160 caracteres.
```
<html>
<head><title>504 Gateway Time-out</title></head>
<body>
<center><h1>504 Gateway Time-out</h1></center>
<hr><center>nginx</center>
</body>
</html>

```
FALHOU: ParseError: mismatched tag: line 6, column 2

## Cemaden (cópia publicada pelo SGB)

- total de estações (where 1=1): HTTP 200
  - contagem: 242
- com uf='MG': HTTP 200
  - contagem: 0
- 3 estações de exemplo: HTTP 200
  - campos: OBJECTID(OID), codestacao(String), latitude(Double), longitude(Double), cidade(String), nome(String), tipo(String), uf(String), chuva(Double), dataHora(String)
  - exemplo: {'OBJECTID': 1, 'codestacao': '270430217A', 'latitude': -9.6214, 'longitude': -35.748, 'cidade': 'MACEIÓ', 'nome': 'Chã da Jaqueira', 'tipo': 'Pluviométrica', 'uf': 'AL', 'chuva': 1, 'dataHora': '2019-09-17 10:00:00.0'} geometria: {'x': -35.747999999999934, 'y': -9.621399999999937}
  - exemplo: {'OBJECTID': 2, 'codestacao': '270430217A', 'latitude': -9.6214, 'longitude': -35.748, 'cidade': 'MACEIÓ', 'nome': 'Chã da Jaqueira', 'tipo': 'Pluviométrica', 'uf': 'AL', 'chuva': 1.2, 'dataHora': '2019-09-17 10:10:00.0'} geometria: {'x': -35.747999999999934, 'y': -9.621399999999937}
  - exemplo: {'OBJECTID': 3, 'codestacao': '270430217A', 'latitude': -9.6214, 'longitude': -35.748, 'cidade': 'MACEIÓ', 'nome': 'Chã da Jaqueira', 'tipo': 'Pluviométrica', 'uf': 'AL', 'chuva': 0.2, 'dataHora': '2019-09-17 10:20:00.0'} geometria: {'x': -35.747999999999934, 'y': -9.621399999999937}
- valores distintos de uf: HTTP 200
  - ufs: AL
Leitura pelo painel: estações dentro da região: **0**. Situações: {}
Amostra de horas informadas: 
- Canal do Cemaden http://sjc.salvar.cemaden.gov.br/resources/graficos/interativo/getJson2.php?uf=MG: FALHOU ConnectionError: HTTPConnectionPool(host='sjc.salvar.cemaden.gov.br', port=80): Max retries exceeded with url: /resources/graficos/interativo/getJson2.php?uf=MG (Cause
- Canal do Cemaden https://sjc.salvar.cemaden.gov.br/resources/graficos/interativo/getJson2.php?uf=MG: FALHOU ConnectionError: HTTPSConnectionPool(host='sjc.salvar.cemaden.gov.br', port=443): Max retries exceeded with url: /resources/graficos/interativo/getJson2.php?uf=MG (Cau

## MapBiomas Alerta

Segredos `MAPBIOMAS_ALERTA_EMAIL` e `MAPBIOMAS_ALERTA_SENHA` não configurados: login não testado.
Para testar: crie uma conta em https://plataforma.alerta.mapbiomas.org, guarde os dois valores nos Secrets do GitHub (Actions) e rode de novo.

## MapBiomas Fogo (página do método e produtos)

HTTP 404. Links ligados a fogo ou a arquivos de dados (3):
- https://brasil.mapbiomas.org/en/metodo-mapbiomas-fogo/
- https://brasil.mapbiomas.org/iniciativas-e-produtos/fogo/
- https://plataforma.monitorfogo.mapbiomas.org/
