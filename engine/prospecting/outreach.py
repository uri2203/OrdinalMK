"""
OrdinalMK — Prospección: outreach B2B blindado.

Cómo se envía hoy (nada de esto corre solo; el dueño lo prende):

  aprobado ──► chequeo previo de la cuenta (preflight) ──► por cada lead:
       lista de bajas ─► reglas del país ─► verificación del correo ─►
       texto honesto en su idioma ─► se mete a la campaña de Instantly
       (Instantly envía desde buzones en un dominio aparte, con warmup, baja
       de un clic, rotación y freno por respuestas)

El chequeo previo se niega a enviar si falta CUALQUIERA de estas cosas:
  - prospecting.send_enabled: true (interruptor del dueño)
  - provider: instantly (Resend está prohibido para esto: su política lo veta)
  - INSTANTLY_API_KEY y una campaña por país (INSTANTLY_CAMPAIGN_MX, ...)
  - lista de bajas en Supabase (no en archivos que se borran)
  - verificador de correos (ZeroBounce o MillionVerifier)
  - dominio de envío distinto del dominio de la marca
  - domicilio postal completo y aviso de privacidad del remitente
  - warmup cumplido (warmup.py) y proyecto sin pausa del freno (guard.py)

Con dry_run=True hace todo menos llamar a Instantly y al verificador, y
devuelve el plan: a quién se le escribiría y por qué a los demás no.
"""

import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from engine.prospecting import icp as icp_mod
from engine.prospecting import store, suppression, compliance, verify, warmup, guard
from engine.prospecting import messages, sender_instantly as inst
from engine.prospecting import supa

FORBIDDEN_PROVIDERS = {'resend': 'la política de uso de Resend prohíbe el correo frío',
                       'google_workspace': 'la política de Google Workspace prohíbe correo '
                                           'comercial masivo no solicitado',
                       'gmail': 'la política de Google prohíbe correo comercial masivo no solicitado'}


def _brand_domain(config: dict) -> str:
    return (config.get('domain') or '').replace('https://', '').replace('http://', '').strip('/').lower()


def preflight(config: dict, dry_run: bool = False, today: date = None) -> dict:
    """Revisa que la cuenta esté blindada. {'ok', 'problems', 'cap'}"""
    icp = icp_mod.get_icp(config)
    sender = icp['sender']
    problems = []
    if icp.get('b2c'):
        problems.append('proyecto B2C (prospecting.b2c: true): no se escribe en frío a '
                        'particulares; solo alianzas, a mano')
    elif not icp['send_enabled']:
        problems.append('envío apagado (prospecting.send_enabled: false)')
    prov = icp['provider']
    if prov in FORBIDDEN_PROVIDERS:
        problems.append(f'proveedor {prov} no permitido: {FORBIDDEN_PROVIDERS[prov]}')
    elif prov != 'instantly':
        problems.append("falta prospecting.provider: instantly")
    sdom = (icp['sending'].get('domain') or '').lower()
    brand = _brand_domain(config)
    if not sdom:
        problems.append('falta prospecting.sending.domain (dominio de envío aparte)')
    elif brand and (sdom == brand or sdom.endswith('.' + brand)):
        problems.append(f'el dominio de envío no puede ser {brand} ni un subdominio suyo')
    if len((sender.get('address') or '').split(',')) < 3:
        problems.append('falta domicilio postal completo (prospecting.sender.address)')
    if not sender.get('privacy_url'):
        problems.append('falta aviso de privacidad (prospecting.sender.privacy_url)')
    wanted = [c for c in icp['countries'] if c in compliance.contactable_countries()]
    blocked = [c for c in icp['countries'] if c not in compliance.contactable_countries()]
    if blocked:
        problems.append(f'países que no se pueden contactar en frío: {", ".join(blocked)} '
                        f'(quítalos de prospecting.countries)')
    if not wanted:
        problems.append('ningún país contactable en prospecting.countries')
    if not dry_run:
        if not inst.available():
            problems.append('falta INSTANTLY_API_KEY')
        missing = [c for c in wanted if not inst.campaign_for(c)]
        if missing:
            problems.append('falta campaña de Instantly para: ' +
                            ', '.join(f'INSTANTLY_CAMPAIGN_{c}' for c in missing))
        if not supa.available():
            problems.append('la lista de bajas no está en Supabase '
                            '(SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY)')
        if not verify.provider():
            problems.append('falta verificador (ZEROBOUNCE_API_KEY o MILLIONVERIFIER_API_KEY)')
    cap = warmup.daily_cap(icp['sending'], today=today, hard_cap=icp['max_emails_per_day'])
    if cap['cap'] == 0:
        problems.append(f"warmup: {cap['reason']}")
    return {'ok': not problems, 'problems': problems, 'cap': cap['cap'],
            'countries': wanted}


