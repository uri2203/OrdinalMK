"""
OrdinalMK — Crecimiento: registro de experimentos + North Star semanal.

Crecer rápido sin adivinar: cada cambio de crecimiento se registra como
experimento (hipótesis, métrica, control, fechas, resultado) y cada semana
se mide UNA métrica principal por producto (North Star):
  TuIAlista  licencias de pago activas
  Last-Mile  empresas con al menos 1 envío en los últimos 7 días
  Yayika     membresías activas

Los empujones de ciclo de vida guardan quién cayó en el grupo de control
(holdout, 50 %). evaluate() compara la activación de quien recibió el correo
contra la de control, con una prueba z de dos proporciones; con menos de
100 personas por grupo lo marca como "muestra insuficiente" en vez de
declarar ganador.

Registro: config/growth_experiments.json (versionado, lo editas con
`python scripts/growth.py exp ...`). Reportes: reports/growth/ (JSON + MD).
Sin datos, los números salen en 0 y el reporte lo dice: nada se inventa.
"""

import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.growth import events as ev_mod
from engine.growth.settings import growth_config
from engine.growth.store import Store

REGISTRY = REPO_ROOT / "config" / "growth_experiments.json"
REPORT_DIR = REPO_ROOT / "reports" / "growth"
MIN_PER_ARM = 100
ENTRY = {'tuialista': 'trial_started', 'lastmile': 'signup', 'yayika': 'founder_joined'}
NORTH_STAR_LABEL = {'paying_licenses': 'Licencias de pago activas',
                    'weekly_shipping_companies': 'Empresas con ≥1 envío en 7 días',
                    'active_members': 'Membresías activas'}


# ── Registro ─────────────────────────────────────────────────────────────
def load_registry(path: Path = REGISTRY) -> list:
    if not Path(path).exists():
        return []
    return json.loads(Path(path).read_text(encoding='utf-8')).get('experiments', [])


def save_registry(items: list, path: Path = REGISTRY) -> None:
    Path(path).write_text(json.dumps({'experiments': items}, ensure_ascii=False, indent=2) + "\n",
                          encoding='utf-8')


def add(exp: dict, path: Path = REGISTRY) -> dict:
    need = ('id', 'project', 'hypothesis', 'metric')
    missing = [k for k in need if not exp.get(k)]
    if missing:
        return {'ok': False, 'reasons': [f'falta {", ".join(missing)}']}
    items = load_registry(path)
    if any(e['id'] == exp['id'] for e in items):
        return {'ok': False, 'reasons': ['ya existe ese id']}
    row = {'status': 'planeado', 'holdout_pct': None, 'start': None, 'end': None, 'result': None}
    row.update(exp)
    items.append(row)
    save_registry(items, path)
    return {'ok': True}


def update(exp_id: str, path: Path = REGISTRY, **fields) -> dict:
    items = load_registry(path)
    for e in items:
        if e['id'] == exp_id:
            e.update({k: v for k, v in fields.items() if v is not None})
            save_registry(items, path)
            return {'ok': True, 'experiment': e}
    return {'ok': False, 'reasons': ['no existe ese id']}


# ── Medición de un experimento con control ───────────────────────────────
def _z_test(c1: int, n1: int, c2: int, n2: int) -> float:
    """p-valor bilateral de la diferencia entre dos proporciones."""
    if not n1 or not n2:
        return None
    p = (c1 + c2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 1.0
    z = (c1 / n1 - c2 / n2) / se
    return round(2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2)))), 4)


