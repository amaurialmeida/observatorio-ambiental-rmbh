# Fontes observadas · sonda de 16/12/2026 11:55 UTC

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
Linhas lidas: 5528. Campos da 1ª linha: ['altitude', 'bacia', 'codestacao', 'codrio', 'latitude', 'longitude', 'municipio-uf', 'nomeestacao', 'nomerio', 'operadora', 'origem', 'responsavel', 'statusestacao', 'subbacia']
Estações dentro da região (bbox): **47**. Operadoras vistas: ['00082 - SGB-CPRM - Serviço Geológico do Brasil', '00101 - IGAM-MG - Instituto Mineiro de Gestão das Águas', '00205 - FERTILIGAS - Fertiligas Industria e Comércio Ltda.', '00340 - ANGLO GOLD - ANGLO GOLD', '00596 - OPM - OPM Empreendimentos S.A', '00614 - RETIRO BAIXO - Retiro Baixo Energética S.A', '00655 - SÃO GONÇALO - São Gonçalo Energia Ltda.', '00694 - ITAUNENSE - COMPANHIA ITAUNENSE ENERGIA E PARTICIPAÇÕES', '00748 - MACAÚBAS - Macaúbas Energia Renovável Ltda', '00749 - MF PROJETOS - MF Projetos em Energia Ltda', '00954 - DUALBASE - Dualbase Tecnologia Eletronica Ltda', '01061 - CEMIG LESTE - CEMIG  Geração Leste S.A.', '01123 - SZO - SZO Empreendimentos Ltda.', '01175 - GÊNESIS - Gênesis Energia S.A', '01179 - PACÍFICO - Pacífico Mascarenhas Energética Ltda.']
Amostra: 01943010 CAETÉ (None, Caeté); 01943146 CGH MARZAGÃO BARRAMENTO (None, Sabará); 02043063 UHE PETI SÃO GONÇALO DO RIO ACIMA (None, Barão de Cocais); 40260000 CGH DOUTOR AUGUSTO GONÇALVES BARRAMENTO (RIO SÃO JOÃO, Itaúna); 40710001 BELO VALE (RIO PARAOPEBA, Belo Vale); 40712000 CGH CAQUENDE JUSANTE (RIO MACAÚBAS / RB MACAÚBAS / PEDRA, Bonfim)
- Estação 40710001 BELO VALE (00101 - IGAM-MG - Instituto Mineiro de Gestão das Águas): HTTP 200, 323 linhas. 1ª linha: {'codestacao': '40710001', 'datahora': '2026-12-16 08:30:00', 'vazao': '49.08', 'nivel': '121.00', 'chuva': '0.00'}
  - Leitura interpretada: {'ultima': datetime.datetime(2026, 12, 16, 8, 30, tzinfo=datetime.timezone(datetime.timedelta(days=-1, seconds=75600))), 'nivel': 121.0, 'nivel_em': datetime.datetime(2026, 12, 16, 8, 30, tzinfo=datetime.timezone(datetime.timedelta(days=-1, seconds=75600))), 'vazao': 49.08, 'chuva_24h': 0.0, 'n': 227}
- Estação 40740000 ALBERTO FLORES (00082 - SGB-CPRM - Serviço Geológico do Brasil): HTTP 200, 321 linhas. 1ª linha: {'codestacao': '40740000', 'datahora': '2026-12-16 08:00:00', 'vazao': '99.98', 'nivel': '287.00', 'chuva': '0.00'}
  - Leitura interpretada: {'ultima': datetime.datetime(2026, 12, 16, 8, 0, tzinfo=datetime.timezone(datetime.timedelta(days=-1, seconds=75600))), 'nivel': 287.0, 'nivel_em': datetime.datetime(2026, 12, 16, 8, 0, tzinfo=datetime.timezone(datetime.timedelta(days=-1, seconds=75600))), 'vazao': 99.98, 'chuva_24h': 0.0, 'n': 225}
Estações testadas: 14. Com leituras nos últimos 3 dias: **13**.

## Cemaden (cópia publicada pelo SGB)

- total de estações (where 1=1): HTTP 200
  - contagem: 242
- com uf='MG': HTTP 200
  - contagem: 0
- 3 estações de exemplo: HTTP 200
  - campos: OBJECTID(OID), codestacao(String), latitude(Double), longitude(Double), cidade(String), nome(String), tipo(String), uf(String), chuva(Double), dataHora(String)
  - exemplo: {'OBJECTID': 1, 'codestacao': '270430217A', 'latitude': -9.6214, 'longitude': -35.748, 'cidade': 'MACEIÓ', 'nome': 'Chã da Jaqueira', 'tipo': 'Pluviométrica', 'uf': 'AL', 'chuva': 1, 'dataHora': '2019-09-17 10:00:00.0'} geometria: {'x': -35.747999999999934, 'y': -9.621399999999937}
  - exemplo: {'OBJECTID': 2, 'codestacao': '270430217A', 'latitude': -9.6214, 'longitude': -35.748, 'cidade': 'MACEIÓ', 'nome': 'Chã da Jaqueira', 'tipo': 'Pluviométrica', 'uf': 'AL', 'chuva': 1.2, 'dataHora': '2019-09-17 10:10:00.0'} geometria: {'x': -35.747999999999934, 'y': -9.621399999999937}
  - exemplo: {'OBJECTID': 3, 'codestacao': '270430217A', 'latitude': -9.6214, 'longitude': -35.748, 'cidade': 'MACEIÓ', 'nome': 'Chã da Jaqueira', 'tipo': 'Pluviométrica', 'uf': 'AL', 'chuva': 0.2, 'dataHora': '2019-09-17 10:20:00.0'} geometria: {'x': -35.747999999999934, 'y': -9.621399999999937}
- valores distintos de uf: HTTP 200
  - ufs: AL
Leitura pelo painel: estações dentro da região: **0**. Situações: {}
Amostra de horas informadas: 

## MapBiomas Alerta

Segredos `MAPBIOMAS_ALERTA_EMAIL` e `MAPBIOMAS_ALERTA_SENHA` não configurados: login não testado.
Para testar: crie uma conta em https://plataforma.alerta.mapbiomas.org, guarde os dois valores nos Secrets do GitHub (Actions) e rode de novo.

## MapBiomas Fogo (página do método e produtos)

HTTP 404. Links ligados a fogo ou a arquivos de dados (3):
- https://brasil.mapbiomas.org/en/metodo-mapbiomas-fogo/
- https://brasil.mapbiomas.org/iniciativas-e-produtos/fogo/
- https://plataforma.monitorfogo.mapbiomas.org/
