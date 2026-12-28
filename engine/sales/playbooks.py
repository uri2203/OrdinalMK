"""
OrdinalMK — Ventas: playbooks por proyecto (textos de secuencia, activación,
borradores de respuesta). Solo datos; la lógica vive en sequences/replies/scoring.

Reglas de los textos (se revisan en sequences.build_sequence y en las pruebas):
  - Primer correo: menos de 80 palabras (incluida la línea de dónde salió el
    dato), problema primero y UN solo llamado a la acción, sin enlace: los
    mejores del benchmark de Instantly 2026 escriben primeros correos de menos de
    80 palabras, y el 58% de las respuestas llega al primer correo.
  - Paso 2: corto, escrito como respuesta en el mismo hilo (asunto vacío). El
    benchmark de Instantly 2026 reporta ~30% más respuestas así que con un
    recordatorio formal.
  - Cada paso siguiente aporta algo nuevo (herramienta gratis, cómo funciona,
    programa piloto, duda común) y el último es de despedida.
  - Solo datos que el producto ya afirma en projects.yaml o que dio Edgar
    (fecha del piloto). Nada de cifras, clientes, testimonios ni urgencia
    inventados. Lo que hay que confirmar antes de encender va en
    `verify_before_send` y sale en cada spec.
  - {dato} = dato del producto (common.product_facts); {{var}} = variable de
    Instantly que se llena por lead.

Fuente: Instantly 2026 Cold Email Benchmark (datos de la plataforma, 2025)
https://instantly.ai/cold-email-benchmark-report-2026
"""

# Ventanas de días (desde el primer correo) de cada paso; el 5.º es opcional.
STEP_WINDOWS = [(0, 0), (2, 3), (6, 7), (13, 14), (20, 21)]

