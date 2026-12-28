"""
OrdinalMK — Ventas: pipeline tipo CRM por proyecto y reporte semanal.

Etapas (en orden):  prospect → contacted → replied → interested → trial
(prueba de TuIAlista o piloto de Last-Mile) → activated → paid; y dos finales:
lost (no le interesó, baja, rebote, persona equivocada, descartado) y churned
(pagó y canceló).

De dónde sale cada etapa:
  - engine/prospecting/store: nuevo/aprobado = prospect, contactado = contacted,
    respondio = replied, convertido = paid, descartado = lost.
  - reports/sales/<p>/replies.jsonl (replies.py): interested/question =
    interested; not_interested/wrong_person/unsubscribe = lost tras responder;
    bounce = lost tras contactar; auto_reply = contacted.
  - eventos del producto (scoring.load_events): trial_started = trial,
    activación = activated, paid = paid, canceled después de paid = churned.
    Se unen al prospecto por correo y, si no, por dominio de negocio. Los que no
    vienen de outbound cuentan como 'inbound' (SEO, anuncios, directo).

El reporte compara con referencias EXTERNAS (no son datos nuestros):
  - Instantly 2026 Cold Email Benchmark: respuesta promedio 3.43%, cuartil
    superior 5.5%+, élite 10.7%+; rebote < 2%; 58% de respuestas al primer
    correo, 42% a seguimientos. https://instantly.ai/cold-email-benchmark-report-2026
  - Customer.io: mediana de gratis→pago 8% en 6 meses (200 productos B2B, ene
    2026). https://customer.io/learn/product-led-growth/saas-activation-playbook
  - Gainsight / PLG Index 2022: pruebas con PQL convierten 2.8x.
    https://www.gainsight.com/resource/benchmark-product-qualified-lead-pql-conversion-rates/

Salida: reports/sales/<p>/pipeline-<AAAA>-W<ss>.json y .md, y pipeline-latest.json.
Yayika (B2C) se rechaza: no tiene pipeline de prospección (sus usuarias se ven
con `score`, PQL de onboarding).
"""

import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from engine.prospecting import compliance, store  # noqa: E402
from engine.sales import common, playbooks, scoring  # noqa: E402

STAGES = ['prospect', 'contacted', 'replied', 'interested', 'trial', 'activated', 'paid']
TERMINAL = ['lost', 'churned']
RANK = {s: i for i, s in enumerate(STAGES)}
STORE_MAP = {'nuevo': 'prospect', 'aprobado': 'prospect', 'contactado': 'contacted',
             'respondio': 'replied', 'convertido': 'paid', 'descartado': 'prospect'}
REPLY_MAP = {'interested': ('interested', None), 'question': ('interested', None),
             'not_interested': ('replied', 'lost'), 'wrong_person': ('replied', 'lost'),
             'unsubscribe': ('replied', 'lost'), 'bounce': ('contacted', 'lost'),
             'auto_reply': ('contacted', None), 'unknown': ('replied', None)}
CONVERSIONS = [('contacted', 'replied', 'reply_rate'), ('replied', 'interested', 'interest_rate'),
               ('interested', 'trial', 'interested_to_trial'), ('trial', 'activated', 'activation_rate'),
               ('activated', 'paid', 'activated_to_paid'), ('trial', 'paid', 'trial_to_paid')]
