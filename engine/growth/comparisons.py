"""
OrdinalMK — Crecimiento: páginas "alternativa a X" y "{marca} vs X", con fuentes.

Quien busca "alternativa a Onfleet" ya está decidido a comprar algo: es de las
búsquedas que más convierten. Pero una comparación con un dato falso del
competidor es un riesgo legal y de reputación. Por eso, mismo flujo que el SEO
programático (engine/seo/programmatic.py + engine/quality/gate.py):

  1) Cada dato del competidor vive en FACTS con su URL de fuente (https) y
     su fecha (as_of). Sin fuente o sin fecha, o con fecha más vieja que
     `comparison_max_fact_age_days` (180 por defecto), la página se BLOQUEA.
  2) La página solo dice lo que dicen esos datos (y los nuestros, que salen
     de projects.yaml). Cada línea de "cuándo conviene cada uno" apunta a los
     datos que la respaldan; si uno falla, se bloquea.
  3) Las que pasan NO se publican: van a la bandeja de revisión
     (content/<proyecto>/_held/cmp-<idioma>-<slug>.json, kind 'comparison')
     y solo se escriben en published/<p>/<idioma>/lp/ cuando un humano las
     aprueba (scripts/review.py approve o el panel).
  4) Se bloquean promesas absolutas y texto de relleno (mismas reglas que la
     puerta de calidad).

Para agregar un competidor: agrega sus datos a FACTS (con fuente y fecha) y
su entrada en COMPETITORS. Sin datos verificables, no hay página.
"""

import json
import re
import sys
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.quality.gate import ABSOLUTE_CLAIMS, PLACEHOLDER
from engine.growth.settings import growth_config

PUBLISHED_ROOT = REPO_ROOT / "published"
CONTENT_ROOT = REPO_ROOT / "content"
DEFAULT_MAX_AGE_DAYS = 180

# ── Datos del competidor: SIEMPRE con fuente y fecha ─────────────────────
FACTS = {
    'onfleet_entry': {
        'competitor': 'Onfleet', 'source_url': 'https://onfleet.com/pricing', 'as_of': '2026-12',
        'text': {'es': 'Onfleet publica su plan de entrada desde 619 USD al mes, con 2,500 tareas incluidas.',
                 'en': 'Onfleet lists its entry plan from USD 619 per month, with 2,500 tasks included.',
                 'pt': 'A Onfleet anuncia seu plano de entrada a partir de 619 USD por mês, com 2.500 tarefas incluídas.'}},
    'onfleet_scale': {
        'competitor': 'Onfleet', 'source_url': 'https://onfleet.com/pricing', 'as_of': '2026-12',
        'text': {'es': 'El plan Scale de Onfleet parte de 1,349 USD al mes.',
                 'en': "Onfleet's Scale plan starts at USD 1,349 per month.",
                 'pt': 'O plano Scale da Onfleet começa em 1.349 USD por mês.'}},
    'onfleet_enterprise': {
        'competitor': 'Onfleet', 'source_url': 'https://onfleet.com/pricing', 'as_of': '2026-12',
        'text': {'es': 'El plan Enterprise de Onfleet suele empezar en 3,099 USD al mes.',
                 'en': "Onfleet's Enterprise plan typically starts at USD 3,099 per month.",
                 'pt': 'O plano Enterprise da Onfleet costuma começar em 3.099 USD por mês.'}},
    'shipday_free': {
        'competitor': 'Shipday', 'source_url': 'https://shipday.com/pricing', 'as_of': '2026-12',
        'text': {'es': 'Shipday tiene un plan Basic gratuito para hasta 300 pedidos al mes.',
                 'en': 'Shipday has a free Basic plan for up to 300 orders per month.',
                 'pt': 'A Shipday tem um plano Basic gratuito para até 300 pedidos por mês.'}},
    'shipday_branded': {
        'competitor': 'Shipday', 'source_url': 'https://shipday.com/pricing', 'as_of': '2026-12',
        'text': {'es': 'El plan Branded Elite de Shipday parte de 99 USD al mes.',
                 'en': "Shipday's Branded Elite plan starts at USD 99 per month.",
                 'pt': 'O plano Branded Elite da Shipday começa em 99 USD por mês.'}},
    'myflo_price': {
        'competitor': 'MyFlo', 'source_url': 'https://apps.apple.com/us/app/-/id1152657123', 'as_of': '2026-11',
        'text': {'es': 'La membresía Cycle Syncing de MyFlo cuesta 28 USD al mes o 279.99 USD al año.',
                 'en': "MyFlo's Cycle Syncing membership costs USD 28 per month or USD 279.99 per year.",
                 'pt': 'A assinatura Cycle Syncing do MyFlo custa 28 USD por mês ou 279,99 USD por ano.',
                 'fr': "L'abonnement Cycle Syncing de MyFlo coûte 28 USD par mois ou 279,99 USD par an.",
                 'de': 'Die Cycle-Syncing-Mitgliedschaft von MyFlo kostet 28 USD im Monat oder 279,99 USD im Jahr.'}},
    'myflo_lang': {
        'competitor': 'MyFlo', 'source_url': 'https://apps.apple.com/us/app/-/id1152657123', 'as_of': '2026-11',
        'text': {'es': 'La ficha de MyFlo en la App Store está en inglés.',
                 'en': "MyFlo's App Store listing is in English.",
                 'pt': 'A página do MyFlo na App Store está em inglês.',
                 'fr': "La fiche de MyFlo sur l'App Store est en anglais.",
                 'de': 'Der App-Store-Eintrag von MyFlo ist auf Englisch.'}},
    # EDGAR: el brief no trae fecha de consulta de AnythingLLM. Verifica el
    # repositorio y pon as_of (AAAA-MM): hasta entonces la página se bloquea.
    'anythingllm_free': {
        'competitor': 'AnythingLLM', 'source_url': 'https://github.com/mintplex-labs/anything-llm', 'as_of': '',
        'text': {'es': 'AnythingLLM es gratuito y de código abierto.',
                 'en': 'AnythingLLM is free and open source.',
                 'pt': 'O AnythingLLM é gratuito e de código aberto.',
                 'fr': 'AnythingLLM est gratuit et open source.',
                 'de': 'AnythingLLM ist kostenlos und Open Source.',
                 'it': 'AnythingLLM è gratuito e open source.'}},
    'anythingllm_setup': {
        'competitor': 'AnythingLLM', 'source_url': 'https://github.com/mintplex-labs/anything-llm', 'as_of': '',
        'text': {'es': 'AnythingLLM es un chat local que tú instalas y configuras (modelo y documentos).',
                 'en': 'AnythingLLM is a local chat app that you install and configure yourself (model and documents).',
                 'pt': 'O AnythingLLM é um chat local que você instala e configura (modelo e documentos).',
                 'fr': 'AnythingLLM est un chat local que vous installez et configurez vous-même (modèle et documents).',
                 'de': 'AnythingLLM ist ein lokaler Chat, den du selbst installierst und einrichtest (Modell und Dokumente).',
                 'it': 'AnythingLLM è una chat locale che installi e configuri tu (modello e documenti).'}},
}

