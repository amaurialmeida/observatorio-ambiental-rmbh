"""Visibilidade controlada pelo administrador: ocultar seções, visões, mapas e opções do público.

Como funciona
- Cada item tem uma chave de texto (ex.: "secao:Painel Geral", "visao:Relatórios/Caderno de Eventos",
  "bloco:painel_geral/mapa", "opcao:territorio_lente/Temperatura atual").
- A lista de chaves ocultas fica em `data/visibilidade.json`. Sem o arquivo, tudo aparece.
- Quem não é administrador nunca vê um item oculto. O administrador vê tudo, com a marca ❌ nos ocultos,
  e pode alternar ❌ (oculto ao público) / ✅ (visível a todos) no próprio item.
- A área Configurações > Administração nunca pode ser ocultada (evita se trancar para fora).
- Mudanças valem na hora para todos os visitantes, mas o arquivo no servidor do Streamlit Cloud se perde quando
  o app reinicia. Para tornar definitivo, use o botão "Salvar no GitHub" (precisa do Secret GITHUB_TOKEN)
  ou baixe o JSON e coloque em `data/visibilidade.json` do repositório.
Nada aqui guarda senha: a senha continua só em st.secrets["ADMIN_PASSWORD"].
"""
import base64
import json
from contextlib import contextmanager
from pathlib import Path

import requests
import streamlit as st

CAMINHO = Path(__file__).resolve().parent.parent / "data" / "visibilidade.json"
PROTEGIDOS = {"secao:Configurações", "visao:Configurações/Administração"}
CHAVE_ADMIN = "admin_ok_ormbh"
CHAVE_USUARIO = "usuario_ok_ormbh"
ICONE_OCULTAR = ":material/cancel:"      # ❌ oculto ao público (ação: ocultar)
ICONE_MOSTRAR = ":material/check_circle:"  # ✅ visível a todos (ação: mostrar)
ICONE_SO_ADMIN = ":material/lock:"          # só administradores (ação: restringir ainda mais)
ICONE_USUARIO = ":material/person:"         # oculto ao público, usuários veem (estado)
REPO_PADRAO = "amaurialmeida/observatorio-ambiental-rmbh"
CAMINHO_NO_REPO = "data/visibilidade.json"


# ---------- estado ----------
def eh_admin():
    return bool(st.session_state.get(CHAVE_ADMIN))


def definir_admin(valor):
    st.session_state[CHAVE_ADMIN] = bool(valor)


def eh_usuario():
    """Usuário comum com login (não administrador)."""
    return bool(st.session_state.get(CHAVE_USUARIO)) and not eh_admin()


def nivel_do_visitante():
    """0 = público, 1 = usuário com login, 2 = administrador."""
    return 2 if eh_admin() else 1 if eh_usuario() else 0


# Cada item oculto tem um nível: 1 = oculto ao público (usuários e administradores veem);
# 2 = só administradores veem. Arquivo: {"ocultos": [nível 1], "so_admin": [nível 2]}.
def carregar_niveis(caminho=None):
    try:
        dados = json.loads(Path(caminho or CAMINHO).read_text(encoding="utf-8"))
        niveis = {str(c): 1 for c in dados.get("ocultos", [])}
        niveis.update({str(c): 2 for c in dados.get("so_admin", [])})
        return {c: n for c, n in niveis.items() if c not in PROTEGIDOS}
    except Exception:
        return {}


def carregar(caminho=None):
    """Todos os itens ocultos para o público (nível 1 e 2)."""
    return set(carregar_niveis(caminho))


def _gravar_niveis(niveis, caminho=None):
    alvo = Path(caminho or CAMINHO)
    alvo.parent.mkdir(parents=True, exist_ok=True)
    niveis = {c: n for c, n in niveis.items() if c not in PROTEGIDOS and n in (1, 2)}
    dados = {"ocultos": sorted(c for c, n in niveis.items() if n == 1)}
    so_admin = sorted(c for c, n in niveis.items() if n == 2)
    if so_admin:
        dados["so_admin"] = so_admin
    alvo.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def nivel(chave, caminho=None):
    return carregar_niveis(caminho).get(chave, 0)


def oculto(chave, caminho=None):
    """Está oculto ao público? (qualquer nível). Use `aparece` para saber se ESTE visitante vê."""
    return nivel(chave, caminho) > 0


def definir_nivel(chave, novo, caminho=None):
    if chave in PROTEGIDOS:
        return
    niveis = carregar_niveis(caminho)
    if novo in (1, 2):
        niveis[chave] = novo
    else:
        niveis.pop(chave, None)
    _gravar_niveis(niveis, caminho)


