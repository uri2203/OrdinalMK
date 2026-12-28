"""
OrdinalMK — Crecimiento: kit de lanzamiento por proyecto.

Genera los textos listos para copiar y pegar (Edgar los sube él mismo; aquí
no se abre ninguna cuenta ni se publica nada):
  - Product Hunt: tagline (<= 60), descripción (<= 260), primer comentario
    del creador, textos de la galería y temas.
  - Directorios: G2, Capterra, GetApp, AlternativeTo, SaaSHub (descripción
    corta y larga en inglés y español, categorías, precio). Para Yayika (app
    de consumo) G2/Capterra/GetApp no aplican.
  - Tiendas de apps (Yayika): título y subtítulo (<= 30), palabras clave
    (<= 100, App Store) y descripción corta (<= 80, Google Play) por idioma.
  - Checklist con fechas ligada a las fechas de lanzamiento de growth.yaml.

Los límites de Product Hunt y de las tiendas se revisan en las pruebas. Para
directorios usamos límites propios conservadores (corta <= 80, larga <= 750):
revisa el formulario de cada uno al subir.

Salida: estrategia/lanzamiento/<proyecto>/*.md
Todo lo que dice cada texto sale de projects.yaml / growth.yaml: sin cifras
de usuarios, testimonios, escasez ni promesas.
"""

import sys
from datetime import date, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.growth.settings import growth_config, is_unset

OUT_DIR = REPO_ROOT / "estrategia" / "lanzamiento"
LIMITS = {'ph_tagline': 60, 'ph_description': 260, 'dir_short': 80, 'dir_long': 750,
          'aso_title': 30, 'aso_subtitle': 30, 'aso_keywords': 100, 'play_short': 80}

PRODUCT_HUNT = {
    'tuialista': {
        'tagline': 'Paperwork agents that run on your own computer',
        'description': ("Ready-made agents for small-business paperwork: who owes you, monthly invoices, "
                        "payment receipts, contracts and Excel. No AI to learn. Your files don't leave your "
                        "computer; cloud AI only if you turn it on. From $19/agent/month, 7-day trial."),
        'topics': ['Productivity', 'Fintech', 'Artificial Intelligence', 'SaaS'],
        'first_comment': (
            "Hi Product Hunt! I'm Edgar, the solo developer behind TuIAlista.\n\n"
            "Small businesses lose hours every month on the same paperwork: figuring out who still owes them, "
            "checking the month's invoices, matching payment receipts, drafting contracts, cleaning up Excel. "
            "Most AI tools ask them to learn prompts first. TuIAlista goes the other way: each agent does one "
            "concrete task, on your own computer.\n\n"
            "- Your files don't leave your computer. Cloud AI only if you turn it on.\n"
            "- You pay per agent (from $19/month) and only for the ones you use. 7-day trial.\n"
            "- Available in Spanish, English, Portuguese, French, German and Italian.\n\n"
            "Want to try something right now without installing anything? The free \"Who owes you\" tool is at "
            "tuialista.com/herramientas/quien-te-debe/\n\n"
            "I'd love honest feedback, especially on what task you'd want an agent for next."),
        'gallery': ['Pick the agent for the task you need done',
                    'Who owes you: see which customers owe you and how much',
                    "Check this month's invoices and match them with payment receipts",
                    "Your files don't leave your computer; cloud AI only if you turn it on",
                    'Pay per agent, from $19/month, with a 7-day trial'],
    },
    'lastmile': {
        'tagline': 'Your own branded delivery platform, flat monthly price',
        'description': ("White-label delivery software: routing, real-time tracking your customers see under "
                        "your brand, and Mexico-ready CFDI 4.0 invoicing with OXXO/SPEI payments. Flat monthly "
                        "price, no per-delivery commission."),
        'topics': ['Logistics', 'SaaS', 'E-Commerce', 'Delivery'],
        'first_comment': (
            "Hi Product Hunt! I'm Edgar, the solo developer behind Last-Mile.\n\n"
            "Delivery companies and businesses with their own fleet often pay a commission on every delivery to "
            "third-party platforms, and their customers see the middleman's brand instead of theirs. Last-Mile "
            "is the opposite: your brand, a flat monthly price, and no per-delivery commission.\n\n"
            "- Routing and real-time tracking for your customers, under your brand.\n"
            "- Built for Mexico: CFDI 4.0 invoicing with Carta Porte, OXXO and SPEI payments.\n"
            "- Plans at MXN 999, 2,499 and 5,999 per month.\n\n"
            "I'd love honest feedback from anyone running deliveries: what would make you switch?"),
        'gallery': ['Your company, your brand: set up name, logo and colors',
                    'Plan routes and assign deliveries to your drivers',
                    'Customers track their delivery on a page with your brand',
                    'CFDI 4.0 with Carta Porte, plus OXXO and SPEI payments (Mexico)',
                    'Flat monthly price, no per-delivery commission'],
    },
    'yayika': {
        'tagline': 'Plan your work week around your cycle, money and voice',
        'description': ("Yayika is the app for women who work or run a business: plan your week around your "
                        "cycle phase, get your money in order and get ready to negotiate, with a community. "
                        "Your cycle data is yours. In 5 languages, from MX$179/month."),
        'topics': ['Productivity', 'Health & Fitness', 'Personal Finance', 'Wellness'],
        'first_comment': (
            "Hi Product Hunt! I'm Edgar, the founder of Yayika.\n\n"
            "Most planners assume every day of the month has the same energy. Yayika helps women who work or run "
            "a business plan each week around their cycle phase, and puts two things next to it that usually live "
            "in separate apps: getting your money in order and preparing to negotiate (a raise, your rates, a deal).\n\n"
            "- Your cycle data is yours.\n"
            "- In Spanish, English, Portuguese, French and German.\n"
            "- Memberships from MX$179/month. There's a free phase calculator on the site.\n\n"
            "I'd really value honest feedback on what helps and what doesn't."),
        'gallery': ['Plan your week around your cycle phase',
                    'Know when to create, when to sell and when to slow down',
                    'Get your personal and business money in order',
                    'Prepare to ask for a raise or charge what you are worth',
                    'Your cycle data is yours'],
    },
}

