"""
OrdinalMK — Crecimiento: correos de ciclo de vida por COMPORTAMIENTO.

Basado en el playbook de activación de Customer.io
(https://customer.io/learn/product-led-growth/saas-activation-playbook):
  - un solo evento de activación por producto (config/growth.yaml ->
    activation_event);
  - empujón a los 3 días si no se activó, que se CANCELA en cuanto se activa,
    con 50 % de control (holdout) para medir si sirve;
  - cuenta regresiva de la prueba y aviso de prueba terminada;
  - personalizado con el avance real de la persona y en su idioma.

Qué hace en cada corrida (una vez al día):
  por cada persona con el evento de entrada de un journey -> para cada paso:
    aún no toca                         -> nada
    se pasó su ventana                  -> 'expired' (no sale tarde)
    no aplica a su país                 -> 'not_applicable'
    ya hizo lo que el paso pedía        -> 'exit'   (sale del paso; p. ej. se activó)
    le falta un requisito               -> espera (no se registra)
    cae en el grupo de control          -> 'holdout' (no se le escribe; se mide)
    si no                               -> borrador en la COLA de correo
  y antes de encolar: doble opt-in + lista de bajas (consent.can_email), enlaces
  configurados (si falta uno, ese paso no sale y se dice cuál) y máximo 1
  correo de ciclo de vida por persona al día.

NADA se envía: los correos quedan como borradores en reports/email_queue
(engine/distribution/email_sender.enqueue). Se corre solo si
config/growth.yaml -> <proyecto>.lifecycle.enabled es true.
"""

import hashlib
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.growth import consent, events as ev_mod
from engine.growth.copy_lifecycle import COPY, FOOTER, AGENTS_FALLBACK
from engine.growth.settings import growth_config, holdout_pct, is_unset, link
from engine.growth.store import Store

KIND = 'lifecycle'
LINK_RE = re.compile(r'\{link_([a-z_]+)\}')


def _trial_days(config: dict) -> int:
    for p in (config or {}).get('products') or []:
        if p.get('trial_days'):
            try:
                return int(p['trial_days'])
            except (TypeError, ValueError):
                pass
    return 7


