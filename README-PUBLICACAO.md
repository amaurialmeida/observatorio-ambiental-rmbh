# Publicação do site institucional ORMBH-IA no GitHub Pages

Este pacote adiciona uma página institucional estática ao repositório existente. **Não substitui nem altera o app.py, o código Python, os dados ou a aplicação Streamlit.**

## Arquivos
- `index.html`: página institucional responsiva.
- `.nojekyll`: evita processamento Jekyll desnecessário.
- `README-PUBLICACAO.md`: este guia.

## 1. Enviar os arquivos ao repositório
1. Abra https://github.com/amaurialmeida/observatorio-ambiental-rmbh
2. Na aba **Code**, escolha **Add file → Upload files**.
3. Envie `index.html` e `.nojekyll` para a raiz do repositório (não envie para dentro de `docs/`).
4. No campo de mensagem, use `Add institutional landing page for ORMBH-IA`.
5. Clique em **Commit changes**.

Não substitua `app.py`, `requirements.txt`, `ormbh/`, `data/` ou outros arquivos existentes.

## 2. Ativar GitHub Pages
1. No repositório, abra **Settings → Pages**.
2. Em **Build and deployment**, em **Source**, selecione **Deploy from a branch**.
3. Em **Branch**, selecione `main`.
4. Em **Folder**, selecione `/(root)`.
5. Clique em **Save**.

A documentação oficial confirma que o Pages pode publicar a partir da raiz (`/`) de uma branch. O arquivo de entrada `index.html` deve ficar no nível superior da pasta publicada.

## 3. Endereço esperado
https://amaurialmeida.github.io/observatorio-ambiental-rmbh/

A primeira publicação pode levar alguns minutos. Acompanhe o andamento em **Actions** ou em **Settings → Pages**. O GitHub exibirá o link quando o site estiver publicado.

## 4. Teste
- Abra o endereço GitHub Pages.
- Teste o botão **Acessar o Atlas interativo**.
- Teste o link **Explorar o projeto no GitHub**.
- Abra também https://observatorio-ambiental-rmbh.streamlit.app/ para confirmar que a aplicação continua funcionando.

## Observações
- GitHub Pages hospeda a página HTML/CSS, não executa Python/Streamlit.
- A aplicação interativa permanece no Streamlit Community Cloud.
- A página usa os dados descritivos que constam no README atual do repositório: 50 municípios (34 RMBH + 16 Colar Metropolitano), Censo 2022, PIB 2023 e hexágonos de 10 km.
- Se os números, a abrangência ou a metodologia do aplicativo mudarem, atualize também o texto da página.
- Antes de tornar público, confirme que o repositório não contém chaves, senhas, tokens ou dados pessoais. O GitHub Pages é público.
