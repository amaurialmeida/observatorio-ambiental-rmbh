"""Conferência de quilombolas e indígenas (Censo 2022, SIDRA) contra as fichas.

Como em ormbh/oficial.py: tabelas, variáveis e categorias são descobertas pelo nome nos metadados oficiais, e a definição que
melhor reproduz a ficha é a usada. Se nada casar, o campo fica "não conferido" com o motivo e as alternativas testadas.
A ficha guarda a porcentagem da população do município; aqui calcula-se 100 × (pessoas do grupo ÷ total).
"""
from .oficial import (_mediana_abs, _meta_censo_2022, _selecao_total, _tabelas_candidatas, catalogo, comparar, sem,
                      valores)

EXCLUIR_VAR = ("percentual", "taxa", "indice", "razao", "idade", "densidade", "participacao", "alfabetiz", "mediana")

GRUPOS = {
    "quilombolas": dict(rotulo="Pessoas quilombolas (% da população)", fixas=["10089"], tokens=["quilombola"], extra=[],
                        excluir=["territorio", "agropecuari", "estabelecimento"], eh_categoria=lambda n: n.startswith("quilombola"),
                        eh_variavel=lambda n: "quilombola" in n),
    "indigenas": dict(rotulo="Pessoas indígenas (% da população)", fixas=["9605"], tokens=["cor ou raca"], extra=["indigena"],
                      excluir=["agropecuari", "estabelecimento", "terra indigena", "territorio"],
                      eh_categoria=lambda n: n == "indigena", eh_variavel=lambda n: "indigena" in n),
}


def _variavel_total(meta, grupo):
    for v in meta.get("variaveis") or []:
        n = sem(v.get("nome"))
        if ("populacao" in n or "pessoas" in n) and not grupo["eh_variavel"](n) and not any(x in n for x in EXCLUIR_VAR):
            return v
    return None


def _porcentagens(tab, meta, grupo, codigos, get):
    """{código: % do grupo} para uma tabela, ou None se a estrutura não permitir. Aceita o grupo como categoria de
    classificação (ex.: Cor ou raça = Indígena) ou como variável própria (ex.: população residente quilombola)."""
    sel, erro = _selecao_total(meta)
    if erro:
        return None, erro
    var_tot = _variavel_total(meta, grupo)
    for cls in meta.get("classificacoes") or []:
        cats = [k for k in cls.get("categorias") or [] if grupo["eh_categoria"](sem(k.get("nome")))]
        if len(cats) == 1 and var_tot:
            tot = valores(tab, "2022", var_tot["id"], codigos, sel, get)
            sn = dict(sel)
            sn[str(cls["id"])] = str(cats[0]["id"])
            num = valores(tab, "2022", var_tot["id"], codigos, sn, get)
            return {c: 100 * num[c] / tot[c] for c in num if tot.get(c)}, f"classificação “{cls.get('nome')}”, categoria “{cats[0].get('nome')}”"
    var_g = [v for v in meta.get("variaveis") or [] if grupo["eh_variavel"](sem(v.get("nome"))) and not any(x in sem(v.get("nome")) for x in EXCLUIR_VAR)]
    if var_g and var_tot:
        tot = valores(tab, "2022", var_tot["id"], codigos, sel, get)
        num = valores(tab, "2022", var_g[0]["id"], codigos, sel, get)
        return {c: 100 * num[c] / tot[c] for c in num if tot.get(c)}, f"variável “{var_g[0].get('nome')}”"
    return None, "sem categoria ou variável do grupo"


def buscar_grupo(chave, fichas, codigos, por_codigo, get, todos, dump):
    g = GRUPOS[chave]
    r = dict(chave=chave, rotulo=g["rotulo"], tabela="(busca)", comparados=0, divergentes=[], nota=None, motivo=None, categorias=None)
    cands = [(t, f"tabela {t}") for t in g["fixas"]]
    cands += _tabelas_candidatas(todos, g["tokens"], qualquer=g["extra"], excluir=g["excluir"], limite=12)
    vistos, tentativas, cache = set(), [], {}
    for tab, nome in cands:
        if tab in vistos:
            continue
        vistos.add(tab)
        try:
            meta, _ = _meta_censo_2022(tab, get, cache)
            if not meta:
                continue
            dump[tab] = meta
            pct, como = _porcentagens(tab, meta, g, codigos, get)
            if not pct:
                continue
            pares = [(fichas[por_codigo[c]].get(chave), x) for c, x in pct.items()
                     if por_codigo.get(c) in fichas and isinstance(fichas[por_codigo[c]].get(chave), (int, float))]
            m = _mediana_abs(pares)
            if m is not None:
                tentativas.append((m, tab, meta.get("nome") or nome, como, pct))
        except Exception as e:  # uma tabela com problema não derruba as outras
            tentativas.append((9e9, tab, f"erro: {type(e).__name__}", "", {}))
    tentativas.sort(key=lambda x: x[0])
    r["alternativas"] = [(f"{t}: {n[:60]}", m) for m, t, n, _, _ in tentativas[:5] if m < 9e8]
    if not tentativas or tentativas[0][0] > 0.5:
        r["motivo"] = ("nenhuma tabela candidata reproduz os valores da ficha (mediana da diferença > 0,5 ponto)" if tentativas
                       else "nenhuma tabela candidata com nível municipal em 2022")
        return r
    m, tab, nome, como, pct = tentativas[0]
    r["tabela"] = tab
    r["nota"] = f"“{nome[:80]}”, {como}, período 2022 (mediana da diferença {m:.2f} ponto)"
    for cod, ov in pct.items():
        nome_m = por_codigo.get(cod)
        fv = (fichas.get(nome_m) or {}).get(chave)
        if isinstance(fv, (int, float)) and not isinstance(fv, bool):
            div, dif = comparar(fv, ov, ("pts", 0.25))
            r["comparados"] += 1
            if div:
                r["divergentes"].append((nome_m, fv, ov, dif))
    r["divergentes"].sort(key=lambda x: -abs(x[3]))
    return r


def executar(fichas, codigos_por_nome, get):
    codigos = sorted(codigos_por_nome.values())
    por_codigo = {c: n for n, c in codigos_por_nome.items()}
    dump = {}
    try:
        todos = catalogo(get)
    except Exception as e:
        todos = []
        aviso = f"catálogo indisponível: {type(e).__name__}"
    else:
        aviso = None
    resultados = []
    for chave in GRUPOS:
        r = buscar_grupo(chave, fichas, codigos, por_codigo, get, todos, dump)
        if aviso and r["motivo"]:
            r["motivo"] += f" ({aviso})"
        resultados.append(r)
    return resultados, dump
