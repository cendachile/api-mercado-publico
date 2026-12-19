"""
Tests de common.fechas.dias_hasta_cierre.

El foco es el manejo correcto de timezone (el bug del review): fechas en UTC
(sufijo 'Z') o con offset deben compararse contra un 'ahora' en la misma zona,
no tratarse como hora local naive.

`dias_hasta_cierre` acepta un `ahora` opcional para poder testear sin depender
del reloj real.
"""
from datetime import datetime, timedelta, timezone

from common.fechas import dias_hasta_cierre

UTC = timezone.utc
CHILE = timezone(timedelta(hours=-3))


def test_usa_campo_directo_si_existe():
    assert dias_hasta_cierre({"DiasCierreLicitacion": "10"}) == 10


def test_campo_directo_tiene_prioridad_sobre_fecha():
    lic = {"DiasCierreLicitacion": 5,
           "Fechas": {"FechaCierre": "2030-12-31T23:59:59"}}
    assert dias_hasta_cierre(lic) == 5


def test_sin_datos_devuelve_none():
    assert dias_hasta_cierre({}) is None


def test_fecha_invalida_devuelve_none():
    assert dias_hasta_cierre({"Fechas": {"FechaCierre": "no-es-fecha"}}) is None


def test_fecha_naive_se_compara_con_ahora_naive():
    ahora = datetime(2026, 1, 1, 12, 0, 0)
    lic = {"Fechas": {"FechaCierre": "2026-01-11T12:00:00"}}
    assert dias_hasta_cierre(lic, ahora=ahora) == 10


def test_fecha_utc_con_z_se_compara_en_utc():
    # 10 días exactos en UTC. Con el bug viejo (rstrip('Z') + naive) esto se
    # desviaba por el offset de Chile.
    ahora = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)
    lic = {"Fechas": {"FechaCierre": "2026-01-11T12:00:00Z"}}
    assert dias_hasta_cierre(lic, ahora=ahora) == 10


def test_fecha_con_offset_explicito():
    ahora = datetime(2026, 1, 1, 12, 0, 0, tzinfo=CHILE)
    lic = {"Fechas": {"FechaCierre": "2026-01-11T12:00:00-03:00"}}
    assert dias_hasta_cierre(lic, ahora=ahora) == 10
