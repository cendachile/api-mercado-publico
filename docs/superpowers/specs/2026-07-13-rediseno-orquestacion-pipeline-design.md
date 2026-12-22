# Rediseño de la orquestación del pipeline de licitaciones (Fase 4)

**Fecha:** 2026-07-13
**Estado:** Aprobado (diseño)
**Enfoque elegido:** A — Orquestador mejorado + paquete `common/` compartido

## Objetivo

Mejorar **confiabilidad** y **mantenibilidad** del pipeline de licitaciones de forma
**incremental y de bajo riesgo**, reusando la lógica que ya funciona (sin reescritura).
Se arreglan todos los hallazgos del code review de la Fase 3 (ver
`memory/review-pipeline-fase3.md`).

## Restricciones y decisiones tomadas

- **Ejecución:** siempre `python RUN.py` completo. No es requisito preservar el correr
  pasos sueltos (pero los scripts siguen siendo ejecutables solos, sale gratis).
- **Ante fallo:** re-run completo seguro (idempotente). NO se construye checkpoint/resume.
  RUN.py sigue cortando en el primer error.
- **Sin frameworks de workflow** (Prefect/Luigi): YAGNI a esta escala.
- **Sin renombrar** los pasos `0_..6_` ni refactorizar sus entrypoints: bajo riesgo.
- **#6 simple:** `3_resumen` deja de borrar las fuentes y las deja en su lugar (no se
  agrega archivado). Tradeoff aceptado: los `resultados_consolidados_*.json` /
  `scoring_*.json` se acumulan con el tiempo; se limpia a mano si molesta.

## Arquitectura

Los 7 scripts y `RUN.py` se mantienen en su lugar. Se agrega un paquete `common/` con la
lógica reutilizable, hoy duplicada y/o mal resuelta.

```
mercado_publico/
├── RUN.py                      # orquestador (mejorado)
├── 0_..6_*.py                  # pasos (ejecutables solos; ahora importan common/)
├── common/                     # NUEVO
│   ├── __init__.py
│   ├── io_json.py              # leer/escribir JSON (unifica ~4 copias)
│   ├── config_loader.py        # cargar+validar *_config.py (unifica cargar_config de 1/2/4/5)
│   ├── fechas.py               # UN solo dias_hasta_cierre, timezone-correcto
│   ├── http.py                 # safe_get con backoff/429 + logging SIN filtrar el ticket
│   └── openai_client.py        # wrapper openai>=1.0 con timeout + retry en 429
└── tests/                      # extiende la suite de la Fase 2
```

**Por qué funciona el import:** `common/` es un paquete importable normal (no empieza con
dígito). Al correr `python 5_comprobar_vigencia.py` el directorio del script queda en
`sys.path[0]`, así que `from common import http` resuelve sin trucos. RUN.py sigue
lanzando cada paso por subprocess desde la raíz del repo.

**Flujo de datos:** sin cambios de fondo — sigue siendo por archivos en disco entre pasos.
Solo se hace robusto. No se introduce estado en memoria compartido entre pasos.

## Componentes de `common/`

Cada módulo tiene una sola responsabilidad, interfaz clara y es testeable en aislamiento.

- **`io_json.py`** — `leer_json(path, default)` / `escribir_json(path, data)`. Unifica las
  copias repartidas. El manejo de error no traga silenciosamente excepciones inesperadas
  (loguea antes de devolver default).
- **`config_loader.py`** — carga un `*_config.py` vía importlib y valida las claves
  obligatorias, levantando un error claro si faltan. Unifica `cargar_config` (hoy en
  `1_filtro_duro` y `2_scoring`) y `cargar_config_cliente` (en `4_filtro_IA` y
  `5_comprobar_vigencia`).
- **`fechas.py`** — una sola `dias_hasta_cierre(lic)` con manejo correcto de timezone
  (hoy hay dos implementaciones distintas en `2_scoring` y `1_filtro_duro`, y ambas mezclan
  naive/UTC). Prioriza `DiasCierreLicitacion`; si no, parsea `Fechas.FechaCierre`
  respetando el offset.
- **`http.py`** — `safe_get(url, params=..., ...)` con reintentos y backoff exponencial,
  consciente de 429. Construye la request con `params=` (no f-string) y **loguea la URL
  redactada** (sin query/ticket). Usado por `0_actualizar` y `5_comprobar`.
- **`openai_client.py`** — wrapper sobre `openai>=1.0`: `OpenAI().chat.completions.create`,
  con `timeout` explícito y retry con backoff ante `RateLimitError`. Expone una función de
  clasificación SI/NO. Ante error definitivo **levanta** (no devuelve "NO" silencioso).

