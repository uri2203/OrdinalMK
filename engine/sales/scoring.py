"""
OrdinalMK — Ventas: puntaje de prospectos y de usuarios en prueba (PQL).

Cada puntaje trae su explicación (qué sumó y qué restó) y un nivel:
hot / warm / cold (o excluded). Pesos y umbrales configurables en
projects.yaml → sales.scoring.prospect / sales.scoring.pql (opcional).

(a) Prospectos (outbound B2B; Yayika rechazado):
    encaje: giro del ICP, país permitido, correo verificado, buzón de persona o
    de puesto, dominio de negocio, tamaño de empresa;
    interés: aperturas y clics (si el seguimiento está prendido; la secuencia lo
    trae apagado por entrega) y respuestas (replies.jsonl).

(b) PQL — usuarios en prueba, desde eventos del producto. Por qué: las pruebas
    que usan PQL convierten 2.8x más que las que no (Gainsight / Product-Led
    Growth Index 2022, https://www.gainsight.com/resource/benchmark-product-qualified-lead-pql-conversion-rates/).
    Customer.io recomienda UN evento de activación, puntuar a quien está en
    prueba y pasar a acción a los PQL (https://customer.io/learn/product-led-growth/saas-activation-playbook).
    Activación por proyecto (playbooks.py): TuIAlista = primera receta ejecutada
    o agente activado; Last-Mile = primer envío creado o primer repartidor
    agregado; Yayika = primer ciclo registrado (permitido: son SUS usuarias, en
    su onboarding, no outreach).

pql_actions() convierte PQL calientes en BORRADORES de correo de fin de prueba /
pasar a pago (drafts/, pending_approval). Nunca llamadas, nunca envía. En
proyectos B2C solo si el evento trae consentimiento (props.email_opt_in: true).

Esquema de eventos que deben mandar los productos (el endpoint no está hecho;
hoy se leen de reports/conversions/<proyecto>.jsonl o de un JSON/JSONL):
    {"project": "tuialista",            # id del proyecto en projects.yaml
     "user_id": "u_123",                # id estable del usuario/cuenta
     "email": "contacto@empresa.mx",    # opcional; une con el prospecto
     "event": "trial_started",          # ver EVENTS
     "ts": "2027-01-12T15:04:05Z",      # ISO 8601 UTC
     "props": {"trial_ends_at": "2027-01-19", "language": "es",
               "plan": "Agente Facturas", "email_opt_in": true}}
EVENTS: trial_started, pilot_started, first_recipe_run, agent_activated,
first_shipment_created, first_driver_added, first_cycle_logged, session,
free_tool_used, paid, canceled. Compatibles con conversions.py: type 'trial' =
trial_started, type 'paid' = paid.
"""

import hashlib
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from engine.measurement import conversions  # noqa: E402
from engine.prospecting import compliance, icp as icp_mod, suppression  # noqa: E402
from engine.sales import common, playbooks  # noqa: E402

EVENTS = ['trial_started', 'pilot_started', 'first_recipe_run', 'agent_activated',
          'first_shipment_created', 'first_driver_added', 'first_cycle_logged', 'session',
          'free_tool_used', 'paid', 'canceled']

PROSPECT_WEIGHTS = {
    'icp_category': 15, 'country_ok': 10, 'verified': 15, 'catch_all': 5,
    'named_contact': 10, 'role_mailbox': 5, 'business_domain': 5, 'size_fit': 5,
    'open': 2, 'open_cap': 6, 'click': 8, 'click_cap': 16,
    'reply_interested': 35, 'reply_question': 30, 'reply_not_interested': -60,
    'hot': 70, 'warm': 40, 'size_min': 2, 'size_max': 250,
}
PQL_WEIGHTS = {
    'trial_started': 10, 'activation': 40, 'extra_activation': 10, 'active_day': 5,
    'active_day_cap': 25, 'free_tool': 10, 'hot': 60, 'warm': 30,
}


def _weights(config: dict, kind: str, defaults: dict, override: dict = None) -> dict:
    w = dict(defaults)
    w.update(((common.sales_cfg(config).get('scoring') or {}).get(kind)) or {})
    w.update(override or {})
    return w


