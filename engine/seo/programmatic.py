"""
OrdinalMK — SEO programático (páginas a escala), con datos únicos y revisión.

Genera landings por combinación GIRO x CIUDAD x IDIOMA para capturar búsquedas
long-tail muy específicas ("revisar facturas para despachos contables en
Guadalajara"). Es el multiplicador de tráfico para B2B local.

Google castiga el contenido a escala sin valor propio. Por eso:
  1) DATOS ÚNICOS: cada página tiene que traer al menos `min_unique_facts`
     datos PROPIOS de esa combinación, además de la plantilla, y al menos uno
     de la ciudad (o de giro×ciudad). Sin eso no se arma ni se publica; queda
     en `skipped` con la razón (engine/quality/gate.evaluate_programmatic).
  2) REVISIÓN HUMANA: las que pasan NO se auto-publican: van a la bandeja de
     revisión (content/<project>/_held/lp-<idioma>-<slug>.json, kind
     'programmatic', review_required) y solo se escriben en published/ cuando
     un humano las aprueba (scripts/review.py approve o el panel).
  3) Las ya aprobadas (su HTML existe en published/) se reportan en `pages`
     para sitemap e indexación; las rechazadas no se vuelven a encolar
     mientras sus datos no cambien.

Configuración (projects.yaml), opcional por proyecto:
    programmatic:
      min_unique_facts: 3
      categories: [...]          # si falta, usa prospecting.categories
      locations: [...]           # si falta, usa prospecting.locations
      max_pages: 50
      facts:
        by_category: {"<giro>":  {es: ["dato", ...], en: [...]}}
        by_location: {"<ciudad>": {es: [...]}}
        by_combo:    {"<giro>|<ciudad>": {es: [...]}}

Salida tras aprobación: published/<project>/<lang>/lp/<slug>.html
"""

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from html import escape
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from engine.quality.gate import evaluate_programmatic, DEFAULT_MIN_UNIQUE_FACTS

PUBLISHED_ROOT = REPO_ROOT / "published"
CONTENT_ROOT = REPO_ROOT / "content"
CONTENT_MODEL = os.environ.get("ORDINALMK_CONTENT_MODEL", "claude-opus-4-8")

# Esqueleto de copy por idioma, NEUTRO (sin promesas de producto: lo propio
# de cada marca sale de su landing en projects.yaml y lo propio de cada página
# sale de sus datos únicos). {cat}=giro, {loc}=ciudad, {brand}, {concept}.
TEMPLATES = {
    'es': {
        'title': "{cat_cap} en {loc} | {brand}",
        'h1': "{brand} para {cat} en {loc}",
        'desc': "{brand} para {cat} en {loc}: {concept}",
        'intro': "Para {cat} en {loc}: {concept}",
        'why': "Por qué {brand} para {cat} en {loc}",
        'facts_title': "Lo que conviene saber: {cat} en {loc}",
        'cta': "Ver cómo funciona",
        'bullets': ["Pensado para el día a día de {cat}"],
    },
    'en': {
        'title': "{cat_cap} in {loc} | {brand}",
        'h1': "{brand} for {cat} in {loc}",
        'desc': "{brand} for {cat} in {loc}: {concept}",
        'intro': "For {cat} in {loc}: {concept}",
        'why': "Why {brand} for {cat} in {loc}",
        'facts_title': "Worth knowing: {cat} in {loc}",
        'cta': "See how it works",
        'bullets': ["Built for the daily work of {cat}"],
    },
    'pt': {
        'title': "{cat_cap} em {loc} | {brand}",
        'h1': "{brand} para {cat} em {loc}",
        'desc': "{brand} para {cat} em {loc}: {concept}",
        'intro': "Para {cat} em {loc}: {concept}",
        'why': "Por que {brand} para {cat} em {loc}",
        'facts_title': "Vale saber: {cat} em {loc}",
        'cta': "Ver como funciona",
        'bullets': ["Feito para o dia a dia de {cat}"],
    },
    'fr': {
        'title': "{cat_cap} à {loc} | {brand}",
        'h1': "{brand} pour les {cat} à {loc}",
        'desc': "{brand} pour les {cat} à {loc} : {concept}",
        'intro': "Pour les {cat} à {loc} : {concept}",
        'why': "Pourquoi {brand} pour les {cat} à {loc}",
        'facts_title': "Bon à savoir : {cat} à {loc}",
        'cta': "Voir comment ça marche",
        'bullets': ["Conçu pour le quotidien des {cat}"],
    },
    'de': {
        'title': "{cat_cap} in {loc} | {brand}",
        'h1': "{brand} für {cat} in {loc}",
        'desc': "{brand} für {cat} in {loc}: {concept}",
        'intro': "Für {cat} in {loc}: {concept}",
        'why': "Warum {brand} für {cat} in {loc}",
        'facts_title': "Gut zu wissen: {cat} in {loc}",
        'cta': "So funktioniert es",
        'bullets': ["Für den Alltag von {cat} gemacht"],
    },
    'it': {
        'title': "{cat_cap} a {loc} | {brand}",
        'h1': "{brand} per {cat} a {loc}",
        'desc': "{brand} per {cat} a {loc}: {concept}",
        'intro': "Per {cat} a {loc}: {concept}",
        'why': "Perché {brand} per {cat} a {loc}",
        'facts_title': "Da sapere: {cat} a {loc}",
        'cta': "Scopri come funziona",
        'bullets': ["Pensato per il lavoro quotidiano di {cat}"],
    },
}


