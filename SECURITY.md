# Política de segurança

O Observatório Ambiental RMBH é um projeto voluntário de apoio à decisão. Ele **não substitui** os avisos e alertas oficiais do INMET, do Cemaden e da Defesa Civil (199).

## Como avisar sobre um problema de segurança
Use **Security → Report a vulnerability** neste repositório (relato privado do GitHub). Não abra uma *issue* pública com detalhes da falha.
Informe: o que viu, em qual tela, e como reproduzir. Responderei assim que possível; é um projeto voluntário, sem prazo garantido.

## O que o projeto faz para reduzir riscos
- Chaves (ex.: `FIRMS_MAP_KEY`) ficam só nos **Secrets** do Streamlit, nunca no código.
- Dados pessoais de quem preenche o formulário das prefeituras (nome, e-mail, telefone) **não são gravados** no repositório.
- Quando uma fonte externa falha, o painel mostra "—" e avisa; **nunca estima valores**.
- Testes automáticos abrem todas as telas a cada alteração (`.github/workflows/testes.yml`) e o Dependabot avisa de bibliotecas desatualizadas.

## Fora do escopo
Falhas nos serviços de terceiros (IBGE, INMET, Open-Meteo, InfoDengue, NASA FIRMS, Esri, Streamlit Cloud) devem ser reportadas aos respectivos responsáveis.
