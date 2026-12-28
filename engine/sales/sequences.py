"""
OrdinalMK — Ventas: secuencias de outbound de 4–5 toques por proyecto × país ×
idioma, listas para Instantly. ARMA el payload; no envía ni crea nada.

Por qué así (Instantly 2026 Cold Email Benchmark, datos de la plataforma 2025,
https://instantly.ai/cold-email-benchmark-report-2026):
  - respuesta promedio 3.43%, cuartil superior 5.5%+, élite 10.7%+;
  - 58% de las respuestas llega al primer correo y 42% a los seguimientos: sin
    seguimientos se pierde casi la mitad;
  - secuencia óptima de 4 a 7 toques; martes y miércoles son los mejores días,
    el miércoles el más alto;
  - los mejores escriben primeros correos de menos de 80 palabras;
  - un paso 2 escrito como respuesta gana ~30% a un recordatorio formal;
  - rebote por debajo de 2%: verificar antes de enviar (verify.py ya lo hace).

Pasos: día 0, 2–3, 6–7, 13–14 y 20–21 (el 5.º, de despedida, es opcional). El
calendario elige martes o miércoles cuando caen dentro de la ventana del paso y
nunca fines de semana; los prospectos nuevos arrancan martes o miércoles
(should_start_new_leads_today). Cada correo lleva el pie legal del país
(common.footer, con compliance.COUNTRY_RULES + icp.sender).

Candados:
  - Proyecto B2C (Yayika): rechazado.
  - País bloqueado en compliance (DE, ES, AT, IT, PT, GB o no listado): no hay
    secuencia.
  - País sin textos en su idioma en el playbook: no hay secuencia (no se inventa).
  - create_campaign() solo llama a la API de Instantly si TODO esto se cumple:
    prospecting.send_enabled: true, prospecting.sequence.instantly_create_enabled:
    true, INSTANTLY_API_KEY, y preflight completo (no dry-run). Por defecto: no.

Configuración opcional (projects.yaml → prospecting.sequence; nada es obligatorio):
    sequence:
      include_breakup: true          # 5.º paso de despedida
      markets: {MX: es}              # limita/añade países del playbook
      facts: {pilot_start: "2027-01-14"}
      steps: {es: [...]}             # reemplaza los textos de un idioma
      preferred_weekdays: [tue, wed]
      allowed_weekdays: [mon, tue, wed, thu, fri]
      window: {from: "09:00", to: "13:00"}
      unsubscribe: {en: "..."}       # texto de baja por idioma
      unsubscribe_link_var: ""       # variable de enlace de baja de Instantly, si se usa
      instantly_create_enabled: false
"""

import os
import sys
from datetime import date, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from engine.prospecting import compliance, icp as icp_mod, messages, suppression, warmup  # noqa: E402
from engine.prospecting import sender_instantly as inst  # noqa: E402
from engine.sales import common, playbooks  # noqa: E402

FIRST_EMAIL_MAX_WORDS = 79          # "menos de 80"
FOLLOWUP_MAX_WORDS = 100
DEFAULT_PREFERRED = ['tue', 'wed']
DEFAULT_ALLOWED = ['mon', 'tue', 'wed', 'thu', 'fri']
DEFAULT_WINDOW = {'from': '09:00', 'to': '13:00'}
COUNTRY_TZ = {'MX': 'America/Mexico_City', 'US': 'America/Chicago', 'CA': 'America/Toronto',
              'BR': 'America/Sao_Paulo', 'FR': 'Europe/Paris'}
# Instantly: cada paso dice cuántos días esperar ANTES DEL SIGUIENTE ("Send next
# message in N days" en su editor). Verificar contra la doc de la API v2 antes de
# encender create_campaign.
INSTANTLY_DELAY_IS_BEFORE_NEXT = True
INSTANTLY_DAY_KEYS = {'sun': '0', 'mon': '1', 'tue': '2', 'wed': '3', 'thu': '4',
                      'fri': '5', 'sat': '6'}
SAMPLE_PROSPECT = {'name': 'Empresa Ejemplo', 'provenance': {'source_type': 'web'}}


