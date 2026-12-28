"""
OrdinalMK — Ventas: piezas compartidas (rutas, candado B2C, datos del producto,
pie legal, revisión de textos y archivos JSON/JSONL).

Datos del producto: salen de projects.yaml (products, landing, prospecting.offer)
y de los playbooks (engine/sales/playbooks.py). Se pueden pisar sin tocar código
en `prospecting.sequence.facts` del proyecto. Si a un texto le falta un dato,
ese texto NO se arma (MissingFact): no se inventa un precio ni un enlace.

Pie legal: se arma con las condiciones del país (compliance.COUNTRY_RULES) y el
remitente del proyecto (icp.sender): firma, empresa y domicilio, de dónde salió
el dato, aviso de privacidad, aviso de publicidad (US), interés legítimo (BR) y
la baja por respuesta en el idioma del correo. Lo que falte queda en `problems`.
"""

import json
import re
import sys
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from engine.prospecting import compliance, icp as icp_mod, messages  # noqa: E402

SALES_DIR = REPO_ROOT / "reports" / "sales"

WEEKDAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']

# Baja por respuesta en cada idioma (el español sale de prospecting.sender.unsubscribe).
UNSUBSCRIBE_TEXT = {
    'es': 'Si no quiere recibir más correos, responda BAJA y no vuelvo a escribirle.',
    'en': "If you'd rather not hear from me, reply STOP and I won't email you again.",
    'pt': 'Se não quiser receber mais e-mails, responda SAIR e não volto a escrever.',
    'fr': 'Si vous ne souhaitez plus recevoir de messages, répondez STOP et je ne vous '
          'écrirai plus.',
}
SOURCE_LINE = {
    'es': 'Le escribo porque su correo aparece en {{origen_dato}}.',
    'en': 'I am writing because your email is listed on {{origen_dato}}.',
    'pt': 'Fonte do seu e-mail: {{origen_dato}}.',
    'fr': 'Je vous écris car votre adresse figure sur {{origen_dato}}.',
}
PRIVACY_LINE = {'es': 'Aviso de privacidad: {url}', 'en': 'Privacy notice: {url}',
                'pt': 'Aviso de privacidade: {url}', 'fr': 'Politique de confidentialité : {url}'}
AD_LINE = {'es': 'Este es un mensaje comercial.', 'en': 'This is a commercial message.',
           'pt': 'Esta é uma mensagem comercial.', 'fr': 'Ceci est un message commercial.'}
LIA_LINE = {'es': 'Base legal: interés legítimo ({url}).', 'en': 'Legal basis: legitimate interest ({url}).',
            'pt': 'Base legal: legítimo interesse ({url}).', 'fr': 'Base légale : intérêt légitime ({url}).'}
MONTHS = {
    'es': ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
           'septiembre', 'octubre', 'noviembre', 'diciembre'],
    'en': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
           'September', 'October', 'November', 'December'],
    'pt': ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto',
           'setembro', 'outubro', 'novembro', 'dezembro'],
    'fr': ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août',
           'septembre', 'octobre', 'novembre', 'décembre'],
}


class MissingFact(KeyError):
    """Al texto le falta un dato del producto: no se arma (no se inventa)."""


# ── candado B2C ───────────────────────────────────────────────────────────
def b2c_refusal(project_id: str, config: dict, what: str = 'outbound') -> dict:
    """Devuelve un dict de rechazo si el proyecto es B2C; None si es B2B."""
    if icp_mod.is_b2c(config or {}):
        return {'project': project_id, 'refused': True,
                'reason': f'{project_id} es B2C (prospecting.b2c: true): nunca {what} a '
                          'particulares; solo alianzas, a mano.'}
    return None


# ── textos ────────────────────────────────────────────────────────────────
_FIELD = re.compile(r'(?<!\{)\{([a-z_0-9]+)\}(?!\})')


def fill(text: str, facts: dict, allow_empty: tuple = ()) -> str:
    """Sustituye {dato} con facts; deja intactas las variables de Instantly
    ({{companyName}}). Si falta un dato, lanza MissingFact (salvo los de
    allow_empty, que pueden ir vacíos a propósito)."""
    def rep(m):
        k = m.group(1)
        v = facts.get(k)
        if v is None or (v == '' and k not in allow_empty):
            raise MissingFact(k)
        return str(v)
    return _FIELD.sub(rep, text or '')


def word_count(text: str) -> int:
    t = re.sub(r'https?://\S+', ' LINK ', text or '')
    t = re.sub(r'\{\{[^}]+\}\}', ' VAR ', t)
    return len(re.findall(r"[\wÀ-ÿ'’-]+", t))


def urls(text: str) -> list:
    return re.findall(r'https?://[^\s)>\]]+', text or '')


def cta_count(text: str) -> int:
    """Llamados a la acción: enlaces + pregunta de cierre (el texto termina en '?').
    Una pregunta al inicio (problema primero) no cuenta."""
    t = (text or '').strip()
    return len(urls(t)) + (1 if t.endswith('?') else 0)


