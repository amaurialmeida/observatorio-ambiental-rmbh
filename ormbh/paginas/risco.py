"""Página: Painel de Risco (chuva + dengue por município, com a estrutura da ficha ao lado)."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .. import saude
from ..fichas import carregar_ficha
from ..recorte import nomes_do_recorte, recorte_de, seletor_recorte
from ..risco import SELOS, aviso_limiares, estilo_niveis, chuva_cache, com_reserva, dengue_cache, nivel_chuva, tendencia, ultima_semana


def _hora(dt):
    if dt is None:
        return "—"
    return saude.hora_br(dt)


def _selo(n):
    return SELOS[n] if n is not None else "—"


def _tabela(chuva, dengue, nomes):
    linhas = []
    for nome in nomes:
        c = (chuva or {}).get(nome)
        s = ultima_semana((dengue or {}).get(nome))
        n_chuva = nivel_chuva(c["max_dia_mm"]) if c else None
        n_den = min(max(int(s["nivel"]) - 1, 0), 3) if s else None
        niveis = [x for x in (n_chuva, n_den) if x is not None]
        ficha = carregar_ficha(nome) or {}
        linhas.append({
            "Município": nome,
            "Recorte": recorte_de(nome),
            "_prio": max(niveis) if niveis else -1,
            "Prioridade": _selo(max(niveis)) if niveis else "sem dados",
            "Chuva 7 dias passados (mm)": c["passado_mm"] if c else None,
            "Previsão 7 dias (mm)": c["previsao_mm"] if c else None,
            "Máx. diário previsto (mm)": c["max_dia_mm"] if c else None,
            "Nível chuva": _selo(n_chuva),
            "Dengue · semana": str(s["se"]) if s and s.get("se") is not None else None,
            "Casos": s["casos"] if s else None,
            "Incidência /100 mil": s["inc"] if s else None,
            "Nível dengue": _selo(n_den),
            "Tendência": tendencia((dengue or {}).get(nome)) if s else "—",
            "Esgoto adequado (%)": ficha.get("esgoto"),
            "Desastres reconhecidos": ficha.get("desastres"),
        })
    df = pd.DataFrame(linhas).sort_values(["_prio", "Máx. diário previsto (mm)"], ascending=[False, False])
    return df


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):
    st.markdown('<div class="section-title">🛡️ Painel de Risco · El Niño 2026–2027</div>', unsafe_allow_html=True)
    st.caption("Chuva (previsão de modelo) e dengue (casos notificados) das 50 cidades (34 da RMBH e 16 do Colar), junto com indicadores "
               "estruturais das fichas. Indicativo para apoio à decisão. O alerta oficial é o do INMET, do Cemaden "
               "e da Defesa Civil.")

    aviso_limiares()
    chuva, quando_chuva, reserva_chuva = com_reserva("chuva", chuva_cache)
    dengue, quando_den, reserva_den = com_reserva("dengue", dengue_cache)
    if chuva is None:
        st.warning("Previsão de chuva indisponível agora (Open-Meteo não respondeu). Nenhum valor foi estimado.")
    elif reserva_chuva:
        st.warning(f"Open-Meteo não respondeu. Mostrando o último resultado, de {_hora(quando_chuva)}.")
    if dengue is None:
        st.warning("Dados de dengue indisponíveis agora (InfoDengue não respondeu). Nenhum valor foi estimado.")
    elif reserva_den:
        st.warning(f"InfoDengue não respondeu. Mostrando o último resultado, de {_hora(quando_den)}.")

    filtro = seletor_recorte("recorte_risco")
    nomes = nomes_do_recorte(filtro)
    df = _tabela(chuva, dengue, nomes)

    altas = int((df["_prio"] >= 2).sum())
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Cidades em nível Alto ou Crítico", altas)
    if chuva:
        no_recorte = {n: v for n, v in chuva.items() if n in nomes} or chuva
        top = max(no_recorte.items(), key=lambda kv: kv[1]["max_dia_mm"])
        k2.metric("Maior chuva diária prevista", f"{top[1]['max_dia_mm']:.0f} mm", top[0], delta_color="off", delta_arrow="off")
    else:
        k2.metric("Maior chuva diária prevista", "—")
    if dengue:
        semanas = [ultima_semana(s) for n, s in dengue.items() if n in nomes]
        total = sum(s["casos"] for s in semanas if s and s["casos"] is not None)
        k3.metric(f"Casos de dengue na última semana ({len(nomes)} cidades)", f"{total:,.0f}".replace(",", "."))
        k4.metric("Cidades com dengue em nível Laranja ou Vermelho",
                  int((df["Nível dengue"].isin([SELOS[2], SELOS[3]])).sum()))
    else:
        k3.metric("Casos de dengue na última semana", "—")
        k4.metric("Cidades com dengue em nível Laranja ou Vermelho", "—")

    st.markdown("#### Cidades por prioridade")
    st.dataframe(estilo_niveis(df.drop(columns=["_prio"]), ["Prioridade", "Nível chuva", "Nível dengue"]),
                 hide_index=True, width="stretch", height=460)
    st.caption(f"Chuva atualizada em {_hora(quando_chuva)} · Dengue atualizada em {_hora(quando_den)} · "
               "Esgoto e desastres vêm das fichas (dados fixos, ver ano e fonte em cada ficha).")

    padrao = municipio_selecionado if municipio_selecionado in nomes else df.iloc[0]["Município"]
    nome = st.selectbox("Detalhe do município", nomes, index=nomes.index(padrao), key=f"risco_municipio_{filtro}")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Chuva diária (mm)")
        c = (chuva or {}).get(nome)
        if c:
            dias = [d for d, _, _ in c["dias"]]
            fig = go.Figure(go.Bar(x=dias, y=[v for _, v, _ in c["dias"]],
                                   marker_color=["#4a90c8" if prev else "#9aa7ad" for _, _, prev in c["dias"]]))
            fig.add_hline(y=50, line_dash="dot", annotation_text="50 mm", line_color="#e08a2e")
            fig.add_hline(y=100, line_dash="dot", annotation_text="100 mm", line_color="#c0392b")
            fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), showlegend=False, yaxis_title="mm")
            st.plotly_chart(fig, width="stretch")
            st.caption("Cinza: últimos 7 dias (modelo). Azul: hoje e os próximos 6 dias (previsão).")
        else:
            st.info("Sem dados de chuva para este município agora.")
    with c2:
        st.markdown("##### Dengue por semana epidemiológica")
        serie = (dengue or {}).get(nome)
        if serie:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=[s["inicio"] for s in serie], y=[s["casos"] for s in serie],
                                     mode="lines+markers", name="Casos notificados", line=dict(color="#c0392b")))
            fig.add_trace(go.Scatter(x=[s["inicio"] for s in serie], y=[s["casos_est"] for s in serie],
                                     mode="lines", name="Casos estimados", line=dict(color="#8a6aa8", dash="dot")))
            fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=-0.2))
            st.plotly_chart(fig, width="stretch")
            st.caption("As semanas mais recentes costumam ser corrigidas depois, por atraso de notificação.")
        else:
            st.info("Sem dados de dengue para este município agora.")

    ficha = carregar_ficha(nome) or {}
    partes = []
    if ficha.get("esgoto") is not None:
        partes.append(f"Esgoto adequado: **{ficha['esgoto']}%**")
    if ficha.get("agua") is not None:
        partes.append(f"Água da rede: **{ficha['agua']}%**")
    if ficha.get("idade_mediana") is not None:
        partes.append(f"Idade mediana: **{ficha['idade_mediana']} anos**")
    if ficha.get("desastres") is not None:
        partes.append(f"Desastres reconhecidos: **{ficha['desastres']}**")
    if partes:
        st.markdown(" · ".join(partes))

    with st.expander("Fontes, critérios e limites"):
        st.markdown(
            "- **Chuva:** Open-Meteo (modelo de previsão, não é medição de pluviômetro). Ponto: sede do município.\n"
            "- **Nível de chuva:** pela maior chuva diária prevista nos próximos 7 dias: Atenção a partir de 20 mm, "
            "Alto a partir de 50 mm, Crítico a partir de 100 mm. Referência aproximada, inspirada nos limites de chuva "
            "intensa do INMET. Não substitui o alerta oficial.\n"
            "- **Dengue:** InfoDengue (Fiocruz/FGV), por semana epidemiológica. O nível é o do próprio InfoDengue "
            "(verde, amarelo, laranja, vermelho).\n"
            "- **Prioridade:** o maior entre o nível de chuva e o de dengue. Não é um índice composto validado.\n"
            "- **Esgoto e desastres:** das fichas municipais (dados fixos, ainda em verificação).\n"
            "- Falta ainda: chuva medida (Cemaden), alertas vigentes, população em área de risco e capacidade da "
            "Defesa Civil."
        )
