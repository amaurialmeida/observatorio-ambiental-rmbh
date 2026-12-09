# Conferência das fichas com o IBGE · 09/12/2026

Compara os campos que o IBGE publica por município. Variáveis e categorias foram escolhidas pelo nome nos metadados oficiais; o que não casou de forma única aparece como **não conferido**, com o motivo.

| Campo | Tabela | Comparados | Divergentes | Situação |
|---|---|---|---|---|
| Área (km²) | 4714 | 50 | 1 | conferir as cidades abaixo |
| Densidade (hab/km²) | 4714 | 50 | 0 | ok |
| Taxa de alfabetização 15+ (%) | 10091 | 50 | 0 | ok |
| Idade mediana (anos) | 9515 | 50 | 0 | ok |
| 25+ com superior completo (%) | 10199 | 50 | 0 | ok |
| Domicílios com esgoto por rede geral/pluvial (%) | 10105 | 0 | 0 | não conferido: categoria do numerador ambígua ou ausente: ['Rede geral, rede pluvial ou fossa ligada à rede', 'Rede geral ou pluvial'] |
| Domicílios com água da rede geral (%) | 10103 | 50 | 2 | conferir as cidades abaixo |
| PIB per capita (R$) | 5938 | 0 | 0 | não conferido: nenhuma variável com ['per capita'] |

### Área (km²)
Fonte: tabela 4714, variável “Área da unidade territorial”, período 2022.

| Município | Ficha | IBGE | Diferença |
|---|---|---|---|
| Vespasiano | 70 | 71.0 | -1.0 |

### Densidade (hab/km²)
Fonte: tabela 4714, variável “Densidade demográfica”, período 2022.

### Taxa de alfabetização 15+ (%)
Fonte: tabela 10091, variável “Taxa de alfabetização das pessoas de 15 anos ou mais de idade”, período 2022.

### Idade mediana (anos)
Fonte: tabela 9515, variável “Idade mediana”, período 2022.

### 25+ com superior completo (%)
Fonte: tabela 10199, variável “Pessoas de 25 anos ou mais de idade”, período 2022 · numerador: “Superior completo”.

### Domicílios com esgoto por rede geral/pluvial (%)
Fonte: tabela 10105, variável “Domicílios particulares permanentes ocupados”, período 2022.

### Domicílios com água da rede geral (%)
Fonte: tabela 10103, variável “Domicílios particulares permanentes ocupados”, período 2022 · numerador: “Rede geral de distribuição”.

| Município | Ficha | IBGE | Diferença |
|---|---|---|---|
| Jaboticatubas | 62.1 | 60.4 | +1.7 |
| Bom Jesus do Amparo | 52.7 | 54.3 | -1.6 |

## Não conferíveis aqui (confira na fonte original)

| Campo | Fonte |
|---|---|
| Rendimento domiciliar per capita | Censo 2022 (tabelas de rendimento domiciliar per capita, SIDRA): não há tabela municipal com essa definição na lista |
| Religião | Censo 2022, tabelas de religião (SIDRA): só há cruzamentos por subgrupos; conferir a % no Censo/Almanaque |
| Pessoas indígenas e quilombolas | Censo 2022, resultados do universo (SIDRA): sem tabela municipal localizada |
| Emprego formal | RAIS/Novo Caged (MTE), fora do SIDRA |
| IDHM 2010 | Atlas do Desenvolvimento Humano (PNUD/IPEA/FJP) |
| Cobertura e perda de floresta | MapBiomas Coleção, fora do SIDRA |
| Desastres reconhecidos | S2iD (Defesa Civil Nacional) |
| CFEM | ANM, dados abertos da CFEM |
