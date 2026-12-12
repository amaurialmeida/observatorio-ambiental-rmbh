# Gestão de Riscos

Seção do menu com três visões, organizada a partir da leitura do portal da Defesa Civil de Betim (https://defesa-civil.betim.digital):
o estado de cada fonte sempre à vista, o 199 em destaque, orientações por tipo de risco.

| Visão | O que faz |
| --- | --- |
| Situação agora | Escolha o município e veja avisos do INMET, chuva, dengue, qualidade do ar e focos de calor, com o estado de cada fonte ("ao vivo", "cópia da última leitura boa", "indisponível"). "Indisponível" é falha de consulta, não ausência de risco. |
| Registro de riscos | Cadastro e acompanhamento de avaliações (probabilidade × impacto, 1–25), matriz 5×5, mapa, edição de situação e data de revisão, CSV para guardar e retomar. |
| Prepare-se & Contatos | 199/193/192/190, alerta no celular (cell broadcast e SMS 40199), aviso de golpe, como pedir ajuda ao 199, orientações por tipo de risco. |

## Privacidade (importante)
- Os registros ficam **só na sessão do navegador** de quem os criou. Nada vai para o servidor nem para o GitHub público.
- E-mail, CPF e telefone são **recusados** no cadastro e também ao importar um CSV. Endereço exato gera um aviso.
- Para guardar entre sessões, baixe o CSV; para continuar, importe-o. A pontuação é **recalculada** na importação.
- O CSV protege contra injeção de fórmula (células que começam com `=`, `+`, `-` ou `@`).

## O que a aba não é
Não recebe chamados, não emite alertas e não substitui INMET, Cemaden e Defesa Civil (199). As faixas da matriz (1–4 baixo, 5–9 moderado, 10–16 alto, 17–25 muito alto) são uma triagem interna, não metodologia oficial. Os limiares automáticos continuam "em validação".

## Arquivos
`ormbh/gestao_riscos.py` (regras, sem Streamlit), `ormbh/paginas/gestao_riscos.py` (telas), `tests/test_gestao_riscos.py`.
Como qualquer visão, cada bloco pode ser oculto ou restringido em Configurações → Administração.