DIRECTORY = {
    'tuialista': {
        'directories': ['G2', 'Capterra', 'GetApp', 'AlternativeTo', 'SaaSHub'],
        'categories': ['Invoice Management', 'Accounts Receivable', 'Document Automation', 'AI Agents'],
        'en': {'short': 'Paperwork agents for small businesses that run on your computer',
               'long': ("TuIAlista gives small and mid-sized businesses ready-made agents for everyday paperwork, "
                        "without having to learn AI: see who owes you and how much, check the month's XML invoices, "
                        "match deferred-payment invoices with their payment receipts, draft contracts and clean up Excel. "
                        "Each agent does one concrete task and you only pay for the ones you use (monthly license per "
                        "agent from USD 19, 7-day trial, cancel anytime from your portal). Your files don't leave your "
                        "computer; cloud AI only if you turn it on. Available in Spanish, English, Portuguese, French, "
                        "German and Italian.")},
        'es': {'short': 'Agentes que hacen el papeleo de tu negocio en tu computadora',
               'long': ("TuIAlista le da a negocios pequeños y medianos agentes listos para el papeleo de todos los días, "
                        "sin aprender IA: ve quién te debe y cuánto, revisa las facturas XML del mes, cruza cada factura PPD "
                        "con sus complementos de pago, arma contratos y ordena tu Excel. Cada agente hace una tarea concreta "
                        "y solo pagas los que usas (licencia mensual por agente desde 19 USD, 7 días de prueba, cancelas "
                        "cuando quieras desde tu portal). Tus archivos no salen de tu computadora. La IA en la nube solo si "
                        "tú la prendes. En español, inglés, portugués, francés, alemán e italiano.")},
        'pricing': 'Monthly license per agent from USD 19; 7-day trial.',
    },
    'lastmile': {
        'directories': ['G2', 'Capterra', 'GetApp', 'AlternativeTo', 'SaaSHub'],
        'categories': ['Delivery Management', 'Route Planning', 'Last Mile Delivery', 'Courier Software'],
        'en': {'short': 'White-label delivery platform with a flat price and no commission',
               'long': ("Last-Mile is a delivery platform under your company's own brand. Plan routes, assign deliveries "
                        "to your drivers and give your customers real-time tracking on a page with your name, not a "
                        "middleman's. Built for Mexico: CFDI 4.0 invoicing with Carta Porte and OXXO and SPEI payments. "
                        "Flat monthly price (MXN 999, 2,499 or 5,999) with no per-delivery commission. For courier and "
                        "parcel companies and businesses with their own delivery fleet.")},
        'es': {'short': 'Tu propia plataforma de reparto con tu marca, sin comisión por envío',
               'long': ("Last-Mile es la plataforma de reparto con la marca de tu empresa. Organiza rutas, asigna entregas "
                        "a tus repartidores y dale a tus clientes rastreo en tiempo real en una página con tu nombre, no "
                        "con el de un intermediario. Hecha para México: facturación CFDI 4.0 con Carta Porte y cobros por "
                        "OXXO y SPEI. Precio fijo al mes (999, 2,499 o 5,999 MXN), sin comisión por envío. Para empresas "
                        "de mensajería y paquetería y negocios con flota propia.")},
        'pricing': 'Flat monthly plans: MXN 999, 2,499, 5,999; no per-delivery commission.',
    },
    'yayika': {
        'directories': ['AlternativeTo', 'SaaSHub'],
        'not_applicable': 'G2, Capterra y GetApp son directorios de software para empresas; Yayika es una app de consumo.',
        'categories': ['Period Tracker', 'Productivity', 'Personal Finance'],
        'en': {'short': 'Plan your work week around your cycle, plus money and negotiation',
               'long': ("Yayika is the app for women who work or run a business. Plan your week around your cycle phase "
                        "(when to create, when to sell, when to slow down), get your personal and business money in order, "
                        "and prepare to ask for a raise or charge what you're worth, with a community of women who work "
                        "like you. Your cycle data is yours. In Spanish, English, Portuguese, French and German. "
                        "Memberships at MXN 179, 349 and 549 per month.")},
        'es': {'short': 'Planea tu semana según tu ciclo, ordena tu dinero y negocia',
               'long': ("Yayika es la app para mujeres que trabajan o tienen negocio. Planea tu semana según la fase de tu "
                        "ciclo (cuándo crear, cuándo vender, cuándo bajar el ritmo), ordena tu dinero personal y el de tu "
                        "negocio, y prepárate para pedir un aumento o cobrar lo justo, con una comunidad de mujeres que "
                        "trabajan como tú. Tus datos de ciclo son tuyos. En español, inglés, portugués, francés y alemán. "
                        "Membresías de 179, 349 y 549 MXN al mes.")},
        'pricing': 'Memberships: MXN 179, 349 and 549 per month.',
    },
}

