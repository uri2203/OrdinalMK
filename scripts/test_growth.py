#!/usr/bin/env python
"""Pruebas offline de crecimiento (engine/growth). No toca red, no envía ni
publica nada: todo en carpetas temporales.

Corre las autopruebas de cada módulo y, además, las reglas de punta a punta:
  consentimiento obligatorio, lista de bajas respetada, holdout determinista,
  journeys que salen al activarse, Yayika nunca en frío, países prohibidos
  omitidos, comparación sin fuente bloqueada, textos de lanzamiento dentro de
  límites, lifecycle apagado por defecto y kits/lanzamiento al día."""
import os
import runpy
import shutil
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
for k in ('SUPABASE_URL', 'SUPABASE_SERVICE_ROLE_KEY', 'RESEND_API_KEY', 'INSTANTLY_API_KEY',
          'ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN'):
    os.environ.pop(k, None)

MODULES = ['engine/growth/settings.py', 'engine/growth/store.py', 'engine/growth/events.py',
           'engine/growth/consent.py', 'engine/growth/lifecycle.py', 'engine/growth/referral.py',
           'engine/growth/partners.py', 'engine/growth/comparisons.py', 'engine/growth/launch.py',
           'engine/growth/experiments.py', 'engine/growth/runner.py',
           'engine/distribution/email_sender.py', 'engine/review/queue.py']
failed = []
for m in MODULES:
    try:
        runpy.run_path(str(ROOT / m), run_name='__main__')
    except SystemExit:
        pass
    except Exception as e:
        failed.append((m, e))
        print(f'FALLÓ {m}: {e!r}')


def check(name, fn):
    try:
        fn()
        print(f'OK: {name}')
    except Exception as e:
        failed.append((name, e))
        print(f'FALLÓ {name}: {e!r}')


from engine.growth import comparisons, consent, events, launch, lifecycle, partners, referral
from engine.growth.settings import growth_config, load_projects
from engine.growth.store import Store
from engine.distribution.email_sender import load_queue
from engine.prospecting import suppression, icp

PROJECTS = load_projects()
T0 = datetime(2027, 2, 1, 15, tzinfo=timezone.utc)
G = {'holdout_pct': 50, 'max_emails_per_user_per_day': 1,
     'lifecycle': {'enabled': True, 'local_state_ok': True},
     'links': {k: f'https://tuialista.com/{k}' for k in
               ('unsubscribe', 'first_recipe', 'pricing', 'portal', 'free_tool')}}


def _setup(tmp, consented=True, n=1):
    st = Store(tmp / 's')
    for i in range(n):
        uid = f'u{i}'
        events.record('tuialista', {'name': 'trial_started', 'user_id': uid, 'email': f'{uid}@x.com',
                                    'language': 'es', 'ts': T0.isoformat()}, store=st)
        if consented:
            tk = consent.request_optin('tuialista', f'{uid}@x.com', store=st, suppression_path=tmp / 'sp.json')['token']
            consent.confirm('tuialista', tk, store=st)
    return st


def _run(tmp, st, days):
    return lifecycle.run('tuialista', PROJECTS['tuialista'], G, now=T0 + timedelta(days=days, hours=1),
                         store=st, queue_dir=tmp / 'q', suppression_path=tmp / 'sp.json', conv_dir=tmp / 'c')


def t_consent_required():
    tmp = Path(tempfile.mkdtemp())
    try:
        st = _setup(tmp, consented=False)
        r = _run(tmp, st, 0)
        assert r['counts']['queued'] == 0 and r['counts']['blocked_consent'] == 1, r
        assert not load_queue(tmp / 'q')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_suppression():
    tmp = Path(tempfile.mkdtemp())
    try:
        st = _setup(tmp)
        suppression.add('u0@x.com', 'baja', path=tmp / 'sp.json')
        r = _run(tmp, st, 0)
        assert r['counts']['queued'] == 0 and r['counts']['blocked_consent'] == 1, r
        assert not consent.can_email('tuialista', 'u0@x.com', store=st, suppression_path=tmp / 'sp.json')['ok']
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_holdout_deterministic():
    a = [lifecycle.in_holdout('tuialista', 'trial:activation_nudge', f'u{i}', 50) for i in range(500)]
    b = [lifecycle.in_holdout('tuialista', 'trial:activation_nudge', f'u{i}', 50) for i in range(500)]
    assert a == b and 200 < sum(a) < 300, sum(a)