def slugify(text: str) -> str:
    text = (text or '').lower().strip()
    repl = {'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u', 'ñ': 'n', 'ü': 'u',
            'ç': 'c', 'à': 'a', 'è': 'e', 'ê': 'e', 'â': 'a', 'ô': 'o', 'ö': 'o', 'ä': 'a', 'ß': 'ss'}
    for a, b in repl.items():
        text = text.replace(a, b)
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-')


def _lang_conf(config: dict) -> dict:
    """Fuente de combinaciones: bloque `programmatic` o, si no, `prospecting`."""
    prog = (config or {}).get('programmatic') or {}
    prosp = (config or {}).get('prospecting') or {}
    try:
        min_facts = int(prog.get('min_unique_facts', DEFAULT_MIN_UNIQUE_FACTS))
    except (TypeError, ValueError):
        min_facts = DEFAULT_MIN_UNIQUE_FACTS
    return {
        'categories': prog.get('categories') or prosp.get('categories') or [],
        'locations': prog.get('locations') or prosp.get('locations') or [],
        'max_pages': prog.get('max_pages'),
        # Nunca por debajo de 1: una página sin un solo dato propio no se arma.
        'min_unique_facts': max(1, min_facts),
        'facts': prog.get('facts') or {},
    }


def combos(categories: list, locations: list) -> list:
    out = []
    for c in categories:
        for l in locations:
            out.append((c, l))
    return out


def page_facts(config: dict, category: str, location: str, lang: str) -> dict:
    """Datos propios de la combinación en ESE idioma (sin traducir nada)."""
    facts = _lang_conf(config)['facts']

    def pick(section: str, key: str) -> list:
        node = ((facts.get(section) or {}).get(key) or {})
        vals = node.get(lang) if isinstance(node, dict) else None
        return [v for v in (vals or []) if isinstance(v, str) and v.strip()]

    return {'category': pick('by_category', category),
            'location': pick('by_location', location),
            'combo': pick('by_combo', f"{category}|{location}")}


def facts_signature(facts: dict) -> str:
    flat = sorted(f.strip().casefold() for src in ('category', 'location', 'combo')
                  for f in (facts or {}).get(src) or [])
    return hashlib.sha256('\n'.join(flat).encode('utf-8')).hexdigest()[:16]


def held_key(lang: str, slug: str) -> str:
    """Nombre en la bandeja de revisión (el slug se repite entre idiomas)."""
    return f"lp-{lang}-{slug}"


def _ai_available() -> bool:
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return False
    return bool(os.environ.get('ANTHROPIC_API_KEY') or os.environ.get('ANTHROPIC_AUTH_TOKEN'))


def _short(text: str, limit: int = 160) -> str:
    text = re.sub(r'\s+', ' ', text or '').strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(' ', 1)[0].rstrip(',;:')
    return cut + '…'


