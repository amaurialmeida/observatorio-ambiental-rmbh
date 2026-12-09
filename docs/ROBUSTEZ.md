# Robustez

- **Testes:** `pip install -r requirements-test.txt && python -m pytest -q` (79 testes: cada tela do menu, 50 fichas, avisos do INMET, formulário). Nenhuma chamada de rede real. O GitHub roda isso a cada commit (aba Actions → "Testes").
- **Dependabot:** pull requests mensais para bibliotecas e Actions desatualizadas. Leia o resultado dos testes antes de aceitar.
- **Streamlit ≥ 1.50:** `use_container_width` foi trocado por `width="stretch"` (o antigo será removido). `st_folium` mantém o parâmetro próprio.
- **Python:** o app usa recursos do 3.12 (`qualidade_ar.py`). No Streamlit Cloud, escolha Python 3.12 ou superior em Advanced settings.
- **Ainda manual:** licença (decisão do autor), validação dos limiares com a Defesa Civil, teste com as fontes reais.
