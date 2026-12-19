"""Tests de common.http.safe_get.

safe_get recibe `getter` y `sleep` inyectables para testear sin red ni esperas
reales. Cubre: éxito, reintentos ante error/no-200, backoff, y que el secreto
(ticket) NUNCA aparezca en los logs (hallazgo #3 del review).
"""
import logging

from common.http import safe_get

BASE = "https://api.mercadopublico.cl/servicios/v1/publico/licitaciones.json"
TICKET = "EF2AF107-D5E2-4D89-A1BA-8EA47735905E"


class FakeResp:
    def __init__(self, status_code):
        self.status_code = status_code


def test_devuelve_respuesta_en_200():
    r = safe_get(BASE, params={"codigo": "123"},
                 getter=lambda *a, **k: FakeResp(200), sleep=lambda s: None)
    assert r is not None and r.status_code == 200


def test_reintenta_y_devuelve_none_tras_agotar():
    llamadas = {"n": 0}

    def getter(*a, **k):
        llamadas["n"] += 1
        return FakeResp(500)

    r = safe_get(BASE, retries=3, getter=getter, sleep=lambda s: None)
    assert r is None
    assert llamadas["n"] == 3


def test_reintenta_ante_excepcion():
    llamadas = {"n": 0}

    def getter(*a, **k):
        llamadas["n"] += 1
        raise ConnectionError("boom")

    r = safe_get(BASE, retries=2, getter=getter, sleep=lambda s: None)
    assert r is None
    assert llamadas["n"] == 2


def test_aplica_backoff_entre_reintentos():
    esperas = []
    safe_get(BASE, retries=3, backoff=[5, 10, 20], jitter=0,
             getter=lambda *a, **k: FakeResp(503),
             sleep=lambda s: esperas.append(s))
    # Duerme entre intentos, no después del último -> 2 esperas para 3 intentos.
    assert esperas == [5, 10]


def test_no_loguea_el_ticket(caplog):
    with caplog.at_level(logging.WARNING):
        safe_get(BASE, params={"codigo": "123", "ticket": TICKET},
                 retries=1, getter=lambda *a, **k: FakeResp(500),
                 sleep=lambda s: None)
    texto = caplog.text
    assert TICKET not in texto        # el secreto no se filtró
    assert "mercadopublico.cl" in texto  # pero sí sabemos a dónde fue
