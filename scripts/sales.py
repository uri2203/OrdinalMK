#!/usr/bin/env python
"""
OrdinalMK — Ventas (CLI). Nada de esto envía correos.

Uso:
    python scripts/sales.py sequences <proyecto> [país] [--write]
        Arma la secuencia (4–5 toques) por país e idioma y el payload de campaña
        para Instantly. --write lo guarda en reports/sales/<proyecto>/sequences/.
    python scripts/sales.py replies import <archivo.csv|json|jsonl> [proyecto]
        Clasifica respuestas: bajas a la lista permanente, fuera de oficina se
        reprograma, interesados/preguntas -> borradores para tu aprobación.
    python scripts/sales.py replies drafts <proyecto> [estado]
    python scripts/sales.py replies approve|reject <proyecto> <id_borrador>
        Aprobar NO envía: lo respondes tú desde la bandeja de Instantly.
    python scripts/sales.py score <proyecto> [eventos.json|jsonl] [--drafts]
        Puntaje de prospectos (no en B2C) y de usuarios en prueba (PQL).
        --drafts deja borradores de fin de prueba para los PQL calientes.
    python scripts/sales.py pipeline <proyecto> [AAAA-MM-DD]
        Embudo y reporte semanal (reports/sales/<proyecto>/pipeline-*.json/.md).
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.projects import get_project_config  # noqa: E402
from engine.sales import pipeline, replies, scoring, sequences  # noqa: E402


def _p(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def _summary(spec: dict) -> dict:
    if spec.get('refused'):
        return {k: spec.get(k) for k in ('project', 'country', 'language', 'refused', 'reason')}
    return {
        'country': spec['country'], 'language': spec['language'], 'ok': spec['ok'],
        'ready_to_send': spec['ready_to_send'], 'problems': spec['problems'],
        'footer_problems': spec['footer_problems'], 'account_problems': spec['account_problems'],
        'verify_before_send': spec['verify_before_send'],
        'steps': [{'n': s['n'], 'day': s['day'], 'angle': s['angle'], 'words': s['words'],
                   'subject': s['subject'] or '(mismo hilo)'} for s in spec['steps']],
        'sample_first_email': {'subject': spec['steps'][0].get('sample_subject'),
                               'opener': spec['steps'][0].get('sample_opener')}
        if spec['steps'] else None,
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    flags = {a for a in argv if a.startswith('--')}
    args = [a for a in argv if not a.startswith('--')]
    if len(args) < 2:
        print(__doc__)
        return 1
    cmd = args[0]

    if cmd == 'sequences':
        pid = args[1]
        cfg = get_project_config(pid)
        countries = [args[2]] if len(args) > 2 else None
        specs = sequences.build_all(pid, cfg, countries)
        out = {'project': pid, 'sequences': [_summary(s) for s in specs]}
        if '--write' in flags:
            out['files'] = sequences.write_specs(pid, specs)
        if countries and specs and specs[0].get('ok'):
            out['instantly_campaign_payload'] = sequences.campaign_payload(specs[0])
        _p(out)
        return 0

    if cmd == 'replies':
        sub = args[1]
        if sub == 'import' and len(args) >= 3:
            items = replies.load_file(args[2])
            res = replies.import_replies(items, default_project=args[3] if len(args) > 3 else '')
            res['records'] = [{k: r.get(k) for k in ('id', 'email', 'category', 'confidence',
                                                       'actions', 'skipped', 'refused')}
                              for r in res['records']]
            _p(res)
            return 0
        if sub == 'drafts' and len(args) >= 3:
            _p(replies.list_drafts(args[2], args[3] if len(args) > 3 else None))
            return 0
        if sub in ('approve', 'reject') and len(args) >= 4:
            _p(replies.set_draft_status(args[2], args[3],
                                        'approved' if sub == 'approve' else 'rejected'))
            return 0
        print(__doc__)
        return 1

    if cmd == 'score':
        pid = args[1]
        cfg = get_project_config(pid)
        events_file = args[2] if len(args) > 2 else None
        pq = scoring.score_pqls(pid, cfg, events_file=events_file)
        out = {'prospects': scoring.score_prospects(pid, cfg), 'pql': pq}
        if '--drafts' in flags:
            out['pql_actions'] = scoring.pql_actions(pid, cfg, pq)
        _p(out)
        return 0

    if cmd == 'pipeline':
        pid = args[1]
        cfg = get_project_config(pid)
        day = date.fromisoformat(args[2]) if len(args) > 2 else None
        rep = pipeline.weekly_report(pid, cfg, today=day)
        if rep.get('refused'):
            _p(rep)
            return 0
        _p({'week': rep['week'], 'outbound': rep['outbound'], 'queues': rep['queues'],
            'files': rep.get('files')})
        return 0

    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
