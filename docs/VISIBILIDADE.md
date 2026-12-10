# Visibilidade controlada pelo administrador

Como usar: Configurações → Administração → digite a senha e tecle ENTER. Entra o modo administrador (menu recarrega sozinho).

- ❌ **Ocultar** = some para quem não é administrador. ✅ **Mostrar** = volta para todos. Vale na hora.
- Onde aparecem os botões: painel "Visibilidade para o público" em Administração (todas as seções e visões); expansor "Visibilidade desta seção e visão" em cada tela; botão no mapa operacional do Painel Geral; mini-painel nas lentes do Território MG e nas abas da Central de Satélites.
- Para o administrador, itens ocultos aparecem com ❌ no menu e uma faixa "Oculto ao público".
- Configurações/Administração nunca pode ser ocultada.
- Seção cujas visões estão todas ocultas some do menu do público.

Persistência: a lista fica em `data/visibilidade.json`. No Streamlit Cloud esse arquivo se perde quando o app reinicia.
Para fixar: botão "Salvar no GitHub" (Secret `GITHUB_TOKEN` com permissão de escrita em Contents; opcional `GITHUB_REPO`), ou "Baixar visibilidade.json" e enviar ao repositório em `data/`.
Cada commit reinicia o app no Streamlit Cloud: salve só quando terminar de ajustar.

Segurança: a senha segue só em `ADMIN_PASSWORD` (Secrets). Ocultar não é confidencialidade: dados continuam nos arquivos públicos do repositório.

## Cobertura automática (projeto inteiro)
`navegacao.exibir` marca o contexto da visão e `visibilidade.instalar()` envolve, uma única vez, os elementos do Streamlit:
mapas (pydeck, `st_folium`), gráficos (plotly/altair/barras/linhas), tabelas (`st.dataframe`), imagens, quadros incorporados
(`components.html`), títulos (`st.subheader`) e conjuntos de abas (`st.tabs`). Cada um ganha ❌/✅ para o administrador, sem editar página por página.
A chave do item é `auto:<seção>/<visão>/<tipo>@<último título>#<ordem>`; se o código de uma tela mudar muito, a ordem pode mudar
e um item ocultado antes volta a aparecer: confira em Administração, lista "Itens ocultos agora".
O interruptor "Mostrar botões ❌/✅ dentro das telas" liga/desliga os botões sem sair do modo administrador.
Não cobertos automaticamente: textos/cartões em HTML, `st.metric`, botões de download. Para esses, oculte a visão inteira ou peça um guarda específico.
Testes: `tests/test_visibilidade.py` oculta tudo em cada uma das 21 telas e confirma que o público abre sem erro.
