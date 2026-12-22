"""
Tests de caracterización para las funciones puras de 2_scoring.py.

Cada valor esperado se calcula a mano en el docstring/comentario del test,
de forma independiente al código, para que el test valide de verdad la lógica
y no solo "lo que el código hace hoy".
"""
from datetime import datetime, timedelta

import pytest


# ----------------------------------------------------------------------
# slug
# ----------------------------------------------------------------------

def test_slug_reemplaza_no_alfanumericos_por_guion_bajo(scoring):
    assert scoring.slug("Hola Mundo") == "hola_mundo"


def test_slug_recorta_guiones_bajos_de_los_extremos(scoring):
    assert scoring.slug("  eje!! ") == "eje"


# ----------------------------------------------------------------------
# extraer_unspsc
# ----------------------------------------------------------------------

def test_extraer_unspsc_devuelve_solo_codigos_numericos(scoring):
    lic = {"Items": {"Listado": [
        {"CodigoCategoria": "86101500"},
        {"CodigoCategoria": "  93151500 "},  # con espacios -> se limpia
        {"CodigoCategoria": "ABC123"},        # no es dígito puro -> se descarta
        {"CodigoCategoria": ""},              # vacío -> se descarta
    ]}}
    assert scoring.extraer_unspsc(lic) == ["86101500", "93151500"]


def test_extraer_unspsc_sin_items_devuelve_lista_vacia(scoring):
    assert scoring.extraer_unspsc({}) == []


# ----------------------------------------------------------------------
# dias_hasta_cierre
# ----------------------------------------------------------------------

def test_dias_usa_campo_directo_si_existe(scoring):
    assert scoring.dias_hasta_cierre({"DiasCierreLicitacion": "10"}) == 10


def test_dias_campo_directo_tiene_prioridad_sobre_fecha(scoring):
    # Aunque haya FechaCierre, el campo directo manda.
    lic = {"DiasCierreLicitacion": 5,
           "Fechas": {"FechaCierre": "2030-12-31T23:59:59"}}
    assert scoring.dias_hasta_cierre(lic) == 5


def test_dias_sin_datos_devuelve_none(scoring):
    assert scoring.dias_hasta_cierre({}) is None


def test_dias_fecha_invalida_devuelve_none(scoring):
    lic = {"Fechas": {"FechaCierre": "no-es-fecha"}}
    assert scoring.dias_hasta_cierre(lic) is None


def test_dias_calcula_desde_fecha_cierre_futura(scoring):
    # Fecha 10 días y 1 hora en el futuro -> deben quedar 10 días completos.
    futuro = datetime.now() + timedelta(days=10, hours=1)
    lic = {"Fechas": {"FechaCierre": futuro.isoformat()}}
    assert scoring.dias_hasta_cierre(lic) == 10


# ----------------------------------------------------------------------
# score_viabilidad_financiera
# ----------------------------------------------------------------------

def test_viabilidad_sin_monto_devuelve_50(scoring, cfg):
    val, _ = scoring.score_viabilidad_financiera({"MontoEstimado": None}, cfg)
    assert val == 50.0


def test_viabilidad_monto_negativo_devuelve_0(scoring, cfg):
    val, _ = scoring.score_viabilidad_financiera({"MontoEstimado": -100}, cfg)
    assert val == 0.0


def test_viabilidad_monto_en_rango_optimo_devuelve_100(scoring, cfg):
    # 10M está dentro de [5M, 50M]
    val, _ = scoring.score_viabilidad_financiera({"MontoEstimado": 10_000_000}, cfg)
    assert val == 100.0


def test_viabilidad_bajo_el_optimo_interpola_lineal(scoring, cfg):
    # monto=3M, lo=1M, a=5M -> (3M-1M)/(5M-1M)*100 = 2/4*100 = 50
    val, _ = scoring.score_viabilidad_financiera({"MontoEstimado": 3_000_000}, cfg)
    assert val == pytest.approx(50.0)


def test_viabilidad_sobre_el_optimo_interpola_lineal(scoring, cfg):
    # monto=100M, b=50M, hi=900M -> (900M-100M)/(900M-50M)*100 = 800/850*100
    val, _ = scoring.score_viabilidad_financiera({"MontoEstimado": 100_000_000}, cfg)
    assert val == pytest.approx(800 / 850 * 100)


# ----------------------------------------------------------------------
# score_oportunidad_temporal
# ----------------------------------------------------------------------

def test_temporal_sin_fecha_devuelve_0(scoring, cfg):
    val, _ = scoring.score_oportunidad_temporal({}, cfg)
    assert val == 0.0