def build_page(config: dict, category: str, location: str, lang: str) -> dict:
    """Construye el contenido de una página programática (sin escribir a disco)."""
    t = TEMPLATES.get(lang, TEMPLATES['es'])
    brand = config.get('name', 'Nosotros')
    landing = ((config.get('landing') or {}).get(lang, {}) or {})
    concept = (landing.get('subtitle') or config.get('concept') or '').strip()
    domain = (config.get('domain') or '').replace('https://', '').replace('http://', '').strip('/')
    cta_link = landing.get('cta_link') or (f"https://{domain}/" if domain else "#")
    ctx = {'cat': category, 'cat_cap': category[:1].upper() + category[1:], 'loc': location,
           'brand': brand, 'concept': concept or brand}

    def fmt(s):
        try:
            return s.format(**ctx)
        except (KeyError, IndexError):
            return s

    slug = slugify(f"{category}-{location}")
    title = fmt(t['title'])
    desc = _short(fmt(t['desc']))
    h1 = fmt(t['h1'])
    intro = fmt(t['intro'])
    generic_bullets = [fmt(b) for b in t['bullets']]
    template_text = [title, desc, h1, intro, fmt(t['why']), fmt(t['facts_title'])] + generic_bullets
    if _ai_available():
        try:
            intro = _ai_intro(config, category, location, lang) or intro
        except Exception:
            pass
    # Lo propio de la marca: sus features de la landing de ese idioma (+ su
    # línea de privacidad exacta, si la tiene). Si no hay, viñeta genérica.
    bullets = [f"{f.get('title')}: {f.get('description')}".strip(': ')
               for f in (landing.get('features') or [])[:3] if f.get('title')]
    if not bullets:
        bullets = generic_bullets
    if landing.get('privacy') and all(landing['privacy'] not in b for b in bullets):
        bullets.append(landing['privacy'])
    keywords = [f"{category} {location}".lower(), f"{category} {brand}".lower()]
    canonical = f"https://{domain}/{lang}/lp/{slug}/" if domain else f"/{lang}/lp/{slug}/"
    return {
        'slug': slug, 'language': lang, 'title': title, 'description': desc,
        'h1': h1, 'intro': intro, 'why': fmt(t['why']), 'cta_text': t['cta'],
        'cta_link': cta_link, 'bullets': bullets, 'keywords': keywords,
        'canonical': canonical, 'category': category, 'location': location,
        'facts_title': fmt(t['facts_title']),
        'facts': page_facts(config, category, location, lang),
        'template_text': template_text,
    }


def _ai_intro(config, category, location, lang) -> str:
    import anthropic
    client = anthropic.Anthropic()
    brand = config.get('name', '')
    voice = (config.get('governance', {}) or {}).get('brand_voice', 'claro y directo')
    sysp = (f"Escribe en '{lang}' un párrafo introductorio (2-3 frases) para una landing "
            f"local de {brand}, dirigido a '{category}' en '{location}'. Tono {voice}. "
            f"Sin exageraciones ni promesas absolutas, sin cifras inventadas, natural, "
            f"orientado a la intención de búsqueda local. Devuelve solo el texto.")
    resp = client.messages.create(model=CONTENT_MODEL, max_tokens=250, system=sysp,
                                  messages=[{"role": "user", "content": f"{category} en {location}"}])
    return "".join(b.text for b in resp.content if b.type == "text").strip()


def _all_facts(page: dict) -> list:
    f = page.get('facts') or {}
    out, seen = [], set()
    for src in ('combo', 'location', 'category'):
        for x in f.get(src) or []:
            k = x.strip().casefold()
            if k and k not in seen:
                seen.add(k)
                out.append(x.strip())
    return out


