"""
OrdinalMK — Prospección: importar prospectos de un proveedor con licencia.

Fuera de México no hay un "DENUE". Para Estados Unidos, Canadá, Francia y
Brasil la forma limpia es una base B2B con licencia para outbound (por ejemplo
la búsqueda de leads de Instantly o Apollo), exportada a CSV. Raspar Google
Maps o LinkedIn para eso choca con sus términos.

Columnas: email, company, website, country (ISO-2), category, provider.
`provider` es obligatorio: queda como prueba de origen de cada contacto.
"""

import csv
from datetime import datetime, timezone


def load(path: str, default_provider: str = '') -> dict:
    ok, bad = [], []
    now = datetime.now(timezone.utc).isoformat()
    with open(path, newline='', encoding='utf-8-sig') as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            r = {k.strip().lower(): (v or '').strip() for k, v in row.items() if k}
            provider = r.get('provider') or default_provider
            email = r.get('email', '').lower()
            country = r.get('country', '').upper()
            if not email or '@' not in email or len(country) != 2 or not provider:
                bad.append({'line': i, 'reason': 'falta email, country (ISO-2) o provider'})
                continue
            ok.append({'email': email, 'name': r.get('company', ''), 'website': r.get('website', ''),
                       'country': country, 'category': r.get('category', ''),
                       'provenance': {'source_type': 'proveedor_licenciado',
                                      'source_url': f'proveedor:{provider}',
                                      'collected_at': now, 'snippet': '',
                                      'snippet_sha256': '', 'no_solicit_statement': False}})
    return {'prospects': ok, 'rejected': bad}


if __name__ == "__main__":
    import tempfile, os
    fd, p = tempfile.mkstemp(suffix='.csv')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write('email,company,website,country,category,provider\n'
                'info@acme-cpa.com,Acme CPA,https://acme-cpa.com,us,accounting firm,Instantly\n'
                'sin-pais@x.com,X,,,,Instantly\n')
    res = load(p)
    assert len(res['prospects']) == 1 and res['prospects'][0]['country'] == 'US'
    assert res['rejected'][0]['line'] == 3
    print('OK: importa solo filas con país y proveedor')