def definir(chave, visivel, caminho=None):
    definir_nivel(chave, 0 if visivel else 1, caminho)


def aparece(chave):
    """Este visitante vê o item? Público só vê nível 0; usuário vê até 1; administrador vê tudo."""
    return nivel(chave) <= nivel_do_visitante()


# ---------- controles na tela ----------
def _alternar(chave):
    """Ciclo: visível a todos -> oculto ao público (usuários veem) -> só administradores -> visível a todos."""
    definir_nivel(chave, (nivel(chave) + 1) % 3)


TEXTOS_NIVEL = {
    0: "Visível a todos.",
    1: "Oculto ao público · usuários com login e administradores veem.",
    2: "Só administradores veem.",
}


def botao(chave, rotulo="", sufixo=""):
    """Botão ❌/✅ do administrador para um item (não aparece para o público)."""
    if not eh_admin() or chave in PROTEGIDOS:
        return
    n = nivel(chave)
    texto = [f"Ocultar {rotulo} do público", f"Deixar {rotulo} só para administradores", f"Mostrar {rotulo} a todos"][n].replace("  ", " ").strip()
    ajuda = f"Agora: {TEXTOS_NIVEL[n]} Clique para passar ao próximo estado."
    # ícones de fonte (Material): aparecem em qualquer navegador, ao contrário de emojis
    st.button(texto, key=f"vis_{chave}{sufixo}", help=ajuda, on_click=_alternar, args=(chave,),
              icon=[ICONE_OCULTAR, ICONE_SO_ADMIN, ICONE_MOSTRAR][n], type="secondary")


def visivel(chave, rotulo=""):
    """Use: `if visibilidade.visivel("bloco:x", "o mapa"): ...desenha o mapa...`.
    Para o administrador mostra o botão ❌/✅ e uma faixa quando o item está oculto ao público."""
    if eh_admin() and chave not in PROTEGIDOS:
        if oculto(chave):
            st.markdown(f"<div class='ocultoadmin'>{TEXTOS_NIVEL[nivel(chave)]} Você, administrador, ainda vê este item.</div>",
                        unsafe_allow_html=True)
        botao(chave, rotulo)
        return True
    return aparece(chave)


def opcoes(prefixo, lista):
    """Opções visíveis (o administrador vê todas) e função de rótulo que marca as ocultas com ❌."""
    lista = list(lista)
    visiveis = [o for o in lista if aparece(f"opcao:{prefixo}/{o}")]
    def formato(o):
        n = nivel(f"opcao:{prefixo}/{o}")
        return f"{o} ({['', 'oculto ao público', 'só administradores'][n]})" if eh_admin() and n else str(o)
    return visiveis, formato


def painel_opcoes(prefixo, lista):
    """Para o administrador: uma linha de botões, um por opção, logo abaixo do seletor.
    Ícone verde = visível a todos; ícone vermelho = oculto ao público. Clique alterna."""
    if not eh_admin():
        return
    lista = list(lista)
    st.caption("Administrador · clique para alternar · verde = visível a todos · pessoa = só com login · cadeado = só administradores")
    colunas = st.columns(len(lista)) if lista else []
    for col, o in zip(colunas, lista):
        chave = f"opcao:{prefixo}/{o}"
        n = nivel(chave)
        with col:
            st.button(o, key=f"vis_{chave}", on_click=_alternar, args=(chave,), width="stretch",
                      icon=[ICONE_MOSTRAR, ICONE_USUARIO, ICONE_SO_ADMIN][n],
                      type="primary" if n else "secondary",
                      help=f"Agora: {TEXTOS_NIVEL[n]} Clique para passar ao próximo estado.")


@contextmanager
def _nada():
    yield


def abas(prefixo, rotulos):
    """st.tabs com abas ocultas removidas para o público. Devolve {rótulo: contexto}; aba ausente = contexto vazio."""
    rotulos = list(rotulos)
    mostrar, formato = opcoes(prefixo, rotulos)
    if not mostrar:
        return {r: _nada() for r in rotulos}
    contextos = dict(zip(mostrar, st.tabs([formato(r) for r in mostrar])))
    if eh_admin():
        painel_opcoes(prefixo, rotulos)
    return {r: contextos.get(r, _nada()) for r in rotulos}