def evaluate(exp: dict, store: Store = None, conv_dir: Path = None, now: datetime = None) -> dict:
    """Tratamiento (recibió el paso) vs control (holdout) de un paso de lifecycle."""
    store = store or Store()
    now = now or datetime.now(timezone.utc)
    pid, step, metric = exp['project'], exp.get('step'), exp['metric']
    window = int(exp.get('window_days', 7))
    if not step:
        return {'id': exp['id'], 'status': 'sin control', 'note': exp.get('note', '')}
    users = ev_mod.users(ev_mod.load(pid, store=store, conv_dir=conv_dir))
    arms = {'tratamiento': [0, 0], 'control': [0, 0]}
    for rec in (store.all('lifecycle', pid) or {}).values():
        if rec.get('step') != step or (exp.get('journey') and rec.get('journey') != exp['journey']):
            continue
        arm = {'queued': 'tratamiento', 'holdout': 'control'}.get(rec.get('status'))
        if not arm:
            continue
        at = ev_mod.parse_ts(rec['at'])
        if now - at < timedelta(days=window):
            continue  # aún no se cumple la ventana de medición
        arms[arm][1] += 1
        u = users.get(rec['user_id'])
        if u and ev_mod.happened_after(u, metric, at, at + timedelta(days=window)):
            arms[arm][0] += 1
    (ct, nt), (cc, nc) = arms['tratamiento'], arms['control']
    rt = ct / nt if nt else None
    rc = cc / nc if nc else None
    out = {'id': exp['id'], 'metric': metric, 'window_days': window,
           'tratamiento': {'n': nt, 'convierten': ct, 'tasa': round(rt, 4) if rt is not None else None},
           'control': {'n': nc, 'convierten': cc, 'tasa': round(rc, 4) if rc is not None else None}}
    if rt is not None and rc is not None:
        out['diferencia_puntos'] = round((rt - rc) * 100, 2)
        out['p_valor'] = _z_test(ct, nt, cc, nc)
    if nt < MIN_PER_ARM or nc < MIN_PER_ARM:
        out['veredicto'] = f'muestra insuficiente (mínimo {MIN_PER_ARM} por grupo)'
    elif out.get('p_valor') is not None and out['p_valor'] < 0.05:
        out['veredicto'] = 'el correo ayuda' if out['diferencia_puntos'] > 0 else 'el correo empeora'
    else:
        out['veredicto'] = 'sin diferencia clara'
    return out


# ── North Star ───────────────────────────────────────────────────────────
def _active_paid(u: dict, at: datetime) -> int:
    """Licencias/membresías activas de una persona a la fecha `at`."""
    by_key = {}
    for e in u['events']:
        if e['_dt'] > at or e['name'] not in ('paid', 'canceled'):
            continue
        key = e.get('license_id') or e.get('agent') or '_'
        by_key[key] = e['name']
    if '_' in by_key and by_key['_'] == 'canceled':
        return 0  # cancelación sin licencia concreta = canceló todo
    return sum(1 for k, v in by_key.items() if v == 'paid')


def north_star_value(project_id: str, users: dict, at: datetime, kind: str) -> int:
    if kind == 'paying_licenses':
        return sum(_active_paid(u, at) for u in users.values())
    if kind == 'active_members':
        return sum(1 for u in users.values() if _active_paid(u, at) > 0)
    if kind == 'weekly_shipping_companies':
        since = at - timedelta(days=7)
        companies = set()
        for u in users.values():
            for e in u['events']:
                if e['name'] == 'shipment_created' and since <= e['_dt'] <= at:
                    companies.add(e.get('company_id') or u['user_id'])
        return len(companies)
    return 0