def render_html(config: dict, page: dict) -> str:
    theme = config.get('theme', {}) or {}
    primary = theme.get('primary', '#6d5efc')
    bg = theme.get('bg', '#ffffff')
    text = theme.get('text', '#0f1922')
    brand = config.get('name', '')
    e = lambda v: escape(str(v or ''), quote=True)  # noqa: E731
    footer = ((config.get('landing') or {}).get(page['language'], {}) or {}).get(
        'footer_text', f"© {brand}")
    bullets = "".join(f"<li>{e(b)}</li>" for b in page['bullets'])
    facts = "".join(f"<li>{e(f)}</li>" for f in _all_facts(page))
    facts_block = (f"<h2>{e(page.get('facts_title'))}</h2>\n<ul>{facts}</ul>\n" if facts else "")
    return f"""<!doctype html><html lang="{e(page['language'])}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(page['title'])}</title>
<meta name="description" content="{e(page['description'])}">
<link rel="canonical" href="{e(page['canonical'])}">
<meta property="og:title" content="{e(page['title'])}">
<meta property="og:description" content="{e(page['description'])}">
<style>
 body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:{bg};color:{text};
  line-height:1.6;margin:0}}
 .wrap{{max-width:760px;margin:0 auto;padding:3rem 1.4rem}}
 h1{{font-size:2rem;line-height:1.2;margin-bottom:1rem}}
 .lead{{font-size:1.15rem;color:#444;margin-bottom:1.6rem}}
 h2{{font-size:1.3rem;margin:2rem 0 .8rem}}
 ul{{padding-left:1.1rem}} li{{margin-bottom:.5rem}}
 .cta{{display:inline-block;background:{primary};color:#fff;text-decoration:none;
  padding:.9rem 1.6rem;border-radius:10px;font-weight:700;margin-top:1.5rem}}
 footer{{margin-top:3rem;color:#888;font-size:.85rem;border-top:1px solid #eee;padding-top:1rem}}
</style></head><body><div class="wrap">
<h1>{e(page['h1'])}</h1>
<p class="lead">{e(page['intro'])}</p>
{facts_block}<h2>{e(page['why'])}</h2>
<ul>{bullets}</ul>
<a class="cta" href="{e(page['cta_link'])}">{e(page['cta_text'])}</a>
<footer>{e(footer)} · {e(page['location'])}</footer>
</div></body></html>"""


def _published_path(out_root: Path, project_id: str, page: dict) -> Path:
    return out_root / project_id / page['language'] / "lp" / f"{page['slug']}.html"


def _manifest_entry(page: dict) -> dict:
    return {'language': page['language'], 'slug': page['slug'], 'url': page['canonical'],
            'title': page['title'], 'keywords': page['keywords']}


def _preview_body(page: dict) -> str:
    lines = [f"# {page['h1']}", '', page['intro'], '', f"## {page.get('facts_title', '')}"]
    lines += [f"- {f}" for f in _all_facts(page)]
    lines += ['', f"## {page['why']}"] + [f"- {b}" for b in page['bullets']]
    return "\n".join(lines)


def queue_for_review(project_id: str, page: dict, gate: dict,
                     content_root: Path = CONTENT_ROOT) -> Path:
    """Aparta la página en la bandeja de revisión (no publica nada)."""
    d = content_root / project_id / "_held"
    d.mkdir(parents=True, exist_ok=True)
    key = held_key(page['language'], page['slug'])
    record = {
        'kind': 'programmatic',
        'slug': key,
        'language': page['language'],
        'title': page['title'],
        'body': _preview_body(page),
        'page': page,
        'facts_signature': facts_signature(page.get('facts')),
        'review_required': True,
        'queued_at': datetime.now(timezone.utc).isoformat(),
        'gate': {k: gate.get(k) for k in ('decision', 'review_required', 'unique_facts',
                                          'min_unique_facts', 'facts_by_source',
                                          'reasons', 'flags')},
    }
    f = d / f"{key}.json"
    f.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    return f


def _rejected_same(project_id: str, page: dict, content_root: Path) -> bool:
    f = content_root / project_id / "_rejected" / f"{held_key(page['language'], page['slug'])}.json"
    if not f.exists():
        return False
    try:
        old = json.loads(f.read_text(encoding='utf-8'))
    except Exception:
        return True
    return old.get('facts_signature') == facts_signature(page.get('facts'))


def publish_page(project_id: str, config: dict, page: dict,
                 out_root: Path = PUBLISHED_ROOT) -> dict:
    """Escribe el HTML de una página YA APROBADA por un humano (la llama
    engine/review/queue.approve). No la llama nadie más."""
    f = _published_path(out_root, project_id, page)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(render_html(config, page), encoding='utf-8')
    return {'html_path': str(f), 'url': page['canonical'], 'slug': page['slug']}


