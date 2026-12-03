# Metodologia

## Mapa hexagonal (um hexágono por município)

- Cada um dos 34 municípios ocupa uma célula hexagonal **do mesmo tamanho** (10 km entre faces opostas).
  O tamanho **não** representa a área real do município.
- As células ficam numa grade regular (coordenadas axiais, pontas para cima). A célula de cada município
  foi escolhida por um ajuste de menor deslocamento total entre a posição aproximada da sede e a grade,
  mantendo a vizinhança geográfica (código em `ormbh/hexmap.py`, posições em `ormbh/config.py`).
- Altura e cor mostram a **posição relativa** do município entre os 34 na lente escolhida
  (percentil); o valor real aparece ao passar o cursor.
- Não há estimativas espaciais: os números são os valores oficiais de cada município.

## Dados do IBGE

- Consulta ao SIDRA em paralelo, só para Minas Gerais (com recuo para o país inteiro).
- O cruzamento é feito pelo **nome do município + UF**, e o código IBGE serve de reserva.
- Se uma consulta falhar, a coluna fica vazia ("indisponível") e o app mostra um aviso, sem travar.

## Fichas municipais

Arquivos JSON em `data/municipios/`. Só aparecem as seções preenchidas; nada é estimado.
Veja `docs/FICHAS.md`.

## Limites

Veja `docs/FONTES.md`.