# ── Nuestros datos (salen de projects.yaml; {p0} {p1} {p2} = precios) ─────
OWN = {
    'lastmile': {
        'own_price': {'es': '{brand}: mensualidad fija de {p0}, {p1} o {p2} MXN, sin comisión por envío.',
                      'en': '{brand}: flat monthly fee of MXN {p0}, {p1} or {p2}, with no per-delivery commission.',
                      'pt': '{brand}: mensalidade fixa de {p0}, {p1} ou {p2} MXN, sem comissão por entrega.'},
        'own_brand': {'es': 'Tus clientes ven la marca de tu empresa, no la de un intermediario.',
                      'en': "Your customers see your company's brand, not a middleman's.",
                      'pt': 'Seus clientes veem a marca da sua empresa, não a de um intermediário.'},
        'own_mx': {'es': 'Facturación CFDI 4.0 con Carta Porte y cobros por OXXO y SPEI.',
                   'en': 'CFDI 4.0 invoicing with Carta Porte, plus OXXO and SPEI payments (Mexico).',
                   'pt': 'Faturamento CFDI 4.0 com Carta Porte e cobranças por OXXO e SPEI (México).'},
    },
    'yayika': {
        'own_price': {'es': '{brand}: membresías de {p0}, {p1} y {p2} MXN al mes.',
                      'en': '{brand}: memberships at MXN {p0}, {p1} and {p2} per month.',
                      'pt': '{brand}: assinaturas de {p0}, {p1} e {p2} MXN por mês.',
                      'fr': '{brand} : abonnements à {p0}, {p1} et {p2} MXN par mois.',
                      'de': '{brand}: Mitgliedschaften für {p0}, {p1} und {p2} MXN im Monat.'},
        'own_scope': {'es': 'Junta tres cosas: planear tu semana según tu ciclo, ordenar tu dinero y prepararte para negociar.',
                      'en': 'It brings three things together: planning your week around your cycle, sorting your money and preparing to negotiate.',
                      'pt': 'Junta três coisas: planejar a semana pelo ciclo, organizar o dinheiro e se preparar para negociar.',
                      'fr': "Elle réunit trois choses : planifier votre semaine selon votre cycle, gérer votre argent et vous préparer à négocier.",
                      'de': 'Sie verbindet drei Dinge: die Woche nach deinem Zyklus planen, dein Geld ordnen und dich aufs Verhandeln vorbereiten.'},
        'own_langs': {'es': 'Disponible en español, inglés, portugués, francés y alemán.',
                      'en': 'Available in Spanish, English, Portuguese, French and German.',
                      'pt': 'Disponível em espanhol, inglês, português, francês e alemão.',
                      'fr': 'Disponible en espagnol, anglais, portugais, français et allemand.',
                      'de': 'Verfügbar auf Spanisch, Englisch, Portugiesisch, Französisch und Deutsch.'},
    },
    'tuialista': {
        'own_price': {'es': '{brand}: licencia mensual por agente desde {p0} USD, con 7 días de prueba.',
                      'en': '{brand}: monthly license per agent from USD {p0}, with a 7-day trial.',
                      'pt': '{brand}: licença mensal por agente a partir de {p0} USD, com 7 dias de teste.',
                      'fr': '{brand} : licence mensuelle par agent à partir de {p0} USD, avec 7 jours d\'essai.',
                      'de': '{brand}: monatliche Lizenz pro Agent ab {p0} USD, mit 7 Tagen Test.',
                      'it': '{brand}: licenza mensile per agente da {p0} USD, con 7 giorni di prova.'},
        'own_agents': {'es': 'Cada agente hace una tarea concreta del negocio (quién te debe, facturas del mes, contratos, Excel); no configuras modelos.',
                       'en': 'Each agent does one concrete business task (who owes you, monthly invoices, contracts, Excel); you don\'t configure models.',
                       'pt': 'Cada agente faz uma tarefa concreta do negócio (quem te deve, notas do mês, contratos, Excel); você não configura modelos.',
                       'fr': "Chaque agent fait une tâche précise (qui vous doit de l'argent, factures du mois, contrats, Excel) ; vous ne configurez aucun modèle.",
                       'de': 'Jeder Agent erledigt eine konkrete Aufgabe (wer dir Geld schuldet, Monatsrechnungen, Verträge, Excel); du richtest keine Modelle ein.',
                       'it': 'Ogni agente svolge un compito concreto (chi ti deve soldi, fatture del mese, contratti, Excel); non configuri modelli.'},
        'own_privacy': {'es': 'Tus archivos no salen de tu computadora. La IA en la nube solo si tú la prendes.',
                        'en': "Your files don't leave your computer. Cloud AI only if you turn it on.",
                        'pt': 'Seus arquivos não saem do seu computador. IA na nuvem só se você ligar.',
                        'fr': "Vos fichiers ne quittent pas votre ordinateur. L'IA dans le cloud seulement si vous l'activez.",
                        'de': 'Deine Dateien verlassen deinen Computer nicht. Cloud-KI nur, wenn du sie einschaltest.',
                        'it': "I tuoi file non escono dal tuo computer. L'IA nel cloud solo se la attivi tu."},
    },
}