PLAYBOOKS = {
    # ─────────────────────────────────────────────────────────────────────
    'tuialista': {
        'markets': {'MX': 'es', 'US': 'en', 'CA': 'en', 'FR': 'fr', 'BR': 'pt'},
        'facts': {'tool_url': 'https://tuialista.com/herramientas/quien-te-debe/'},
        'fact_aliases': {'catalog_url': 'landing_url', 'trial_url': 'landing_url',
                         'upgrade_url': 'landing_url', 'agents_count': 'products_count'},
        'verify_before_send': {
            'es': ['Paso 1: el cruce de facturas PPD con complementos es del agente de Facturas '
                   '(tuialista PR #31). No encender hasta que ese PR esté en el instalador '
                   'publicado (mismo aviso que prospecting.offer.es).'],
            '*': ['Paso 2: confirmar que la herramienta «Quién te debe» sirve con facturas de '
                  'este país antes de encenderlo aquí.'],
        },
        'steps': {
            'es': [
                {'angle': 'problema', 'hook': 'complementos de pago del mes',
                 'pitch': '¿Cada cierre revisan a mano qué facturas PPD ya tienen su complemento '
                          'de pago? TuIAlista es un programa que corre en la computadora del '
                          'despacho: cruza cada factura PPD con sus complementos y marca lo que '
                          'falta o no cuadra. ¿Le mando el enlace para probarlo {trial_days} días?'},
                {'angle': 'herramienta gratis (respuesta corta)',
                 'body': 'Hola de nuevo. Se me pasó algo que les puede servir aunque no prueben '
                         'TuIAlista: una herramienta gratuita que muestra qué clientes les deben '
                         'y cuánto.\n\n{tool_url}'},
                {'angle': 'cómo funciona',
                 'body': 'Por si les ayuda a decidir, así funciona TuIAlista:\n\n'
                         '1. Se instala en la computadora del despacho.\n'
                         '2. Cada agente hace una tarea concreta: facturas del mes, contratos, '
                         'Excel y otras; hay {agents_count}.\n'
                         '3. Pagan solo los agentes que usan, desde {price_from} {currency} al mes '
                         'cada uno, con {trial_days} días de prueba.\n\n'
                         'Agentes y precios: {catalog_url}'},
                {'angle': 'duda común',
                 'body': 'Una duda común: ¿hay que saber de IA para usarlo? No. Está hecho para '
                         'usarse sin aprender IA: cada agente hace una tarea concreta del '
                         'despacho.\n\nSi me dice qué tarea les quita más tiempo, le digo qué '
                         'agente le conviene.'},
                {'angle': 'despedida', 'optional': True,
                 'body': 'Le he escrito un par de veces y no quiero llenarle el buzón, así que '
                         'este es mi último correo sobre TuIAlista.\n\nSi más adelante les sirve, '
                         'la prueba de {trial_days} días sigue disponible en {catalog_url}'},
            ],
            'en': [
                {'angle': 'problem', 'hook': 'who owes you this month',
                 'pitch': 'How much time does your team spend each month working out which '
                          'customers still owe you? TuIAlista is software that runs on your '
                          'office computer, with agents for paperwork like invoices, contracts '
                          'and Excel. Want me to send you the link to try it for {trial_days} days?'},
                {'angle': 'free tool (short reply)',
                 'body': "Quick follow-up: even if TuIAlista isn't for you, this free tool shows "
                         'which customers owe you and how much.\n\n{tool_url}'},
                {'angle': 'how it works',
                 'body': "In case it helps you decide, here's how TuIAlista works:\n\n"
                         '1. You install it on your office computer.\n'
                         '2. Each agent handles one task: invoices, contracts, Excel and more; '
                         'there are {agents_count}.\n'
                         '3. You pay only for the agents you use, from {price_from} {currency} per '
                         'month each, with a {trial_days}-day trial.\n\n'
                         'Agents and pricing: {catalog_url}'},
                {'angle': 'common question',
                 'body': "A common question: do you need to know AI to use it? No. It's built to "
                         'be used without learning AI: each agent does one concrete business '
                         'task.\n\nIf you tell me which task takes up most of your time, I will '
                         'tell you which agent fits.'},
                {'angle': 'breakup', 'optional': True,
                 'body': "I've written a couple of times and don't want to crowd your inbox, so "
                         'this is my last email about TuIAlista.\n\nIf it is useful later, the '
                         '{trial_days}-day trial is still at {catalog_url}'},
            ],
            'pt': [
                {'angle': 'problema', 'hook': 'quem deve para vocês este mês',
                 'pitch': 'Quanto tempo a equipe gasta todo mês para descobrir quais clientes '
                          'ainda devem? O TuIAlista é um programa que roda no computador do '
                          'escritório, com agentes para tarefas como notas, contratos e Excel. '
                          'Posso mandar o link para testar por {trial_days} dias?'},
                {'angle': 'ferramenta grátis (resposta curta)',
                 'body': 'Complementando: mesmo que o TuIAlista não seja para vocês, esta '
                         'ferramenta gratuita mostra quais clientes devem e quanto.\n\n{tool_url}'},
                {'angle': 'como funciona',
                 'body': 'Caso ajude a decidir, é assim que o TuIAlista funciona:\n\n'
                         '1. Vocês instalam no computador do escritório.\n'
                         '2. Cada agente faz uma tarefa concreta: notas, contratos, Excel e '
                         'outras; são {agents_count}.\n'
                         '3. Vocês pagam só os agentes que usam, a partir de {price_from} '
                         '{currency} por mês cada um, com {trial_days} dias de teste.\n\n'
                         'Agentes e preços: {catalog_url}'},
                {'angle': 'dúvida comum',
                 'body': 'Uma dúvida comum: é preciso entender de IA para usar? Não. Ele foi '
                         'feito para ser usado sem aprender IA: cada agente faz uma tarefa '
                         'concreta do negócio.\n\nSe me disser qual tarefa toma mais tempo de '
                         'vocês, eu indico o agente certo.'},
                {'angle': 'despedida', 'optional': True,
                 'body': 'Já escrevi algumas vezes e não quero lotar sua caixa de entrada, então '
                         'este é meu último e-mail sobre o TuIAlista.\n\nSe for útil mais adiante, '
                         'o teste de {trial_days} dias continua em {catalog_url}'},
            ],
            'fr': [
                {'angle': 'problème', 'hook': "qui vous doit de l'argent ce mois-ci",
                 'pitch': 'Combien de temps votre équipe passe-t-elle chaque mois à vérifier '
                          "quels clients vous doivent encore de l'argent ? TuIAlista est un "
                          "logiciel qui tourne sur l'ordinateur du cabinet, avec des agents pour "
                          'les factures, les contrats ou Excel. Voulez-vous que je vous envoie le '
                          "lien pour l'essayer {trial_days} jours ?"},
                {'angle': 'outil gratuit (réponse courte)',
                 'body': 'Petit complément : même si TuIAlista ne vous convient pas, cet outil '
                         "gratuit montre quels clients vous doivent de l'argent et combien."
                         '\n\n{tool_url}'},
                {'angle': 'fonctionnement',
                 'body': 'Si cela peut vous aider à décider, voici comment fonctionne TuIAlista :'
                         "\n\n1. Vous l'installez sur l'ordinateur du cabinet.\n"
                         "2. Chaque agent fait une tâche précise : factures, contrats, Excel et "
                         "d'autres ; il y en a {agents_count}.\n"
                         '3. Vous ne payez que les agents utilisés, à partir de {price_from} '
                         "{currency} par mois chacun, avec {trial_days} jours d'essai.\n\n"
                         'Agents et tarifs : {catalog_url}'},
                {'angle': 'question fréquente',
                 'body': "Une question fréquente : faut-il s'y connaître en IA ? Non. Il est "
                         "conçu pour être utilisé sans apprendre l'IA : chaque agent fait une "
                         "tâche précise de l'entreprise.\n\nDites-moi quelle tâche vous prend le "
                         "plus de temps et je vous indiquerai l'agent adapté."},
                {'angle': 'dernier message', 'optional': True,
                 'body': 'Je vous ai écrit plusieurs fois et je ne veux pas encombrer votre '
                         "boîte, donc c'est mon dernier message sur TuIAlista.\n\nSi cela vous "
                         "sert plus tard, l'essai de {trial_days} jours reste disponible sur "
                         '{catalog_url}'},
            ],
        },
        'next_step': {
            'es': 'Aquí puede elegir el agente y empezar la prueba de {trial_days} días: {trial_url}',
            'en': 'You can pick an agent and start the {trial_days}-day trial here: {trial_url}',
            'pt': 'Aqui vocês escolhem o agente e começam o teste de {trial_days} dias: {trial_url}',
            'fr': "Vous pouvez choisir un agent et commencer l'essai de {trial_days} jours ici : "
                  '{trial_url}',
        },
        'activation': {
            'events': ['first_recipe_run', 'agent_activated'],
            'labels': {
                'first_recipe_run': {'es': 'ejecutó su primera receta',
                                     'en': 'ran your first recipe',
                                     'pt': 'executou sua primeira receita',
                                     'fr': 'lancé votre première recette'},
                'agent_activated': {'es': 'activó su primer agente',
                                    'en': 'activated your first agent',
                                    'pt': 'ativou seu primeiro agente',
                                    'fr': 'activé votre premier agent'},
            },
        },
        'free_tool_events': ['free_tool_used'],
        'formal': True,
    },
    # ─────────────────────────────────────────────────────────────────────
    'lastmile': {
        'markets': {'MX': 'es', 'US': 'en', 'CA': 'en', 'BR': 'pt'},
        # Piloto desde el 14 de enero de 2027 (dato de Edgar). Se pisa en
        # prospecting.sequence.facts.pilot_start.
        'facts': {'pilot_start': '2027-01-14'},
        'fact_aliases': {'pilot_url': 'landing_url', 'upgrade_url': 'landing_url'},
        'verify_before_send': {
            '*': ['Confirmar que el programa piloto acepta empresas de este país antes de '
                  'encenderlo aquí (el producto está hecho para México).'],
            'es': ['Confirmar la fecha de inicio del piloto (pilot_start) y que el registro esté '
                   'en el enlace del piloto (hoy lastmile-platform.onrender.com).'],
        },
        'verify_skip_star_for': ['MX'],
        'steps': {
            'es': [
                {'angle': 'problema', 'hook': 'reparto con su marca y sin comisión por envío',
                 'pitch': '¿Cuánto les cobran al mes en comisiones por envío, y con la marca de '
                          'quién ven sus clientes cada entrega? Last-Mile es una plataforma de '
                          'reparto con la marca de su empresa, a precio fijo y sin comisión por '
                          'envío. ¿Le cuento por correo cómo funciona?'},
                {'angle': 'facturación y cobros (respuesta corta)',
                 'body': 'Hola de nuevo. Un detalle que no mencioné: además de rutas y rastreo en '
                         'tiempo real para sus clientes, Last-Mile factura CFDI 4.0 con Carta '
                         'Porte y cobra por OXXO y SPEI.\n\nSi les sirve, con una línea de '
                         'respuesta le mando los detalles.'},
                {'angle': 'programa piloto',
                 'body': 'Estamos abriendo un programa piloto a partir del {pilot_start}, con la '
                         'configuración gratis, para empresas de mensajería y paquetería que '
                         'quieran operar con su propia marca.\n\nDetalles y registro: {pilot_url}'},
                {'angle': 'cómo funciona y planes',
                 'body': 'Así funciona, en corto:\n\n'
                         '1. Sus clientes rastrean sus entregas con la marca de su empresa.\n'
                         '2. Ustedes organizan las rutas de sus repartidores.\n'
                         '3. Pagan una mensualidad fija: {plans}. Sin comisión por envío.\n\n'
                         'Si me dice cuántas entregas hacen al mes, le digo qué plan les queda.'},
                {'angle': 'despedida', 'optional': True,
                 'body': 'Le he escrito un par de veces y no quiero llenarle el buzón, así que '
                         'este es mi último correo sobre Last-Mile.\n\nSi más adelante quieren su '
                         'propia plataforma de reparto, el registro al piloto está en {pilot_url}'},
            ],
            'en': [
                {'angle': 'problem', 'hook': 'deliveries under your brand, no per-delivery fee',
                 'pitch': 'How much do you pay in per-delivery commissions each month, and whose '
                          'brand do your customers see on every delivery? Last-Mile is a delivery '
                          "platform under your company's brand, at a flat monthly price with no "
                          'per-delivery commission. Should I email you a short overview?'},
                {'angle': 'tracking (short reply)',
                 'body': 'Quick follow-up: besides routing, Last-Mile gives your customers '
                         'real-time tracking of their delivery under your brand.\n\nIf it is '
                         "relevant, reply with one line and I'll send the details."},
                {'angle': 'pilot program',
                 'body': "We're opening a pilot program starting {pilot_start}, with free setup, "
                         'for courier and parcel companies that want to run deliveries under '
                         'their own brand.\n\nDetails and sign-up: {pilot_url}'},
                {'angle': 'how it works',
                 'body': "Here's how it works, briefly:\n\n"
                         "1. Your customers track their deliveries under your company's brand.\n"
                         "2. You plan your drivers' routes.\n"
                         '3. You pay a flat monthly fee, with no per-delivery commission.\n\n'
                         'If you tell me roughly how many deliveries you make a month, I will '
                         'tell you which plan fits.'},
                {'angle': 'breakup', 'optional': True,
                 'body': "I've written a couple of times and don't want to crowd your inbox, so "
                         'this is my last email about Last-Mile.\n\nIf you want your own delivery '
                         'platform later, the pilot sign-up is at {pilot_url}'},
            ],
            'pt': [
                {'angle': 'problema', 'hook': 'entregas com a sua marca, sem comissão',
                 'pitch': 'Quanto vocês pagam por mês em comissões por entrega, e qual marca seus '
                          'clientes veem em cada entrega? O Last-Mile é uma plataforma de entregas '
                          'com a marca da sua empresa, com preço fixo mensal e sem comissão por '
                          'entrega. Posso mandar por e-mail um resumo de como funciona?'},
                {'angle': 'rastreamento (resposta curta)',
                 'body': 'Complementando: além das rotas, o Last-Mile mostra aos seus clientes o '
                         'rastreamento da entrega em tempo real, com a sua marca.\n\nSe fizer '
                         'sentido, responda com uma linha e eu mando os detalhes.'},
                {'angle': 'programa piloto',
                 'body': 'Estamos abrindo um programa piloto a partir de {pilot_start}, com '
                         'configuração gratuita, para transportadoras e empresas de entregas que '
                         'queiram operar com a própria marca.\n\nDetalhes e inscrição: {pilot_url}'},
                {'angle': 'como funciona',
                 'body': 'Em resumo, funciona assim:\n\n'
                         '1. Seus clientes acompanham as entregas com a marca da sua empresa.\n'
                         '2. Vocês organizam as rotas dos entregadores.\n'
                         '3. Pagam uma mensalidade fixa, sem comissão por entrega.\n\n'
                         'Se me disser quantas entregas fazem por mês, eu indico o plano adequado.'},
                {'angle': 'despedida', 'optional': True,
                 'body': 'Já escrevi algumas vezes e não quero lotar sua caixa de entrada, então '
                         'este é meu último e-mail sobre o Last-Mile.\n\nSe quiserem sua própria '
                         'plataforma de entregas mais adiante, a inscrição no piloto está em '
                         '{pilot_url}'},
            ],
        },
        'next_step': {
            'es': 'Aquí puede registrarse al programa piloto (inicia el {pilot_start}, con la '
                  'configuración gratis): {pilot_url}',
            'en': 'You can sign up for the pilot program here (starts {pilot_start}, free '
                  'setup): {pilot_url}',
            'pt': 'Aqui vocês se inscrevem no programa piloto (começa em {pilot_start}, '
                  'configuração gratuita): {pilot_url}',
        },
        'activation': {
            'events': ['first_shipment_created', 'first_driver_added'],
            'labels': {
                'first_shipment_created': {'es': 'creó su primer envío',
                                           'en': 'created your first shipment',
                                           'pt': 'criou sua primeira entrega'},
                'first_driver_added': {'es': 'agregó su primer repartidor',
                                       'en': 'added your first driver',
                                       'pt': 'adicionou seu primeiro entregador'},
            },
        },
        'free_tool_events': [],
        'formal': True,
    },
    # ─────────────────────────────────────────────────────────────────────
    # Yayika es B2C: SIN secuencias ni respuestas de outbound (no hay
    # `steps`). Solo activación para el onboarding de SUS PROPIAS usuarias.
    'yayika': {
        'markets': {},
        'facts': {},
        'fact_aliases': {'upgrade_url': 'landing_url'},
        'activation': {
            'events': ['first_cycle_logged'],
            'labels': {
                'first_cycle_logged': {'es': 'registraste tu primer ciclo',
                                       'en': 'logged your first cycle',
                                       'pt': 'registrou seu primeiro ciclo',
                                       'fr': 'enregistré votre premier cycle',
                                       'de': 'deinen ersten Zyklus eingetragen'},
            },
        },
        'free_tool_events': [],
        'formal': False,
    },
}

