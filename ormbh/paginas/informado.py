"""Página: dados informados pelos próprios municípios (formulário PDF), com a etiqueta fixa."""
from pathlib import Path

import pandas as pd
import streamlit as st

from ..config import MUNICIPIOS_TODOS
from ..prefeituras import ETIQUETA, ROTULOS, SECOES, carregar_todos
from ..recorte import recorte_de

PDF = Path(__file__).resolve().parent.parent.parent / "docs" / "formulario_municipio.pdf"
_SELO = f'<span style="background:#e3f1ea;color:#1f5c45;border:1px solid #9cc9b4;border-radius:10px;padding:2px 9px;font-size:12px;font-weight:600">🏷️ {ETIQUETA}</span>'


def _mostrar(reg):
    campos = reg["campos"]
    cabeca = " · ".join(x for x in (campos.get("orgao"), campos.get("cargo")) if x)
    st.markdown(f"{_SELO}", unsafe_allow_html=True)
    st.caption(f"{cabeca or 'Órgão não informado'} · preenchido em {campos.get('data_preenchimento', '—')} · "
               "valores declarados pela prefeitura, sem verificação independente.")
    for titulo, lista in SECOES[1:]:
        itens = [(rot, campos[ch]) for ch, rot, _ in lista if ch in campos]
        if not itens:
            continue
        with st.container(border=True):
            st.markdown(f"**{titulo}**")
            for rot, v in itens:
                st.markdown(f"- {rot}: **{v:,}**".replace(",", ".") if isinstance(v, int) else f"- {rot}: **{v}**")


def render(*_args):
    st.markdown('<div class="section-title">🏷️ Informado pelo município</div>', unsafe_allow_html=True)
    st.caption("Dados que só a prefeitura tem (abrigos, equipe, equipamentos, planos, ocorrências), preenchidos pelo próprio município "
               "em formulário PDF. Nada aqui é estimado pelo painel.")
    regs = carregar_todos()
    c1, c2 = st.columns([1, 2])
    c1.metric("Municípios que responderam", f"{len(regs)} de {len(MUNICIPIOS_TODOS)}")
    with c2:
        if PDF.exists():
            st.download_button("⬇️ Baixar o formulário em branco (PDF editável)", PDF.read_bytes(), "formulario_municipio.pdf",
                               "application/pdf")
        st.caption("Envie o formulário à Defesa Civil municipal. Nome, e-mail e telefone de quem preenche não são publicados.")
    if not regs:
        st.info("Nenhum município enviou o formulário ainda. Quando chegarem, os valores aparecem aqui com a etiqueta "
                f"“{ETIQUETA}”.")
        return

    chaves = ["abrigos_n", "abrigos_capacidade", "equipe_total", "viaturas", "pluviometros", "sirenes", "plano_contingencia",
              "plano_contingencia_ano", "areas_risco_n", "pessoas_area_risco", "oc_alagamentos", "oc_deslizamentos"]
    linhas = []
    for nome in sorted(regs):
        cp = regs[nome]["campos"]
        linha = {"Município": nome, "Recorte": recorte_de(nome)}
        for ch in chaves:
            linha[ROTULOS[ch].split("(")[0].strip()] = cp.get(ch)
        linhas.append(linha)
    with st.expander(f"Tabela comparativa ({len(linhas)} municípios) · {ETIQUETA}", expanded=True):
        st.dataframe(pd.DataFrame(linhas), use_container_width=True, hide_index=True)
    nome = st.selectbox("Ver o formulário de", sorted(regs))
    _mostrar(regs[nome])
