"""Conferência das fichas contra o IBGE (API de Agregados, Censo 2022 e PIB dos Municípios).

Princípios:
- As variáveis e categorias de cada tabela são DESCOBERTAS nos metadados oficiais pelo nome. Se o nome não casar de forma única,
  o campo fica "não conferido" com o motivo: nunca se adivinha.
- Só se compara a mesma definição. Se quase todas as cidades divergem no mesmo sentido, o relatório diz "provável diferença de
  definição" em vez de apontar 50 erros.
- Tolerâncias levam em conta arredondamento da ficha.
"""
import statistics
import unicodedata

import requests

BASE = "https://servicodados.ibge.gov.br/api/v3/agregados"
UA = {"User-Agent": "ORMBH-conferencia/1.0"}


def sem(t):
    return unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower().strip()


def total(nome):
    return sem(nome) == "total"


# tolerância: ("pts", x) pontos percentuais; ("rel", r) relativo; ("absrel", x, r) o maior dos dois
CHECKS = [
    dict(chave="area_km2", rotulo="Área (km²)", tabela="4714", var=["area"], tol=("absrel", 1.0, 0.01),
         ficha=lambda f: f.get("area_km2")),
    dict(chave="densidade", rotulo="Densidade (hab/km²)", tabela="4714", var=["densidade"], tol=("rel", 0.015),
         ficha=lambda f: f.get("densidade")),
    dict(chave="alfabetizacao", rotulo="Taxa de alfabetização 15+ (%)", tabela="10091", var=["taxa", "alfabetiz"], tol=("pts", 0.6),
         ficha=lambda f: f.get("alfabetizacao")),
    dict(chave="idade_mediana", rotulo="Idade mediana (anos)", tabela="9515", var=["idade mediana"], tol=("pts", 1.0),
         ficha=lambda f: f.get("idade_mediana")),
    dict(chave="superior", rotulo="25+ com superior completo (%)", tabela="10199", var=["25 anos"], tol=("pts", 0.7),
         ficha=lambda f: f.get("superior"),
         razao=dict(classe="instrucao", num=lambda n: n == "superior completo")),
    dict(chave="esgoto", rotulo="Domicílios com esgoto adequado: rede geral, pluvial ou fossa ligada à rede (%)", tabela="10105",
         var=["domicilios particulares permanentes ocupados"], excl=["quilombola", "morador"], tol=("pts", 1.5),
         ficha=lambda f: f.get("esgoto"),
         razao=dict(classe="esgotamento", multi=True, num=lambda n: n.startswith("rede geral"))),
    dict(chave="agua", rotulo="Domicílios com água da rede geral (%)", tabela="10103",
         var=["domicilios particulares permanentes ocupados"], excl=["quilombola", "morador"], tol=("pts", 1.5),
         ficha=lambda f: f.get("agua"),
         razao=dict(classe="abastecimento", num=lambda n: n.startswith("rede geral"))),
    dict(chave="pib_per_capita", rotulo="PIB per capita (R$), PIB total ÷ população da ficha", tabela="5938",
         var_exata="produto interno bruto a precos correntes", tol=("rel", 0.10), derivado="pib_mil_por_populacao",
         ficha=lambda f: f.get("pib_per_capita"), periodo_ficha=("anos", "pib")),
]

NAO_CONFERIVEIS = [
    ("indigenas, quilombolas", "Pessoas indígenas e quilombolas", "Censo 2022, resultados do universo (SIDRA): sem tabela municipal localizada"),
    ("empregos_formais, ocupacoes", "Emprego formal", "RAIS/Novo Caged (MTE), fora do SIDRA"),
    ("idhm", "IDHM 2010", "Atlas do Desenvolvimento Humano (PNUD/IPEA/FJP)"),
    ("cobertura, floresta_perdida_pct", "Cobertura e perda de floresta", "MapBiomas Coleção, fora do SIDRA"),
    ("desastres", "Desastres reconhecidos", "S2iD (Defesa Civil Nacional)"),
    ("mineracao_cfem", "CFEM", "ANM, dados abertos da CFEM"),
]


def _get_json(get, url):
    r = get(url, timeout=(10, 90), headers=UA)
    r.raise_for_status()
    return r.json()


def metadados(tab, get=requests.get):
    return _get_json(get, f"{BASE}/{tab}/metadados")


