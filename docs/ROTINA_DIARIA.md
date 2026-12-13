# Rotina diária: histórico de risco e resumo em PDF

Todo dia às 05:30 (Brasília) o GitHub Actions roda `scripts/rotina_diaria.py` (workflow "Rotina diária"):
- consulta chuva, dengue, qualidade do ar, focos de calor (precisa do secret `FIRMS_MAP_KEY`) e avisos do INMET;
- grava uma linha por município em `data/historico/risco.csv` (fonte que não respondeu fica **em branco**, nunca zero);
- gera `data/resumo/resumo_diario.pdf` (e uma cópia do dia; guarda os últimos 14);
- se **nenhuma** fonte respondeu, não grava nada.

No app: **Relatórios → Resumo diário** (PDF aberto na página, com botão de baixar) e **Gestão de Riscos → Histórico de risco**.

Primeira vez: GitHub → Actions → "Rotina diária" → Run workflow. O histórico só começa a existir a partir daí (nada é estimado para o passado).

Atenção: o workflow faz um commit por dia, e cada commit reinicia o app por alguns segundos. Se isso incomodar, mude o horário no `cron` do arquivo `.github/workflows/rotina-diaria.yml`.

Privacidade: só números agregados por município de fontes públicas. Nenhum dado pessoal.
