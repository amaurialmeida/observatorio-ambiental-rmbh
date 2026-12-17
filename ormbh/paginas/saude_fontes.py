"""Página: Saúde das fontes (o que está respondendo, quando foi a última atualização de cada dado)."""
import pandas as pd
import streamlit as st

from .. import saude

# Cor da célula "Estado" (sem emoji colorido, que não aparece no Chrome do Windows 10)
COR_ESTADO = {"ok": "#4caf50", "reserva": "#f08c32", "falha": "#cd302c", "sem_consulta": "#cbd5e1"}


def render(*args):
    st.markdown('<div class="section-title">Saúde das fontes · última atualização</div>', unsafe_allow_html=True)
    st.write("Mostra, para cada fonte ao vivo, se a última consulta funcionou e quando. Todas as horas estão no horário de Brasília. "
             "Quando uma fonte não responde, o painel usa o último resultado bom (com a hora) ou mostra “indisponível”. Nada é estimado.")

    if st.button("Testar as fontes agora", icon=":material/refresh:", key="saude_testar"):
        with st.spinner("Consultando cada fonte (uma consulta mínima por fonte)..."):
            st.session_state["saude_teste"] = saude.testar_fontes()
    teste = {t["chave"]: t for t in st.session_state.get("saude_teste", [])}

    linhas = []
    for chave, (nome, provedor, alimenta, cache) in saude.FONTES.items():
        est, reg = saude.estado(chave)
        t = teste.get(chave)
        linhas.append({
            "Estado": saude.ROTULO_ESTADO[est],
            "Dado": nome,
            "Fonte": provedor,
            "Último sucesso": saude.hora_br(reg["ultimo_ok"]) if reg else "—",
            "Última falha": saude.hora_br(reg["ultima_falha"]) if reg and reg["ultima_falha"] else "—",
            "Teste agora": ("—" if t is None else (f"{'OK' if t['ok'] else 'FALHOU'} · {t['ms']} ms" + (f" · HTTP {t['http']}" if t["http"] else "")
                                                   + ("" if t["ok"] else f" · {t['mensagem']}"))),
            "Observação": (reg or {}).get("detalhe") or "",
            "Alimenta": alimenta,
            "Reaproveita a resposta por": cache,
        })
    df = pd.DataFrame(linhas)
    cores = {saude.ROTULO_ESTADO[k]: v for k, v in COR_ESTADO.items()}
    sty = df.style
    aplicar = getattr(sty, "map", None) or sty.applymap
    st.dataframe(aplicar(lambda v: f"background-color: {cores[v]}; color: #14201a; font-weight: 600" if v in cores else "", subset=["Estado"]),
                 hide_index=True, width="stretch")
    st.caption("“Ainda não consultada” significa que ninguém abriu, desde que o servidor ligou, uma tela que usa essa fonte. "
               "Abra o Painel Geral e volte aqui, ou use o botão de teste. A fonte FIRMS só é consultada se a chave FIRMS_MAP_KEY estiver nos Secrets.")

    st.markdown("#### Dados que não são ao vivo")
    data_fichas, n, erros = saude.atualizacao_fichas()
    c1, c2, c3 = st.columns(3)
    c1.metric("Fichas municipais (IBGE etc.)", data_fichas or "—", f"{n} municípios" if n else None, delta_color="off", delta_arrow="off")
    c2.metric("Notícias RMBH + Colar", saude.hora_br(_dt(saude.atualizacao_noticias())) if saude.atualizacao_noticias() else "—")
    c3.metric("Erros na última atualização das fichas", len(erros))
    if erros:
        st.warning("A última atualização automática das fichas teve erros: " + "; ".join(map(str, erros[:5])))
    st.info("Os avisos e alertas oficiais valem sempre mais que este painel: INMET, Cemaden e Defesa Civil (telefone 199).")


def _dt(valor):
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except Exception:
        return None
