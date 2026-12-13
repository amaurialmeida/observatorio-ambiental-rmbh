"""Mapas de áreas sujeitas a inundação, alagamento ou deslizamento instalados no repositório (data/areas_risco/).

O painel NÃO traz esses mapas por conta própria: cada arquivo vem de um órgão (SGB/CPRM, prefeitura, Defesa Civil), é
convertido por scripts/importar_areas_risco.py e registrado em data/areas_risco/catalogo.json com fonte, ano e municípios.
A cobertura é mostrada com honestidade: município sem arquivo aparece como "sem mapa" (e não como "sem risco").
Sem Streamlit aqui, para poder testar.
"""
import json
from pathlib import Path

from . import geo_risco as geo

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "data" / "areas_risco"
MAX_BYTES = 30 * 1024 * 1024
MAX_FEICOES = 60000
TIPOS = ("inundação", "alagamento", "deslizamento", "suscetibilidade")
ROTULO_NIVEL = {1: "baixo", 2: "médio", 3: "alto", None: "sem classe"}


def ler_catalogo(pasta=PASTA):
    """Lista de entradas válidas do catálogo (dicts). Entrada mal formada é ignorada."""
    arq = Path(pasta) / "catalogo.json"
    if not arq.exists():
        return []
    try:
        dados = json.loads(arq.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return []
    saida = []
    for e in dados if isinstance(dados, list) else []:
        if isinstance(e, dict) and e.get("arquivo") and isinstance(e.get("municipios"), list) and e["municipios"]:
            saida.append(e)
    return saida


def carregar(pasta=PASTA):
    """(áreas, catálogo, avisos). Cada área traz também 'fonte' e 'tipo'. Arquivo ausente ou ilegível vira aviso."""
    pasta = Path(pasta)
    areas, avisos = [], []
    cat = ler_catalogo(pasta)
    ok = []
    for e in cat:
        nome_arq = Path(e["arquivo"]).name  # nunca sai da pasta
        arq = pasta / nome_arq
        if not arq.exists():
            avisos.append(f"{e.get('nome', nome_arq)}: arquivo {nome_arq} não encontrado.")
            continue
        lidas, av = geo.ler_areas(arq.read_bytes(), MAX_BYTES, MAX_FEICOES)
        avisos += [f"{e.get('nome', nome_arq)}: {a}" for a in av]
        for a in lidas:
            a["fonte"] = e.get("nome", nome_arq)
            a["tipo"] = e.get("tipo", "")
            a["municipios"] = e["municipios"]
        areas += lidas
        ok.append({**e, "feicoes": len(lidas)})
    return areas, ok, avisos


def cobertura(catalogo, nomes):
    """[{Município, Situação, Fontes}] para cada município de `nomes`."""
    por_mun = {}
    for e in catalogo:
        for m in e["municipios"]:
            por_mun.setdefault(m, []).append(f"{e.get('nome', e['arquivo'])} ({e.get('ano', 's/ano')})")
    return [{"Município": n, "Situação": "mapa instalado" if n in por_mun else "sem mapa", "Fontes": "; ".join(por_mun.get(n, [])) or "—"} for n in nomes]


def resumo_cobertura(linhas):
    com = sum(1 for l in linhas if l["Situação"] == "mapa instalado")
    return com, len(linhas)


def registrar(entrada, pasta=PASTA):
    """Cria ou substitui (pelo nome do arquivo) a entrada no catálogo."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    cat = ler_catalogo(pasta)
    cat = [e for e in cat if Path(e["arquivo"]).name != Path(entrada["arquivo"]).name] + [entrada]
    (pasta / "catalogo.json").write_text(json.dumps(sorted(cat, key=lambda e: e["arquivo"]), ensure_ascii=False, indent=1), encoding="utf-8")
