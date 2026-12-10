"""Formulário PDF editável para as prefeituras: em branco (município à escolha) ou UM POR CIDADE (município travado).

Por que um por cidade: no formulário em branco o município é uma lista dentro do arquivo. Quem preenche uma cidade e troca a lista
para outra acaba copiando todas as respostas. No formulário por cidade o município vem preenchido e travado, o arquivo traz um
código de controle (código IBGE) e o importador recusa arquivos em que município e código não batem.
"""
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from .config import MUNICIPIOS_TODOS
from .prefeituras import ETIQUETA, SECOES, SIM_NAO

L, R = 18 * 28.35 / 10, A4[0] - 18 * 28.35 / 10   # margens ~18 mm
LARG_ROTULO = 300
X_CAMPO = L + LARG_ROTULO + 8
LARG_CAMPO = R - X_CAMPO
SEL = "Selecione"   # texto inicial das listas (a importação trata como vazio)
VERDE = (0.13, 0.36, 0.27)


def _rodape(c, pagina):
    c.setFont("Helvetica", 7.5)
    c.setFillGray(0.4)
    c.drawString(L, 24, f"Observatório Ambiental RMBH · voluntário · os valores informados serão publicados com a etiqueta “{ETIQUETA}”.")
    c.drawRightString(R, 24, f"Página {pagina}")
    c.setFillGray(0)


def _cabecalho(c, nome=None):
    y = A4[1] - 50
    c.setFillColorRGB(*VERDE)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(L, y, "Dados municipais para o painel de preparação ao El Niño 2026–2027")
    c.setFillGray(0)
    c.setFont("Helvetica", 9)
    texto = ("Preencha os campos ao lado das perguntas (no computador ou no celular, em leitor de PDF com formulário) e devolva o arquivo. "
             "Deixe em branco o que não souber: o painel mostra “—” e nunca estima valores. Informe números inteiros. "
             "O nome, o e-mail e o telefone do responsável servem só para tirar dúvidas e não são publicados. "
             "Este formulário é uma iniciativa voluntária e não substitui os canais oficiais da Defesa Civil.")
    for linha in simpleSplit(texto, "Helvetica", 9, R - L):
        y -= 12
        c.drawString(L, y, linha)
    y -= 16
    c.setFillColorRGB(0.6, 0.15, 0.1)
    c.setFont("Helvetica-Bold", 9)
    if nome:
        aviso = f"Este arquivo é só do município de {nome}. Para outro município, baixe o formulário dele; não reaproveite este."
    else:
        aviso = "Preencha UM município por arquivo. Para outro município, comece de um arquivo em branco: não troque a lista depois de preencher."
    for linha in simpleSplit(aviso, "Helvetica-Bold", 9, R - L):
        c.drawString(L, y, linha)
        y -= 12
    c.setFillGray(0)
    return y - 6


def _codigo(nome):
    return next((c for c, n in MUNICIPIOS_TODOS.items() if n == nome), None)


def pdf_formulario(nome=None):
    """Bytes do PDF. `nome` = município (formulário travado, com código de controle); None = em branco, município à escolha."""
    if nome is not None and nome not in MUNICIPIOS_TODOS.values():
        raise ValueError(f"município fora da lista dos 50: {nome}")
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"Formulário municipal · {nome or 'Observatório Ambiental RMBH'}")
    pagina = 1
    y = _cabecalho(c, nome)
    for titulo, campos in SECOES:
        if y < 130:
            _rodape(c, pagina); c.showPage(); pagina += 1; y = A4[1] - 50
        c.setFillColorRGB(*VERDE)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(L, y, titulo)
        c.setStrokeColorRGB(*VERDE); c.line(L, y - 3, R, y - 3)
        c.setFillGray(0)
        y -= 20
        for chave, rotulo, tipo in campos:
            linhas = simpleSplit(rotulo, "Helvetica", 9, LARG_ROTULO)
            altura = 40 if tipo == "longo" else 16
            if tipo == "longo":
                if y - 70 < 40:
                    _rodape(c, pagina); c.showPage(); pagina += 1; y = A4[1] - 50
                c.setFont("Helvetica", 9)
                for ln in linhas:
                    c.drawString(L, y, ln); y -= 11
                c.acroForm.textfield(name=chave, tooltip=rotulo, x=L, y=y - 56, width=R - L, height=56, borderStyle="inset",
                                     fieldFlags="multiline", fontSize=9, forceBorder=True)
                y -= 70
                continue
            bloco = max(altura, 11 * len(linhas) + 5)
            if y - bloco < 40:
                _rodape(c, pagina); c.showPage(); pagina += 1; y = A4[1] - 50
            c.setFont("Helvetica", 9)
            ty = y
            for ln in linhas:
                c.drawString(L, ty - 9, ln); ty -= 11
            topo = y
            if tipo == "municipio" and nome:
                c.acroForm.textfield(name=chave, tooltip=rotulo, value=nome, x=X_CAMPO, y=topo - 14, width=LARG_CAMPO, height=14,
                                     borderStyle="inset", fontSize=9, forceBorder=True, fieldFlags="readOnly", fillColor=None)
                # código de controle logo abaixo do município, também travado
                y -= bloco + 3
                c.setFont("Helvetica", 9)
                c.drawString(L, y - 9, "Código de controle (não altere)")
                c.acroForm.textfield(name="controle", tooltip="Código de controle", value=f"{_codigo(nome)}-{nome}", x=X_CAMPO, y=y - 14,
                                     width=LARG_CAMPO, height=14, borderStyle="inset", fontSize=9, forceBorder=True, fieldFlags="readOnly")
                topo = y
                bloco = 16
            elif tipo == "municipio":
                c.acroForm.choice(name=chave, tooltip=rotulo, value=SEL, options=[SEL] + sorted(MUNICIPIOS_TODOS.values()), x=X_CAMPO,
                                  y=topo - 14, width=LARG_CAMPO, height=14, borderStyle="inset", fontSize=9, forceBorder=True)
            elif tipo == "simnao":
                c.acroForm.choice(name=chave, tooltip=rotulo, value=SEL, options=[SEL] + SIM_NAO[1:], x=X_CAMPO, y=topo - 14, width=LARG_CAMPO,
                                  height=14, borderStyle="inset", fontSize=9, forceBorder=True)
            else:
                c.acroForm.textfield(name=chave, tooltip=rotulo, x=X_CAMPO, y=topo - 14, width=LARG_CAMPO, height=14,
                                     borderStyle="inset", fontSize=9, forceBorder=True)
            y -= bloco + 3
        y -= 8
    _rodape(c, pagina)
    c.save()
    return buf.getvalue()