def journeys(project_id: str, config: dict = None) -> list:
    """Journeys por proyecto. day = días después del evento ancla."""
    if project_id == 'tuialista':
        td = _trial_days(config)
        return [
            {'id': 'trial', 'entry_event': 'trial_started', 'anchor': 'first',
             'exit_on': list(ev_mod.GLOBAL_EXIT), 'steps': [
                 {'id': 'welcome', 'day': 0, 'window_days': 2},
                 {'id': 'activation_nudge', 'day': 3, 'unless': ['recipe_run', 'paid'],
                  'holdout': True},
                 {'id': 'progress', 'day': 4, 'requires': ['recipe_run'], 'unless': ['paid'],
                  'personalize': True},
                 {'id': 'trial_2_days', 'day': td - 2, 'unless': ['paid'], 'window_days': 1},
                 {'id': 'trial_1_day', 'day': td - 1, 'unless': ['paid'], 'window_days': 1},
                 {'id': 'trial_ended', 'day': td, 'unless': ['paid']},
             ]},
            {'id': 'winback', 'entry_event': 'canceled', 'anchor': 'last',
             'exit_on': list(ev_mod.GLOBAL_EXIT), 'steps': [
                 {'id': 'winback', 'day': 30, 'unless': ['paid'], 'window_days': 5}]},
            {'id': 'review', 'entry_event': 'paid', 'anchor': 'first',
             'exit_on': list(ev_mod.GLOBAL_EXIT), 'steps': [
                 {'id': 'review_request', 'day': 14, 'unless': ['canceled'],
                  'review_links': True, 'window_days': 7}]},
        ]
    if project_id == 'lastmile':
        return [
            {'id': 'pilot', 'entry_event': 'signup', 'anchor': 'first',
             'exit_on': list(ev_mod.GLOBAL_EXIT), 'steps': [
                 {'id': 'create_company', 'day': 0, 'unless': ['company_created'], 'window_days': 2},
                 {'id': 'first_driver', 'day': 1, 'unless': ['driver_added']},
                 {'id': 'first_shipment', 'day': 3, 'unless': ['shipment_created'], 'holdout': True},
                 {'id': 'tracking_page', 'day': 7, 'unless': ['tracking_shared']},
                 {'id': 'cfdi_mx', 'day': 14, 'unless': ['cfdi_enabled'], 'countries': ['MX'],
                  'window_days': 5},
             ]},
            {'id': 'review', 'entry_event': 'paid', 'anchor': 'first',
             'exit_on': list(ev_mod.GLOBAL_EXIT), 'steps': [
                 {'id': 'review_request', 'day': 30, 'unless': ['canceled'],
                  'review_links': True, 'window_days': 7}]},
        ]
    if project_id == 'yayika':
        return [
            {'id': 'founders', 'entry_event': 'founder_joined', 'anchor': 'first',
             'exit_on': list(ev_mod.GLOBAL_EXIT), 'steps': [
                 {'id': 'founder_welcome', 'day': 0, 'window_days': 2},
                 {'id': 'log_cycle', 'day': 2, 'unless': ['cycle_logged'], 'holdout': True},
                 {'id': 'phase_plan', 'day': 7},
                 {'id': 'founder_review', 'day': 25, 'unless': ['canceled'], 'window_days': 7},
             ]},
            {'id': 'winback', 'entry_event': 'canceled', 'anchor': 'last',
             'exit_on': list(ev_mod.GLOBAL_EXIT), 'steps': [
                 {'id': 'winback', 'day': 30, 'unless': ['paid'], 'window_days': 5}]},
        ]
    return []


def in_holdout(project_id: str, key: str, user_id: str, pct: int) -> bool:
    """Asignación DETERMINISTA al grupo de control: misma persona, mismo grupo."""
    h = hashlib.sha256(f"{project_id}:{key}:{user_id}".encode('utf-8')).hexdigest()
    return int(h[:8], 16) % 100 < pct


def _lang(user: dict, config: dict, copy_for_step: dict) -> str:
    supported = (config or {}).get('languages') or []
    lang = (user.get('language') or '').lower().split('-')[0]
    if lang in copy_for_step and (not supported or lang in supported):
        return lang
    primary = (config or {}).get('primary_language') or 'es'
    return primary if primary in copy_for_step else 'en'


def _review_links(gcfg: dict) -> str:
    rl = gcfg.get('review_links') or {}
    names = {'g2': 'G2', 'capterra': 'Capterra', 'getapp': 'GetApp',
             'app_store': 'App Store', 'google_play': 'Google Play'}
    lines = [f"{names.get(k, k)}: {v}" for k, v in rl.items()
             if not is_unset(v) and str(v).startswith('https://')]
    return "\n".join(lines)


def render(project_id: str, step: dict, user: dict, config: dict, gcfg: dict) -> dict:
    """Arma asunto y cuerpo en el idioma de la persona. {'ok', 'subject', 'body',
    'language', 'reasons'}. Si falta un enlace o un texto, no sale."""
    copy = (COPY.get(project_id) or {}).get(step['id']) or {}
    if not copy:
        return {'ok': False, 'reasons': [f"sin texto para el paso {step['id']}"]}
    lang = _lang(user, config, copy)
    subject, body = copy[lang]
    body = body + "\n\n" + FOOTER.get(lang, FOOTER['en'])
    values = {'brand': (config or {}).get('name', project_id),
              'trial_days': _trial_days(config)}
    reasons = []
    for name in sorted(set(LINK_RE.findall(subject + body))):
        url = link(gcfg, name)
        if not url:
            reasons.append(f"falta links.{name} (https) en config/growth.yaml")
        values[f'link_{name}'] = url
    if step.get('review_links'):
        values['review_links'] = _review_links(gcfg)
        if not values['review_links']:
            reasons.append('sin review_links configurados (G2/Capterra): no se pide reseña sin dónde dejarla')
    if step.get('personalize'):
        values['recipes_run'] = int((user.get('counts') or {}).get('recipe_run', 0))
        agents = (user.get('values') or {}).get('agent') or []
        values['agents'] = ', '.join(str(a) for a in agents) or AGENTS_FALLBACK.get(lang, '')
    if reasons:
        return {'ok': False, 'language': lang, 'reasons': reasons}
    try:
        return {'ok': True, 'language': lang, 'subject': subject.format(**values),
                'body': body.format(**values), 'reasons': []}
    except (KeyError, IndexError) as e:
        return {'ok': False, 'language': lang, 'reasons': [f'marcador sin valor: {e}']}


