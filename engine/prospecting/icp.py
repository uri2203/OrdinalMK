"""
OrdinalMK — Prospección: perfil de cliente ideal (ICP) por proyecto.

Cada proyecto define a QUIÉN quiere prospectar y con qué límites/remitente, en un
bloque `prospecting:` de projects.yaml. Es opt-in por proyecto (enabled: true).

Ejemplo:
    prospecting:
      enabled: true
      categories: ["despacho contable", "asesoría fiscal", "contador público"]
      locations: ["Ciudad de México", "Guadalajara", "Monterrey"]
      language: es
      max_discover_per_run: 20        # cuántos prospectos nuevos por corrida
      max_emails_per_day: 25          # tope de outreach/día (entregabilidad + legal)
      sender:
        from_name: "TuIAlista"
        from_email: "hola@mail.tuialista.com"   # DOMINIO DE ENVÍO DEDICADO
        reply_to: "hola@tuialista.com"
        company: "TuIAlista"
        address: "Ciudad de México, México"      # identidad del remitente (legal)
        unsubscribe: "Responde BAJA y no vuelvo a escribirte."

Proyectos B2C (venden a personas, no a empresas), p. ej. Yayika:
    prospecting:
      b2c: true                # CANDADO: nunca correo frío a particulares
      partnerships_only: true  # solo alianzas/colaboraciones, que se tratan a mano
Con `b2c: true` la prospección queda apagada (descubrir y enviar) aunque
alguien ponga `enabled: true` o `send_enabled: true` (a mano o desde el panel):
escribir en frío a personas no es B2B y no tiene base legal en ningún país.
"""

DEFAULT_MAX_DISCOVER = 20
DEFAULT_MAX_EMAILS = 25


def _p(project_config: dict) -> dict:
    return (project_config or {}).get('prospecting', {}) or {}


def is_b2c(project_config: dict) -> bool:
    """Candado B2C: el proyecto vende a personas, así que NO se prospecta en frío."""
    return bool(_p(project_config).get('b2c', False))


def partnerships_only(project_config: dict) -> bool:
    return bool(_p(project_config).get('partnerships_only', False))


def prospecting_enabled(project_config: dict) -> bool:
    if is_b2c(project_config):
        return False
    return bool(_p(project_config).get('enabled', False))


def categories(project_config: dict) -> list:
    return list(_p(project_config).get('categories', []) or [])


def locations(project_config: dict) -> list:
    return list(_p(project_config).get('locations', []) or [])


def language(project_config: dict) -> str:
    return _p(project_config).get('language') or project_config.get('primary_language', 'es')


def max_discover_per_run(project_config: dict) -> int:
    try:
        return max(0, int(_p(project_config).get('max_discover_per_run', DEFAULT_MAX_DISCOVER)))
    except (TypeError, ValueError):
        return DEFAULT_MAX_DISCOVER


def max_emails_per_day(project_config: dict) -> int:
    try:
        return max(0, int(_p(project_config).get('max_emails_per_day', DEFAULT_MAX_EMAILS)))
    except (TypeError, ValueError):
        return DEFAULT_MAX_EMAILS


def sender(project_config: dict) -> dict:
    """Remitente B2B con defaults sensatos (identidad + opt-out obligatorios)."""
    s = dict(_p(project_config).get('sender', {}) or {})
    brand = project_config.get('name', 'Nosotros')
    domain = (project_config.get('domain') or '').replace('https://', '').replace('http://', '').strip('/')
    s.setdefault('from_name', brand)
    # El correo de envío vive en Instantly, en un dominio APARTE de la marca.
    s.setdefault('from_email', '')
    s.setdefault('reply_to', f"hola@{domain}" if domain else '')
    s.setdefault('company', brand)
    s.setdefault('address', project_config.get('audience', {}).get('location', ''))
    s.setdefault('unsubscribe', 'Responde BAJA y no vuelvo a escribirte.')
    return s


