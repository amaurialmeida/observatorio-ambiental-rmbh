"""Página: Gestão de Riscos (situação agora, registro de riscos e orientações), com a organização do portal da Defesa Civil de Betim
como modelo de leitura: o estado de cada fonte sempre à vista ("ao vivo", "cópia", "indisponível"), o 199 em destaque e as orientações
por tipo de risco. Este painel NÃO recebe chamados nem emite alertas; o canal de emergência é o 199.
"""
import html
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import pydeck as pdk
import streamlit as st

from .. import gestao_riscos as gr
from .. import relatorio, saude
from ..alertas import avisos_cache
from ..config import COORDENADAS_MUNICIPIOS, MUNICIPIOS_TODOS
from ..risco import (NIVEIS as NIVEIS_AUTO, aviso_limiares, ar_cache, chave_firms, chuva_cache, com_reserva, dengue_cache,
                     focos_cache)

CHAVE = "ormbh_gestao_riscos_registros"
COR_AUTO = {0: "#2f9e6f", 1: "#d9a21b", 2: "#e57a1f", 3: "#d63a2f"}
ESTADO_ROTULO = {"ok": ("ao vivo", "#2f9e6f"), "reserva": ("cópia da última leitura boa", "#d9a21b"),
                 "falha": ("indisponível", "#d63a2f"), "sem_consulta": ("não consultada", "#7a8794")}
FONTES_ROTULO = [("avisos_inmet", "Avisos do tempo (INMET)"), ("chuva", "Chuva prevista (Open-Meteo)"),
                 ("dengue", "Dengue (InfoDengue)"), ("ar", "Qualidade do ar (Open-Meteo)"), ("focos", "Focos de calor (NASA FIRMS)")]

_CSS = """
<style>
.gr-emerg{display:flex;flex-wrap:wrap;gap:10px;align-items:center;background:#7f1d1d;color:#fff;border-radius:14px;padding:12px 16px;margin-bottom:14px}
.gr-emerg b{font-size:1.05rem}.gr-tel{background:#fff;color:#7f1d1d;border-radius:999px;padding:4px 12px;font-weight:800;font-size:.95rem}
.gr-nota{font-size:.78rem;opacity:.9;flex-basis:100%}
.gr-chips{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0 14px}
.gr-chip{background:rgba(255,255,255,.06);border:1px solid var(--line,rgba(144,201,180,.25));border-radius:999px;padding:4px 11px;font-size:.78rem;color:var(--ink,#eef8f3)}
.gr-chip i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;background:var(--c)}
.gr-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:10px;margin-bottom:14px}
.gr-card{background:rgba(27,64,55,.82);border:1px solid var(--line,rgba(144,201,180,.18));border-left:5px solid var(--c);border-radius:12px;padding:12px 14px;color:var(--ink,#eef8f3)}
.gr-card .t{font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;opacity:.75}.gr-card .n{font-size:1.15rem;font-weight:800;color:var(--c);margin:2px 0}
.gr-card .v{font-size:.85rem}.gr-card .f{font-size:.7rem;opacity:.65;margin-top:4px}
.gr-aviso{background:#fff;color:#1c2530;border-left:8px solid var(--c);border-radius:10px;padding:10px 14px;margin-bottom:8px}
.gr-aviso b{color:var(--c)}.gr-aviso small{display:block;color:#5b6773}
.gr-nao{font-size:.8rem;opacity:.8;margin:2px 0 10px}
@media (max-width:640px){.gr-cards{grid-template-columns:1fr 1fr}}
</style>
"""


def _faixa_emergencia():
    st.markdown(
        _CSS + '<div class="gr-emerg"><b>Em risco imediato, ligue:</b><span class="gr-tel">199 Defesa Civil</span>'
        '<span class="gr-tel">193 Bombeiros</span><span class="gr-tel">192 SAMU</span><span class="gr-tel">190 Polícia Militar</span>'
        '<span class="gr-nota">Este painel é uma ferramenta de apoio à gestão: não recebe chamados, não emite alertas e não substitui os avisos '
        'oficiais do INMET, do Cemaden e da Defesa Civil.</span></div>', unsafe_allow_html=True)


