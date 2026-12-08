"""Leitura tolerante de fichas e conversão do formato antigo (v1) para o formato v2.

Algumas fichas do Colar foram salvas com um cabeçalho `"nome.json": { ... }` e chaves como
`populacao_habitantes` / `comodidades`. Este módulo lê esses arquivos mesmo com vírgulas
ou chaves sobrando e converte para o formato oficial (veja docs/FICHAS.md).
Nada é estimado: só o que existe no arquivo é convertido.
"""
import json
import re

_CABECALHO = re.compile(r'"[^"\n]+\.json"\s*:\s*')


def ler_json_tolerante(texto):
    """Lê um JSON mesmo que tenha o cabeçalho "arquivo.json": e lixo no final. Levanta ValueError se não der."""
    texto = texto.lstrip("﻿")
    try:
        return json.loads(texto)
    except ValueError:
        pass
    m = _CABECALHO.search(texto)
    inicio = texto.find("{", m.end()) if m else texto.find("{")
    if inicio < 0:
        raise ValueError("nenhum objeto JSON encontrado")
    objeto, _ = json.JSONDecoder().raw_decode(texto[inicio:])
    if not isinstance(objeto, dict):
        raise ValueError("o JSON não é um objeto")
    return objeto


def eh_formato_antigo(d):
    return isinstance(d, dict) and ("populacao_habitantes" in d or "comodidades" in d or "codigo_ibge" in d)


def _numero_br(texto):
    """'30,2' → 30.2 ; '1.301' → 1301 ; '39' → 39."""
    t = texto.strip()
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    return float(t)