def _log_key(uid: str, journey_id: str, anchor: datetime, step_id: str) -> str:
    return f"{uid}|{journey_id}|{anchor.isoformat()}|{step_id}"


def plan(project_id: str, config: dict, gcfg: dict = None, now: datetime = None,
         store: Store = None, conv_dir: Path = None, users: dict = None) -> list:
    """Decide (sin efectos) qué toca a cada persona. Lista de decisiones."""
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    store = store or Store()
    now = now or datetime.now(timezone.utc)
    if users is None:
        users = ev_mod.users(ev_mod.load(project_id, store=store, conv_dir=conv_dir))
    log = store.all(KIND, project_id) or {}
    pct = holdout_pct(gcfg)
    out = []
    for uid, u in users.items():
        for j in journeys(project_id, config):
            if j['entry_event'] not in u['first']:
                continue
            anchor = u['first'][j['entry_event']] if j['anchor'] == 'first' \
                else u['last'][j['entry_event']]
            exited = [e for e in j.get('exit_on', []) if ev_mod.happened_after(u, e, anchor, now)]
            for step in j['steps']:
                key = _log_key(uid, j['id'], anchor, step['id'])
                if key in log:
                    continue
                due = anchor + timedelta(days=step['day'])
                if now < due:
                    continue
                d = {'user_id': uid, 'email': u.get('email', ''), 'journey': j['id'],
                     'step': step['id'], 'anchor': anchor.isoformat(), 'key': key,
                     'due': due.isoformat()}
                if exited:
                    out.append(dict(d, decision='exit', reason=f'salió: {", ".join(exited)}'))
                    continue
                if now > due + timedelta(days=step.get('window_days', 3)):
                    out.append(dict(d, decision='expired', reason='se pasó su ventana'))
                    continue
                if step.get('countries') and (u.get('country') or '') not in step['countries']:
                    out.append(dict(d, decision='not_applicable',
                                    reason=f"solo {', '.join(step['countries'])}"))
                    continue
                done = [e for e in step.get('unless', []) if ev_mod.happened_after(u, e, anchor, now)]
                if done:
                    out.append(dict(d, decision='exit', reason=f'ya hizo: {", ".join(done)}'))
                    continue
                missing = [e for e in step.get('requires', [])
                           if not ev_mod.happened_after(u, e, anchor, now)]
                if missing:
                    out.append(dict(d, decision='wait', reason=f'falta: {", ".join(missing)}'))
                    continue
                if step.get('holdout') and in_holdout(project_id, f"{j['id']}:{step['id']}", uid, pct):
                    out.append(dict(d, decision='holdout', reason=f'grupo de control ({pct} %)'))
                    continue
                out.append(dict(d, decision='queue', step_def=step, user=u))
    return out


