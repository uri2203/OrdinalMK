"""
OrdinalMK — Prospección: calentamiento gradual del dominio de envío.

Instantly calienta los buzones con su red de warmup; este módulo decide
cuántos prospectos NUEVOS se pueden meter a la campaña por día, según la edad
del dominio de envío y el número de buzones conectados.

Config (projects.yaml → prospecting.sending):
  domain_ready_since: "2027-01-10"   # día en que el dominio ya tenía SPF/DKIM/DMARC
                                     # y los buzones empezaron el warmup
  mailboxes: 2                       # buzones conectados en Instantly
  max_per_mailbox: 30                # tope duro por buzón y día

Rampa (por buzón y día, nuevos contactos):
  días 0-20   0   solo warmup (Instantly exige dominio de 1 mes+; 3 semanas
                  de warmup antes del primer contacto)
  días 21-27  5
  días 28-34  10
  días 35-48  20
  día 49+     max_per_mailbox (30 por defecto)
"""

from datetime import date

RAMP = [(21, 0), (28, 5), (35, 10), (49, 20)]


def per_mailbox_cap(days_ready: int, max_per_mailbox: int = 30) -> int:
    if days_ready < 0:
        return 0
    for limit_day, cap in RAMP:
        if days_ready < limit_day:
            return min(cap, max_per_mailbox)
    return max_per_mailbox


def daily_cap(sending: dict, today: date = None, hard_cap: int = None) -> dict:
    today = today or date.today()
    since = (sending or {}).get('domain_ready_since')
    mailboxes = int((sending or {}).get('mailboxes') or 0)
    per_box = int((sending or {}).get('max_per_mailbox') or 30)
    if not since or mailboxes <= 0:
        return {'cap': 0, 'reason': 'falta domain_ready_since o mailboxes'}
    try:
        d0 = date.fromisoformat(str(since))
    except ValueError:
        return {'cap': 0, 'reason': 'domain_ready_since inválido (usa AAAA-MM-DD)'}
    days = (today - d0).days
    cap = per_mailbox_cap(days, per_box) * mailboxes
    if hard_cap is not None:
        cap = min(cap, hard_cap)
    return {'cap': cap, 'days_ready': days,
            'reason': 'warmup: aún no se contacta a nadie' if cap == 0 else 'ok'}


if __name__ == "__main__":
    s = {'domain_ready_since': '2027-01-01', 'mailboxes': 2}
    assert daily_cap(s, date(2027, 1, 10))['cap'] == 0
    assert daily_cap(s, date(2027, 1, 23))['cap'] == 10
    assert daily_cap(s, date(2027, 2, 5))['cap'] == 40
    assert daily_cap(s, date(2027, 4, 1))['cap'] == 60
    assert daily_cap(s, date(2027, 4, 1), hard_cap=25)['cap'] == 25
    assert daily_cap({}, date(2027, 4, 1))['cap'] == 0
    print('OK: rampa de calentamiento por edad del dominio y buzones')