# ── Competidores por proyecto: datos y "cuándo conviene" (con respaldo) ──
COMPETITORS = {
    'lastmile': [
        {'id': 'onfleet', 'name': 'Onfleet',
         'facts': ['onfleet_entry', 'onfleet_scale', 'onfleet_enterprise'],
         'own': ['own_price', 'own_brand', 'own_mx'],
         'fit': [
             {'facts': ['onfleet_entry'],
              'text': {'es': 'Onfleet cobra en dólares y su plan de entrada incluye 2,500 tareas al mes.',
                       'en': 'Onfleet charges in US dollars and its entry plan includes 2,500 tasks per month.',
                       'pt': 'A Onfleet cobra em dólares e seu plano de entrada inclui 2.500 tarefas por mês.'}},
             {'facts': ['own_price', 'own_mx'],
              'text': {'es': 'Si quieres una mensualidad fija en pesos, sin comisión por envío y con CFDI y Carta Porte, para eso está {brand}.',
                       'en': 'If you want a flat monthly fee in Mexican pesos, no per-delivery commission and CFDI with Carta Porte, that is what {brand} is for.',
                       'pt': 'Se você quer uma mensalidade fixa em pesos mexicanos, sem comissão por entrega e com CFDI e Carta Porte, é para isso que existe a {brand}.'}}]},
        {'id': 'shipday', 'name': 'Shipday',
         'facts': ['shipday_free', 'shipday_branded'],
         'own': ['own_price', 'own_brand', 'own_mx'],
         'fit': [
             {'facts': ['shipday_free', 'own_price'],
              'text': {'es': 'Si te basta un plan gratis y haces menos de 300 pedidos al mes, Shipday Basic no cuesta; {brand} no tiene plan gratuito.',
                       'en': "If a free plan is enough and you handle fewer than 300 orders a month, Shipday Basic costs nothing; {brand} has no free plan.",
                       'pt': 'Se um plano grátis basta e você faz menos de 300 pedidos por mês, o Shipday Basic não custa nada; a {brand} não tem plano gratuito.'}},
             {'facts': ['own_price', 'own_mx'],
              'text': {'es': 'Si necesitas facturar con CFDI y Carta Porte y pagar en pesos, {brand} está hecho para México.',
                       'en': 'If you need CFDI invoicing with Carta Porte and want to pay in Mexican pesos, {brand} is built for Mexico.',
                       'pt': 'Se você precisa faturar com CFDI e Carta Porte e pagar em pesos mexicanos, a {brand} foi feita para o México.'}}]},
    ],
    'yayika': [
        {'id': 'myflo', 'name': 'MyFlo', 'facts': ['myflo_price', 'myflo_lang'],
         'own': ['own_price', 'own_scope', 'own_langs'],
         'fit': [
             {'facts': ['myflo_price', 'myflo_lang'],
              'text': {'es': 'MyFlo vende una membresía de Cycle Syncing en dólares, con su ficha en inglés.',
                       'en': 'MyFlo sells a Cycle Syncing membership in US dollars, with its listing in English.',
                       'pt': 'O MyFlo vende uma assinatura de Cycle Syncing em dólares, com a página em inglês.',
                       'fr': "MyFlo vend un abonnement Cycle Syncing en dollars, avec une fiche en anglais.",
                       'de': 'MyFlo verkauft eine Cycle-Syncing-Mitgliedschaft in US-Dollar, mit einem Eintrag auf Englisch.'}},
             {'facts': ['own_scope', 'own_langs', 'own_price'],
              'text': {'es': 'Si además de tu ciclo quieres ordenar tu dinero y prepararte para negociar, en tu idioma y en pesos, {brand} junta las tres cosas.',
                       'en': 'If besides your cycle you want to sort your money and prepare to negotiate, in your language and priced in pesos, {brand} brings all three together.',
                       'pt': 'Se além do ciclo você quer organizar o dinheiro e se preparar para negociar, no seu idioma e em pesos, o {brand} junta as três coisas.',
                       'fr': "Si, en plus de votre cycle, vous voulez gérer votre argent et vous préparer à négocier, dans votre langue et en pesos, {brand} réunit les trois.",
                       'de': 'Wenn du neben deinem Zyklus auch dein Geld ordnen und Verhandlungen vorbereiten willst, in deiner Sprache und in Pesos, verbindet {brand} alle drei.'}}]},
    ],
    'tuialista': [
        {'id': 'anythingllm', 'name': 'AnythingLLM', 'facts': ['anythingllm_free', 'anythingllm_setup'],
         'own': ['own_price', 'own_agents', 'own_privacy'],
         'fit': [
             {'facts': ['anythingllm_free', 'anythingllm_setup'],
              'text': {'es': 'Si te gusta armar tu propio chat local y no quieres pagar, AnythingLLM es gratis y de código abierto.',
                       'en': "If you like setting up your own local chat and don't want to pay, AnythingLLM is free and open source.",
                       'pt': 'Se você gosta de montar seu próprio chat local e não quer pagar, o AnythingLLM é grátis e de código aberto.',
                       'fr': "Si vous aimez monter votre propre chat local sans payer, AnythingLLM est gratuit et open source.",
                       'de': 'Wenn du gern deinen eigenen lokalen Chat einrichtest und nichts zahlen willst: AnythingLLM ist kostenlos und Open Source.',
                       'it': 'Se ti piace configurare la tua chat locale e non vuoi pagare, AnythingLLM è gratuito e open source.'}},
             {'facts': ['own_agents', 'own_price'],
              'text': {'es': 'Si prefieres agentes ya hechos para tareas del negocio, sin configurar modelos, {brand} va por ahí.',
                       'en': 'If you prefer ready-made agents for business tasks, without configuring models, that is the {brand} approach.',
                       'pt': 'Se você prefere agentes prontos para tarefas do negócio, sem configurar modelos, é essa a proposta do {brand}.',
                       'fr': "Si vous préférez des agents prêts à l'emploi pour les tâches de l'entreprise, sans configurer de modèle, c'est l'approche de {brand}.",
                       'de': 'Wenn du lieber fertige Agenten für Geschäftsaufgaben willst, ohne Modelle einzurichten, ist das der Ansatz von {brand}.',
                       'it': "Se preferisci agenti già pronti per i compiti dell'attività, senza configurare modelli, è l'approccio di {brand}."}}]},
    ],
}