def valor(v):
    """'R$ 30,2 mi' → 30200000 ; 'R$ 932 mil' → 932000 ; 'R$ 1.301' → 1301 ; '1 MW' → 1 ; 'x3,7' → 3.7."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v
    m = re.search(r"(\d[\d.,]*)\s*(bi|mi|mil)?\b", str(v).replace(" ", " "), flags=re.I)
    if not m:
        return None
    try:
        n = _numero_br(m.group(1).rstrip(".,"))
    except ValueError:
        return None
    mult = {"bi": 1e9, "mi": 1e6, "mil": 1e3}.get((m.group(2) or "").lower(), 1)
    n = n * mult
    return int(round(n)) if abs(n - round(n)) < 1e-6 else round(n, 2)


def converter_formato_antigo(a):
    """Converte o formato antigo (v1) para o formato v2. Devolve um novo dicionário."""
    c = a.get("comodidades") or {}
    ref = {}

    def com(chave, destino, comp_chave="comparacao_br_pct"):
        item = c.get(chave)
        if isinstance(item, dict):
            val = valor(item.get("valor"))
            comp = valor(item.get(comp_chave, item.get("comparacao_br")))
            if comp is not None:
                ref[destino] = comp
            return val
        return valor(item)

    f = {
        "status": "completo",
        "atualizado_em": "2026-12-07",
        "codigo": str(a.get("codigo_ibge") or a.get("codigo") or ""),
        "municipio": a.get("municipio"),
        "populacao": valor(a.get("populacao_habitantes")),
        "area_km2": valor(a.get("area_km2")),
        "densidade": valor(a.get("densidade_hab_km2")),
    }
    r = a.get("rendimentos") or {}
    rend = {}
    for chave, destino in [("comida", "comida_reais"), ("producao", "producao_reais"), ("ouro", "ouro_reais"),
                           ("ciencia", "ciencia"), ("energia", "energia_mw"), ("cultura", "cultura")]:
        item = r.get(chave)
        v = valor(item.get("valor") if isinstance(item, dict) else item)
        if v is not None:
            rend[destino] = v
    if rend:
        f["rendimentos"] = rend

    colheita = {}
    for item in a.get("colheita_2025") or []:
        v = valor(item.get("valor"))
        if item.get("produto") and v is not None:
            colheita[item["produto"]] = v
    if colheita:
        f["colheita"] = colheita

    energia, cfem = {}, None
    for item in a.get("recursos") or []:
        tipo, txt = str(item.get("tipo", "")), str(item.get("valor", ""))
        v = valor(txt)
        if v is None:
            continue
        if tipo.lower().startswith("mineração"):
            subst = tipo.split("·")[-1].strip().capitalize() if "·" in tipo else tipo
            cfem = {"substancia": subst, "valor_reais": v}
        elif "mw" in txt.lower():
            energia[tipo] = v
        elif "matr" in txt.lower():
            f.setdefault("universidades", {})[tipo] = v
    if cfem:
        f["mineracao_cfem"] = cfem
    if energia:
        f["energia_mw"] = energia
    if a.get("distritos_especializacao"):
        f["distritos"] = list(a["distritos_especializacao"])

    emp = a.get("cidadaos_empregos_formais_2024") or {}
    if emp.get("total_empregos_formais") is not None:
        f["empregos_formais"] = emp["total_empregos_formais"]
    if emp.get("destaque"):
        f["destaque_cidadaos"] = emp["destaque"]
    ocup = [[s.get("setor"), s.get("empregos"), s.get("participacao_pct"), valor(s.get("multiplicador"))]
            for s in emp.get("setores") or [] if s.get("setor")]
    if ocup:
        f["ocupacoes"] = ocup

    for campo, chave in [("renda_pessoa", "renda_por_pessoa"), ("superior", "curso_superior_25_mais_pct"),
                         ("alfabetizacao", "alfabetizacao_15_mais_pct"), ("esgoto", "esgoto_adequado_pct"),
                         ("agua", "agua_rede_geral_pct")]:
        f[campo] = com(chave, campo, "comparacao_br" if campo == "renda_pessoa" else "comparacao_br_pct")
    f["idade_mediana"] = com("idade_mediana_anos", "idade_mediana")
    ref.pop("idade_mediana", None)
    f["idhm"] = com("idhm_2010", "idhm", "comparacao_br")
    f["indigenas"] = com("indigenas_pct", "indigenas")
    f["quilombolas"] = com("quilombolas_pct", "quilombolas")
    f["desastres"] = com("desastres_reconhecidos", "desastres", "comparacao_br")

    nomes_fe = {"catolicos": "Católicos", "evangelicos": "Evangélicos", "espiritas": "Espíritas",
                "matriz_africana": "Matriz africana", "sem_religiao": "Sem religião", "outras": "Outras"}
    fe = {nomes_fe[k]: v for k, v in (a.get("fe_censo_2022_pct") or {}).items() if k in nomes_fe and v is not None}
    if fe:
        f["fe"] = fe
    cob = a.get("cobertura_do_solo_mapbiomas_2025_pct") or {}
    nomes_cob = {"floresta": "Floresta", "cerrado_e_campos": "Cerrado e campos", "pasto": "Pasto", "lavoura": "Lavoura",
                 "silvicultura": "Silvicultura", "cidade": "Cidade", "agua": "Água"}
    cobertura = {nomes_cob[k]: v for k, v in cob.items() if k in nomes_cob and v is not None}
    if cobertura:
        f["cobertura"] = cobertura
    if cob.get("perda_floresta_natural_desde_1985_pct") is not None:
        f["floresta_perdida_pct"] = cob["perda_floresta_natural_desde_1985_pct"]

    eco = a.get("economia_pib_2023") or {}
    f["pib_per_capita"] = None
    item = eco.get("pib_por_habitante")
    if isinstance(item, dict):
        f["pib_per_capita"] = valor(item.get("valor"))
        comp = valor(item.get("comparacao_br"))
        if comp is not None:
            ref["pib_per_capita"] = comp
    nomes_eco = {"agropecuaria_pct": "Agropecuária", "industria_pct": "Indústria", "servicos_pct": "Serviços",
                 "administracao_publica_pct": "Administração pública"}
    economia = {nomes_eco[k]: v for k, v in eco.items() if k in nomes_eco and v is not None}
    if economia:
        f["economia"] = economia

    f["anos"] = {"colheita": 2025, "empregos": 2024, "fe": 2022, "cobertura": 2025, "pib": 2023, "idhm": 2010}
    if ref:
        f["referencia_br"] = ref
    f["fonte"] = ("Terra Brasilis / Almanaque (prints enviados por Amauri). Anos-base: colheita 2025, empregos formais 2024, "
                  "fé Censo 2022, cobertura MapBiomas 2025, PIB 2023, IDHM 2010. A conferir um a um nas fontes originais.")
    f = {k: v for k, v in f.items() if v is not None}
    obrigatorios = ["rendimentos", "colheita", "empregos_formais", "ocupacoes", "renda_pessoa", "idhm", "fe",
                    "cobertura", "economia", "pib_per_capita"]
    if any(k not in f for k in obrigatorios):
        f["status"] = "parcial"
    return f


def limpar(ficha):
    """Remove valores vazios (null) dos objetos da ficha para a tela nunca quebrar com campos em branco."""
    if not isinstance(ficha, dict):
        return ficha
    saida = {}
    for k, v in ficha.items():
        if isinstance(v, dict):
            v = {kk: vv for kk, vv in v.items() if vv is not None and vv != ""}
        if v is None or v == "":
            continue
        saida[k] = v
    cfem = saida.get("mineracao_cfem")
    if isinstance(cfem, dict) and not ("substancia" in cfem and "valor_reais" in cfem):
        saida.pop("mineracao_cfem")
    return saida
