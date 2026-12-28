"""
OrdinalMK — Puerta de calidad + verificación de contenido sensible.

Antes de publicar, cada artículo pasa por esta puerta:
  - Se PUNTÚA y se BLOQUEA si no alcanza el umbral (calidad mínima) o si tiene
    problemas duros (muy corto, sin estructura, relleno, marca equivocada).
  - Se marca para REVISIÓN HUMANA si contiene afirmaciones fiscales/legales
    sensibles (CFDI, SAT, IVA, tasas, plazos…) — un dato inventado sobre esto
    puede dañar la marca o meter en problemas a un cliente.

Decisión final:
  - 'publish'      → cumple calidad y no tiene afirmaciones sensibles.
  - 'hold_review'  → cumple calidad pero necesita revisión humana (fiscal/legal).
  - 'blocked'      → no cumple calidad; no se publica.

Es una función pura sobre el dict del artículo → fácil de testear.

Páginas PROGRAMÁTICAS (giro × ciudad × idioma) → evaluate_programmatic():
Google castiga el contenido a escala sin valor propio ("scaled content abuse").
Una página programática solo pasa si trae al menos `min_unique_facts` datos
PROPIOS de esa combinación, además de la plantilla, y al menos uno de ellos es
de la ciudad (o de giro×ciudad), para que no haya dos páginas iguales con otro
nombre de ciudad. Aun pasando, NUNCA se auto-publica: su decisión es siempre
'hold_review' (revisión humana en engine/review) o 'blocked'.
"""

import re

DEFAULT_MIN_SCORE = 60
DEFAULT_MIN_WORDS = 600
MAX_BRAND_MENTIONS = 8

# Afirmaciones fiscales/legales que DEBEN ser correctas → revisión humana.
# Ojo: términos genéricos como "factura"/"facturación" NO disparan revisión
# (aparecen en casi todo el contenido); solo los específicos de alto riesgo.
HIGH_RISK_TERMS = [
    r'\bCFDI\b', r'\bSAT\b', r'\bIVA\b', r'\bISR\b', r'\bRFC\b', r'\bIEPS\b',
    r'\bIMSS\b', r'\bINFONAVIT\b', r'\bSUA\b',
    r'\bdeducibl\w*', r'\bretenci\w*', r'\bdeclaraci\w*', r'\bcontribuyent\w*',
    r'\boblig\w*', r'\bmulta\w*', r'\bplazo\w*', r'\bvencimient\w*',
    r'\bcomplement\w+\s+de\s+pago', r'\btimbrad\w*',
]
# Cifras que parecen tasas/porcentajes o montos concretos (afirmación verificable)
NUMERIC_CLAIM = re.compile(r'\b\d{1,3}(?:[.,]\d+)?\s?%|\$\s?\d')

PLACEHOLDER = re.compile(r'lorem ipsum|\bxxx\b|\btbd\b|todo:|placeholder', re.IGNORECASE)

# Marcas conocidas del ecosistema — si aparece una que NO es la del proyecto,
# es contenido con marca equivocada (fallo duro).
KNOWN_BRANDS = ['Yayika', 'TuIAlista', 'LastMile', 'Last-Mile']

# Programáticas: mínimo de datos propios y largo mínimo de un "dato".
DEFAULT_MIN_UNIQUE_FACTS = 3
MIN_FACT_CHARS = 25
# Promesas absolutas que hoy no se pueden sostener (mismo criterio que la
# prospección): bloquean la página programática.
ABSOLUTE_CLAIMS = [r'nunca\s+salen', r'100\s*%', r'garantiz', r'never\s+leaves?',
                   r'guarantee', r'jamais', r'nunca\s+saem', r'niemals', r'mai\s+escono']


def _brand_key(name: str) -> str:
    return re.sub(r'[^a-z0-9]', '', (name or '').lower())


