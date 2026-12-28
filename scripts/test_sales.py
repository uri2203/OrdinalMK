#!/usr/bin/env python
"""Pruebas offline del módulo de ventas (engine/sales). No toca red ni envía
nada: cualquier intento de abrir un socket hace fallar la prueba."""
import os
import runpy
import shutil
import socket
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
for k in ('SUPABASE_URL', 'SUPABASE_SERVICE_ROLE_KEY', 'INSTANTLY_API_KEY',
          'ZEROBOUNCE_API_KEY', 'MILLIONVERIFIER_API_KEY', 'RESEND_API_KEY',
          'ANTHROPIC_API_KEY', 'GOOGLE_PLACES_API_KEY', 'INEGI_DENUE_TOKEN'):
    os.environ.pop(k, None)

TMP = Path(tempfile.mkdtemp(prefix='test_sales_'))
os.environ['TMPDIR'] = str(TMP)
tempfile.tempdir = str(TMP)


def _no_network(*a, **k):
    raise AssertionError('intento de conexión de red en una prueba de ventas')


socket.socket.connect = _no_network
socket.create_connection = _no_network

from config.projects import get_project_config  # noqa: E402
from engine.prospecting import sender_instantly, store, suppression  # noqa: E402
from engine.sales import common, pipeline, playbooks, replies, scoring, sequences  # noqa: E402

for fn in ('add_leads', 'push_blocklist', 'campaign_counts'):
    setattr(sender_instantly, fn, _no_network)

failed = []


def check(name, fn):
    try:
        fn()
        print(f'ok   {name}')
    except Exception as e:  # noqa: BLE001
        failed.append((name, e))
        print(f'FALLÓ {name}: {e!r}')


CFG = {pid: get_project_config(pid) for pid in ('tuialista', 'lastmile', 'yayika')}
FORBIDDEN = ['DE', 'ES', 'AT', 'IT', 'PT', 'GB', 'JP', '']


def fresh():
    d = Path(tempfile.mkdtemp(dir=TMP))
    return {'base': d / 'sales', 'store_base': d / 'prospects', 'suppression_path': d / 'sup.json'}


# 1) Yayika rechazado en cada punto de entrada de outbound
def t_yayika():
    y = CFG['yayika']
    assert y.get('prospecting', {}).get('b2c') is True, 'la config real de Yayika debe ser b2c'
    assert all(s['refused'] for s in sequences.build_all('yayika', y))
    for c in ('MX', 'US', 'BR', 'FR'):
        s = sequences.build_sequence('yayika', y, c)
        assert s['refused'] and not s['steps'], s
        try:
            sequences.campaign_payload(s)
            raise AssertionError('payload para B2C')
        except ValueError:
            pass
        assert sequences.create_campaign(s, y)['created'] is False
    lead = sequences.lead_for_sequence({'email': 'ana@empresa.mx', 'country': 'MX'}, 'yayika', y)
    assert not lead['ok']
    p = fresh()
    rec = replies.process_reply({'id': 'y1', 'from': 'ana@empresa.mx', 'body': 'Me interesa, mándeme info'},
                                'yayika', y, **p)
    assert rec.get('refused') and not any(a['type'] == 'draft' for a in rec['actions']), rec
    assert not replies.list_drafts('yayika', base=p['base'])
    # una baja igual se respeta (proteger no contacta a nadie)
    rec2 = replies.process_reply({'id': 'y2', 'from': 'b@empresa.mx', 'body': 'BAJA'}, 'yayika', y, **p)
    assert rec2.get('refused') and suppression.is_suppressed('b@empresa.mx', path=p['suppression_path'])
    assert scoring.score_prospects('yayika', y, prospects=[{'email': 'a@b.mx'}])['refused']
    assert pipeline.weekly_report('yayika', y, prospects=[], events=[], write=False)['refused']
    # PQL de SUS usuarias sí (onboarding), pero sin consentimiento no hay borrador
    evs = [scoring.normalize_event(e) for e in [
        {'user_id': 'u', 'email': 'ana@mail.com', 'event': 'trial_started', 'ts': '2027-01-10T10:00:00Z'},
        {'user_id': 'u', 'event': 'first_cycle_logged', 'ts': '2027-01-10T11:00:00Z'},
        {'user_id': 'u', 'event': 'session', 'ts': '2027-01-12T11:00:00Z'},
        {'user_id': 'u', 'event': 'session', 'ts': '2027-01-13T11:00:00Z'}]]
    sc = scoring.score_pqls('yayika', y, events=evs, today=date(2027, 1, 14))
    assert sc['pqls'][0]['tier'] == 'hot', sc
    acts = scoring.pql_actions('yayika', y, sc, base=p['base'])
    assert acts[0]['action'] == 'none' and 'consentimiento' in acts[0]['reason'], acts
    evs[0]['props']['email_opt_in'] = True
    sc = scoring.score_pqls('yayika', y, events=evs, today=date(2027, 1, 14))
    acts = scoring.pql_actions('yayika', y, sc, base=p['base'])
    assert acts[0]['action'] == 'draft', acts
    d = replies.list_drafts('yayika', base=p['base'])[0]
    assert d['kind'] == 'pql_upgrade' and d['sent'] is False and 'Tu prueba' in d['subject'], d