def _tier(score: int, w: dict) -> str:
    return 'hot' if score >= w['hot'] else 'warm' if score >= w['warm'] else 'cold'


# ── (a) prospectos ────────────────────────────────────────────────────────
def _size(prospect: dict):
    if isinstance(prospect.get('employees'), (int, float)):
        return int(prospect['employees'])
    m = re.search(r'(\d+)', str(prospect.get('employees') or prospect.get('estrato') or ''))
    return int(m.group(1)) if m else None


def score_prospect(prospect: dict, config: dict, engagement: dict = None,
                   weights: dict = None, suppression_path: Path = None) -> dict:
    w = _weights(config, 'prospect', PROSPECT_WEIGHTS, weights)
    icp = icp_mod.get_icp(config)
    email = (prospect.get('email') or '').strip().lower()
    why, score, excluded = [], 0, []
    kw = {'path': suppression_path} if suppression_path else {}

    def add(pts, text):
        nonlocal score
        score += pts
        why.append(f'{pts:+d} {text}')

    if suppression.is_suppressed(email, **kw):
        excluded.append('está en la lista de bajas')
    country = (prospect.get('country') or '').upper()
    rule = compliance.rule_for(country)
    if rule['mode'] == 'blocked':
        excluded.append(f'{country or "??"}: país sin correo en frío')
    c = compliance.check(prospect, icp['sender'])
    excluded += [r for r in c['reasons'] if 'sender.' not in r and 'prohib' not in r.lower()
                 and 'no revisado' not in r and 'no se contacta' not in r]
    ver = str(prospect.get('verification') or prospect.get('email_status') or '').lower()
    if ver in ('invalid', 'spamtrap', 'abuse', 'do_not_mail', 'disposable'):
        excluded.append(f'correo {ver}')
    eng = engagement or {}
    cats = list(eng.get('replies') or [])
    if any(x in ('unsubscribe', 'bounce') for x in cats):
        excluded.append('pidió baja o rebotó')

    if not excluded:
        cat = common.strip_accents(prospect.get('category') or prospect.get('query') or '')
        if cat and any(common.strip_accents(k) in cat for k in icp['categories']):
            add(w['icp_category'], 'giro dentro del ICP')
        if country in icp['countries'] or (not icp['countries'] and rule['mode'] != 'blocked'):
            add(w['country_ok'], f'país {country} permitido y en la lista del proyecto')
        if ver == 'valid':
            add(w['verified'], 'correo verificado')
        elif ver in ('catch-all', 'catch_all'):
            add(w['catch_all'], 'correo catch-all (sin confirmar)')
        if compliance.is_role_mailbox(email):
            add(w['role_mailbox'], 'buzón de puesto (contacto@, info@…)')
        else:
            add(w['named_contact'], 'correo de una persona con nombre')
        if compliance.email_domain(email) not in compliance.FREE_MAIL:
            add(w['business_domain'], 'dominio de negocio')
        n = _size(prospect)
        if n is not None and w['size_min'] <= n <= w['size_max']:
            add(w['size_fit'], f'tamaño ({n}+ personas) dentro del rango PyME')
        opens = int(eng.get('opens') or prospect.get('opens') or 0)
        clicks = int(eng.get('clicks') or prospect.get('clicks') or 0)
        if opens:
            add(min(opens * w['open'], w['open_cap']), f'{opens} apertura(s)')
        if clicks:
            add(min(clicks * w['click'], w['click_cap']), f'{clicks} clic(s)')
        if 'interested' in cats:
            add(w['reply_interested'], 'respondió con interés')
        elif 'question' in cats:
            add(w['reply_question'], 'respondió con una pregunta')
        if 'not_interested' in cats or 'wrong_person' in cats:
            add(w['reply_not_interested'], 'dijo que no le interesa / no es la persona')
    tier = 'excluded' if excluded else _tier(score, w)
    return {'email': email, 'name': prospect.get('name', ''), 'score': 0 if excluded else score,
            'tier': tier, 'why': why, 'excluded_because': excluded}


def reply_engagement(project_id: str, base: Path = None) -> dict:
    out = {}
    for r in common.read_jsonl((base or common.SALES_DIR) / project_id / 'replies.jsonl'):
        if r.get('email'):
            out.setdefault(r['email'].lower(), {'replies': []})['replies'].append(r.get('category'))
    return out


