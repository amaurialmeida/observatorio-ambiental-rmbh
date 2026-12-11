"""Perfis de acesso e limite de tentativas de senha.

Perfis (a senha digitada define o perfil; as senhas ficam só em st.secrets, nunca no repositório):
- visitante: sem login, vê só o que está visível ao público;
- usuario (USER_PASSWORD): vê também o que o administrador marcou como "só usuários e administradores";
- admin (ADMIN_PASSWORD) e admin2 (ADMIN2_PASSWORD): idênticos, controlam a visibilidade e a Administração.

Limite de tentativas
- por sessão: 5 erros seguidos bloqueiam por 15 min; a cada novo bloqueio o tempo dobra (até 2 h);
- global (todas as sessões, enquanto o app estiver rodando): 20 erros em 15 min bloqueiam o login de todos por 15 min.
O bloqueio global vive na memória do servidor: reiniciar o app o zera. O Streamlit não informa o IP do visitante.
"""
import hmac
import time

import streamlit as st

CHAVE_PERFIL = "perfil_ormbh"
CHAVE_USUARIO = "usuario_ok_ormbh"
CHAVE_ESTADO = "acesso_estado_ormbh"
SEGREDOS = {"admin": "ADMIN_PASSWORD", "admin2": "ADMIN2_PASSWORD", "usuario": "USER_PASSWORD"}
NOMES = {"admin": "administrador", "admin2": "administrador 2", "usuario": "usuário"}
MAX_SESSAO = 5
BLOQUEIO_BASE_S = 900
BLOQUEIO_MAX_S = 7200
MAX_GLOBAL = 20
JANELA_GLOBAL_S = 900
_GLOBAL = {"falhas": [], "ate": 0.0}


def reiniciar_global():
    _GLOBAL["falhas"].clear()
    _GLOBAL["ate"] = 0.0


def senhas_configuradas():
    """{perfil: senha} só com o que está preenchido nos Secrets."""
    saida = {}
    for perfil, chave in SEGREDOS.items():
        try:
            valor = str(st.secrets.get(chave, "")).strip()
        except Exception:
            valor = ""
        if valor:
            saida[perfil] = valor
    return saida


def identificar(senha, senhas):
    """Perfil da senha digitada, ou None. Compara com todas, sem parar na primeira, para não variar o tempo."""
    achado = None
    digitada = str(senha).encode("utf-8")
    for perfil in ("admin", "admin2", "usuario"):
        if perfil in senhas and hmac.compare_digest(digitada, senhas[perfil].encode("utf-8")) and achado is None:
            achado = perfil
    return achado


def _estado(estado=None):
    estado = st.session_state if estado is None else estado
    return estado.setdefault(CHAVE_ESTADO, {"erros": 0, "bloqueios": 0, "ate": 0.0})


def segundos_bloqueado(estado=None, agora=None):
    agora = time.time() if agora is None else agora
    return max(0, int(max(_estado(estado)["ate"], _GLOBAL["ate"]) - agora + 0.999))


def registrar_falha(estado=None, agora=None):
    agora = time.time() if agora is None else agora
    e = _estado(estado)
    e["erros"] += 1
    if e["erros"] >= MAX_SESSAO:
        e["bloqueios"] += 1
        e["ate"] = agora + min(BLOQUEIO_BASE_S * 2 ** (e["bloqueios"] - 1), BLOQUEIO_MAX_S)
        e["erros"] = 0
    _GLOBAL["falhas"] = [t for t in _GLOBAL["falhas"] if agora - t < JANELA_GLOBAL_S] + [agora]
    if len(_GLOBAL["falhas"]) >= MAX_GLOBAL:
        _GLOBAL["ate"] = agora + BLOQUEIO_BASE_S
        _GLOBAL["falhas"] = []


def registrar_sucesso(estado=None):
    _estado(estado)["erros"] = 0


def perfil():
    return st.session_state.get(CHAVE_PERFIL)


def entrar(novo):
    from . import visibilidade
    st.session_state[CHAVE_PERFIL] = novo
    visibilidade.definir_admin(novo in ("admin", "admin2"))
    st.session_state[CHAVE_USUARIO] = novo == "usuario"


def sair():
    from . import visibilidade
    visibilidade.definir_admin(False)
    for chave in (CHAVE_PERFIL, CHAVE_USUARIO):
        st.session_state.pop(chave, None)


def minutos(segundos):
    return max(1, -(-segundos // 60))