def evaluate(article: dict, min_score: int = DEFAULT_MIN_SCORE,
             min_words: int = DEFAULT_MIN_WORDS) -> dict:
    """Evalúa un artículo y devuelve la decisión de publicación."""
    body = (article.get('body') or '')
    brand = (article.get('brand') or '').strip()
    score = int(article.get('seo_score') or 0)
    wc = int(article.get('word_count') or len(body.split()))

    reasons = []  # problemas duros que BLOQUEAN

    if wc < min_words:
        reasons.append(f'muy corto ({wc} palabras; mínimo {min_words})')
    if '##' not in body:
        reasons.append('sin subtítulos (##)')
    if not re.search(r'conclus|fazit|conclusion|fazit', body.lower()):
        reasons.append('sin conclusión')
    if PLACEHOLDER.search(body):
        reasons.append('contiene texto de relleno / placeholder')

    if brand:
        n_brand = len(re.findall(re.escape(brand), body, re.IGNORECASE))
        if n_brand == 0:
            reasons.append('no menciona la marca del proyecto')
        elif n_brand > MAX_BRAND_MENTIONS:
            reasons.append(f'sobre-menciona la marca ({n_brand} veces; spam)')
        # ¿aparece OTRA marca conocida? → marca equivocada
        for other in KNOWN_BRANDS:
            if _brand_key(other) != _brand_key(brand) and re.search(
                    r'\b' + re.escape(other) + r'\b', body, re.IGNORECASE):
                reasons.append(f'menciona marca equivocada: {other}')

    # Afirmaciones sensibles → revisión humana (no bloquea, pero no auto-publica)
    flags = []
    for pat in HIGH_RISK_TERMS:
        m = re.search(pat, body, re.IGNORECASE)
        if m:
            flags.append(m.group(0))
    if NUMERIC_CLAIM.search(body):
        flags.append('cifra/porcentaje/monto concreto')
    # dedup preservando orden
    seen, flags_u = set(), []
    for f in flags:
        k = f.lower()
        if k not in seen:
            seen.add(k)
            flags_u.append(f)

    passed = (score >= min_score) and not reasons
    needs_review = bool(flags_u)

    if not passed:
        decision = 'blocked'
    elif needs_review:
        decision = 'hold_review'
    else:
        decision = 'publish'

    if score < min_score:
        reasons = reasons + [f'SEO score {score} < {min_score}']

    return {
        'decision': decision,
        'passed': passed,
        'needs_review': needs_review,
        'score': score,
        'word_count': wc,
        'reasons': reasons,
        'flags': flags_u,
    }


def _norm(t: str) -> str:
    return re.sub(r'\s+', ' ', (t or '').strip()).casefold()


def evaluate_programmatic(page: dict, min_unique_facts: int = DEFAULT_MIN_UNIQUE_FACTS) -> dict:
    """Puerta de una página programática (pura).

    `page['facts']` = {'category': [...], 'location': [...], 'combo': [...]} con
    los datos de ESE idioma. Cuenta solo datos válidos: texto de al menos
    MIN_FACT_CHARS caracteres, que no sea una frase de la plantilla ni el puro
    nombre del giro o la ciudad, sin repetir.

    Decisión: 'hold_review' (pasa; espera visto bueno humano) o 'blocked'.
    Nunca 'publish': las programáticas no se auto-publican.
    """
    facts = page.get('facts') or {}
    template = {_norm(t) for t in (page.get('template_text') or []) if t}
    names = {_norm(page.get('category')), _norm(page.get('location'))}
    seen, valid = set(), {'category': [], 'location': [], 'combo': []}
    ignored = []
    for src in ('combo', 'location', 'category'):
        for f in facts.get(src) or []:
            if not isinstance(f, str):
                continue
            k = _norm(f)
            if not k or k in seen:
                continue
            if len(k) < MIN_FACT_CHARS or k in template or k in names:
                ignored.append(f)
                continue
            seen.add(k)
            valid[src].append(f.strip())
    n = sum(len(v) for v in valid.values())

    reasons = []
    if n < min_unique_facts:
        reasons.append(f'datos únicos insuficientes ({n}; mínimo {min_unique_facts}) '
                       f'para {page.get("category")} × {page.get("location")} × {page.get("language")}')
    specific = bool(valid['combo']) or (bool(valid['category']) and bool(valid['location']))
    if not specific:
        if not valid['location'] and not valid['combo']:
            reasons.append('sin datos propios de la ciudad (facts.by_location o facts.by_combo): '
                           'sería la misma página con otro nombre de ciudad')
        else:
            reasons.append('sin datos propios del giro (facts.by_category o facts.by_combo)')

    text = ' '.join(str(page.get(k) or '') for k in ('title', 'h1', 'description', 'intro'))
    text += ' ' + ' '.join(page.get('bullets') or []) + ' ' + ' '.join(sum(valid.values(), []))
    for pat in ABSOLUTE_CLAIMS:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            reasons.append(f'promesa absoluta: "{m.group(0)}"')
    if PLACEHOLDER.search(text):
        reasons.append('contiene texto de relleno / placeholder')

    flags = []
    for pat in HIGH_RISK_TERMS:
        m = re.search(pat, text, re.IGNORECASE)
        if m and m.group(0).lower() not in {f.lower() for f in flags}:
            flags.append(m.group(0))
    if NUMERIC_CLAIM.search(text):
        flags.append('cifra/porcentaje/monto concreto')

    passed = not reasons
    return {
        'decision': 'hold_review' if passed else 'blocked',
        'passed': passed,
        'needs_review': True,
        'review_required': True,
        'unique_facts': n,
        'min_unique_facts': min_unique_facts,
        'facts_by_source': {k: len(v) for k, v in valid.items()},
        'facts_valid': valid,
        'facts_ignored': ignored,
        'reasons': reasons,
        'flags': flags,
    }


