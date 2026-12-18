"""Gestão de Riscos: regras do registro, privacidade, CSV e as três telas."""
from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from conftest import RAIZ
from ormbh import gestao_riscos as gr

HOJE = date(2026, 12, 12)
MUNS = {"Betim", "Contagem", "Belo Horizonte"}


def _reg(**k):
    base = dict(hoje=HOJE, municipio="Betim", tipo="Enxurrada", prob_rotulo="4 - Provável", impacto_rotulo="5 - Muito grave",
                status="Em avaliação", descricao="Córrego transborda no bairro Jardim Alterosa quando chove forte.")
    base.update(k)
    return gr.novo_registro(**base)


def test_niveis_nas_faixas():
    assert [gr.nivel(p) for p in (1, 4, 5, 9, 10, 16, 17, 25)] == ["Baixo", "Baixo", "Moderado", "Moderado", "Alto", "Alto", "Muito alto", "Muito alto"]


def test_registro_calcula_pontuacao_e_prazo():
    r = _reg()
    assert r["pontuacao"] == 20 and r["nivel"] == "Muito alto" and r["revisar_em"] == "2026-12-19" and len(r["id"]) == 8


@pytest.mark.parametrize("texto,tipo", [("ligue para maria@exemplo.com", "e-mail"), ("cpf 123.456.789-09", "CPF"), ("fone (31) 99876-5432", "telefone"),
                                        ("tel 31 3333-4444", "telefone")])
def test_dado_pessoal_e_recusado(texto, tipo):
    with pytest.raises(ValueError, match=tipo):
        _reg(descricao=texto)


def test_dado_pessoal_tambem_na_acao_e_na_fonte():
    with pytest.raises(ValueError):
        _reg(acao="falar com a dona pelo 31 98888-7777")
    with pytest.raises(ValueError):
        _reg(fonte="joao@x.com")


def test_descricao_vazia_e_longa():
    with pytest.raises(ValueError, match="descrição"):
        _reg(descricao="   ")
    with pytest.raises(ValueError, match="caracteres"):
        _reg(descricao="a" * (gr.MAX_TEXTO + 1))


def test_numeros_de_area_ou_ano_nao_sao_telefone():
    assert gr.dados_pessoais("evento de 2024 afetou 5000 m² e 120 famílias") == []


def test_endereco_exato_gera_aviso():
    assert gr.tem_endereco_exato("na Rua das Flores, 123") and not gr.tem_endereco_exato("na encosta do bairro Jardim")


def test_ordenacao_abertos_primeiro_e_maior_pontuacao():
    a, b, c = _reg(prob_rotulo="1 - Rara", impacto_rotulo="1 - Insignificante"), _reg(status="Encerrado"), _reg()
    assert [r["id"] for r in gr.ordenar([a, b, c])] == [c["id"], a["id"], b["id"]]


def test_matriz_e_municipios_ignoram_encerrados():
    abertos, enc = _reg(), _reg(status="Controlado")
    m = gr.matriz([abertos, enc])
    assert m[0][3] == 1 and sum(map(sum, m)) == 1
    assert gr.por_municipio([abertos, enc]) == {"Betim": (1, "Muito alto")}


def test_revisao_vencida():
    r = _reg()
    assert not gr.precisa_revisar(r, HOJE) and gr.precisa_revisar(r, date(2026, 12, 19))
    assert not gr.precisa_revisar(_reg(status="Encerrado"), date(2027, 1, 1))


def test_csv_ida_e_volta_recalcula_pontuacao():
    r = _reg()
    texto = gr.para_csv([r])
    voltou, avisos = gr.de_csv(texto, MUNS, HOJE)
    assert avisos == [] and voltou == [r]
    adulterado = texto.replace(";20;Muito alto;", ";1;Baixo;").replace(";4;5;", ";5;5;")
    v, _ = gr.de_csv(adulterado, MUNS, HOJE)
    assert v[0]["pontuacao"] == 25 and v[0]["nivel"] == "Muito alto"  # recalculado, não confiado


