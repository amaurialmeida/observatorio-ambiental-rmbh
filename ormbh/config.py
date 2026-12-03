"""Constantes do projeto: municípios, URLs oficiais e parâmetros do mapa hexagonal."""
import math

VERSAO = "4.1"

IBGE_SIDRA = "https://apisidra.ibge.gov.br/values"
IBGE_MALHAS = "https://servicodados.ibge.gov.br/api/v3/malhas"

# ------------------------------------------------------------

MUNICIPIOS = {
    "3105000": "Baldim",
    "3106200": "Belo Horizonte",
    "3106705": "Betim",
    "3109006": "Brumadinho",
    "3110004": "Caeté",
    "3112505": "Capim Branco",
    "3117876": "Confins",
    "3118601": "Contagem",
    "3124104": "Esmeraldas",
    "3126000": "Florestal",
    "3129806": "Ibirité",
    "3130101": "Igarapé",
    "3132206": "Itaguara",
    "3133709": "Itatiaiuçu",
    "3134608": "Jaboticatubas",
    "3136652": "Juatuba",
    "3137601": "Lagoa Santa",
    "3140158": "Mário Campos",
    "3140703": "Mateus Leme",
    "3141107": "Matozinhos",
    "3144805": "Nova Lima",
    "3136603": "Nova União",
    "3149309": "Pedro Leopoldo",
    "3153905": "Raposos",
    "3154606": "Ribeirão das Neves",
    "3154804": "Rio Acima",
    "3155306": "Rio Manso",
    "3156700": "Sabará",
    "3157807": "Santa Luzia",
    "3162922": "São Joaquim de Bicas",
    "3162955": "São José da Lapa",
    "3165537": "Sarzedo",
    "3168309": "Taquaraçu de Minas",
    "3171204": "Vespasiano",
}


HEX_LARGURA_KM = 10.0                       # distância entre faces opostas
HEX_RAIO_KM = HEX_LARGURA_KM / math.sqrt(3)  # raio (centro → vértice)
ORIGEM_LAT, ORIGEM_LON = -19.85, -44.02

# Coordenadas axiais (q, r) da célula de cada município (grade de pontas para cima).
HEX_CELULAS = {
    "Baldim": (-3, 7),
    "Belo Horizonte": (1, -1),
    "Betim": (-1, -2),
    "Brumadinho": (0, -4),
    "Caeté": (4, 0),
    "Capim Branco": (-3, 4),
    "Confins": (-1, 3),
    "Contagem": (0, -1),
    "Esmeraldas": (-4, 1),
    "Florestal": (-4, -1),
    "Ibirité": (1, -2),
    "Igarapé": (-1, -3),
    "Itaguara": (-1, -7),
    "Itatiaiuçu": (-2, -4),
    "Jaboticatubas": (1, 4),
    "Juatuba": (-3, -1),
    "Lagoa Santa": (0, 3),
    "Mário Campos": (0, -3),
    "Mateus Leme": (-3, -2),
    "Matozinhos": (-2, 4),
    "Nova Lima": (3, -2),
    "Nova União": (4, 2),
    "Pedro Leopoldo": (-2, 3),
    "Raposos": (3, -1),
    "Ribeirão das Neves": (-1, 1),
    "Rio Acima": (4, -3),
    "Rio Manso": (0, -6),
    "Sabará": (2, 0),
    "Santa Luzia": (1, 1),
    "São Joaquim de Bicas": (-2, -2),
    "São José da Lapa": (-1, 2),
    "Sarzedo": (0, -2),
    "Taquaraçu de Minas": (2, 3),
    "Vespasiano": (0, 2),
}

# Cidades de referência para orientação no mapa do estado (posições aproximadas).
CIDADES_MG = {
    "Uberlândia": (-18.92, -48.28), "Uberaba": (-19.75, -47.93),
    "Juiz de Fora": (-21.76, -43.35), "Montes Claros": (-16.73, -43.86),
    "Governador Valadares": (-18.85, -41.95), "Ipatinga": (-19.47, -42.54),
    "Divinópolis": (-20.14, -44.89), "Poços de Caldas": (-21.79, -46.56),
    "Varginha": (-21.55, -45.43), "Teófilo Otoni": (-17.86, -41.51),
    "Diamantina": (-18.24, -43.60), "Patos de Minas": (-18.58, -46.52),
    "Pouso Alegre": (-22.23, -45.94), "Barbacena": (-21.23, -43.77),
    "Ouro Preto": (-20.39, -43.50), "Sete Lagoas": (-19.46, -44.25),
}

VISTAS_MAPA = {
    "Minas Gerais": dict(latitude=-18.6, longitude=-44.6, zoom=6.2, pitch=30),
    "Grande BH": dict(latitude=-19.9, longitude=-44.02, zoom=9.5, pitch=40),
    "Brasil": dict(latitude=-14.5, longitude=-50.5, zoom=3.6, pitch=25),
}

LENTES = {
    "População": ("populacao_2022", "habitantes", "int"),
    "PIB": ("pib_total_mil_reais", "R$ mil", "int"),
    "PIB por habitante": ("pib_per_capita", "R$ por habitante", "int"),
    "Indústria": ("vab_industria_mil_reais", "R$ mil", "int"),
    "Serviços": ("vab_servicos_mil_reais", "R$ mil", "int"),
    "Agropecuária": ("vab_agropecuaria_mil_reais", "R$ mil", "int"),
    "Administração pública": ("vab_administracao_mil_reais", "R$ mil", "int"),
}