def _first_touch(project_id: str, config: dict, p: dict, icp: dict) -> dict:
    """Primer toque de la secuencia de ventas (engine/sales), con sus reglas
    (< 80 palabras, 1 CTA). Mismo formato que messages.render."""
    from engine.sales import common as _c, sequences as _seq
    lang = messages.language_for(p.get('country'))
    try:
        offer = _seq.sequence_offer(project_id, config, lang,
                                    _c.product_facts(project_id, config, lang))
    except _c.MissingFact as e:
        return {'ok': False, 'reasons': [f'secuencia: falta el dato {e}']}
    if not offer:
        return {'ok': False, 'reasons': [f'secuencia: {project_id} no tiene textos en '
                                         f'"{lang or "?"}" (engine/sales/playbooks.py)']}
    msg = messages.render(p, offer)
    if msg.get('ok'):
        bad = _c.lint(msg['opener'], _seq.FIRST_EMAIL_MAX_WORDS)
        if bad:
            return {'ok': False, 'reasons': [f'secuencia: {b}' for b in bad]}
    return msg


def send_to_approved(project_id: str, config: dict, base: Path = None,
                     dry_run: bool = None, today: date = None, **_ignored) -> dict:
    """Mete a Instantly los prospectos APROBADOS que pasan todos los filtros."""
    if dry_run is None:
        dry_run = os.getenv('ORDINALMK_DRY_RUN') == '1'
    kwargs = {'base': base} if base else {}
    icp = icp_mod.get_icp(config)
    pf = preflight(config, dry_run=dry_run, today=today)
    if not pf['ok'] and not dry_run:
        return {'project': project_id, 'error': 'envío bloqueado', 'problems': pf['problems']}

    st = guard.get_state(project_id)
    if st.get('paused'):
        return {'project': project_id, 'error': f"prospección en pausa: {st.get('reason')}"}

    # ── ventas (engine/sales): con prospecting.sequence.use_for_leads: true el
    # primer toque sale de la secuencia y los leads nuevos solo entran mar/mié.
    use_seq = bool(((config.get('prospecting') or {}).get('sequence') or {}).get('use_for_leads'))
    if use_seq and not dry_run:
        from engine.sales import sequences as _seq
        if not _seq.should_start_new_leads_today(config, today):
            return {'project': project_id, 'skipped': 'la secuencia arranca leads nuevos solo '
                                                      'en días preferidos (mar/mié)'}
    # ── fin ventas

    approved = store.by_status(project_id, 'aprobado', **kwargs)
    cap = pf['cap'] if pf['cap'] else (5 if dry_run else 0)
    plan, skipped, by_campaign = [], [], {}
    for p in approved:
        if len(plan) >= cap:
            break
        email = (p.get('email') or '').strip().lower()
        why = []
        if suppression.is_suppressed(email):
            why.append('está en la lista de bajas')
        c = compliance.check(p, icp['sender'])
        if c['country'] and c['country'] not in pf['countries']:
            why.append(f"{c['country']} no está en prospecting.countries")
        why += c['reasons']
        msg = _first_touch(project_id, config, p, icp) if use_seq else messages.render(p, icp['offer'])
        why += msg.get('reasons', [])
        if not why and not dry_run:
            v = verify.verify(email)
            decision = verify.decide(v['status'], icp['allow_catch_all']) \
                if v['decision'] not in ('unverified',) else 'unverified'
            if decision == 'never':
                suppression.add(email, 'rebote', source=f"verificador:{v['status']}")
                why.append(f"correo inválido ({v['status']})")
            elif decision != 'send':
                why.append(f"correo sin verificar ({v['status']})")
        if why:
            skipped.append({'email': email, 'reasons': why})
            if any('bajas' in w or 'no se contacta' in w or 'Prohib' in w or 'prohib' in w
                   for w in why):
                store.update_status(project_id, p.get('key') or email, 'descartado', **kwargs)
            continue
        plan.append(p)
        by_campaign.setdefault(c['country'], []).append(inst.lead_payload(p, msg))

    result = {'project': project_id, 'aprobados': len(approved), 'tope_dia': cap,
              'listos': len(plan), 'omitidos': skipped, 'dry_run': dry_run,
              'problemas_cuenta': pf['problems']}
    if dry_run:
        result['muestra'] = [l for ls in by_campaign.values() for l in ls][:3]
        return result

    sent = 0
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d')
    for country, leads in by_campaign.items():
        res = inst.add_leads(inst.campaign_for(country), leads,
                             idempotency_key=f'{project_id}-{country}-{stamp}-{len(leads)}')
        sent += len(leads)
        result.setdefault('instantly', {})[country] = res
    for p in plan:
        store.update_status(project_id, p.get('key') or p['email'], 'contactado', **kwargs)
    result['enviados_a_instantly'] = sent
    return result