def t_exit_on_activation():
    tmp = Path(tempfile.mkdtemp())
    try:
        st = _setup(tmp, n=60)
        _run(tmp, st, 0)
        for i in range(60):
            events.record('tuialista', {'name': 'recipe_run', 'user_id': f'u{i}',
                                        'ts': (T0 + timedelta(days=1)).isoformat()}, store=st)
        r = _run(tmp, st, 3)
        assert r['counts']['queued'] == 0 and r['counts']['holdout'] == 0 and r['counts']['exit'] == 60, r
        assert not [m for m in load_queue(tmp / 'q') if m['meta'].get('step') == 'activation_nudge']
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_one_per_day():
    tmp = Path(tempfile.mkdtemp())
    try:
        st, sp = Store(tmp / 's'), tmp / 'sp.json'
        events.record('lastmile', {'name': 'signup', 'user_id': 'e1', 'email': 'ops@empresa.mx',
                                   'country': 'MX', 'language': 'es', 'ts': T0.isoformat()}, store=st)
        tk = consent.request_optin('lastmile', 'ops@empresa.mx', store=st, suppression_path=sp)['token']
        consent.confirm('lastmile', tk, store=st)
        g = {'holdout_pct': 50, 'max_emails_per_user_per_day': 1,
             'links': {k: f'https://lastmile-platform.onrender.com/{k}' for k in
                       ('unsubscribe', 'app', 'help_company', 'help_driver')}}
        kw = dict(store=st, queue_dir=tmp / 'q', suppression_path=sp, conv_dir=tmp / 'c')
        # el día 1 vencen dos pasos (crear empresa y primer repartidor): solo sale uno
        r = lifecycle.run('lastmile', PROJECTS['lastmile'], g, now=T0 + timedelta(days=1, hours=1), **kw)
        assert r['counts']['queued'] == 1 and r['counts']['capped'] == 1, r
        r2 = lifecycle.run('lastmile', PROJECTS['lastmile'], g, now=T0 + timedelta(days=1, hours=3), **kw)
        assert r2['counts']['queued'] == 0 and r2['counts']['capped'] == 1, r2
        r3 = lifecycle.run('lastmile', PROJECTS['lastmile'], g, now=T0 + timedelta(days=2, hours=1), **kw)
        assert r3['counts']['queued'] == 1, 'al día siguiente sale el otro (dentro de su ventana)'
        assert [m['meta']['step'] for m in load_queue(tmp / 'q')] == ['create_company', 'first_driver']
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_yayika_never_cold():
    y = PROJECTS['yayika']
    assert icp.is_b2c(y) and not icp.prospecting_enabled(y) and not icp.send_enabled(y)
    g = {'affiliate': {'commission_pct': 30, 'recurring': True, 'apply_url': 'https://yayika.com/x'}}
    prov = {'source_url': 'https://x', 'collected_at': '2027-01-01'}
    for s in partners.segments('yayika'):
        assert s['channel'] == partners.APPLICATION
        r = partners.queue_outreach('yayika', y, s['id'], [{'email': 'a@b.mx', 'country': 'MX',
                                                            'provenance': prov}], g, queue_dir=Path(tempfile.mkdtemp()))
        assert 'B2C' in r['error']


