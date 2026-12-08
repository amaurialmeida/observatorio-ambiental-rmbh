"""Monitoramento ambiental atual por município."""
import pandas as pd
import streamlit as st

from ..metropolitano import municipios_frame, weather_rows
from ..qualidade_ar import faixa_aqi, qualidade_ar_rows


def render(*args):
    st.markdown('<div class="section-title">Monitoramento Ambiental em Tempo Real</div>', unsafe_allow_html=True)
    st.write("Leituras atuais para o recorte RMBH + Colar. Meteorologia e qualidade do ar modelada aparecem separadas de observações de estação.")
    df = municipios_frame()
    nomes = sorted(df["municipio"].tolist())
    foco = st.multiselect("Cidades monitoradas", nomes, default=["Belo Horizonte", "Sabará", "Nova Lima", "Brumadinho"])
    if not foco:
        foco = nomes
    with st.spinner("Consultando condições atuais..."):
        dados = weather_rows(foco)
        ar_rows = qualidade_ar_rows(foco)
    ar = pd.DataFrame(ar_rows)
    cols = st.columns(4)
    defaults = {"Belo Horizonte": "Qualidade do ar", "Sabará": "Temperatura", "Nova Lima": "Chuva e tempestade", "Brumadinho": "Vento"}
    for col, (cidade, indicador) in zip(cols, defaults.items()):
        with col:
            row = dados[dados["Município"] == cidade]
            ar_row = ar[ar["Município"] == cidade] if not ar.empty else pd.DataFrame()
            if indicador == "Qualidade do ar" and not ar_row.empty:
                valor = ar_row.iloc[0].get("AQI US (modelo)")
                faixa, _ = faixa_aqi(valor)
                st.metric(cidade, "N/D" if pd.isna(valor) else f"{float(valor):.0f}", f"CAMS · {faixa}")
            elif row.empty:
                st.metric(cidade, "Sem leitura")
            else:
                r = row.iloc[0]
                value = r["Temperatura (°C)"] if indicador == "Temperatura" else r["Chuva (mm)"] if indicador == "Chuva e tempestade" else r["Vento (km/h)"] if indicador == "Vento" else "N/D"
                unit = " °C" if indicador == "Temperatura" else " mm" if indicador == "Chuva e tempestade" else " km/h" if indicador == "Vento" else ""
                st.metric(cidade, f"{value:.1f}{unit}" if isinstance(value, (int, float)) and not pd.isna(value) else "N/D", indicador)
    st.markdown("### Qualidade do ar · modelo CAMS")
    st.caption("Estas concentrações são estimativas do modelo CAMS via Open-Meteo, não medições de estações. Uma futura camada OpenAQ será exibida separadamente quando houver estação próxima e cobertura validada.")
    if not ar.empty:
        st.dataframe(ar, use_container_width=True, hide_index=True)
    st.markdown("### Meteorologia atual")
    st.dataframe(dados, use_container_width=True, hide_index=True)
    st.caption("Meteorologia: Open-Meteo / modelos públicos. Qualidade do ar: CAMS global via Open-Meteo. Atualize a página para nova consulta.")