BENCHMARKS = [
    {'metric': 'reply_rate', 'label': 'Respuesta promedio (correo en frío)', 'value': 0.0343,
     'source': 'Instantly 2026 Cold Email Benchmark',
     'url': 'https://instantly.ai/cold-email-benchmark-report-2026'},
    {'metric': 'reply_rate', 'label': 'Respuesta, cuartil superior', 'value': 0.055,
     'source': 'Instantly 2026 Cold Email Benchmark',
     'url': 'https://instantly.ai/cold-email-benchmark-report-2026'},
    {'metric': 'reply_rate', 'label': 'Respuesta, élite', 'value': 0.107,
     'source': 'Instantly 2026 Cold Email Benchmark',
     'url': 'https://instantly.ai/cold-email-benchmark-report-2026'},
    {'metric': 'bounce_rate', 'label': 'Rebote máximo recomendado', 'value': 0.02, 'max': True,
     'source': 'Instantly 2026 Cold Email Benchmark',
     'url': 'https://instantly.ai/cold-email-benchmark-report-2026'},
    {'metric': 'trial_to_paid', 'label': 'Mediana gratis→pago en 6 meses (200 productos B2B)',
     'value': 0.08, 'source': 'Customer.io, SaaS activation playbook (ene 2026)',
     'url': 'https://customer.io/learn/product-led-growth/saas-activation-playbook'},
    {'metric': None, 'label': 'Pruebas con PQL convierten 2.8x vs. sin PQL', 'value': None,
     'source': 'Gainsight / Product-Led Growth Index 2022',
     'url': 'https://www.gainsight.com/resource/benchmark-product-qualified-lead-pql-conversion-rates/'},
    {'metric': None, 'label': '58% de las respuestas llega al 1.er correo y 42% a seguimientos',
     'value': None, 'source': 'Instantly 2026 Cold Email Benchmark',
     'url': 'https://instantly.ai/cold-email-benchmark-report-2026'},
]


def _rate(a: int, b: int):
    return round(b / a, 4) if a else None


def _dom(email: str) -> str:
    d = compliance.email_domain(email)
    return '' if d in compliance.FREE_MAIL else d


def build_contacts(project_id: str, config: dict, prospects: list, replies: list,
                   events: list) -> dict:
    act = set((playbooks.get(project_id).get('activation') or {}).get('events') or [])
    contacts = {}

    def get(email, source='outbound'):
        e = (email or '').lower()
        c = contacts.get(e)
        if c is None:
            c = contacts[e] = {'email': e, 'source': source, 'reached': 'prospect',
                               'terminal': None, 'history': []}
        return c

    def reach(c, stage):
        if RANK[stage] > RANK[c['reached']]:
            c['reached'] = stage

    for p in prospects:
        if not p.get('email'):
            continue
        c = get(p['email'])
        reach(c, STORE_MAP.get(p.get('status'), 'prospect'))
        if p.get('status') == 'descartado':
            c['terminal'] = 'lost'
        c['history'].append(('store', p.get('status')))
    for r in replies:
        if not r.get('email') or r.get('skipped'):
            continue
        c = get(r['email'])
        stage, term = REPLY_MAP.get(r.get('category'), ('replied', None))
        reach(c, 'contacted')
        reach(c, stage)
        if term:
            c['terminal'] = term
        c['history'].append(('reply', r.get('category')))
    by_domain = {}
    for e, c in contacts.items():
        d = _dom(e)
        if d:
            by_domain.setdefault(d, c)
    users = {}
    for ev in sorted(events, key=lambda x: x['ts']):
        users.setdefault(ev['user'], []).append(ev)
    for uid, evs in users.items():
        email = next((e['email'] for e in evs if e['email']), '') or (uid if '@' in uid else '')
        c = contacts.get(email) or by_domain.get(_dom(email)) if email else None
        if c is None:
            c = get(email or f'user:{uid}', source='inbound')
        names = [e['event'] for e in evs]
        if 'trial_started' in names:
            reach(c, 'trial')
        if act & set(names):
            reach(c, 'activated')
        if 'paid' in names:
            reach(c, 'paid')
            last_paid = len(names) - 1 - names[::-1].index('paid')
            c['terminal'] = 'churned' if 'canceled' in names[last_paid:] else None
        elif RANK[c['reached']] >= RANK['trial'] and c['terminal'] == 'lost':
            c['terminal'] = None      # dijo que no y luego probó: cuenta la prueba
        c['history'].append(('product', names))
    return contacts


def funnel(contacts: dict, source: str = None) -> dict:
    cs = [c for c in contacts.values() if source is None or c['source'] == source]
    reached = {s: sum(1 for c in cs if RANK[c['reached']] >= RANK[s]) for s in STAGES}
    term = {t: sum(1 for c in cs if c['terminal'] == t) for t in TERMINAL}
    rates = {name: _rate(reached[a], reached[b]) for a, b, name in CONVERSIONS}
    bounces = sum(1 for c in cs if ('reply', 'bounce') in c['history'])
    rates['bounce_rate'] = _rate(reached['contacted'], bounces)
    return {'reached': reached, 'terminal': term, 'rates': rates, 'contacts': len(cs),
            'bounces': bounces}


