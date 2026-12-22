"""Cálculo de días hasta el cierre de una licitación.

Reemplaza las dos implementaciones divergentes que había en 2_scoring.py y
1_filtro_duro.py. La diferencia clave: las fechas con timezone (sufijo 'Z' o
offset) se comparan contra un 'ahora' en la MISMA zona, en vez de tratarse como
hora local naive (que era el bug del review).
"""
from datetime import datetime
from typing import Any, Dict, Optional


def _parse_fecha(fc: Any) -> Optional[datetime]:
    """Parsea una fecha ISO. 'Z' se interpreta como UTC (+00:00)."""
    s = str(fc).strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        # Fallback: recortar fracción de segundos u otros sufijos problemáticos.
        try:
            return datetime.fromisoformat(s.split(".")[0])
        except ValueError:
            return None


def dias_hasta_cierre(lic: Dict[str, Any], ahora: Optional[datetime] = None) -> Optional[int]:
    """Días que faltan para el cierre.

    Prioriza el campo `DiasCierreLicitacion`; si no está, calcula desde
    `Fechas.FechaCierre`. Devuelve None si no hay dato utilizable.

    `ahora` permite inyectar el instante de referencia (para tests); por defecto
    usa el reloj del sistema, en la misma zona que la fecha de cierre.
    """
    v = lic.get("DiasCierreLicitacion")
    if v is not None and str(v).strip() != "":
        try:
            return int(str(v).strip())
        except ValueError:
            pass

    fc = (lic.get("Fechas") or {}).get("FechaCierre")
    if not fc:
        return None

    dt = _parse_fecha(fc)
    if dt is None:
        return None

    if ahora is None:
        # Comparar en la misma zona que la fecha parseada.
        ahora = datetime.now(dt.tzinfo) if dt.tzinfo is not None else datetime.now()

    return (dt - ahora).days