def weekly_report(project_id: str, config: dict = None, gcfg: dict = None, now: datetime = None,
                  store: Store = None, conv_dir: Path = None, registry: Path = REGISTRY,
                  out_dir: Path = REPORT_DIR, write: bool = True) -> dict:
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    store = store or Store()
    now = now or datetime.now(timezone.utc)
    kind = gcfg.get('north_star') or ''
    activation = gcfg.get('activation_event') or ''
    evs = ev_mod.load(project_id, store=store, conv_dir=conv_dir)
    users = ev_mod.users(evs)
    ns_now = north_star_value(project_id, users, now, kind)
    ns_prev = north_star_value(project_id, users, now - timedelta(days=7), kind)
    entry = ENTRY.get(project_id, 'signup')
    week_ago = now - timedelta(days=7)
    new = [u for u in users.values() if entry in u['first'] and week_ago <= u['first'][entry] <= now]
    with_ref = [u for u in new if any(e.get('ref') for e in u['events'] if e['name'] == entry)]
    cohort = [u for u in users.values() if entry in u['first']
              and now - timedelta(days=14) <= u['first'][entry] < now - timedelta(days=7)]
    activated = [u for u in cohort if activation and
                 ev_mod.happened_after(u, activation, u['first'][entry], u['first'][entry] + timedelta(days=7))]
    paid_after_trial = [u for u in cohort if ev_mod.happened_after(u, 'paid', u['first'][entry], now)]
    exps = [e for e in load_registry(registry) if e.get('project') == project_id]
    results = [evaluate(e, store, conv_dir, now) for e in exps if e.get('status') in ('corriendo', 'terminado')]
    iso = now.isocalendar()
    rep = {'project': project_id, 'week': f"{iso[0]}-W{iso[1]:02d}", 'generated_at': now.isoformat(),
           'north_star': {'metric': kind, 'label': NORTH_STAR_LABEL.get(kind, kind), 'value': ns_now,
                          'prev_week': ns_prev, 'change': ns_now - ns_prev},
           'supporting': {'altas_semana': len(new), 'altas_con_referido': len(with_ref),
                          'cohorte_previa': len(cohort), 'activados_7d': len(activated),
                          'activacion_7d': round(len(activated) / len(cohort), 3) if cohort else None,
                          'pagaron_de_cohorte': len(paid_after_trial)},
           'experiments': results, 'has_data': bool(evs),
           'reference': 'Mediana de conversión gratis->pago: 8 % en 6 meses (200 productos B2B, ene 2026; '
                        'Customer.io). Referencia, no meta.'}
    if write:
        d = Path(out_dir)
        d.mkdir(parents=True, exist_ok=True)
        base = d / f"{project_id}-{rep['week']}"
        base.with_suffix('.json').write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding='utf-8')
        md = render_md(rep, (config or {}).get('name', project_id))
        base.with_suffix('.md').write_text(md, encoding='utf-8')
        (d / f"{project_id}-latest.md").write_text(md, encoding='utf-8')
    return rep


def render_md(rep: dict, brand: str) -> str:
    ns, s = rep['north_star'], rep['supporting']
    arrow = '▲' if ns['change'] > 0 else ('▼' if ns['change'] < 0 else '=')
    lines = [f"# {brand} — North Star, semana {rep['week']}", '']
    if not rep['has_data']:
        lines += ['> Sin datos todavía: aún no llegan eventos de producto ni conversiones. Los ceros son reales, no estimados.', '']
    lines += [f"## {ns['label']}: **{ns['value']}** ({arrow} {ns['change']:+d} vs. semana anterior: {ns['prev_week']})", '',
              '## Apoyo', '',
              f"- Altas esta semana: {s['altas_semana']} (con referido: {s['altas_con_referido']})",
              f"- Cohorte de la semana previa: {s['cohorte_previa']}; activados en 7 días: {s['activados_7d']}"
              + (f" ({s['activacion_7d']:.0%})" if s['activacion_7d'] is not None else ''),
              f"- De esa cohorte ya pagaron: {s['pagaron_de_cohorte']}", '']
    if rep['experiments']:
        lines += ['## Experimentos', '']
        for x in rep['experiments']:
            if 'tratamiento' not in x:
                lines.append(f"- {x['id']}: {x.get('status')} {x.get('note', '')}")
                continue
            t, c = x['tratamiento'], x['control']
            lines.append(f"- {x['id']} ({x['metric']} en {x['window_days']} días): correo {t['convierten']}/{t['n']} "
                         f"vs control {c['convierten']}/{c['n']} — {x['veredicto']}"
                         + (f" (p = {x['p_valor']})" if x.get('p_valor') is not None else ''))
        lines.append('')
    lines += [f"_{rep['reference']}_", '']
    return "\n".join(lines)


