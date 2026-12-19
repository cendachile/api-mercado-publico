"""Test del fix #1: un fallo transitorio no debe borrar licitaciones activas.

`calcular_nuevas_activas` decide qué queda activo: se mantiene TODO salvo lo que
la API confirmó explícitamente como NO vigente. Las no verificadas (fallo de
red/parseo) se conservan para reintentar en la próxima corrida.
"""


def test_conserva_las_no_verificadas(vigencia):
    originales = {"A", "B", "C", "D"}
    # B confirmada no vigente; C tuvo un fallo transitorio (no está en no_vigentes).
    confirmadas_no_vigentes = {"B"}
    resultado = vigencia.calcular_nuevas_activas(originales, confirmadas_no_vigentes)
    assert resultado == {"A", "C", "D"}   # C se conserva pese al fallo


def test_saca_solo_las_confirmadas_no_vigentes(vigencia):
    originales = {"A", "B"}
    assert vigencia.calcular_nuevas_activas(originales, {"A", "B"}) == set()


def test_sin_no_vigentes_no_saca_nada(vigencia):
    originales = {"A", "B", "C"}
    assert vigencia.calcular_nuevas_activas(originales, set()) == {"A", "B", "C"}