# ── Esqueleto de la página por idioma ────────────────────────────────────
T = {
    'es': {'alt_slug': 'alternativa-a-{c}', 'vs_slug': '{b}-vs-{c}',
           'alt_title': 'Alternativa a {comp}: {brand} (comparación con fuentes)',
           'vs_title': '{brand} vs {comp}: precios y diferencias, con fuentes',
           'intro': 'Comparamos {brand} y {comp} solo con datos públicos. Cada dato de {comp} lleva su fuente y la fecha en que lo revisamos; si algo cambió, escríbenos y lo corregimos.',
           'them': 'Lo que publica {comp}', 'us': 'Lo que ofrece {brand}', 'fit': 'Cuándo conviene cada uno',
           'source': 'fuente', 'checked': 'revisado', 'cta': 'Ver {brand}'},
    'en': {'alt_slug': '{c}-alternative', 'vs_slug': '{b}-vs-{c}',
           'alt_title': '{comp} alternative: {brand} (sourced comparison)',
           'vs_title': '{brand} vs {comp}: pricing and differences, with sources',
           'intro': 'We compare {brand} and {comp} using public information only. Every {comp} fact has its source and the date we checked it; if something changed, tell us and we will fix it.',
           'them': 'What {comp} publishes', 'us': 'What {brand} offers', 'fit': 'Which one fits you',
           'source': 'source', 'checked': 'checked', 'cta': 'See {brand}'},
    'pt': {'alt_slug': 'alternativa-ao-{c}', 'vs_slug': '{b}-vs-{c}',
           'alt_title': 'Alternativa ao {comp}: {brand} (comparação com fontes)',
           'vs_title': '{brand} vs {comp}: preços e diferenças, com fontes',
           'intro': 'Comparamos {brand} e {comp} só com dados públicos. Cada dado do {comp} traz a fonte e a data em que conferimos; se algo mudou, avise e corrigimos.',
           'them': 'O que o {comp} publica', 'us': 'O que {brand} oferece', 'fit': 'Quando cada um compensa',
           'source': 'fonte', 'checked': 'conferido', 'cta': 'Ver {brand}'},
    'fr': {'alt_slug': 'alternative-a-{c}', 'vs_slug': '{b}-vs-{c}',
           'alt_title': 'Alternative à {comp} : {brand} (comparaison sourcée)',
           'vs_title': '{brand} vs {comp} : prix et différences, avec sources',
           'intro': "Nous comparons {brand} et {comp} uniquement avec des informations publiques. Chaque donnée sur {comp} indique sa source et la date de vérification ; si quelque chose a changé, dites-le-nous et nous corrigerons.",
           'them': 'Ce que publie {comp}', 'us': 'Ce que propose {brand}', 'fit': 'Lequel vous convient',
           'source': 'source', 'checked': 'vérifié', 'cta': 'Voir {brand}'},
    'de': {'alt_slug': '{c}-alternative', 'vs_slug': '{b}-vs-{c}',
           'alt_title': '{comp}-Alternative: {brand} (Vergleich mit Quellen)',
           'vs_title': '{brand} vs. {comp}: Preise und Unterschiede, mit Quellen',
           'intro': 'Wir vergleichen {brand} und {comp} nur mit öffentlichen Angaben. Jede Angabe zu {comp} hat ihre Quelle und das Prüfdatum; wenn sich etwas geändert hat, sag es uns und wir korrigieren es.',
           'them': 'Was {comp} veröffentlicht', 'us': 'Was {brand} bietet', 'fit': 'Was zu dir passt',
           'source': 'Quelle', 'checked': 'geprüft', 'cta': '{brand} ansehen'},
    'it': {'alt_slug': 'alternativa-a-{c}', 'vs_slug': '{b}-vs-{c}',
           'alt_title': 'Alternativa a {comp}: {brand} (confronto con fonti)',
           'vs_title': '{brand} vs {comp}: prezzi e differenze, con fonti',
           'intro': 'Confrontiamo {brand} e {comp} solo con informazioni pubbliche. Ogni dato su {comp} riporta la fonte e la data di verifica; se qualcosa è cambiato, scrivici e lo correggiamo.',
           'them': 'Cosa pubblica {comp}', 'us': 'Cosa offre {brand}', 'fit': 'Quale fa per te',
           'source': 'fonte', 'checked': 'verificato', 'cta': 'Vedi {brand}'},
}


