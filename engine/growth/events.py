"""
OrdinalMK — Crecimiento: eventos de producto (quién hizo qué y cuándo).

Los journeys de ciclo de vida, los referidos y el North Star leen de aquí.
Fuentes que se juntan:
  1) Eventos de producto registrados con record() (el portal / la app / un
     webhook llaman a `python scripts/growth.py event ...` o a esta función).
  2) Los eventos de conversión que ya existen (engine/measurement/conversions,
     webhook de Stripe): 'trial' -> trial_started, 'paid', 'canceled'.

Un evento: {'name', 'user_id' (o 'email'), 'ts' ISO, 'language', 'country',
            ...propiedades libres: agent, company_id, ref, amount...}

Nombres canónicos por proyecto (los que usan los journeys):
  tuialista: trial_started, recipe_run, paid, canceled
  lastmile:  signup, company_created, driver_added, shipment_created,
             tracking_shared, cfdi_enabled, paid, canceled
  yayika:    founder_joined, calculator_used, cycle_logged, phase_plan_viewed,
             paid, canceled
  todos:     unsubscribed, account_deleted  (sacan a la persona de todo)
"""

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.growth.store import Store

KIND = 'event'
CONV_MAP = {'trial': 'trial_started', 'paid': 'paid', 'canceled': 'canceled',
            'cancelled': 'canceled', 'cancel': 'canceled'}
GLOBAL_EXIT = ('unsubscribed', 'account_deleted')


def parse_ts(value) -> datetime:
    if isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _uid(ev: dict) -> str:
    return str(ev.get('user_id') or (ev.get('email') or '').strip().lower() or '')


def event_key(ev: dict) -> str:
    if ev.get('id'):
        return str(ev['id'])
    base = json.dumps({k: ev.get(k) for k in sorted(ev) if k != 'recorded_at'},
                      sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(base.encode('utf-8')).hexdigest()[:24]


def record(project_id: str, event: dict, store: Store = None) -> dict:
    """Registra un evento (idempotente por id o por contenido)."""
    ev = dict(event)
    if not ev.get('name') or not _uid(ev):
        return {'ok': False, 'reasons': ['falta name o user_id/email']}
    ev['ts'] = parse_ts(ev.get('ts') or datetime.now(timezone.utc)).isoformat()
    if ev.get('email'):
        ev['email'] = ev['email'].strip().lower()
    key = event_key(ev)
    inserted = (store or Store()).put_new(KIND, project_id, key, ev)
    return {'ok': True, 'key': key, 'duplicate': not inserted}


def load(project_id: str, store: Store = None, conv_dir: Path = None) -> list:
    """Eventos del proyecto (producto + conversiones), ordenados por fecha."""
    out = list(((store or Store()).all(KIND, project_id) or {}).values())
    try:
        from engine.measurement import conversions
        kw = {'conv_dir': conv_dir} if conv_dir else {}
        for c in conversions.load_events(project_id, **kw):
            name = CONV_MAP.get(str(c.get('type', '')).lower())
            if not name or not _uid(c):
                continue
            ev = dict(c)
            ev['name'] = name
            out.append(ev)
    except Exception:
        pass
    clean = []
    for ev in out:
        try:
            ev = dict(ev)
            ev['_dt'] = parse_ts(ev.get('ts'))
            clean.append(ev)
        except Exception:
            continue
    clean.sort(key=lambda e: e['_dt'])
    return clean


def users(events: list) -> dict:
    """Perfil por persona: primeras/últimas fechas por evento, conteos, idioma."""
    out = {}
    for ev in events:
        uid = _uid(ev)
        if not uid:
            continue
        u = out.setdefault(uid, {'user_id': uid, 'email': '', 'language': '', 'country': '',
                                 'first': {}, 'last': {}, 'counts': {}, 'values': {},
                                 'events': []})
        name, dt = ev['name'], ev['_dt']
        u['events'].append(ev)
        u['first'].setdefault(name, dt)
        u['last'][name] = dt
        u['counts'][name] = u['counts'].get(name, 0) + 1
        for k in ('email', 'language', 'country'):
            if ev.get(k):
                u[k] = str(ev[k]).strip().lower() if k == 'email' else str(ev[k]).strip()
        for k in ('agent', 'company_id', 'plan', 'license_id'):
            if ev.get(k):
                u['values'].setdefault(k, [])
                if ev[k] not in u['values'][k]:
                    u['values'][k].append(ev[k])
    for u in out.values():
        if u['country']:
            u['country'] = u['country'].upper()
        if not u['email'] and '@' in u['user_id']:
            u['email'] = u['user_id']
    return out


def happened_after(user: dict, name: str, after: datetime, until: datetime = None) -> bool:
    for ev in user.get('events', []):
        if ev['name'] == name and ev['_dt'] >= after and (until is None or ev['_dt'] <= until):
            return True
    return False


if __name__ == "__main__":
    import os, tempfile, shutil
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp(prefix='gevents_'))
    try:
        st, cd = Store(tmp / 's'), tmp / 'conv'
        r = record('p', {'name': 'trial_started', 'user_id': 'u1', 'email': 'A@x.com',
                         'ts': '2027-01-10T10:00:00Z', 'language': 'es', 'country': 'mx'}, store=st)
        assert r['ok'] and not r['duplicate']
        assert record('p', {'name': 'trial_started', 'user_id': 'u1', 'email': 'A@x.com',
                            'ts': '2027-01-10T10:00:00Z', 'language': 'es', 'country': 'mx'},
                      store=st)['duplicate'], 'idempotente'
        record('p', {'name': 'recipe_run', 'user_id': 'u1', 'agent': 'Facturas',
                     'ts': '2027-01-11T10:00:00Z'}, store=st)
        assert not record('p', {'name': 'x'}, store=st)['ok']
        from engine.measurement import conversions
        conversions.record_event('p', {'type': 'paid', 'user_id': 'u1', 'amount': 99,
                                       'ts': '2027-01-15T10:00:00+00:00'}, conv_dir=cd)
        conversions.record_event('p', {'type': 'trial'}, conv_dir=cd)  # sin usuario: se ignora
        evs = load('p', store=st, conv_dir=cd)
        assert [e['name'] for e in evs] == ['trial_started', 'recipe_run', 'paid'], evs
        u = users(evs)['u1']
        assert u['email'] == 'a@x.com' and u['country'] == 'MX' and u['language'] == 'es'
        assert u['values']['agent'] == ['Facturas'] and u['counts']['recipe_run'] == 1
        assert happened_after(u, 'paid', u['first']['trial_started'])
        assert not happened_after(u, 'paid', parse_ts('2027-02-01'))
        print('OK: eventos de producto + conversiones juntos, idempotentes, perfil por persona')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
