"""Constantes do projeto: municípios, URLs oficiais e parâmetros do mapa hexagonal."""
import math

VERSAO = "7.0"

IBGE_SIDRA = "https://apisidra.ibge.gov.br/values"
IBGE_MALHAS = "https://servicodados.ibge.gov.br/api/v3/malhas"

# ------------------------------------------------------------

MUNICIPIOS = {
    "3105004": "Baldim",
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
    "3140159": "Mário Campos",
    "3140704": "Mateus Leme",
    "3141108": "Matozinhos",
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

# O Colar Metropolitano é mantido separado para que os mapas possam
# diferenciar o núcleo da RMBH da área de integração regional.
COLAR_MUNICIPIOS = {
    "3105400": "Barão de Cocais", "3106408": "Belo Vale", "3108107": "Bonfim",
    "3126406": "Fortuna de Minas", "3127206": "Funilândia", "3131000": "Inhaúma",
    "3131901": "Itabirito", "3133808": "Itaúna", "3142304": "Moeda",
    "3147105": "Pará de Minas", "3153608": "Prudente de Morais", "3157203": "Santa Bárbara",
    "3161908": "São Gonçalo do Rio Abaixo", "3163102": "São José de Varginha",
    "3167202": "Sete Lagoas", "3107703": "Bom Jesus do Amparo",
}

MUNICIPIOS_TODOS = {**MUNICIPIOS, **COLAR_MUNICIPIOS}

# Coordenadas aproximadas das sedes municipais, usadas apenas para visualização.
# Indicadores e eventos devem manter a fonte própria; não são inferidos destas posições.
COORDENADAS_MUNICIPIOS = {
    "Baldim": (-19.285, -43.958), "Belo Horizonte": (-19.9167, -43.9345),
    "Betim": (-19.9678, -44.1983), "Brumadinho": (-20.1433, -44.1997),
    "Caeté": (-19.8828, -43.6697), "Capim Branco": (-19.5472, -44.1308),
    "Confins": (-19.6320, -43.9888), "Contagem": (-19.9320, -44.0539),
    "Esmeraldas": (-19.7625, -44.3139), "Florestal": (-19.8881, -44.4325),
    "Ibirité": (-20.0219, -44.0589), "Igarapé": (-20.0708, -44.3011),
    "Itaguara": (-20.3936, -44.4875), "Itatiaiuçu": (-20.1986, -44.4214),
    "Jaboticatubas": (-19.5161, -43.7436), "Juatuba": (-19.9519, -44.3439),
    "Lagoa Santa": (-19.6300, -43.8897), "Mário Campos": (-20.0536, -44.1861),
    "Mateus Leme": (-19.9864, -44.4278), "Matozinhos": (-19.5578, -44.0814),
    "Nova Lima": (-19.9856, -43.8467), "Nova União": (-19.6878, -43.5803),
    "Pedro Leopoldo": (-19.6181, -44.0430), "Raposos": (-19.9678, -43.8067),
    "Ribeirão das Neves": (-19.7669, -44.0869), "Rio Acima": (-20.0878, -43.7889),
    "Rio Manso": (-20.2697, -44.3064), "Sabará": (-19.8842, -43.8264),
    "Santa Luzia": (-19.7697, -43.8514), "São Joaquim de Bicas": (-20.0497, -44.2739),
    "São José da Lapa": (-19.9511, -44.0836), "Sarzedo": (-20.0353, -44.1447),
    "Taquaraçu de Minas": (-19.6653, -43.6892), "Vespasiano": (-19.6919, -43.9239),
    "Barão de Cocais": (-19.9458, -43.4872), "Belo Vale": (-20.4078, -44.0278),
    "Bonfim": (-20.3303, -44.2364), "Fortuna de Minas": (-19.5619, -44.4472),
    "Funilândia": (-19.3664, -44.9028), "Inhaúma": (-19.4897, -44.3931),
    "Itabirito": (-20.2533, -43.8014), "Itaúna": (-20.0753, -44.5764),
    "Moeda": (-20.3392, -44.0503), "Pará de Minas": (-19.8539, -44.6086),
    "Prudente de Morais": (-19.4744, -44.1594), "Santa Bárbara": (-19.9608, -43.4153),
    "São Gonçalo do Rio Abaixo": (-19.8261, -43.3653), "São José de Varginha": (-19.7028, -44.5264),
    "Sete Lagoas": (-19.4561, -44.2417), "Bom Jesus do Amparo": (-19.7058, -43.4792),
}


HEX_LARGURA_KM = 25.0                       # distância entre faces opostas; grade equal-area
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