# ---------- salvar de forma definitiva ----------
def salvar_no_github(get=requests.get, put=requests.put):
    """Grava data/visibilidade.json no repositório (um commit). Precisa de GITHUB_TOKEN nos Secrets."""
    try:
        token = str(st.secrets.get("GITHUB_TOKEN", "")).strip()
        repo = str(st.secrets.get("GITHUB_REPO", REPO_PADRAO)).strip() or REPO_PADRAO
    except Exception:
        token, repo = "", REPO_PADRAO
    if not token:
        return False, "Falta o Secret GITHUB_TOKEN. Use o botão de baixar o JSON e envie ao repositório."
    url = f"https://api.github.com/repos/{repo}/contents/{CAMINHO_NO_REPO}"
    cab = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    try:
        atual = get(url, headers=cab, timeout=20)
        sha = atual.json().get("sha") if atual.status_code == 200 else None
        corpo = {"message": "Atualiza visibilidade de itens (" + {"admin": "administrador", "admin2": "administrador 2"}.get(
                     st.session_state.get("perfil_ormbh"), "administração") + ")",
                 "content": base64.b64encode(CAMINHO.read_bytes()).decode()}
        if sha:
            corpo["sha"] = sha
        r = put(url, headers=cab, json=corpo, timeout=20)
        if r.status_code in (200, 201):
            return True, "Salvo no GitHub. O Streamlit pode reiniciar o app em instantes para aplicar o novo commit."
        return False, f"O GitHub recusou a gravação (HTTP {r.status_code})."
    except Exception as exc:
        return False, f"Não foi possível falar com o GitHub: {exc.__class__.__name__}."


def painel_admin(secoes):
    """Painel central em Administração: todas as seções e visões com ❌/✅, salvar e baixar."""
    st.markdown("### Visibilidade para o público")
    st.caption("Cada clique passa ao próximo estado: visível a todos → oculto ao público (usuários com login ainda veem) → só administradores → visível a todos. Vale na hora. "
               "Para ficar permanente depois de reiniciar o app, use “Salvar no GitHub” ou baixe o arquivo.")
    for secao, visoes in secoes.items():
        if f"secao:{secao}" in PROTEGIDOS:
            continue
        with st.expander(secao + (" (oculta ao público)" if oculto(f"secao:{secao}") else "")):
            botao(f"secao:{secao}", "esta seção inteira")
            for nome, _ in visoes:
                chave = f"visao:{secao}/{nome}"
                if chave not in PROTEGIDOS:
                    botao(chave, f"a visão “{nome}”")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("💾 Salvar no GitHub (permanente)"):
            ok, msg = salvar_no_github()
            (st.success if ok else st.warning)(msg)
    with c2:
        st.download_button("⬇️ Baixar visibilidade.json", CAMINHO.read_text(encoding="utf-8") if CAMINHO.exists()
                           else json.dumps({"ocultos": []}), "visibilidade.json", "application/json")
    niveis = carregar_niveis()
    st.write(f"**Itens ocultos agora ({len(niveis)}):**" if niveis else "Nenhum item oculto: tudo está visível.")
    for c, n in sorted(niveis.items()):
        st.markdown(f"- `{c}` · {'só administradores' if n == 2 else 'oculto ao público'}")


# ---------- cobertura automática do projeto inteiro ----------
# Todo mapa, gráfico, tabela, imagem, quadro incorporado, título (subheader) e conjunto de abas passa a ter
# o botão ❌/✅, sem precisar editar página por página. O envoltório é instalado uma vez e só age dentro de
# uma visão (navegacao.exibir marca o contexto); fora dela (menu lateral, cabeçalho) nada muda.
ELEMENTOS = {
    "pydeck_chart": "mapa 3D", "plotly_chart": "gráfico", "bar_chart": "gráfico", "line_chart": "gráfico",
    "area_chart": "gráfico", "scatter_chart": "gráfico", "altair_chart": "gráfico", "map": "mapa",
    "image": "imagem", "dataframe": "tabela", "table": "tabela", "subheader": "título",
}
EXTRAS = {"html": "quadro incorporado", "st_folium": "mapa"}
CHAVE_CTX = "_vis_ctx"
CHAVE_BOTOES = "vis_botoes_inline"


def iniciar_contexto(secao, visao):
    """Chamado por navegacao.exibir a cada execução, antes de desenhar a visão. Visões protegidas ficam de fora."""
    if f"visao:{secao}/{visao}" in PROTEGIDOS:
        st.session_state[CHAVE_CTX] = None
    else:
        st.session_state[CHAVE_CTX] = {"escopo": f"{secao}/{visao}", "titulo": "topo", "n": {}}


