#!/usr/bin/env python
"""
OrdinalMK — Prospección B2B (CLI).

Uso:
    python scripts/prospect.py preflight <proyecto>          # ¿la cuenta está blindada? qué falta
    python scripts/prospect.py discover <proyecto>           # DENUE/Places -> web -> filtra -> guarda
    python scripts/prospect.py import <proyecto> <archivo.csv> [proveedor]
                                                             # CSV de proveedor con licencia
    python scripts/prospect.py list <proyecto> [estado]      # ver prospectos / conteos
    python scripts/prospect.py approve <proyecto> <clave|all># aprobar para outreach
    python scripts/prospect.py plan <proyecto>               # dry-run: a quién sí y por qué a quién no
    python scripts/prospect.py send <proyecto>               # mete APROBADOS a Instantly (si preflight ok)
    python scripts/prospect.py health <proyecto>             # trae bajas/rebotes de Instantly y frena si hace falta
    python scripts/prospect.py suppress <correo|dominio> [dominio]
                                                             # baja manual permanente
    python scripts/prospect.py unpause <proyecto>            # quitar la pausa del freno (tras revisar)

Flujo: preflight -> discover/import -> (revisas) -> approve -> plan -> send.
Nada se envía sin aprobación humana ni sin el chequeo previo completo.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.projects import get_project_config
from engine.prospecting import store, pipeline, outreach, suppression, guard, source_csv


def _p(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    action, arg = sys.argv[1], sys.argv[2]

    if action == 'suppress':
        is_domain = len(sys.argv) > 3 and sys.argv[3] == 'dominio'
        suppression.add(arg, 'manual', source='cli', is_domain=is_domain)
        print(f"Baja permanente: {arg} ({suppression.backend()})")
        return

    pid, cfg = arg, get_project_config(arg)
    if action == 'preflight':
        _p(outreach.preflight(cfg))
    elif action == 'discover':
        _p(pipeline.discover_project(pid, cfg))
    elif action == 'import' and len(sys.argv) >= 4:
        res = source_csv.load(sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else '')
        out = pipeline.discover_project(pid, cfg, prospects=res['prospects'])
        out['filas_rechazadas'] = res['rejected']
        _p(out)
    elif action == 'list':
        estado = sys.argv[3] if len(sys.argv) > 3 else None
        print("Conteos:", {k: v for k, v in store.counts(pid).items() if v})
        rows = store.by_status(pid, estado) if estado else store.load(pid)
        for r in rows[:50]:
            print(f"  [{r.get('status')}] {r.get('country','??')} {r.get('name','')} <{r.get('email','')}>")
    elif action == 'approve' and len(sys.argv) >= 4:
        target = sys.argv[3]
        if target == 'all':
            print(f"Aprobados {pipeline.approve_all_new(pid)} prospectos 'nuevo' con correo.")
        else:
            print("Aprobado." if store.update_status(pid, target, 'aprobado') else "No encontrado.")
    elif action == 'plan':
        _p(outreach.send_to_approved(pid, cfg, dry_run=True))
    elif action == 'send':
        _p(outreach.send_to_approved(pid, cfg, dry_run=False))
    elif action == 'health':
        _p(outreach.check_health(pid, cfg))
    elif action == 'unpause':
        guard.set_paused(pid, False, 'despausado a mano (CLI)')
        print('Pausa quitada.')
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
