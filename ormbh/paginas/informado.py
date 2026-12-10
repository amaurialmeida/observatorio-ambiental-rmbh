"""Página: dados informados pelos próprios municípios (formulário PDF), com a etiqueta fixa."""
import pandas as pd
import streamlit as st

from .. import formulario
from ..config import MUNICIPIOS_TODOS
from ..fichas import slug
from ..prefeituras import ETIQUETA, ROTULOS, SECOES, carregar_todos
from ..recorte import recorte_de



@st.cache_data(show_spinner=False)
def _pdf(nome):
    return formulario.pdf_formulario(nome)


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
        alvo = st.selectbox("Formulário da cidade", sorted(MUNICIPIOS_TODOS.values()), key="informado_form_cidade")
        st.download_button(f"Baixar o formulário de {alvo} (PDF editável)", _pdf(alvo), f"formulario_{slug(alvo)}.pdf",
                           "application/pdf", icon=":material/download:", key="informado_baixar_cidade")
        st.caption("Cada cidade tem o seu arquivo, com o município travado. Não reaproveite o arquivo de uma cidade para outra: "
                   "o painel recusa arquivos alterados e avisa quando duas cidades têm respostas copiadas. "
                   "Nome, e-mail e telefone de quem preenche não são publicados.")
        with st.expander("Formulário em branco (município escolhido dentro do arquivo)"):
            st.caption("Menos seguro: ao trocar o município no mesmo arquivo, as respostas continuam lá. Use um arquivo em branco novo por cidade.")
            st.download_button("Baixar o formulário em branco", _pdf(None), "formulario_municipio.pdf", "application/pdf",
                               key="informado_baixar_branco")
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
        st.dataframe(pd.DataFrame(linhas), width="stretch", hide_index=True)
    nome = st.selectbox("Ver o formulário de", sorted(regs))
    _mostrar(regs[nome])
