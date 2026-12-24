"""
OrdinalMK — Prospección: enriquecimiento de correo de negocio.

Dado el sitio del negocio, extrae el correo de contacto PÚBLICO de su propia web
(home + página de contacto), prioriza correos de la empresa y descarta basura
(noreply, correos de plantillas/imágenes, dominios de terceros). Es B2B: se usa
el correo de negocio que la empresa publica, no correos personales.

Fallback: sin web o si falla la descarga → email None (el prospecto queda sin
correo, no se le contacta).
"""

import re
from urllib.parse import urlparse

EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}')

# Dominios/patrones basura que NO son correos de negocio reales
JUNK_DOMAINS = ('example.com', 'sentry.io', 'wixpress.com', 'wix.com', 'godaddy.com',
                'squarespace.com', 'schema.org', 'w3.org', 'googleapis.com')
JUNK_LOCAL = ('noreply', 'no-reply', 'no_reply', 'donotreply')
IMG_EXT = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg')
# Prioridad de buzones de negocio
ROLE_PRIORITY = ['contacto', 'contact', 'info', 'hola', 'hello', 'ventas', 'sales',
                 'admin', 'administracion', 'atencion']


def extract_emails(html: str) -> list:
    """Extrae correos válidos de un HTML, filtrando basura. (puro)"""
    found = []
    for m in EMAIL_RE.findall(html or ''):
        e = m.strip().lower()
        if any(e.endswith(ext) for ext in IMG_EXT):
            continue
        dom = e.split('@')[-1]
        if any(dom == j or dom.endswith('.' + j) for j in JUNK_DOMAINS):
            continue
        if e not in found:
            found.append(e)
    return found


def _domain_of(website: str) -> str:
    host = urlparse(website if '://' in (website or '') else 'http://' + (website or '')).netloc.lower()
    return host[4:] if host.startswith('www.') else host


def pick_business_email(emails: list, website: str = '') -> str:
    """Elige el mejor correo de negocio: prioriza el del dominio de la empresa y
    los buzones de contacto; descarta noreply. (puro)"""
    cands = [e for e in emails if not any(j in e.split('@')[0] for j in JUNK_LOCAL)]
    if not cands:
        return ''
    site_dom = _domain_of(website)
    same = [e for e in cands if site_dom and e.split('@')[-1] == site_dom]
    pool = same or cands

    def rank(e):
        local = e.split('@')[0]
        for i, role in enumerate(ROLE_PRIORITY):
            if local.startswith(role):
                return i
        return len(ROLE_PRIORITY)
    pool.sort(key=rank)
    return pool[0]


USER_AGENT = 'OrdinalMK-prospect/1.0 (+contacto en el sitio del remitente)'


def _robots_allows(url: str, timeout: int = 10) -> bool:
    """Respeta robots.txt del negocio: si prohíbe la ruta, no se lee."""
    try:
        from urllib import robotparser
        import requests
        u = urlparse(url)
        r = requests.get(f"{u.scheme}://{u.netloc}/robots.txt", timeout=timeout,
                         headers={'User-Agent': USER_AGENT})
        if r.status_code >= 400:
            return True
        rp = robotparser.RobotFileParser()
        rp.parse(r.text.splitlines())
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        return True


def provenance_for(html: str, email: str, url: str) -> dict:
    """Prueba de origen del correo (pura): de qué página salió, cuándo, el texto
    alrededor y su huella. Sirve para CASL (publicación visible), para decirle al
    contacto de dónde salió su dato (CNIL/LGPD) y para auditorías."""
    import hashlib
    from datetime import datetime, timezone
    from engine.prospecting.compliance import NO_SOLICIT_RE
    text = html or ''
    i = text.lower().find((email or '').lower())
    around = text[max(0, i - 400): i + len(email) + 400] if i >= 0 else ''
    snippet = re.sub(r'<[^>]+>', ' ', around)
    snippet = re.sub(r'\s+', ' ', snippet).strip()[:600]
    return {
        'source_type': 'sitio_del_negocio',
        'source_url': url,
        'collected_at': datetime.now(timezone.utc).isoformat(),
        'snippet': snippet,
        'snippet_sha256': hashlib.sha256(snippet.encode('utf-8')).hexdigest() if snippet else '',
        'no_solicit_statement': bool(NO_SOLICIT_RE.search(snippet)),
    }


def enrich(prospect: dict, timeout: int = 15) -> dict:
    """Descarga la web del prospecto y le añade 'email', 'email_status' y
    'provenance' (prueba de dónde salió el correo)."""
    website = prospect.get('website', '')
    result = dict(prospect)
    if not website:
        result['email'] = ''
        result['email_status'] = 'sin_web'
        return result
    try:
        import requests
        found = []  # (email, html, url)
        for path in ('', '/contacto', '/contact', '/contacto/', '/contato', '/kontakt'):
            url = website.rstrip('/') + path
            if not _robots_allows(url):
                continue
            try:
                r = requests.get(url, timeout=timeout, headers={'User-Agent': USER_AGENT})
                if r.status_code == 200:
                    for e in extract_emails(r.text):
                        found.append((e, r.text, url))
            except Exception:
                continue
            if found:
                break
        emails = list(dict.fromkeys(e for e, _, _ in found))
        email = pick_business_email(emails, website)
        result['email'] = email
        result['email_status'] = 'ok' if email else 'no_encontrado'
        if email:
            html, url = next((h, u) for e, h, u in found if e == email)
            result['provenance'] = provenance_for(html, email, url)
    except Exception as e:
        result['email'] = ''
        result['email_status'] = f'error: {e}'
    return result


if __name__ == "__main__":
    html = """
    <html><body>
      Escríbenos a <a href="mailto:contacto@despacholopez.mx">contacto@despacholopez.mx</a>
      o a ventas@despacholopez.mx. Soporte: noreply@despacholopez.mx.
      Hecho con amor por hola@wixpress.com — logo.png@2x
    </body></html>"""
    emails = extract_emails(html)
    print('extraídos:', emails)
    assert 'contacto@despacholopez.mx' in emails
    assert 'hola@wixpress.com' not in emails  # dominio basura filtrado

    best = pick_business_email(emails, 'https://despacholopez.mx')
    print('elegido:', best)
    assert best == 'contacto@despacholopez.mx'  # buzón de contacto del dominio propio
    # noreply descartado aunque sea del dominio
    assert pick_business_email(['noreply@x.com', 'info@x.com'], 'https://x.com') == 'info@x.com'
    # sin web -> sin correo
    e = enrich({'name': 'N', 'website': ''})
    assert e['email'] == '' and e['email_status'] == 'sin_web'
    pv = provenance_for('<p>Escríbenos: contacto@despacholopez.mx. No aceptamos publicidad.</p>',
                        'contacto@despacholopez.mx', 'https://despacholopez.mx/contacto')
    assert pv['source_url'].endswith('/contacto') and pv['snippet_sha256']
    assert pv['no_solicit_statement'] is True, 'detecta "no aceptamos publicidad"'
    print('OK: extracción filtra basura + elige buzón de negocio + descarta noreply + prueba de origen')