# 2) Países prohibidos: sin secuencia
def t_forbidden():
    for pid in ('tuialista', 'lastmile'):
        for c in FORBIDDEN:
            s = sequences.build_sequence(pid, CFG[pid], c)
            assert s['refused'] and not s['steps'], (pid, c, s)
        assert sequences.build_sequence(pid, CFG[pid], 'MX')['ok']
    assert sequences.build_sequence('lastmile', CFG['lastmile'], 'FR')['refused'], 'sin textos fr'


# 3) Reglas de los textos en todas las secuencias reales
def t_copy_rules():
    for pid in ('tuialista', 'lastmile'):
        for s in sequences.build_all(pid, CFG[pid]):
            assert s['ok'], (pid, s['country'], s.get('problems'))
            assert 4 <= len(s['steps']) <= 5
            first = s['steps'][0]
            assert first['words'] < 80, (pid, s['country'], first['words'])
            assert common.cta_count(first['sample_opener']) == 1
            assert not common.urls(first['sample_opener']), 'primer correo sin enlace'
            assert s['steps'][1]['subject'] == '', 'paso 2 como respuesta en el mismo hilo'
            unsub = {'es': 'BAJA', 'en': 'STOP', 'pt': 'SAIR', 'fr': 'STOP'}[s['language']]
            for st in s['steps']:
                assert unsub in st['body'] and '{{origen_dato}}' in st['body'], (pid, st['n'])
                assert st['words'] <= sequences.FOLLOWUP_MAX_WORDS, (pid, st['n'])
            days = [st['day'] for st in s['steps']]
            assert days == sorted(days) and days[0] == 0
            wd = [common.weekday_name(sequences.reference_start() + __import__('datetime').timedelta(d))
                  for d in days]
            assert wd[0] in ('tue', 'wed') and not set(wd) & {'sat', 'sun'}, wd
            assert sum(w in ('tue', 'wed') for w in wd) >= 3, wd
            if s['country'] == 'US':
                assert all('commercial message' in st['body'] for st in s['steps'])
            assert not s['ready_to_send'], 'send_enabled está apagado en la config'
            p = sequences.campaign_payload(s)
            assert p['stop_on_reply'] and not p['open_tracking']
            assert sequences.create_campaign(s, CFG[pid])['created'] is False


