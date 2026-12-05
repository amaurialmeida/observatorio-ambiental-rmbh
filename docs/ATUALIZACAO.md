# Atualização automática dos dados oficiais

## Como funciona

1. **A ficha é o valor fixo.** `data/municipios/<cidade>.json` sempre existe e sempre aparece, mesmo sem internet.
2. **Uma camada automática fica por cima.** `data/auto/<cidade>.json` guarda o valor oficial, o ano, a fonte e a data da última confirmação. O app lê a ficha e troca o campo pelo valor oficial só se o arquivo existir e o valor passar na validação.
3. **O GitHub Actions consulta as fontes** (`scripts/atualizar_dados.py`, workflow `.github/workflows/atualizar-dados.yml`) no dia 1 de cada mês ou quando você clicar em *Run workflow*.
4. **O app nunca chama a API no clique.** Ele só lê arquivos, então não trava nem quebra se uma fonte sair do ar.

## Campos atualizados hoje

| Campo | Fonte | Ano |
|---|---|---|
| População (e densidade, recalculada com a área da ficha) | IBGE · SIDRA, tabela 4709 | Censo 2022 |
| Composição econômica (%) | IBGE · SIDRA, tabela 5938, valor adicionado por setor | 2023 |

## Regras de segurança

- Se nenhuma consulta responder, nada é gravado e o workflow fica vermelho. O valor anterior continua valendo.
- Valor que salta mais de 25% contra a última coleta é descartado.
- População oficial com menos da metade ou mais do dobro da ficha é descartada (provável erro de casamento de nomes).
- Composição econômica que não soma entre 95% e 105% não é usada pelo app.
- O código IBGE do `config.py` é comparado com o do SIDRA. Diferenças aparecem em "Avisos" do relatório.

## Relatório de conferência

Cada execução gera `data/auto/_relatorio.md` com as diferenças entre a ficha (transcrita dos prints) e o valor oficial. Ele serve de conferência automática de população e economia.

## Rodar na sua máquina

```bash
pip install requests
python scripts/atualizar_dados.py
```

## Como acrescentar outra fonte

1. Escreva a consulta em `scripts/atualizar_dados.py` e grave o resultado em `campos` do arquivo do município (`valor`, `ano`, `fonte`).
2. Em `ormbh/fichas.py`, acrescente o campo em `_aplicar_auto`.
3. Dados que mudam rápido (chuva, alertas, dengue) não entram nesse fluxo mensal. Devem ser consultados dentro do app, com `st.cache_data` e prazo curto, mostrando o último valor e a data se a consulta falhar.
