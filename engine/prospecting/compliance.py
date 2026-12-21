"""
OrdinalMK — Prospección: reglas por país para correo B2B en frío.

Cada prospecto pasa por check() ANTES de guardarse como contactable y otra vez
ANTES de enviarse. Si un país no está en la tabla, NO se contacta (por defecto
se bloquea; agregar un país es una decisión consciente, no un accidente).

Modos:
  allow        se puede, cumpliendo lo básico (identidad, domicilio, baja).
  conditional  se puede solo si se cumplen las condiciones listadas.
  blocked      no se escribe en frío. Para esos países: SEO, anuncios, directorios,
               o que el contacto llegue por su cuenta (alta voluntaria).

Resumen de fuentes (revisadas 20-21 dic 2026; esto no es opinión legal):
  MX  LFPDPPP (DOF 20-mar-2025) arts. 2-X, 9-II, 26; LFPC 76 Bis-VI (12-dic-2025)
  US  CAN-SPAM, guía de la FTC
  CA  CASL, guía del CRTC sobre consentimiento implícito por publicación
  FR  CNIL, prospección electrónica B2B
  BR  LGPD + guía ANPD de interés legítimo (2-feb-2024)
  DE  UWG §7 (2) n.º 2: correo publicitario sin consentimiento previo = prohibido
  ES  LSSI art. 21: prohibido sin solicitud o autorización expresa
"""

import re

FREE_MAIL = {
    'gmail.com', 'googlemail.com', 'hotmail.com', 'outlook.com', 'live.com',
    'yahoo.com', 'yahoo.com.mx', 'icloud.com', 'me.com', 'aol.com', 'msn.com',
    'prodigy.net.mx', 'protonmail.com', 'proton.me', 'gmx.de', 'gmx.net',
    'web.de', 'uol.com.br', 'bol.com.br', 'terra.com.br', 'orange.fr', 'free.fr',
}

# Correos de puesto/buzón de negocio: no señalan a una persona concreta.
ROLE_LOCALS = ('contacto', 'contact', 'info', 'hola', 'hello', 'ventas', 'sales',
               'admin', 'administracion', 'oficina', 'office', 'despacho',
               'contabilidad', 'atencion', 'clientes', 'comercial', 'facturacion',
               'contato', 'comercial', 'bonjour', 'accueil')

# Frases que dicen "no quiero publicidad" junto al correo publicado (CASL y
# sentido común: si lo dice, no se le escribe en ningún país).
NO_SOLICIT_RE = re.compile(
    r"(no\s+(se\s+)?(acepta|aceptamos|recibimos|deseamos)\s+(publicidad|promociones|"
    r"correos?\s+comerciales|ofertas)|no\s+publicidad|sin\s+publicidad|"
    r"no\s+unsolicited|no\s+solicitations?|do\s+not\s+(send|email)\s+(us\s+)?"
    r"(marketing|advertis|solicit)|pas\s+de\s+(prospection|d[ée]marchage|publicit[ée])|"
    r"n[ãa]o\s+(envie|aceitamos)\s+(publicidade|propaganda|spam))", re.I)

COUNTRY_RULES = {
    'MX': {'mode': 'conditional', 'conditions': ['business_email', 'role_mailbox_or_company',
                                                 'privacy_notice', 'opt_out', 'postal_address',
                                                 'source_disclosed'],
           'note': 'Web del negocio no es fuente de acceso público (LFPDPPP art. 2-X). '
                   'Preferir buzones de negocio; aviso de privacidad y oposición en cada correo.'},
    'US': {'mode': 'allow', 'conditions': ['opt_out', 'postal_address', 'ad_disclosure',
                                           'truthful_headers'],
           'note': 'CAN-SPAM: baja en 10 días hábiles, domicilio postal, decir que es publicidad.'},
    'CA': {'mode': 'conditional', 'conditions': ['conspicuous_publication_proof',
                                                 'role_relevance', 'no_solicit_statement_absent',
                                                 'opt_out', 'postal_address'],
           'note': 'CASL: solo correos publicados sin "no publicidad" y mensaje relevante al '
                   'puesto. Guardar prueba (URL, fecha, captura del texto).'},
    'FR': {'mode': 'conditional', 'conditions': ['business_email', 'role_relevance',
                                                 'source_disclosed', 'opt_out', 'postal_address'],
           'note': 'CNIL: B2B sin consentimiento si se relaciona con su actividad y se informa '
                   'de dónde salió el dato y cómo oponerse.'},
    'BR': {'mode': 'conditional', 'conditions': ['business_email', 'legitimate_interest_lia',
                                                 'source_disclosed', 'opt_out', 'privacy_notice'],
           'note': 'LGPD: interés legítimo con evaluación documentada (LIA) y transparencia.'},
    'DE': {'mode': 'blocked', 'note': 'UWG §7: prohibido sin consentimiento previo expreso, también B2B.'},
    'AT': {'mode': 'blocked', 'note': 'Regla estricta de consentimiento previo (no revisado a detalle).'},
    'ES': {'mode': 'blocked', 'note': 'LSSI art. 21: prohibido sin solicitud o autorización expresa.'},
    'IT': {'mode': 'blocked', 'note': 'No revisado: se trata como prohibido.'},
    'PT': {'mode': 'blocked', 'note': 'No revisado: se trata como prohibido.'},
    'GB': {'mode': 'blocked', 'note': 'No revisado: se trata como prohibido.'},
}
# Resto de la UE/EEE y cualquier país no listado: bloqueado por defecto.


