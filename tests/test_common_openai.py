"""Tests de common.openai_client.clasificar_si_no.

Cubre los hallazgos #2/#4/#5/#7:
- devuelve SI/NO, con default NO ante respuesta rara;
- reintenta ante errores transitorios (rate-limit) con backoff;
- ante error definitivo LEVANTA (no devuelve 'NO' silencioso), para que el
  caller deje la licitación pendiente en vez de cachear un NO falso;
- el texto externo de la licitación va en un bloque de datos delimitado.
"""
from types import SimpleNamespace

import pytest

from common.openai_client import clasificar_si_no


class Boom(Exception):
    """Excepción transitoria simulada (hace las veces de RateLimitError)."""


def _resp(content):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
    )


class FakeCompletions:
    def __init__(self, comportamiento):
        self._comp = comportamiento
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self._comp(len(self.calls))


class FakeClient:
    def __init__(self, comportamiento):
        self.chat = SimpleNamespace(completions=FakeCompletions(comportamiento))


def _clienta(comportamiento):
    return FakeClient(comportamiento)


def test_devuelve_si():
    client = _clienta(lambda n: _resp("SI"))
    assert clasificar_si_no("n", "d", "cli", "gpt-x", client=client) == "SI"


def test_respuesta_rara_cae_a_no():
    client = _clienta(lambda n: _resp("quizás"))
    assert clasificar_si_no("n", "d", "cli", "gpt-x", client=client) == "NO"


def test_reintenta_y_luego_tiene_exito():
    def comportamiento(n):
        if n == 1:
            raise Boom("429")
        return _resp("SI")

    client = _clienta(comportamiento)
    out = clasificar_si_no("n", "d", "cli", "gpt-x", client=client,
                           retryable_exc=(Boom,), sleep=lambda s: None)
    assert out == "SI"
    assert len(client.chat.completions.calls) == 2


def test_error_definitivo_levanta_no_devuelve_no():
    client = _clienta(lambda n: (_ for _ in ()).throw(Boom("429")))
    with pytest.raises(Boom):
        clasificar_si_no("n", "d", "cli", "gpt-x", client=client, retries=2,
                         retryable_exc=(Boom,), sleep=lambda s: None)


def test_pasa_timeout_y_delimita_datos():
    client = _clienta(lambda n: _resp("SI"))
    clasificar_si_no("NombreLic", "DescLic", "cli", "gpt-x",
                     client=client, timeout=17)
    kwargs = client.chat.completions.calls[0]
    assert kwargs["timeout"] == 17
    # El texto de la licitación debe ir marcado como datos, no instrucciones.
    contenido = " ".join(m["content"] for m in kwargs["messages"])
    assert "NombreLic" in contenido and "DescLic" in contenido
    assert "<licitacion>" in contenido  # bloque delimitado
