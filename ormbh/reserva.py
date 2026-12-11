"""Cópia em disco do último resultado bom de cada fonte ao vivo.

Serve para o caso em que o servidor reinicia (por exemplo, depois de um commit) e a fonte está fora do ar nesse
momento: em vez de uma tela vazia, o app mostra o último resultado bom, sempre marcado como reserva, com a hora dele.

- A cópia é só do servidor (pasta temporária do sistema, permissão 600); nunca vai para o repositório.
- Valem no máximo 6 horas; mais velha que isso é ignorada, porque dado velho de chuva ou alerta engana.
- Se o contêiner do Streamlit for recriado, a pasta temporária some e o app volta ao comportamento anterior.
- Qualquer erro aqui é engolido: a reserva nunca derruba uma tela.
"""
import os
import pickle
import re
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

IDADE_MAXIMA_S = 6 * 3600
INTERVALO_GRAVACAO_S = 60
_ULTIMA_GRAVACAO = {}


def pasta():
    return Path(os.environ.get("ORMBH_RESERVA_DIR") or Path(tempfile.gettempdir()) / "ormbh_reserva")


def _arquivo(chave):
    return pasta() / (re.sub(r"[^a-z0-9_-]", "_", str(chave).lower()) + ".pkl")


def gravar(chave, dados, quando, agora=None):
    """Grava no máximo uma vez por minuto por fonte, para não pesar em cada clique."""
    agora = time.time() if agora is None else agora
    if agora - _ULTIMA_GRAVACAO.get(chave, 0) < INTERVALO_GRAVACAO_S:
        return False
    try:
        pasta().mkdir(parents=True, exist_ok=True, mode=0o700)
        alvo = _arquivo(chave)
        tmp = alvo.with_suffix(".tmp")
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
            pickle.dump({"dados": dados, "quando": quando, "gravado": agora}, f)
        os.replace(tmp, alvo)
        _ULTIMA_GRAVACAO[chave] = agora
        return True
    except Exception:
        return False


def ler(chave, agora=None):
    """(dados, datahora_UTC) do disco, ou None se não houver, estiver velho ou ilegível."""
    agora = time.time() if agora is None else agora
    try:
        arq = _arquivo(chave)
        if agora - arq.stat().st_mtime > IDADE_MAXIMA_S:
            return None
        with open(arq, "rb") as f:
            reg = pickle.load(f)  # arquivo criado só por este app, em pasta privada do servidor
        quando = reg["quando"]
        if not isinstance(quando, datetime):
            return None
        if quando.tzinfo is None:
            quando = quando.replace(tzinfo=timezone.utc)
        return reg["dados"], quando
    except Exception:
        return None