def _numero(v):
    try:
        x = float(str(v).replace(",", "."))
        return x
    except (TypeError, ValueError):
        return None


def valores(tab, periodo, var_id, codigos, selecao, get=requests.get):
    """{código IBGE: valor} para os municípios dados. selecao = {id da classificação: id da categoria}."""
    url = f"{BASE}/{tab}/periodos/{periodo}/variaveis/{var_id}?localidades=N6[{','.join(codigos)}]"
    if selecao:
        url += "&classificacao=" + "|".join(f"{c}[{v}]" for c, v in selecao.items())
    corpo = _get_json(get, url)
    saida = {}
    for var in corpo or []:
        for res in (var.get("resultados") or [])[:1]:
            for s in res.get("series") or []:
                cod = str((s.get("localidade") or {}).get("id"))
                v = _numero((s.get("serie") or {}).get(str(periodo)))
                if v is not None:
                    saida[cod] = v
    return saida


def _escolher_variavel(meta, tokens, excl=()):
    cand = []
    for v in meta.get("variaveis") or []:
        n = sem(v.get("nome"))
        if all(sem(t) in n for t in tokens) and not any(sem(e) in n for e in excl):
            cand.append(v)
    if len(cand) == 1:
        return cand[0], None
    if not cand:
        return None, f"nenhuma variável com {tokens}"
    cand.sort(key=lambda v: len(v.get("nome", "")))
    return cand[0], None  # várias: usa a de nome mais curto; todas aparecem em docs/metadados_ibge.md


def _selecao_total(meta, excecao=None):
    """Para cada classificação escolhe a categoria "Total" (ou a categoria pedida em `excecao`: {classe: categoria})."""
    sel = {}
    for c in meta.get("classificacoes") or []:
        cats = c.get("categorias") or []
        tot = [k for k in cats if total(k.get("nome"))]
        if not tot:
            return None, f"classificação “{c.get('nome')}” sem categoria Total"
        sel[str(c["id"])] = str(tot[0]["id"])
    return sel, None


def periodo_da_tabela(meta, pedido=None):
    if pedido:
        return str(pedido)
    fim = (meta.get("periodicidade") or {}).get("fim")
    return str(fim) if fim else None


def comparar(valor_ficha, oficial, tol):
    """(diverge?, diferença)"""
    dif = valor_ficha - oficial
    if tol[0] == "pts":
        return abs(dif) > tol[1], dif
    if tol[0] == "rel":
        return oficial != 0 and abs(dif) / abs(oficial) > tol[1], dif
    return abs(dif) > max(tol[1], tol[2] * abs(oficial)), dif


def catalogo(get=requests.get):
    """[(id, nome)] de todas as tabelas do IBGE (API de Agregados)."""
    saida = []
    for pesquisa in _get_json(get, BASE):
        for ag in pesquisa.get("agregados", []):
            saida.append((str(ag.get("id")), str(ag.get("nome"))))
    return saida


def _mediana_rel(pares):
    rel = [abs(f - o) / abs(o) for f, o in pares if o]
    return statistics.median(rel) if rel else None


def _mediana_abs(pares):
    d = [abs(f - o) for f, o in pares]
    return statistics.median(d) if d else None


def _tabelas_candidatas(todos, todos_tokens, qualquer=(), excluir=(), limite=10):
    out = []
    for tid, nome in todos:
        n = sem(nome)
        if all(sem(t) in n for t in todos_tokens) and (not qualquer or any(sem(t) in n for t in qualquer)) \
                and not any(sem(e) in n for e in excluir):
            out.append((len(n), tid, nome))
    return [(tid, nome) for _, tid, nome in sorted(out)[:limite]]


def _meta_censo_2022(tab, get, cache):
    meta = cache.get(tab) or metadados(tab, get)
    cache[tab] = meta
    nivel = (meta.get("nivelTerritorial") or {}).get("Administrativo") or []
    if "N6" not in nivel or str(periodo_da_tabela(meta)) != "2022":
        return None, meta
    return meta, meta