# 4) BAJA en cada idioma -> lista de bajas permanente, al momento
def t_unsubscribe_all_langs():
    p = fresh()
    cases = {'es1@a.mx': 'BAJA', 'es2@a.mx': 'Por favor denme de baja de su lista.',
             'es3@a.mx': 'No me vuelvan a escribir.', 'en1@a.com': 'Unsubscribe',
             'en2@a.com': 'Please remove me from your list.', 'pt1@a.com.br': 'SAIR',
             'pt2@a.com.br': 'Quero me descadastrar, obrigado.', 'fr1@a.fr': 'STOP',
             'fr2@a.fr': 'Merci de me désinscrire.'}
    store.add_prospects('tuialista', [{'email': e, 'country': 'MX'} for e in cases], base=p['store_base'])
    for e, body in cases.items():
        rec = replies.process_reply({'id': e, 'from': e, 'subject': 'Re: x', 'body': body},
                                    'tuialista', CFG['tuialista'], **p)
        assert rec['category'] == 'unsubscribe', (body, rec)
        assert suppression.is_suppressed(e, path=p['suppression_path']), e
    assert all(r['status'] == 'descartado' for r in store.load('tuialista', base=p['store_base']))
    # nuestro propio "responda BAJA" citado NO es una baja
    rec = replies.process_reply({'id': 'q', 'from': 'q@a.mx', 'subject': 'Re: x',
                                 'body': 'Me interesa.\n\nEl mar, 12 ene 2027, Edgar escribió:\n'
                                         '> Si no quiere recibir más correos, responda BAJA'},
                                'tuialista', CFG['tuialista'], **p)
    assert rec['category'] == 'interested' and not suppression.is_suppressed(
        'q@a.mx', path=p['suppression_path'])
    # "baja" en otro sentido no es baja
    assert replies.classify(replies.normalize({'from': 'z@a.mx', 'body': 'Estamos en temporada baja.'}))[
        'category'] == 'unknown'


# 5) Fuera de oficina -> se reprograma (no baja, no borrador)
def t_ooo():
    p = fresh()
    cases = [('es@a.mx', 'Respuesta automática', 'Estoy de vacaciones, regreso el 11 de enero.', '2027-01-12'),
             ('en@a.com', 'Automatic reply: hello', "I'm out of the office until January 18, 2027.", '2027-01-19'),
             ('pt@a.com.br', 'Resposta automática', 'Estou fora do escritório até 15/01/2027.', '2027-01-19'),
             ('fr@a.fr', 'Réponse automatique', 'Je suis absent, de retour le 13 janvier.', '2027-01-19'),
             ('nd@a.mx', 'Out of office', 'I am away with limited access.', '2027-01-12')]
    for e, subj, body, resume in cases:
        rec = replies.process_reply({'id': e, 'from': e, 'subject': subj, 'body': body,
                                     'received_at': '2027-01-05T09:00:00Z'},
                                    'tuialista', CFG['tuialista'], **p)
        assert rec['category'] == 'auto_reply', (e, rec)
        act = rec['actions'][0]
        assert act['type'] == 'reschedule' and act['resume_on'] == resume, (e, act)
        assert not suppression.is_suppressed(e, path=p['suppression_path'])
    rows = common.read_jsonl(p['base'] / 'tuialista' / 'reschedule.jsonl')
    assert len(rows) == 5 and not replies.list_drafts('tuialista', base=p['base'])


# 6) Interesado -> borrador; nada se envía
def t_interested_draft():
    p = fresh()
    for pid, e, body, must in (
            ('tuialista', 'c@desp.mx', 'Sí, me interesa. ¿Podemos agendar una llamada?',
             'https://tuialista.com/catalogo/'),
            ('lastmile', 'ops@envios.mx', 'Me interesa, ¿cuánto cuesta y cuándo inicia el piloto?',
             '14 de enero de 2027')):
        rec = replies.process_reply({'id': e, 'from': e, 'subject': 'Re: hola', 'body': body}, pid,
                                    CFG[pid], **p)
        assert rec['sent'] is False and any(a['type'] == 'draft' for a in rec['actions']), rec
        d = replies.list_drafts(pid, base=p['base'])[0]
        assert d['status'] == 'pending_approval' and d['sent'] is False and must in d['body'], d
        assert 'BAJA' in d['body'] and not d['problems'], d
        ok = replies.set_draft_status(pid, d['id'], 'approved', base=p['base'])
        assert ok['status'] == 'approved' and ok['sent'] is False
    d1 = replies.list_drafts('tuialista', base=p['base'])[0]
    assert d1['asks_for_call'] and 'por correo' in d1['body']
    d2 = replies.list_drafts('lastmile', base=p['base'])[0]
    assert 'piloto' in d2['faq_matched'] and 'precio' in d2['faq_matched'] and '999' in d2['body']