# Respuestas de seguimiento (borradores para aprobar). {next_step} sale del
# playbook; {faq} de engine/sales/faq/<proyecto>.json.
REPLY_TEMPLATES = {
    'es': {'greeting': 'Hola:', 'thanks': 'Gracias por responder.',
           'call': 'Por ahora atiendo todo por correo: así le dejo la información por escrito '
                   'para que la revise cuando le acomode.',
           'close': 'Si algo no queda claro, responda a este correo y se lo explico.'},
    'en': {'greeting': 'Hi,', 'thanks': 'Thanks for getting back to me.',
           'call': "For now I handle everything by email, so you'll have it in writing to "
                   'review whenever it suits you.',
           'close': 'If anything is unclear, just reply to this email.'},
    'pt': {'greeting': 'Olá,', 'thanks': 'Obrigado pela resposta.',
           'call': 'Por enquanto atendo tudo por e-mail: assim vocês ficam com a informação por '
                   'escrito para revisar quando puderem.',
           'close': 'Se algo não ficar claro, é só responder este e-mail.'},
    'fr': {'greeting': 'Bonjour,', 'thanks': 'Merci pour votre réponse.',
           'call': "Pour l'instant je réponds à tout par e-mail : vous avez ainsi les "
                   'informations par écrit, à consulter quand vous voulez.',
           'close': "Si quelque chose n'est pas clair, répondez simplement à ce message."},
}

