"""
OrdinalMK — Prospección: verificación de correo ANTES de enviar.

Un correo raspado de una web vieja rebota; los rebotes son lo que más rápido
quema un dominio de envío. Por eso nada se envía sin verificar.

Proveedores (elige uno con su llave en env):
  ZEROBOUNCE_API_KEY      https://api.zerobounce.net/v2/validate
  MILLIONVERIFIER_API_KEY https://api.millionverifier.com/api/v3/

Política: solo 'valid' pasa. 'catch-all' y 'unknown' se apartan (no se envían
salvo que el proyecto ponga prospecting.allow_catch_all: true). 'invalid',
'spamtrap', 'abuse', 'do_not_mail', 'disposable' se van a la lista de bajas.
Sin llave: no hay verificación => outreach se niega a enviar.
"""

import os

SEND_OK = {'valid'}
HOLD = {'catch-all', 'catch_all', 'unknown', 'risky'}
NEVER = {'invalid', 'spamtrap', 'abuse', 'do_not_mail', 'disposable'}


def provider() -> str:
    if os.environ.get('ZEROBOUNCE_API_KEY'):
        return 'zerobounce'
    if os.environ.get('MILLIONVERIFIER_API_KEY'):
        return 'millionverifier'
    return ''


def _zerobounce(email: str) -> str:
    import requests
    r = requests.get('https://api.zerobounce.net/v2/validate',
                     params={'api_key': os.environ['ZEROBOUNCE_API_KEY'],
                             'email': email, 'ip_address': ''}, timeout=40)
    r.raise_for_status()
    return (r.json().get('status') or 'unknown').lower()


def _millionverifier(email: str) -> str:
    import requests
    r = requests.get('https://api.millionverifier.com/api/v3/',
                     params={'api': os.environ['MILLIONVERIFIER_API_KEY'],
                             'email': email, 'timeout': 20}, timeout=40)
    r.raise_for_status()
    res = (r.json().get('result') or 'unknown').lower()
    return {'ok': 'valid', 'catch_all': 'catch-all'}.get(res, res)


def verify(email: str) -> dict:
    """{'status': str, 'decision': 'send'|'hold'|'never'|'unverified'}"""
    prov = provider()
    if not prov:
        return {'status': 'unverified', 'decision': 'unverified', 'provider': ''}
    try:
        status = _zerobounce(email) if prov == 'zerobounce' else _millionverifier(email)
    except Exception as e:
        return {'status': f'error: {e}', 'decision': 'hold', 'provider': prov}
    return {'status': status, 'decision': decide(status), 'provider': prov}


def decide(status: str, allow_catch_all: bool = False) -> str:
    s = (status or '').lower()
    if s in SEND_OK:
        return 'send'
    if s in ('catch-all', 'catch_all') and allow_catch_all:
        return 'send'
    if s in NEVER:
        return 'never'
    return 'hold'


if __name__ == "__main__":
    for k in ('ZEROBOUNCE_API_KEY', 'MILLIONVERIFIER_API_KEY'):
        os.environ.pop(k, None)
    assert verify('a@b.mx')['decision'] == 'unverified'
    assert decide('valid') == 'send' and decide('catch-all') == 'hold'
    assert decide('catch-all', allow_catch_all=True) == 'send'
    assert decide('spamtrap') == 'never' and decide('invalid') == 'never'
    assert decide('unknown') == 'hold'
    print('OK: solo valid se envía; sin llave no hay envío')