# 7) Persona equivocada -> sugerencia a revisión, nunca se contacta
def t_wrong_person_and_bounce():
    p = fresh()
    rec = replies.process_reply({'id': 'w', 'from': 'info@a.mx', 'subject': 'Re: x',
                                 'body': 'No soy la persona indicada, escríbale a laura@a.mx'},
                                'tuialista', CFG['tuialista'], **p)
    assert rec['category'] == 'wrong_person', rec
    rv = common.read_jsonl(p['base'] / 'tuialista' / 'review.jsonl')[0]
    assert rv['referred_suggestions'] == ['laura@a.mx'] and rv['never_auto_contact'] is True
    assert not store.load('tuialista', base=p['store_base']), 'no se guarda como prospecto'
    assert not replies.list_drafts('tuialista', base=p['base'])
    b = replies.process_reply({'id': 'b', 'from': 'MAILER-DAEMON@mx.google.com',
                               'subject': 'Delivery Status Notification (Failure)',
                               'body': "Address not found. Your message wasn't delivered to x@gone.mx"},
                              'tuialista', CFG['tuialista'], **p)
    assert b['category'] == 'bounce' and suppression.is_suppressed('x@gone.mx', path=p['suppression_path'])
    n = replies.process_reply({'id': 'n', 'from': 'n@a.mx', 'body': 'No, gracias. Ya tenemos sistema.'},
                              'tuialista', CFG['tuialista'], **p)
    assert n['category'] == 'not_interested' and not suppression.is_suppressed(
        'n@a.mx', path=p['suppression_path'])
    u = replies.process_reply({'id': 'u', 'from': 'u@a.mx', 'body': 'Recibido.'}, 'tuialista',
                              CFG['tuialista'], **p)
    assert u['category'] == 'unknown' and u['actions'][0]['type'] == 'review'
    out = replies.import_replies([{'id': 'b', 'from': 'x'}, {'from': 'q@a.mx', 'body': 'hola',
                                  'direction': 'out', 'project': 'tuialista'}],
                                 default_project='tuialista', configs=CFG, base=p['base'],
                                 suppression_path=p['suppression_path'])
    assert out['processed'] == 0 and out['skipped'] == 2, out