def _in_week(ts: str, start: date, end: date) -> bool:
    try:
        d = datetime.fromisoformat(str(ts).replace('Z', '+00:00')).date()
    except (ValueError, AttributeError):
        return False
    return start <= d <= end


def weekly_report(project_id: str, config: dict, today: date = None, store_base: Path = None,
                  sales_base: Path = None, events: list = None, events_file=None,
                  conv_dir: Path = None, prospects: list = None, replies: list = None,
                  write: bool = True) -> dict:
    ref = common.b2c_refusal(project_id, config, 'pipeline de prospección')
    if ref:
        return ref
    today = today or date.today()
    start = today - timedelta(days=6)
    if prospects is None:
        prospects = store.load(project_id, **({'base': store_base} if store_base else {}))
    sdir = (sales_base or common.SALES_DIR) / project_id
    if replies is None:
        replies = common.read_jsonl(sdir / 'replies.jsonl')
    if events is None:
        events = scoring.load_events(project_id, events_file, conv_dir)
    contacts = build_contacts(project_id, config, prospects, replies, events)
    week_replies = [r for r in replies if _in_week(r.get('received_at') or r.get('processed_at'),
                                                   start, today)]
    by_cat = {}
    for r in week_replies:
        by_cat[r.get('category')] = by_cat.get(r.get('category'), 0) + 1
    week_events = {}
    for e in events:
        if _in_week(e['ts'], start, today):
            week_events[e['event']] = week_events.get(e['event'], 0) + 1
    drafts = list((sdir / 'drafts').glob('*.json')) if (sdir / 'drafts').exists() else []
    pending = 0
    for f in drafts:
        try:
            pending += json.loads(f.read_text(encoding='utf-8')).get('status') == 'pending_approval'
        except Exception:
            pass
    out = {
        'project': project_id, 'week': f'{today.isocalendar()[0]}-W{today.isocalendar()[1]:02d}',
        'from': start.isoformat(), 'to': today.isoformat(), 'generated_at': common.now_iso(),
        'outbound': funnel(contacts, 'outbound'), 'inbound': funnel(contacts, 'inbound'),
        'all': funnel(contacts),
        'this_week': {'replies_by_category': by_cat, 'product_events': week_events},
        'queues': {'drafts_pending_approval': pending,
                   'human_review': len(common.read_jsonl(sdir / 'review.jsonl')),
                   'rescheduled': len(common.read_jsonl(sdir / 'reschedule.jsonl'))},
        'benchmarks_external': BENCHMARKS,
        'note': 'Las referencias son externas (otras empresas), no resultados de este proyecto.',
    }
    if write:
        d = common.project_dir(project_id, sales_base)
        name = f"pipeline-{out['week']}"
        common.write_json(d / f'{name}.json', out)
        common.write_json(d / 'pipeline-latest.json', out)
        (d / f'{name}.md').write_text(to_markdown(out), encoding='utf-8')
        out['files'] = [str(d / f'{name}.json'), str(d / f'{name}.md')]
    return out


def _pct(x):
    if x is None:
        return '—'
    return f'{x * 100:.2f}'.rstrip('0').rstrip('.') + '%'