def lint(text: str, max_words: int, max_ctas: int = 1) -> list:
    """Problemas de un texto: frases prohibidas (messages.BANNED), largo, CTAs, http."""
    problems = [f'frase prohibida: {b}' for b in messages.banned_phrases(text)]
    wc = word_count(text)
    if wc > max_words:
        problems.append(f'{wc} palabras (máximo {max_words})')
    n = cta_count(text)
    if n > max_ctas:
        problems.append(f'{n} llamados a la acción (máximo {max_ctas})')
    for u in urls(text):
        if not u.startswith('https://'):
            problems.append(f'enlace sin https: {u}')
    return problems


def strip_accents(s: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFKD', s or '')
                   if not unicodedata.combining(c)).lower()


def fmt_int(n) -> str:
    try:
        return f'{int(n):,}'
    except (TypeError, ValueError):
        return str(n)


def fmt_date(d, lang: str) -> str:
    if isinstance(d, str):
        d = date.fromisoformat(d)
    m = MONTHS.get(lang, MONTHS['es'])[d.month - 1]
    if lang == 'en':
        return f'{m} {d.day}, {d.year}'
    if lang == 'fr':
        return f'{d.day} {m} {d.year}'
    return f'{d.day} de {m} de {d.year}'


# ── datos del producto ────────────────────────────────────────────────────
def sequence_cfg(config: dict) -> dict:
    return dict(((config or {}).get('prospecting') or {}).get('sequence') or {})


def sales_cfg(config: dict) -> dict:
    return dict((config or {}).get('sales') or {})


def product_facts(project_id: str, config: dict, lang: str, base_facts: dict = None) -> dict:
    """Datos que pueden aparecer en los textos, sacados de la config.
    base_facts (del playbook) < config < prospecting.sequence.facts."""
    from engine.sales import playbooks
    config = config or {}
    pb = playbooks.get(project_id) or {}
    f = dict(pb.get('facts') or {})
    f.update(base_facts or {})
    snd = icp_mod.sender(config)
    f['brand'] = config.get('name', project_id)
    f['from_name'] = snd.get('from_name', '')
    f['company'] = snd.get('company', '')
    landing = config.get('landing') or {}
    lp = landing.get(lang) or landing.get(config.get('primary_language', 'es')) or {}
    if lp.get('cta_link', '').startswith('https://'):
        f.setdefault('landing_url', lp['cta_link'])
    offer = icp_mod.offer(config)
    o = offer.get(lang) or offer.get('es') or {}
    if (o.get('cta_url') or '').startswith('https://'):
        f.setdefault('offer_url', o['cta_url'])
    products = [p for p in (config.get('products') or []) if isinstance(p, dict)]
    priced = [p for p in products if isinstance(p.get('price'), (int, float))]
    if priced:
        cheapest = min(priced, key=lambda p: p['price'])
        f['price_from'] = fmt_int(cheapest['price'])
        f['currency'] = cheapest.get('currency', '')
        f['products_count'] = len(products)
        trial = [p.get('trial_days') for p in priced if p.get('trial_days')]
        if trial:
            f['trial_days'] = min(trial)
        plans = []
        for p in sorted(priced, key=lambda p: p['price']):
            vol = (p.get('features') or [''])[0]
            vol = vol[:1].lower() + vol[1:] if vol[:1].isalpha() and vol[1:2].islower() else vol
            plans.append(f"{p.get('name')} {fmt_int(p['price'])} {p.get('currency', '')}"
                         + (f' ({vol})' if vol else ''))
        if lang == 'es':
            f['plans'] = (', '.join(plans[:-1]) + ' o ' + plans[-1]) if len(plans) > 1 \
                else (plans[0] if plans else '')
    # alias por proyecto (el playbook dice qué dato de config usa cada alias)
    for alias, source in (pb.get('fact_aliases') or {}).items():
        if f.get(source) not in (None, '') and alias not in (base_facts or {}):
            f[alias] = f[source]          # lo de config gana al valor por defecto
    if f.get('pilot_start'):
        try:
            f['pilot_start_iso'] = str(f['pilot_start'])
            f['pilot_start'] = fmt_date(str(f['pilot_start']), lang)
        except ValueError:
            pass
    over = dict(sequence_cfg(config).get('facts') or {})
    over.update((sequence_cfg(config).get('facts_by_lang') or {}).get(lang) or {})
    for k, v in over.items():
        f[k] = fmt_date(str(v), lang) if k == 'pilot_start' else v
        if k == 'pilot_start':
            f['pilot_start_iso'] = str(v)
    return f