# Yayika en tiendas (App Store: título/subtítulo 30, keywords 100; Play: corta 80)
ASO = {
    'es': {'title': 'Yayika: ciclo, dinero y voz', 'subtitle': 'Planea tu semana con tu ciclo',
           'keywords': 'productividad,ciclo menstrual,fases,finanzas,dinero,negociar,aumento,mujeres,emprender',
           'play_short': 'Planea tu semana según tu ciclo, ordena tu dinero y prepárate para negociar.'},
    'en': {'title': 'Yayika: Cycle, Money & Voice', 'subtitle': 'Plan your week by your cycle',
           'keywords': 'cycle syncing,period,productivity,planner,finance,budget,negotiation,raise,women,career',
           'play_short': 'Plan your week around your cycle, sort your money and get ready to negotiate.'},
    'pt': {'title': 'Yayika: ciclo, dinheiro e voz', 'subtitle': 'Planeje a semana pelo ciclo',
           'keywords': 'produtividade,ciclo menstrual,fases,finanças,dinheiro,negociar,aumento,mulheres,carreira',
           'play_short': 'Planeje a semana pelo seu ciclo, organize o dinheiro e prepare-se para negociar.'},
    'fr': {'title': 'Yayika : cycle, argent, voix', 'subtitle': 'Votre semaine selon le cycle',
           'keywords': 'cycle menstruel,productivité,planning,finances,budget,négocier,augmentation,femmes',
           'play_short': 'Planifiez votre semaine selon votre cycle, gérez votre argent, osez négocier.'},
    'de': {'title': 'Yayika: Zyklus, Geld, Stimme', 'subtitle': 'Plane deine Woche nach Zyklus',
           'keywords': 'Zyklus,Periode,Produktivität,Planer,Finanzen,Budget,Verhandeln,Gehalt,Frauen,Karriere',
           'play_short': 'Plane deine Woche nach deinem Zyklus, ordne dein Geld, verhandle sicher.'},
}


