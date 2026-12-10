# Formulários por cidade (proteção contra cópia)

Problema: no formulário em branco o município é uma lista dentro do arquivo. Quem preenche Belo Horizonte e troca a lista para Betim
mantém todas as respostas, e uma cidade vira cópia de outra.

Solução:
1. A página "Informado pelo município" baixa **um PDF por cidade**, com o município travado (somente leitura) e um código de controle (`<código IBGE>-<município>`).
2. `scripts/importar_formularios.py` **recusa** arquivo cujo município não bate com o código de controle.
3. O importador compara as cidades entre si e com o que já está gravado: 80% ou mais dos campos numéricos/sim-não idênticos (mínimo de 5 em comum) gera
   "ALERTA DE CÓPIA" e **não grava** as duas até você conferir (`--aceitar-copias` libera).
4. O formulário em branco continua disponível, com aviso em vermelho no topo.

`python scripts/gerar_formulario.py --todas` gera os 50 arquivos em `docs/formularios/` (não é necessário: a página gera na hora).
