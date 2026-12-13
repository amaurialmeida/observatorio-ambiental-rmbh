"""Busca de endereços (Nominatim/OpenStreetMap) e de rotas (OSRM) para a análise de exposição de trajeto.

- Os serviços públicos do OpenStreetMap são gratuitos e têm política de uso justo: consultas só quando o usuário clica, com
  identificação do app; nada é guardado aqui.
- O texto digitado como origem e destino sai do app para esses serviços. Não use endereço residencial de terceiros.
- Qualquer falha vira uma mensagem clara (nunca uma rota inventada).
"""
import re

import requests

UA = {"User-Agent": "ORMBH-IA/1.0 (observatorio-ambiental-rmbh; apoio a pesquisa)"}
NOMINATIM = "https://nominatim.openstreetmap.org/search"
PERFIS = {
    "De carro": "https://router.project-osrm.org/route/v1/driving/{c}",
    "A pé": "https://routing.openstreetmap.de/routed-foot/route/v1/foot/{c}",
    "De bicicleta": "https://routing.openstreetmap.de/routed-bike/route/v1/bike/{c}",
}
VIEWBOX = "-45.2,-19.0,-43.0,-20.7"  # oeste,norte,leste,sul: favorece a RMBH sem excluir o resto
_COORD = re.compile(r"^\s*(-?\d{1,2}(?:[.,]\d+)?)\s*[;,\s]\s*(-?\d{1,3}(?:[.,]\d+)?)\s*$")


class ErroRota(Exception):
    """Mensagem pronta para mostrar ao usuário."""


def ler_coordenada(texto):
    """'-19.92, -43.94' → (lat, lon); None se não for coordenada."""
    m = _COORD.match(str(texto or ""))
    if not m:
        return None
    lat, lon = float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
    return (lat, lon) if -90 <= lat <= 90 and -180 <= lon <= 180 else None


def geocodificar(texto, get=requests.get):
    """[(rótulo, lat, lon)] até 5. Aceita coordenadas 'lat, lon' diretamente."""
    c = ler_coordenada(texto)
    if c:
        return [(f"{c[0]:.5f}, {c[1]:.5f}", c[0], c[1])]
    if len(str(texto or "").strip()) < 3:
        raise ErroRota("Digite pelo menos 3 letras do endereço ou lugar.")
    def _consulta(q):
        r = get(NOMINATIM, params={"q": q, "format": "jsonv2", "limit": 5, "countrycodes": "br", "viewbox": VIEWBOX, "bounded": 0},
                headers=UA, timeout=(6, 15))
        r.raise_for_status()
        return [(d["display_name"], float(d["lat"]), float(d["lon"])) for d in r.json()]
    try:
        achados = _consulta(texto)
        if not achados and "minas" not in str(texto).lower():
            achados = _consulta(f"{texto}, Minas Gerais")  # 2ª tentativa: o Nominatim acerta mais com o estado no texto
    except Exception as e:
        raise ErroRota(f"A busca de endereços não respondeu agora ({e.__class__.__name__}). Tente de novo, escolha um ponto na lista ou digite as coordenadas (lat, lon).")
    if not achados:
        raise ErroRota("Nenhum lugar encontrado. Tente incluir o bairro e a cidade, ou digite as coordenadas (lat, lon).")
    return achados


def rotas(origem, destino, perfil="De carro", get=requests.get):
    """[{"coords": [(lon, lat)], "dist_m", "dur_s"}] com a rota principal e as alternativas do OSRM."""
    base = PERFIS.get(perfil)
    if not base:
        raise ErroRota("Perfil de deslocamento desconhecido.")
    c = f"{origem[1]:.6f},{origem[0]:.6f};{destino[1]:.6f},{destino[0]:.6f}"
    try:
        r = get(base.format(c=c), params={"alternatives": "true", "overview": "full", "geometries": "geojson", "steps": "false"},
                headers=UA, timeout=(6, 25))
        r.raise_for_status()
        j = r.json()
        if j.get("code") != "Ok":
            raise ErroRota("Não encontrei caminho entre os dois pontos para esse tipo de deslocamento.")
        saida = [{"coords": [(float(x), float(y)) for x, y in rt["geometry"]["coordinates"]], "dist_m": float(rt["distance"]),
                  "dur_s": float(rt["duration"])} for rt in j["routes"] if rt.get("geometry", {}).get("coordinates")]
    except ErroRota:
        raise
    except Exception as e:
        raise ErroRota(f"O serviço de rotas não respondeu agora ({e.__class__.__name__}). Tente de novo em alguns minutos.")
    if not saida:
        raise ErroRota("O serviço de rotas não devolveu nenhum caminho.")
    return saida