# Borrador para un PQL caliente (fin de prueba / pasar a pago). Nunca llamada.
PQL_TEMPLATES = {
    'formal': {
        'es': {'subject': 'Su prueba de {brand}',
               'body': 'Hola:\n\nVi que ya {activation_label} en {brand}. {trial_line}Si quiere '
                       'seguir usándolo, puede activar su licencia aquí: {upgrade_url}\n\nSi algo '
                       'no le quedó claro, responda este correo.',
               'trial_end': 'Su prueba termina el {trial_end}. ', 'trial_soon': ''},
        'en': {'subject': 'Your {brand} trial',
               'body': 'Hi,\n\nI saw you {activation_label} in {brand}. {trial_line}If you want '
                       'to keep using it, you can activate your license here: {upgrade_url}\n\n'
                       'If anything is unclear, just reply to this email.',
               'trial_end': 'Your trial ends on {trial_end}. ', 'trial_soon': ''},
        'pt': {'subject': 'Seu teste do {brand}',
               'body': 'Olá,\n\nVi que você já {activation_label} no {brand}. {trial_line}Se '
                       'quiser continuar usando, pode ativar sua licença aqui: {upgrade_url}\n\n'
                       'Se algo não ficou claro, é só responder este e-mail.',
               'trial_end': 'Seu teste termina em {trial_end}. ', 'trial_soon': ''},
        'fr': {'subject': 'Votre essai {brand}',
               'body': "Bonjour,\n\nJ'ai vu que vous avez {activation_label} dans {brand}. "
                       "{trial_line}Si vous voulez continuer, vous pouvez activer votre licence "
                       "ici : {upgrade_url}\n\nSi quelque chose n'est pas clair, répondez "
                       'simplement à ce message.',
               'trial_end': 'Votre essai se termine le {trial_end}. ', 'trial_soon': ''},
    },
    'informal': {
        'es': {'subject': 'Tu prueba de {brand}',
               'body': 'Hola:\n\nVi que ya {activation_label} en {brand}. {trial_line}Si quieres '
                       'seguir, puedes activar tu plan aquí: {upgrade_url}\n\nSi algo no te quedó '
                       'claro, responde este correo.',
               'trial_end': 'Tu prueba termina el {trial_end}. ', 'trial_soon': ''},
        'en': {'subject': 'Your {brand} trial',
               'body': 'Hi,\n\nI saw you {activation_label} in {brand}. {trial_line}If you want '
                       'to keep going, you can activate your plan here: {upgrade_url}\n\nIf '
                       'anything is unclear, just reply to this email.',
               'trial_end': 'Your trial ends on {trial_end}. ', 'trial_soon': ''},
    },
}


def get(project_id: str) -> dict:
    return PLAYBOOKS.get(project_id) or {}


def verify_notes(project_id: str, country: str, lang: str) -> list:
    pb = get(project_id)
    notes = list((pb.get('verify_before_send') or {}).get(lang, []))
    if (country or '').upper() not in pb.get('verify_skip_star_for', ['MX']):
        notes += (pb.get('verify_before_send') or {}).get('*', [])
    return notes


if __name__ == "__main__":
    for pid, pb in PLAYBOOKS.items():
        for lang, steps in (pb.get('steps') or {}).items():
            assert 4 <= len(steps) <= 5, (pid, lang)
            assert 'pitch' in steps[0] and 'hook' in steps[0], (pid, lang)
            assert all('body' in s for s in steps[1:]), (pid, lang)
            assert lang in pb['next_step'], (pid, lang)
    assert not PLAYBOOKS['yayika'].get('steps'), 'Yayika no tiene secuencias'
    assert verify_notes('tuialista', 'US', 'en') and verify_notes('tuialista', 'MX', 'es')
    print('OK: playbooks de 4–5 pasos por idioma; Yayika sin outbound')
