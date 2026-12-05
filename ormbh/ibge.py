"""Dados oficiais do IBGE (SIDRA): Censo 2022, PIB 2023 e VAB 2021."""
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests
import streamlit as st

from .config import IBGE_SIDRA, MUNICIPIOS_TODOS


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def normalizar_texto(valor):
    """Remove acentos e padroniza nomes para cruzamento."""
    texto = str(valor).strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]", "", texto)


def converter_numero(valor):
    """Converte números do SIDRA e arquivos CSV."""
    if pd.isna(valor):
        return np.nan

    texto = str(valor).strip()

    if texto in ("", "-", "...", "X"):
        return np.nan

    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")

    try:
        return float(texto)
    except ValueError:
        return np.nan


def sidra_consultar(tabela, variavel, periodo):
    """
    Consulta uma variável do SIDRA para todos os municípios.
    Retorna código IBGE, nome e valor.
    """

    caminho = f"{IBGE_SIDRA}/t/{tabela}/{{territorio}}/v/{variavel}/p/{periodo}"
    linhas = None
    ultimo_erro = None
    # Tenta só Minas Gerais (resposta leve) e, se falhar, o país inteiro.
    for territorio in ("n6/in%20n3%2031", "n6/all"):
        for _ in range(2):
            try:
                resposta = requests.get(
                    caminho.format(territorio=territorio),
                    timeout=(10, 45),
                    headers={"User-Agent": "ORMBH-IA/4.0"}
                )
                resposta.raise_for_status()
                linhas = resposta.json()
                break
            except Exception as erro:
                ultimo_erro = erro
        if linhas:
            break
    if not linhas:
        raise RuntimeError(f"SIDRA indisponível: {ultimo_erro}")

    if len(linhas) <= 1:
        raise ValueError(
            f"SIDRA não retornou dados para tabela {tabela}."
        )

    cabecalho = linhas[0]
    dados = pd.DataFrame(linhas[1:])

    # Identifica as colunas pela descrição retornada pelo SIDRA.
    codigo_coluna = next(
        (
            chave for chave, descricao in cabecalho.items()
            if "Município (Código)" in str(descricao)
        ),
        "D1C"
    )

    nome_coluna = next(
        (
            chave for chave, descricao in cabecalho.items()
            if str(descricao).strip() == "Município"
        ),
        "D1N"
    )

    valor_coluna = "V"

    if codigo_coluna not in dados.columns:
        raise ValueError(
            "Não foi possível identificar o código municipal no SIDRA."
        )

    resultado = pd.DataFrame({
        "codigo": (
            dados[codigo_coluna]
            .astype(str)
            .str.replace(r"\.0$", "", regex=True)
            .str.zfill(7)
        ),
        "nome_sidra": dados[nome_coluna],
        "valor": dados[valor_coluna].apply(converter_numero)
    })

    # Cruzamento por nome + UF (mais seguro que depender só do código).
    resultado["em_mg"] = resultado["nome_sidra"].astype(str).str.strip().str.endswith("- MG")
    resultado["chave"] = (
        resultado["nome_sidra"].astype(str)
        .str.replace(r"\s*-\s*[A-Z]{2}\s*$", "", regex=True)
        .apply(normalizar_texto)
    )

    return resultado


# ============================================================
# IBGE — CENSO 2022 E PIB MUNICIPAL 2023
# ============================================================

@st.cache_data(ttl=86400, show_spinner=False)
def carregar_dados_ibge():
    """
    Dados automáticos:
    Censo 2022: tabela 4709, variável 93.
    PIB 2023: tabela 5938.
    As consultas rodam em paralelo; falhas isoladas viram avisos, não travam o app.
    """

    base = pd.DataFrame({
        "codigo": list(MUNICIPIOS_TODOS.keys()),
        "municipio": list(MUNICIPIOS_TODOS.values())
    })
    base["chave"] = base["municipio"].apply(normalizar_texto)

    consultas = {
        "populacao_2022": (4709, 93, 2022),
        "pib_total_mil_reais": (5938, 37, 2023),
        # A tabela 5938 já publica PIB 2023, mas os componentes VAB 2022/2023
        # ainda aparecem como "..." na API; 2021 é o último período numérico.
        "vab_agropecuaria_mil_reais": (5938, 513, 2021),
        "vab_industria_mil_reais": (5938, 517, 2021),
        "vab_administracao_mil_reais": (5938, 525, 2021),
        "vab_servicos_mil_reais": (5938, 6575, 2021),
    }

    def buscar(item):
        coluna, (tabela, variavel, periodo) = item
        try:
            return coluna, sidra_consultar(tabela, variavel, periodo), None
        except Exception as erro:
            return coluna, None, str(erro)

    with ThreadPoolExecutor(max_workers=6) as pool:
        resultados = list(pool.map(buscar, consultas.items()))

    fontes, erros = [], []
    for coluna, dados, erro in resultados:
        if dados is None:
            base[coluna] = np.nan
            erros.append(f"{coluna}: {erro}")
            continue
        por_nome = (dados[dados["em_mg"]].drop_duplicates("chave")
                    .set_index("chave")["valor"])
        por_codigo = dados.drop_duplicates("codigo").set_index("codigo")["valor"]
        valores = base["chave"].map(por_nome)
        base[coluna] = valores.fillna(base["codigo"].map(por_codigo))
        fonte = "IBGE Censo 2022" if coluna == "populacao_2022" else "IBGE PIB 2023" if coluna == "pib_total_mil_reais" else "IBGE VAB 2021"
        if fonte not in fontes:
            fontes.append(fonte)

    return base.drop(columns=["chave"]), fontes, erros
