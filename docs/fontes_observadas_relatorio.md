# Fontes observadas · sonda de 14/12/2026 05:40 UTC

## ANA · telemetria

Lista de estações: HTTP 200, 4027694 caracteres.
```
<?xml version="1.0" encoding="utf-8"?>
<DataSet xmlns="http://MRCS/">
  <xs:schema id="Estacoes" xmlns="" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:msdata="urn:schemas-microsoft-com:xml-msdata">
    <xs:element name="Estacoes" msdata:IsDataSet="true" msdata:UseCurrentLocale="true">
      <xs:complexType>
        <xs:choice minOccurs="0" maxOccurs="unbounded">
          <xs:element name="Table">
            <xs:complexType>
              <xs:sequence>
                <xs:element name="NomeEstacao" type="xs:string" minOccurs="0" />
                <xs:element name="CodEstacao" type="xs:string" minOccurs="0" />
                <xs:element name="Bacia" type="xs:string" minOccu
```
Linhas lidas: 5529. Campos da 1ª linha: ['element']
Estações dentro da região (bbox): **47**. Operadoras vistas: ['00082 - SGB-CPRM - Serviço Geológico do Brasil', '00101 - IGAM-MG - Instituto Mineiro de Gestão das Águas', '00205 - FERTILIGAS - Fertiligas Industria e Comércio Ltda.', '00340 - ANGLO GOLD - ANGLO GOLD', '00596 - OPM - OPM Empreendimentos S.A', '00614 - RETIRO BAIXO - Retiro Baixo Energética S.A', '00655 - SÃO GONÇALO - São Gonçalo Energia Ltda.', '00694 - ITAUNENSE - COMPANHIA ITAUNENSE ENERGIA E PARTICIPAÇÕES', '00748 - MACAÚBAS - Macaúbas Energia Renovável Ltda', '00749 - MF PROJETOS - MF Projetos em Energia Ltda', '00954 - DUALBASE - Dualbase Tecnologia Eletronica Ltda', '01061 - CEMIG LESTE - CEMIG  Geração Leste S.A.', '01123 - SZO - SZO Empreendimentos Ltda.', '01175 - GÊNESIS - Gênesis Energia S.A', '01179 - PACÍFICO - Pacífico Mascarenhas Energética Ltda.']
Amostra: 01943010 CAETÉ (None, Caeté); 01943146 CGH MARZAGÃO BARRAMENTO (None, Sabará); 02043063 UHE PETI SÃO GONÇALO DO RIO ACIMA (None, Barão de Cocais); 40260000 CGH DOUTOR AUGUSTO GONÇALVES BARRAMENTO (RIO SÃO JOÃO, Itaúna); 40710001 BELO VALE (RIO PARAOPEBA, Belo Vale); 40712000 CGH CAQUENDE JUSANTE (RIO MACAÚBAS / RB MACAÚBAS / PEDRA, Bonfim)
- Estação 01943010, data no formato `%d/%m/%Y`: HTTP 200, 0 linhas. 1ª linha: <?xml version="1.0" encoding="utf-8"?>
<DataTable xmlns="http://MRCS/">
  <xs:schema id="NewDataSet" xmlns="" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:msdata="urn:schemas-microsoft-com:xml-
- Estação 01943010, data no formato `%Y-%m-%d`: HTTP 200, 0 linhas. 1ª linha: <?xml version="1.0" encoding="utf-8"?>
<DataTable xmlns="http://MRCS/">
  <xs:schema id="NewDataSet" xmlns="" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:msdata="urn:schemas-microsoft-com:xml-
  - Leitura interpretada: {'ultima': None, 'nivel': None, 'vazao': None, 'chuva_24h': None, 'n': 0}
- Estação 01943146, data no formato `%d/%m/%Y`: HTTP 200, 0 linhas. 1ª linha: <?xml version="1.0" encoding="utf-8"?>
<DataTable xmlns="http://MRCS/">
  <xs:schema id="NewDataSet" xmlns="" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:msdata="urn:schemas-microsoft-com:xml-
- Estação 01943146, data no formato `%Y-%m-%d`: HTTP 200, 0 linhas. 1ª linha: <?xml version="1.0" encoding="utf-8"?>
<DataTable xmlns="http://MRCS/">
  <xs:schema id="NewDataSet" xmlns="" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:msdata="urn:schemas-microsoft-com:xml-
  - Leitura interpretada: {'ultima': None, 'nivel': None, 'vazao': None, 'chuva_24h': None, 'n': 0}
- Estação 02043063, data no formato `%d/%m/%Y`: HTTP 200, 0 linhas. 1ª linha: <?xml version="1.0" encoding="utf-8"?>
<DataTable xmlns="http://MRCS/">
  <xs:schema id="NewDataSet" xmlns="" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:msdata="urn:schemas-microsoft-com:xml-
- Estação 02043063, data no formato `%Y-%m-%d`: HTTP 200, 0 linhas. 1ª linha: <?xml version="1.0" encoding="utf-8"?>
<DataTable xmlns="http://MRCS/">
  <xs:schema id="NewDataSet" xmlns="" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:msdata="urn:schemas-microsoft-com:xml-
  - Leitura interpretada: {'ultima': None, 'nivel': None, 'vazao': None, 'chuva_24h': None, 'n': 0}

## Cemaden (cópia publicada pelo SGB)

HTTP 200.
```
{"displayFieldName":"codestacao","fieldAliases":{"OBJECTID":"OBJECTID","codestacao":"codestacao","latitude":"latitude","longitude":"longitude","cidade":"cidade","nome":"nome","tipo":"tipo","uf":"uf","chuva":"chuva","dataHora":"dataHora"},"fields":[{"name":"OBJECTID","type":"esriFieldTypeOID","alias":"OBJECTID"},{"name":"codestacao","type":"esriFieldTypeString","alias":"codestacao","length":30},{"name":"latitude","type":"esriFieldTypeDouble","alias":"latitude"},{"name":"longitude","type":"esriFieldTypeDouble","alias":"longitude"},{"name":"cidade","type":"esriFieldTypeString","alias":"cidade","length":30},{"name":"nome","type":"esriFieldTypeString","alias":"nome","length":30},{"name":"tipo","type":"esriFieldTypeString","alias":"tipo","length":30},{"name":"uf","type":"esriFieldTypeString","alias":"uf","length":30},{"name":"chuva","type":"esriFieldTypeDouble","alias":"chuva"},{"name":"dataHo
```
Estações dentro da região: **0**. Situações: {}
Amostra de horas informadas: 

## MapBiomas Alerta

Segredos `MAPBIOMAS_ALERTA_EMAIL` e `MAPBIOMAS_ALERTA_SENHA` não configurados: login não testado.
Para testar: crie uma conta em https://plataforma.alerta.mapbiomas.org, guarde os dois valores nos Secrets do GitHub (Actions) e rode de novo.

## MapBiomas Fogo (página do método e produtos)

HTTP 404. Links ligados a fogo ou a arquivos de dados (3):
- https://brasil.mapbiomas.org/en/metodo-mapbiomas-fogo/
- https://brasil.mapbiomas.org/iniciativas-e-produtos/fogo/
- https://plataforma.monitorfogo.mapbiomas.org/