def check_limits(project_id: str) -> list:
    """Errores de longitud (lista vacía = todo dentro de límites)."""
    errs = []
    ph = PRODUCT_HUNT.get(project_id) or {}
    if len(ph.get('tagline', '')) > LIMITS['ph_tagline']:
        errs.append(f"tagline {len(ph['tagline'])} > {LIMITS['ph_tagline']}")
    if len(ph.get('description', '')) > LIMITS['ph_description']:
        errs.append(f"descripción PH {len(ph['description'])} > {LIMITS['ph_description']}")
    d = DIRECTORY.get(project_id) or {}
    for lang in ('en', 'es'):
        if len((d.get(lang) or {}).get('short', '')) > LIMITS['dir_short']:
            errs.append(f"directorio corta {lang} > {LIMITS['dir_short']}")
        if len((d.get(lang) or {}).get('long', '')) > LIMITS['dir_long']:
            errs.append(f"directorio larga {lang} > {LIMITS['dir_long']}")
    if project_id == 'yayika':
        for lang, a in ASO.items():
            for k, lim in (('title', 'aso_title'), ('subtitle', 'aso_subtitle'),
                           ('keywords', 'aso_keywords'), ('play_short', 'play_short')):
                if len(a[k]) > LIMITS[lim]:
                    errs.append(f"ASO {lang} {k} {len(a[k])} > {LIMITS[lim]}")
            if ', ' in a['keywords']:
                errs.append(f'ASO {lang}: keywords sin espacios tras la coma (ahorra caracteres)')
    return errs


def _d(s):
    return None if is_unset(s) else date.fromisoformat(str(s))


def checklist(project_id: str, gcfg: dict = None) -> list:
    """[(fecha o 'T-n', tarea)] ligada a las fechas de lanzamiento."""
    gcfg = gcfg if gcfg is not None else growth_config(project_id)
    L = gcfg.get('launch') or {}
    if project_id == 'tuialista':
        t0 = _d(L.get('date'))
        rel = [(-21, 'Crear perfiles en G2, Capterra, GetApp, AlternativeTo y SaaSHub con estrategia/lanzamiento/tuialista/directorios.md (tú abres las cuentas).'),
               (-14, 'Pegar las URLs de G2 y Capterra en config/growth.yaml -> review_links (sin eso no se piden reseñas).'),
               (-14, 'Crear la página "coming soon" en Product Hunt con product-hunt.md.'),
               (-10, 'Doble opt-in en el registro del portal y links.unsubscribe / confirm_optin / portal / first_recipe en growth.yaml.'),
               (-7, 'Supabase con sql/growth.sql; lifecycle.enabled: true (solo encola borradores).'),
               (-5, 'Confirmar términos de afiliados (cookie_days, payout, apply_url) y regenerar kits: python scripts/growth.py docs'),
               (-3, 'Capturas para la galería de Product Hunt (5 textos en product-hunt.md).'),
               (-1, 'Programar el lanzamiento en Product Hunt para las 00:01 hora del Pacífico.'),
               (0, 'Día de lanzamiento: responder cada comentario en Product Hunt; compartir en tus redes.'),
               (7, 'Revisar reports/growth/tuialista-*.md (North Star) y el experimento del empujón D3.'),
               (14, 'Primeras solicitudes de reseña (salen solas a la cola a los 14 días del primer pago).')]
        return [((t0 + timedelta(days=n)).isoformat() if t0 else f"T{n:+d}", txt) for n, txt in rel]
    if project_id == 'lastmile':
        p, mx, w = _d(L.get('pilot')), _d(L.get('mx')), _d(L.get('world'))
        items = []
        if p:
            items += [((p - timedelta(days=7)).isoformat(), 'Guías del piloto publicadas y sus URLs en growth.yaml -> links.help_* ; links.unsubscribe y confirm_optin.'),
                      ((p - timedelta(days=3)).isoformat(), 'Supabase con sql/growth.sql; doble opt-in en el alta del piloto.'),
                      (p.isoformat(), 'Arranca el programa piloto: lifecycle.enabled: true (journey del piloto, solo encola).'),
                      ((p + timedelta(days=14)).isoformat(), 'Revisar quién ya hizo su primer envío (North Star) y el experimento del empujón D3.')]
        if mx:
            items += [((mx - timedelta(days=7)).isoformat(), 'Perfiles en Capterra/GetApp en español y AlternativeTo/SaaSHub (directorios.md).'),
                      ((mx - timedelta(days=5)).isoformat(), 'Aprobar en la bandeja de revisión las comparaciones con Onfleet y Shipday (scripts/review.py).'),
                      (mx.isoformat(), 'Lanzamiento en México.'),
                      ((mx + timedelta(days=7)).isoformat(), 'Decidir términos del programa de socios (growth.yaml -> affiliate) y regenerar kits.')]
        if w:
            items += [((w - timedelta(days=14)).isoformat(), 'Página "coming soon" en Product Hunt; perfiles de G2 y Capterra en inglés.'),
                      ((w - timedelta(days=1)).isoformat(), 'Programar Product Hunt para las 00:01 hora del Pacífico.'),
                      (w.isoformat(), 'Lanzamiento mundial y Product Hunt: responder cada comentario.'),
                      ((w + timedelta(days=30)).isoformat(), 'Revisar la cola de correo: las solicitudes de reseña salen solas a los 30 días del primer pago de cada cliente.')]
        return items
    if project_id == 'yayika':
        w1, w2, st = _d(L.get('web_wave1')), _d(L.get('web_wave2')), _d(L.get('app_stores'))
        items = []
        if w1:
            items += [((w1 - timedelta(days=14)).isoformat(), 'links.app / unsubscribe / confirm_optin en growth.yaml; doble opt-in en el alta de fundadoras.'),
                      ((w1 - timedelta(days=10)).isoformat(), 'Supabase con sql/growth.sql; lifecycle.enabled: true (journey de fundadoras, solo encola).'),
                      ((w1 - timedelta(days=7)).isoformat(), 'Página "coming soon" en Product Hunt; perfiles en AlternativeTo y SaaSHub.'),
                      ((w1 - timedelta(days=5)).isoformat(), 'Aprobar en revisión las comparaciones con MyFlo.'),
                      (w1.isoformat(), 'Lanzamiento web (MX, US, CA, CH, AU) y Product Hunt.'),
                      ((w1 + timedelta(days=7)).isoformat(), 'Definir términos de "Gana con Yayika" y la recompensa de referidas; regenerar kits.')]
        if w2:
            items += [(w2.isoformat(), 'Lanzamiento web (UE, GB, CO, CL, PE).')]
        if st:
            items += [((st - timedelta(days=7)).isoformat(), 'Subir fichas de App Store y Google Play con aso.md (fecha de tiendas aproximada).'),
                      (st.isoformat(), 'Tiendas de apps (aprox.): agregar app_store / google_play en review_links.')]
        return items
    return []


