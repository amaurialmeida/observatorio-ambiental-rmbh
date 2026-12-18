# Áreas de risco · relatório de 18/12/2026 02:41 UTC

| Fonte | Situação | Detalhes |
|---|---|---|
| Setorização de risco geológico (SGB/CPRM, camada nacional), municípios do painel | ok | 620 áreas gravadas, 261 KB, 0 sem classe reconhecida |
| Setorização de risco geológico de Contagem (SGB/CPRM) | ok | 28 áreas gravadas, 12 KB, 0 sem classe reconhecida |
| Áreas de risco de inundação de Belo Horizonte (PBH) | FALHOU (arquivo anterior mantido) | ConnectionError: ('Connection aborted.', BadStatusLine('HTTP/1.0 5033 Service Unavailable\r\n')) |
| Áreas de risco de escorregamento de Belo Horizonte (PBH) | FALHOU (arquivo anterior mantido) | ConnectionError: ('Connection aborted.', BadStatusLine('HTTP/1.0 5033 Service Unavailable\r\n')) |

Classes encontradas em **Setorização de risco geológico (SGB/CPRM, camada nacional), municípios do painel**: {'Alto': 464, 'Muito alto': 156}
Colunas da fonte: ['cobrade_01', 'cobrade_02', 'cobrade_03', 'cobrade_04', 'cobrade_05', 'data_setor', 'descricao', 'grau_risco', 'grau_vulne', 'local', 'municipio', 'num_domi', 'num_edif', 'num_pess', 'num_setor', 'objectid', 'obs_ocup', 'orgao_exec', 'st_area(shape)', 'st_length(shape)', 'sug_interv', 'tipolo_e1', 'tipolo_e2', 'tipolo_e3', 'tipolo_e4', 'tipolo_e5', 'tipolo_g1', 'tipolo_g2', 'tipolo_g3', 'tipolo_g4', 'tipolo_g5', 'uf']
Municípios do painel com áreas nesta fonte: 18 de 50: Belo Vale, Betim, Brumadinho, Caeté, Contagem, Esmeraldas, Ibirité, Igarapé, Itaguara, Nova Lima, Pará de Minas, Raposos, Ribeirão das Neves, Rio Acima, Sabará, Santa Luzia, Sete Lagoas, Vespasiano
Classes encontradas em **Setorização de risco geológico de Contagem (SGB/CPRM)**: {'Muito Alto': 16, 'Alto': 12}
Colunas da fonte: ['SHAPE__Area', 'SHAPE__Length', 'data_setor', 'descricao', 'fid', 'grau_risco', 'grau_vulne', 'local', 'munic', 'num_morad', 'num_pess', 'num_setor', 'obs_ocup', 'orgao_exec', 'projeto', 'situacao', 'sug_interv', 'tipologia', 'uf', 'utme', 'utmn', 'zona']
