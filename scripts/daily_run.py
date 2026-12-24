#!/usr/bin/env python
"""
OrdinalMK — Corrida diaria autónoma.

Punto de entrada para el cron/GitHub Action: ejecuta el marketing de TODOS los
proyectos habilitados, en orden de prioridad (gobierno). Pensado para correr sin
supervisión.

Uso:
    python scripts/daily_run.py
    ORDINALMK_DRY_RUN=1 python scripts/daily_run.py   # prueba sin publicar
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from engine.multi_orchestrator import MultiProjectOrchestrator


def _prospecting_health(projects: dict) -> None:
    """Freno diario de la prospección: trae bajas y rebotes de Instantly a la
    lista permanente y pausa el proyecto si se pasan los umbrales. Solo LEE de
    Instantly; no envía nada. Sin INSTANTLY_API_KEY no hace nada."""
    import os
    if not os.environ.get('INSTANTLY_API_KEY'):
        return
    from engine.prospecting import outreach, icp
    for pid, cfg in (projects or {}).items():
        if icp.prospecting_enabled(cfg) and icp.provider(cfg) == 'instantly':
            try:
                print(f"  [prospección] {pid}: {outreach.check_health(pid, cfg)}")
            except Exception as e:
                print(f"  [prospección] {pid}: freno no pudo revisar ({e})")


def main():
    orchestrator = MultiProjectOrchestrator()
    results = orchestrator.run_all_active()
    _prospecting_health(orchestrator.projects)
    errores = sum(1 for r in results.values() if r.get('status') == 'error')
    # Código de salida != 0 si algún proyecto falló (útil para CI/alertas)
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