def generate(project_id: str, config: dict, langs: list = None,
             out_root: Path = PUBLISHED_ROOT, max_pages: int = None,
             write: bool = True, content_root: Path = CONTENT_ROOT) -> dict:
    """Arma las páginas programáticas de un proyecto. NO publica nada nuevo.

    Devuelve:
      pages    -> ya aprobadas y publicadas (para sitemap/indexación)
      review   -> nuevas que pasaron la puerta y quedaron en revisión
      skipped  -> no se arman: faltan datos únicos, promesa absoluta, rechazada
      generated = len(pages) + len(review)
    `write=False` no toca disco (ni bandeja ni published)."""
    lc = _lang_conf(config)
    cats, locs = lc['categories'], lc['locations']
    if not cats or not locs:
        return {'project': project_id, 'generated': 0, 'reason': 'sin categories/locations',
                'pages': [], 'review': [], 'skipped': []}
    if langs is None:
        langs = config.get('languages', ['es'])
    cap = max_pages if max_pages is not None else lc['max_pages']

    published, review, skipped = [], [], []

    def result(capped=False):
        out = {'project': project_id, 'generated': len(published) + len(review),
               'published': len(published), 'queued': len(review),
               'pages': published, 'review': review, 'skipped': skipped,
               'min_unique_facts': lc['min_unique_facts']}
        if capped:
            out['capped'] = True
        return out

    for lang in langs:
        for cat, loc in combos(cats, locs):
            page = build_page(config, cat, loc, lang)
            gate = evaluate_programmatic(page, lc['min_unique_facts'])
            entry = _manifest_entry(page)
            already = _published_path(out_root, project_id, page).exists()
            if not gate['passed']:
                skipped.append(dict(entry, reasons=gate['reasons'],
                                    ya_publicada=already,
                                    unique_facts=gate['unique_facts']))
                continue
            if already:
                published.append(entry)
            elif _rejected_same(project_id, page, content_root):
                skipped.append(dict(entry, reasons=['rechazada en revisión con estos mismos datos']))
                continue
            else:
                if write:
                    queue_for_review(project_id, page, gate, content_root)
                review.append(dict(entry, held=held_key(lang, page['slug']),
                                   flags=gate['flags']))
            if cap and len(published) + len(review) >= cap:
                return result(capped=True)
    return result()