# ── calendario ────────────────────────────────────────────────────────────
def plan_days(windows: list, start: date, preferred: list = None, allowed: list = None) -> list:
    """Día (desde el primer correo) de cada paso: dentro de su ventana prefiere
    martes/miércoles; si no hay, el primer día permitido; si la ventana no
    tiene día permitido, el siguiente día permitido. Siempre creciente."""
    preferred = preferred or DEFAULT_PREFERRED
    allowed = allowed or DEFAULT_ALLOWED
    out, prev = [], -1
    for lo, hi in windows:
        cands = [d for d in range(max(lo, prev + 1), max(hi, prev + 1) + 1)]
        pick = next((d for d in cands if common.weekday_name(start + timedelta(d)) in preferred),
                    None)
        if pick is None:
            pick = next((d for d in cands if common.weekday_name(start + timedelta(d)) in allowed),
                        None)
        if pick is None:
            d = max(hi, prev) + 1
            while common.weekday_name(start + timedelta(d)) not in allowed:
                d += 1
            pick = d
        out.append(pick)
        prev = pick
    return out


def reference_start(preferred: list = None) -> date:
    """Un martes (o el primer día preferido) fijo para que el spec sea estable."""
    return common.next_weekday(date(2027, 1, 4), preferred or DEFAULT_PREFERRED)


def should_start_new_leads_today(config: dict, today: date = None) -> bool:
    """Los prospectos nuevos entran a la campaña solo en días preferidos (mar/mié)
    para que el primer correo, el que trae el 58% de las respuestas, caiga ahí."""
    seq = common.sequence_cfg(config)
    today = today or date.today()
    return common.weekday_name(today) in (seq.get('preferred_weekdays') or DEFAULT_PREFERRED)


def calendar_for(spec: dict, start: date) -> list:
    """Fechas concretas de cada paso para un lead que arranca en `start` (o el
    siguiente día preferido)."""
    sch = spec['schedule']
    first = common.next_weekday(start, sch['preferred_weekdays'])
    days = plan_days([tuple(s['window']) for s in spec['steps']], first,
                     sch['preferred_weekdays'], sch['allowed_weekdays'])
    return [{'step': s['n'], 'date': (first + timedelta(d)).isoformat(),
             'weekday': common.weekday_name(first + timedelta(d))}
            for s, d in zip(spec['steps'], days)]


# ── armado ────────────────────────────────────────────────────────────────
def markets(project_id: str, config: dict) -> dict:
    pb = playbooks.get(project_id)
    m = {k.upper(): v for k, v in (pb.get('markets') or {}).items()}
    over = common.sequence_cfg(config).get('markets')
    if over:
        m = {k.upper(): v for k, v in over.items()}
    return m


def _steps_for(project_id: str, config: dict, lang: str) -> list:
    over = (common.sequence_cfg(config).get('steps') or {}).get(lang)
    if over:
        return list(over)
    return list(((playbooks.get(project_id).get('steps') or {}).get(lang)) or [])


def sequence_offer(project_id: str, config: dict, lang: str, facts: dict) -> dict:
    """Oferta del paso 1 en el formato de messages.render (hook + pitch)."""
    steps = _steps_for(project_id, config, lang)
    if not steps:
        return {}
    s1 = steps[0]
    o = {'hook': common.fill(s1['hook'], facts), 'pitch': common.fill(s1['pitch'], facts)}
    if s1.get('cta_url'):
        o['cta_url'] = common.fill(s1['cta_url'], facts)
    return {lang: o}


def _refused(project_id, country, reason, lang=''):
    return {'project': project_id, 'country': country, 'language': lang, 'ok': False,
            'refused': True, 'reason': reason, 'steps': []}