def build(project_id: str, config: dict = None, gcfg: dict = None) -> dict:
    """Devuelve {nombre_archivo: markdown}."""
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    brand = (config or {}).get('name') or {'tuialista': 'TuIAlista', 'lastmile': 'Last-Mile',
                                           'yayika': 'Yayika'}.get(project_id, project_id)
    files = {}
    ph = PRODUCT_HUNT[project_id]
    files['product-hunt.md'] = "\n".join([
        f"# {brand} — Product Hunt", '',
        '> Textos para copiar. Tú creas la página y lanzas; aquí no se publica nada.', '',
        f"**Tagline** ({len(ph['tagline'])}/{LIMITS['ph_tagline']}): {ph['tagline']}", '',
        f"**Descripción** ({len(ph['description'])}/{LIMITS['ph_description']}):", '', ph['description'], '',
        f"**Temas:** {', '.join(ph['topics'])}", '', '## Primer comentario (del creador)', '', ph['first_comment'], '',
        '## Galería (un texto por imagen)', ''] + [f"{i}. {g}" for i, g in enumerate(ph['gallery'], 1)] + [''])
    d = DIRECTORY[project_id]
    lines = [f"# {brand} — Directorios", '', '> Tú abres cada perfil. Límites propios conservadores: corta <= 80, larga <= 750; revisa el formulario de cada sitio.', '',
             f"**Directorios:** {', '.join(d['directories'])}", '']
    if d.get('not_applicable'):
        lines += [f"_{d['not_applicable']}_", '']
    lines += [f"**Categorías sugeridas:** {', '.join(d['categories'])}", '', f"**Precio:** {d['pricing']}", '']
    for lang, label in (('en', 'English'), ('es', 'Español')):
        lines += [f"## {label}", '', f"**Corta** ({len(d[lang]['short'])}): {d[lang]['short']}", '',
                  f"**Larga** ({len(d[lang]['long'])}):", '', d[lang]['long'], '']
    rl = gcfg.get('review_links') or {}
    lines += ['## Después de crear los perfiles', '',
              'Pega las URLs en `config/growth.yaml -> review_links` para que el correo de reseña '
              '(14/30 días después del primer pago) tenga a dónde mandar. Hoy: ' +
              (', '.join(f"{k}: {'pendiente' if is_unset(v) else v}" for k, v in rl.items()) or 'sin perfiles') + '.', '']
    files['directorios.md'] = "\n".join(lines)
    if project_id == 'yayika':
        al = [f"# {brand} — Fichas de tiendas (ASO)", '',
              '> App Store: título y subtítulo <= 30, palabras clave <= 100 (separadas por coma, sin espacios). '
              'Google Play: título <= 30, descripción corta <= 80. Fecha de tiendas aproximada.', '']
        for lang, a in ASO.items():
            al += [f"## {lang}", '', f"- Título ({len(a['title'])}): {a['title']}",
                   f"- Subtítulo ({len(a['subtitle'])}): {a['subtitle']}",
                   f"- Palabras clave ({len(a['keywords'])}): {a['keywords']}",
                   f"- Google Play, descripción corta ({len(a['play_short'])}): {a['play_short']}", '']
        files['aso.md'] = "\n".join(al)
    cl = checklist(project_id, gcfg)
    clines = [f"# {brand} — Checklist de lanzamiento", '']
    if project_id == 'tuialista' and is_unset((gcfg.get('launch') or {}).get('date')):
        clines += ['> Fecha de lanzamiento por confirmar (growth.yaml -> launch.date). Las tareas van en T-días.', '']
    clines += [f"- [ ] **{when}** — {task}" for when, task in cl] + ['']
    files['checklist.md'] = "\n".join(clines)
    return files


