"""Gestão de Riscos: regras do registro manual de avaliações (sem Streamlit, para poder testar).

Princípios
- Os registros vivem só na sessão de quem os criou: nada é gravado no servidor nem no repositório público.
- Dados pessoais (e-mail, telefone, CPF) são recusados; endereço exato gera aviso. Descreva o local pelo bairro ou pela referência.
- A pontuação é probabilidade × impacto (1–25). Ela é recalculada sempre que um CSV é importado: nunca se confia no arquivo.
- A matriz é uma triagem interna do projeto, não metodologia oficial da Defesa Civil.
"""
import csv
import io
import re
import uuid
from datetime import date, timedelta

TIPOS_RISCO = [
    "Alagamento / inundação", "Enxurrada", "Deslizamento / movimento de massa", "Tempestade / vendaval", "Granizo",
    "Descarga atmosférica", "Seca / estiagem", "Incêndio / foco de calor", "Risco tecnológico", "Outro",
]
PROBABILIDADES = {"1 - Rara": 1, "2 - Improvável": 2, "3 - Possível": 3, "4 - Provável": 4, "5 - Muito provável": 5}
IMPACTOS = {"1 - Insignificante": 1, "2 - Pequeno": 2, "3 - Moderado": 3, "4 - Grave": 4, "5 - Muito grave": 5}
STATUS = ["Em monitoramento", "Em avaliação", "Ação necessária", "Controlado", "Encerrado"]
ENCERRADOS = ("Controlado", "Encerrado")
NIVEIS = ["Baixo", "Moderado", "Alto", "Muito alto"]
CORES = {"Muito alto": "#991B1B", "Alto": "#DC2626", "Moderado": "#D97706", "Baixo": "#16A34A"}
COLUNAS = ["id", "data", "municipio", "tipo_risco", "probabilidade", "impacto", "pontuacao", "nivel", "status",
           "descricao", "acao", "fonte", "revisar_em"]
MAX_REGISTROS = 500
MAX_TEXTO = 1200
PRAZO_REVISAO_DIAS = 7


def nivel(pontuacao):
    """Faixas de triagem: 1–4 baixo; 5–9 moderado; 10–16 alto; 17–25 muito alto."""
    if pontuacao >= 17:
        return "Muito alto"
    if pontuacao >= 10:
        return "Alto"
    if pontuacao >= 5:
        return "Moderado"
    return "Baixo"


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_CPF = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
_FONE = re.compile(r"(?<!\d)(?:\+?55\s?)?\(?\d{2}\)?[\s.-]?9?\d{4}[\s.-]?\d{4}(?!\d)")
_ENDERECO = re.compile(r"\b(rua|r\.|avenida|av\.|travessa|alameda|rodovia|beco|estrada)\s+[^\n;]{2,40}?[,\s]+(?:n[ºo.]?\s*)?\d{1,5}\b", re.I)


def dados_pessoais(texto):
    """Tipos de dado pessoal achados no texto (bloqueiam o registro): e-mail, CPF, telefone."""
    t = str(texto or "")
    achou = []
    if _EMAIL.search(t):
        achou.append("e-mail")
    if _CPF.search(t):
        achou.append("CPF")
    if _FONE.search(t.replace(" ", " ")) and "CPF" not in achou:
        achou.append("telefone")
    return achou


def tem_endereco_exato(texto):
    return bool(_ENDERECO.search(str(texto or "")))


def novo_registro(hoje, municipio, tipo, prob_rotulo, impacto_rotulo, status, descricao, acao="", fonte=""):
    """Dict do registro, ou levanta ValueError com a mensagem para mostrar ao usuário."""
    descricao, acao, fonte = (str(x or "").strip() for x in (descricao, acao, fonte))
    if not descricao:
        raise ValueError("Informe uma descrição para registrar a avaliação.")
    for rotulo, texto in (("descrição", descricao), ("ação recomendada", acao), ("fonte", fonte)):
        achou = dados_pessoais(texto)
        if achou:
            raise ValueError(f"A {rotulo} parece conter {', '.join(achou)}. Retire dados pessoais: descreva o local pelo bairro ou por uma referência.")
        if len(texto) > MAX_TEXTO:
            raise ValueError(f"A {rotulo} passou de {MAX_TEXTO} caracteres.")
    p, i = PROBABILIDADES[prob_rotulo], IMPACTOS[impacto_rotulo]
    return {"id": uuid.uuid4().hex[:8], "data": hoje.isoformat(), "municipio": municipio, "tipo_risco": tipo,
            "probabilidade": p, "impacto": i, "pontuacao": p * i, "nivel": nivel(p * i), "status": status,
            "descricao": descricao, "acao": acao, "fonte": fonte or "Não informada",
            "revisar_em": (hoje + timedelta(days=PRAZO_REVISAO_DIAS)).isoformat()}


def precisa_revisar(reg, hoje):
    if reg.get("status") in ENCERRADOS:
        return False
    try:
        return date.fromisoformat(str(reg.get("revisar_em"))) <= hoje
    except ValueError:
        return True