if __name__ == "__main__":
    # Autotest rápido
    good = {
        'title': 'Cómo automatizar tu negocio con IA en 2026',
        'brand': 'TuIAlista',
        'seo_score': 80,
        'word_count': 1300,
        'body': '# T\n\n## Intro\n' + ('palabra ' * 1300) +
                '\n## Conclusión\nUsa TuIAlista hoy.',
    }
    short = {'title': 'x', 'brand': 'TuIAlista', 'seo_score': 40,
             'word_count': 120, 'body': '## a\nTuIAlista texto corto. conclusion'}
    fiscal = {
        'title': 'Facturación CFDI con IA', 'brand': 'TuIAlista', 'seo_score': 75,
        'word_count': 1200,
        'body': '# T\n## Intro\n' + ('palabra ' * 1200) +
                '\nEl IVA es del 16% y el CFDI se timbra ante el SAT.\n## Conclusión\nTuIAlista.',
    }
    wrong = {
        'title': 'x', 'brand': 'TuIAlista', 'seo_score': 80, 'word_count': 1000,
        'body': '# T\n## Intro\n' + ('palabra ' * 1000) +
                '\nDescubre Yayika.\n## Conclusión\n',
    }
    for name, art in [('bueno', good), ('corto', short), ('fiscal', fiscal), ('marca-mala', wrong)]:
        r = evaluate(art)
        print(f"{name:12} -> {r['decision']:12} score={r['score']} "
              f"flags={r['flags']} reasons={r['reasons']}")
    assert evaluate(good)['decision'] == 'publish'
    assert evaluate(short)['decision'] == 'blocked'
    assert evaluate(fiscal)['decision'] == 'hold_review'
    assert evaluate(wrong)['decision'] == 'blocked'
    # Last-Mile: escrita con guion es la marca propia, no "marca equivocada"
    lm = dict(good, brand='Last-Mile', body=good['body'].replace('TuIAlista', 'Last-Mile'))
    assert evaluate(lm)['decision'] == 'publish', evaluate(lm)
    assert 'menciona marca equivocada: Last-Mile' in evaluate(
        dict(good, body=good['body'] + ' Last-Mile'))['reasons']

    # ── Programáticas ──
    base = {'category': 'despachos contables', 'location': 'Guadalajara', 'language': 'es',
            'title': 'Despachos contables en Guadalajara | TuIAlista',
            'h1': 'TuIAlista para despachos contables en Guadalajara',
            'description': 'TuIAlista para despachos contables en Guadalajara.',
            'intro': 'Para despachos contables en Guadalajara.', 'bullets': ['Pensado para el día a día'],
            'template_text': ['Pensado para el día a día de despachos contables']}
    cat_f = ['El agente de Facturas cruza cada factura PPD con sus complementos de pago.',
             'Marca descuadres y facturas duplicadas antes del cierre del mes.']
    loc_f = ['Dato verificable propio de Guadalajara para despachos (fuente oficial).']
    # 1) solo plantilla -> bloqueada
    r0 = evaluate_programmatic(dict(base, facts={}))
    assert r0['decision'] == 'blocked' and r0['unique_facts'] == 0
    # 2) datos del giro pero ninguno de la ciudad -> bloqueada (misma página x ciudad)
    r1 = evaluate_programmatic(dict(base, facts={'category': cat_f + ['Otro dato del giro bastante largo aquí.']}))
    assert r1['decision'] == 'blocked' and any('ciudad' in x for x in r1['reasons']), r1
    # 3) 2 del giro + 1 de la ciudad = 3 -> pasa, pero a REVISIÓN (nunca publish)
    r2 = evaluate_programmatic(dict(base, facts={'category': cat_f, 'location': loc_f}))
    assert r2['decision'] == 'hold_review' and r2['review_required'] and r2['unique_facts'] == 3, r2
    # 4) duplicados, cortos y copias de la plantilla no cuentan
    r3 = evaluate_programmatic(dict(base, facts={
        'category': cat_f[:1] + [cat_f[0].upper(), 'corto', 'Pensado para el día a día de despachos contables'],
        'location': loc_f}))
    assert r3['unique_facts'] == 2 and r3['decision'] == 'blocked', r3
    # 5) un dato de giro×ciudad basta como especificidad si llega al mínimo
    r4 = evaluate_programmatic(dict(base, facts={'combo': loc_f, 'category': cat_f}), min_unique_facts=3)
    assert r4['decision'] == 'hold_review'
    # 6) promesa absoluta -> bloqueada aunque tenga datos
    r5 = evaluate_programmatic(dict(base, bullets=['100% local y privado'],
                                    facts={'category': cat_f, 'location': loc_f}))
    assert r5['decision'] == 'blocked' and any('promesa' in x for x in r5['reasons'])
    # 7) términos fiscales -> flags (van a revisión igual)
    assert 'complementos de pago' in ' '.join(r2['flags']).lower() or r2['flags']
    print('OK: puerta de calidad (artículos) + programáticas (datos únicos mínimos, '
          'dato de ciudad obligatorio, nunca auto-publica, bloquea promesas absolutas)')