def run(project_id: str, config: dict, gcfg: dict = None, now: datetime = None,
        store: Store = None, conv_dir: Path = None, queue_dir: Path = None,
        suppression_path: Path = None, write: bool = True) -> dict:
    """Aplica el plan: encola borradores (nunca envía) y registra decisiones."""
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    store = store or Store()
    now = now or datetime.now(timezone.utc)
    decisions = plan(project_id, config, gcfg, now, store, conv_dir)
    cap = int(gcfg.get('max_emails_per_user_per_day', 1) or 1)
    today = now.date().isoformat()
    sent_today = {}
    for rec in (store.all(KIND, project_id) or {}).values():
        if rec.get('status') == 'queued' and str(rec.get('at', ''))[:10] == today:
            sent_today[rec['user_id']] = sent_today.get(rec['user_id'], 0) + 1
    from engine.distribution import email_sender
    from_addr = ((config or {}).get('email') or {}).get('from') or ''
    counts = {'queued': 0, 'holdout': 0, 'exit': 0, 'expired': 0, 'not_applicable': 0,
              'wait': 0, 'blocked_consent': 0, 'blocked_config': 0, 'capped': 0}
    problems, sample = set(), []
    for d in sorted(decisions, key=lambda x: x['due']):
        kind = d['decision']
        base = {'user_id': d['user_id'], 'journey': d['journey'], 'step': d['step'],
                'anchor': d['anchor'], 'at': now.isoformat()}
        if kind == 'wait':
            counts['wait'] += 1
            continue
        if kind != 'queue':
            counts[kind] += 1
            if write:
                store.put(KIND, project_id, d['key'], dict(base, status=kind, reason=d.get('reason')))
            continue
        if sent_today.get(d['user_id'], 0) >= cap:
            counts['capped'] += 1
            continue
        chk = consent.can_email(project_id, d['email'], 'lifecycle', store=store,
                                suppression_path=suppression_path)
        if not chk['ok']:
            counts['blocked_consent'] += 1
            continue
        msg = render(project_id, d['step_def'], d['user'], config, gcfg)
        if not msg['ok']:
            counts['blocked_config'] += 1
            problems.update(msg['reasons'])
            continue
        if write:
            kw = {'queue_dir': queue_dir} if queue_dir else {}
            email_sender.enqueue(d['email'], msg['subject'], msg['body'], from_addr,
                                 meta={'project': project_id, 'kind': 'lifecycle',
                                       'journey': d['journey'], 'step': d['step'],
                                       'user_id': d['user_id'], 'language': msg['language']}, **kw)
            store.put(KIND, project_id, d['key'], dict(base, status='queued',
                                                        language=msg['language']))
        sent_today[d['user_id']] = sent_today.get(d['user_id'], 0) + 1
        counts['queued'] += 1
        if len(sample) < 3:
            sample.append({'to': d['email'], 'subject': msg['subject'], 'step': d['step']})
    return {'project': project_id, 'counts': counts, 'problems': sorted(problems),
            'sample': sample, 'write': write}


def run_if_enabled(project_id: str, config: dict, gcfg: dict = None, **kw) -> dict:
    """Punto de entrada del orquestador: solo si lifecycle.enabled y con estado
    persistente (Supabase) o local_state_ok explícito."""
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    lc = gcfg.get('lifecycle') or {}
    if not lc.get('enabled'):
        return {'project': project_id, 'skipped': 'lifecycle.enabled: false'}
    store = kw.get('store') or Store()
    if store.backend != 'supabase' and not lc.get('local_state_ok'):
        return {'project': project_id,
                'skipped': 'falta Supabase (SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY): sin estado '
                           'persistente se repetirían correos. Para probar en tu PC: '
                           'lifecycle.local_state_ok: true'}
    kw['store'] = store
    return run(project_id, config, gcfg, **kw)


