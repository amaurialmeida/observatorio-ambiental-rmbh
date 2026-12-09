"""Página: Alertas Oficiais (avisos vigentes do INMET nas 50 cidades, atualizando sozinha a cada 5 minutos)."""
import html
from datetime import datetime

import pandas as pd
import streamlit as st

from ..alertas import CORES, GRAUS, URL_PORTAL, EstruturaInesperada, avisos_cache, por_municipio, resumo
from ..config import MUNICIPIOS_TODOS
from ..recorte import nomes_do_recorte, recorte_de, seletor_recorte
from ..risco import com_reserva

_CSS = """
<style>
.al-fone{background:#10161c;border-radius:18px;padding:14px;display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:10px}
.al-card{background:#fff;border-radius:12px;padding:12px 14px;border-left:8px solid var(--c);color:#1c2530;position:relative}
.al-top{display:flex;align-items:center;gap:8px;font-weight:700;font-size:15px}
.al-tri{color:var(--c);font-size:20px;line-height:1}
.al-meta{font-size:12px;color:#5b6773;margin-top:2px}
.al-txt{font-size:13px;margin-top:6px;line-height:1.35}
.al-novo{position:absolute;top:8px;right:10px;background:#d63a2f;color:#fff;font-size:10px;font-weight:700;padding:2px 7px;border-radius:9px}
</style>
"""


def _fmt(dt):
    return dt.strftime("%d/%m %H:%M") if isinstance(dt, datetime) else "—"


def _grau_max(lista):
    return max((a["grau"] for a in lista), default=0)


def _cartoes(mapa, novos):
    partes = []
    ordem = sorted((n for n, l in mapa.items() if l), key=lambda n: (-_grau_max(mapa[n]), n))
    for nome in ordem:
        a = max(mapa[nome], key=lambda x: x["grau"])
        cor = CORES.get(a["grau"], "#7a8794")
        mais = f" · +{len(mapa[nome]) - 1} aviso(s)" if len(mapa[nome]) > 1 else ""
        etiqueta = "Vigente" if a["quando"] == "hoje" else "Próximos dias"
        novo = '<span class="al-novo">NOVO</span>' if any(x["id"] in novos for x in mapa[nome]) else ""
        partes.append(
            f'<div class="al-card" style="--c:{cor}">{novo}'
            f'<div class="al-top"><span class="al-tri">▲</span>{html.escape(nome)}</div>'
            f'<div class="al-meta">INMET · {etiqueta} · {html.escape(a["grau_nome"])}{mais}</div>'
            f'<div class="al-txt">Aviso de <b>{html.escape(a["evento"])}</b><br>{_fmt(a["inicio"])} até {_fmt(a["fim"])}</div></div>')
    return '<div class="al-fone">' + "".join(partes) + "</div>"


def _quem_envia():
    c1, c2, c3 = st.columns(3)
    with c1:
        with st.container(border=True):
            st.markdown("**INMET · aviso**")
            st.caption("Previsão de tempo severo (chuva intensa, vendaval, granizo…), em 3 graus: Perigo Potencial (amarelo), "
                       "Perigo (laranja) e Grande Perigo (vermelho). Pode sair com até 5 dias de antecedência. "
                       "**É o que esta página mostra.**")
    with c2:
        with st.container(border=True):
            st.markdown("**Cemaden · monitoramento**")
            st.caption("Monitora risco de deslizamento, inundação e enxurrada e repassa as informações à Defesa Civil. "
                       "Não envia mensagem direta ao cidadão e não há feed aberto por município integrado aqui.")
    with c3:
        with st.container(border=True):
            st.markdown("**Defesa Civil · alerta**")
            st.caption("Quem decide e envia o alerta ao celular: Cell Broadcast (o pop-up “Alerta severo”, sem cadastro) "
                       "e SMS 40199 (cadastro com o CEP). A mensagem não informa se o disparo foi nacional, estadual ou municipal. "
                       "Não existe fonte pública desses disparos, então esta página não os recebe.")


