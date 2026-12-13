"""Relatório em PDF: situação de uma cidade ou das 50, com hora, fontes e aviso de limiares em validação.

Sem Streamlit aqui: recebe os dados já consultados (chuva, dengue, ar, focos, avisos) e devolve bytes do PDF.
Regra de ouro do projeto: nada é estimado. Dado ausente aparece como "sem dado"; fonte que não respondeu
aparece como "fonte indisponível", nunca como zero.
"""
from io import BytesIO

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Line, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import saude
from .alertas import por_municipio
from .recorte import recorte_de
from .risco import NIVEIS, nivel_ar, nivel_chuva, nivel_focos, tendencia, ultima_semana

AVISO_LIMIARES = ("Limiares em validação: as faixas de chuva (20, 50 e 100 mm/dia), qualidade do ar (AQI 50, 100 e 150) e focos de calor "
                  "(1, 3 e 10 em 48 h) são referências provisórias, ainda não validadas pela Defesa Civil. Não use como critério de decisão.")
AVISO_OFICIAL = ("Apoio à decisão e à pesquisa. Não substitui os avisos oficiais do INMET, do Cemaden e da Defesa Civil "
                 "(telefone 199; bombeiros 193).")
COR_NIVEL = [colors.HexColor("#cfeedd"), colors.HexColor("#fbf0b8"), colors.HexColor("#fbd2a3"), colors.HexColor("#f5aaa5")]
COR_SEM = colors.HexColor("#e5e7e9")
VERDE = colors.HexColor("#1d5c4b")


def _n(v, dec=0, un=""):
    if v is None:
        return "sem dado"
    s = f"{v:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s} {un}".strip()


def _nome_nivel(n):
    return "sem dado" if n is None else NIVEIS[n]


def situacao(nome, chuva, dengue, ar, focos, avisos):
    """Linhas de situação de UM município. `None` em uma fonte = fonte indisponível (não é zero)."""
    c = (chuva or {}).get(nome) if chuva is not None else None
    s = ultima_semana((dengue or {}).get(nome)) if dengue is not None else None
    a = (ar or {}).get(nome) if ar is not None else None
    f = (focos or {}).get(nome) if focos is not None else None
    n_chuva = nivel_chuva(c["max_dia_mm"]) if c else None
    n_den = min(max(int(s["nivel"]) - 1, 0), 3) if s else None
    n_ar = nivel_ar(a["aqi"]) if a else None
    n_foco = nivel_focos(f["n"]) if f else None
    lista = por_municipio(avisos).get(nome, []) if avisos is not None else None
    niveis = [x for x in (n_chuva, n_den, n_ar, n_foco) if x is not None]
    return {
        "chuva": c, "n_chuva": n_chuva, "dengue": s, "n_dengue": n_den, "ar": a, "n_ar": n_ar, "focos": f, "n_focos": n_foco,
        "avisos": lista, "prioridade": max(niveis) if niveis else None,
        "tendencia": tendencia((dengue or {}).get(nome)) if s else "—",
    }


