"""
OrdinalMK — Prospección: fuente DENUE (INEGI) para México.

El DENUE es el directorio oficial de unidades económicas que publica el INEGI
como datos de libre acceso. Trae nombre, razón social, actividad (SCIAN),
teléfono, correo y página web que los propios negocios reportan. Es mejor
fuente que raspar Google: es oficial, trae el correo directo y no choca con
términos de un tercero. (Si cuenta como "fuente de acceso público" de la
LFPDPPP es una duda abierta: las reglas de compliance.py aplican igual.)

Env:  INEGI_DENUE_TOKEN   (se obtiene registrándose en el sitio del INEGI)
API:  https://www.inegi.org.mx/app/api/denue/v1/consulta/BuscarEntidad/
      {condición}/{entidad 2 dígitos|00}/{registro inicial}/{registro final}/{token}
"""

import os
from datetime import datetime, timezone
from urllib.parse import quote

BASE = 'https://www.inegi.org.mx/app/api/denue/v1/consulta'
COMPANY_MARKERS = ('S.C.', ' SC', 'S.A.', ' SA ', 'S. DE R.L.', 'S DE RL', 'S.A.S', 'SAPI',
                   'S. EN C.', 'A.C.')


def available() -> bool:
    return bool(os.environ.get('INEGI_DENUE_TOKEN'))


def _get(row: dict, *needles) -> str:
    for k, v in (row or {}).items():
        kl = k.lower()
        if any(n in kl for n in needles):
            return (v or '').strip() if isinstance(v, str) else (str(v) if v else '')
    return ''


def parse(rows: list, query: str) -> list:
    """Convierte filas del DENUE en prospectos (pura)."""
    out = []
    now = datetime.now(timezone.utc).isoformat()
    for r in rows or []:
        email = _get(r, 'correo').lower()
        web = _get(r, 'sitio', 'internet', 'web')
        if web and not web.startswith('http'):
            web = 'http://' + web
        razon = _get(r, 'razon')
        rid = _get(r, 'id', 'clee')
        out.append({
            'name': _get(r, 'nombre'),
            'legal_name': razon,
            'is_company': any(m in f' {razon.upper()} ' for m in COMPANY_MARKERS),
            'website': web,
            'email': email,
            'country': 'MX',
            'category': _get(r, 'clase_actividad', 'actividad'),
            'query': query,
            'denue_id': rid,
            'provenance': {
                'source_type': 'denue_inegi',
                'source_url': f'{BASE}/Ficha/{rid}/[token]' if rid else 'DENUE (INEGI)',
                'collected_at': now,
                'snippet': f'DENUE: {razon or _get(r, "nombre")} · correo reportado por el negocio',
                'snippet_sha256': '',
                'no_solicit_statement': False,
            },
        })
    return out


def search(condition: str, entidad: str = '00', start: int = 1, end: int = 100) -> list:
    """Busca establecimientos por palabra (p. ej. 'contable') en una entidad."""
    import requests
    token = os.environ['INEGI_DENUE_TOKEN']
    url = f"{BASE}/BuscarEntidad/{quote(condition)}/{entidad}/{start}/{end}/{token}"
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    data = r.json() if r.text.strip() else []
    return parse(data if isinstance(data, list) else [], condition)


if __name__ == "__main__":
    rows = [{'Id': '123', 'Nombre': 'DESPACHO LOPEZ', 'Razon_social': 'LOPEZ Y ASOCIADOS S.C.',
             'Clase_actividad': 'Servicios de contabilidad y auditoría',
             'Correo_e': 'CONTACTO@DESPACHOLOPEZ.MX', 'Sitio_internet': 'www.despacholopez.mx'},
            {'Id': '124', 'Nombre': 'JUAN PEREZ', 'Razon_social': '', 'Correo_e': ''}]
    ps = parse(rows, 'contable')
    assert ps[0]['email'] == 'contacto@despacholopez.mx' and ps[0]['is_company']
    assert ps[0]['website'] == 'http://www.despacholopez.mx' and ps[0]['country'] == 'MX'
    assert ps[0]['provenance']['source_type'] == 'denue_inegi'
    assert not ps[1]['is_company'] and ps[1]['email'] == ''
    print('OK: DENUE trae correo, web, giro y si es empresa')
