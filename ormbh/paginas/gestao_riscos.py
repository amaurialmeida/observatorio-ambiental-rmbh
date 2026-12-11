"""
ORMBH-IA | Gestão de Riscos
Módulo Streamlit independente.

IMPORTANTE:
- Os registros criados nesta primeira versão ficam em st.session_state.
  Eles não são persistidos entre sessões/usuários nem substituem um banco de dados.
- A classificação é uma matriz preliminar configurável (probabilidade x impacto),
  não é metodologia oficial de Defesa Civil e não emite alertas.
- Não são criados eventos fictícios: o painel começa vazio até receber registros.
"""

from datetime import date, datetime
from io import StringIO

import pandas as pd
import plotly.express as px
import streamlit as st

from ormbh.config import MUNICIPIOS_TODOS, COORDENADAS_MUNICIPIOS


# ---------------------------------------------------------------------
# Configuração e domínio
# ---------------------------------------------------------------------

CHAVES_SESSION = "ormbh_gestao_riscos_registros"

TIPOS_RISCO = [
    "Alagamento / inundação",
    "Enxurrada",
    "Deslizamento / movimento de massa",
    "Tempestade / vendaval",
    "Granizo",
    "Descarga atmosférica",
    "Seca / estiagem",
    "Incêndio / foco de calor",
    "Risco tecnológico",
    "Outro",
]

PROBABILIDADES = {
    "1 - Rara": 1,
    "2 - Improvável": 2,
    "3 - Possível": 3,
    "4 - Provável": 4,
    "5 - Muito provável": 5,
}

IMPACTOS = {
    "1 - Insignificante": 1,
    "2 - Pequeno": 2,
    "3 - Moderado": 3,
    "4 - Grave": 4,
    "5 - Muito grave": 5,
}

STATUS = [
    "Em monitoramento",
    "Em avaliação",
    "Ação necessária",
    "Controlado",
    "Encerrado",
]


def _municipios_disponiveis():
    """Obtém os nomes dos municípios sem presumir o formato dos códigos IBGE."""
    try:
        nomes = list(MUNICIPIOS_TODOS.values())
    except AttributeError:
        nomes = list(MUNICIPIOS_TODOS)

    nomes = [str(nome) for nome in nomes if nome]
    return sorted(set(nomes))


def _nivel_risco(pontuacao: int) -> str:
    """Faixas de triagem do ORMBH-IA; não equivalem a classificação oficial."""
    if pontuacao >= 17:
        return "Muito alto"
    if pontuacao >= 10:
        return "Alto"
    if pontuacao >= 5:
        return "Moderado"
    return "Baixo"


def _cor_risco(nivel: str) -> str:
    return {
        "Muito alto": "#991B1B",
        "Alto": "#DC2626",
        "Moderado": "#D97706",
        "Baixo": "#16A34A",
    }.get(nivel, "#64748B")


def _inicializar_registros():
    if CHAVES_SESSION not in st.session_state:
        st.session_state[CHAVES_SESSION] = []


def _coordenadas_municipio(nome: str):
    coordenada = COORDENADAS_MUNICIPIOS.get(nome)
    if not coordenada:
        return None, None
    try:
        return float(coordenada[0]), float(coordenada[1])
    except (TypeError, ValueError, IndexError):
        return None, None


def _preparar_dataframe(registros):
    colunas = [
        "id", "data", "municipio", "tipo_risco", "probabilidade",
        "impacto", "pontuacao", "nivel", "status", "descricao",
        "fonte", "latitude", "longitude",
    ]
    if not registros:
        return pd.DataFrame(columns=colunas)

    df = pd.DataFrame(registros)
    for coluna in colunas:
        if coluna not in df.columns:
            df[coluna] = None
    return df[colunas]


# ---------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------