def build_sequence(project_id: str, config: dict, country: str, today: date = None) -> dict:
    """Spec de la secuencia para un país. ok=False con razones si no se puede."""
    country = (country or '').upper()
    ref = common.b2c_refusal(project_id, config, 'secuencias de correo en frío')
    if ref:
        return dict(_refused(project_id, country, ref['reason']))
    rule = compliance.rule_for(country)
    if rule['mode'] == 'blocked':
        return _refused(project_id, country, f'{country}: correo en frío prohibido o no revisado '
                                             f'({rule["note"]})')
    lang = messages.language_for(country)
    mk = markets(project_id, config)
    if country not in mk:
        return _refused(project_id, country, f'{project_id} no tiene mercado {country} en su '
                                             'playbook (no se inventa qué venderle)', lang)
    steps_src = _steps_for(project_id, config, lang)
    if not lang or not steps_src:
        return _refused(project_id, country, f'sin textos en "{lang or "?"}" para {project_id}',
                        lang)

    seq = common.sequence_cfg(config)
    icp = icp_mod.get_icp(config)
    facts = common.product_facts(project_id, config, lang)
    ft = common.footer(config, country, lang)
    problems = []
    include_breakup = seq.get('include_breakup', True)
    preferred = [d.lower() for d in (seq.get('preferred_weekdays') or DEFAULT_PREFERRED)]
    allowed = [d.lower() for d in (seq.get('allowed_weekdays') or DEFAULT_ALLOWED)]
    allowed = [d for d in allowed if d not in ('sat', 'sun')] or DEFAULT_ALLOWED

    # Paso 1: se arma con messages.render (dice de dónde salió el dato, solo https,
    # bloquea promesas falsas) y además debe tener < 80 palabras y 1 CTA.
    try:
        offer = sequence_offer(project_id, config, lang, facts)
    except common.MissingFact as e:
        return dict(_refused(project_id, country, f'paso 1: falta el dato {e}', lang))
    sample = messages.render(dict(SAMPLE_PROSPECT, country=country), offer)
    if not sample['ok']:
        problems += [f'paso 1: {r}' for r in sample['reasons']]
    else:
        problems += [f'paso 1: {p}' for p in
                     common.lint(sample['opener'], FIRST_EMAIL_MAX_WORDS)]
    built = [{'n': 1, 'angle': steps_src[0].get('angle', ''), 'subject': '{{asunto}}',
              'body': '{{personalization}}\n\n' + ft['text'],
              'sample_opener': sample.get('opener', ''),
              'sample_subject': sample.get('subject', ''),
              'words': common.word_count(sample.get('opener', '')), 'optional': False}]
    for i, s in enumerate(steps_src[1:], start=2):
        if s.get('optional') and not include_breakup:
            continue
        try:
            body = common.fill(s['body'], facts)
        except common.MissingFact as e:
            if s.get('optional'):
                continue
            problems.append(f'paso {i}: falta el dato {e}')
            continue
        issues = common.lint(body, FOLLOWUP_MAX_WORDS)
        problems += [f'paso {i}: {p}' for p in issues]
        built.append({'n': len(built) + 1, 'angle': s.get('angle', ''),
                      'subject': common.fill(s.get('subject', ''), facts),  # '' = mismo hilo
                      'body': body + '\n\n' + ft['text'], 'words': common.word_count(body),
                      'optional': bool(s.get('optional'))})
    if len(built) < 4:
        problems.append(f'solo {len(built)} pasos válidos (mínimo 4)')

    windows = playbooks.STEP_WINDOWS[:len(built)]
    days = plan_days(windows, reference_start(preferred), preferred, allowed)
    for st, w, d, nxt in zip(built, windows, days, days[1:] + [None]):
        st['window'] = list(w)
        st['day'] = d
        st['wait_days_before_next'] = (nxt - d) if nxt is not None else 0

    from engine.prospecting import outreach
    pf = outreach.preflight(config, dry_run=True, today=today)
    cap = warmup.daily_cap(icp['sending'], today=today, hard_cap=icp['max_emails_per_day'])
    cfg_offer = messages.render(dict(SAMPLE_PROSPECT, country=country), icp['offer'])
    offer_check = None
    if cfg_offer.get('ok'):
        offer_check = {'words': common.word_count(cfg_offer['opener']),
                       'ctas': common.cta_count(cfg_offer['opener']),
                       'note': 'prospecting.offer sigue usándose en el envío de un solo toque '
                               '(outreach.py); la secuencia usa su propio paso 1.'}
        offer_check['meets_sequence_rules'] = (offer_check['words'] <= FIRST_EMAIL_MAX_WORDS
                                               and offer_check['ctas'] <= 1)
    ok = not problems
    return {
        'project': project_id, 'country': country, 'language': lang, 'ok': ok,
        'refused': False, 'problems': problems,
        'footer_problems': ft['problems'],
        'account_problems': pf['problems'],
        'verify_before_send': playbooks.verify_notes(project_id, country, lang),
        'in_project_countries': country in icp['countries'],
        'send_enabled': icp['send_enabled'],
        'ready_to_send': ok and not ft['problems'] and pf['ok'] and icp['send_enabled']
                         and country in icp['countries'],
        'daily_limit': cap['cap'],
        'schedule': {'preferred_weekdays': preferred, 'allowed_weekdays': allowed,
                     'start_weekdays': preferred,
                     'timezone': seq.get('timezone') or COUNTRY_TZ.get(country, 'America/Mexico_City'),
                     'window': dict(DEFAULT_WINDOW, **(seq.get('window') or {}))},
        'steps': built,
        'lead_variables': ['asunto', 'personalization', 'pais', 'giro', 'origen_dato',
                           'ordinalmk_key'],
        'config_offer_check': offer_check,
        'research': 'Instantly 2026 Cold Email Benchmark — '
                    'https://instantly.ai/cold-email-benchmark-report-2026',
    }


