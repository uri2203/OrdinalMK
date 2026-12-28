"""
OrdinalMK — Prospección (messages): textos del primer contacto (honestos y por país).

OrdinalMK solo escribe el ASUNTO y el PÁRRAFO DE APERTURA de cada lead. El
resto del correo (firma, domicilio, aviso de privacidad, enlace de baja) vive
en la plantilla de la campaña de Instantly, igual para todos, para que nunca
falte. Ver PROSPECCION.md → "Plantilla de campaña".

La oferta sale de projects.yaml → prospecting.offer.<idioma> (hook + pitch +
cta_url opcional). Si el pitch trae `{cta_url}`, ahí se pone el enlace; si no lo
trae, el enlace va al final de la apertura. Solo se aceptan enlaces https.
Si un país no tiene oferta configurada en su idioma, NO se contacta: no se
inventa qué venderle.

Frases prohibidas: promesas que hoy no son ciertas o que suenan a spam.
"""

import re

COUNTRY_LANG = {'MX': 'es', 'US': 'en', 'CA': 'en', 'FR': 'fr', 'BR': 'pt'}

BANNED = [r'nunca\s+salen', r'100\s*%', r'garantiz', r'never\s+leave', r'guarantee',
          r'gratis\s+para\s+siempre', r'urgente', r'[¡!]{2,}', r'jamais', r'nunca\s+saem']

TEMPLATES = {
    'es': {'subject': '{company}: {hook}',
           'opener': 'Hola, equipo de {company}. Vi su correo en {source}. {pitch}',
           'source_web': 'su sitio web', 'source_denue': 'el directorio DENUE del INEGI',
           'source_vendor': 'una base de datos de empresas'},
    'en': {'subject': '{company}: {hook}',
           'opener': 'Hi {company} team. I found your email on {source}. {pitch}',
           'source_web': 'your website', 'source_denue': 'a public business directory',
           'source_vendor': 'a business contact database'},
    'fr': {'subject': '{company} : {hook}',
           'opener': "Bonjour l'équipe {company}. J'ai trouvé votre adresse sur {source}. {pitch}",
           'source_web': 'votre site web', 'source_denue': 'un annuaire public',
           'source_vendor': "une base de données d'entreprises"},
    'pt': {'subject': '{company}: {hook}',
           'opener': 'Olá, equipe {company}. Encontrei seu e-mail em {source}. {pitch}',
           'source_web': 'o site de vocês', 'source_denue': 'um diretório público',
           'source_vendor': 'uma base de dados de empresas'},
}


def language_for(country: str) -> str:
    return COUNTRY_LANG.get((country or '').upper(), '')


def banned_phrases(text: str) -> list:
    return [b for b in BANNED if re.search(b, text or '', re.I)]


def _source_label(prov: dict, t: dict) -> str:
    st = (prov or {}).get('source_type', '')
    if st == 'denue_inegi':
        return t['source_denue']
    if st == 'proveedor_licenciado':
        return t['source_vendor']
    return t['source_web']


def render(prospect: dict, offer: dict) -> dict:
    """{'ok', 'subject', 'opener', 'source_line', 'reasons'}"""
    lang = language_for(prospect.get('country'))
    o = (offer or {}).get(lang) or {}
    if not lang or not o.get('pitch') or not o.get('hook'):
        return {'ok': False, 'reasons': [f"sin oferta configurada en '{lang or '?'}' "
                                         f"para {prospect.get('country')}"]}
    t = TEMPLATES[lang]
    company = (prospect.get('name') or '').strip().title()[:60] or t['source_web']
    source = _source_label(prospect.get('provenance'), t)
    cta_url = (o.get('cta_url') or '').strip()
    if cta_url and not cta_url.startswith('https://'):
        return {'ok': False, 'reasons': [f'cta_url debe ser https: {cta_url}']}
    pitch = o['pitch']
    if '{cta_url}' in pitch:
        if not cta_url:
            return {'ok': False, 'reasons': ['el pitch pide {cta_url} pero falta offer.cta_url']}
        pitch = pitch.replace('{cta_url}', cta_url)
    elif cta_url:
        pitch = f'{pitch} {cta_url}'
    subject = t['subject'].format(company=company, hook=o['hook'])[:90]
    opener = t['opener'].format(company=company, source=source, pitch=pitch)
    if lang == 'pt':   # contração: "em o site" -> "no site"
        opener = opener.replace(' em o ', ' no ').replace(' em a ', ' na ')
    bad = banned_phrases(subject + ' ' + opener)
    if bad:
        return {'ok': False, 'reasons': [f'frase prohibida en el texto: {b}' for b in bad]}
    return {'ok': True, 'subject': subject, 'opener': opener, 'source_line': source,
            'reasons': []}


if __name__ == "__main__":
    offer = {'es': {'hook': 'revisar los XML del mes en minutos',
                    'pitch': 'TuIAlista revisa en su computadora las facturas XML del mes y '
                             'les dice qué complementos de pago faltan.'}}
    r = render({'name': 'DESPACHO LÓPEZ', 'country': 'MX',
                'provenance': {'source_type': 'denue_inegi'}}, offer)
    assert r['ok'] and 'DENUE' in r['opener'] and r['subject'].startswith('Despacho López')
    assert not render({'name': 'Acme', 'country': 'US'}, offer)['ok'], 'sin oferta en inglés'
    bad = render({'name': 'X', 'country': 'MX'},
                 {'es': {'hook': 'h', 'pitch': 'Tus datos nunca salen de tu equipo.'}})
    assert not bad['ok']
    tool = 'https://tuialista.com/herramientas/quien-te-debe/'
    with_link = render({'name': 'X', 'country': 'MX'},
                       {'es': {'hook': 'h', 'cta_url': tool,
                               'pitch': 'Le comparto una herramienta gratuita: {cta_url} — y más.'}})
    assert with_link['ok'] and tool + ' — y más.' in with_link['opener'], with_link
    appended = render({'name': 'X', 'country': 'MX'},
                      {'es': {'hook': 'h', 'pitch': 'Pruébela.', 'cta_url': tool}})
    assert appended['ok'] and appended['opener'].endswith('Pruébela. ' + tool)
    assert not render({'name': 'X', 'country': 'MX'},
                      {'es': {'hook': 'h', 'pitch': 'Vea {cta_url}'}})['ok'], 'placeholder sin url'
    assert not render({'name': 'X', 'country': 'MX'},
                      {'es': {'hook': 'h', 'pitch': 'p', 'cta_url': 'http://x.mx'}})['ok'], 'solo https'
    pt = render({'name': 'Escritorio', 'country': 'BR'}, {'pt': {'hook': 'h', 'pitch': 'P.'}})
    assert pt['ok'] and 'no site de vocês' in pt['opener'] and ' em o ' not in pt['opener'], pt
    print('OK: apertura honesta por idioma, dice de dónde salió el dato, bloquea promesas falsas')