if __name__ == "__main__":
    import os, tempfile, shutil
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp(prefix='exp_'))
    try:
        reg, st, cd, out = tmp / 'reg.json', Store(tmp / 's'), tmp / 'c', tmp / 'rep'
        assert add({'id': 'x', 'project': 'tuialista', 'hypothesis': 'h', 'metric': 'recipe_run',
                    'journey': 'trial', 'step': 'activation_nudge', 'holdout_pct': 50}, reg)['ok']
        assert not add({'id': 'x', 'project': 'tuialista', 'hypothesis': 'h', 'metric': 'm'}, reg)['ok']
        assert not add({'id': 'y'}, reg)['ok']
        assert update('x', reg, status='corriendo', start='2027-02-01')['ok']
        t0 = datetime(2027, 2, 1, tzinfo=timezone.utc)
        # 240 personas: 120 reciben, 120 control; activan 60 % vs 40 %
        for i in range(240):
            uid = f'u{i}'
            arm = 'queued' if i % 2 == 0 else 'holdout'
            st.put('lifecycle', 'tuialista', f'{uid}|trial|x|activation_nudge',
                   {'user_id': uid, 'journey': 'trial', 'step': 'activation_nudge', 'status': arm,
                    'at': (t0 + timedelta(days=3)).isoformat()})
            ev_mod.record('tuialista', {'name': 'trial_started', 'user_id': uid, 'ts': t0.isoformat()}, store=st)
            k = i // 2
            if (arm == 'queued' and k % 5 < 3) or (arm == 'holdout' and k % 5 < 2):
                ev_mod.record('tuialista', {'name': 'recipe_run', 'user_id': uid,
                                            'ts': (t0 + timedelta(days=4)).isoformat()}, store=st)
        r = evaluate(load_registry(reg)[0], st, cd, now=t0 + timedelta(days=11))
        assert r['tratamiento']['n'] == 120 and r['control']['n'] == 120
        assert r['tratamiento']['tasa'] == 0.6 and r['control']['tasa'] == 0.4, r
        assert r['p_valor'] < 0.05 and r['veredicto'] == 'el correo ayuda', r
        early = evaluate(load_registry(reg)[0], st, cd, now=t0 + timedelta(days=5))
        assert early['tratamiento']['n'] == 0 and 'insuficiente' in early['veredicto'], 'ventana no cumplida'
        # North Star: licencias activas (paga 2 agentes, cancela 1)
        st2 = Store(tmp / 's2')
        for e in [{'name': 'paid', 'user_id': 'a', 'agent': 'Facturas', 'ts': '2027-02-01T00:00:00+00:00'},
                  {'name': 'paid', 'user_id': 'a', 'agent': 'Excel', 'ts': '2027-02-02T00:00:00+00:00'},
                  {'name': 'paid', 'user_id': 'b', 'agent': 'Facturas', 'ts': '2027-02-03T00:00:00+00:00'},
                  {'name': 'canceled', 'user_id': 'a', 'agent': 'Excel', 'ts': '2027-02-09T00:00:00+00:00'}]:
            ev_mod.record('tuialista', e, store=st2)
        rep = weekly_report('tuialista', {'name': 'TuIAlista'}, {'north_star': 'paying_licenses',
                                                                 'activation_event': 'recipe_run'},
                            now=datetime(2027, 2, 10, tzinfo=timezone.utc), store=st2, conv_dir=cd,
                            registry=tmp / 'none.json', out_dir=out)
        assert rep['north_star']['value'] == 2 and rep['north_star']['prev_week'] == 3, rep['north_star']
        assert (out / 'tuialista-latest.md').exists() and (out / f"tuialista-{rep['week']}.json").exists()
        # Last-Mile: empresas con envío en 7 días
        st3 = Store(tmp / 's3')
        for e in [{'name': 'shipment_created', 'user_id': 'x', 'company_id': 'c1', 'ts': '2027-02-08T00:00:00+00:00'},
                  {'name': 'shipment_created', 'user_id': 'y', 'company_id': 'c1', 'ts': '2027-02-09T00:00:00+00:00'},
                  {'name': 'shipment_created', 'user_id': 'z', 'company_id': 'c2', 'ts': '2027-01-20T00:00:00+00:00'}]:
            ev_mod.record('lastmile', e, store=st3)
        assert north_star_value('lastmile', ev_mod.users(ev_mod.load('lastmile', store=st3, conv_dir=cd)),
                                datetime(2027, 2, 10, tzinfo=timezone.utc), 'weekly_shipping_companies') == 1
        # sin datos: ceros reales y el reporte lo dice
        empty = weekly_report('yayika', {'name': 'Yayika'}, {'north_star': 'active_members'}, store=Store(tmp / 'e'),
                              conv_dir=cd, registry=tmp / 'none.json', out_dir=out)
        assert empty['north_star']['value'] == 0 and not empty['has_data']
        assert 'Sin datos' in (out / 'yayika-latest.md').read_text(encoding='utf-8')
        seeds = load_registry()
        assert {e['project'] for e in seeds} == {'tuialista', 'lastmile', 'yayika'}
        assert all(e['status'] == 'planeado' and e['result'] is None for e in seeds), 'sin resultados inventados'
        print('OK: registro de experimentos + control vs tratamiento con prueba z (muestra mínima) + '
              'North Star por producto con ceros reales')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