def build_all(project_id: str, config: dict, countries: list = None, today: date = None) -> list:
    ref = common.b2c_refusal(project_id, config, 'secuencias de correo en frío')
    if ref:
        return [dict(_refused(project_id, '', ref['reason']))]
    cs = [c.upper() for c in (countries or markets(project_id, config).keys())]
    return [build_sequence(project_id, config, c, today=today) for c in cs]


def write_specs(project_id: str, specs: list, base: Path = None) -> list:
    out = []
    d = common.project_dir(project_id, base) / 'sequences'
    for s in specs:
        if s.get('refused') or not s.get('country'):
            continue
        p = d / f"{s['country']}-{s['language']}.json"
        common.write_json(p, {'spec': s, 'instantly_campaign': campaign_payload(s)
                              if s.get('ok') else None})
        out.append(str(p))
    return out


# ── Instantly ─────────────────────────────────────────────────────────────
def campaign_payload(spec: dict, name: str = None) -> dict:
    """Cuerpo para POST /api/v2/campaigns (función pura; no llama a nada)."""
    if not spec.get('ok') or spec.get('refused'):
        raise ValueError('la secuencia no está lista: ' + '; '.join(spec.get('problems') or
                                                                     [spec.get('reason', '')]))
    sch = spec['schedule']
    days = {INSTANTLY_DAY_KEYS[d]: (d in sch['allowed_weekdays']) for d in INSTANTLY_DAY_KEYS}
    steps = []
    for st in spec['steps']:
        delay = st['wait_days_before_next'] if INSTANTLY_DELAY_IS_BEFORE_NEXT else st['day']
        steps.append({'type': 'email', 'delay': delay,
                      'variants': [{'subject': st['subject'], 'body': st['body']}]})
    return {
        'name': name or f"OrdinalMK · {spec['project']} · {spec['country']} · {spec['language']}",
        'campaign_schedule': {'schedules': [{
            'name': 'mar-mié preferidos',
            'timing': {'from': sch['window']['from'], 'to': sch['window']['to']},
            'days': days, 'timezone': sch['timezone']}]},
        'sequences': [{'steps': steps}],
        'daily_limit': int(spec.get('daily_limit') or 0),
        'stop_on_reply': True,           # quien responde sale de la secuencia
        'stop_on_auto_reply': True,      # fuera de oficina: replies.py reprograma
        'open_tracking': False,          # sin píxel: mejor entrega y métricas honestas
        'link_tracking': False,
        'text_only': True,
    }


def create_campaign(spec: dict, config: dict, api_key: str = None) -> dict:
    """Crea la campaña en Instantly SOLO si todos los candados lo permiten.
    Hoy, por defecto, devuelve {'created': False, 'blocked_by': [...]} sin red."""
    blocked = []
    if icp_mod.is_b2c(config):
        blocked.append('proyecto B2C')
    if not icp_mod.send_enabled(config):
        blocked.append('prospecting.send_enabled: false')
    if not common.sequence_cfg(config).get('instantly_create_enabled'):
        blocked.append('prospecting.sequence.instantly_create_enabled: false')
    if not inst.available(api_key):
        blocked.append('falta INSTANTLY_API_KEY')
    if not spec.get('ok'):
        blocked.append('secuencia con problemas')
    if spec.get('footer_problems'):
        blocked.append('pie legal incompleto')
    if blocked:
        return {'created': False, 'blocked_by': blocked}
    from engine.prospecting import outreach
    pf = outreach.preflight(config, dry_run=False)
    if not pf['ok']:
        return {'created': False, 'blocked_by': pf['problems']}
    import requests
    r = requests.post(f'{inst.API}/campaigns', headers=inst._h(api_key), timeout=60,
                      json=campaign_payload(spec))
    r.raise_for_status()
    return {'created': True, 'campaign': r.json()}


