"""Carga y validación de configs de cliente (`*_config.py`).

Unifica `cargar_config` (1_filtro_duro, 2_scoring) y `cargar_config_cliente`
(4_filtro_IA, 5_comprobar_vigencia). Cada paso pasa la lista de claves que
necesita; si falta alguna, se levanta un error claro.
"""
import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Iterable, Union

_Path = Union[str, Path]


def cargar_config(path: _Path, requeridas: Iterable[str] = ()) -> ModuleType:
    p = Path(path)
    spec = importlib.util.spec_from_file_location(p.stem, str(p))
    if spec is None or spec.loader is None:
        raise ImportError(f"No se pudo cargar el config: {p}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    faltan = [k for k in requeridas if not hasattr(mod, k)]
    if faltan:
        raise ValueError(f"{p.name}: faltan claves en config: {faltan}")
    return mod