def ordenar(registros):
    """Abertos primeiro, depois pontuação maior, depois o mais recente."""
    return sorted(registros, key=lambda r: (r["status"] in ENCERRADOS, -int(r["pontuacao"]), str(r["data"])), reverse=False)


def matriz(registros, abertos_apenas=True):
    """Contagem 5×5: linha = impacto 5..1 (de cima para baixo), coluna = probabilidade 1..5."""
    m = [[0] * 5 for _ in range(5)]
    for r in registros:
        if abertos_apenas and r["status"] in ENCERRADOS:
            continue
        m[5 - int(r["impacto"])][int(r["probabilidade"]) - 1] += 1
    return m


def por_municipio(registros):
    """{município: (nº de abertos, pior nível entre os abertos)}; encerrados e controlados não contam."""
    saida = {}
    for r in registros:
        if r["status"] in ENCERRADOS:
            continue
        n, pior = saida.get(r["municipio"], (0, "Baixo"))
        saida[r["municipio"]] = (n + 1, max(pior, r["nivel"], key=NIVEIS.index))
    return saida


# ---------- CSV (a única forma de guardar os registros entre sessões) ----------
def _seguro(v):
    """Evita que o Excel execute uma célula que comece com = + - @ (injeção de fórmula)."""
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def para_csv(registros):
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\n")
    w.writerow(COLUNAS)
    for r in registros:
        w.writerow([_seguro(r.get(c)) for c in COLUNAS])
    return "﻿" + buf.getvalue()


def de_csv(texto, municipios_validos, hoje):
    """(registros válidos, [avisos]). Recalcula pontuação e nível; descarta linhas inválidas e diz por quê."""
    avisos, saida = [], []
    texto = str(texto).lstrip("﻿")
    if len(texto) > 2_000_000:
        return [], ["O arquivo é grande demais."]
    leitor = csv.DictReader(io.StringIO(texto), delimiter=";")
    faltam = [c for c in ("data", "municipio", "tipo_risco", "probabilidade", "impacto", "status", "descricao") if c not in (leitor.fieldnames or [])]
    if faltam:
        return [], [f"O arquivo não parece ser um CSV desta página (faltam as colunas: {', '.join(faltam)})."]
    vistos = set()
    for n, linha in enumerate(leitor, start=2):
        if len(saida) >= MAX_REGISTROS:
            avisos.append(f"Só os primeiros {MAX_REGISTROS} registros foram lidos.")
            break
        limpo = {k: (v[1:] if isinstance(v, str) and v.startswith("'") else v) for k, v in linha.items() if k}
        try:
            p, i = int(limpo["probabilidade"]), int(limpo["impacto"])
            if not (1 <= p <= 5 and 1 <= i <= 5):
                raise ValueError
            if limpo["municipio"] not in municipios_validos or limpo["tipo_risco"] not in TIPOS_RISCO or limpo["status"] not in STATUS:
                raise ValueError
            date.fromisoformat(limpo["data"])
        except (ValueError, KeyError, TypeError):
            avisos.append(f"Linha {n} ignorada: valor inválido.")
            continue
        textos = [str(limpo.get(c) or "") for c in ("descricao", "acao", "fonte")]
        if any(dados_pessoais(t) for t in textos):
            avisos.append(f"Linha {n} ignorada: contém dado pessoal (e-mail, CPF ou telefone).")
            continue
        rid = (limpo.get("id") or "")[:8]
        if not re.fullmatch(r"[0-9a-f]{8}", rid) or rid in vistos:
            rid = uuid.uuid4().hex[:8]
        vistos.add(rid)
        try:
            revisar = date.fromisoformat(limpo.get("revisar_em") or "").isoformat()
        except ValueError:
            revisar = (hoje + timedelta(days=PRAZO_REVISAO_DIAS)).isoformat()
        saida.append({"id": rid, "data": limpo["data"], "municipio": limpo["municipio"], "tipo_risco": limpo["tipo_risco"],
                      "probabilidade": p, "impacto": i, "pontuacao": p * i, "nivel": nivel(p * i), "status": limpo["status"],
                      "descricao": textos[0][:MAX_TEXTO], "acao": textos[1][:MAX_TEXTO], "fonte": (textos[2] or "Não informada")[:MAX_TEXTO],
                      "revisar_em": revisar})
    return saida, avisos


def aplicar_edicoes(registros, edicoes, hoje):
    """edicoes = {id: {"status": ..., "acao": ..., "revisar_em": ..., "remover": bool}}. Devolve a nova lista."""
    nova = []
    for r in registros:
        e = edicoes.get(r["id"])
        if not e:
            nova.append(r)
            continue
        if e.get("remover"):
            continue
        r = dict(r)
        if e.get("status") in STATUS:
            r["status"] = e["status"]
        if "acao" in e and not dados_pessoais(e["acao"]) and len(str(e["acao"])) <= MAX_TEXTO:
            r["acao"] = str(e["acao"] or "")
        try:
            if e.get("revisar_em"):
                r["revisar_em"] = date.fromisoformat(str(e["revisar_em"])[:10]).isoformat()
        except ValueError:
            pass
        nova.append(r)
    return nova
