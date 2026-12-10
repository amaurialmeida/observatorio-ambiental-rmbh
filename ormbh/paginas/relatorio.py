"""Página: Exportar relatório (PDF por cidade ou geral)."""
import streamlit as st

from .. import relatorio, saude
from ..alertas import avisos_cache
from ..config import MUNICIPIOS_TODOS
from ..fichas import carregar_ficha
from ..prefeituras import carregar_todos
from ..risco import ar_cache, chave_firms, chuva_cache, com_reserva, dengue_cache, focos_cache, aviso_limiares
from ..recorte import nomes_do_recorte, seletor_recorte

GERAL = "Todas as cidades (resumo)"
PRIORITARIAS = "Só cidades em Alto ou Crítico (resumo + uma página por cidade)"


def render(dados_ibge, fontes_ibge, erros_ibge, total_populacao, total_pib, municipio_selecionado):
    st.markdown('<div class="section-title">Exportar relatório em PDF</div>', unsafe_allow_html=True)
    st.write("Gera um PDF para levar a reuniões: situação atual (chuva, dengue, qualidade do ar, focos de calor e avisos do INMET), "
             "perfil da ficha municipal e a hora de cada fonte. Fonte que não responde aparece como indisponível; nada é estimado.")
    aviso_limiares()
    nomes_todos = sorted(MUNICIPIOS_TODOS.values())
    padrao = municipio_selecionado if municipio_selecionado in nomes_todos else GERAL
    opcoes = [GERAL, PRIORITARIAS] + nomes_todos
    escolha = st.selectbox("O que exportar", opcoes, index=opcoes.index(padrao), key="relatorio_alvo")
    filtro = None
    if escolha == GERAL:
        filtro = seletor_recorte("recorte_relatorio")

    if st.button("Gerar PDF com os dados de agora", icon=":material/picture_as_pdf:", type="primary", key="relatorio_gerar"):
        with st.spinner("Consultando as fontes e montando o PDF..."):
            chuva, q_chuva, _ = com_reserva("chuva", chuva_cache)
            dengue, q_den, _ = com_reserva("dengue", dengue_cache)
            ar, q_ar, _ = com_reserva("ar", ar_cache)
            chave = chave_firms()
            focos, q_foc = (None, None)
            if chave:
                focos, q_foc, _ = com_reserva("focos", lambda: focos_cache(chave))
            avisos, q_av, _ = com_reserva("avisos_inmet", avisos_cache)
            horas = {"chuva": q_chuva, "temp": None, "dengue": q_den, "ar": q_ar, "focos": q_foc, "avisos_inmet": q_av}
            horas = {k: v for k, v in horas.items() if v is not None}
            agora = saude.agora()
            if escolha == PRIORITARIAS:
                pdf, alvo = relatorio.pdf_prioritarias(nomes_todos, carregar_ficha, chuva, dengue, ar, focos, avisos, horas,
                                                        prefeituras=carregar_todos(), quando=agora)
                if pdf is None:
                    st.session_state["relatorio_pdf"] = None
                    st.info("Nenhuma cidade está em Alto ou Crítico com os dados de agora (ou as fontes não responderam). Nada foi gerado.")
                    return
                arquivo = f"relatorio_alto_critico_{saude.hora_br(agora).replace('/', '-').replace(' ', '_').replace(':', '')}.pdf"
                escolha_txt = f"{len(alvo)} cidade(s) em Alto ou Crítico: " + ", ".join(alvo)
                st.session_state["relatorio_pdf"] = (pdf, arquivo, escolha_txt)
                return _mostrar_download()
            if escolha == GERAL:
                nomes = nomes_do_recorte(filtro)
                pdf = relatorio.pdf_geral(nomes, chuva, dengue, ar, focos, avisos, horas, agora)
                arquivo = f"relatorio_geral_{saude.hora_br(agora).replace('/', '-').replace(' ', '_').replace(':', '')}.pdf"
            else:
                pdf = relatorio.pdf_municipio(escolha, carregar_ficha(escolha), chuva, dengue, ar, focos, avisos, horas,
                                              prefeitura=carregar_todos().get(escolha), quando=agora)
                arquivo = f"relatorio_{escolha.lower().replace(' ', '_')}_{saude.hora_br(agora).replace('/', '-').replace(' ', '_').replace(':', '')}.pdf"
        st.session_state["relatorio_pdf"] = (pdf, arquivo, escolha)

    _mostrar_download()


def _mostrar_download():
    gerado = st.session_state.get("relatorio_pdf")
    if gerado:
        pdf, arquivo, alvo = gerado
        st.success(f"PDF pronto: {alvo}.")
        st.download_button("Baixar o PDF", pdf, file_name=arquivo, mime="application/pdf", icon=":material/download:", key="relatorio_baixar")
        st.caption("O PDF reflete o momento em que foi gerado. Para dados mais novos, gere de novo.")