def _municipios():
    return sorted(set(str(n) for n in MUNICIPIOS_TODOS.values() if n))


def _hoje():
    return saude.agora().astimezone(saude.FUSO).date()


def _chip_estados():
    chips = []
    for chave, rotulo in FONTES_ROTULO:
        est, _ = saude.estado(chave)
        txt, cor = ESTADO_ROTULO[est]
        chips.append(f'<span class="gr-chip" style="--c:{cor}"><i></i>{html.escape(rotulo)}: <b>{txt}</b></span>')
    st.markdown('<div class="gr-chips">' + "".join(chips) + "</div>"
                '<div class="gr-nao">“Indisponível” significa que a consulta falhou. Não quer dizer que não há risco.</div>', unsafe_allow_html=True)


def _cartao(titulo, nivel, valor, fonte):
    if nivel is None:
        cor, nome = "#7a8794", "sem dado"
    else:
        cor, nome = COR_AUTO[nivel], NIVEIS_AUTO[nivel]
    return (f'<div class="gr-card" style="--c:{cor}"><div class="t">{html.escape(titulo)}</div><div class="n">{nome}</div>'
            f'<div class="v">{html.escape(valor)}</div><div class="f">{html.escape(fonte)}</div></div>')


def situacao(dados_ibge=None, fontes_ibge=None, erros_ibge=None, total_populacao=None, total_pib=None, municipio_selecionado=None):
    st.markdown('<div class="section-title">Gestão de Riscos · Situação agora</div>', unsafe_allow_html=True)
    _faixa_emergencia()
    nomes = _municipios()
    padrao = municipio_selecionado if municipio_selecionado in nomes else "Belo Horizonte"
    nome = st.selectbox("Município", nomes, index=nomes.index(padrao) if padrao in nomes else 0, key="gr_sit_municipio")
    with st.spinner("Consultando as fontes..."):
        chuva, q_chuva, _ = com_reserva("chuva", chuva_cache)
        dengue, q_den, _ = com_reserva("dengue", dengue_cache)
        ar, q_ar, _ = com_reserva("ar", ar_cache)
        chave = chave_firms()
        focos, q_foc = (None, None)
        if chave:
            focos, q_foc, _ = com_reserva("focos", lambda: focos_cache(chave))
        avisos, q_av, _ = com_reserva("avisos_inmet", avisos_cache)
    _chip_estados()
    s = relatorio.situacao(nome, chuva, dengue, ar, focos, avisos)
    prio = s["prioridade"]
    cor_p = "#7a8794" if prio is None else COR_AUTO[prio]
    st.markdown(f'<div class="gr-card" style="--c:{cor_p};margin-bottom:12px"><div class="t">Prioridade automática · {html.escape(nome)}</div>'
                f'<div class="n">{"sem dado suficiente" if prio is None else NIVEIS_AUTO[prio]}</div>'
                f'<div class="v">Maior nível entre chuva, dengue, qualidade do ar e focos de calor. Os avisos do INMET aparecem abaixo e não entram nessa conta.</div></div>',
                unsafe_allow_html=True)
    c, d, a, f = s["chuva"], s["dengue"], s["ar"], s["focos"]
    cartoes = [
        _cartao("Chuva (maior dia previsto)", s["n_chuva"], f"{c['max_dia_mm']:.0f} mm/dia · {c['previsao_mm']:.0f} mm em 7 dias" if c else "sem dado", "Open-Meteo · modelo"),
        _cartao("Dengue", s["n_dengue"], (f"semana {int(d['nivel'])} no InfoDengue · tendência {s['tendencia']}" if d else "sem dado"), "InfoDengue"),
        _cartao("Qualidade do ar", s["n_ar"], f"AQI {a['aqi']:.0f}" if a else "sem dado", "Open-Meteo · modelo CAMS"),
        _cartao("Focos de calor (48 h)", s["n_focos"], (f"{f['n']} focos" if f else ("chave da NASA FIRMS não configurada" if not chave else "sem dado")), "NASA FIRMS"),
    ]
    st.markdown('<div class="gr-cards">' + "".join(cartoes) + "</div>", unsafe_allow_html=True)
    aviso_limiares(curto=True)

    st.markdown("#### Avisos do INMET para o município")
    lista = s["avisos"]
    if lista is None:
        st.warning("Avisos do INMET indisponíveis agora. Isso não significa que não há aviso: consulte alertas2.inmet.gov.br ou ligue 199.")
    elif not lista:
        st.success("Nenhum aviso do INMET para este município na última leitura.")
    else:
        cores = {1: "#b58f00", 2: "#d9701a", 3: "#c02a20"}
        for av in lista:
            ini = av["inicio"].strftime("%d/%m %H:%M") if av.get("inicio") else "—"
            fim = av["fim"].strftime("%d/%m %H:%M") if av.get("fim") else "—"
            quando = "vigente" if av["quando"] == "hoje" else "próximo"
            st.markdown(f'<div class="gr-aviso" style="--c:{cores.get(av["grau"], "#5b6773")}"><b>{html.escape(av["evento"])}</b> · {html.escape(av["grau_nome"])} · {quando}'
                        f'<small>{ini} até {fim} (horário de Brasília)</small></div>', unsafe_allow_html=True)

    registros = [r for r in st.session_state.get(CHAVE, []) if r["municipio"] == nome and r["status"] not in gr.ENCERRADOS]
    st.markdown("#### Seus registros abertos para este município")
    if not registros:
        st.caption("Você ainda não registrou nenhuma avaliação aberta para esta cidade. Use a visão “Registro de riscos”.")
    else:
        pior = max((r["nivel"] for r in registros), key=gr.NIVEIS.index)
        st.markdown(f"**{len(registros)}** registro(s) aberto(s); pior nível manual: **{pior}**.")
    horas = [x for x in (q_av, q_chuva, q_den, q_ar, q_foc) if x]
    if horas:
        st.caption("Última leitura: " + saude.hora_br(max(horas)) + " (horário de Brasília).")


