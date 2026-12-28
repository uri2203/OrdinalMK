#!/usr/bin/env python
"""
OrdinalMK — Crecimiento (CLI). Nada de esto envía ni publica: encola, deja en
revisión o escribe archivos .md. Ver estrategia/CRECIMIENTO.md.

  python scripts/growth.py status [proyecto]                 qué falta configurar
  python scripts/growth.py lifecycle plan|run <proyecto> [--now ISO]
  python scripts/growth.py event <proyecto> --name trial_started --user u1 --email a@x.com [--lang es] [--country MX] [--prop agent=Facturas]
  python scripts/growth.py consent request|confirm|withdraw|check <proyecto> [--email E] [--token T] [--lang es] [--source registro]
  python scripts/growth.py referral code|ingest|rewards|apply|share|emails <proyecto> [--user U] [--email E] [--key K] [--lang es]
  python scripts/growth.py partners targets|queue|kits <proyecto> [--segment S] [--csv archivo.csv]
  python scripts/growth.py compare <proyecto> [--dry]
  python scripts/growth.py launch <proyecto|all>
  python scripts/growth.py exp list|add|update|eval [--id ID] [--project P] [--hypothesis H] [--metric M] [--status S] [--result R]
  python scripts/growth.py northstar <proyecto|all>
  python scripts/growth.py docs                              regenera estrategia/lanzamiento y estrategia/socios
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from engine.growth import (comparisons, consent, events, experiments, launch, lifecycle,
                           partners, referral)
from engine.growth.settings import growth_config, is_unset, load_projects

PROJECTS = ('tuialista', 'lastmile', 'yayika')


def _print(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def _cfg(pid):
    projects = load_projects()
    if pid not in projects:
        sys.exit(f'proyecto desconocido: {pid}')
    return projects[pid], growth_config(pid, projects[pid])


def _now(s):
    return datetime.fromisoformat(s) if s else None


def _unset_paths(node, prefix=''):
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            out += _unset_paths(v, f'{prefix}{k}.')
    elif isinstance(node, str) and is_unset(node):
        out.append(prefix.rstrip('.'))
    return out


def cmd_status(a):
    for pid in ([a.project] if a.project else PROJECTS):
        cfg, g = _cfg(pid)
        from engine.growth.store import Store
        _print({'project': pid, 'lifecycle_enabled': (g.get('lifecycle') or {}).get('enabled'),
                'referral_enabled': (g.get('referral') or {}).get('enabled'),
                'estado': Store().backend, 'EDGAR_decide': _unset_paths(g)})


def cmd_lifecycle(a):
    cfg, g = _cfg(a.project)
    if a.action == 'plan':
        dec = lifecycle.plan(a.project, cfg, g, now=_now(a.now))
        summary = {}
        for d in dec:
            summary.setdefault(d['decision'], 0)
            summary[d['decision']] += 1
        _print({'project': a.project, 'decisiones': summary,
                'muestra': [{k: d[k] for k in ('user_id', 'journey', 'step', 'decision')} for d in dec[:10]]})
    else:
        _print(lifecycle.run_if_enabled(a.project, cfg, g, now=_now(a.now)))


def cmd_event(a):
    ev = {'name': a.name, 'user_id': a.user, 'email': a.email or '', 'language': a.lang or '',
          'country': a.country or ''}
    if a.ts:
        ev['ts'] = a.ts
    for p in a.prop or []:
        k, _, v = p.partition('=')
        ev[k] = v
    _print(events.record(a.project, {k: v for k, v in ev.items() if v}))


def cmd_consent(a):
    cfg, g = _cfg(a.project)
    from engine.growth.settings import link
    if a.action == 'request':
        r = consent.request_optin(a.project, a.email, a.lang or 'es', source=a.source or 'cli',
                                  project_config=cfg, confirm_url=link(g, 'confirm_optin'))
        r.pop('token', None)  # el token solo viaja en el correo de confirmación
        _print(r)
    elif a.action == 'confirm':
        _print(consent.confirm(a.project, a.token))
    elif a.action == 'withdraw':
        _print(consent.withdraw(a.project, a.email))
    else:
        _print(consent.can_email(a.project, a.email))


def cmd_referral(a):
    cfg, g = _cfg(a.project)
    if a.action == 'code':
        code = referral.code_for(a.project, a.user, a.email or '')
        _print({'code': code, 'link': referral.link_for(a.project, code, g)})
    elif a.action == 'ingest':
        _print(referral.ingest(a.project))
    elif a.action == 'rewards':
        _print(referral.rewards(a.project, g))
    elif a.action == 'apply':
        _print(referral.mark_applied(a.project, a.key, note=a.note or ''))
    elif a.action == 'share':
        code = referral.code_for(a.project, a.user, a.email or '')
        _print(referral.share_message(a.project, a.lang or 'es', referral.link_for(a.project, code, g), cfg, g))
    else:
        _print(referral.queue_reward_emails(a.project, cfg, g))


def cmd_partners(a):
    cfg, g = _cfg(a.project)
    if a.action == 'targets':
        _print({'segments': partners.segments(a.project), 'terms': partners.terms(g)})
    elif a.action == 'queue':
        if not a.segment or not a.csv:
            sys.exit('usa --segment y --csv (columnas: email, company, website, country, category, provider)')
        from engine.prospecting import source_csv
        loaded = source_csv.load(a.csv)
        res = partners.queue_outreach(a.project, cfg, a.segment, loaded['prospects'], g)
        res['csv_rechazadas'] = loaded['rejected']
        _print(res)
    else:
        _print(partners.write_kits(a.project, cfg, g))


def cmd_compare(a):
    cfg, g = _cfg(a.project)
    _print(comparisons.generate(a.project, cfg, gcfg=g, write=not a.dry))


def cmd_launch(a):
    for pid in (PROJECTS if a.project == 'all' else [a.project]):
        cfg, g = _cfg(pid)
        _print(launch.write(pid, cfg, g))


def cmd_exp(a):
    if a.action == 'list':
        _print(experiments.load_registry())
    elif a.action == 'add':
        _print(experiments.add({'id': a.id, 'project': a.project, 'hypothesis': a.hypothesis,
                                'metric': a.metric, 'journey': a.journey, 'step': a.step,
                                'holdout_pct': a.holdout}))
    elif a.action == 'update':
        _print(experiments.update(a.id, status=a.status, start=a.start, end=a.end, result=a.result))
    else:
        exp = next((e for e in experiments.load_registry() if e['id'] == a.id), None)
        _print(experiments.evaluate(exp) if exp else {'error': 'no existe'})


def cmd_northstar(a):
    for pid in (PROJECTS if a.project == 'all' else [a.project]):
        cfg, g = _cfg(pid)
        rep = experiments.weekly_report(pid, cfg, g)
        _print({'project': pid, 'week': rep['week'], 'north_star': rep['north_star'],
                'reporte': f'reports/growth/{pid}-latest.md'})


def cmd_docs(a):
    for pid in PROJECTS:
        cfg, g = _cfg(pid)
        _print(launch.write(pid, cfg, g))
        _print(partners.write_kits(pid, cfg, g))


def main(argv=None):
    p = argparse.ArgumentParser(description='OrdinalMK — crecimiento (nada envía ni publica)')
    sp = p.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('status'); s.add_argument('project', nargs='?'); s.set_defaults(f=cmd_status)
    s = sp.add_parser('lifecycle'); s.add_argument('action', choices=['plan', 'run']); s.add_argument('project')
    s.add_argument('--now'); s.set_defaults(f=cmd_lifecycle)
    s = sp.add_parser('event'); s.add_argument('project'); s.add_argument('--name', required=True)
    s.add_argument('--user', required=True); s.add_argument('--email'); s.add_argument('--lang')
    s.add_argument('--country'); s.add_argument('--ts'); s.add_argument('--prop', action='append')
    s.set_defaults(f=cmd_event)
    s = sp.add_parser('consent'); s.add_argument('action', choices=['request', 'confirm', 'withdraw', 'check'])
    s.add_argument('project'); s.add_argument('--email'); s.add_argument('--token'); s.add_argument('--lang')
    s.add_argument('--source'); s.set_defaults(f=cmd_consent)
    s = sp.add_parser('referral')
    s.add_argument('action', choices=['code', 'ingest', 'rewards', 'apply', 'share', 'emails'])
    s.add_argument('project'); s.add_argument('--user'); s.add_argument('--email'); s.add_argument('--key')
    s.add_argument('--lang'); s.add_argument('--note'); s.set_defaults(f=cmd_referral)
    s = sp.add_parser('partners'); s.add_argument('action', choices=['targets', 'queue', 'kits'])
    s.add_argument('project'); s.add_argument('--segment'); s.add_argument('--csv'); s.set_defaults(f=cmd_partners)
    s = sp.add_parser('compare'); s.add_argument('project'); s.add_argument('--dry', action='store_true')
    s.set_defaults(f=cmd_compare)
    s = sp.add_parser('launch'); s.add_argument('project'); s.set_defaults(f=cmd_launch)
    s = sp.add_parser('exp'); s.add_argument('action', choices=['list', 'add', 'update', 'eval'])
    for k in ('id', 'project', 'hypothesis', 'metric', 'journey', 'step', 'status', 'start', 'end', 'result'):
        s.add_argument(f'--{k}')
    s.add_argument('--holdout', type=int); s.set_defaults(f=cmd_exp)
    s = sp.add_parser('northstar'); s.add_argument('project'); s.set_defaults(f=cmd_northstar)
    s = sp.add_parser('docs'); s.set_defaults(f=cmd_docs)
    a = p.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
