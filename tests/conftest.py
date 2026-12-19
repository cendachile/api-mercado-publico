"""
Infraestructura común para los tests.

`2_scoring.py` empieza con un dígito, así que no se puede importar con
`import 2_scoring`. Lo cargamos vía importlib y lo exponemos como fixture.
"""
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

RAIZ = Path(__file__).resolve().parent.parent

# La raíz del repo debe estar en sys.path para poder `import common` tanto en
# los tests como dentro de los scripts cargados vía importlib. Al ejecutar los
# scripts directamente esto ya ocurre (el dir del script queda en sys.path[0]).
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))


def _cargar_modulo(nombre_archivo: str, alias: str):
    ruta = RAIZ / nombre_archivo
    spec = importlib.util.spec_from_file_location(alias, str(ruta))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="session")
def scoring():
    """El módulo 2_scoring.py cargado como objeto."""
    return _cargar_modulo("2_scoring.py", "scoring_mod")


@pytest.fixture(scope="session")
def vigencia():
    """El módulo 5_comprobar_vigencia.py cargado como objeto."""
    return _cargar_modulo("5_comprobar_vigencia.py", "vigencia_mod")


@pytest.fixture(scope="session")
def filtro_ia():
    """El módulo 4_filtro_IA.py cargado como objeto."""
    return _cargar_modulo("4_filtro_IA.py", "filtro_ia_mod")


@pytest.fixture
def cfg():
    """
    Config de cliente falso con valores simples y redondos, elegidos para que
    los puntajes esperados se puedan calcular a mano en cada test.
    """
    return SimpleNamespace(
        NOMBRE_CLIENTE="TEST",
        DIRECTORIO_SALIDA="./resultados/test",
        PONDERACIONES={
            "match_tematico": 40,
            "viabilidad_financiera": 25,
            "oportunidad_temporal": 20,
            "ventaja_geografica": 15,
        },
        CATEGORIAS_UNSPSC_RELEVANTES=["86101500"],
        KEYWORDS_TEMATICAS=["educacion", "capacitacion"],
        KEYWORDS_PENALIZADORAS=["construccion"],
        PESO_CATEGORIA_UNSPSC=0.6,
        PESO_KEYWORDS=0.4,
        MIN_KEYWORDS_MATCH=2,
        PESO_NEGATIVO=1.5,
        AJUSTE_BALANCE_FACTOR=0.5,
        MONTO_MINIMO=1_000_000,
        MONTO_MAXIMO=900_000_000,
        MONTO_OPTIMO_MIN=5_000_000,
        MONTO_OPTIMO_MAX=50_000_000,
        DIAS_MINIMOS_PREPARACION=7,
        DIAS_OPTIMOS_PREPARACION=14,
        DIAS_MAXIMOS_BENEFICIO=30,
        REGIONES_PRIORITARIAS=["Región Metropolitana de Santiago"],
        SCORE_MINIMO_RESULTADO=30,
    )
