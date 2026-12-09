"""Auditoria das fichas municipais: coerência interna, limites plausíveis, valores fora do padrão do conjunto
e comparação com o valor oficial já baixado em data/auto/ (IBGE, SIDRA).

O que isto PROVA: que um número é impossível, contraditório ou destoa dos outros 49.
O que NÃO prova: que um número "plausível" esteja certo. Só a fonte original confirma (Terra Brasilis/Almanaque, Censo, MapBiomas…).
Gravidades: ERRO (contradição ou impossível), CONFERIR (destoa do conjunto), INFO (campo ausente).
"""
import math
import statistics

CAMPOS_NUM = ["renda_pessoa", "superior", "alfabetizacao", "esgoto", "agua", "idade_mediana", "idhm",
              "floresta_perdida_pct", "pib_per_capita", "densidade", "empregos_formais", "populacao"]
LOG = {"pib_per_capita", "densidade", "empregos_formais", "populacao"}
PERCENTUAIS = ["superior", "alfabetizacao", "esgoto", "agua", "indigenas", "quilombolas", "floresta_perdida_pct"]
FAIXAS = {"renda_pessoa": (300, 8000), "idade_mediana": (15, 60), "idhm": (0.3, 1.0), "pib_per_capita": (3000, 2_000_000),
          "alfabetizacao": (60, 100), "agua": (30, 100), "esgoto": (0, 100)}
OBRIGATORIOS = ["populacao", "area_km2", "densidade", "empregos_formais", "renda_pessoa", "superior", "alfabetizacao", "esgoto",
                "agua", "idade_mediana", "idhm", "desastres", "pib_per_capita", "fe", "cobertura", "economia", "ocupacoes"]
IMPRESSAO_DIGITAL = ["renda_pessoa", "superior", "alfabetizacao", "esgoto", "agua", "idade_mediana", "idhm", "pib_per_capita"]


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _soma(d):
    vs = [_num(v) for v in (d or {}).values()]
    vs = [v for v in vs if v is not None]
    return (sum(vs), len(vs)) if vs else (None, 0)


def estatisticas(fichas):
    """Mediana e MAD de cada campo numérico no conjunto (log para campos muito assimétricos)."""
    est = {}
    for c in CAMPOS_NUM:
        vs = [_num(f.get(c)) for f in fichas.values()]
        vs = [math.log10(v) if c in LOG else v for v in vs if v is not None and v > 0]
        if len(vs) >= 8:
            med = statistics.median(vs)
            mad = statistics.median(abs(v - med) for v in vs) or 1e-9
            est[c] = (med, mad)
    return est


