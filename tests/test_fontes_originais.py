"""Explorador das fontes originais (rede simulada): extrai links de arquivos e nunca estoura com fonte fora do ar."""
import importlib.util
import sys

from conftest import RAIZ

spec = importlib.util.spec_from_file_location("explorar_fo", RAIZ / "scripts" / "explorar_fontes_originais.py")
exp = importlib.util.module_from_spec(spec)
sys.modules["explorar_fo"] = exp
spec.loader.exec_module(exp)


class R:
    def __init__(self, texto, status=200, url="https://x.org/pagina"):
        self._c, self.status_code, self.url = texto.encode(), status, url
        self.headers = {"content-type": "text/html; charset=utf-8"}

    def iter_content(self, n):
        yield self._c

    def close(self):
        pass


def test_sondar_extrai_links_de_arquivos():
    html = '<a href="/dados/base.xlsx">x</a> <a href="https://y.org/a.csv?v=1">y</a> <a href="/sobre">z</a>'
    s = exp.sondar("https://x.org/pagina", get=lambda *a, **k: R(html))
    assert s["ok"] and s["links"] == ["https://x.org/dados/base.xlsx", "https://y.org/a.csv?v=1"]


def test_sondar_fonte_fora_do_ar():
    def cai(*a, **k):
        raise TimeoutError("lento")
    s = exp.sondar("https://x.org", get=cai)
    assert not s["ok"] and s["erro"] == "TimeoutError" and s["links"] == []


def test_busca_no_catalogo():
    todos = [("1", "População quilombola por município", "Censo"), ("2", "PIB", "PIB"), ("3", "Pessoas indígenas e alfabetização", "Censo")]
    assert [i for i, _, _ in exp.buscar_catalogo(todos, [["quilombola"]])] == ["1"]
    assert [i for i, _, _ in exp.buscar_catalogo(todos, [["indigena"]])] == ["3"]