@st.fragment(run_every=300)
def _painel():
    filtro = seletor_recorte("recorte_alertas")
    nomes = set(nomes_do_recorte(filtro))
    try:
        avisos, quando, reserva = com_reserva("avisos_inmet", avisos_cache)
        erro = None
    except EstruturaInesperada as e:  # com_reserva já engole; mantido por segurança
        avisos, quando, reserva, erro = None, None, True, str(e)

    if avisos is None:
        st.warning("Não foi possível ler os avisos do INMET agora (fonte fora do ar ou formato alterado). "
                   "Nenhum valor foi estimado e **a ausência de dados não significa ausência de avisos**. "
                   f"Consulte diretamente: {URL_PORTAL}")
        return
    if reserva:
        st.warning(f"O INMET não respondeu agora. Mostrando o último resultado, de {quando.astimezone().strftime('%d/%m/%Y %H:%M')}.")

    mapa_todos = por_municipio(avisos)
    mapa = {n: l for n, l in mapa_todos.items() if n in nomes}
    r = resumo(mapa)

    vistos = st.session_state.get("alertas_vistos")
    ids_agora = {a["id"] for l in mapa_todos.values() for a in l}
    novos = (ids_agora - vistos) if vistos is not None else set()
    st.session_state["alertas_vistos"] = ids_agora

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Cidades com aviso", r["municipios_com_aviso"], f"de {len(mapa)}", delta_color="off")
    k2.metric("Avisos distintos", r["avisos_distintos"])
    k3.metric("Vigentes · próximos dias", f"{r['vigentes']} · {r['futuros']}")
    k4.metric("Grande Perigo · Perigo", f"{r['por_grau'][3]} · {r['por_grau'][2]}")
    hora = (quando or datetime.now().astimezone()).astimezone().strftime("%d/%m/%Y %H:%M")
    st.caption(f"Última verificação: {hora} · atualiza sozinha a cada 5 minutos · fonte: INMET (avisos).")
    if novos:
        st.info(f"{len(novos)} aviso(s) novo(s) desde a última verificação nesta sessão.")

    if r["municipios_com_aviso"]:
        st.markdown(_CSS + _cartoes(mapa, novos), unsafe_allow_html=True)
        st.caption("Cada cartão é um aviso do INMET para a cidade, não um alerta da Defesa Civil.")
    else:
        st.success("Nenhum aviso do INMET cobre as cidades deste recorte agora.")

    linhas = []
    for nome in sorted(mapa):
        lista = mapa[nome]
        pior = max(lista, key=lambda a: a["grau"]) if lista else None
        linhas.append({
            "Município": nome, "Recorte": recorte_de(nome), "Avisos": len(lista),
            "Maior grau": pior["grau_nome"] if pior else "Sem aviso",
            "Evento": ", ".join(sorted({a["evento"] for a in lista})) if lista else "—",
            "Início": _fmt(pior["inicio"]) if pior else "—", "Fim": _fmt(pior["fim"]) if pior else "—",
        })
    df = pd.DataFrame(linhas).sort_values(["Avisos", "Município"], ascending=[False, True])
    with st.expander(f"Tabela das {len(df)} cidades"):
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("Baixar CSV", df.to_csv(index=False).encode("utf-8-sig"), "avisos_inmet_rmbh.csv", "text/csv")


def render(*_args):
    st.markdown('<div class="section-title">🔔 Alertas Oficiais · RMBH + Colar</div>', unsafe_allow_html=True)
    st.caption("Avisos meteorológicos vigentes do INMET nas 50 cidades. O alerta que chega ao celular é emitido pela Defesa Civil; "
               "esta página mostra o aviso do INMET que costuma antecedê-lo.")
    _quem_envia()
    _painel()
    with st.expander("Como receber os alertas da Defesa Civil no celular"):
        st.markdown("- **Cell Broadcast:** automático, sem cadastro, em aparelhos compatíveis.\n"
                    "- **SMS 40199:** envie só o CEP (sem pontos e traço) para 40199; para sair, envie SAIR e o CEP.\n"
                    "- **Defesa Civil: 199.** Bombeiros: 193.\n"
                    "- Defesa Civil de Belo Horizonte: Telegram t.me/defesacivilbh e perfis @defesacivilbh.")
    st.caption("Apoio à decisão. Não substitui os avisos e alertas oficiais do INMET, do Cemaden e da Defesa Civil.")
