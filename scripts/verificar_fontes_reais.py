"""Teste com rede de verdade: consulta cada fonte ao vivo e confere se a resposta ainda tem o formato que o app espera.

Uso: python scripts/verificar_fontes_reais.py   (sai com código 1 se alguma fonte falhar)
Roda toda segunda no GitHub Actions (.github/workflows/verificar-fontes.yml) e abre um aviso (issue) se algo quebrar.
Não grava nada no repositório, então não reinicia o app. FIRMS_MAP_KEY é lida do ambiente (secret do repositório).
"""
import sys
import time
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from ormbh import saude  # noqa: E402


def _json(r):
    return r.json()


def _chuva(r):
    return isinstance(_json(r)["daily"]["precipitation_sum"], list)


def _temp(r):
    return isinstance(_json(r)["current"]["temperature_2m"], (int, float))


def _ar(r):
    return "us_aqi" in _json(r)["current"]


def _dengue(r):
    d = _json(r)
    return isinstance(d, list) and (not d or "nivel" in d[0])


def _inmet(r):
    d = _json(r)
    return isinstance(d, (dict, list))


def _focos(r):
    return "latitude" in r.text[:300].lower()


FORMATO = {"chuva": _chuva, "temp": _temp, "ar": _ar, "dengue": _dengue, "avisos_inmet": _inmet, "focos": _focos}


def verificar(get=requests.get, tentativas=2, pausa=5):
    resultado = []
    for chave, url, params in saude._sondas():
        msg, ok, ms = "", False, 0
        for n in range(tentativas):
            t0 = time.time()
            try:
                r = get(url, params=params or None, timeout=(5, 20), headers={"User-Agent": "ORMBH-IA/verificacao-semanal"})
                r.raise_for_status()
                ok = bool(FORMATO[chave](r))
                msg = "respondeu no formato esperado" if ok else "respondeu, mas o formato mudou"
            except Exception as exc:
                ok, msg = False, f"{exc.__class__.__name__}"
            ms = int((time.time() - t0) * 1000)
            if ok:
                break
            if n + 1 < tentativas:
                time.sleep(pausa)
        resultado.append({"chave": chave, "nome": saude.FONTES[chave][0], "provedor": saude.FONTES[chave][1],
                          "ok": ok, "ms": ms, "mensagem": msg})
    if not any(x["chave"] == "focos" for x in resultado):
        resultado.append({"chave": "focos", "nome": saude.FONTES["focos"][0], "provedor": saude.FONTES["focos"][1],
                          "ok": None, "ms": 0, "mensagem": "FIRMS_MAP_KEY não configurada no GitHub (não testada)"})
    return resultado


def relatorio(resultado):
    linhas = ["# Verificação semanal das fontes ao vivo", "", "| Fonte | Provedor | Resultado | Tempo |", "| --- | --- | --- | --- |"]
    for x in resultado:
        icone = "✅" if x["ok"] else "⚪" if x["ok"] is None else "❌"
        linhas.append(f"| {x['nome']} | {x['provedor']} | {icone} {x['mensagem']} | {x['ms']} ms |")
    return "\n".join(linhas) + "\n"


def main():
    resultado = verificar()
    texto = relatorio(resultado)
    print(texto)
    Path(RAIZ / "verificacao_fontes.md").write_text(texto, encoding="utf-8")
    return 1 if any(x["ok"] is False for x in resultado) else 0


if __name__ == "__main__":
    sys.exit(main())