def send_enabled(project_config: dict) -> bool:
    """Interruptor de ENVÍO, aparte de `enabled` (descubrir). Apagado por defecto.
    Un proyecto B2C nunca envía, diga lo que diga `send_enabled`."""
    if is_b2c(project_config):
        return False
    return bool(_p(project_config).get('send_enabled', False))


def provider(project_config: dict) -> str:
    return (_p(project_config).get('provider') or '').strip().lower()


def countries(project_config: dict) -> list:
    """Países que este proyecto QUIERE contactar (además deben estar permitidos
    en compliance.COUNTRY_RULES)."""
    return [c.upper() for c in (_p(project_config).get('countries') or [])]


def sending(project_config: dict) -> dict:
    return dict(_p(project_config).get('sending', {}) or {})


def offer(project_config: dict) -> dict:
    return dict(_p(project_config).get('offer', {}) or {})


def guard_cfg(project_config: dict) -> dict:
    return dict(_p(project_config).get('guard', {}) or {})


def get_icp(project_config: dict) -> dict:
    return {
        'enabled': prospecting_enabled(project_config),
        'categories': categories(project_config),
        'locations': locations(project_config),
        'language': language(project_config),
        'max_discover_per_run': max_discover_per_run(project_config),
        'max_emails_per_day': max_emails_per_day(project_config),
        'sender': sender(project_config),
        'send_enabled': send_enabled(project_config),
        'provider': provider(project_config),
        'countries': countries(project_config),
        'sending': sending(project_config),
        'offer': offer(project_config),
        'guard': guard_cfg(project_config),
        'allow_catch_all': bool(_p(project_config).get('allow_catch_all', False)),
        'sources': list(_p(project_config).get('sources', ['denue']) or []),
        'b2c': is_b2c(project_config),
        'partnerships_only': partnerships_only(project_config),
    }


if __name__ == "__main__":
    cfg = {
        'name': 'TuIAlista', 'domain': 'tuialista.com', 'primary_language': 'es',
        'audience': {'location': 'México'},
        'prospecting': {
            'enabled': True,
            'categories': ['despacho contable', 'asesoría fiscal'],
            'locations': ['Ciudad de México', 'Guadalajara'],
            'max_discover_per_run': 15, 'max_emails_per_day': 20,
            'sender': {'from_email': 'hola@mail.tuialista.com', 'address': 'CDMX, México'},
        },
    }
    icp = get_icp(cfg)
    print('ICP:', icp['categories'], '|', icp['locations'], '| max/día:', icp['max_emails_per_day'])
    print('sender:', icp['sender']['from_email'], '| opt-out:', icp['sender']['unsubscribe'])
    assert icp['enabled'] and len(icp['categories']) == 2
    assert icp['sender']['from_email'] == 'hola@mail.tuialista.com'
    assert icp['sender']['unsubscribe']  # opt-out siempre presente
    # sin bloque -> opt-in apagado
    assert prospecting_enabled({'name': 'X'}) is False
    # defaults de sender cuando faltan
    s = sender({'name': 'Yayika', 'domain': 'yayika.com'})
    assert s['from_email'] == '' and s['company'] == 'Yayika', 'sin dominio de envío por defecto'
    # candado B2C: ni descubrir ni enviar, aunque alguien prenda los interruptores
    b2c = {'name': 'Yayika', 'prospecting': {'b2c': True, 'partnerships_only': True,
                                             'enabled': True, 'send_enabled': True}}
    assert prospecting_enabled(b2c) is False and send_enabled(b2c) is False
    gi = get_icp(b2c)
    assert gi['b2c'] and gi['partnerships_only'] and not gi['enabled'] and not gi['send_enabled']
    assert get_icp(cfg)['b2c'] is False
    print('OK: ICP por proyecto + sender con opt-out obligatorio + opt-in apagado por defecto + candado B2C')
