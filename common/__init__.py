"""Lógica reutilizable del pipeline de licitaciones.

Módulos:
- io_json:       lectura/escritura de JSON
- config_loader: carga y validación de configs de cliente
- fechas:        cálculo de días hasta el cierre (timezone-correcto)
- http:          GET con reintentos/backoff y logging que no filtra secretos
- openai_client: wrapper de OpenAI (>=1.0) con timeout y retry ante rate-limit
"""