def grafico_chuva(dias, largura=180 * mm, altura=52 * mm):
    """Barras da chuva diária (mm): cinza = últimos 7 dias (modelo), azul = hoje e próximos dias (previsão). dias = [(data, mm, é_previsão)]."""
    d = Drawing(largura, altura)
    g = VerticalBarChart()
    g.x, g.y, g.width, g.height = 28, 16, largura - 40, altura - 26
    g.data = [[v for _, v, _ in dias]]
    g.categoryAxis.categoryNames = [x.strftime("%d/%m") for x, _, _ in dias]
    g.categoryAxis.labels.fontName = "Helvetica"
    g.categoryAxis.labels.fontSize = 6.5
    g.categoryAxis.labels.angle = 0
    g.valueAxis.labels.fontName = "Helvetica"
    g.valueAxis.labels.fontSize = 7
    g.valueAxis.valueMin = 0
    g.valueAxis.valueMax = max(60, max(v for _, v, _ in dias) * 1.15)
    g.valueAxis.visibleGrid = True
    g.valueAxis.gridStrokeColor = colors.HexColor("#d8dedb")
    g.bars.strokeColor = None
    g.barWidth = 6
    for i, (_, _, prev) in enumerate(dias):
        g.bars[(0, i)].fillColor = colors.HexColor("#4a90c8") if prev else colors.HexColor("#9aa7ad")
    d.add(g)
    topo = g.valueAxis.valueMax
    for limite, cor in ((50, "#e08a2e"), (100, "#c0392b")):
        if limite < topo:
            y = g.y + g.height * limite / topo
            d.add(Line(g.x, y, g.x + g.width, y, strokeColor=colors.HexColor(cor), strokeDashArray=[2, 2], strokeWidth=.7))
            d.add(String(g.x + g.width - 1, y + 1.5, f"{limite} mm", fontName="Helvetica", fontSize=6.5, fillColor=colors.HexColor(cor), textAnchor="end"))
    d.add(String(0, altura - 8, "mm por dia", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#555555")))
    return d


def grafico_dengue(serie, largura=180 * mm, altura=52 * mm):
    """Linhas de casos notificados e casos estimados por semana epidemiológica. Semanas sem valor ficam sem ponto (nada é preenchido)."""
    d = Drawing(largura, altura)
    g = LinePlot()
    g.x, g.y, g.width, g.height = 34, 16, largura - 46, altura - 26
    notif = [(i, s["casos"]) for i, s in enumerate(serie) if s.get("casos") is not None]
    estim = [(i, s["casos_est"]) for i, s in enumerate(serie) if s.get("casos_est") is not None]
    dados = [lin for lin in (notif, estim) if lin]
    if not dados:
        return None
    g.data = dados
    cores = [colors.HexColor("#c0392b"), colors.HexColor("#8a6aa8")]
    todas = [y for lin in dados for _, y in lin]
    g.yValueAxis.valueMin = 0
    g.yValueAxis.valueMax = max(todas) * 1.15 or 1
    g.xValueAxis.valueMin, g.xValueAxis.valueMax = 0, max(len(serie) - 1, 1)
    g.xValueAxis.valueSteps = list(range(len(serie)))
    g.xValueAxis.labelTextFormat = lambda i: str(serie[int(i)].get("se"))[-2:] if int(i) < len(serie) and serie[int(i)].get("se") is not None else ""
    g.xValueAxis.labels.fontName = "Helvetica"
    g.xValueAxis.labels.fontSize = 6.5
    g.yValueAxis.labels.fontName = "Helvetica"
    g.yValueAxis.labels.fontSize = 7
    g.yValueAxis.visibleGrid = True
    g.yValueAxis.gridStrokeColor = colors.HexColor("#d8dedb")
    for k, lin in enumerate(dados):
        g.lines[k].strokeColor = cores[0] if lin is notif else cores[1]
        g.lines[k].strokeWidth = 1.4
        g.lines[k].symbol = None
    d.add(g)
    d.add(String(0, altura - 8, "casos por semana epidemiológica (número da semana no eixo)", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#555555")))
    x = largura - 150
    for rotulo, cor in (("notificados", cores[0]), ("estimados", cores[1])):
        d.add(Line(x, altura - 6, x + 12, altura - 6, strokeColor=cor, strokeWidth=1.4))
        d.add(String(x + 15, altura - 9, rotulo, fontName="Helvetica", fontSize=7))
        x += 62
    return d


def _estilos():
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle("t", parent=base["Title"], fontSize=17, textColor=VERDE, alignment=0, spaceAfter=2),
        "sub": ParagraphStyle("s", parent=base["Normal"], fontSize=9, textColor=colors.HexColor("#555555")),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontSize=11.5, textColor=VERDE, spaceBefore=9, spaceAfter=3),
        "n": ParagraphStyle("n", parent=base["Normal"], fontSize=9, leading=11.5),
        "pq": ParagraphStyle("pq", parent=base["Normal"], fontSize=7.8, leading=9.5, textColor=colors.HexColor("#444444")),
        "caixa": ParagraphStyle("c", parent=base["Normal"], fontSize=8.3, leading=10.5, backColor=colors.HexColor("#fff6dd"),
                                borderColor=colors.HexColor("#d9a441"), borderWidth=.6, borderPadding=5, spaceBefore=4, spaceAfter=6),
    }


def _celulas(dados, cabecalho):
    """Textos viram Paragraph, para quebrar linha dentro da célula em vez de invadir a vizinha."""
    normal = ParagraphStyle("cel", fontName="Helvetica", fontSize=8.3, leading=10)
    cab = ParagraphStyle("cab", parent=normal, fontName="Helvetica-Bold", textColor=colors.white)
    saida = []
    for i, linha in enumerate(dados):
        estilo = cab if (cabecalho and i == 0) else normal
        saida.append([Paragraph(str(c).replace("&", "&amp;").replace("<", "&lt;"), estilo) if isinstance(c, str) else c for c in linha])
    return saida


def _tabela(dados, larguras, cabecalho=True, niveis_col=None):
    t = Table(_celulas(dados, cabecalho), colWidths=larguras, repeatRows=1 if cabecalho else 0)
    est = [("FONTSIZE", (0, 0), (-1, -1), 8.5), ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#b9c4c0")),
           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if cabecalho:
        est += [("BACKGROUND", (0, 0), (-1, 0), VERDE), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    for (col, lin, nivel) in (niveis_col or []):
        est.append(("BACKGROUND", (col, lin), (col, lin), COR_SEM if nivel is None else COR_NIVEL[nivel]))
    t.setStyle(TableStyle(est))
    return t


def _rodape(c, doc):
    c.saveState()
    c.setFont("Helvetica", 7)
    c.setFillColor(colors.HexColor("#666666"))
    c.drawString(15 * mm, 9 * mm, "Observatório Ambiental RMBH · observatorio-ambiental-rmbh.streamlit.app")
    c.drawRightString(195 * mm, 9 * mm, f"Página {doc.page}")
    c.restoreState()


def _fontes(horas):
    linhas = []
    for chave, (nome, prov, _, _) in saude.FONTES.items():
        if chave == "temp" or chave in saude.SO_NA_ABA:  # não entram nestes relatórios
            continue
        h = horas.get(chave)
        ausente = "sem chave FIRMS_MAP_KEY ou fonte indisponível" if chave == "focos" else "fonte indisponível no momento da geração"
        linhas.append(f"{nome}: {prov} — {('atualizado em ' + saude.hora_br(h)) if h else ausente}")
    return linhas


def pdf_municipio(nome, ficha, chuva, dengue, ar, focos, avisos, horas, prefeitura=None, quando=None):
    """PDF de 1 a 2 páginas de um município. `horas` = {chave_da_fonte: datetime UTC do último dado bom}."""
    est = _estilos()
    quando = quando or saude.agora()
    sit = situacao(nome, chuva, dengue, ar, focos, avisos)
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=13 * mm, bottomMargin=16 * mm,
                            title=f"Relatório · {nome}", author="Observatório Ambiental RMBH")
    h = [Paragraph(f"Relatório municipal · {nome}", est["titulo"]),
         Paragraph(f"{recorte_de(nome)} · gerado em {saude.hora_br(quando)} (horário de Brasília)", est["sub"]),
         Paragraph(AVISO_LIMIARES, est["caixa"]), Paragraph("Situação agora", est["h2"])]

    c, d, a, f = sit["chuva"], sit["dengue"], sit["ar"], sit["focos"]
    linhas = [["Indicador", "Valor", "Nível", "Fonte"]]
    nivs = []

    def add(rotulo, valor, nivel, fonte):
        linhas.append([rotulo, valor, _nome_nivel(nivel), fonte])
        nivs.append((2, len(linhas) - 1, nivel))
    add("Chuva · máximo diário previsto (7 dias)", _n(c["max_dia_mm"], 1, "mm") if c else "sem dado" if chuva is not None else "fonte indisponível",
        sit["n_chuva"], "Open-Meteo (modelo)")
    if c:
        linhas.append([f"   chuva dos últimos 7 dias · previsão 7 dias", f"{_n(c['passado_mm'], 1, 'mm')} · {_n(c['previsao_mm'], 1, 'mm')}", "", ""])
    add("Dengue · última semana", (f"SE {d['se']}: {_n(d['casos'])} casos · {_n(d['inc'], 1)}/100 mil · tendência {sit['tendencia']}" if d
                                   else "sem dado" if dengue is not None else "fonte indisponível"), sit["n_dengue"], "InfoDengue (nível do próprio InfoDengue)")
    add("Qualidade do ar (AQI US)", _n(a["aqi"]) if a else "sem dado" if ar is not None else "fonte indisponível", sit["n_ar"], "Open-Meteo / CAMS (modelo)")
    add("Focos de calor · 48 h", _n(f["n"]) if f else ("0" if focos is not None else "fonte indisponível/sem chave"), sit["n_focos"], "NASA FIRMS (VIIRS)")
    h.append(_tabela(linhas, [52 * mm, 62 * mm, 20 * mm, 46 * mm], niveis_col=nivs))

    if c and c.get("dias"):
        h.append(Paragraph("Chuva diária · 7 dias passados (cinza, modelo) e próximos dias (azul, previsão)", est["h2"]))
        h.append(grafico_chuva(c["dias"]))
    serie = (dengue or {}).get(nome) if dengue is not None else None
    graf_d = grafico_dengue(serie) if serie else None
    if graf_d is not None:
        h.append(Paragraph("Dengue · últimas semanas (as mais recentes costumam ser corrigidas depois)", est["h2"]))
        h.append(graf_d)

    h.append(Paragraph("Avisos meteorológicos do INMET", est["h2"]))
    lista = sit["avisos"]
    if lista is None:
        h.append(Paragraph("Fonte indisponível no momento da geração. Isso <b>não</b> significa ausência de avisos: consulte alertas2.inmet.gov.br.", est["n"]))
    elif not lista:
        h.append(Paragraph("Nenhum aviso vigente ou futuro do INMET cobre este município no momento da consulta.", est["n"]))
    else:
        av = [["Grau", "Evento", "Início", "Fim"]]
        for x in lista:
            av.append([x["grau_nome"], (x["evento"] or "")[:60], x["inicio"].strftime("%d/%m %H:%M") if x["inicio"] else "—",
                       x["fim"].strftime("%d/%m %H:%M") if x["fim"] else "—"])
        h.append(_tabela(av, [30 * mm, 90 * mm, 30 * mm, 30 * mm]))

    h.append(Paragraph("Perfil do município (ficha)", est["h2"]))
    ficha = ficha or {}
    pares = [("População (Censo 2022)", _n(ficha.get("populacao"))), ("Área", _n(ficha.get("area_km2"), 0, "km²")),
             ("Densidade", _n(ficha.get("densidade"), 1, "hab/km²")), ("Esgoto adequado", _n(ficha.get("esgoto"), 1, "%")),
             ("Água da rede geral", _n(ficha.get("agua"), 1, "%")), ("Idade mediana", _n(ficha.get("idade_mediana"), 0, "anos")),
             ("Desastres reconhecidos", _n(ficha.get("desastres")))]
    h.append(_tabela([[k, v] for k, v in pares], [70 * mm, 110 * mm], cabecalho=False))
    h.append(Paragraph(f"Ficha atualizada em {ficha.get('atualizado_em', '—')}. Fonte e anos-base: {ficha.get('fonte', '—')}", est["pq"]))

    if prefeitura:
        h.append(Paragraph("Informado pelo município", est["h2"]))
        campos = prefeitura.get("campos", {})
        rows = [[str(k).replace("_", " "), str(v)[:120]] for k, v in campos.items() if v not in ("", None)][:14]
        if rows:
            h.append(_tabela(rows, [70 * mm, 110 * mm], cabecalho=False))
        h.append(Paragraph(f"Preenchido pela própria prefeitura em {prefeitura.get('data_preenchimento', '—')}; não verificado pelo observatório.", est["pq"]))

    h.append(Paragraph("Fontes e horários dos dados ao vivo", est["h2"]))
    for linha in _fontes(horas):
        h.append(Paragraph("• " + linha, est["pq"]))
    h.append(Spacer(1, 6))
    h.append(Paragraph(AVISO_OFICIAL, est["pq"]))
    doc.build(h, onFirstPage=_rodape, onLaterPages=_rodape)
    return buf.getvalue()


def pdf_geral(nomes, chuva, dengue, ar, focos, avisos, horas, quando=None):
    """PDF resumo de todas as cidades pedidas, ordenado por prioridade."""
    est = _estilos()
    quando = quando or saude.agora()
    sits = {n: situacao(n, chuva, dengue, ar, focos, avisos) for n in nomes}
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=12 * mm, rightMargin=12 * mm, topMargin=13 * mm, bottomMargin=16 * mm,
                            title="Relatório geral · RMBH + Colar", author="Observatório Ambiental RMBH")
    h = [Paragraph("Relatório geral · RMBH + Colar Metropolitano", est["titulo"]),
         Paragraph(f"{len(nomes)} municípios · gerado em {saude.hora_br(quando)} (horário de Brasília)", est["sub"]),
         Paragraph(AVISO_LIMIARES, est["caixa"]), Paragraph("Resumo", est["h2"])]
    cont = [sum(1 for s in sits.values() if s["prioridade"] == i) for i in range(4)]
    sem = sum(1 for s in sits.values() if s["prioridade"] is None)
    h.append(_tabela([["Baixo", "Atenção", "Alto", "Crítico", "Sem dado"], [str(x) for x in cont] + [str(sem)]],
                     [36 * mm] * 5, niveis_col=[(0, 1, 0), (1, 1, 1), (2, 1, 2), (3, 1, 3), (4, 1, None)]))
    h.append(Paragraph("Prioridade = o maior entre os níveis de chuva, dengue, ar e focos. Não é um índice composto validado.", est["pq"]))
    if avisos is not None:
        mapa = por_municipio(avisos)
        com = sum(1 for n in nomes if mapa.get(n))
        h.append(Paragraph(f"Avisos do INMET: {com} de {len(nomes)} cidades com aviso vigente ou futuro.", est["n"]))
    else:
        h.append(Paragraph("Avisos do INMET: fonte indisponível no momento da geração (não significa ausência de avisos).", est["n"]))

    h.append(Paragraph("Cidades por prioridade", est["h2"]))
    ordem = sorted(nomes, key=lambda n: (-(sits[n]["prioridade"] if sits[n]["prioridade"] is not None else -1), n))
    linhas = [["Município", "Prioridade", "Chuva máx. (mm)", "Dengue (casos)", "Nível dengue", "AQI", "Focos 48 h", "Avisos"]]
    nivs = []
    for n in ordem:
        s = sits[n]
        i = len(linhas)
        nav = "—" if s["avisos"] is None else str(len(s["avisos"]))
        linhas.append([n, _nome_nivel(s["prioridade"]), _n(s["chuva"]["max_dia_mm"], 0) if s["chuva"] else "—",
                       _n(s["dengue"]["casos"]) if s["dengue"] else "—", _nome_nivel(s["n_dengue"]) if s["dengue"] else "—",
                       _n(s["ar"]["aqi"]) if s["ar"] else "—", _n(s["focos"]["n"]) if s["focos"] else ("0" if focos is not None else "—"), nav])
        nivs.append((1, i, s["prioridade"]))
    h.append(_tabela(linhas, [42 * mm, 18 * mm, 26 * mm, 24 * mm, 24 * mm, 14 * mm, 20 * mm, 16 * mm], niveis_col=nivs))
    h.append(Paragraph("“—” = sem dado desta fonte (nada foi estimado). Chuva = maior chuva diária prevista nos próximos 7 dias.", est["pq"]))
    h.append(Paragraph("Fontes e horários dos dados ao vivo", est["h2"]))
    for linha in _fontes(horas):
        h.append(Paragraph("• " + linha, est["pq"]))
    h.append(Spacer(1, 6))
    h.append(Paragraph(AVISO_OFICIAL, est["pq"]))
    doc.build(h, onFirstPage=_rodape, onLaterPages=_rodape)
    return buf.getvalue()


def prioritarias(nomes, chuva, dengue, ar, focos, avisos, minimo=2):
    """Nomes das cidades com prioridade >= minimo (2 = Alto, 3 = Crítico), da mais alta para a mais baixa."""
    sits = {n: situacao(n, chuva, dengue, ar, focos, avisos)["prioridade"] for n in nomes}
    return sorted((n for n, p in sits.items() if p is not None and p >= minimo), key=lambda n: (-sits[n], n))


def pdf_prioritarias(nomes, ficha_de, chuva, dengue, ar, focos, avisos, horas, prefeituras=None, quando=None):
    """Resumo das cidades em Alto ou Crítico + uma ou duas páginas por cidade, tudo em um único PDF."""
    from pypdf import PdfReader, PdfWriter
    quando = quando or saude.agora()
    alvo = prioritarias(nomes, chuva, dengue, ar, focos, avisos)
    if not alvo:
        return None, []
    partes = [pdf_geral(alvo, chuva, dengue, ar, focos, avisos, horas, quando)]
    for n in alvo:
        partes.append(pdf_municipio(n, ficha_de(n), chuva, dengue, ar, focos, avisos, horas,
                                    prefeitura=(prefeituras or {}).get(n), quando=quando))
    saida = PdfWriter()
    for b in partes:
        for pagina in PdfReader(BytesIO(b)).pages:
            saida.add_page(pagina)
    buf = BytesIO()
    saida.write(buf)
    return buf.getvalue(), alvo


def _motivos(s):
    """Por que a cidade está neste nível: só as fontes com nível Alto ou Crítico."""
    m = []
    if s["n_chuva"] is not None and s["n_chuva"] >= 2:
        m.append(f"chuva prevista {_n(s['chuva']['max_dia_mm'], 0)} mm/dia")
    if s["n_dengue"] is not None and s["n_dengue"] >= 2:
        m.append(f"dengue {_nome_nivel(s['n_dengue']).lower()}")
    if s["n_ar"] is not None and s["n_ar"] >= 2:
        m.append(f"qualidade do ar AQI {_n(s['ar']['aqi'])}")
    if s["n_focos"] is not None and s["n_focos"] >= 2:
        m.append(f"{_n(s['focos']['n'])} focos de calor em 48 h")
    return "; ".join(m) or "—"


def pdf_resumo_diario(nomes, chuva, dengue, ar, focos, avisos, horas, mudanca=None, quando=None):
    """Resumo diário de 1 a 2 páginas, para ler em poucos minutos: o que mudou, quem exige atenção, avisos e chuva.

    mudanca = saída de historico.mudancas (dia anterior, dia atual, subiram, desceram) ou None quando não há dois dias de registro."""
    est = _estilos()
    quando = quando or saude.agora()
    sits = {n: situacao(n, chuva, dengue, ar, focos, avisos) for n in nomes}
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=13 * mm, bottomMargin=16 * mm,
                            title="Resumo diário · RMBH + Colar", author="Observatório Ambiental RMBH")
    h = [Paragraph("Resumo diário · RMBH + Colar Metropolitano", est["titulo"]),
         Paragraph(f"{len(nomes)} municípios · gerado em {saude.hora_br(quando)} (horário de Brasília)", est["sub"]),
         Paragraph(AVISO_LIMIARES, est["caixa"])]

    cont = [sum(1 for s in sits.values() if s["prioridade"] == i) for i in range(4)]
    sem = sum(1 for s in sits.values() if s["prioridade"] is None)
    h.append(Paragraph("Panorama", est["h2"]))
    h.append(_tabela([["Baixo", "Atenção", "Alto", "Crítico", "Sem dado"], [str(x) for x in cont] + [str(sem)]],
                     [36 * mm] * 5, niveis_col=[(0, 1, 0), (1, 1, 1), (2, 1, 2), (3, 1, 3), (4, 1, None)]))
    h.append(Paragraph("Prioridade = o maior entre os níveis de chuva, dengue, ar e focos. Não é um índice composto validado.", est["pq"]))

    h.append(Paragraph("O que mudou desde o registro anterior", est["h2"]))
    if not mudanca:
        h.append(Paragraph("Ainda não há dois dias de registro no histórico para comparar.", est["n"]))
    else:
        ant, atu, sobe, desce = mudanca
        h.append(Paragraph(f"Comparação entre {ant.strftime('%d/%m/%Y')} e {atu.strftime('%d/%m/%Y')} (só cidades com dado nos dois dias).", est["pq"]))
        if not sobe and not desce:
            h.append(Paragraph("Nenhuma cidade mudou de nível.", est["n"]))
        for titulo, lista in (("Subiram de nível", sobe), ("Desceram de nível", desce)):
            if lista:
                h.append(Paragraph(f"<b>{titulo}:</b> " + "; ".join(f"{m} ({_nome_nivel(a)} → {_nome_nivel(b)})" for m, a, b in lista[:15]), est["n"]))

    alvo = sorted((n for n in nomes if (sits[n]["prioridade"] or 0) >= 2), key=lambda n: (-sits[n]["prioridade"], n))
    h.append(Paragraph("Cidades que exigem atenção (Alto ou Crítico)", est["h2"]))
    if not alvo:
        h.append(Paragraph("Nenhuma cidade em Alto ou Crítico com os dados disponíveis." if sem < len(nomes) else "Sem dados suficientes das fontes para classificar.", est["n"]))
    else:
        linhas = [["Município", "Nível", "Por quê"]]
        nivs = []
        for n in alvo:
            nivs.append((1, len(linhas), sits[n]["prioridade"]))
            linhas.append([n, _nome_nivel(sits[n]["prioridade"]), _motivos(sits[n])])
        h.append(_tabela(linhas, [42 * mm, 24 * mm, 116 * mm], niveis_col=nivs))

    h.append(Paragraph("Avisos do INMET", est["h2"]))
    if avisos is None:
        h.append(Paragraph("Fonte indisponível no momento da geração. Isso não significa ausência de avisos: consulte o INMET.", est["n"]))
    else:
        mapa = por_municipio(avisos)
        com = [(n, mapa[n]) for n in nomes if mapa.get(n)]
        if not com:
            h.append(Paragraph("Nenhuma das cidades tem aviso vigente ou futuro no momento da consulta.", est["n"]))
        else:
            h.append(Paragraph(f"{len(com)} de {len(nomes)} cidades com aviso vigente ou futuro. Maior grau por cidade:", est["pq"]))
            linhas = [["Município", "Maior aviso", "Quando"]]
            for n, lst in sorted(com, key=lambda x: (-x[1][0]["grau"], x[0]))[:25]:
                a = lst[0]
                linhas.append([n, f"{a['evento']} ({a['grau_nome']})", "agora" if a["quando"] == "hoje" else "próximos dias"])
            h.append(_tabela(linhas, [42 * mm, 108 * mm, 32 * mm]))
            if len(com) > 25:
                h.append(Paragraph(f"+ {len(com) - 25} cidade(s) com aviso, não listadas aqui.", est["pq"]))

    h.append(Paragraph("Maiores chuvas previstas (7 dias)", est["h2"]))
    top = sorted((n for n in nomes if sits[n]["chuva"]), key=lambda n: -sits[n]["chuva"]["max_dia_mm"])[:8]
    if not top:
        h.append(Paragraph("Previsão de chuva indisponível no momento da geração.", est["n"]))
    else:
        h.append(_tabela([["Município", "Maior chuva diária (mm)", "Nível"]] +
                         [[n, _n(sits[n]["chuva"]["max_dia_mm"], 0), _nome_nivel(sits[n]["n_chuva"])] for n in top],
                         [60 * mm, 50 * mm, 32 * mm], niveis_col=[(2, i + 1, sits[n]["n_chuva"]) for i, n in enumerate(top)]))

    h.append(Paragraph("Fontes e horários dos dados ao vivo", est["h2"]))
    for linha in _fontes(horas):
        h.append(Paragraph("• " + linha, est["pq"]))
    h.append(Spacer(1, 6))
    h.append(Paragraph("Este documento não traz dados pessoais de cidadãos: só números agregados por município de fontes públicas.", est["pq"]))
    h.append(Paragraph(AVISO_OFICIAL, est["pq"]))
    doc.build(h, onFirstPage=_rodape, onLaterPages=_rodape)
    return buf.getvalue()