def _slug(text: str) -> str:
    from engine.seo.programmatic import slugify
    return slugify(text)


def parse_as_of(value) -> date:
    s = str(value or '').strip()
    if re.fullmatch(r'\d{4}-\d{2}', s):
        y, m = s.split('-')
        return date(int(y), int(m), 1)
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', s):
        return date.fromisoformat(s)
    return None


def _own_values(config: dict) -> dict:
    prices = [p.get('price') for p in (config or {}).get('products') or [] if p.get('price') is not None]
    v = {'brand': (config or {}).get('name', '')}
    for i, p in enumerate(prices[:3]):
        v[f'p{i}'] = f"{p:,}" if isinstance(p, int) else str(p)
    return v


def build_page(project_id: str, config: dict, comp: dict, lang: str, kind: str) -> dict:
    """Arma la página (sin escribir nada). kind: 'alt' | 'vs'."""
    t = T.get(lang)
    brand = (config or {}).get('name', project_id)
    vals = _own_values(config)
    page = {'project': project_id, 'competitor': comp['name'], 'competitor_id': comp['id'],
            'language': lang, 'kind': kind, 'missing_text': []}
    if not t:
        page['missing_text'].append(f'sin plantilla en {lang}')
        return page
    ctx = {'brand': brand, 'comp': comp['name']}
    slug = _slug(t[f'{kind}_slug'].format(b=brand, c=comp['name']))
    page.update({'slug': slug, 'title': t[f'{kind}_title'].format(**ctx),
                 'intro': t['intro'].format(**ctx), 'h_them': t['them'].format(**ctx),
                 'h_us': t['us'].format(**ctx), 'h_fit': t['fit'].format(**ctx),
                 'cta_text': t['cta'].format(**ctx), 'label_source': t['source'],
                 'label_checked': t['checked']})
    page['them'] = []
    for fid in comp['facts']:
        f = FACTS.get(fid) or {}
        txt = (f.get('text') or {}).get(lang)
        if not txt:
            page['missing_text'].append(f'{fid}: sin texto en {lang}')
            continue
        page['them'].append({'id': fid, 'text': txt, 'source_url': f.get('source_url', ''),
                             'as_of': f.get('as_of', '')})
    page['us'] = []
    for oid in comp['own']:
        txt = ((OWN.get(project_id) or {}).get(oid) or {}).get(lang)
        if not txt:
            page['missing_text'].append(f'{oid}: sin texto en {lang}')
            continue
        try:
            page['us'].append({'id': oid, 'text': txt.format(**vals)})
        except (KeyError, IndexError):
            page['missing_text'].append(f'{oid}: faltan precios en projects.yaml')
    page['fit'] = []
    for line in comp['fit']:
        txt = (line.get('text') or {}).get(lang)
        if not txt:
            page['missing_text'].append(f'línea "cuándo conviene": sin texto en {lang}')
            continue
        page['fit'].append({'facts': list(line['facts']), 'text': txt.format(**ctx)})
    land = ((config or {}).get('landing') or {}).get(lang) or {}
    domain = ((config or {}).get('domain') or '').replace('https://', '').strip('/')
    page['cta_link'] = land.get('cta_link') or (f"https://{domain}/" if domain else '')
    page['canonical'] = f"https://{domain}/lp/{lang}/{slug}" if domain else f"/lp/{lang}/{slug}"
    return page