# 8) Puntajes con explicación
def t_scoring():
    cfg = CFG['tuialista']
    prov = {'source_url': 'DENUE', 'collected_at': '2027-01-01'}
    base = {'name': 'Despacho', 'email': 'contacto@desp.mx', 'website': 'https://desp.mx', 'country': 'MX',
            'category': 'contabilidad', 'verification': 'valid', 'provenance': prov}
    sp = fresh()['suppression_path']
    s = scoring.score_prospect(base, cfg, suppression_path=sp)
    assert s['tier'] in ('warm', 'cold') and s['why']
    assert sum(int(w.split()[0]) for w in s['why']) == s['score'], s
    hot = scoring.score_prospect(base, cfg, {'replies': ['interested']}, suppression_path=sp)
    assert hot['tier'] == 'hot' and any('interés' in w for w in hot['why'])
    no = scoring.score_prospect(base, cfg, {'replies': ['not_interested']}, suppression_path=sp)
    assert no['score'] < s['score'] and no['tier'] == 'cold'
    gone = scoring.score_prospect(base, cfg, {'replies': ['unsubscribe']}, suppression_path=sp)
    assert gone['tier'] == 'excluded' and gone['excluded_because']
    gm = scoring.score_prospect(dict(base, email='juan@gmail.com'), cfg, suppression_path=sp)
    assert gm['tier'] == 'excluded'
    ev = [scoring.normalize_event(e) for e in [
        {'user_id': 'k', 'email': 'k@desp.mx', 'event': 'trial_started', 'ts': '2027-01-12T10:00:00Z'},
        {'user_id': 'k', 'event': 'first_shipment_created', 'ts': '2027-01-13T10:00:00Z'},
        {'user_id': 'k', 'event': 'first_driver_added', 'ts': '2027-01-14T10:00:00Z'}]]
    pq = scoring.score_pql('lastmile', CFG['lastmile'], ev, today=date(2027, 1, 15))
    assert pq['activated'] and pq['tier'] == 'hot', pq
    assert sum(int(w.split()[0]) for w in pq['why'] if w[0] in '+-') == pq['score']
    paid = scoring.score_pql('lastmile', CFG['lastmile'], ev + [scoring.normalize_event(
        {'user_id': 'k', 'event': 'paid', 'ts': '2027-01-20T10:00:00Z'})])
    assert paid['tier'] == 'customer'


# 9) Matemáticas del pipeline
def t_pipeline_math():
    cfg = CFG['lastmile']
    prospects = [{'email': f'c{i}@m{i}.mx', 'status': 'contactado'} for i in range(200)]
    replies_ = ([{'email': f'c{i}@m{i}.mx', 'category': 'interested'} for i in range(4)]
                + [{'email': f'c{i}@m{i}.mx', 'category': 'not_interested'} for i in range(4, 10)]
                + [{'email': 'c10@m10.mx', 'category': 'bounce'}])
    ev = [scoring.normalize_event(e) for e in [
        {'user_id': 'a', 'email': 'c0@m0.mx', 'event': 'trial_started', 'ts': '2027-01-14T10:00:00Z'},
        {'user_id': 'a', 'event': 'first_shipment_created', 'ts': '2027-01-15T10:00:00Z'},
        {'user_id': 'b', 'email': 'jefe@m1.mx', 'event': 'trial_started', 'ts': '2027-01-15T10:00:00Z'},
        {'user_id': 'a', 'event': 'paid', 'ts': '2027-01-20T10:00:00Z'},
        {'user_id': 'a', 'event': 'canceled', 'ts': '2027-01-25T10:00:00Z'}]]
    p = fresh()
    r = pipeline.weekly_report('lastmile', cfg, today=date(2027, 1, 26), sales_base=p['base'],
                               prospects=prospects, replies=replies_, events=ev)
    o = r['outbound']
    assert o['reached']['contacted'] == 200 and o['reached']['replied'] == 10
    assert o['rates']['reply_rate'] == 0.05 and o['rates']['interest_rate'] == 0.4
    assert o['reached']['trial'] == 2, 'el de jefe@m1.mx se une por dominio'
    assert o['rates']['interested_to_trial'] == 0.5 and o['rates']['activation_rate'] == 0.5
    assert o['terminal'] == {'lost': 7, 'churned': 1}, o['terminal']
    assert o['rates']['bounce_rate'] == 0.005
    md = Path(r['files'][1]).read_text(encoding='utf-8')
    assert 'No son resultados nuestros' in md and 'instantly.ai' in md and 'customer.io' in md
    assert (p['base'] / 'lastmile' / 'pipeline-latest.json').exists()