def write(project_id: str, config: dict = None, gcfg: dict = None, out_dir: Path = OUT_DIR) -> dict:
    errs = check_limits(project_id)
    if errs:
        return {'project': project_id, 'error': 'textos fuera de límite', 'problems': errs}
    files = build(project_id, config, gcfg)
    d = Path(out_dir) / project_id
    d.mkdir(parents=True, exist_ok=True)
    for name, md in files.items():
        (d / name).write_text(md, encoding='utf-8')
    return {'project': project_id, 'written': [str(d / n) for n in files]}


if __name__ == "__main__":
    import tempfile, shutil
    import re
    for pid in ('tuialista', 'lastmile', 'yayika'):
        assert not check_limits(pid), (pid, check_limits(pid))
        for g in PRODUCT_HUNT[pid]['gallery']:
            assert len(g) <= 80
        text = ' '.join([PRODUCT_HUNT[pid]['description'], PRODUCT_HUNT[pid]['first_comment']])
        assert not re.search(r'\b\d[\d,.]*\s*(users|customers|clientes|usuarios)\b', text, re.I), 'sin cifras de usuarios'
        assert not re.search(r'guarantee|100\s*%|never leave|limited time|only \d+ spots', text, re.I)
    assert set(ASO) == {'es', 'en', 'pt', 'fr', 'de'}, 'ASO en los 5 idiomas de Yayika'
    cl = checklist('lastmile', growth_config('lastmile'))
    assert ('2027-01-14' in [c[0] for c in cl]) and ('2027-03-09' in [c[0] for c in cl])
    ty = checklist('tuialista', {'launch': {'date': 'EDGAR decide'}})
    assert ty[0][0] == 'T-21' and checklist('tuialista', {'launch': {'date': '2027-02-16'}})[0][0] == '2027-01-26'
    yc = [c[0] for c in checklist('yayika', growth_config('yayika'))]
    assert '2027-02-01' in yc and '2027-03-15' in yc
    tmp = Path(tempfile.mkdtemp(prefix='launch_'))
    try:
        r = write('yayika', {'name': 'Yayika'}, growth_config('yayika'), out_dir=tmp)
        assert len(r['written']) == 4 and (tmp / 'yayika' / 'aso.md').exists()
        assert 'G2, Capterra y GetApp' in (tmp / 'yayika' / 'directorios.md').read_text(encoding='utf-8')
        r2 = write('tuialista', {'name': 'TuIAlista'}, {'launch': {'date': 'EDGAR decide'}, 'review_links': {}}, out_dir=tmp)
        assert len(r2['written']) == 3
        assert 'por confirmar' in (tmp / 'tuialista' / 'checklist.md').read_text(encoding='utf-8')
        print('OK: kit de lanzamiento (Product Hunt <= 60/260, directorios, ASO Yayika en 5 idiomas '
              'dentro de límites, checklist con fechas reales, sin cifras ni promesas)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