def score_prospects(project_id: str, config: dict, prospects: list = None, store_base: Path = None,
                    sales_base: Path = None, suppression_path: Path = None) -> dict:
    ref = common.b2c_refusal(project_id, config, 'puntaje de prospección')
    if ref:
        return ref
    if prospects is None:
        from engine.prospecting import store
        prospects = store.load(project_id, **({'base': store_base} if store_base else {}))
    eng = reply_engagement(project_id, sales_base)
    rows = [score_prospect(p, config, eng.get((p.get('email') or '').lower()),
                           suppression_path=suppression_path) for p in prospects]
    rows.sort(key=lambda r: (-r['score'], r['email']))
    tiers = {}
    for r in rows:
        tiers[r['tier']] = tiers.get(r['tier'], 0) + 1
    return {'project': project_id, 'count': len(rows), 'tiers': tiers, 'prospects': rows}


# ── (b) PQL ───────────────────────────────────────────────────────────────
def normalize_event(e: dict) -> dict:
    name = e.get('event') or {'trial': 'trial_started', 'paid': 'paid'}.get(e.get('type'), '')
    if name == 'pilot_started':
        name = 'trial_started'
    return {'user': str(e.get('user_id') or e.get('email') or '').lower(),
            'email': str(e.get('email') or '').lower(), 'event': name,
            'ts': str(e.get('ts') or ''), 'props': dict(e.get('props') or {})}


def load_events(project_id: str, events_file=None, conv_dir: Path = None) -> list:
    raw = conversions.load_events(project_id, **({'conv_dir': conv_dir} if conv_dir else {}))
    if events_file:
        p = Path(events_file)
        txt = p.read_text(encoding='utf-8')
        if p.suffix == '.jsonl':
            raw += [json.loads(l) for l in txt.splitlines() if l.strip()]
        else:
            data = json.loads(txt)
            raw += data.get('events', []) if isinstance(data, dict) else data
    out = []
    for e in raw:
        if e.get('project') and e['project'] != project_id:
            continue
        n = normalize_event(e)
        if n['user'] and n['event']:
            out.append(n)
    return out


def _d(ts: str):
    try:
        return datetime.fromisoformat(ts.replace('Z', '+00:00')).date()
    except (ValueError, AttributeError):
        return None


def score_pql(project_id: str, config: dict, user_events: list, weights: dict = None,
              today: date = None) -> dict:
    w = _weights(config, 'pql', PQL_WEIGHTS, weights)
    pb = playbooks.get(project_id)
    act = (pb.get('activation') or {}).get('events') or []
    today = today or date.today()
    evs = sorted(user_events, key=lambda e: e['ts'])
    names = [e['event'] for e in evs]
    why, score = [], 0

    def add(pts, text):
        nonlocal score
        score += pts
        why.append(f'{pts:+d} {text}')

    lang = next((e['props'].get('language') for e in evs if e['props'].get('language')),
                config.get('primary_language', 'es'))
    if 'trial_started' in names:
        add(w['trial_started'], 'empezó la prueba/piloto')
    done = [a for a in act if a in names]
    labels = (pb.get('activation') or {}).get('labels') or {}
    if done:
        lbl = labels.get(done[0], {})
        add(w['activation'], f"se activó: {lbl.get('es', done[0])}")
        for extra in done[1:]:
            add(w['extra_activation'], f"otra activación: {labels.get(extra, {}).get('es', extra)}")
    days = sorted({d for d in (_d(e['ts']) for e in evs) if d})
    if len(days) > 1:
        add(min((len(days) - 1) * w['active_day'], w['active_day_cap']),
            f'{len(days)} días con actividad')
    if any(e in (pb.get('free_tool_events') or []) for e in names):
        add(w['free_tool'], 'usó la herramienta gratis')
    paid = 'paid' in names
    churned = paid and names[::-1].index('canceled') < names[::-1].index('paid') \
        if 'canceled' in names and paid else False
    trial_end = None
    for e in evs:
        if e['event'] == 'trial_started':
            te = e['props'].get('trial_ends_at')
            if te:
                trial_end = _d(str(te)) or trial_end
            else:
                td = common.product_facts(project_id, config, lang).get('trial_days')
                start = _d(e['ts'])
                if td and start:
                    trial_end = start + timedelta(days=int(td))
    if churned:
        tier = 'churned'
    elif paid:
        tier = 'customer'
    else:
        tier = _tier(score, w)
        if tier == 'hot' and not done:
            tier = 'warm'
            why.append('(sin activación no pasa de warm)')
    email = next((e['email'] for e in evs if e['email']), '')
    consent = any(e['props'].get('email_opt_in') is True for e in evs)
    return {'user': evs[0]['user'] if evs else '', 'email': email, 'score': score, 'tier': tier,
            'why': why, 'activated': bool(done), 'activation_events': done, 'paid': paid,
            'trial_end': trial_end.isoformat() if trial_end else None,
            'days_left': (trial_end - today).days if trial_end else None,
            'language': lang, 'email_opt_in': consent}