def buscar_renda(fichas, codigos, por_codigo, get, todos, dump):
    """Renda: testa as tabelas de rendimento do Censo 2022 e fica com a variável que reproduz a definição da ficha."""
    r = dict(chave="renda_pessoa", rotulo="Rendimento médio mensal (R$), definição achada pelo ajuste à ficha", tabela="(busca)",
             comparados=0, divergentes=[], nota=None, motivo=None, categorias=None)
    cands = _tabelas_candidatas(todos, ["rendimento"], qualquer=["per capita", "valor do rendimento"],
                                excluir=["indigena", "quilombola", "agropecuari", "unidades de conservacao", "massa", "distribuicao"], limite=12)
    tentativas, melhor, cache = [], None, {}
    for tab, nome in cands:
        try:
            meta, _ = _meta_censo_2022(tab, get, cache)
            if not meta:
                continue
            dump[tab] = meta
            sel, erro = _selecao_total(meta)
            if erro:
                continue
            for v in meta.get("variaveis") or []:
                n = sem(v.get("nome"))
                if "rendimento" not in n or "medio" not in n or "massa" in n:
                    continue
                of = valores(tab, "2022", v["id"], codigos, sel, get)
                pares = [(fichas[por_codigo[c]].get("renda_pessoa"), x) for c, x in of.items()
                         if por_codigo.get(c) in fichas and isinstance(fichas[por_codigo[c]].get("renda_pessoa"), (int, float))]
                m = _mediana_rel(pares)
                if m is not None:
                    tentativas.append((m, tab, v.get("nome"), of))
        except Exception as e:  # uma tabela com problema não derruba as outras
            tentativas.append((9e9, tab, f"erro: {type(e).__name__}", {}))
    tentativas.sort(key=lambda x: x[0])
    if not tentativas or tentativas[0][0] > 1:
        r["motivo"] = "nenhuma tabela candidata reproduz a definição da ficha" if tentativas else "nenhuma tabela candidata com nível municipal em 2022"
        r["alternativas"] = [(f"{t}: {n[:60]}", m * 100) for m, t, n, _ in tentativas[:5] if m < 9e8]
        return r
    m, tab, nome, of = tentativas[0]
    r["tabela"] = tab
    r["nota"] = f"variável “{nome}”, período 2022. Definição achada pelo ajuste à ficha (mediana da diferença relativa {m * 100:.1f}%)"
    r["alternativas"] = [(f"{t}: {n[:60]}", mm * 100) for mm, t, n, _ in tentativas[:4]]
    for cod, ov in of.items():
        nome_m = por_codigo.get(cod)
        fv = (fichas.get(nome_m) or {}).get("renda_pessoa")
        if isinstance(fv, (int, float)):
            div, dif = comparar(fv, ov, ("rel", 0.03))
            r["comparados"] += 1
            if div:
                r["divergentes"].append((nome_m, fv, ov, dif))
    r["divergentes"].sort(key=lambda x: -abs(x[3]))
    return r


GRUPOS_FE = [("Católicos", lambda n: n.startswith("catolica")), ("Evangélicos", lambda n: n.startswith("evangelic")),
             ("Espíritas", lambda n: n.startswith("espirita")), ("Matriz africana", lambda n: "umbanda" in n),
             ("Sem religião", lambda n: n == "sem religiao")]


