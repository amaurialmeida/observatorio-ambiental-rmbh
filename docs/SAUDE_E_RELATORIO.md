# Última atualização, saúde das fontes e relatório em PDF

**Horário de Brasília.** Todas as horas mostradas ao usuário passam por `ormbh/saude.hora_br`. Antes, várias telas usavam o relógio do
servidor (UTC no Streamlit Cloud), então mostravam 3 h a mais.

**Rodapé em toda tela.** `navegacao.exibir` termina cada visão com uma linha: hora em que a página foi montada, quantas fontes ao vivo
responderam, hora do dado ao vivo mais recente e a data da última atualização das fichas (`data/auto/_status.json`).

**Configurações → Saúde das fontes.** Tabela por fonte (chuva, temperatura, ar, dengue, focos, avisos INMET): estado, último sucesso,
última falha. O botão "Testar as fontes agora" faz uma consulta mínima em cada uma. O registro vive na memória do servidor: reiniciar o app zera.
`risco.com_reserva` registra sucesso ou falha de cada consulta sem mudar o comportamento (último resultado bom como reserva).

**Relatórios → Exportar relatório (PDF).** Um PDF por cidade (situação agora, avisos INMET, perfil da ficha, "informado pelo município" se houver,
fontes com hora) ou o resumo das cidades por prioridade. Fonte indisponível aparece como "fonte indisponível", nunca como zero.
Todo PDF leva a etiqueta "Limiares em validação" e o aviso de que não substitui INMET, Cemaden e Defesa Civil (199).
Código: `ormbh/relatorio.py` (sem Streamlit, testável) e `ormbh/paginas/relatorio.py`.

Testes: `tests/test_saude_relatorio.py`.

## Relatório mais completo (PDF)
Gráficos de chuva diária (barras; cinza = últimos 7 dias do modelo, azul = previsão) e de dengue (casos notificados e estimados por semana;
semana sem valor fica sem ponto, nada é preenchido). Opção "Só cidades em Alto ou Crítico": resumo + uma a duas páginas por cidade, em um PDF.