def pagina_gestao_riscos(municipio_selecionado: str = None):
    """Renderiza a aba Gestão de Riscos do ORMBH-IA."""

    _inicializar_registros()
    municipios = _municipios_disponiveis()

    st.subheader("Gestão de Riscos")
    st.caption(
        "Cadastro, triagem e acompanhamento preliminar de riscos nos "
        "municípios da RMBH e do Colar Metropolitano."
    )

    st.info(
        "Esta é uma ferramenta de organização e triagem territorial. "
        "As pontuações são avaliações preliminares informadas pelo usuário; "
        "não representam alertas oficiais, laudos técnicos ou confirmação de risco."
    )

    registros = st.session_state[CHAVES_SESSION]
    df = _preparar_dataframe(registros)

    # Filtros
    c1, c2 = st.columns(2)
    with c1:
        opcoes_municipio = ["Todos os municípios"] + municipios
        indice = 0
        if municipio_selecionado in municipios:
            indice = opcoes_municipio.index(municipio_selecionado)
        filtro_municipio = st.selectbox(
            "Município",
            opcoes_municipio,
            index=indice,
            key="gr_filtro_municipio",
        )
    with c2:
        niveis = ["Todos os níveis", "Muito alto", "Alto", "Moderado", "Baixo"]
        filtro_nivel = st.selectbox(
            "Nível preliminar",
            niveis,
            key="gr_filtro_nivel",
        )

    df_filtrado = df.copy()
    if filtro_municipio != "Todos os municípios":
        df_filtrado = df_filtrado[
            df_filtrado["municipio"] == filtro_municipio
        ]
    if filtro_nivel != "Todos os níveis":
        df_filtrado = df_filtrado[df_filtrado["nivel"] == filtro_nivel]

    # Indicadores
    total = len(df_filtrado)
    muito_altos = int((df_filtrado["nivel"] == "Muito alto").sum()) if total else 0
    altos = int((df_filtrado["nivel"] == "Alto").sum()) if total else 0
    em_aberto = int(
        (~df_filtrado["status"].isin(["Controlado", "Encerrado"])).sum()
    ) if total else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Registros no filtro", total)
    m2.metric("Muito altos", muito_altos)
    m3.metric("Altos", altos)
    m4.metric("Em acompanhamento", em_aberto)

    st.divider()

    # Cadastro
    with st.expander("＋ Registrar / avaliar um risco", expanded=(total == 0)):
        with st.form("form_gestao_riscos", clear_on_submit=True):
            f1, f2 = st.columns(2)
            with f1:
                data_registro = st.date_input("Data da avaliação", value=date.today())
                municipio = st.selectbox(
                    "Município",
                    municipios,
                    index=municipios.index(municipio_selecionado)
                    if municipio_selecionado in municipios else 0,
                )
                tipo_risco = st.selectbox("Tipo de risco", TIPOS_RISCO)
                probabilidade_label = st.selectbox(
                    "Probabilidade estimada",
                    list(PROBABILIDADES.keys()),
                    index=2,
                    help="Avaliação qualitativa preliminar, não previsão meteorológica.",
                )
            with f2:
                impacto_label = st.selectbox(
                    "Impacto potencial",
                    list(IMPACTOS.keys()),
                    index=2,
                    help="Considere pessoas, moradias, serviços e infraestrutura expostos.",
                )
                status = st.selectbox("Situação", STATUS)
                fonte = st.text_input(
                    "Fonte / referência",
                    placeholder="Ex.: Defesa Civil municipal, boletim, vistoria, notícia...",
                )

            descricao = st.text_area(
                "Descrição e evidências",
                placeholder=(
                    "Descreva o local, a situação observada, pessoas ou estruturas "
                    "potencialmente expostas e a referência utilizada."
                ),
                height=100,
            )

            enviar = st.form_submit_button(
                "Salvar avaliação",
                type="primary",
                use_container_width=True,
            )

            if enviar:
                if not descricao.strip():
                    st.error("Informe uma descrição para registrar a avaliação.")
                else:
                    prob = PROBABILIDADES[probabilidade_label]
                    impacto = IMPACTOS[impacto_label]
                    pontuacao = prob * impacto
                    lat, lon = _coordenadas_municipio(municipio)

                    novo_registro = {
                        "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
                        "data": data_registro.isoformat(),
                        "municipio": municipio,
                        "tipo_risco": tipo_risco,
                        "probabilidade": prob,
                        "impacto": impacto,
                        "pontuacao": pontuacao,
                        "nivel": _nivel_risco(pontuacao),
                        "status": status,
                        "descricao": descricao.strip(),
                        "fonte": fonte.strip() or "Não informada",
                        "latitude": lat,
                        "longitude": lon,
                    }
                    st.session_state[CHAVES_SESSION].append(novo_registro)
                    st.success(
                        f"Avaliação registrada. Nível preliminar: "
                        f"{_nivel_risco(pontuacao)} ({pontuacao}/25)."
                    )
                    st.rerun()

    # Atualiza o dataframe após possível cadastro
    df = _preparar_dataframe(st.session_state[CHAVES_SESSION])
    df_filtrado = df.copy()
    if filtro_municipio != "Todos os municípios":
        df_filtrado = df_filtrado[
            df_filtrado["municipio"] == filtro_municipio
        ]
    if filtro_nivel != "Todos os níveis":
        df_filtrado = df_filtrado[df_filtrado["nivel"] == filtro_nivel]

    if df_filtrado.empty:
        st.warning(
            "Ainda não há avaliações registradas para os filtros selecionados. "
            "Cadastre uma avaliação ou altere os filtros."
        )
        st.caption(
            "Os registros desta versão ficam apenas na sessão atual do Streamlit. "
            "A persistência em banco de dados será uma etapa posterior."
        )
        return

    # Gráficos
    st.markdown("#### Distribuição por nível preliminar")
    contagem = (
        df_filtrado["nivel"]
        .value_counts()
        .reindex(["Muito alto", "Alto", "Moderado", "Baixo"], fill_value=0)
        .rename_axis("nivel")
        .reset_index(name="registros")
    )
    fig = px.bar(
        contagem,
        x="nivel",
        y="registros",
        color="nivel",
        color_discrete_map={
            "Muito alto": "#991B1B",
            "Alto": "#DC2626",
            "Moderado": "#D97706",
            "Baixo": "#16A34A",
        },
        text="registros",
        labels={"nivel": "Nível preliminar", "registros": "Registros"},
    )
    fig.update_layout(
        showlegend=False,
        height=330,
        margin=dict(l=15, r=15, t=25, b=15),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Mapa dos registros com coordenadas municipais aproximadas
    mapa = df_filtrado.dropna(subset=["latitude", "longitude"]).copy()
    if not mapa.empty:
        st.markdown("#### Distribuição territorial dos registros")
        mapa["tamanho"] = 12
        st.map(
            mapa,
            latitude="latitude",
            longitude="longitude",
            size="tamanho",
            color="#DC2626",
            zoom=6,
        )
        st.caption(
            "Os pontos usam coordenadas de referência municipais; não representam "
            "a localização exata da ocorrência ou da área de risco."
        )

    # Tabela
    st.markdown("#### Registro de avaliações")
    tabela = df_filtrado.sort_values(
        ["pontuacao", "data"], ascending=[False, False]
    ).copy()
    tabela["pontuacao"] = tabela["pontuacao"].astype(int).astype(str) + "/25"
    st.dataframe(
        tabela[
            [
                "data", "municipio", "tipo_risco", "nivel",
                "pontuacao", "status", "fonte", "descricao",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )

    # Exportação
    csv = df_filtrado.drop(columns=["latitude", "longitude"], errors="ignore").to_csv(
        index=False, sep=";", encoding="utf-8-sig"
    )
    st.download_button(
        "Baixar registros filtrados (CSV)",
        data=csv,
        file_name="ormbh_gestao_riscos.csv",
        mime="text/csv",
        use_container_width=True,
    )

    st.caption(
        "Matriz utilizada nesta versão: probabilidade (1–5) × impacto (1–5). "
        "Faixas: 1–4 baixo; 5–9 moderado; 10–16 alto; 17–25 muito alto. "
        "Faixas internas de triagem do projeto, sujeitas a revisão técnica."
    )