def to_markdown(r: dict) -> str:
    o = r['outbound']
    lines = [f"# Ventas · {r['project']} · semana {r['week']} ({r['from']} a {r['to']})", '',
             '## Embudo outbound (acumulado)', '', '| Etapa | Llegaron |', '| --- | ---: |']
    lines += [f'| {s} | {o["reached"][s]} |' for s in STAGES]
    lines += [f'| lost | {o["terminal"]["lost"]} |', f'| churned | {o["terminal"]["churned"]} |', '',
              '## Conversión', '', '| Paso | Nuestro | Referencia externa |', '| --- | ---: | --- |']
    names = {'reply_rate': 'contactado → respondió', 'interest_rate': 'respondió → interesado',
             'interested_to_trial': 'interesado → prueba/piloto', 'activation_rate': 'prueba → activado',
             'activated_to_paid': 'activado → pagó', 'trial_to_paid': 'prueba → pagó',
             'bounce_rate': 'rebote'}
    for k, label in names.items():
        refs = [f"{b['label']}: {_pct(b['value'])}" for b in r['benchmarks_external'] if b['metric'] == k]
        rate = r['all']['rates'][k] if k in ('activation_rate', 'activated_to_paid', 'trial_to_paid') \
            else o['rates'][k]
        lines.append(f"| {label} | {_pct(rate)} | {'; '.join(refs) or '—'} |")
    i = r['inbound']
    lines += ['', f"Inbound (no vino de outbound): {i['contacts']} · prueba {i['reached']['trial']} · "
              f"activados {i['reached']['activated']} · pagaron {i['reached']['paid']}", '',
              '## Esta semana', '']
    rc = r['this_week']['replies_by_category']
    lines.append('- Respuestas: ' + (', '.join(f'{k} {v}' for k, v in sorted(rc.items())) or 'ninguna'))
    pe = r['this_week']['product_events']
    lines.append('- Eventos del producto: ' + (', '.join(f'{k} {v}' for k, v in sorted(pe.items()))
                                               or 'ninguno'))
    q = r['queues']
    lines += [f"- Borradores esperando tu aprobación: {q['drafts_pending_approval']}",
              f"- Para revisión humana: {q['human_review']} · reprogramados: {q['rescheduled']}", '',
              '## Referencias externas', '',
              '_No son resultados nuestros; sirven para saber si vamos bien._', '']
    seen = set()
    for b in r['benchmarks_external']:
        lines.append(f"- {b['label']}" + (f": {_pct(b['value'])}" if b['value'] is not None else '')
                     + f" — {b['source']}")
        seen.add(b['url'])
    lines += [''] + [f'  - {u}' for u in sorted(seen)]
    return '\n'.join(lines) + '\n'


if __name__ == "__main__":
    import os
    import tempfile
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp(prefix='salespipe_'))
    cfg = {'name': 'TuIAlista', 'prospecting': {}}
    prospects = [{'email': f'p{i}@e{i}.mx', 'status': 'contactado'} for i in range(100)]
    prospects += [{'email': f'n{i}@n{i}.mx', 'status': 'nuevo'} for i in range(20)]
    replies = [{'email': 'p0@e0.mx', 'category': 'interested'},
               {'email': 'p1@e1.mx', 'category': 'question'},
               {'email': 'p2@e2.mx', 'category': 'not_interested'},
               {'email': 'p3@e3.mx', 'category': 'auto_reply'},
               {'email': 'p4@e4.mx', 'category': 'bounce'}]
    ev = [scoring.normalize_event(e) for e in [
        {'user_id': 'a', 'email': 'ana@e0.mx', 'event': 'trial_started', 'ts': '2027-01-12T10:00:00Z'},
        {'user_id': 'a', 'event': 'agent_activated', 'ts': '2027-01-12T11:00:00Z'},
        {'user_id': 'a', 'event': 'paid', 'ts': '2027-01-19T11:00:00Z'},
        {'user_id': 'z', 'email': 'z@gmail.com', 'event': 'trial_started', 'ts': '2027-01-13T10:00:00Z'},
    ]]
    c = build_contacts('tuialista', cfg, prospects, replies, ev)
    f = funnel(c, 'outbound')
    assert f['reached']['prospect'] == 120 and f['reached']['contacted'] == 100, f
    assert f['reached']['replied'] == 3 and f['reached']['interested'] == 2, f   # ooo y rebote no
    assert f['reached']['paid'] == 1 and f['rates']['reply_rate'] == 0.03, f
    assert f['rates']['interest_rate'] == round(2 / 3, 4) and f['rates']['bounce_rate'] == 0.01
    assert f['terminal']['lost'] == 2, f
    assert funnel(c, 'inbound')['reached']['trial'] == 1
    rep = weekly_report('tuialista', cfg, today=date(2027, 1, 19), sales_base=tmp, events=ev,
                        prospects=prospects, replies=replies)
    md = Path(rep['files'][1]).read_text(encoding='utf-8')
    assert '3.43%' in md and 'externa' in md and '| 3% |' in md, md
    assert weekly_report('yayika', {'prospecting': {'b2c': True}})['refused']
    print('OK: etapas, conversiones, referencias externas etiquetadas, reporte semanal')