# 10) outreach con prospecting.sequence.use_for_leads: primer toque de la secuencia
def t_outreach_sequence():
    from engine.prospecting import outreach
    d = Path(tempfile.mkdtemp(dir=TMP)) / 'prospects'
    cfg = {'name': 'TuIAlista', 'domain': 'tuialista.com', 'primary_language': 'es',
           'landing': CFG['tuialista']['landing'], 'products': CFG['tuialista']['products'],
           'prospecting': {'enabled': True, 'send_enabled': True, 'provider': 'instantly',
                           'countries': ['MX'], 'max_emails_per_day': 25,
                           'offer': CFG['tuialista']['prospecting']['offer'],
                           'sequence': {'use_for_leads': True},
                           'sending': {'domain': 'tuialista-equipo.com',
                                       'domain_ready_since': '2027-01-01', 'mailboxes': 2},
                           'sender': {'from_name': 'Edgar', 'company': 'TuIAlista',
                                      'address': 'Calle 1 #2, Col. Centro, 06000 CDMX, México',
                                      'privacy_url': 'https://tuialista.com/legal/privacidad/'}}}
    prov = {'source_type': 'denue_inegi', 'source_url': 'DENUE', 'collected_at': '2027-03-01'}
    store.add_prospects('tuialista', [{'name': 'Despacho A', 'email': 'contacto@a.mx',
                                  'website': 'https://a.mx', 'country': 'MX',
                                  'category': 'contabilidad', 'provenance': prov}], base=d)
    store.update_status('tuialista', 'contacto@a.mx', 'aprobado', base=d)
    out = outreach.send_to_approved('tuialista', cfg, base=d, dry_run=True, today=date(2027, 3, 2))
    pers = out['muestra'][0]['personalization']
    assert out['listos'] == 1 and 'complemento de pago' in pers and common.word_count(pers) < 80, out
    # sin el interruptor sigue igual que antes (oferta de config)
    cfg['prospecting'].pop('sequence')
    out2 = outreach.send_to_approved('tuialista', cfg, base=d, dry_run=True, today=date(2027, 3, 2))
    assert 'herramienta gratuita' in out2['muestra'][0]['personalization']
    # con el interruptor y sin dry-run: un jueves no mete leads nuevos (y nada sale sin cuenta)
    cfg['prospecting']['sequence'] = {'use_for_leads': True}
    blocked = outreach.send_to_approved('tuialista', cfg, base=d, dry_run=False, today=date(2027, 3, 4))
    assert blocked.get('error') == 'envío bloqueado', blocked


# 11) CLI (solo lo que no escribe en reports/)
def t_cli():
    import io
    import contextlib
    cli = runpy.run_path(str(ROOT / 'scripts' / 'sales.py'), run_name='sales_cli')
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert cli['main'](['sequences', 'tuialista', 'MX']) == 0
        assert cli['main'](['sequences', 'yayika']) == 0
        assert cli['main'](['x']) == 1
    out = buf.getvalue()
    assert 'instantly_campaign_payload' in out and 'B2C' in out


MODULES = ['common', 'playbooks', 'sequences', 'replies', 'scoring', 'pipeline']
try:
    for m in MODULES:
        check(f'autoprueba {m}', lambda m=m: runpy.run_path(
            str(ROOT / 'engine' / 'sales' / f'{m}.py'), run_name='__main__'))
    for name, fn in [('Yayika rechazado en todo outbound', t_yayika),
                     ('países prohibidos sin secuencia', t_forbidden),
                     ('reglas de los textos', t_copy_rules),
                     ('BAJA en es/en/pt/fr suprime', t_unsubscribe_all_langs),
                     ('fuera de oficina reprograma', t_ooo),
                     ('interesado = borrador, sin envío', t_interested_draft),
                     ('persona equivocada / rebote / no interesa', t_wrong_person_and_bounce),
                     ('puntajes con explicación', t_scoring),
                     ('matemáticas del pipeline', t_pipeline_math),
                     ('outreach usa el primer toque de la secuencia (opt-in)', t_outreach_sequence),
                     ('CLI', t_cli)]:
        check(name, fn)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print('\n' + ('TODO OK' if not failed else f'{len(failed)} pruebas fallaron'))
sys.exit(1 if failed else 0)