# ---------------------------------------------------------------------------
def _fig_matriz(registros):
    m = gr.matriz(registros)
    cores = []
    for linha in range(5):
        cores.append([gr.CORES[gr.nivel((5 - linha) * (col + 1))] for col in range(5)])
    fig = go.Figure()
    for linha in range(5):
        for col in range(5):
            fig.add_shape(type="rect", x0=col - .5, x1=col + .5, y0=4 - linha - .5, y1=4 - linha + .5, fillcolor=cores[linha][col], opacity=.75, line=dict(color="#0b2925", width=2))
            fig.add_annotation(x=col, y=4 - linha, text=str(m[linha][col]) if m[linha][col] else "", showarrow=False, font=dict(color="#fff", size=18))
    fig.update_xaxes(tickvals=list(range(5)), ticktext=["1 Rara", "2 Improvável", "3 Possível", "4 Provável", "5 Muito provável"], range=[-.5, 4.5], title="Probabilidade", fixedrange=True)
    fig.update_yaxes(tickvals=list(range(5)), ticktext=["1", "2", "3", "4", "5"], range=[-.5, 4.5], title="Impacto", fixedrange=True)
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    return fig


def _mapa(registros):
    por = gr.por_municipio(registros)
    pts = [{"lat": COORDENADAS_MUNICIPIOS[n][0], "lon": COORDENADAS_MUNICIPIOS[n][1], "nome": n, "abertos": q, "nivel": nv,
            "cor": [int(gr.CORES[nv][i:i + 2], 16) for i in (1, 3, 5)] + [210], "raio": 1800 + 900 * q}
           for n, (q, nv) in por.items() if n in COORDENADAS_MUNICIPIOS]
    if not pts:
        return
    st.markdown("#### Onde estão os registros abertos")
    camada = pdk.Layer("ScatterplotLayer", pd.DataFrame(pts), get_position="[lon, lat]", get_fill_color="cor", get_radius="raio", pickable=True)
    st.pydeck_chart(pdk.Deck(layers=[camada], initial_view_state=pdk.ViewState(latitude=-19.9, longitude=-44.0, zoom=7.6),
                             tooltip={"text": "{nome}\n{abertos} aberto(s) · pior nível: {nivel}"}, map_style="light"), height=380)
    st.caption("Cada ponto usa a coordenada de referência do município, não o local exato. Tamanho = nº de registros abertos; cor = pior nível.")