if __name__ == "__main__":
    import os, tempfile, shutil
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp(prefix='lifecycle_'))
    try:
        st, q, sp, cd = Store(tmp / 's'), tmp / 'q', tmp / 'supp.json', tmp / 'conv'
        cfg = {'name': 'TuIAlista', 'languages': ['es', 'en', 'pt', 'fr', 'de', 'it'],
               'primary_language': 'es', 'email': {'from': 'TuIAlista <hello@tuialista.com>'},
               'products': [{'name': 'Agente Facturas', 'trial_days': 7}]}
        g = {'holdout_pct': 50, 'max_emails_per_user_per_day': 1,
             'lifecycle': {'enabled': True, 'local_state_ok': True},
             'links': {'unsubscribe': 'https://tuialista.com/baja', 'first_recipe': 'https://tuialista.com/guia',
                       'pricing': 'https://tuialista.com/catalogo/', 'portal': 'https://tuialista.com/portal',
                       'free_tool': 'https://tuialista.com/herramientas/quien-te-debe/'},
             'review_links': {'g2': 'EDGAR decide'}}
        t0 = datetime(2027, 2, 1, 15, tzinfo=timezone.utc)

        def confirm_consent(email):
            r = consent.request_optin('tuialista', email, store=st, now=t0, suppression_path=sp)
            consent.confirm('tuialista', r['token'], store=st, now=t0)

        for i in range(40):
            uid = f'u{i}'
            ev_mod.record('tuialista', {'name': 'trial_started', 'user_id': uid, 'email': f'{uid}@x.com',
                                        'language': 'es' if i % 2 else 'en', 'ts': t0.isoformat()}, store=st)
            confirm_consent(f'{uid}@x.com')
        # u0 se activa el día 1 (no debe recibir el empujón del día 3)
        ev_mod.record('tuialista', {'name': 'recipe_run', 'user_id': 'u0', 'agent': 'Facturas',
                                    'ts': (t0 + timedelta(days=1)).isoformat()}, store=st)
        # u1 sin consentimiento confirmado
        ev_mod.record('tuialista', {'name': 'trial_started', 'user_id': 'nocons', 'email': 'n@x.com',
                                    'ts': t0.isoformat()}, store=st)

        r0 = run('tuialista', cfg, g, now=t0 + timedelta(hours=1), store=st, queue_dir=q,
                 suppression_path=sp, conv_dir=cd)
        assert r0['counts']['queued'] == 40 and r0['counts']['blocked_consent'] == 1, r0
        # día 3: empujón solo a quien no se activó, con 50 % de control determinista
        r3 = run('tuialista', cfg, g, now=t0 + timedelta(days=3, hours=1), store=st, queue_dir=q,
                 suppression_path=sp, conv_dir=cd)
        log = st.all(KIND, 'tuialista')
        u0 = [v for k, v in log.items() if k.startswith('u0|') and v['step'] == 'activation_nudge']
        assert u0 and u0[0]['status'] == 'exit', 'se activó -> sale del empujón'
        hold = r3['counts']['holdout']
        assert r3['counts']['queued'] + hold + r3['counts']['blocked_consent'] == 40 and 5 < hold < 34, r3
        assert in_holdout('tuialista', 'trial:activation_nudge', 'u7', 50) == \
            in_holdout('tuialista', 'trial:activation_nudge', 'u7', 50), 'determinista'
        assert sum(in_holdout('p', 'k', f'u{i}', 0) for i in range(100)) == 0
        assert sum(in_holdout('p', 'k', f'u{i}', 100) for i in range(100)) == 100
        # día 4: avance personalizado solo para el activado
        r4 = run('tuialista', cfg, g, now=t0 + timedelta(days=4, hours=1), store=st, queue_dir=q,
                 suppression_path=sp, conv_dir=cd)
        from engine.distribution.email_sender import load_queue
        prog = [m for m in load_queue(q) if m['meta'].get('step') == 'progress']
        assert len(prog) == 1 and 'Facturas' in prog[0]['body'] and ': 1' in prog[0]['body'], prog
        # correr dos veces el mismo día no duplica
        again = run('tuialista', cfg, g, now=t0 + timedelta(days=4, hours=2), store=st, queue_dir=q,
                    suppression_path=sp, conv_dir=cd)
        assert again['counts']['queued'] == 0
        # paga u2 -> no recibe cuenta regresiva
        ev_mod.record('tuialista', {'name': 'paid', 'user_id': 'u2', 'ts': (t0 + timedelta(days=4, hours=3)).isoformat()}, store=st)
        r5 = run('tuialista', cfg, g, now=t0 + timedelta(days=5, hours=1), store=st, queue_dir=q,
                 suppression_path=sp, conv_dir=cd)
        assert r5['counts']['queued'] == 39 and r5['counts']['exit'] >= 1, r5
        # baja -> nada más
        consent.withdraw('tuialista', 'u3@x.com', store=st, suppression_path=sp)
        r6 = run('tuialista', cfg, g, now=t0 + timedelta(days=6, hours=1), store=st, queue_dir=q,
                 suppression_path=sp, conv_dir=cd)
        assert r6['counts']['blocked_consent'] == 2 and r6['counts']['queued'] == 38, r6
        assert all(m['status'] == 'draft' for m in load_queue(q)), 'solo borradores'
        # reseña sin enlaces configurados -> no sale y lo dice
        ev_mod.record('tuialista', {'name': 'paid', 'user_id': 'u5', 'ts': (t0 + timedelta(days=6)).isoformat()}, store=st)
        r7 = run('tuialista', cfg, g, now=t0 + timedelta(days=20, hours=1), store=st, queue_dir=q,
                 suppression_path=sp, conv_dir=cd)
        assert any('review_links' in p for p in r7['problems']), r7
        # enlace faltante -> el paso no sale
        bad = render('tuialista', {'id': 'welcome'}, {'language': 'es'}, cfg, {'links': {}})
        assert not bad['ok'] and any('links.first_recipe' in r for r in bad['reasons'])
        assert any('links.unsubscribe' in r for r in bad['reasons']), 'baja obligatoria'
        # interruptor y estado persistente
        assert 'skipped' in run_if_enabled('tuialista', cfg, {'lifecycle': {'enabled': False}})
        assert 'Supabase' in run_if_enabled('tuialista', cfg, {'lifecycle': {'enabled': True}},
                                            store=Store())['skipped']
        # Last-Mile: CFDI solo MX
        lm = {'name': 'Last-Mile', 'languages': ['es', 'en'], 'primary_language': 'es'}
        stl = Store(tmp / 'lm')
        for uid, c in (('a', 'MX'), ('b', 'US')):
            ev_mod.record('lastmile', {'name': 'signup', 'user_id': uid, 'country': c,
                                       'email': f'{uid}@e.com', 'ts': t0.isoformat()}, store=stl)
        dec = plan('lastmile', lm, {'holdout_pct': 50}, now=t0 + timedelta(days=14, hours=1), store=stl,
                   conv_dir=cd)
        cf = {d['user_id']: d['decision'] for d in dec if d['step'] == 'cfdi_mx'}
        assert cf['a'] == 'queue' and cf['b'] == 'not_applicable', cf
        # cobertura de textos: cada paso en TODOS los idiomas del proyecto
        langs = {'tuialista': ['es', 'en', 'pt', 'fr', 'de', 'it'],
                 'lastmile': ['es', 'en', 'pt', 'fr', 'de', 'zh', 'ja', 'ko', 'ar', 'hi', 'it', 'nl'],
                 'yayika': ['es', 'en', 'pt', 'fr', 'de']}
        for pid, ls in langs.items():
            for j in journeys(pid, cfg):
                for s in j['steps']:
                    missing = [l for l in ls if l not in COPY[pid].get(s['id'], {})]
                    assert not missing, (pid, s['id'], missing)
            for l in ls:
                assert l in FOOTER
        print('OK: journeys por comportamiento (sale al activarse, holdout 50 % determinista, '
              'cuenta regresiva, avance propio, consentimiento + bajas, 1/día, sin enlace no sale, '
              'CFDI solo MX, textos en todos los idiomas, solo borradores)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