if __name__ == "__main__":
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp(prefix='prog_'))
    try:
        out_root, cr = tmp / 'published', tmp / 'content'
        cat_f = ['El agente de Facturas cruza cada factura PPD con sus complementos de pago.',
                 'Marca descuadres y facturas duplicadas antes del cierre del mes.']
        cfg = {
            'name': 'TuIAlista', 'domain': 'tuialista.com',
            'concept': 'El papeleo de tu negocio, hecho en tu computadora, sin aprender IA',
            'languages': ['es', 'en'],
            'theme': {'primary': '#e8821e'},
            'landing': {'es': {'cta_link': 'https://tuialista.com/catalogo/',
                               'subtitle': 'El papeleo de tu negocio, hecho en tu computadora.',
                               'privacy': 'Tus archivos no salen de tu computadora. La IA en la nube solo si tú la prendes.',
                               'features': [{'title': 'Quién te debe', 'description': 'Ve qué clientes te deben.'}]}},
            'prospecting': {'categories': ['despacho contable', 'asesoría fiscal'],
                            'locations': ['Guadalajara', 'Monterrey']},
            'programmatic': {'min_unique_facts': 3, 'facts': {
                'by_category': {'despacho contable': {'es': cat_f}},
                'by_location': {'Guadalajara': {'es': ['Dato verificable propio de Guadalajara (fuente oficial).']}},
            }},
        }
        # 1) 2 giros x 2 ciudades x 2 idiomas = 8 combinaciones; solo UNA tiene
        #    datos únicos suficientes (despacho contable × Guadalajara × es)
        out = generate('demo', cfg, out_root=out_root, content_root=cr)
        print('en revisión:', out['queued'], '| sin datos:', len(out['skipped']), '| publicadas:', out['published'])
        assert out['queued'] == 1 and out['published'] == 0 and len(out['skipped']) == 7, out
        assert out['pages'] == [], 'nada se publica sin aprobación'
        assert out['review'][0]['held'] == 'lp-es-despacho-contable-guadalajara'
        assert any('datos únicos insuficientes' in r for s in out['skipped'] for r in s['reasons'])
        # NO se escribió nada en published/; sí en la bandeja con review_required
        assert not list(out_root.rglob('*.html')), 'no auto-publica'
        held = cr / 'demo' / '_held' / 'lp-es-despacho-contable-guadalajara.json'
        rec = json.loads(held.read_text(encoding='utf-8'))
        assert rec['kind'] == 'programmatic' and rec['review_required'] is True
        assert rec['gate']['decision'] == 'hold_review' and rec['gate']['unique_facts'] == 3

        # 2) slug, idioma y copy sin promesas absolutas; privacidad exacta de la marca
        p = build_page(cfg, 'despacho contable', 'Guadalajara', 'es')
        assert p['slug'] == 'despacho-contable-guadalajara' and p['language'] == 'es'
        assert 'Guadalajara' in p['title'] and p['canonical'].endswith('/es/lp/despacho-contable-guadalajara/')
        assert cfg['landing']['es']['privacy'] in p['bullets']
        html = render_html(cfg, p)
        assert 'canonical' in html and 'complementos de pago' in html and 'tuialista.com/catalogo' in html
        assert '100%' not in html and 'nunca salen' not in html.lower()
        assert '<script' not in render_html(cfg, dict(p, intro='<script>x</script>')), 'escapa HTML'
        pe = build_page(cfg, 'asesoría fiscal', 'Monterrey', 'en')
        assert pe['cta_text'] == 'See how it works' and 'Monterrey' in pe['h1']

        # 3) idempotente: correr otra vez no duplica ni publica
        again = generate('demo', cfg, out_root=out_root, content_root=cr)
        assert again['queued'] == 1 and len(list((cr / 'demo' / '_held').glob('*.json'))) == 1

        # 4) ya aprobada (HTML existe) -> se reporta en pages para indexar, no se re-encola
        publish_page('demo', cfg, p, out_root=out_root)
        held.unlink()
        after = generate('demo', cfg, out_root=out_root, content_root=cr)
        assert after['published'] == 1 and after['queued'] == 0
        assert after['pages'][0]['url'] == p['canonical']

        # 5) rechazada con los mismos datos -> no se vuelve a encolar; con datos nuevos, sí
        (out_root / 'demo' / 'es' / 'lp' / 'despacho-contable-guadalajara.html').unlink()
        rej = cr / 'demo' / '_rejected'
        rej.mkdir(parents=True)
        (rej / 'lp-es-despacho-contable-guadalajara.json').write_text(json.dumps(
            {'facts_signature': facts_signature(p['facts'])}), encoding='utf-8')
        r1 = generate('demo', cfg, out_root=out_root, content_root=cr)
        assert r1['queued'] == 0 and any('rechazada' in r for s in r1['skipped'] for r in s['reasons'])
        cfg2 = json.loads(json.dumps(cfg))
        cfg2['programmatic']['facts']['by_location']['Guadalajara']['es'].append(
            'Otro dato verificable de Guadalajara, distinto al anterior.')
        assert generate('demo', cfg2, out_root=out_root, content_root=cr)['queued'] == 1

        # 6) tope (cap) y write=False
        cfg3 = json.loads(json.dumps(cfg))
        cfg3['programmatic']['facts']['by_location']['Monterrey'] = {
            'es': ['Dato verificable propio de Monterrey (fuente oficial).']}
        dry = generate('demo3', cfg3, out_root=out_root, content_root=cr, write=False)
        assert dry['queued'] == 2 and not (cr / 'demo3').exists()
        capped = generate('demo4', cfg3, out_root=out_root, content_root=cr, max_pages=1, write=False)
        assert capped['generated'] == 1 and capped.get('capped')

        # 7) sin categories -> no genera, no rompe
        empty = generate('x', {'languages': ['es']}, out_root=out_root, content_root=cr)
        assert empty['generated'] == 0 and 'reason' in empty
        print('OK: SEO programático (datos únicos mínimos, a revisión y no auto-publica, '
              'idempotente, aprobadas -> indexación, rechazadas no se re-encolan, cap)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
