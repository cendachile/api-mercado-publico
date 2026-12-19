"""GET con reintentos, backoff y logging que no filtra secretos.

Unifica los `safe_get` de 0_actualizar y 5_comprobar. Dos diferencias clave
frente al original (hallazgo #3 del review):

- La request se arma con `params=` (no interpolando la query en la URL), así el
  ticket/api_key no viaja concatenado a mano.
- Solo se loguea la URL SIN query, de modo que el secreto nunca llega al log.
"""
import logging
import random
import time
from typing import Callable, Optional, Sequence
from urllib.parse import urlsplit, urlunsplit

import requests

logger = logging.getLogger(__name__)

_BACKOFF_DEFECTO: Sequence[float] = (5, 10, 20)


def _redact(url: str) -> str:
    """Devuelve la URL sin query ni fragmento (para logs sin secretos)."""
    partes = urlsplit(url)
    return urlunsplit((partes.scheme, partes.netloc, partes.path, "", ""))


def safe_get(
    url: str,
    params: Optional[dict] = None,
    headers: Optional[dict] = None,
    retries: int = 3,
    backoff: Sequence[float] = _BACKOFF_DEFECTO,
    timeout: float = 30,
    jitter: float = 1.0,
    getter: Callable[..., requests.Response] = requests.get,
    sleep: Callable[[float], None] = time.sleep,
) -> Optional[requests.Response]:
    """GET robusto. Devuelve la Response con status 200, o None si se agotaron
    los reintentos. Reintenta ante excepción o status != 200 (incluye 429)."""
    for i in range(retries):
        try:
            r = getter(url, params=params, headers=headers, timeout=timeout)
            if r.status_code == 200:
                return r
            logger.warning("GET %s -> %s", _redact(url), r.status_code)
        except Exception as e:  # red, timeout, DNS, etc.
            logger.warning("Excepción GET %s: %s", _redact(url), e)

        if i < retries - 1:
            espera = backoff[min(i, len(backoff) - 1)]
            if jitter:
                espera += random.uniform(0, jitter)
            sleep(espera)

    return None
