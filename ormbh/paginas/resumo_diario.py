"""Relatórios · Resumo diário: PDF do dia visível na própria página, com botão para baixar."""
import json
from datetime import datetime

import streamlit as st

from .. import historico, pdf_visualizar, relatorio, saude
from ..alertas import avisos_cache
from ..config import MUNICIPIOS_TODOS
from ..risco import aviso_limiares, ar_cache, chave_firms, chuva_cache, com_reserva, dengue_cache, focos_cache
from ..historico import RAIZ

PASTA = RAIZ / "data" / "resumo"


@st.cache_data(show_spinner=False, max_entries=8)
def _imagens(pdf):
    return pdf_visualizar.paginas_png(pdf)


def mostrar(pdf, arquivo, chave):
    """Mostra as páginas na tela e, abaixo, o botão de baixar."""
    imgs = _imagens(pdf)
    if imgs:
        for i, png in enumerate(imgs, 1):
            st.image(png, width="stretch", caption=f"Página {i} de {len(imgs)}" if len(imgs) > 1 else None)
    else:
        st.warning("Não consegui mostrar o PDF na página. Use o botão abaixo para baixar.")
    st.download_button("Baixar o PDF", pdf, file_name=arquivo, mime="application/pdf", icon=":material/download:", key=f"baixar_{chave}")


def _meta():
    try:
        return json.loads((PASTA / "meta.json").read_text(encoding="utf-8"))
    except Exception:
        return None


def _gerar_agora():
    chuva, q_chuva, _ = com_reserva("chuva", chuva_cache)
    dengue, q_den, _ = com_reserva("dengue", dengue_cache)
    ar, q_ar, _ = com_reserva("ar", ar_cache)
    chave = chave_firms()
    focos, q_foc = (None, None)
    if chave:
        focos, q_foc, _ = com_reserva("focos", lambda: focos_cache(chave))
    avisos, q_av, _ = com_reserva("avisos_inmet", avisos_cache)
    horas = {k: v for k, v in {"chuva": q_chuva, "dengue": q_den, "ar": q_ar, "focos": q_foc, "avisos_inmet": q_av}.items() if v is not None}
    agora = saude.agora()
    mud = historico.mudancas(historico.carregar(), agora.astimezone(saude.FUSO).date())
    return relatorio.pdf_resumo_diario(sorted(MUNICIPIOS_TODOS.values()), chuva, dengue, ar, focos, avisos, horas, mud, agora), agora


def render(*_a, **_k):
    st.markdown('<div class="section-title">Resumo diário</div>', unsafe_allow_html=True)
    st.write("Uma ou duas páginas para ler em poucos minutos: o que mudou desde ontem, as cidades que exigem atenção, os avisos do INMET e as maiores chuvas previstas. "
             "O PDF abre aqui mesmo; o botão de baixar fica logo abaixo.")
    aviso_limiares(curto=True)
    arq = PASTA / "resumo_diario.pdf"
    meta = _meta()
    if arq.exists() and meta:
        gerado = datetime.fromisoformat(meta["gerado_em"])
        idade_h = (saude.agora() - gerado).total_seconds() / 3600
        st.caption(f"Resumo da rotina automática, gerado em {saude.hora_br(gerado)} (horário de Brasília). "
                   f"Fontes que responderam: {', '.join(k for k, v in meta.get('fontes_ok', {}).items() if v) or 'nenhuma'}.")
        if idade_h > 36:
            st.warning("Este resumo tem mais de 36 horas. Verifique a rotina diária (GitHub → Actions) ou gere um resumo agora, abaixo.")
        mostrar(arq.read_bytes(), f"resumo_diario_{meta['dia']}.pdf", "rotina")
    else:
        st.info("Ainda não há resumo da rotina automática. Ele aparece depois da primeira execução de “Rotina diária” (GitHub → Actions). "
                "Enquanto isso, você pode gerar um com os dados de agora.")
    with st.expander("Gerar um resumo agora (dados ao vivo)", expanded=not arq.exists()):
        if st.button("Gerar resumo com os dados de agora", icon=":material/picture_as_pdf:", key="resumo_gerar"):
            with st.spinner("Consultando as fontes e montando o PDF..."):
                pdf, agora = _gerar_agora()
            st.session_state["resumo_agora"] = (pdf, f"resumo_{saude.hora_br(agora).replace('/', '-').replace(' ', '_').replace(':', '')}.pdf")
        if st.session_state.get("resumo_agora"):
            pdf, nome = st.session_state["resumo_agora"]
            mostrar(pdf, nome, "agora")
    antigos = sorted(PASTA.glob("????-??-??.pdf"), reverse=True)[1:] if PASTA.exists() else []
    if antigos:
        with st.expander("Resumos dos dias anteriores"):
            esc = st.selectbox("Dia", antigos, format_func=lambda p: datetime.strptime(p.stem, "%Y-%m-%d").strftime("%d/%m/%Y"), key="resumo_dia")
            mostrar(esc.read_bytes(), f"resumo_diario_{esc.stem}.pdf", "antigo")