def buscar_religiao(fichas, codigos, por_codigo, get, todos, dump):
    """Religião: usa a tabela de 2022 com classificação de religião cuja distribuição mais se aproxima da ficha."""
    base = dict(comparados=0, divergentes=[], nota=None, motivo=None, categorias=None, tabela="(busca)")
    cands = _tabelas_candidatas(todos, ["religi"], excluir=["indigena", "quilombola", "mulheres", "filhos", "dificuldade", "creche",
                                                          "escola", "internet", "domicilio"], limite=10)
    cache, tentativas = {}, []
    for tab, nome in cands:
        try:
            meta, _ = _meta_censo_2022(tab, get, cache)
            if not meta:
                continue
            dump[tab] = meta
            sel, erro = _selecao_total(meta)
            cls = next((c for c in meta.get("classificacoes") or [] if "religi" in sem(c.get("nome"))), None)
            if erro or not cls:
                continue
            var = next((v for v in meta.get("variaveis") or [] if not any(x in sem(v.get("nome")) for x in ("percentual", "participacao", "taxa", "indice"))), None)
            if not var:
                continue
            tot = valores(tab, "2022", var["id"], codigos, sel, get)
            grupo, pares_tab = {}, []
            for rot, f in GRUPOS_FE:
                cats = [k for k in cls["categorias"] if f(sem(k["nome"]))]
                if len(cats) != 1:
                    grupo = None
                    break
                sn = dict(sel); sn[str(cls["id"])] = str(cats[0]["id"])
                vn = valores(tab, "2022", var["id"], codigos, sn, get)
                grupo[rot] = {c: 100 * vn[c] / tot[c] for c in vn if c in tot and tot[c]}
            if not grupo:
                continue
            for rot in grupo:
                for c, x in grupo[rot].items():
                    fv = ((fichas.get(por_codigo.get(c)) or {}).get("fe") or {}).get(rot)
                    if isinstance(fv, (int, float)):
                        pares_tab.append((fv, x))
            m = _mediana_abs(pares_tab)
            if m is not None:
                tentativas.append((m, tab, nome, var.get("nome"), grupo))
        except Exception as e:
            tentativas.append((9e9, tab, f"erro: {type(e).__name__}", "", {}))
    tentativas.sort(key=lambda x: x[0])
    resultados = []
    if not tentativas or tentativas[0][0] > 3:
        r = dict(base, chave="fe", rotulo="Religião (%)")
        r["motivo"] = "nenhuma tabela candidata reproduz a distribuição da ficha" if tentativas else "nenhuma tabela de religião com nível municipal em 2022"
        r["alternativas"] = [(f"{t}: {n[:60]}", m) for m, t, n, _, _ in tentativas[:5] if m < 9e8]
        return [r]
    m, tab, nome, varn, grupo = tentativas[0]
    alt = [(f"{t}: {n[:60]}", mm) for mm, t, n, _, _ in tentativas[:4]]
    for rot, _ in GRUPOS_FE:
        r = dict(base, chave=f"fe:{rot}", rotulo=f"Religião · {rot} (%)", tabela=tab, alternativas=alt)
        r["nota"] = f"tabela {tab} “{nome[:70]}”, variável “{varn}”, período 2022 (universo da tabela; mediana geral da diferença {m:.2f} ponto)"
        for c, ov in grupo[rot].items():
            nome_m = por_codigo.get(c)
            fv = ((fichas.get(nome_m) or {}).get("fe") or {}).get(rot)
            if isinstance(fv, (int, float)):
                div, dif = comparar(fv, ov, ("pts", 1.5))
                r["comparados"] += 1
                if div:
                    r["divergentes"].append((nome_m, fv, ov, dif))
        r["divergentes"].sort(key=lambda x: -abs(x[3]))
        resultados.append(r)
    return resultados


def executar_busca(fichas, codigos_por_nome, get=requests.get):
    """Campos sem tabela fixa: procura no catálogo oficial e se ajusta à definição da ficha. Devolve (resultados, metadados)."""
    codigos = sorted(codigos_por_nome.values())
    por_codigo = {c: n for n, c in codigos_por_nome.items()}
    dump, resultados = {}, []
    try:
        todos = catalogo(get)
    except Exception as e:
        return [dict(chave=k, rotulo=k, tabela="(catálogo)", comparados=0, divergentes=[], nota=None, categorias=None,
                     motivo=f"catálogo indisponível: {type(e).__name__}") for k in ("renda_pessoa", "fe")], dump
    resultados.append(buscar_renda(fichas, codigos, por_codigo, get, todos, dump))
    resultados.extend(buscar_religiao(fichas, codigos, por_codigo, get, todos, dump))
    return resultados, dump


