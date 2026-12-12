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

## Exposição de trajeto e focos agrupados (DBSCAN)

Conceito de "risco de trajeto" (origem → destino) adaptado à Defesa Civil, com identidade própria.

**Exposição de trajeto.** Origem e destino (busca de lugar pelo OpenStreetMap, ou coordenadas `lat, lon`) → rotas e alternativas do OSRM (carro, a pé ou bicicleta) →
o painel percorre cada rota a cada ~100 m e dá um peso de 0 a 1 a cada trecho:
- **clima do município:** aviso do INMET (grau 1/2/3 = 0,33/0,67/1; aviso que ainda não começou vale metade) e chuva prevista até amanhã (nível 0–3 ÷ 3); vale o maior;
- **áreas sujeitas a alagamento ou deslizamento (opcional):** GeoJSON que você envia. O painel **não traz** esse mapa. Uma área sozinha pesa 0,4 (ou 0,6/0,8 se a feição tiver `nivel` 2/3) e sobe até 1 quando há chuva ou aviso no município;
- **agrupamentos de focos de calor (opcional):** peso 0,6 a até 1 km do agrupamento.

Índice = média dos pesos × 100. A rota de **menor exposição estimada** é destacada, com a diferença de tempo para a mais exposta.
Sem a camada de áreas, as alternativas ficam parecidas, porque só o clima dos municípios entra na conta.
É uma **estimativa de exposição geográfica, não garantia de segurança**: não sabe de bloqueios, obras ou alagamentos em curso. Pesos provisórios, em validação com a Defesa Civil.

**Focos agrupados.** Focos da NASA FIRMS (48 h) agrupados com DBSCAN (distância e mínimo ajustáveis), com casco de cada grupo, municípios atingidos e o perfil de cobertura do município (fichas, em verificação). Detecções por satélite, não incêndios confirmados.

**Privacidade e serviços externos.** Os textos de origem e destino vão ao OpenStreetMap (Nominatim e OSRM/FOSSGIS), serviços públicos de uso justo; nada é guardado no painel. Os arquivos de áreas ficam só na sessão.
Arquivos: `ormbh/geo_risco.py`, `ormbh/rotas.py`, `ormbh/paginas/gestao_geo.py`, `tests/test_gestao_geo.py`.
