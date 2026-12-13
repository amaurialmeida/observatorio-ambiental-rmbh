"""Pontos de referência de Belo Horizonte e da região, para escolher origem e destino sem digitar endereço.

As coordenadas são APROXIMADAS (conferidas só por leitura de mapa, erro esperado de algumas centenas de metros;
nas sedes municipais, de alguns quilômetros). Servem para testar rotas e para trajetos de referência, não como
cadastro oficial. Quem usar em decisão deve conferir o ponto no mapa. Só lugares públicos: nenhum endereço residencial.
"""

# (cidade, nome, latitude, longitude, grupo)
PONTOS = [
    # Belo Horizonte · centro e praças
    ("Belo Horizonte", "Praça Sete de Setembro", -19.9191, -43.9386, "Centro e praças"),
    ("Belo Horizonte", "Praça da Liberdade", -19.9317, -43.9381, "Centro e praças"),
    ("Belo Horizonte", "Praça da Savassi", -19.9387, -43.9348, "Centro e praças"),
    ("Belo Horizonte", "Praça da Estação", -19.9166, -43.9399, "Centro e praças"),
    ("Belo Horizonte", "Mercado Central", -19.9208, -43.9419, "Centro e praças"),
    ("Belo Horizonte", "Parque Municipal", -19.9219, -43.9360, "Centro e praças"),
    ("Belo Horizonte", "Cidade Administrativa (Serra Verde)", -19.7766, -43.9244, "Centro e praças"),
    # Belo Horizonte · saúde
    ("Belo Horizonte", "Hospital das Clínicas da UFMG", -19.9230, -43.9310, "Saúde"),
    ("Belo Horizonte", "Hospital Odilon Behrens", -19.9006, -43.9288, "Saúde"),
    ("Belo Horizonte", "Hospital João XXIII", -19.9262, -43.9230, "Saúde"),
    # Belo Horizonte · Pampulha, esporte e lazer
    ("Belo Horizonte", "Estádio Mineirão", -19.8659, -43.9710, "Esporte e lazer"),
    ("Belo Horizonte", "Mineirinho", -19.8608, -43.9678, "Esporte e lazer"),
    ("Belo Horizonte", "Igrejinha da Pampulha", -19.8515, -43.9797, "Esporte e lazer"),
    ("Belo Horizonte", "Lagoa da Pampulha (orla)", -19.8530, -43.9690, "Esporte e lazer"),
    ("Belo Horizonte", "Estádio Independência", -19.9086, -43.9167, "Esporte e lazer"),
    # Belo Horizonte · educação
    ("Belo Horizonte", "UFMG (Campus Pampulha)", -19.8700, -43.9640, "Educação"),
    ("Belo Horizonte", "PUC Minas (Coração Eucarístico)", -19.9230, -43.9930, "Educação"),
    # Transporte
    ("Belo Horizonte", "Rodoviária de BH", -19.9155, -43.9465, "Transporte"),
    ("Belo Horizonte", "Aeroporto da Pampulha", -19.8512, -43.9505, "Transporte"),
    ("Confins", "Aeroporto Internacional de Confins", -19.6244, -43.9719, "Transporte"),
    # Sedes municipais (centro da cidade, aproximado)
    ("Contagem", "Centro de Contagem", -19.9319, -44.0539, "Sedes municipais"),
    ("Betim", "Centro de Betim", -19.9668, -44.2008, "Sedes municipais"),
    ("Ribeirão das Neves", "Centro de Ribeirão das Neves", -19.7669, -44.0867, "Sedes municipais"),
    ("Santa Luzia", "Centro de Santa Luzia", -19.7697, -43.8514, "Sedes municipais"),
    ("Sabará", "Centro de Sabará", -19.8833, -43.8058, "Sedes municipais"),
    ("Nova Lima", "Centro de Nova Lima", -19.9855, -43.8466, "Sedes municipais"),
    ("Ibirité", "Centro de Ibirité", -20.0219, -44.0583, "Sedes municipais"),
    ("Sarzedo", "Centro de Sarzedo", -20.0366, -44.1458, "Sedes municipais"),
    ("Vespasiano", "Centro de Vespasiano", -19.6925, -43.9230, "Sedes municipais"),
    ("Lagoa Santa", "Centro de Lagoa Santa", -19.6361, -43.8964, "Sedes municipais"),
    ("Pedro Leopoldo", "Centro de Pedro Leopoldo", -19.6258, -44.0422, "Sedes municipais"),
    ("Esmeraldas", "Centro de Esmeraldas", -19.7625, -44.3139, "Sedes municipais"),
    ("Brumadinho", "Centro de Brumadinho", -20.1433, -44.1994, "Sedes municipais"),
    ("Mário Campos", "Centro de Mário Campos", -20.0614, -44.1861, "Sedes municipais"),
    ("São Joaquim de Bicas", "Centro de São Joaquim de Bicas", -20.0494, -44.2756, "Sedes municipais"),
    ("Igarapé", "Centro de Igarapé", -20.0700, -44.3022, "Sedes municipais"),
    ("Juatuba", "Centro de Juatuba", -19.9444, -44.3400, "Sedes municipais"),
    ("Mateus Leme", "Centro de Mateus Leme", -19.9833, -44.4267, "Sedes municipais"),
    ("Caeté", "Centro de Caeté", -19.9000, -43.6700, "Sedes municipais"),
    ("Raposos", "Centro de Raposos", -19.9647, -43.8025, "Sedes municipais"),
    ("Rio Acima", "Centro de Rio Acima", -20.0872, -43.7881, "Sedes municipais"),
    ("Confins", "Centro de Confins", -19.6322, -43.9908, "Sedes municipais"),
    ("Matozinhos", "Centro de Matozinhos", -19.5547, -44.0825, "Sedes municipais"),
    ("Capim Branco", "Centro de Capim Branco", -19.5461, -44.1272, "Sedes municipais"),
]

GRUPOS = ["Centro e praças", "Saúde", "Esporte e lazer", "Educação", "Transporte", "Sedes municipais"]


def rotulo(p):
    return f"{p[0]} · {p[1]}"


def lista():
    """Pontos ordenados por grupo (na ordem de GRUPOS) e depois pelo nome."""
    return sorted(PONTOS, key=lambda p: (GRUPOS.index(p[4]), p[0] != "Belo Horizonte", p[0], p[1]))