## Arreglos de comportamiento (hallazgos del review)

### ALTO

**#1 — `5_comprobar_vigencia`: no borrar activas por fallo transitorio**
Nueva semántica: solo se saca de `activas` una licitación que la API confirma
explícitamente como NO vigente. Tres categorías:
- confirmada vigente → se mantiene
- confirmada no vigente → se saca
- **no verificada** (sin respuesta tras reintentos, o error de parseo) → **se mantiene**

`nuevas_activas = confirmadas_vigentes ∪ no_verificadas`. La decisión se extrae a una
función pura testeable.

**#2 — `4_filtro_IA`: no cachear "NO" ante error de API**
Si la clasificación falla (error/timeout/429), NO se escribe en la memoria por-hash → la
licitación queda pendiente y se reintenta en la próxima corrida. Solo se cachea un SI/NO
real del modelo.

### MEDIO / BAJO

- **#6 — `3_resumen` deja de borrar las fuentes** (`os.remove`). Re-run idempotente.
- **#3 — ticket en log** → resuelto en `common/http.py` (params + log redactado).
- **#4 — sin timeout OpenAI** → `common/openai_client.py` fija timeout.
- **#5 — sin backoff 429** → retry con backoff en el wrapper; junto con #2, un 429 ya no se
  cachea como NO.
- **#7 — prompt injection** → el texto externo de la licitación va en un bloque claramente
  delimitado marcado como *datos, no instrucciones*; se mantiene el guard estricto SI/NO
  con default a NO.
- **openai 0.28 → ≥1.0** en `requirements.txt` y uso de la API nueva.

## Orquestador (`RUN.py`)

Se mantiene subprocess + corte en el primer error. Mejoras:
- Log unificado a `log/run.log` con timestamp, inicio/fin y duración por paso.
- Resumen final claro: qué paso corrió, cuál falló y con qué código.
- Mensaje explícito de que el flujo es re-ejecutable completo sin daño.

## Manejo de errores (unificado)

- Fallos transitorios de API se absorben dentro de `common/http.py` y
  `common/openai_client.py` (reintento/backoff); si persisten, se propagan visibles.
- Los pasos dejan de tragar errores inesperados como "datos vacíos".
- RUN.py captura por paso, loguea y corta (idempotencia hace seguro el re-run completo).

## Idempotencia (garantía de "re-run completo seguro")

- `0_actualizar`: ya idempotente (compara checksums).
- `1_filtro` / `2_scoring`: escriben archivos timestamped nuevos → no pisan ni duplican.
- `3_resumen`: ya no borra → regenera desde la misma fuente.
- `4_filtro_IA`: memoria por-hash → solo evalúa pendientes; con #2 reintenta lo fallado.
- `5_comprobar`: con #1 nunca pierde activas por un blip.

## Testing

Extiende la suite de la Fase 2 (`tests/`, pytest). Con TDD real (test que falla primero)
para la lógica nueva/cambiada de #1 y #2.

- `common/fechas.py`: `Z`/UTC vs sin tz, cerca del umbral, campo directo vs `FechaCierre`, inválida.
- `common/http.py`: reintenta ante 500/timeout, respeta backoff, **log redactado** (assert
  de que el ticket NO aparece). Cubre #3 y #5.
- `common/openai_client.py`: aplica timeout, reintenta ante `RateLimitError`, y ante error
  definitivo **levanta** (no "NO" silencioso). Cubre #4/#5.
- **#1**: función pura de decisión de activas (mantiene vigente, saca no-vigente, mantiene
  no-verificada).
- **#2**: ante error de API no escribe en memoria (pendiente); SI/NO real sí se cachea.
- `common/io_json.py` y `config_loader.py`: casos básicos + config con claves faltantes
  levanta error claro.

Se usan clientes/servidores falsos para HTTP y OpenAI (sin red real).

## Orden de implementación (bajo riesgo, cada incremento verificable)

1. `common/` con sus tests (no cambia comportamiento del pipeline).
2. Migrar cada paso a usar `common/`, uno por uno, corriendo el pipeline entre medio.
3. Arreglos #1 y #2 con TDD.
4. `RUN.py` mejorado.

## Fuera de alcance

- Renombrar pasos / orquestador in-process con estado en memoria (Enfoque B).
- Frameworks de workflow (Enfoque C).
- Archivado/limpieza automática de fuentes en `3_resumen`.
- Migrar `clientes/cenda_config.py` real a `.env` (gitignoreado; se puede hacer aparte).
