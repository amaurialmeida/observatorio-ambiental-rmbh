# Conferência com fontes originais · 14/12/2026

Compara as fichas com o Censo 2022 (quilombolas e indígenas) e com o Atlas Digital de Desastres. O que não casou de forma única aparece como **não conferido**, com o motivo. Nenhuma ficha foi alterada.

| Campo | Fonte | Comparados | Divergentes | Situação |
|---|---|---|---|---|
| Pessoas quilombolas (% da população) | 10089 | 17 | 0 | ok |
| Pessoas indígenas (% da população) | 9605 | 30 | 2 | conferir as cidades abaixo |
| Desastres reconhecidos (nº de registros no Atlas Digital) | Atlas Digital de Desastres | 50 | 31 | conferir as cidades abaixo |

### Pessoas quilombolas (% da população)
Fonte: “População residente, total e quilombola, por sexo e grupos de idade, segundo loc”, variável “Pessoas quilombolas”, período 2022 (mediana da diferença 0.02 ponto).
Alternativas testadas (mediana da diferença): 10089: População residente, total e quilombola, por sexo e grupos d 0.02; 9578: População residente, total e quilombola, por localização do  0.02; 9808: Índice de envelhecimento, idade mediana e razão de sexo, tot 0.03.

### Pessoas indígenas (% da população)
Fonte: “População residente, por cor ou raça, nos Censos Demográficos”, classificação “Cor ou raça”, categoria “Indígena”, período 2022 (mediana da diferença 0.03 ponto).
Alternativas testadas (mediana da diferença): 9605: População residente, por cor ou raça, nos Censos Demográfico 0.03.

| Município | Ficha | Fonte | Diferença |
|---|---|---|---|
| Prudente de Morais | 0.5 | 0.10 | +0.40 |
| São Joaquim de Bicas | 1 | 0.74 | +0.26 |

### Desastres reconhecidos (nº de registros no Atlas Digital)
Fonte: contagem de linhas do arquivo por município, janela “últimos 10 anos” até 2026 (mediana da diferença 1); 76190 linhas lidas.
Alternativas testadas (mediana da diferença): últimos 10 anos 1.00; últimos 5 anos 1.00; últimos 15 anos 2.00; últimos 20 anos 3.00; últimos 30 anos 4.00; tudo (desde 1991) 4.50.

| Município | Ficha | Fonte | Diferença |
|---|---|---|---|
| Pará de Minas | 3 | 29.00 | -26.00 |
| Belo Horizonte | 3 | 18.00 | -15.00 |
| Sete Lagoas | 2 | 16.00 | -14.00 |
| Contagem | 3 | 12.00 | -9.00 |
| Raposos | 4 | 8.00 | -4.00 |
| Itaúna | 1 | 5.00 | -4.00 |
| Betim | 2 | 5.00 | -3.00 |
| Jaboticatubas | 4 | 7.00 | -3.00 |
| Barão de Cocais | 2 | 5.00 | -3.00 |
| Inhaúma | 0 | 3.00 | -3.00 |
| Brumadinho | 3 | 5.00 | -2.00 |
| Caeté | 3 | 5.00 | -2.00 |
| Itaguara | 2 | 4.00 | -2.00 |
| Mateus Leme | 3 | 5.00 | -2.00 |
| Matozinhos | 1 | 3.00 | -2.00 |
| Pedro Leopoldo | 2 | 4.00 | -2.00 |
| Rio Acima | 2 | 4.00 | -2.00 |
| Santa Luzia | 4 | 6.00 | -2.00 |
| Fortuna de Minas | 0 | 2.00 | -2.00 |
| Bom Jesus do Amparo | 0 | 2.00 | -2.00 |
| Esmeraldas | 2 | 3.00 | -1.00 |
| Lagoa Santa | 1 | 2.00 | -1.00 |
| Nova Lima | 2 | 3.00 | -1.00 |
| Nova União | 3 | 4.00 | -1.00 |
| Ribeirão das Neves | 4 | 3.00 | +1.00 |
| Sabará | 3 | 4.00 | -1.00 |
| Sarzedo | 2 | 3.00 | -1.00 |
| Taquaraçu de Minas | 3 | 4.00 | -1.00 |
| Itabirito | 3 | 4.00 | -1.00 |
| Moeda | 2 | 3.00 | -1.00 |
| São José da Varginha | 1 | 2.00 | -1.00 |