def check_health(project_id: str, config: dict) -> dict:
    """Trae bajas/rebotes de Instantly a Supabase y pausa si se pasan umbrales."""
    icp = icp_mod.get_icp(config)
    synced = suppression.sync_from_instantly()
    worst = None
    for c in icp['countries']:
        cid = inst.campaign_for(c)
        if not cid:
            continue
        ev = guard.evaluate(inst.campaign_counts(cid), icp['guard'])
        if ev['pause']:
            worst = f'{c}: {ev["reason"]}'
            break
    if worst:
        guard.set_paused(project_id, True, worst)
    return {'synced': synced, 'paused': bool(worst), 'reason': worst or 'ok'}


if __name__ == "__main__":
    import tempfile, shutil
    for k in ('SUPABASE_URL', 'INSTANTLY_API_KEY', 'ZEROBOUNCE_API_KEY', 'MILLIONVERIFIER_API_KEY'):
        os.environ.pop(k, None)
    tmp = Path(tempfile.mkdtemp(prefix='outreach_'))
    try:
        cfg = {'name': 'TuIAlista', 'domain': 'tuialista.com', 'primary_language': 'es',
               'prospecting': {
                   'enabled': True, 'send_enabled': False, 'provider': 'resend',
                   'countries': ['MX', 'DE'], 'max_emails_per_day': 25,
                   'sending': {'domain': 'mail.tuialista.com'},
                   'sender': {'from_name': 'Edgar', 'company': 'TuIAlista', 'address': 'México'},
                   'offer': {'es': {'hook': 'revisar los XML del mes',
                                    'pitch': 'TuIAlista revisa en su computadora los XML del mes.'}}}}
        pf = preflight(cfg)
        txt = ' | '.join(pf['problems'])
        for must in ('send_enabled', 'resend', 'subdominio', 'domicilio', 'privacidad',
                     'DE', 'INSTANTLY_API_KEY', 'Supabase', 'verificador', 'warmup'):
            assert must in txt, (must, txt)
        print('preflight bloquea:', len(pf['problems']), 'problemas')

        good = dict(cfg)
        good['prospecting'] = dict(cfg['prospecting'], send_enabled=True, provider='instantly',
                                   countries=['MX'],
                                   sending={'domain': 'tuialista-equipo.com',
                                            'domain_ready_since': '2027-01-01', 'mailboxes': 2},
                                   sender={'from_name': 'Edgar', 'company': 'TuIAlista',
                                           'address': 'Calle 1 #2, Col. Centro, 06000 CDMX, México',
                                           'privacy_url': 'https://tuialista.com/legal/privacidad/'})
        pf2 = preflight(good, dry_run=True, today=date(2027, 3, 1))
        assert pf2['ok'], pf2

        base = tmp / 'prospects'
        prov = {'source_type': 'denue_inegi', 'source_url': 'DENUE', 'collected_at': '2027-03-01'}
        store.add_prospects('demo', [
            {'name': 'Despacho A', 'email': 'contacto@a.mx', 'website': 'https://a.mx',
             'country': 'MX', 'category': 'contabilidad', 'provenance': prov},
            {'name': 'Kanzlei B', 'email': 'info@b.de', 'website': 'https://b.de',
             'country': 'DE', 'category': 'Steuerberater', 'provenance': prov},
            {'name': 'Juan', 'email': 'juan@gmail.com', 'website': 'https://c.mx',
             'country': 'MX', 'category': 'contabilidad', 'provenance': prov},
        ], base=base)
        for k in ('contacto@a.mx', 'info@b.de', 'juan@gmail.com'):
            store.update_status('demo', k, 'aprobado', base=base)
        out = send_to_approved('demo', good, base=base, dry_run=True, today=date(2027, 3, 1))
        assert out['listos'] == 1, out
        assert {s['email'] for s in out['omitidos']} == {'info@b.de', 'juan@gmail.com'}
        assert out['muestra'][0]['email'] == 'contacto@a.mx'
        print('dry-run: 1 listo, 2 omitidos con razón')
        blocked = send_to_approved('demo', cfg, base=base, dry_run=False)
        assert blocked.get('error') == 'envío bloqueado'
        # candado B2C: aunque la cuenta esté completa y send_enabled en true, no sale
        b2c = dict(good)
        b2c['prospecting'] = dict(good['prospecting'], b2c=True)
        pf3 = preflight(b2c, dry_run=True, today=date(2027, 3, 1))
        assert not pf3['ok'] and 'B2C' in ' '.join(pf3['problems']), pf3
        print('OK: preflight blindado + filtros por lead + nada sale sin cuenta completa')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
