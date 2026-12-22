"""Test del fix #2: un error de API NO debe cachearse como 'NO'.

`evaluar_licitacion` devuelve la decisión real (SI/NO) o `None` si la llamada
falla. El `None` señaliza "pendiente": el caller no lo escribe en la memoria, así
la licitación se reintenta en la próxima corrida en vez de quedar marcada NO.
"""
from types import SimpleNamespace


def _resp(content):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )


def _client(comportamiento):
    comp = SimpleNamespace(create=lambda **k: comportamiento())
    return SimpleNamespace(chat=SimpleNamespace(completions=comp))


LIC = {"CodigoExterno": "X1", "Nombre": "n", "Descripcion": "d"}


def test_evaluar_devuelve_decision_real(filtro_ia):
    client = _client(lambda: _resp("SI"))
    codigo, decision, _, _ = filtro_ia.evaluar_licitacion(
        LIC, "cli", "gpt-x", "TEST", client=client, sleep=lambda s: None)
    assert codigo == "X1"
    assert decision == "SI"


def test_evaluar_devuelve_none_ante_error(filtro_ia):
    def explota():
        raise RuntimeError("API caída")

    client = _client(explota)
    codigo, decision, _, _ = filtro_ia.evaluar_licitacion(
        LIC, "cli", "gpt-x", "TEST", client=client, sleep=lambda s: None)
    assert codigo == "X1"
    assert decision is None   # NO se degrada a "NO"