def registro(dados_ibge=None, fontes_ibge=None, erros_ibge=None, total_populacao=None, total_pib=None, municipio_selecionado=None):
    st.markdown('<div class="section-title">Gestão de Riscos · Registro de riscos</div>', unsafe_allow_html=True)
    _faixa_emergencia()
    nomes = _municipios()
    st.session_state.setdefault(CHAVE, [])
    st.info("**Seus registros ficam só nesta sessão do navegador.** Nada é gravado no servidor nem no GitHub, e ninguém mais os vê. "
            "Para guardar, baixe o CSV no fim da página; para continuar depois, importe-o aqui. "
            "**Não escreva nomes, telefones, e-mails, CPF nem endereço exato**: descreva o local pelo bairro ou por uma referência.")
    registros = st.session_state[CHAVE]
    hoje = _hoje()

    with st.expander("Continuar de onde parei (importar CSV baixado antes)"):
        arq = st.file_uploader("CSV desta página", type=["csv"], key="gr_importar")
        if arq is not None and st.button("Importar registros", key="gr_importar_ok"):
            novos, avisos = gr.de_csv(arq.getvalue().decode("utf-8-sig", errors="replace"), set(nomes), hoje)
            ids = {r["id"] for r in registros}
            novos = [r for r in novos if r["id"] not in ids]
            st.session_state[CHAVE] = registros + novos
            for a in avisos[:8]:
                st.warning(a)
            st.success(f"{len(novos)} registro(s) importado(s). A pontuação foi recalculada.")
            st.rerun()

    filtro_mun = st.selectbox("Município", ["Todos os municípios"] + nomes,
                              index=(nomes.index(municipio_selecionado) + 1) if municipio_selecionado in nomes else 0, key="gr_filtro_municipio")
    filtro_niv = st.selectbox("Nível preliminar", ["Todos os níveis"] + gr.NIVEIS[::-1], key="gr_filtro_nivel")
    visiveis = [r for r in registros if (filtro_mun == "Todos os municípios" or r["municipio"] == filtro_mun)
                and (filtro_niv == "Todos os níveis" or r["nivel"] == filtro_niv)]
    abertos = [r for r in visiveis if r["status"] not in gr.ENCERRADOS]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Registros no filtro", len(visiveis), delta_arrow="off")
    m2.metric("Muito altos (abertos)", sum(r["nivel"] == "Muito alto" for r in abertos), delta_arrow="off")
    m3.metric("Altos (abertos)", sum(r["nivel"] == "Alto" for r in abertos), delta_arrow="off")
    m4.metric("Para revisar", sum(gr.precisa_revisar(r, hoje) for r in visiveis), delta_arrow="off", help="Abertos cuja data de revisão chegou (7 dias após o registro, por padrão).")

    with st.expander("＋ Registrar / avaliar um risco", expanded=not registros):
        with st.form("form_gestao_riscos", clear_on_submit=True):
            f1, f2 = st.columns(2)
            with f1:
                data_reg = st.date_input("Data da avaliação", value=hoje, format="DD/MM/YYYY")
                municipio = st.selectbox("Município", nomes, index=nomes.index(municipio_selecionado if municipio_selecionado in nomes else "Belo Horizonte") if nomes else 0, key="gr_form_mun")
                tipo = st.selectbox("Tipo de risco", gr.TIPOS_RISCO)
                prob = st.selectbox("Probabilidade estimada", list(gr.PROBABILIDADES), index=2, help="Avaliação qualitativa preliminar, não é previsão meteorológica.")
            with f2:
                imp = st.selectbox("Impacto potencial", list(gr.IMPACTOS), index=2, help="Considere pessoas, moradias, serviços e infraestrutura expostos.")
                status = st.selectbox("Situação", gr.STATUS)
                fonte = st.text_input("Fonte / referência", placeholder="Ex.: Defesa Civil municipal, boletim, vistoria")
            desc = st.text_area("Descrição e evidências", height=100, placeholder="Bairro ou referência do local, o que foi observado e quem pode estar exposto (sem nomes nem telefones).")
            acao = st.text_area("Ação recomendada (opcional)", height=70, placeholder="Ex.: vistoria técnica, limpeza de bueiros, avisar a comunidade pelos canais oficiais.")
            if st.form_submit_button("Salvar avaliação", type="primary", width="stretch"):
                try:
                    novo = gr.novo_registro(data_reg, municipio, tipo, prob, imp, status, desc, acao, fonte)
                except ValueError as e:
                    st.error(str(e))
                else:
                    if gr.tem_endereco_exato(desc):
                        st.warning("A descrição parece ter um endereço exato. Prefira o bairro ou uma referência; o registro foi salvo mesmo assim.")
                    st.session_state[CHAVE].append(novo)
                    st.success(f"Avaliação registrada. Nível preliminar: {novo['nivel']} ({novo['pontuacao']}/25).")
                    st.rerun()

    if not visiveis:
        st.warning("Ainda não há avaliações para os filtros escolhidos. Cadastre uma ou mude os filtros. O painel começa vazio: nenhum evento é inventado.")
        return

    c1, c2 = st.columns([1, 1])
    with c1:
        st.markdown("#### Matriz de risco (registros abertos)")
        st.plotly_chart(_fig_matriz(visiveis), width="stretch", config={"displayModeBar": False})
    with c2:
        _mapa(visiveis)

    st.markdown("#### Acompanhamento")
    st.caption("Edite a situação, a ação ou a data de revisão e clique em Aplicar. Marque “Remover” para apagar um registro.")
    ordenados = gr.ordenar(visiveis)
    df = pd.DataFrame([{"id": r["id"], "Revisar": gr.precisa_revisar(r, hoje), "Data": r["data"], "Município": r["municipio"], "Tipo": r["tipo_risco"],
                        "Nível": r["nivel"], "Pontos": f"{r['pontuacao']}/25", "Situação": r["status"], "Ação recomendada": r["acao"],
                        "Revisar em": date.fromisoformat(r["revisar_em"]), "Descrição": r["descricao"], "Fonte": r["fonte"], "Remover": False} for r in ordenados])
    editado = st.data_editor(
        df, hide_index=True, key="gr_editor", width="stretch", num_rows="fixed",
        disabled=["id", "Revisar", "Data", "Município", "Tipo", "Nível", "Pontos", "Descrição", "Fonte"],
        column_config={"id": None, "Situação": st.column_config.SelectboxColumn(options=gr.STATUS, required=True),
                       "Revisar em": st.column_config.DateColumn(format="DD/MM/YYYY"), "Revisar": st.column_config.CheckboxColumn(help="A data de revisão chegou")})
    if st.button("Aplicar alterações", key="gr_aplicar"):
        ed = {row["id"]: {"status": row["Situação"], "acao": row["Ação recomendada"], "revisar_em": str(row["Revisar em"]), "remover": bool(row["Remover"])}
              for _, row in editado.iterrows()}
        st.session_state[CHAVE] = gr.aplicar_edicoes(st.session_state[CHAVE], ed, hoje)
        st.rerun()

    st.download_button("Baixar todos os meus registros (CSV)", gr.para_csv(st.session_state[CHAVE]).encode("utf-8"), "ormbh_gestao_riscos.csv", "text/csv",
                       icon=":material/download:", width="stretch", key="gr_baixar")
    st.caption("Matriz desta versão: probabilidade (1–5) × impacto (1–5). Faixas: 1–4 baixo; 5–9 moderado; 10–16 alto; 17–25 muito alto. "
               "São faixas internas de triagem do projeto, sujeitas a revisão técnica, e não a metodologia oficial da Defesa Civil.")