def score_pqls(project_id: str, config: dict, events: list = None, events_file=None,
               conv_dir: Path = None, today: date = None) -> dict:
    """PQL de todos los usuarios (permitido también en B2C: onboarding propio)."""
    events = events if events is not None else load_events(project_id, events_file, conv_dir)
    by_user = {}
    for e in events:
        by_user.setdefault(e['user'], []).append(e)
    rows = [score_pql(project_id, config, evs, today=today) for evs in by_user.values()]
    rows.sort(key=lambda r: (-r['score'], r['user']))
    tiers = {}
    for r in rows:
        tiers[r['tier']] = tiers.get(r['tier'], 0) + 1
    return {'project': project_id, 'users': len(rows), 'tiers': tiers, 'pqls': rows,
            'activation_events': (playbooks.get(project_id).get('activation') or {}).get('events', [])}


def pql_actions(project_id: str, config: dict, scored: dict, base: Path = None,
                today: date = None) -> list:
    """PQL caliente sin pagar → borrador de fin de prueba / pasar a pago.
    Nunca llamadas; nunca envía; un borrador por usuario."""
    pb = playbooks.get(project_id)
    b2c = icp_mod.is_b2c(config)
    tset = playbooks.PQL_TEMPLATES['formal' if pb.get('formal', True) else 'informal']
    drafts_dir = common.project_dir(project_id, base) / 'drafts'
    actions = []
    for r in scored.get('pqls', []):
        if r['tier'] != 'hot':
            continue
        if not r['email']:
            actions.append({'user': r['user'], 'action': 'none', 'reason': 'sin correo'})
            continue
        if b2c and not r['email_opt_in']:
            actions.append({'user': r['user'], 'action': 'none',
                            'reason': 'B2C sin consentimiento de correo (props.email_opt_in)'})
            continue
        if suppression.is_suppressed(r['email']):
            actions.append({'user': r['user'], 'action': 'none', 'reason': 'en la lista de bajas'})
            continue
        lang = r['language'] if r['language'] in tset else next(iter(tset))
        t = tset[lang]
        facts = common.product_facts(project_id, config, lang)
        label = ((pb.get('activation') or {}).get('labels') or {}).get(
            r['activation_events'][0], {}).get(lang, '')
        trial_line = t['trial_end'].format(trial_end=common.fmt_date(r['trial_end'], lang)) \
            if r['trial_end'] else t['trial_soon']
        try:
            body = common.fill(t['body'], dict(facts, activation_label=label, trial_line=trial_line),
                               allow_empty=('trial_line',))
            subject = common.fill(t['subject'], facts)
        except common.MissingFact as e:
            actions.append({'user': r['user'], 'action': 'none', 'reason': f'falta el dato {e}'})
            continue
        did = 'pql-' + hashlib.sha256(r['user'].encode()).hexdigest()[:12]
        f = drafts_dir / f'{did}.json'
        if f.exists():
            actions.append({'user': r['user'], 'action': 'exists', 'draft': did})
            continue
        common.write_json(f, {'id': did, 'project': project_id, 'kind': 'pql_upgrade',
                              'status': 'pending_approval', 'to': r['email'], 'subject': subject,
                              'body': body, 'language': lang, 'score': r['score'], 'why': r['why'],
                              'created_at': common.now_iso(), 'sent': False,
                              'how_to_send': 'Revísalo y mándalo tú. OrdinalMK no envía.'})
        actions.append({'user': r['user'], 'action': 'draft', 'draft': did})
    return actions