def lead_for_sequence(prospect: dict, project_id: str, config: dict,
                      suppression_path: Path = None) -> dict:
    """Lead listo para la campaña de la secuencia (variables por lead). Reusa
    las bajas, las reglas del país, messages.render y sender_instantly."""
    ref = common.b2c_refusal(project_id, config)
    if ref:
        return {'ok': False, 'reasons': [ref['reason']]}
    icp = icp_mod.get_icp(config)
    email = (prospect.get('email') or '').strip().lower()
    reasons = []
    kw = {'path': suppression_path} if suppression_path else {}
    if suppression.is_suppressed(email, **kw):
        reasons.append('está en la lista de bajas')
    c = compliance.check(prospect, icp['sender'])
    reasons += c['reasons']
    lang = messages.language_for(prospect.get('country'))
    try:
        facts = common.product_facts(project_id, config, lang)
        offer = sequence_offer(project_id, config, lang, facts)
    except common.MissingFact as e:
        offer = {}
        reasons.append(f'falta el dato {e}')
    msg = messages.render(prospect, offer)
    reasons += msg.get('reasons', [])
    if msg.get('ok'):
        reasons += common.lint(msg['opener'], FIRST_EMAIL_MAX_WORDS)
    if reasons:
        return {'ok': False, 'reasons': reasons}
    return {'ok': True, 'lead': inst.lead_payload(prospect, msg), 'reasons': []}


if __name__ == "__main__":
    import tempfile
    for k in ('INSTANTLY_API_KEY', 'SUPABASE_URL'):
        os.environ.pop(k, None)
    cfg = {'name': 'TuIAlista', 'domain': 'tuialista.com',
           'landing': {'es': {'cta_link': 'https://tuialista.com/catalogo/'}},
           'products': [{'name': 'A', 'price': 19, 'currency': 'USD', 'trial_days': 7},
                        {'name': 'B', 'price': 99, 'currency': 'USD', 'trial_days': 7}],
           'prospecting': {'countries': ['MX'], 'send_enabled': False,
                           'sender': {'from_name': 'Edgar', 'company': 'TuIAlista',
                                      'address': 'Calle 1 #2, Col. Centro, 06000 CDMX, México',
                                      'privacy_url': 'https://tuialista.com/legal/privacidad/'}}}
    s = build_sequence('tuialista', cfg, 'MX')
    assert s['ok'], s['problems']
    assert 4 <= len(s['steps']) <= 5 and s['steps'][0]['words'] < 80
    assert all('BAJA' in st['body'] and 'privacidad' in st['body'] for st in s['steps'])
    assert s['steps'][1]['subject'] == '', 'paso 2 en el mismo hilo'
    assert [st['day'] for st in s['steps']] == [0, 2, 7, 14, 21]
    assert all(common.weekday_name(reference_start() + timedelta(st['day'])) not in ('sat', 'sun')
               for st in s['steps'])
    assert not s['ready_to_send'], 'send_enabled apagado'
    assert build_sequence('tuialista', cfg, 'DE')['refused']
    assert build_sequence('tuialista', cfg, 'ES')['refused']
    y = build_sequence('yayika', {'prospecting': {'b2c': True}}, 'MX')
    assert y['refused'] and 'B2C' in y['reason']
    p = campaign_payload(s)
    assert p['sequences'][0]['steps'][0]['delay'] == 2 and p['stop_on_reply']
    assert p['campaign_schedule']['schedules'][0]['days']['2'] is True
    assert p['campaign_schedule']['schedules'][0]['days']['0'] is False
    assert create_campaign(s, cfg)['created'] is False
    cal = calendar_for(s, date(2027, 1, 7))   # jueves -> arranca el martes 12
    assert cal[0]['date'] == '2027-01-12' and cal[0]['weekday'] == 'tue'
    assert should_start_new_leads_today(cfg, date(2027, 1, 13))
    assert not should_start_new_leads_today(cfg, date(2027, 1, 15))
    tmp = Path(tempfile.mkdtemp()) / 'sup.json'
    prov = {'source_type': 'denue_inegi', 'source_url': 'DENUE', 'collected_at': '2027-01-01'}
    lead = lead_for_sequence({'name': 'Despacho A', 'email': 'contacto@a.mx',
                              'website': 'https://a.mx', 'country': 'MX', 'category': 'contable',
                              'provenance': prov}, 'tuialista', cfg, suppression_path=tmp)
    assert lead['ok'] and 'DENUE' in lead['lead']['personalization'], lead
    print('OK: secuencia de 5 pasos con pie legal, mar/mié, payload de Instantly sin red')