def evaluate(page: dict, today: date = None, max_age_days: int = DEFAULT_MAX_AGE_DAYS) -> dict:
    """Puerta de la comparación (pura). 'hold_review' (pasa, espera humano) o 'blocked'."""
    today = today or datetime.now(timezone.utc).date()
    reasons = list(page.get('missing_text') or [])
    valid = set()
    for f in page.get('them') or []:
        bad = []
        if not str(f.get('source_url', '')).startswith('https://'):
            bad.append('sin fuente https')
        d = parse_as_of(f.get('as_of'))
        if not d:
            bad.append('sin fecha as_of (AAAA-MM)')
        elif (today - d).days > max_age_days:
            bad.append(f'dato vencido ({f.get("as_of")}; máximo {max_age_days} días)')
        if bad:
            reasons.append(f"{f['id']}: " + ', '.join(bad))
        else:
            valid.add(f['id'])
    if not valid:
        reasons.append('sin un solo dato válido del competidor')
    own_ids = {o['id'] for o in page.get('us') or []}
    for line in page.get('fit') or []:
        unbacked = [x for x in line['facts'] if x not in valid and x not in own_ids]
        if unbacked or not line['facts']:
            reasons.append(f"'{line['text'][:50]}…' sin respaldo válido: {', '.join(unbacked) or 'ninguno'}")
    text = ' '.join([page.get('title', ''), page.get('intro', '')] +
                    [x['text'] for k in ('them', 'us', 'fit') for x in page.get(k) or []])
    for pat in ABSOLUTE_CLAIMS:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            reasons.append(f'promesa absoluta: "{m.group(0)}"')
    if PLACEHOLDER.search(text):
        reasons.append('texto de relleno / placeholder')
    ok = not reasons
    return {'decision': 'hold_review' if ok else 'blocked', 'passed': ok, 'review_required': True,
            'valid_facts': sorted(valid), 'reasons': reasons}


def held_key(page: dict) -> str:
    return f"cmp-{page['language']}-{page['slug']}"