def test_csv_protege_contra_formula_e_dado_pessoal():
    r = _reg(descricao="=HYPERLINK(\"http://x\")")
    assert "'=HYPERLINK" in gr.para_csv([r])
    assert gr.de_csv(gr.para_csv([r]), MUNS, HOJE)[0][0]["descricao"].startswith("=")  # volta sem a aspa
    sujo = gr.para_csv([_reg()]).replace("Córrego transborda", "fale com ana@x.com")
    v, avisos = gr.de_csv(sujo, MUNS, HOJE)
    assert v == [] and "dado pessoal" in avisos[0]


def test_csv_invalido():
    assert gr.de_csv("a;b\n1;2\n", MUNS, HOJE)[0] == []
    ruim = gr.para_csv([_reg()]).replace("Betim", "Cidade Inventada")
    v, avisos = gr.de_csv(ruim, MUNS, HOJE)
    assert v == [] and "inválido" in avisos[0]


def test_edicoes():
    r, s = _reg(), _reg(municipio="Contagem")
    nova = gr.aplicar_edicoes([r, s], {r["id"]: {"status": "Controlado", "acao": "vistoria feita", "revisar_em": "2027-01-10"},
                                       s["id"]: {"remover": True}}, HOJE)
    assert len(nova) == 1 and nova[0]["status"] == "Controlado" and nova[0]["acao"] == "vistoria feita" and nova[0]["revisar_em"] == "2027-01-10"
    assert gr.aplicar_edicoes([r], {r["id"]: {"acao": "ligar 31 99999-0000"}}, HOJE)[0]["acao"] == ""  # dado pessoal não entra


# ---------------- telas ----------------
def _tela(visao):
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["nav_principal"] = "Gestão de Riscos"
    at.session_state["visao_Gestão de Riscos"] = visao
    return at.run()


def test_menu_tem_a_secao():
    at = _tela("Situação agora")
    assert any("Preparação & Resposta" in o for o in at.radio(key="nav_principal").options)


def test_situacao_mostra_199_estado_das_fontes_e_aviso_de_limiares():
    at = _tela("Situação agora")
    assert not at.exception
    html = " ".join(m.value for m in at.markdown)
    assert "199 Defesa Civil" in html and "não recebe chamados" in html
    assert "Prioridade automática" in html and "Indisponível” significa que a consulta falhou" in html
    assert any("ao vivo" in m.value or "indisponível" in m.value or "cópia" in m.value for m in at.markdown)


def test_registro_comeca_vazio_e_recusa_dado_pessoal():
    at = _tela("Registro de riscos")
    assert not at.exception
    assert any("nenhum evento é inventado" in w.value for w in at.warning)
    assert any("só nesta sessão" in i.value for i in at.info)
    at.text_area[0].set_value("fale com maria@x.com")
    at.button[0].click().run()  # primeiro botão do formulário: salvar
    assert any("e-mail" in e.value for e in at.error)
    assert at.session_state["ormbh_gestao_riscos_registros"] == []


def test_registro_salva_e_mostra_matriz_e_download():
    at = _tela("Registro de riscos")
    at.text_area[0].set_value("Encosta com rachaduras no bairro Jardim, após chuva forte.")
    at.button[0].click().run()
    assert not at.exception
    regs = at.session_state["ormbh_gestao_riscos_registros"]
    assert len(regs) == 1 and regs[0]["pontuacao"] == 9 and regs[0]["nivel"] == "Moderado"
    assert any("Matriz de risco" in m.value for m in at.markdown)
    assert any(b.key == "gr_baixar" for b in at.get("download_button"))


def test_prepare_se_tem_contatos_e_orientacoes():
    at = _tela("Prepare-se & Contatos")
    assert not at.exception
    html = " ".join(m.value for m in at.markdown)
    assert "40199" in html and "Alerta de Emergência sem Fio" in html and "Golpe" in html
    assert len(at.expander) >= 5


def test_selo_lgpd_no_rodape_de_todas_as_secoes():
    for secao in ("Painel Geral", "Gestão de Riscos", "Configurações"):
        at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
        at.session_state["nav_principal"] = secao
        at.run()
        html = " ".join(m.value for m in at.markdown)
        assert "lgpd-selo" in html and "não coleta, não guarda nem divulga dados pessoais" in html, secao