## Atlas Digital · diagnóstico do arquivo

Linhas lidas: 76190 · separador “;” · codificação latin-1

Colunas do arquivo: `Protocolo_S2iD`, `Nome_Municipio`, `Sigla_UF`, `regiao`, `Data_Registro`, `Data_Evento`, `Cod_Cobrade`, `tipologia`, `descricao_tipologia`, `grupo_de_desastre`, `Cod_IBGE_Mun`, `Setores Censitários`, `Status`, `DH_Descricao`, `DH_MORTOS`, `DH_FERIDOS`, `DH_ENFERMOS`, `DH_DESABRIGADOS`, `DH_DESALOJADOS`, `DH_DESAPARECIDOS`, `DH_AFETADOS_SECA_ESTIAGEM`, `DH_total_danos_humanos_diretos`, `DH_OUTROS AFETADOS`, `DM_Descricao`, `DM_Uni Habita Danificadas`, `DM_Uni Habita Destruidas`, `DM_Uni Habita Valor`, `DM_Inst Saúde Danificadas`, `DM_Inst Saúde Destruidas`, `DM_Inst Saúde Valor`, `DM_Inst Ensino Danificadas`, `DM_Inst Ensino Destruidas`, `DM_Inst Ensino Valor`, `DM_Inst Serviços Danificadas`, `DM_Inst Serviços Destruidas`, `DM_Inst Serviços Valor`, `DM_Inst Comuni Danificadas`, `DM_Inst Comuni Destruidas`, `DM_Inst Comuni Valor`, `DM_Obras de Infra Danificadas`, `DM_Obras de Infra Destruidas`, `DM_Obras de Infra Valor`, `DM_total_danos_materiais`, `DA_Descricao`, `DA_Polui/cont da água`, `DA_Polui/cont do ar`, `DA_Polui/cont do solo`, `DA_Dimi/exauri hídrico`, `DA_Incêndi parques/APA's/APP's`, `PEPL_Descricao`, `PEPL_Assis_méd e emergên(R$)`, `PEPL_Abast de água pot(R$)`, `PEPL_sist de esgotos sanit(R$)`, `PEPL_Sis limp e rec lixo (R$)`, `PEPL_Sis cont pragas (R$)`, `PEPL_distrib energia (R$)`, `PEPL_Telecomunicações (R$)`, `PEPL_Tran loc/reg/l_curso (R$)`, `PEPL_Distrib combustíveis(R$)`, `PEPL_Segurança pública (R$)`, `PEPL_Ensino (R$)`, `PEPL_total_publico`, `PEPR_Descricao`, `PEPR_Agricultura (R$)`, `PEPR_Pecuária (R$)`, `PEPR_Indústria (R$)`, `PEPR_Comércio (R$)`, `PEPR_Serviços (R$)`, `PEPR_total_privado`, `PE_PLePR`

Colunas usadas: municipio → `Nome_Municipio`, uf → `Sigla_UF`, data → `Data_Registro`, codigo → `Cod_IBGE_Mun`

Primeiras linhas (colunas usadas):

```
{'Nome_Municipio': 'Salto Veloso', 'Sigla_UF': 'SC', 'Data_Registro': '07/01/1991', 'Cod_IBGE_Mun': '4215406'}
{'Nome_Municipio': 'Nova Palma', 'Sigla_UF': 'RS', 'Data_Registro': '12/01/1991', 'Cod_IBGE_Mun': '4313102'}
{'Nome_Municipio': 'Caseiros', 'Sigla_UF': 'RS', 'Data_Registro': '15/01/1991', 'Cod_IBGE_Mun': '4304952'}
```