def render_html(config: dict, page: dict) -> str:
    e = lambda v: escape(str(v or ''), quote=True)  # noqa: E731
    theme = (config or {}).get('theme') or {}
    primary = theme.get('primary', '#4f46e5')
    them = "".join(
        f"<li>{e(f['text'])} <small>({e(page['label_source'])}: <a href=\"{e(f['source_url'])}\" rel=\"nofollow noopener\">"
        f"{e(f['source_url'])}</a>, {e(page['label_checked'])} {e(f['as_of'])})</small></li>" for f in page['them'])
    us = "".join(f"<li>{e(o['text'])}</li>" for o in page['us'])
    fit = "".join(f"<li>{e(x['text'])}</li>" for x in page['fit'])
    return f"""<!doctype html><html lang="{e(page['language'])}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(page['title'])}</title>
<meta name="description" content="{e(page['intro'][:155])}">
<link rel="canonical" href="{e(page['canonical'])}">
<style>body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;line-height:1.6;margin:0;color:#0f1922}}
.wrap{{max-width:760px;margin:0 auto;padding:3rem 1.4rem}} h1{{font-size:1.9rem;line-height:1.2}}
small{{color:#666}} .cta{{display:inline-block;background:{primary};color:#fff;text-decoration:none;
padding:.9rem 1.6rem;border-radius:10px;font-weight:700;margin-top:1.5rem}}</style></head><body><div class="wrap">
<h1>{e(page['title'])}</h1>
<p>{e(page['intro'])}</p>
<h2>{e(page['h_them'])}</h2><ul>{them}</ul>
<h2>{e(page['h_us'])}</h2><ul>{us}</ul>
<h2>{e(page['h_fit'])}</h2><ul>{fit}</ul>
<a class="cta" href="{e(page['cta_link'])}">{e(page['cta_text'])}</a>
</div></body></html>"""


def queue_for_review(project_id: str, page: dict, gate: dict, content_root: Path = CONTENT_ROOT) -> Path:
    d = Path(content_root) / project_id / "_held"
    d.mkdir(parents=True, exist_ok=True)
    key = held_key(page)
    body = "\n".join([f"# {page['title']}", '', page['intro'], '', f"## {page['h_them']}"] +
                     [f"- {f['text']} ({f['source_url']}, {f['as_of']})" for f in page['them']] +
                     ['', f"## {page['h_us']}"] + [f"- {o['text']}" for o in page['us']] +
                     ['', f"## {page['h_fit']}"] + [f"- {x['text']}" for x in page['fit']])
    rec = {'kind': 'comparison', 'slug': key, 'language': page['language'], 'title': page['title'],
           'body': body, 'page': page, 'review_required': True,
           'queued_at': datetime.now(timezone.utc).isoformat(),
           'gate': {'decision': gate['decision'], 'flags': ['datos de competidor: verificar fuentes'],
                    'reasons': gate['reasons'], 'valid_facts': gate['valid_facts']}}
    f = d / f"{key}.json"
    f.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding='utf-8')
    return f


def publish_page(project_id: str, config: dict, page: dict, out_root: Path = PUBLISHED_ROOT) -> dict:
    """Escribe el HTML de una comparación YA APROBADA (la llama engine/review/queue.approve)."""
    f = Path(out_root) / project_id / page['language'] / 'lp' / f"{page['slug']}.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(render_html(config, page), encoding='utf-8')
    return {'html_path': str(f), 'url': page['canonical'], 'slug': page['slug']}


def generate(project_id: str, config: dict, langs: list = None, gcfg: dict = None,
             today: date = None, write: bool = True, content_root: Path = CONTENT_ROOT,
             out_root: Path = PUBLISHED_ROOT) -> dict:
    """Arma las comparaciones del proyecto. NO publica: las que pasan, a revisión."""
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    max_age = int(gcfg.get('comparison_max_fact_age_days', DEFAULT_MAX_AGE_DAYS) or DEFAULT_MAX_AGE_DAYS)
    if langs is None:
        from config.projects import active_languages
        langs = active_languages(config or {})
    review, blocked, published = [], [], []
    for comp in COMPETITORS.get(project_id, []):
        for lang in langs:
            for kind in ('alt', 'vs'):
                page = build_page(project_id, config, comp, lang, kind)
                gate = evaluate(page, today=today, max_age_days=max_age)
                name = page.get('slug') or f"{comp['id']}-{kind}"
                if not gate['passed']:
                    blocked.append({'page': name, 'language': lang, 'reasons': gate['reasons']})
                    continue
                if (Path(out_root) / project_id / lang / 'lp' / f"{page['slug']}.html").exists():
                    published.append({'page': name, 'language': lang, 'url': page['canonical']})
                    continue
                held = Path(content_root) / project_id / '_held' / f"{held_key(page)}.json"
                rejected = Path(content_root) / project_id / '_rejected' / f"{held_key(page)}.json"
                if rejected.exists():
                    blocked.append({'page': name, 'language': lang, 'reasons': ['rechazada en revisión']})
                    continue
                if write and not held.exists():
                    queue_for_review(project_id, page, gate, content_root)
                review.append({'page': name, 'language': lang, 'held': held_key(page)})
    return {'project': project_id, 'review': review, 'blocked': blocked, 'published': published}