# ---------------------------------------------------------------------------
ORIENTACOES = {
    "Chuva forte, alagamento e enxurrada": [
        "Não atravesse ruas alagadas a pé nem de carro: pouca água já arrasta pessoas e veículos.",
        "Fique longe de córregos, canais e encostas durante e depois da chuva.",
        "Se a água subir, desligue a energia e suba para um andar mais alto ou para um local seguro.",
        "Não toque em fios caídos nem em aparelhos ligados com o chão molhado.",
        "Em risco imediato, ligue 199 (Defesa Civil) ou 193 (Bombeiros).",
    ],
    "Deslizamento e movimento de massa": [
        "Fique atento a rachaduras novas em paredes e no chão, árvores ou postes inclinados, muros embarrigados e barulhos de terra ou pedras.",
        "Água barrenta saindo da encosta ou nascentes novas são sinais de alerta.",
        "Se notar sinais, saia da casa, avise os vizinhos e ligue 199. Não volte para pegar objetos.",
        "Em período de chuva forte, acompanhe os avisos da Defesa Civil e siga o plano de saída da sua comunidade.",
    ],
    "Tempestade, vendaval e granizo": [
        "Abrigue-se em construção firme; fique longe de janelas, árvores, placas e muros.",
        "Não use carro ou moto sob árvores e marquises instáveis.",
        "Após a tempestade, não se aproxime de fios soltos nem de estruturas danificadas.",
    ],
    "Raios": [
        "Em local aberto, não se abrigue sob árvores isoladas e saia de piscinas, represas e do topo de morros.",
        "Dentro de casa, evite usar aparelhos ligados à tomada e o telefone com fio durante a tempestade.",
        "Carro fechado é um abrigo razoável; mantenha as janelas fechadas.",
    ],
    "Tempo seco, baixa umidade e queimadas": [
        "Beba bastante água e evite esforço físico nas horas mais quentes e secas.",
        "Não faça queimadas nem solte balões; descarte bitucas e vidros com cuidado.",
        "Ao ver fogo em mata ou lote, ligue 193 (Bombeiros).",
        "Quem tem problema respiratório deve procurar atendimento ao ter falta de ar ou piora.",
    ],
}


