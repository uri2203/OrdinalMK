"""
OrdinalMK — Prospección: envío por Instantly (outbound B2B).

Por qué Instantly y no Resend: la política de uso de Resend prohíbe
expresamente "cold outreach, purchased lists, or scraped contact data"; Google
Workspace prohíbe "unsolicited bulk commercial emails". Instantly es una
plataforma hecha para outbound: manda desde buzones en un DOMINIO APARTE,
calienta los buzones, rota envíos, pone la baja, detiene la secuencia cuando
alguien responde y lleva una lista de bloqueo global. Su política exige
CAN-SPAM, baja visible y dominios con al menos un mes de antigüedad.

OrdinalMK NO envía el correo: decide a quién, verifica, aplica reglas por país
y bajas, escribe el primer párrafo personalizado y mete el lead a la campaña.
La campaña (secuencia, horario, buzones, enlace de baja) se arma en Instantly.

Env:
  INSTANTLY_API_KEY        llave API v2 (scopes: leads:create, leads:read,
                           block_list_entries:all)
  INSTANTLY_CAMPAIGN_<ISO> id de campaña por país/idioma, p. ej.
                           INSTANTLY_CAMPAIGN_MX, INSTANTLY_CAMPAIGN_US
"""

import os

API = 'https://api.instantly.ai/api/v2'


def _key(api_key: str = None) -> str:
    return api_key or os.environ.get('INSTANTLY_API_KEY', '')


def available(api_key: str = None) -> bool:
    return bool(_key(api_key))


def campaign_for(country: str) -> str:
    return os.environ.get(f'INSTANTLY_CAMPAIGN_{(country or "").upper()}', '')


def _h(api_key: str = None) -> dict:
    return {'Authorization': f'Bearer {_key(api_key)}', 'Content-Type': 'application/json'}


def lead_payload(prospect: dict, copy: dict) -> dict:
    """Arma el lead para Instantly (función pura). Solo campos permitidos por
    la API; lo demás va en custom_variables."""
    return {
        'email': prospect['email'].strip().lower(),
        'company_name': (prospect.get('name') or '')[:200],
        'website': prospect.get('website') or '',
        'personalization': copy['opener'],
        'custom_variables': {
            'asunto': copy['subject'],
            'pais': prospect.get('country', ''),
            'giro': prospect.get('category', ''),
            'origen_dato': copy['source_line'],
            'ordinalmk_key': prospect.get('key', ''),
        },
    }


def add_leads(campaign_id: str, leads: list, idempotency_key: str,
              api_key: str = None) -> dict:
    import requests
    r = requests.post(f'{API}/leads/add', headers=_h(api_key), timeout=60, json={
        'campaign_id': campaign_id, 'leads': leads[:1000],
        'skip_if_in_workspace': True,          # nunca dos veces a la misma persona
        'verify_leads_on_import': False,       # ya verificamos antes
        'idempotency_key': idempotency_key[:128],
    })
    r.raise_for_status()
    return r.json()


def push_blocklist(values: list, api_key: str = None) -> dict:
    """Sube bajas propias (de otros canales) a la lista de bloqueo de Instantly."""
    if not values:
        return {'valid_count': 0}
    import requests
    r = requests.post(f'{API}/block-lists-entries/bulk-create', headers=_h(api_key),
                      timeout=60, json={'bl_values': values[:1000]})
    r.raise_for_status()
    return r.json()


def iter_blocklist(api_key: str = None):
    """(valor, es_dominio) de la lista de bloqueo de Instantly."""
    import requests
    cursor = None
    while True:
        params = {'limit': 100}
        if cursor:
            params['starting_after'] = cursor
        r = requests.get(f'{API}/block-lists-entries', headers=_h(api_key),
                         params=params, timeout=60)
        r.raise_for_status()
        data = r.json()
        for it in data.get('items', []):
            yield it.get('bl_value', ''), bool(it.get('is_domain'))
        cursor = data.get('next_starting_after')
        if not cursor or not data.get('items'):
            break


def iter_suppressed_leads(api_key: str = None, campaign_id: str = None):
    """(email, status) de leads rebotados (-1) o dados de baja (-2)."""
    import requests
    for flt in ('FILTER_VAL_BOUNCED', 'FILTER_VAL_UNSUBSCRIBED'):
        cursor = None
        while True:
            body = {'filter': flt, 'limit': 100}
            if campaign_id:
                body['campaign'] = campaign_id
            if cursor:
                body['starting_after'] = cursor
            r = requests.post(f'{API}/leads/list', headers=_h(api_key), json=body, timeout=60)
            r.raise_for_status()
            data = r.json()
            for it in data.get('items', []):
                if it.get('email'):
                    yield it['email'], it.get('status', -2 if 'UNSUB' in flt else -1)
            cursor = data.get('next_starting_after')
            if not cursor or not data.get('items'):
                break


def campaign_counts(campaign_id: str, api_key: str = None) -> dict:
    """Cuenta contactados, rebotados y bajas de una campaña (para el freno)."""
    import requests
    out = {}
    for name, flt in (('contacted', 'FILTER_VAL_CONTACTED'), ('bounced', 'FILTER_VAL_BOUNCED'),
                      ('unsubscribed', 'FILTER_VAL_UNSUBSCRIBED')):
        n, cursor = 0, None
        while True:
            body = {'campaign': campaign_id, 'filter': flt, 'limit': 100}
            if cursor:
                body['starting_after'] = cursor
            r = requests.post(f'{API}/leads/list', headers=_h(api_key), json=body, timeout=60)
            r.raise_for_status()
            data = r.json()
            n += len(data.get('items', []))
            cursor = data.get('next_starting_after')
            if not cursor or not data.get('items'):
                break
        out[name] = n
    return out


if __name__ == "__main__":
    p = {'email': ' Contacto@Despacho.mx ', 'name': 'Despacho López', 'website': 'https://despacho.mx',
         'country': 'MX', 'category': 'despacho contable', 'key': 'contacto@despacho.mx'}
    lp = lead_payload(p, {'opener': 'Hola', 'subject': 'S', 'source_line': 'tu web'})
    assert lp['email'] == 'contacto@despacho.mx'
    assert set(lp) <= {'email', 'company_name', 'website', 'personalization', 'custom_variables'}
    os.environ.pop('INSTANTLY_API_KEY', None)
    assert not available()
    os.environ['INSTANTLY_CAMPAIGN_MX'] = 'c-1'
    assert campaign_for('mx') == 'c-1'
    print('OK: lead para Instantly solo con campos permitidos; campaña por país')
