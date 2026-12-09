# Alertas Oficiais, limiares em validação e formulário das prefeituras

## Quem envia o quê
- **INMET → aviso** (previsão de tempo severo; amarelo, laranja, vermelho). É a fonte da aba **Alertas Oficiais**.
- **Cemaden → monitoramento** de risco geo-hidrológico, repassado à Defesa Civil. Sem feed aberto por município integrado.
- **Defesa Civil → alerta ao celular** (Cell Broadcast "Alerta severo" e SMS 40199). Não há fonte pública desses disparos; o painel não os recebe.

## Aba Alertas Oficiais
- Fonte: `https://apiprevmet3.inmet.gov.br/avisos/ativos` (backend do portal do INMET, **não documentado**; pode mudar).
- Atualiza sozinha a cada 5 minutos (`st.fragment`). Cartões por cidade, contagens e marcação "NOVO" por sessão.
- Se a fonte cair ou o formato mudar, a página avisa que **ausência de dados não é ausência de avisos**. Nada é estimado.
- Ainda não verificado com a resposta real do INMET: nomes de campos são lidos de forma tolerante (`ormbh/alertas.py`).

## Limiares em validação
A etiqueta fixa aparece no Painel de Risco, no Painel Geral, no Mapa Hexagonal e no mapa operacional. Texto em `ormbh/risco.py` (`TEXTO_LIMIARES`). Quando a Defesa Civil validar as faixas, ajuste `LIMITES_*` e remova a etiqueta.

## Formulário das prefeituras
1. `docs/formulario_municipio.pdf` (PDF editável; regerar com `python scripts/gerar_formulario.py`, precisa de `reportlab`).
2. Município devolve o PDF preenchido. Coloque os PDFs numa pasta.
3. `python scripts/importar_formularios.py pasta/` (mostra) e depois `--aplicar` (grava `data/prefeituras/<município>.json`). Precisa de `pypdf`.
4. A aba **Análise de Dados → Informado pelo município** mostra os valores com a etiqueta "Informado pelo município".
Nome, e-mail e telefone de quem preenche **não são gravados** (repositório público). Os campos ficam em `ormbh/prefeituras.py`; mudou lá, regere o PDF.
