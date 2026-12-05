"""Monitoramento ambiental atual por município."""
import streamlit as st

from ..metropolitano import municipios_frame, weather_rows


def render(*args):
    st.markdown('<div class="section-title">Monitoramento Ambiental em Tempo Real</div>', unsafe_allow_html=True)
    st.write("Leituras meteorológicas atuais para o recorte RMBH + Colar. A qualidade do ar fica preparada para receber uma estação oficial quando a fonte for definida; temperatura, chuva, vento e condição vêm do Open-Meteo.")
    df = municipios_frame()
    nomes = sorted(df["municipio"].tolist())
    foco = st.multiselect("Cidades monitoradas", nomes, default=["Belo Horizonte", "Sabará", "Nova Lima", "Brumadinho"])
    if not foco:
        foco = nomes
    with st.spinner("Consultando condições atuais..."):
        dados = weather_rows(foco)
    cols = st.columns(4)
    defaults = {"Belo Horizonte": "Qualidade do ar", "Sabará": "Temperatura", "Nova Lima": "Chuva e tempestade", "Brumadinho": "Vento"}
    for col, (cidade, indicador) in zip(cols, defaults.items()):
        row = dados[dados["Município"] == cidade]
        with col:
            if row.empty:
                st.metric(cidade, "Sem leitura")
            else:
                r = row.iloc[0]
                value = r["Temperatura (°C)"] if indicador == "Temperatura" else r["Chuva (mm)"] if indicador == "Chuva e tempestade" else r["Vento (km/h)"] if indicador == "Vento" else "N/D"
                unit = " °C" if indicador == "Temperatura" else " mm" if indicador == "Chuva e tempestade" else " km/h" if indicador == "Vento" else ""
                st.metric(cidade, f"{value:.1f}{unit}" if isinstance(value, (int, float)) else value, indicador)
    st.markdown("### Tabela de leituras")
    st.dataframe(dados, use_container_width=True, hide_index=True)
    st.caption("Fonte meteorológica: Open-Meteo / modelos públicos. Atualize a página para nova consulta. Qualidade do ar permanece sem dado até a conexão com uma estação oficial, para evitar inferência.")
