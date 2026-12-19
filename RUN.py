#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
RUN.py
Ejecuta secuencialmente todos los scripts del flujo de procesamiento.
Cada script se ejecuta solo cuando el anterior termina correctamente.
"""

import subprocess
import sys
import time
import datetime
from pathlib import Path

# ============================================================
# CONFIGURACIÓN
# ============================================================

SCRIPTS = [
    "0_actualizar_licitaciones.py",
    "1_filtro_duro.py",
    "2_scoring.py",
    "3_resumen.py",
    "4_filtro_IA.py",
    "5_comprobar_vigencia.py",
    "6_presentar_resultados.py"
]

BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "log"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "run.log"

# ============================================================
# EJECUCIÓN
# ============================================================

def log(msg: str):
    """Imprime en consola y agrega al log unificado del pipeline."""
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    linea = f"[{ts}] {msg}"
    print(linea)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def run_script(script_name: str):
    """Ejecuta un paso. Devuelve (ok, duracion_seg)."""
    script_path = BASE_DIR / script_name
    if not script_path.exists():
        log(f"⚠️  No se encontró: {script_name}, se omite.")
        return False, 0.0

    log(f"🚀 Ejecutando {script_name} ...")
    t0 = time.time()
    try:
        subprocess.run([sys.executable, str(script_path)], check=True)
        dur = time.time() - t0
        log(f"✅ {script_name} completado en {dur:.1f}s.")
        return True, dur
    except subprocess.CalledProcessError as e:
        dur = time.time() - t0
        log(f"❌ Error en {script_name} (código {e.returncode}) tras {dur:.1f}s. Deteniendo.")
        return False, dur
    except Exception as e:
        dur = time.time() - t0
        log(f"❌ Error inesperado en {script_name}: {e}")
        return False, dur


def main():
    log("=== INICIO DEL PROCESO SECUENCIAL ===")
    inicio = time.time()
    completados = []
    for script in SCRIPTS:
        ok, dur = run_script(script)
        if not ok:
            log(f"🛑 Proceso detenido en {script}.")
            log(f"   Pasos completados: {', '.join(completados) or '(ninguno)'}")
            log("   El flujo es re-ejecutable completo sin daño (pasos idempotentes): "
                "corrige la causa y vuelve a correr `python RUN.py`.")
            sys.exit(1)
        completados.append(script)

    total = time.time() - inicio
    log(f"🏁 Todos los scripts ejecutados correctamente en {total:.1f}s.")


if __name__ == "__main__":
    main()