def t_forbidden_countries():
    tmp = Path(tempfile.mkdtemp())
    try:
        cfg = dict(PROJECTS['tuialista'])
        cfg['prospecting'] = dict(cfg['prospecting'], sender={
            'address': 'Calle 1 #2, Col. Centro, 06000 CDMX, México',
            'privacy_url': 'https://tuialista.com/legal/privacidad/'})
        g = {'affiliate': {'commission_pct': 30, 'recurring': True, 'apply_url': 'https://tuialista.com/afiliados/'}}
        prov = {'source_type': 'denue_inegi', 'source_url': 'DENUE', 'collected_at': '2027-01-10'}
        pros = [{'name': n, 'email': f'info@{d}', 'website': f'https://{d}', 'country': c, 'category': 'contabilidad',
                 'provenance': prov} for n, d, c in (('A', 'a.mx', 'MX'), ('B', 'b.es', 'ES'), ('C', 'c.de', 'DE'),
                                                     ('D', 'd.it', 'IT'), ('E', 'e.jp', 'JP'))]
        r = partners.queue_outreach('tuialista', cfg, 'despachos_mx', pros, g, queue_dir=tmp, suppression_path=tmp / 'sp.json')
        assert r['en_cola'] == 1 and {s['email'] for s in r['omitidos']} == {'info@b.es', 'info@c.de', 'info@d.it', 'info@e.jp'}
        es = partners.queue_outreach('tuialista', cfg, 'gestorias_es', pros, g, queue_dir=tmp)
        assert 'opt-in' in es['error']
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_comparison_needs_source():
    lm = PROJECTS['lastmile']
    comp = comparisons.COMPETITORS['lastmile'][0]
    p = comparisons.build_page('lastmile', lm, comp, 'es', 'alt')
    from datetime import date
    assert comparisons.evaluate(p, today=date(2026, 12, 28))['decision'] == 'hold_review'
    for f in p['them']:
        f['source_url'] = ''
    assert comparisons.evaluate(p, today=date(2026, 12, 28))['decision'] == 'blocked'
    for f in comparisons.FACTS.values():
        assert f['source_url'].startswith('https://'), 'todo dato con fuente'


def t_launch_limits():
    for pid in ('tuialista', 'lastmile', 'yayika'):
        assert not launch.check_limits(pid), launch.check_limits(pid)
        assert len(launch.PRODUCT_HUNT[pid]['tagline']) <= 60


def t_lifecycle_off_by_default():
    for pid in ('tuialista', 'lastmile', 'yayika'):
        g = growth_config(pid, PROJECTS[pid])
        assert g['lifecycle']['enabled'] is False and (g.get('referral') or {}).get('enabled') is False
        assert 'skipped' in lifecycle.run_if_enabled(pid, PROJECTS[pid], g)


def t_docs_up_to_date():
    for pid in ('tuialista', 'lastmile', 'yayika'):
        files = launch.build(pid, PROJECTS[pid], growth_config(pid, PROJECTS[pid]))
        for name, md in files.items():
            f = ROOT / 'estrategia' / 'lanzamiento' / pid / name
            assert f.exists() and f.read_text(encoding='utf-8') == md, f'regenera: python scripts/growth.py docs ({f})'
        for lang in PROJECTS[pid]['languages']:
            kit = partners.partner_kit(pid, lang, PROJECTS[pid], growth_config(pid, PROJECTS[pid]))
            f = ROOT / 'estrategia' / 'socios' / pid / f'{lang}.md'
            assert f.exists() and f.read_text(encoding='utf-8') == kit['markdown'], f'regenera: {f}'


def t_no_referral_email_to_invitees():
    # el módulo de referidos no tiene función para escribir a la persona invitada
    assert not any(n for n in dir(referral) if 'invite' in n.lower() and 'email' in n.lower())


for name, fn in [('consentimiento obligatorio', t_consent_required),
                 ('lista de bajas respetada', t_suppression),
                 ('holdout determinista ~50 %', t_holdout_deterministic),
                 ('journeys salen al activarse', t_exit_on_activation),
                 ('máximo 1 correo por persona al día', t_one_per_day),
                 ('Yayika nunca en frío', t_yayika_never_cold),
                 ('países prohibidos omitidos (ES/DE/IT/JP)', t_forbidden_countries),
                 ('comparación sin fuente bloqueada', t_comparison_needs_source),
                 ('textos de lanzamiento dentro de límites', t_launch_limits),
                 ('lifecycle y referidos apagados por defecto', t_lifecycle_off_by_default),
                 ('estrategia/lanzamiento y estrategia/socios al día', t_docs_up_to_date),
                 ('referidos nunca escriben a la persona invitada', t_no_referral_email_to_invitees)]:
    check(name, fn)

print('\n' + ('TODO OK' if not failed else f'{len(failed)} pruebas fallaron'))
sys.exit(1 if failed else 0)