# ── pie legal ─────────────────────────────────────────────────────────────
def footer(config: dict, country: str, lang: str) -> dict:
    """{'text', 'problems'} con lo que la ley del país pide en CADA correo."""
    snd = icp_mod.sender(config or {})
    rule = compliance.rule_for(country)
    conds = rule.get('conditions', [])
    lines, problems = [], []
    if snd.get('from_name'):
        lines.append(snd['from_name'])
    addr = (snd.get('address') or '').strip()
    if len(addr.split(',')) >= 3:
        lines.append(f"{snd.get('company', '')} · {addr}")
    else:
        if 'postal_address' in conds or country.upper() in ('MX', 'US', 'CA'):
            problems.append('falta domicilio postal completo (prospecting.sender.address)')
        if addr:
            lines.append(f"{snd.get('company', '')} · {addr}")
    lines.append(SOURCE_LINE[lang])
    if snd.get('privacy_url'):
        lines.append(PRIVACY_LINE[lang].format(url=snd['privacy_url']))
    elif 'privacy_notice' in conds:
        problems.append('falta aviso de privacidad (prospecting.sender.privacy_url)')
    if 'ad_disclosure' in conds:
        lines.append(AD_LINE[lang])
    if 'legitimate_interest_lia' in conds:
        if snd.get('lia_url'):
            lines.append(LIA_LINE[lang].format(url=snd['lia_url']))
        else:
            problems.append('BR: falta la evaluación de interés legítimo (sender.lia_url)')
    unsub_over = (sequence_cfg(config).get('unsubscribe') or {}).get(lang)
    # icp.sender pone por defecto un texto de tú; si Edgar no lo escribió, la
    # secuencia (de usted) usa el suyo, que también pide responder BAJA.
    raw_unsub = (((config or {}).get('prospecting') or {}).get('sender') or {}).get('unsubscribe')
    if unsub_over:
        unsub = unsub_over
    elif lang == 'es' and raw_unsub:
        unsub = raw_unsub                 # el que Edgar puso en prospecting.sender
    else:
        unsub = UNSUBSCRIBE_TEXT[lang]
    link_var = sequence_cfg(config).get('unsubscribe_link_var')
    lines.append(unsub + (f' {link_var}' if link_var else ''))
    return {'text': '\n'.join(lines), 'problems': problems}


# ── fechas ────────────────────────────────────────────────────────────────
def weekday_name(d: date) -> str:
    return WEEKDAYS[d.weekday()]


def next_weekday(d: date, allowed: list) -> date:
    """Primer día >= d cuyo nombre esté en allowed."""
    for i in range(8):
        x = d + timedelta(days=i)
        if weekday_name(x) in allowed:
            return x
    return d


def add_business_days(d: date, n: int) -> date:
    x = d
    while n > 0:
        x += timedelta(days=1)
        if x.weekday() < 5:
            n -= 1
    return x


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── archivos ──────────────────────────────────────────────────────────────
def project_dir(project_id: str, base: Path = None) -> Path:
    d = (base or SALES_DIR) / project_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')


def read_jsonl(path: Path) -> list:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except Exception:
                continue
    return out


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding='utf-8')


def load_project(project_id: str) -> dict:
    from config.projects import get_project_config
    return get_project_config(project_id)


if __name__ == "__main__":
    assert fill('Hola {{companyName}}, prueba {trial_days} días', {'trial_days': 7}) == \
        'Hola {{companyName}}, prueba 7 días'
    try:
        fill('Precio {price_from}', {})
        raise AssertionError('debió faltar el dato')
    except MissingFact:
        pass
    assert cta_count('¿Les pasa? Vea https://a.mx') == 1
    assert cta_count('¿Les pasa? Vea https://a.mx ¿Le interesa?') == 2
    assert word_count('Hola, equipo. https://a.mx/x {{companyName}}') == 4
    assert 'frase prohibida' in lint('Le garantizo resultados', 80)[0]
    assert fmt_date('2027-01-14', 'es') == '14 de enero de 2027'
    assert fmt_date('2027-01-14', 'en') == 'January 14, 2027'
    assert next_weekday(date(2026, 12, 28), ['tue', 'wed']) == date(2026, 12, 29)
    assert add_business_days(date(2027, 1, 1), 1) == date(2027, 1, 4)
    cfg = {'name': 'X', 'prospecting': {'sender': {'from_name': 'Edgar', 'company': 'X',
                                                   'address': 'Calle 1, Col. C, 06000 CDMX, México',
                                                   'privacy_url': 'https://x.mx/priv'}}}
    ft = footer(cfg, 'US', 'en')
    assert 'commercial message' in ft['text'] and 'STOP' in ft['text'] and not ft['problems']
    ft_mx = footer({'name': 'X'}, 'MX', 'es')
    assert any('domicilio' in p for p in ft_mx['problems'])
    assert any('privacidad' in p for p in ft_mx['problems'])
    assert 'BAJA' in ft_mx['text']
    assert b2c_refusal('yayika', {'prospecting': {'b2c': True}})['refused']
    assert b2c_refusal('tuialista', {'prospecting': {}}) is None
    print('OK: datos sin inventar, pie legal por país, revisión de textos, fechas')