def rule_for(country: str) -> dict:
    return COUNTRY_RULES.get((country or '').upper(),
                             {'mode': 'blocked', 'note': 'País no revisado: no se contacta.'})


def contactable_countries() -> list:
    return sorted(c for c, r in COUNTRY_RULES.items() if r['mode'] in ('allow', 'conditional'))


def email_domain(email: str) -> str:
    return (email or '').strip().lower().split('@')[-1]


def is_role_mailbox(email: str) -> bool:
    local = (email or '').strip().lower().split('@')[0]
    return any(local == r or local.startswith(r) for r in ROLE_LOCALS)


def _site_domain(website: str) -> str:
    h = (website or '').lower().replace('https://', '').replace('http://', '').split('/')[0]
    return h[4:] if h.startswith('www.') else h


def check(prospect: dict, sender: dict) -> dict:
    """Devuelve {'ok': bool, 'country': str, 'mode': str, 'reasons': [..]}.
    reasons explica por qué NO se puede (vacío si ok)."""
    country = (prospect.get('country') or '').upper()
    rule = rule_for(country)
    reasons = []
    email = (prospect.get('email') or '').strip().lower()
    prov = prospect.get('provenance') or {}

    if not country:
        reasons.append('sin país: no se sabe qué ley aplica')
    if rule['mode'] == 'blocked':
        reasons.append(f"{country or '??'}: {rule['note']}")
    if not email or '@' not in email:
        reasons.append('sin correo')
    if prov.get('no_solicit_statement'):
        reasons.append('la página dice que no quiere publicidad')
    if not prov.get('source_url') or not prov.get('collected_at'):
        reasons.append('falta registro de dónde y cuándo salió el correo')

    conds = rule.get('conditions', [])
    dom = email_domain(email)
    if 'business_email' in conds or 'role_mailbox_or_company' in conds:
        if dom in FREE_MAIL:
            reasons.append('correo personal (gmail/hotmail…): no es correo de negocio')
        site = _site_domain(prospect.get('website', ''))
        if site and dom and dom != site and not dom.endswith('.' + site):
            reasons.append('el correo no es del dominio del negocio')
    if 'role_mailbox_or_company' in conds and not is_role_mailbox(email) \
            and not prospect.get('is_company'):
        reasons.append('MX: correo de una persona sin confirmar que es empresa; usar buzón '
                       'de negocio (contacto@, info@…)')
    if 'conspicuous_publication_proof' in conds and not prov.get('snippet_sha256'):
        reasons.append('CA: falta prueba de que el correo estaba publicado')
    if 'role_relevance' in conds and not prospect.get('category'):
        reasons.append('falta el giro para justificar que el mensaje es relevante a su trabajo')
    if 'legitimate_interest_lia' in conds and not sender.get('lia_url'):
        reasons.append('BR: falta la evaluación de interés legítimo (sender.lia_url)')
    if 'privacy_notice' in conds and not sender.get('privacy_url'):
        reasons.append('falta aviso de privacidad (sender.privacy_url)')
    if 'postal_address' in conds and len((sender.get('address') or '').split(',')) < 3:
        reasons.append('falta domicilio postal completo del remitente (sender.address)')

    return {'ok': not reasons, 'country': country, 'mode': rule['mode'], 'reasons': reasons}


if __name__ == "__main__":
    sender = {'address': 'Calle 1 #2, Col. Centro, 06000 Ciudad de México, México',
              'privacy_url': 'https://tuialista.com/legal/privacidad/', 'lia_url': ''}
    prov = {'source_url': 'https://despacho.mx/contacto', 'collected_at': '2026-12-21',
            'snippet_sha256': 'abc'}
    ok = check({'country': 'MX', 'email': 'contacto@despacho.mx', 'website': 'https://despacho.mx',
                'category': 'despacho contable', 'provenance': prov}, sender)
    assert ok['ok'], ok
    de = check({'country': 'DE', 'email': 'info@kanzlei.de', 'website': 'https://kanzlei.de',
                'provenance': prov}, sender)
    assert not de['ok'] and 'UWG' in de['reasons'][0]
    assert not check({'country': 'JP', 'email': 'info@a.jp', 'provenance': prov}, sender)['ok']
    gm = check({'country': 'MX', 'email': 'juan@gmail.com', 'website': 'https://d.mx',
                'category': 'x', 'provenance': prov}, sender)
    assert not gm['ok']
    no = check({'country': 'US', 'email': 'info@a.com', 'provenance': dict(prov, no_solicit_statement=True)}, sender)
    assert not no['ok']
    br = check({'country': 'BR', 'email': 'contato@escritorio.com.br', 'website': 'https://escritorio.com.br',
                'category': 'contabilidade', 'provenance': prov}, sender)
    assert not br['ok'] and any('LIA' in r or 'interés' in r for r in br['reasons'])
    assert NO_SOLICIT_RE.search('Contacto: info@x.mx. No aceptamos publicidad.')
    assert contactable_countries() == ['BR', 'CA', 'FR', 'MX', 'US']
    print('OK: reglas por país, bloqueo por defecto, correo de negocio, prueba de origen')
