"""Mostra um PDF dentro da página (sem baixar), como imagens das páginas. Funciona em qualquer navegador, inclusive no celular.

Usa o pypdfium2. Se ele faltar ou o PDF não abrir, devolve lista vazia e a página mostra só o botão de baixar.
"""
import io


def paginas_png(pdf_bytes, escala=1.7, max_paginas=12):
    """[bytes PNG] de cada página (até max_paginas). Lista vazia se não for possível."""
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(pdf_bytes)
        saida = []
        for i in range(min(len(pdf), max_paginas)):
            img = pdf[i].render(scale=escala).to_pil()
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
            saida.append(buf.getvalue())
        return saida
    except Exception:
        return []