def auditar(nome, f, auto, est):
    """Lista de (gravidade, campo, mensagem) para uma ficha."""
    a = []
    add = lambda g, c, m: a.append((g, c, m))  # noqa: E731

    for c in OBRIGATORIOS:
        if f.get(c) in (None, "", {}, []):
            add("INFO", c, "campo ausente")

    # --- coerência interna
    pop, area, dens = _num(f.get("populacao")), _num(f.get("area_km2")), _num(f.get("densidade"))
    if pop and area and dens:
        lo, hi = pop / (area + 0.5), pop / max(area - 0.5, 0.1)
        if not (lo * 0.985 <= dens <= hi * 1.015):
            add("ERRO", "densidade", f"densidade {dens} não bate com população/área ({pop:,.0f}/{area} = {pop / area:.1f} hab/km²)".replace(",", "."))
    for nome_soma, minimo, maximo in (("fe", 95, 100.8), ("economia", 95, 100.8), ("cobertura", 0, 100.8)):
        s, n = _soma(f.get(nome_soma))
        if s is not None and not (minimo <= s <= maximo):
            add("ERRO", nome_soma, f"soma das {n} categorias = {s:.1f}% (esperado entre {minimo}% e {maximo}%)")
    s, _ = _soma(f.get("cobertura"))
    if s is not None and 0 < s < 70:
        add("CONFERIR", "cobertura", f"as categorias somam só {s:.1f}%: faltam categorias ou há valor digitado errado")
    emp, oc = _num(f.get("empregos_formais")), f.get("ocupacoes") or []
    if emp and oc:
        soma_n = sum(_num(o[1]) or 0 for o in oc if len(o) > 1)
        if soma_n > emp * 1.02:
            add("ERRO", "ocupacoes", f"ocupações somam {soma_n:,.0f}, mais que os empregos formais ({emp:,.0f})".replace(",", "."))
        for o in oc:
            if len(o) > 2 and _num(o[1]) and _num(o[2]) and abs(o[1] / emp * 100 - o[2]) > 1.5:
                add("CONFERIR", "ocupacoes", f"“{o[0]}”: {o[1]:,.0f} de {emp:,.0f} = {o[1] / emp * 100:.1f}%, ficha diz {o[2]}%".replace(",", "."))
    en, itens = _num((f.get("rendimentos") or {}).get("energia_mw")), f.get("energia_mw") or {}
    s, _ = _soma(itens)
    if en and s and s > en * 1.05 + 1:
        add("CONFERIR", "energia_mw", f"os consumidores somam {s:.0f} MW, acima do total {en:.0f} MW")
    if _num(f.get("desastres")) is not None and (f["desastres"] < 0 or f["desastres"] != int(f["desastres"])):
        add("ERRO", "desastres", f"valor inválido: {f['desastres']}")

    # --- limites plausíveis
    for c in PERCENTUAIS:
        v = _num(f.get(c))
        if v is not None and not (0 <= v <= 100):
            add("ERRO", c, f"{v} fora de 0–100 %")
    for c, (lo, hi) in FAIXAS.items():
        v = _num(f.get(c))
        if v is not None and not (lo <= v <= hi):
            add("ERRO" if c in PERCENTUAIS or c == "idhm" else "CONFERIR", c, f"{v} fora do intervalo plausível ({lo}–{hi})")

    # --- destoa do conjunto (4 desvios absolutos medianos)
    for c, (med, mad) in est.items():
        v = _num(f.get(c))
        if v is None or v <= 0:
            continue
        x = math.log10(v) if c in LOG else v
        piso = {"idhm": 0.012, "alfabetizacao": 0.8, "agua": 1.5}.get(c, 0)
        escala = max(mad * 1.4826, piso, 1e-9)
        if abs(x - med) > 4 * escala:
            tip = 10 ** med if c in LOG else med
            add("CONFERIR", c, f"{v:,.4g} destoa dos outros municípios (mediana do conjunto ≈ {tip:,.4g})".replace(",", " "))

    # --- contra o oficial baixado (IBGE · SIDRA)
    campos = (auto or {}).get("campos") or {}
    po = (campos.get("populacao") or {}).get("valor")
    if po and pop and abs(po - pop) / po > 0.005:
        add("ERRO", "populacao", f"ficha {pop:,.0f} × IBGE Censo 2022 {po:,.0f}".replace(",", "."))
    eo, ef = (campos.get("economia") or {}).get("valor") or {}, f.get("economia") or {}
    for s_ in eo:
        if s_ in ef and abs(ef[s_] - eo[s_]) > 0.5:
            add("ERRO", "economia", f"{s_}: ficha {ef[s_]}% × IBGE (VA 2023) {eo[s_]}%")
    if not campos:
        add("INFO", "oficial", "sem dados oficiais em data/auto (rode o workflow “Atualizar dados oficiais”)")
    return a


def impressoes_repetidas(fichas):
    """Municípios com os mesmos valores nos campos-chave: típico de cópia de uma ficha por cima de outra."""
    vistos, rep = {}, []
    for nome, f in fichas.items():
        chave = tuple(f.get(c) for c in IMPRESSAO_DIGITAL)
        if sum(v is not None for v in chave) < 5:
            continue
        if chave in vistos:
            rep.append((vistos[chave], nome))
        else:
            vistos[chave] = nome
    return rep
