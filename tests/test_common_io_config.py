"""Tests de common.io_json y common.config_loader."""
import json

import pytest

from common.io_json import escribir_json, leer_json
from common.config_loader import cargar_config


# ---------------- io_json ----------------

def test_escribir_y_leer_roundtrip(tmp_path):
    dest = tmp_path / "sub" / "data.json"  # subcarpeta que aún no existe
    escribir_json(dest, {"a": 1, "ñ": "áéí"})
    assert leer_json(dest) == {"a": 1, "ñ": "áéí"}


def test_leer_archivo_inexistente_devuelve_default(tmp_path):
    assert leer_json(tmp_path / "nope.json", default=[]) == []


def test_leer_json_corrupto_devuelve_default(tmp_path):
    p = tmp_path / "malo.json"
    p.write_text("{esto no es json", encoding="utf-8")
    assert leer_json(p, default={}) == {}


# ---------------- config_loader ----------------

def test_cargar_config_ok(tmp_path):
    cfg = tmp_path / "x_config.py"
    cfg.write_text("NOMBRE_CLIENTE = 'X'\nMONTO_MINIMO = 100\n", encoding="utf-8")
    mod = cargar_config(cfg, requeridas=["NOMBRE_CLIENTE", "MONTO_MINIMO"])
    assert mod.NOMBRE_CLIENTE == "X"
    assert mod.MONTO_MINIMO == 100


def test_cargar_config_falta_clave_levanta_error(tmp_path):
    cfg = tmp_path / "y_config.py"
    cfg.write_text("NOMBRE_CLIENTE = 'Y'\n", encoding="utf-8")
    with pytest.raises(ValueError) as exc:
        cargar_config(cfg, requeridas=["NOMBRE_CLIENTE", "MONTO_MINIMO"])
    assert "MONTO_MINIMO" in str(exc.value)