if __name__ == "__main__":
    import os
    import tempfile
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp(prefix='scoring_'))
    cfg = {'name': 'TuIAlista', 'primary_language': 'es',
           'landing': {'es': {'cta_link': 'https://tuialista.com/catalogo/'}},
           'products': [{'name': 'A', 'price': 19, 'currency': 'USD', 'trial_days': 7}],
           'prospecting': {'countries': ['MX'], 'categories': ['contable']}}
    prov = {'source_url': 'DENUE', 'collected_at': '2027-01-01'}
    p = {'name': 'Despacho A', 'email': 'contacto@a.mx', 'website': 'https://a.mx', 'country': 'MX',
         'category': 'Servicios de contabilidad', 'verification': 'valid', 'estrato': '6 a 10 personas',
         'provenance': prov, 'is_company': True}
    s = score_prospect(p, dict(cfg, prospecting=dict(cfg['prospecting'], categories=['contabilidad'])),
                       suppression_path=tmp / 's.json')
    assert s['tier'] == 'warm' and any('verificado' in x for x in s['why']), s
    s2 = score_prospect(p, cfg, {'replies': ['interested']}, suppression_path=tmp / 's.json')
    assert s2['tier'] == 'hot', s2
    de = score_prospect(dict(p, country='DE', email='info@k.de', website='https://k.de'), cfg,
                        suppression_path=tmp / 's.json')
    assert de['tier'] == 'excluded'
    evs = [normalize_event(e) for e in [
        {'user_id': 'u1', 'email': 'ana@a.mx', 'event': 'trial_started', 'ts': '2027-01-12T10:00:00Z'},
        {'user_id': 'u1', 'event': 'agent_activated', 'ts': '2027-01-12T11:00:00Z'},
        {'user_id': 'u1', 'event': 'session', 'ts': '2027-01-14T11:00:00Z'},
        {'user_id': 'u1', 'event': 'free_tool_used', 'ts': '2027-01-15T11:00:00Z'},
        {'user_id': 'u2', 'event': 'trial_started', 'ts': '2027-01-12T10:00:00Z'},
        {'user_id': 'u2', 'event': 'session', 'ts': '2027-01-13T10:00:00Z'},
        {'user_id': 'u2', 'event': 'session', 'ts': '2027-01-14T10:00:00Z'},
        {'user_id': 'u2', 'event': 'session', 'ts': '2027-01-15T10:00:00Z'},
        {'user_id': 'u2', 'event': 'session', 'ts': '2027-01-16T10:00:00Z'},
        {'user_id': 'u2', 'event': 'session', 'ts': '2027-01-17T10:00:00Z'},
        {'user_id': 'u2', 'event': 'free_tool_used', 'ts': '2027-01-18T10:00:00Z'},
        {'user_id': 'u2', 'event': 'free_tool_used', 'ts': '2027-01-19T10:00:00Z'},
    ]]
    sc = score_pqls('tuialista', cfg, events=evs, today=date(2027, 1, 17))
    u1 = next(r for r in sc['pqls'] if r['user'] == 'u1')
    u2 = next(r for r in sc['pqls'] if r['user'] == 'u2')
    assert u1['tier'] == 'hot' and u1['trial_end'] == '2027-01-19' and u1['days_left'] == 2, u1
    assert u2['tier'] == 'warm' and u2['score'] == 45, u2
    low = score_pql('tuialista', cfg, [e for e in evs if e['user'] == 'u2'], weights={'hot': 40},
                    today=date(2027, 1, 17))
    assert low['tier'] == 'warm' and 'sin activación' in low['why'][-1], low  # sin activación no es hot
    acts = pql_actions('tuialista', cfg, sc, base=tmp)
    assert acts == [{'user': 'u1', 'action': 'draft', 'draft': acts[0]['draft']}]
    print('OK: puntaje con explicación, PQL por activación, borrador sin envío')