def prepare_se(dados_ibge=None, fontes_ibge=None, erros_ibge=None, total_populacao=None, total_pib=None, municipio_selecionado=None):
    st.markdown('<div class="section-title">Gestão de Riscos · Prepare-se & Contatos</div>', unsafe_allow_html=True)
    _faixa_emergencia()
    st.markdown("#### Como receber os alertas no celular")
    st.markdown(
        "- **Alerta de emergência sem cadastro:** a Defesa Civil pode enviar mensagens pelo próprio sinal do celular (*cell broadcast*). "
        "No Android aparece como **“Alerta de Emergência sem Fio”**; no iPhone, como **“Alerta de Governo”**. Não precisa se cadastrar nem pagar.\n"
        "- **Cadastro por SMS:** envie o **CEP** da sua casa para **40199** para receber avisos da Defesa Civil.\n"
        "- **Golpe:** os alertas oficiais **nunca** pedem pagamento, senha nem clique em link. Desconfie de mensagem que peça isso.")
    st.markdown("#### Como pedir ajuda ao 199")
    st.markdown("Tenha à mão: **seu nome e telefone**, o **endereço com ponto de referência** e **uma descrição curta** do que está acontecendo. "
                "Estas informações são dadas por telefone à Defesa Civil; **não as digite neste painel**.")
    st.markdown("#### O que fazer em cada situação")
    for titulo, itens in ORIENTACOES.items():
        with st.expander(titulo):
            st.markdown("\n".join(f"- {i}" for i in itens))
    st.markdown("#### Plano para o El Niño 2026–2027")
    st.markdown("Acompanhe a visão **Previsão El Niño** deste painel. Ela mostra a previsão do fenômeno; **não prevê a chuva do seu bairro**. "
                "Prepare-se do mesmo jeito: conheça rotas de saída, ponto de encontro da família, lista de telefones e kit básico com água, lanterna, "
                "documentos e medicamentos.")
    st.markdown("#### Contatos e consulta")
    st.markdown("- Defesa Civil: **199** · Bombeiros: **193** · SAMU: **192** · Polícia Militar: **190**\n"
                "- INMET, avisos meteorológicos: [alertas2.inmet.gov.br](https://alertas2.inmet.gov.br/)\n"
                "- Betim: [portal da Defesa Civil de Betim](https://defesa-civil.betim.digital), usado como referência de organização desta aba.\n"
                "- Para os outros municípios, procure a Defesa Civil na prefeitura.")
    st.caption("Orientações gerais de autoproteção, resumidas de materiais públicos da Defesa Civil. Siga sempre as instruções das autoridades locais.")
