"""Gera o formulário PDF editável para as prefeituras (docs/formulario_municipio.pdf).

Uso (na raiz do repositório):  python scripts/gerar_formulario.py
Requer: reportlab (pip install reportlab). Não é necessário para o app, só para gerar o PDF.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.utils import simpleSplit  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

from ormbh.config import MUNICIPIOS_TODOS  # noqa: E402
from ormbh.prefeituras import ETIQUETA, SECOES, SIM_NAO  # noqa: E402

SAIDA = RAIZ / "docs" / "formulario_municipio.pdf"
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


def _cabecalho(c):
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
    return y - 14


def gerar():
    SAIDA.parent.mkdir(exist_ok=True)
    c = canvas.Canvas(str(SAIDA), pagesize=A4)
    c.setTitle("Formulário municipal · Observatório Ambiental RMBH")
    pagina = 1
    y = _cabecalho(c)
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
            if tipo == "municipio":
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
    print("gerado:", SAIDA)


if __name__ == "__main__":
    gerar()
