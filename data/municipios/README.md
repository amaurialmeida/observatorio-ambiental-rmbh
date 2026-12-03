# Fichas municipais

Um arquivo JSON por município da RMBH (34 no total), com o nome do município sem acentos e com hífens
(`belo-horizonte.json`, `sao-jose-da-lapa.json`).

- `status`: `completo`, `parcial` ou `aguardando`.
- Só entram os campos que têm valor; o app esconde o que está vazio. **Nada é estimado.**
- Todo arquivo preenchido deve trazer `fonte` (de onde vieram os números e os anos-base) e `atualizado_em`.
- `_modelo.json` é um arquivo em branco para copiar.

Passo a passo completo em [`docs/FICHAS.md`](../../docs/FICHAS.md).
