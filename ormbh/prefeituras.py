"""Dados que só a prefeitura tem, informados pelo próprio município (formulário PDF editável).

Fonte única dos campos: o PDF (scripts/gerar_formulario.py), a importação (scripts/importar_formularios.py)
e a página "Informado pelo município" usam esta mesma lista, então os nomes dos campos nunca divergem.

Privacidade: nome, e-mail e telefone de quem preencheu NÃO são guardados no repositório (que é público).
Só o órgão/setor, o cargo e a data de preenchimento entram no arquivo JSON.
"""
import json
from pathlib import Path

from .config import MUNICIPIOS_TODOS
from .fichas import slug

PASTA = Path(__file__).resolve().parent.parent / "data" / "prefeituras"
ETIQUETA = "Informado pelo município"
SIM_NAO = ["", "Sim", "Não", "Em elaboração"]

# (chave, rótulo, tipo)  tipo: texto | inteiro | simnao | data | longo
SECOES = [
    ("1. Identificação", [
        ("municipio", "Município", "municipio"),
        ("orgao", "Órgão/setor que preenche (ex.: COMDEC, Secretaria de Obras)", "texto"),
        ("cargo", "Cargo de quem preenche", "texto"),
        ("data_preenchimento", "Data de preenchimento (dd/mm/aaaa)", "data"),
        ("nome_responsavel", "Nome do responsável (não será publicado)", "privado"),
        ("contato", "E-mail ou telefone para dúvidas (não será publicado)", "privado"),
    ]),
    ("2. Defesa Civil municipal", [
        ("tem_comdec", "Existe Defesa Civil municipal (COMDEC) estruturada?", "simnao"),
        ("equipe_total", "Nº de pessoas na equipe", "inteiro"),
        ("plantao_24h", "Há plantão 24 horas?", "simnao"),
        ("cadastrados_sms", "Nº de pessoas cadastradas no SMS 40199 (se souber)", "inteiro"),
    ]),
    ("3. Abrigos", [
        ("abrigos_n", "Nº de abrigos/pontos de apoio previstos", "inteiro"),
        ("abrigos_capacidade", "Capacidade total (pessoas)", "inteiro"),
        ("abrigos_acessiveis", "Nº de abrigos com acessibilidade", "inteiro"),
        ("abrigos_pet", "Algum abrigo aceita animais de estimação?", "simnao"),
    ]),
    ("4. Equipamentos e recursos", [
        ("viaturas", "Nº de viaturas disponíveis para resposta", "inteiro"),
        ("barcos", "Nº de barcos/botes", "inteiro"),
        ("geradores", "Nº de geradores", "inteiro"),
        ("maquinas_pesadas", "Nº de máquinas pesadas (retroescavadeiras, caminhões)", "inteiro"),
        ("pluviometros", "Nº de pluviômetros automáticos (Cemaden ou próprios)", "inteiro"),
        ("sirenes", "Nº de sirenes de alerta", "inteiro"),
    ]),
    ("5. Planos e mapeamentos", [
        ("plano_contingencia", "Existe Plano de Contingência (Proteção e Defesa Civil)?", "simnao"),
        ("plano_contingencia_ano", "Ano da última atualização do plano", "inteiro"),
        ("mapeamento_risco", "Existe mapeamento de áreas de risco (SGB/CPRM ou próprio)?", "simnao"),
        ("plano_el_nino", "Há plano ou ação específica para El Niño 2026–2027?", "simnao"),
    ]),
    ("6. Áreas de risco", [
        ("areas_risco_n", "Nº de áreas/setores de risco mapeados", "inteiro"),
        ("pessoas_area_risco", "Nº estimado de pessoas em área de risco", "inteiro"),
        ("areas_risco_ano", "Ano do mapeamento", "inteiro"),
    ]),
    ("7. Ocorrências nos últimos 3 anos (total)", [
        ("oc_alagamentos", "Alagamentos/inundações (nº de ocorrências)", "inteiro"),
        ("oc_deslizamentos", "Deslizamentos (nº de ocorrências)", "inteiro"),
        ("oc_desabrigados", "Pessoas desabrigadas", "inteiro"),
        ("oc_desalojados", "Pessoas desalojadas", "inteiro"),
        ("oc_decreto", "Houve decreto de situação de emergência ou calamidade?", "simnao"),
    ]),
    ("8. Observações", [
        ("observacoes", "Observações (o que o painel deveria saber e não sabe)", "longo"),
    ]),
]