def executar(fichas, codigos_por_nome, get=requests.get):
    """fichas: {nome: ficha}. Devolve (resultados, metadados_usados)."""
    codigos = sorted(codigos_por_nome.values())
    por_codigo = {c: n for n, c in codigos_por_nome.items()}
    resultados, dump = [], {}
    cache_meta = {}
    for ch in CHECKS:
        r = dict(chave=ch["chave"], rotulo=ch["rotulo"], tabela=ch["tabela"], comparados=0, divergentes=[], nota=None, motivo=None, categorias=None)
        try:
            meta = cache_meta.get(ch["tabela"]) or metadados(ch["tabela"], get)
            cache_meta[ch["tabela"]] = dump[ch["tabela"]] = meta
            nivel = (meta.get("nivelTerritorial") or {}).get("Administrativo") or []
            if "N6" not in nivel:
                r["motivo"] = "a tabela não tem nível municipal (N6)"
                resultados.append(r); continue
            if ch.get("var_exata"):
                exatas = [v for v in meta.get("variaveis") or [] if sem(v.get("nome")) == ch["var_exata"]]
                var, erro = (exatas[0], None) if exatas else (None, f"variável “{ch['var_exata']}” não encontrada")
            else:
                var, erro = _escolher_variavel(meta, ch["var"], ch.get("excl", ()))
            if not var:
                r["motivo"] = erro; resultados.append(r); continue
            sel, erro = _selecao_total(meta)
            if erro:
                r["motivo"] = erro; resultados.append(r); continue
            per_ficha = None
            if ch.get("periodo_ficha"):
                alvo = fichas and next(iter(fichas.values())).get(ch["periodo_ficha"][0], {})
                per_ficha = (alvo or {}).get(ch["periodo_ficha"][1])
            per = periodo_da_tabela(meta, per_ficha)
            if ch["tabela"] != "5938" and per and str(per) != "2022":
                r["motivo"] = f"último período da tabela é {per}, não 2022 (Censo)"; resultados.append(r); continue
            r["nota"] = f"variável “{var.get('nome')}”, período {per}"
            if ch.get("razao"):
                rz = ch["razao"]
                cls = next((c for c in meta.get("classificacoes") or [] if rz["classe"] in sem(c.get("nome"))), None)
                if not cls:
                    r["motivo"] = f"classificação com “{rz['classe']}” não encontrada"; resultados.append(r); continue
                nums = [k for k in cls["categorias"] if rz["num"](sem(k["nome"]))]
                if not nums or (len(nums) > 1 and not rz.get("multi")):
                    r["motivo"] = f"categoria do numerador ambígua ou ausente: {[k['nome'] for k in nums] or 'nenhuma'}"
                    resultados.append(r); continue
                vt = valores(ch["tabela"], per, var["id"], codigos, sel, get)
                candidatas = []
                for k in nums:
                    sn = dict(sel); sn[str(cls["id"])] = str(k["id"])
                    vn = valores(ch["tabela"], per, var["id"], codigos, sn, get)
                    of = {c: 100 * vn[c] / vt[c] for c in vn if c in vt and vt[c]}
                    ds = [abs(ch["ficha"](fichas.get(por_codigo.get(c)) or {}) - v) for c, v in of.items()
                          if isinstance(ch["ficha"](fichas.get(por_codigo.get(c)) or {}), (int, float))]
                    candidatas.append((statistics.median(ds) if ds else 1e9, k["nome"], of))
                candidatas.sort(key=lambda x: x[0])
                r["categorias"] = candidatas[0][1]
                if len(candidatas) > 1:
                    r["alternativas"] = [(n, m) for m, n, _ in candidatas]
                oficial = candidatas[0][2]
            else:
                oficial = valores(ch["tabela"], per, var["id"], codigos, sel, get)
            if ch.get("derivado") and oficial:
                def _pop(cod):
                    return (fichas.get(por_codigo.get(cod)) or {}).get("populacao")
                oficial = {c: v * 1000 / _pop(c) for c, v in oficial.items() if isinstance(_pop(c), (int, float)) and _pop(c)}
                r["nota"] += " (PIB em R$ mil × 1000 ÷ população da ficha; a ficha pode usar outra base de população, por isso a tolerância é 10%)"
            if not oficial:
                r["motivo"] = "a consulta não devolveu valores"; resultados.append(r); continue
            difs = []
            for cod, ov in oficial.items():
                nome = por_codigo.get(cod)
                fv = ch["ficha"](fichas.get(nome) or {}) if nome else None
                if not isinstance(fv, (int, float)) or isinstance(fv, bool):
                    continue
                div, dif = comparar(fv, ov, ch["tol"])
                r["comparados"] += 1
                difs.append(dif)
                if div:
                    r["divergentes"].append((nome, fv, ov, dif))
            if r["comparados"] >= 20 and len(r["divergentes"]) >= 0.7 * r["comparados"]:
                sinais = [d > 0 for _, _, _, d in r["divergentes"]]
                if all(sinais) or not any(sinais):
                    r["sistematica"] = statistics.median(difs)
            r["divergentes"].sort(key=lambda x: -abs(x[3]))
        except Exception as e:  # rede, JSON, estrutura
            r["motivo"] = f"erro ao consultar: {type(e).__name__}: {str(e)[:120]}"
        resultados.append(r)
    return resultados, dump