def encerrar_contexto():
    st.session_state[CHAVE_CTX] = None


def _ctx():
    try:
        return st.session_state.get(CHAVE_CTX)
    except Exception:
        return None


def _chave_auto(tipo, texto_titulo=None):
    c = _ctx()
    if texto_titulo is not None:
        c["titulo"] = str(texto_titulo)[:60]
        c["n"] = {}
    base = f"{tipo}@{c['titulo']}"
    n = c["n"].get(base, 0) + 1
    c["n"][base] = n
    return f"auto:{c['escopo']}/{base}#{n}", c["titulo"]


def _mostrar_elemento(tipo, texto_titulo=None):
    """Decide se o elemento aparece; para o administrador desenha o botão ❌/✅ antes dele."""
    chave, titulo = _chave_auto(tipo, texto_titulo)
    if not eh_admin():
        return aparece(chave)
    if st.session_state.get(CHAVE_BOTOES, True):
        rotulo = f"{tipo} (após “{titulo}”)" if tipo != "título" else f"o título “{titulo}”"
        if oculto(chave):
            st.markdown(f"<div class='ocultoadmin'>{TEXTOS_NIVEL[nivel(chave)]} Você, administrador, ainda vê este item.</div>",
                        unsafe_allow_html=True)
        botao(chave, rotulo)
    return True


def _envolver(nome, original, vazio=None):
    tipo = ELEMENTOS.get(nome) or EXTRAS.get(nome, nome)

    def envoltorio(*a, **k):
        if _ctx() is None:
            return original(*a, **k)
        titulo = (a[0] if a else k.get("body")) if nome == "subheader" else None
        if not _mostrar_elemento(tipo, titulo):
            return vazio
        return original(*a, **k)

    envoltorio._ormbh_envolvido = True
    envoltorio.__wrapped__ = original
    return envoltorio


def _envolver_abas(original):
    def abas_envolvidas(tabs, *a, **k):
        c = _ctx()
        if c is None:
            return original(tabs, *a, **k)
        rotulos = list(tabs)
        escopo = f"aba:{c['escopo']}/{c['titulo']}"
        admin = eh_admin()
        mostrar = [r for r in rotulos if aparece(f"{escopo}/{r}")]
        if not mostrar:
            return [_nada() for _ in rotulos]
        reais = dict(zip(mostrar, original([f"{r} (oculta)" if admin and oculto(f"{escopo}/{r}") else r for r in mostrar], *a, **k)))
        if admin and st.session_state.get(CHAVE_BOTOES, True):
            with st.expander("Visibilidade das abas (administrador)", icon=":material/visibility:"):
                for r in rotulos:
                    botao(f"{escopo}/{r}", f"a aba “{r}”")
        return [reais.get(r, _nada()) for r in rotulos]

    abas_envolvidas._ormbh_envolvido = True
    return abas_envolvidas


def instalar():
    """Instala (uma única vez) os envoltórios nos elementos do Streamlit e do streamlit_folium."""
    import sys
    import streamlit.components.v1 as components
    for nome in ELEMENTOS:
        f = getattr(st, nome, None)
        if f is not None and not getattr(f, "_ormbh_envolvido", False):
            setattr(st, nome, _envolver(nome, f))
    if not getattr(st.tabs, "_ormbh_envolvido", False):
        st.tabs = _envolver_abas(st.tabs)
    if not getattr(components.html, "_ormbh_envolvido", False):
        components.html = _envolver("html", components.html)
    try:
        import streamlit_folium
        if not getattr(streamlit_folium.st_folium, "_ormbh_envolvido", False):
            streamlit_folium.st_folium = _envolver("st_folium", streamlit_folium.st_folium, vazio={})
    except Exception:
        pass
    # módulos do projeto que importaram st_folium pelo nome (from streamlit_folium import st_folium)
    for nome, mod in list(sys.modules.items()):
        if nome.startswith("ormbh") and mod is not None:
            f = getattr(mod, "st_folium", None)
            if f is not None and not getattr(f, "_ormbh_envolvido", False):
                setattr(mod, "st_folium", streamlit_folium.st_folium)


def chave_botoes_inline():
    """Interruptor do administrador: mostrar ou esconder os botões ❌/✅ dentro das telas."""
    if eh_admin():
        st.toggle("Mostrar botões de visibilidade dentro das telas", value=True, key=CHAVE_BOTOES)
