"""Lectura y escritura de JSON.

Unifica las copias repartidas por los pasos. A diferencia de las versiones
originales (`except Exception: return default`), acá NO se traga cualquier
excepción: un archivo inexistente devuelve el default en silencio, pero un JSON
corrupto o un error de OS se loguea antes de devolver el default.
"""
import json
import logging
from pathlib import Path
from typing import Any, Union

logger = logging.getLogger(__name__)

_Path = Union[str, Path]


def leer_json(path: _Path, default: Any = None) -> Any:
    p = Path(path)
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except (json.JSONDecodeError, OSError, UnicodeDecodeError) as e:
        logger.warning("No se pudo leer JSON %s: %s", p, e)
        return default


def escribir_json(path: _Path, data: Any) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