if __name__ == "__main__":
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp(prefix='cmp_'))
    try:
        cr, pub = tmp / 'content', tmp / 'published'
        lm = {'name': 'Last-Mile', 'domain': 'lastmile-platform.onrender.com',
              'languages': ['es', 'en', 'pt', 'fr'], 'active_languages': ['es', 'en', 'pt'],
              'primary_language': 'es',
              'products': [{'price': 999}, {'price': 2499}, {'price': 5999}],
              'landing': {'es': {'cta_link': 'https://lastmile-platform.onrender.com/'}}}
        today = date(2026, 12, 28)
        g = {'comparison_max_fact_age_days': 180}
        out = generate('lastmile', lm, gcfg=g, today=today, content_root=cr, out_root=pub)
        # 2 competidores x 3 idiomas activos x 2 tipos = 12 a revisión, nada publicado
        assert len(out['review']) == 12 and not out['blocked'] and not out['published'], out
        assert not list(pub.rglob('*.html')), 'no auto-publica'
        rec = json.loads((cr / 'lastmile' / '_held' / 'cmp-es-alternativa-a-onfleet.json').read_text(encoding='utf-8'))
        assert rec['kind'] == 'comparison' and rec['review_required']
        assert '619 USD' in rec['body'] and 'https://onfleet.com/pricing' in rec['body']
        assert '999, 2,499 o 5,999 MXN' in rec['body']
        # aprobar desde la bandeja de revisión publica en /lp/
        from engine.review import queue as rq
        ok = rq.approve('lastmile', 'cmp-es-alternativa-a-onfleet', lm, content_root=cr, published_root=pub)
        assert ok.get('kind') == 'comparison' and Path(ok['html']).exists(), ok
        html = Path(ok['html']).read_text(encoding='utf-8')
        assert 'rel="nofollow noopener"' in html and '2026-12' in html
        again = generate('lastmile', lm, gcfg=g, today=today, content_root=cr, out_root=pub)
        assert len(again['published']) == 1 and len(again['review']) == 11
        # sin fuente o sin fecha -> bloqueada; dato vencido -> bloqueada
        comp = COMPETITORS['lastmile'][1]
        p = build_page('lastmile', lm, comp, 'es', 'alt')
        p_nosrc = json.loads(json.dumps(p)); p_nosrc['them'][0]['source_url'] = ''
        r = evaluate(p_nosrc, today=today)
        assert r['decision'] == 'blocked' and any('fuente' in x for x in r['reasons'])
        assert any('respaldo' in x for x in r['reasons']), 'la línea que usa ese dato también cae'
        p_nodate = json.loads(json.dumps(p)); [f.update(as_of='') for f in p_nodate['them']]
        assert evaluate(p_nodate, today=today)['decision'] == 'blocked'
        assert evaluate(p, today=date(2027, 12, 1))['decision'] == 'blocked', 'vencido'
        p_abs = json.loads(json.dumps(p)); p_abs['us'][0]['text'] += ' Garantizado 100%.'
        assert evaluate(p_abs, today=today)['decision'] == 'blocked'
        # TuIAlista: AnythingLLM sin fecha (as_of) -> bloqueada hasta que Edgar la ponga
        tu = {'name': 'TuIAlista', 'domain': 'tuialista.com', 'languages': ['es'], 'products': [{'price': 19}]}
        tr = generate('tuialista', tu, gcfg=g, today=today, write=False, content_root=cr, out_root=pub)
        assert not tr['review'] and all(any('as_of' in x for x in b['reasons']) for b in tr['blocked'])
        # Yayika: MyFlo (nov 2026) en sus 5 idiomas
        ya = {'name': 'Yayika', 'domain': 'yayika.com', 'languages': ['es', 'en', 'pt', 'fr', 'de'],
              'products': [{'price': 179}, {'price': 349}, {'price': 549}]}
        yr = generate('yayika', ya, gcfg=g, today=today, write=False, content_root=cr, out_root=pub)
        assert len(yr['review']) == 10 and not yr['blocked'], yr
        # idioma sin textos -> bloqueada con motivo (no se traduce al vuelo)
        fr = generate('lastmile', lm, langs=['fr'], gcfg=g, today=today, write=False, content_root=cr, out_root=pub)
        assert not fr['review'] and any('sin texto en fr' in x for b in fr['blocked'] for x in b['reasons'])
        print('OK: comparaciones (todo dato del competidor con fuente y fecha o se bloquea, vencidos '
              'bloqueados, cada "cuándo conviene" respaldado, a revisión y no auto-publica, aprobar -> /lp/)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
