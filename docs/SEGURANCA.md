# Segurança (camada 1)

Alterações desta rodada:
- Notícias: título, fonte, data e link vindos de RSS são escapados antes de entrar em HTML; só links http(s) são aceitos.
- Botão "Atualizar notícias": no máximo uma coleta a cada 10 minutos para todos os visitantes.
- Senha de administração: comparação em tempo constante, espera após erro e bloqueio após 5 tentativas por sessão.
- Painel operacional demonstrativo removido do Panorama (números de exemplo, sem base real). O arquivo `ormbh/operacional.py` continua no repositório, sem uso.
- Caderno de Eventos: eventos de exemplo removidos. Fica vazio até existir uma base verificada.
- Aviso fixo em todas as páginas: apoio à decisão, não substitui INMET, Cemaden e Defesa Civil (199).

Para reportar uma falha de segurança, abra uma issue privada ou escreva ao mantenedor do repositório.