def test_temporal_bajo_el_minimo_devuelve_0(scoring, cfg):
    # 7 <= DIAS_MINIMOS_PREPARACION (7) -> 0
    val, _ = scoring.score_oportunidad_temporal({"DiasCierreLicitacion": 7}, cfg)
    assert val == 0.0


def test_temporal_sobre_el_optimo_devuelve_100(scoring, cfg):
    # 14 >= DIAS_OPTIMOS_PREPARACION (14) -> 100
    val, _ = scoring.score_oportunidad_temporal({"DiasCierreLicitacion": 14}, cfg)
    assert val == 100.0


def test_temporal_entre_minimo_y_optimo_interpola(scoring, cfg):
    # d=10, min=7, opt=14, rng=7 -> (10-7)/7*100
    val, _ = scoring.score_oportunidad_temporal({"DiasCierreLicitacion": 10}, cfg)
    assert val == pytest.approx((10 - 7) / 7 * 100)


# ----------------------------------------------------------------------
# score_ventaja_geografica
# ----------------------------------------------------------------------

def test_geografica_region_prioritaria_devuelve_100(scoring, cfg):
    lic = {"Comprador": {"RegionUnidad": "Región Metropolitana de Santiago"}}
    val, _ = scoring.score_ventaja_geografica(lic, cfg)
    assert val == 100.0


def test_geografica_region_no_prioritaria_devuelve_0(scoring, cfg):
    lic = {"Comprador": {"RegionUnidad": "Región de Valparaíso"}}
    val, _ = scoring.score_ventaja_geografica(lic, cfg)
    assert val == 0.0


def test_geografica_sin_comprador_devuelve_0(scoring, cfg):
    val, _ = scoring.score_ventaja_geografica({}, cfg)
    assert val == 0.0


# ----------------------------------------------------------------------
# combinar_scores
# ----------------------------------------------------------------------

def test_combinar_todos_100_da_100(scoring, cfg):
    subs = {"match_tematico": 100, "viabilidad_financiera": 100,
            "oportunidad_temporal": 100, "ventaja_geografica": 100}
    assert scoring.combinar_scores(subs, cfg) == 100.0


def test_combinar_ponderado(scoring, cfg):
    # (40*50 + 25*80 + 20*100 + 15*0) / 100 = (2000+2000+2000+0)/100 = 60
    subs = {"match_tematico": 50, "viabilidad_financiera": 80,
            "oportunidad_temporal": 100, "ventaja_geografica": 0}
    assert scoring.combinar_scores(subs, cfg) == 60.0


# ----------------------------------------------------------------------
# score_match_tematico  (la lógica más rica: UNSPSC + keywords + balance +/-)
# ----------------------------------------------------------------------

def _lic(nombre="", desc="", codigos=None):
    lic = {"Nombre": nombre, "Descripcion": desc}
    if codigos:
        lic["Items"] = {"Listado": [{"CodigoCategoria": c} for c in codigos]}
    return lic


def test_tematico_match_perfecto_se_topa_en_100(scoring, cfg):
    # UNSPSC exacto (1.0) + 2 keywords positivas -> base=100.
    # balance positivo empuja sobre 100 y debe quedar clampeado en 100.
    lic = _lic(nombre="curso de educacion", desc="capacitacion laboral",
               codigos=["86101500"])
    val, meta = scoring.score_match_tematico(lic, cfg)
    assert val == 100.0
    assert meta["keywords_count"] == 2
    assert meta["unspsc_best"] == 1.0


def test_tematico_sin_señales_da_0(scoring, cfg):
    val, meta = scoring.score_match_tematico(_lic(nombre="algo neutro"), cfg)
    assert val == 0.0
    assert meta["keywords_count"] == 0
    assert meta["penalizadoras_count"] == 0


def test_tematico_profundidad_unspsc_parcial(scoring, cfg):
    # codigo "86101599" vs relevante "86101500": coinciden 6 dígitos -> depth 0.8
    # sin keywords -> base = 0.6*0.8*100 = 48, balance 0 -> 48
    lic = _lic(codigos=["86101599"])
    val, meta = scoring.score_match_tematico(lic, cfg)
    assert val == pytest.approx(48.0)
    assert meta["unspsc_best"] == 0.8


def test_tematico_penalizadora_reduce_el_score(scoring, cfg):
    # UNSPSC 1.0, 0 keywords positivas, 1 penalizadora ("construccion").
    # base = 0.6*1.0*100 = 60
    # balance = (0 - 1*1.5) / (0 + 1 + 1) = -0.75
    # ajustado = 60 * (1 + (-0.75 * 0.5)) = 60 * 0.625 = 37.5
    lic = _lic(desc="obra de construccion", codigos=["86101500"])
    val, meta = scoring.score_match_tematico(lic, cfg)
    assert val == pytest.approx(37.5)
    assert meta["penalizadoras_count"] == 1
