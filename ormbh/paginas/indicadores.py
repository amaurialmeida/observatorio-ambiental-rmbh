"""Página: Indicadores Municipais."""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from ..metropolitano import weather_rows


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):
    st.markdown('<div class="section-title">Indicadores Municipais</div>', unsafe_allow_html=True)
    st.write("Indicadores econômicos oficiais do IBGE/SIDRA, combinados com a leitura meteorológica atual do Open-Meteo.")
    dados = dados_ibge.copy()
    if municipio_selecionado not in ("Toda a RMBH", "Toda a RMBH + Colar"):
        dados = dados[dados["municipio"] == municipio_selecionado]

    campos_economia = {
        "Agropecuária": "vab_agropecuaria_mil_reais",
        "Indústria": "vab_industria_mil_reais",
        "Serviços": "vab_servicos_mil_reais",
        "Administração pública": "vab_administracao_mil_reais",
    }
    for coluna in ["populacao_2022", "pib_total_mil_reais", *campos_economia.values()]:
        if coluna in dados:
            dados[coluna] = pd.to_numeric(dados[coluna], errors="coerce")
    tabela = dados.copy()
    tabela = tabela.rename(columns={c: c.replace("_mil_reais", " (R$ mil)") for c in campos_economia.values()})
    tabela = tabela.replace({np.nan: "N/D"})
    st.markdown("### Perfil populacional e econômico")
    st.dataframe(tabela, use_container_width=True, hide_index=True)

    st.markdown("### De onde vêm os VAB")
    st.info("VAB significa Valor Adicionado Bruto. Os quatro campos são variáveis da tabela 5938 — PIB dos Municípios, no SIDRA/IBGE, período 2021 (último ano com valores numéricos desses componentes na API), em R$ mil: agropecuária (513), indústria (517), administração pública (525) e serviços (6575). O PIB total permanece em 2023. N/D significa que o SIDRA não retornou um valor para o município ou que a consulta estava indisponível; o aplicativo não preenche lacunas com estimativas.")
    if erros_ibge:
        with st.expander("Consultas oficiais que precisam ser reprocessadas"):
            for erro in erros_ibge:
                st.write(erro)

    if len(dados) > 1:
        grafico = dados.dropna(subset=["pib_total_mil_reais"]).sort_values("pib_total_mil_reais", ascending=True)
        if not grafico.empty:
            fig = px.bar(grafico, x="pib_total_mil_reais", y="municipio", orientation="h", title="PIB municipal — 2023 (R$ mil)", labels={"pib_total_mil_reais": "PIB (R$ mil)", "municipio": "Município"})
            fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", font_color="#26372e")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Composição econômica")
    if len(dados) == 1:
        linha = dados.iloc[0]
        valores = [{"Setor": nome, "Valor (R$ mil)": linha.get(coluna)} for nome, coluna in campos_economia.items() if pd.notna(linha.get(coluna)) and linha.get(coluna) > 0]
        if valores:
            st.plotly_chart(px.pie(pd.DataFrame(valores), names="Setor", values="Valor (R$ mil)", hole=.55), use_container_width=True)
        else:
            st.warning("Não há valores VAB disponíveis para compor o gráfico deste município.")

    with st.expander("Lente Mapas de calor · temperatura real"):
        clima = weather_rows([municipio_selecionado] if municipio_selecionado not in ("Toda a RMBH", "Toda a RMBH + Colar") else None)
        st.write("As cores são calculadas somente a partir das temperaturas observadas: azul para a menor, amarelo no meio e vermelho para a maior. Não é um índice inventado de calor.")
        temps = pd.to_numeric(clima["Temperatura (°C)"], errors="coerce")
        st.dataframe(clima[["Município", "Temperatura (°C)", "Condição", "Atualizado"]].sort_values("Temperatura (°C)", ascending=False, na_position="last"), use_container_width=True, hide_index=True)
        if pd.notna(temps.min()) and pd.notna(temps.max()):
            st.caption(f"Faixa observada agora: {temps.min():.1f}–{temps.max():.1f} °C · Open-Meteo.")

    st.caption("Fontes: IBGE/SIDRA, tabela 5938 (PIB 2023 e VAB 2021) e tabela 4709 (Censo 2022); meteorologia: Open-Meteo.")