PRIVADOS = {c for _, campos in SECOES for c, _, t in campos if t == "privado"}
ROTULOS = {c: r for _, campos in SECOES for c, r, _ in campos}
TIPOS = {c: t for _, campos in SECOES for c, _, t in campos}


def _inteiro(v):
    """'1.200', ' 35 ', '1200 pessoas' → 1200; vazio ou ilegível → None."""
    t = "".join(ch for ch in str(v) if ch.isdigit())
    return int(t) if t else None


def limpar_valor(chave, valor):
    """Normaliza um valor lido do PDF. Devolve None quando vazio."""
    if valor is None:
        return None
    t = str(valor).strip()
    if not t or t in ("/Off", "Off"):
        return None
    tipo = TIPOS.get(chave)
    if tipo == "inteiro":
        return _inteiro(t)
    if tipo == "simnao":
        return t if t in SIM_NAO[1:] else None
    return t


def montar_registro(valores):
    """{campo: valor bruto} (lido do PDF) → registro público (sem dados pessoais). None se o município for inválido."""
    nome = str(valores.get("municipio") or "").strip()
    if nome not in MUNICIPIOS_TODOS.values():
        return None
    campos = {}
    for chave in ROTULOS:
        if chave in PRIVADOS or chave == "municipio":
            continue
        v = limpar_valor(chave, valores.get(chave))
        if v is not None:
            campos[chave] = v
    return {"municipio": nome, "origem": "formulário PDF", "etiqueta": ETIQUETA, "campos": campos}


def carregar_todos():
    """{nome do município: registro}. Arquivos ilegíveis são ignorados."""
    saida = {}
    if not PASTA.exists():
        return saida
    for arq in sorted(PASTA.glob("*.json")):
        try:
            reg = json.loads(arq.read_text(encoding="utf-8"))
            if reg.get("municipio") in MUNICIPIOS_TODOS.values() and isinstance(reg.get("campos"), dict):
                saida[reg["municipio"]] = reg
        except Exception:
            continue
    return saida


def caminho(nome):
    return PASTA / f"{slug(nome)}.json"


# ---------- proteção contra cópia de uma cidade em outra ----------
IDENTIFICACAO = {"municipio", "orgao", "cargo", "data_preenchimento", "nome_responsavel", "contato", "observacoes"}


def validar_controle(valores):
    """Formulário por cidade traz o campo `controle` ("<código IBGE>-<município>"). Devolve (ok, motivo).
    Sem o campo (formulário em branco) vale, mas sem a garantia; com o campo, município e código precisam bater."""
    controle = str(valores.get("controle") or "").strip()
    if not controle:
        return True, "sem código de controle (formulário em branco): confira se não é cópia de outra cidade"
    nome = str(valores.get("municipio") or "").strip()
    codigo = next((c for c, n in MUNICIPIOS_TODOS.items() if n == nome), None)
    if codigo is None or controle != f"{codigo}-{nome}":
        return False, f"o município “{nome}” não bate com o código de controle “{controle}” (arquivo alterado ou copiado de outra cidade)"
    return True, ""


def semelhanca(reg_a, reg_b, minimo=5):
    """Fração dos campos numéricos/sim-não preenchidos que são idênticos nos dois registros (0 a 1).
    Só vale a partir de `minimo` campos em comum, para não acusar cidades que preencheram quase nada."""
    a = {k: v for k, v in reg_a["campos"].items() if k not in IDENTIFICACAO}
    b = {k: v for k, v in reg_b["campos"].items() if k not in IDENTIFICACAO}
    comuns = [k for k in a if k in b]
    if len(comuns) < minimo:
        return 0.0
    iguais = sum(1 for k in comuns if a[k] == b[k])
    return iguais / len(comuns)


def possiveis_copias(registros, limite=0.8):
    """[(município A, município B, fração)] para pares de registros muito parecidos."""
    nomes = sorted(registros)
    achados = []
    for i, x in enumerate(nomes):
        for y in nomes[i + 1:]:
            s = semelhanca(registros[x], registros[y])
            if s >= limite:
                achados.append((x, y, round(s, 2)))
    return achados
