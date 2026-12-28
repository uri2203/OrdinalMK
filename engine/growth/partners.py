"""
OrdinalMK — Crecimiento: reclutamiento de socios / afiliados.

Socio (afiliado) = un negocio o una creadora que ya tiene la confianza de
nuestros clientes y gana comisión por cada cliente que trae. Para un
fundador que no quiere vender en persona, es la forma de que otros vendan
por él. (Los referidos cliente-a-cliente están en referral.py.)

Segmentos por proyecto (segments()):
  TuIAlista  despachos contables y consultores en México  -> correo B2B con
             TODAS las puertas de la prospección (país, bajas, correo de
             negocio, prueba de origen) y solo a la COLA de revisión.
             gestorías en España -> SOLO canales con opt-in (en España el
             correo comercial sin autorización está prohibido, LSSI art. 21;
             ver engine/prospecting/compliance.py).
  Last-Mile  agencias Shopify / Tiendanube / WooCommerce y consultores de
             logística -> correo B2B con las mismas puertas, a la cola.
  Yayika     creadoras y redes de mujeres -> SOLO por formulario de
             solicitud. Nunca correo ni mensajes en frío (B2C: candado
             prospecting.b2c).

Nada se envía: queue_outreach() deja borradores en
reports/growth/partners_queue/<proyecto>.jsonl para que Edgar los revise; el
envío real iría por la campaña de Instantly de socios (mismo esquema que
PROSPECCION.md), que hoy NO existe.

partner_kit() arma el one-pager del programa en cada idioma con los términos
de comisión LEÍDOS de config/growth.yaml (affiliate:). Si un término dice
"EDGAR decide", el kit sale marcado como BORRADOR y ese término como
"por confirmar": nunca se inventa una comisión.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.growth.settings import growth_config, is_unset
from engine.prospecting import compliance, suppression, icp as icp_mod
from engine.prospecting.messages import banned_phrases, COUNTRY_LANG

QUEUE_DIR = REPO_ROOT / "reports" / "growth" / "partners_queue"
KIT_DIR = REPO_ROOT / "estrategia" / "socios"

COLD = 'cold_b2b_gated'          # correo B2B con todas las puertas, solo a cola
OPTIN = 'optin_only'             # solo canales donde la persona levanta la mano
APPLICATION = 'application_only' # solo formulario de solicitud


def segments(project_id: str) -> list:
    if project_id == 'tuialista':
        return [
            {'id': 'despachos_mx', 'channel': COLD, 'countries': ['MX'],
             'who': 'Despachos contables, asesores fiscales y consultores administrativos en México',
             'discovery_keywords': ['contable', 'contabilidad', 'asesoría fiscal',
                                    'consultoría administrativa'],
             'why': 'Atienden a muchas pymes con el mismo papeleo que resuelve TuIAlista '
                    '(facturas del mes, complementos de pago, quién debe).'},
            {'id': 'gestorias_es', 'channel': OPTIN, 'countries': ['ES'],
             'who': 'Gestorías y asesorías en España',
             'optin_channels': [
                 'Formulario de solicitud de socios en tuialista.com (ellos lo llenan)',
                 'Patrocinio de boletines de asociaciones o colegios profesionales que '
                 'escriben a SUS suscriptores (el envío lo hace la asociación)',
                 'Webinar o charla en eventos del sector a los que la gente se inscribe',
                 'Contenido en LinkedIn y en el blog que lleve al formulario',
                 'Responder solo a quien escribe primero o pide información'],
             'why': 'Mismo perfil que los despachos de México, pero en España el correo '
                    'comercial sin autorización previa está prohibido (LSSI art. 21).'},
        ]
    if project_id == 'lastmile':
        return [
            {'id': 'agencias_ecommerce', 'channel': COLD, 'countries': ['MX', 'BR'],
             'who': 'Agencias que montan tiendas en Shopify, Tiendanube (Nuvemshop) y WooCommerce',
             'discovery_keywords': ['agencia shopify', 'agencia tiendanube', 'agencia woocommerce',
                                    'agencia de comercio electrónico'],
             'why': 'Sus clientes venden en línea y necesitan repartir; la agencia recomienda '
                    'la herramienta de entregas.'},
            {'id': 'consultores_logistica', 'channel': COLD, 'countries': ['MX'],
             'who': 'Consultores de logística y última milla',
             'discovery_keywords': ['consultoría logística', 'consultor de logística'],
             'why': 'Asesoran a empresas de reparto que pagan comisión por envío.'},
        ]
    if project_id == 'yayika':
        return [
            {'id': 'creadoras', 'channel': APPLICATION, 'countries': [],
             'who': 'Creadoras de contenido sobre ciclo, productividad, finanzas o negociación',
             'optin_channels': ['Formulario de "Gana con Yayika" (ellas solicitan)',
                                'Enlace al formulario en el sitio, la app y las redes de Yayika'],
             'why': 'Su comunidad confía en ellas; ganan comisión por cada membresía.'},
            {'id': 'redes_mujeres', 'channel': APPLICATION, 'countries': [],
             'who': 'Redes, asociaciones y comunidades de mujeres que trabajan o emprenden',
             'optin_channels': ['Formulario de solicitud', 'Respuesta a quien escribe primero'],
             'why': 'Programas para sus miembras; la alianza se acuerda a mano con Edgar.'},
        ]
    return []


def segment(project_id: str, segment_id: str) -> dict:
    for s in segments(project_id):
        if s['id'] == segment_id:
            return s
    return {}


# ── Términos (leídos de config, nunca inventados) ────────────────────────
TERM_KEYS = ('commission_pct', 'recurring', 'cookie_days', 'payout', 'apply_url')


def terms(gcfg: dict) -> dict:
    a = gcfg.get('affiliate') or {}
    out = {k: (None if is_unset(a.get(k)) else a.get(k)) for k in TERM_KEYS}
    out['name'] = a.get('name') or ''
    if out['apply_url'] and not str(out['apply_url']).startswith('https://'):
        out['apply_url'] = None
    out['missing'] = [k for k in TERM_KEYS if out[k] is None]
    return out


# ── Primer contacto a socios B2B (solo a la cola) ────────────────────────
OPENER = {
    'es': {'subject': '{company}: programa de socios de {brand}',
           'opener': 'Hola, equipo de {company}. Vi su correo en {source}. {why_line} Tenemos un programa de socios: '
                     '{commission}. Si les interesa, aquí están los detalles y la solicitud: {apply_url}',
           'rec': '{pct} % de comisión recurrente mientras el cliente siga pagando',
           'once': '{pct} % de comisión por cada cliente que llegue con su enlace'},
    'en': {'subject': '{company}: {brand} partner program',
           'opener': 'Hi {company} team. I found your email on {source}. {why_line} We have a partner program: '
                     '{commission}. If you are interested, details and the application are here: {apply_url}',
           'rec': '{pct}% recurring commission for as long as the customer keeps paying',
           'once': '{pct}% commission for every customer who signs up with your link'},
    'pt': {'subject': '{company}: programa de parceiros da {brand}',
           'opener': 'Olá, equipe {company}. Encontrei seu e-mail em {source}. {why_line} Temos um programa de parceiros: '
                     '{commission}. Se tiverem interesse, os detalhes e a inscrição estão aqui: {apply_url}',
           'rec': '{pct}% de comissão recorrente enquanto o cliente continuar pagando',
           'once': '{pct}% de comissão por cada cliente que chegar pelo seu link'},
    'fr': {'subject': '{company} : programme partenaires {brand}',
           'opener': "Bonjour l'équipe {company}. J'ai trouvé votre adresse sur {source}. {why_line} Nous avons un "
                     "programme partenaires : {commission}. Si cela vous intéresse, les détails et la candidature sont ici : {apply_url}",
           'rec': '{pct} % de commission récurrente tant que le client continue de payer',
           'once': '{pct} % de commission pour chaque client venu avec votre lien'},
}
WHY_LINE = {
    ('tuialista', 'es'): 'TuIAlista revisa en la computadora del negocio las facturas del mes y los complementos de pago, y muestra quién le debe.',
    ('lastmile', 'es'): 'Last-Mile es una plataforma de reparto con la marca de cada empresa, a precio fijo y sin comisión por envío.',
    ('lastmile', 'pt'): 'Last-Mile é uma plataforma de entregas com a marca de cada empresa, a preço fixo e sem comissão por entrega.',
    ('lastmile', 'en'): "Last-Mile is a delivery platform under each company's own brand, at a flat price with no per-delivery commission.",
    ('tuialista', 'en'): 'TuIAlista checks monthly invoices and payment receipts on the business computer and shows who owes money.',
}


def render_opener(project_id: str, prospect: dict, t: dict, config: dict) -> dict:
    lang = COUNTRY_LANG.get((prospect.get('country') or '').upper(), '')
    tpl = OPENER.get(lang)
    why = WHY_LINE.get((project_id, lang))
    reasons = []
    if not tpl or not why:
        reasons.append(f"sin texto de socios en '{lang or '?'}'")
    if t['commission_pct'] is None or t['recurring'] is None:
        reasons.append('comisión sin definir (affiliate.commission_pct / recurring: EDGAR decide)')
    if not t['apply_url']:
        reasons.append('falta affiliate.apply_url (https)')
    if reasons:
        return {'ok': False, 'reasons': reasons}
    from engine.prospecting.messages import TEMPLATES, _source_label
    source = _source_label(prospect.get('provenance'), TEMPLATES[lang])
    company = (prospect.get('name') or '').strip().title()[:60] or TEMPLATES[lang]['source_web']
    commission = (tpl['rec'] if t['recurring'] is True else tpl['once']).format(pct=t['commission_pct'])
    brand = (config or {}).get('name', project_id)
    subject = tpl['subject'].format(company=company, brand=brand)[:90]
    opener = tpl['opener'].format(company=company, source=source, why_line=why,
                                  commission=commission, apply_url=t['apply_url'])
    bad = banned_phrases(subject + ' ' + opener)
    if bad:
        return {'ok': False, 'reasons': [f'frase prohibida: {b}' for b in bad]}
    return {'ok': True, 'language': lang, 'subject': subject, 'opener': opener, 'reasons': []}


def queue_outreach(project_id: str, config: dict, segment_id: str, prospects: list,
                   gcfg: dict = None, queue_dir: Path = QUEUE_DIR,
                   suppression_path: Path = None) -> dict:
    """Pasa cada prospecto por TODAS las puertas y deja borradores en la cola.
    Nunca envía. Proyectos B2C y segmentos sin correo en frío: nada."""
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    seg = segment(project_id, segment_id)
    if not seg:
        return {'project': project_id, 'error': f'segmento desconocido: {segment_id}'}
    if icp_mod.is_b2c(config):
        return {'project': project_id, 'error': 'proyecto B2C: socios solo por formulario de '
                                                'solicitud, nunca correo ni mensajes en frío'}
    if seg['channel'] != COLD:
        return {'project': project_id, 'error': f"segmento {segment_id}: solo canales con opt-in "
                                                f"({seg['channel']}); no se escribe en frío",
                'optin_channels': seg.get('optin_channels', [])}
    t = terms(gcfg)
    sender = icp_mod.sender(config)
    queue_dir = Path(queue_dir)
    qf = queue_dir / f"{project_id}.jsonl"
    seen = set()
    if qf.exists():
        for line in qf.read_text(encoding='utf-8').splitlines():
            try:
                seen.add(json.loads(line).get('email'))
            except Exception:
                pass
    queued, skipped = [], []
    sp = {'path': suppression_path} if suppression_path else {}
    for p in prospects:
        email = (p.get('email') or '').strip().lower()
        why = []
        country = (p.get('country') or '').upper()
        if country not in seg['countries']:
            why.append(f"{country or '??'} fuera del segmento ({', '.join(seg['countries'])})")
        if suppression.is_suppressed(email, **sp):
            why.append('está en la lista de bajas')
        c = compliance.check(p, sender)
        why += c['reasons']
        msg = render_opener(project_id, p, t, config)
        why += msg.get('reasons', [])
        if email in seen:
            why.append('ya está en la cola')
        if why:
            skipped.append({'email': email, 'reasons': why})
            continue
        rec = {'email': email, 'company': p.get('name', ''), 'country': country,
               'segment': segment_id, 'subject': msg['subject'], 'opener': msg['opener'],
               'language': msg['language'], 'status': 'pendiente_revision',
               'provenance': p.get('provenance') or {},
               'queued_at': datetime.now(timezone.utc).isoformat()}
        queue_dir.mkdir(parents=True, exist_ok=True)
        with open(qf, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        seen.add(email)
        queued.append(email)
    return {'project': project_id, 'segment': segment_id, 'en_cola': len(queued),
            'omitidos': skipped, 'envia': False}


# ── Kit del programa (one-pager por idioma) ──────────────────────────────
KIT = {
    'es': {'title': 'Kit para socios', 'draft': 'BORRADOR: faltan términos por confirmar ({missing}). No lo publiques así.',
           'what': 'Qué es', 'who': 'Para quién es este programa', 'how': 'Cómo funciona',
           's1': 'Llenas la solicitud.', 's2': 'Si te aceptamos, recibes tu enlace de socio.',
           's3': 'Recomiendas el producto a quien de verdad le sirva; ganas comisión por cada cliente que llegue con tu enlace.',
           'terms': 'Términos', 'commission': 'Comisión', 'recurring': 'Recurrente', 'cookie': 'Vigencia del enlace',
           'payout': 'Pago', 'yes': 'sí, mientras el cliente siga pagando', 'no': 'no, solo la primera venta',
           'tbd': 'por confirmar', 'days': '{n} días', 'rules': 'Reglas',
           'r1': 'Recomienda con honestidad: sin prometer resultados ni cifras que no existan.',
           'r2': 'Nada de spam ni mensajes en frío a personas.', 'apply': 'Solicitud'},
    'en': {'title': 'Partner kit', 'draft': 'DRAFT: terms still to be confirmed ({missing}). Do not publish as is.',
           'what': 'What it is', 'who': 'Who this program is for', 'how': 'How it works',
           's1': 'Fill in the application.', 's2': "If you're accepted, you get your partner link.",
           's3': 'Recommend the product to people it really helps; you earn a commission for every customer who signs up with your link.',
           'terms': 'Terms', 'commission': 'Commission', 'recurring': 'Recurring', 'cookie': 'Link attribution window',
           'payout': 'Payout', 'yes': 'yes, for as long as the customer keeps paying', 'no': 'no, first sale only',
           'tbd': 'to be confirmed', 'days': '{n} days', 'rules': 'Rules',
           'r1': "Recommend honestly: don't promise results or numbers that don't exist.",
           'r2': 'No spam and no cold messages to individuals.', 'apply': 'Application'},
    'pt': {'title': 'Kit para parceiros', 'draft': 'RASCUNHO: faltam termos a confirmar ({missing}). Não publique assim.',
           'what': 'O que é', 'who': 'Para quem é este programa', 'how': 'Como funciona',
           's1': 'Você preenche a inscrição.', 's2': 'Se for aceito, recebe seu link de parceiro.',
           's3': 'Indique o produto para quem realmente precisa; você ganha comissão por cada cliente que chegar pelo seu link.',
           'terms': 'Termos', 'commission': 'Comissão', 'recurring': 'Recorrente', 'cookie': 'Validade do link',
           'payout': 'Pagamento', 'yes': 'sim, enquanto o cliente continuar pagando', 'no': 'não, só a primeira venda',
           'tbd': 'a confirmar', 'days': '{n} dias', 'rules': 'Regras',
           'r1': 'Indique com honestidade: sem prometer resultados ou números que não existem.',
           'r2': 'Nada de spam nem mensagens frias para pessoas.', 'apply': 'Inscrição'},
    'fr': {'title': 'Kit partenaire', 'draft': 'BROUILLON : conditions encore à confirmer ({missing}). Ne pas publier en l\'état.',
           'what': "Ce que c'est", 'who': 'À qui s\'adresse ce programme', 'how': 'Comment ça marche',
           's1': 'Vous remplissez la candidature.', 's2': 'Si vous êtes accepté, vous recevez votre lien partenaire.',
           's3': 'Recommandez le produit à ceux à qui il sert vraiment ; vous touchez une commission pour chaque client venu avec votre lien.',
           'terms': 'Conditions', 'commission': 'Commission', 'recurring': 'Récurrente', 'cookie': "Durée d'attribution du lien",
           'payout': 'Paiement', 'yes': 'oui, tant que le client continue de payer', 'no': 'non, première vente uniquement',
           'tbd': 'à confirmer', 'days': '{n} jours', 'rules': 'Règles',
           'r1': "Recommandez honnêtement : sans promettre de résultats ni de chiffres qui n'existent pas.",
           'r2': 'Pas de spam ni de messages non sollicités à des particuliers.', 'apply': 'Candidature'},
    'de': {'title': 'Partner-Kit', 'draft': 'ENTWURF: Bedingungen noch offen ({missing}). So nicht veröffentlichen.',
           'what': 'Worum es geht', 'who': 'Für wen das Programm ist', 'how': "So funktioniert's",
           's1': 'Du füllst die Bewerbung aus.', 's2': 'Wirst du angenommen, bekommst du deinen Partnerlink.',
           's3': 'Empfiehl das Produkt Menschen, denen es wirklich hilft; für jeden Kunden über deinen Link bekommst du Provision.',
           'terms': 'Bedingungen', 'commission': 'Provision', 'recurring': 'Wiederkehrend', 'cookie': 'Zuordnungsdauer des Links',
           'payout': 'Auszahlung', 'yes': 'ja, solange der Kunde zahlt', 'no': 'nein, nur der erste Verkauf',
           'tbd': 'noch offen', 'days': '{n} Tage', 'rules': 'Regeln',
           'r1': 'Empfiehl ehrlich: keine Versprechen zu Ergebnissen oder Zahlen, die es nicht gibt.',
           'r2': 'Kein Spam und keine unaufgeforderten Nachrichten an Privatpersonen.', 'apply': 'Bewerbung'},
    'it': {'title': 'Kit per i partner', 'draft': 'BOZZA: termini ancora da confermare ({missing}). Non pubblicarla così.',
           'what': "Che cos'è", 'who': 'A chi è rivolto il programma', 'how': 'Come funziona',
           's1': 'Compili la candidatura.', 's2': 'Se vieni accettato, ricevi il tuo link da partner.',
           's3': 'Consiglia il prodotto a chi ne ha davvero bisogno; guadagni una commissione per ogni cliente che arriva dal tuo link.',
           'terms': 'Termini', 'commission': 'Commissione', 'recurring': 'Ricorrente', 'cookie': 'Durata di attribuzione del link',
           'payout': 'Pagamento', 'yes': 'sì, finché il cliente continua a pagare', 'no': 'no, solo la prima vendita',
           'tbd': 'da confermare', 'days': '{n} giorni', 'rules': 'Regole',
           'r1': 'Consiglia con onestà: senza promettere risultati o numeri che non esistono.',
           'r2': 'Niente spam né messaggi non richiesti a privati.', 'apply': 'Candidatura'},
    'nl': {'title': 'Partnerkit', 'draft': 'CONCEPT: voorwaarden nog niet bevestigd ({missing}). Zo niet publiceren.',
           'what': 'Wat het is', 'who': 'Voor wie dit programma is', 'how': 'Hoe het werkt',
           's1': 'Je vult de aanmelding in.', 's2': 'Word je geaccepteerd, dan krijg je je partnerlink.',
           's3': 'Raad het product aan bij wie er echt iets aan heeft; je krijgt commissie voor elke klant die via jouw link komt.',
           'terms': 'Voorwaarden', 'commission': 'Commissie', 'recurring': 'Terugkerend', 'cookie': 'Toewijzingsduur van de link',
           'payout': 'Uitbetaling', 'yes': 'ja, zolang de klant blijft betalen', 'no': 'nee, alleen de eerste verkoop',
           'tbd': 'nog te bevestigen', 'days': '{n} dagen', 'rules': 'Regels',
           'r1': 'Raad eerlijk aan: beloof geen resultaten of cijfers die niet bestaan.',
           'r2': 'Geen spam en geen ongevraagde berichten aan particulieren.', 'apply': 'Aanmelding'},
    'zh': {'title': '合作伙伴资料包', 'draft': '草稿：以下条款尚待确认（{missing}）。请勿直接发布。',
           'what': '产品简介', 'who': '适合谁加入', 'how': '如何运作',
           's1': '填写申请。', 's2': '通过审核后，你会获得专属合作链接。',
           's3': '把产品推荐给真正需要的人；每有一位客户通过你的链接加入，你就获得佣金。',
           'terms': '条款', 'commission': '佣金', 'recurring': '持续分成', 'cookie': '链接归因期',
           'payout': '结算', 'yes': '是，只要客户持续付费', 'no': '否，仅首笔订单',
           'tbd': '待确认', 'days': '{n} 天', 'rules': '规则',
           'r1': '如实推荐：不承诺不存在的效果或数字。', 'r2': '不发垃圾信息，不向个人发送未经请求的消息。', 'apply': '申请'},
    'ja': {'title': 'パートナー向け資料', 'draft': '下書き：未確定の条件があります（{missing}）。このまま公開しないでください。',
           'what': '製品について', 'who': '対象となる方', 'how': '仕組み',
           's1': '申込フォームに記入します。', 's2': '承認されると、パートナー専用リンクが届きます。',
           's3': '本当に役立つ方に製品をおすすめしてください。リンク経由でお客様が増えるごとに報酬をお支払いします。',
           'terms': '条件', 'commission': '報酬', 'recurring': '継続報酬', 'cookie': 'リンクの有効期間',
           'payout': '支払い', 'yes': 'あり（お客様が支払いを続ける限り）', 'no': 'なし（初回のみ）',
           'tbd': '未確定', 'days': '{n} 日', 'rules': 'ルール',
           'r1': '誠実におすすめしてください。存在しない成果や数字は約束しないでください。',
           'r2': 'スパムや個人への一方的なメッセージは禁止です。', 'apply': 'お申し込み'},
    'ko': {'title': '파트너 키트', 'draft': '초안: 아직 확정되지 않은 조건이 있습니다({missing}). 이대로 게시하지 마세요.',
           'what': '제품 소개', 'who': '이 프로그램의 대상', 'how': '진행 방식',
           's1': '신청서를 작성합니다.', 's2': '승인되면 파트너 링크를 받습니다.',
           's3': '정말 도움이 될 분께 제품을 추천하세요. 링크로 가입한 고객마다 수수료를 받습니다.',
           'terms': '조건', 'commission': '수수료', 'recurring': '반복 지급', 'cookie': '링크 유효 기간',
           'payout': '지급', 'yes': '예, 고객이 결제를 유지하는 동안', 'no': '아니요, 첫 결제만',
           'tbd': '확정 예정', 'days': '{n}일', 'rules': '규칙',
           'r1': '정직하게 추천하세요. 없는 성과나 수치를 약속하지 마세요.', 'r2': '스팸이나 개인에게 보내는 원치 않는 메시지는 금지입니다.', 'apply': '신청'},
    'ar': {'title': 'حقيبة الشركاء', 'draft': 'مسودة: شروط لم تُؤكَّد بعد ({missing}). لا تنشرها بهذا الشكل.',
           'what': 'ما هو المنتج', 'who': 'لمن هذا البرنامج', 'how': 'كيف يعمل',
           's1': 'تملأ طلب الانضمام.', 's2': 'إذا قُبلت، تحصل على رابط الشريك الخاص بك.',
           's3': 'رشّح المنتج لمن يحتاجه فعلًا؛ تحصل على عمولة عن كل عميل يأتي عبر رابطك.',
           'terms': 'الشروط', 'commission': 'العمولة', 'recurring': 'متكررة', 'cookie': 'مدة احتساب الرابط',
           'payout': 'الدفع', 'yes': 'نعم، ما دام العميل يواصل الدفع', 'no': 'لا، أول عملية بيع فقط',
           'tbd': 'قيد التأكيد', 'days': '{n} يومًا', 'rules': 'القواعد',
           'r1': 'رشّح بصدق: لا تعد بنتائج أو أرقام غير موجودة.', 'r2': 'لا رسائل مزعجة ولا رسائل غير مطلوبة إلى الأفراد.', 'apply': 'طلب الانضمام'},
    'hi': {'title': 'पार्टनर किट', 'draft': 'ड्राफ़्ट: कुछ शर्तें अभी तय नहीं हैं ({missing})। इसे ऐसे ही प्रकाशित न करें।',
           'what': 'यह क्या है', 'who': 'यह प्रोग्राम किसके लिए है', 'how': 'यह कैसे काम करता है',
           's1': 'आवेदन भरें।', 's2': 'स्वीकार होने पर आपको अपना पार्टनर लिंक मिलेगा।',
           's3': 'प्रोडक्ट उन्हीं को सुझाएँ जिनके सच में काम आए; आपके लिंक से आने वाले हर ग्राहक पर आपको कमीशन मिलेगा।',
           'terms': 'शर्तें', 'commission': 'कमीशन', 'recurring': 'आवर्ती', 'cookie': 'लिंक की वैधता अवधि',
           'payout': 'भुगतान', 'yes': 'हाँ, जब तक ग्राहक भुगतान करता रहे', 'no': 'नहीं, सिर्फ़ पहली बिक्री',
           'tbd': 'तय होना बाकी', 'days': '{n} दिन', 'rules': 'नियम',
           'r1': 'ईमानदारी से सुझाएँ: ऐसे नतीजों या आँकड़ों का वादा न करें जो मौजूद नहीं।', 'r2': 'कोई स्पैम नहीं, और व्यक्तियों को बिना माँगे संदेश नहीं।', 'apply': 'आवेदन'},
}

# Qué es el producto y para quién es el programa, por idioma.
PRODUCT_LINE = {
    'tuialista': {
        'es': 'TuIAlista: agentes que hacen el papeleo de un negocio en su computadora, sin aprender IA (quién le debe, facturas del mes, complementos de pago, contratos, Excel). Licencia mensual por agente desde 19 USD, con 7 días de prueba.',
        'en': 'TuIAlista: agents that handle a business\'s paperwork on its own computer, without learning AI (who owes them, monthly invoices, payment receipts, contracts, Excel). Monthly license per agent from USD 19, with a 7-day trial.',
        'pt': 'TuIAlista: agentes que cuidam da papelada de um negócio no próprio computador, sem aprender IA (quem deve, notas do mês, comprovantes de pagamento, contratos, Excel). Licença mensal por agente a partir de 19 USD, com 7 dias de teste.',
        'fr': "TuIAlista : des agents qui font la paperasse d'une entreprise sur son propre ordinateur, sans apprendre l'IA (qui lui doit de l'argent, factures du mois, justificatifs de paiement, contrats, Excel). Licence mensuelle par agent dès 19 USD, avec 7 jours d'essai.",
        'de': 'TuIAlista: Agenten, die den Papierkram eines Unternehmens auf dem eigenen Computer erledigen, ohne KI lernen zu müssen (wer Geld schuldet, Monatsrechnungen, Zahlungsbelege, Verträge, Excel). Monatliche Lizenz pro Agent ab 19 USD, mit 7 Tagen Test.',
        'it': "TuIAlista: agenti che sbrigano le pratiche di un'attività sul suo computer, senza imparare l'IA (chi deve soldi, fatture del mese, ricevute di pagamento, contratti, Excel). Licenza mensile per agente da 19 USD, con 7 giorni di prova.",
    },
    'lastmile': {
        'es': 'Last-Mile: plataforma de reparto con la marca de cada empresa: rutas, rastreo en tiempo real para sus clientes, CFDI 4.0 con Carta Porte y cobros por OXXO y SPEI. Precio fijo al mes (999, 2,499 o 5,999 MXN), sin comisión por envío.',
        'en': "Last-Mile: a delivery platform under each company's own brand: routing, real-time tracking for customers, CFDI 4.0 invoicing with Carta Porte and OXXO/SPEI payments in Mexico. Flat monthly price (MXN 999, 2,499 or 5,999), no per-delivery commission.",
        'pt': 'Last-Mile: plataforma de entregas com a marca de cada empresa: rotas e rastreamento em tempo real para os clientes. Preço fixo mensal (999, 2.499 ou 5.999 MXN), sem comissão por entrega.',
        'fr': "Last-Mile : une plateforme de livraison aux couleurs de chaque entreprise : itinéraires et suivi en temps réel pour ses clients. Prix mensuel fixe (999, 2 499 ou 5 999 MXN), sans commission par livraison.",
        'de': 'Last-Mile: eine Lieferplattform unter der Marke des jeweiligen Unternehmens: Routenplanung und Echtzeit-Tracking für die Kunden. Fester Monatspreis (999, 2.499 oder 5.999 MXN), ohne Provision pro Lieferung.',
        'it': "Last-Mile: una piattaforma di consegne con il marchio di ogni azienda: percorsi e tracciamento in tempo reale per i clienti. Prezzo mensile fisso (999, 2.499 o 5.999 MXN), senza commissioni per consegna.",
        'nl': 'Last-Mile: een bezorgplatform onder het eigen merk van elk bedrijf: routeplanning en live tracking voor klanten. Vaste maandprijs (999, 2.499 of 5.999 MXN), zonder commissie per levering.',
        'zh': 'Last-Mile：以各公司自有品牌运营的配送平台，提供路线规划和面向客户的实时追踪。按月固定收费（999、2,499 或 5,999 墨西哥比索），不按单抽佣。',
        'ja': 'Last-Mile：各社のブランドで運用できる配送プラットフォーム。ルート作成とお客様向けのリアルタイム追跡に対応。月額固定（999／2,499／5,999 メキシコペソ）で、配送ごとの手数料はありません。',
        'ko': 'Last-Mile: 각 회사의 브랜드로 운영하는 배송 플랫폼. 경로 계획과 고객용 실시간 추적을 제공합니다. 월 고정 요금(999, 2,499 또는 5,999 멕시코 페소), 건당 수수료 없음.',
        'ar': 'Last-Mile: منصة توصيل باسم علامة كل شركة: تخطيط المسارات وتتبّع مباشر للعملاء. سعر شهري ثابت (999 أو 2,499 أو 5,999 بيزو مكسيكي) دون عمولة على كل توصيل.',
        'hi': 'Last-Mile: हर कंपनी के अपने ब्रांड वाला डिलीवरी प्लेटफ़ॉर्म: रूट प्लानिंग और ग्राहकों के लिए रीयल-टाइम ट्रैकिंग। तय मासिक कीमत (999, 2,499 या 5,999 MXN), हर डिलीवरी पर कोई कमीशन नहीं।',
    },
    'yayika': {
        'es': 'Yayika: la app para mujeres que trabajan o tienen negocio: planea tu semana según la fase de tu ciclo, ordena tu dinero y prepárate para negociar. Membresías de 179, 349 y 549 MXN al mes. Los datos de ciclo son de cada usuaria.',
        'en': 'Yayika: the app for women who work or run a business: plan your week around your cycle phase, sort out your money and get ready to negotiate. Memberships at MXN 179, 349 and 549 per month. Cycle data belongs to each user.',
        'pt': 'Yayika: o app para mulheres que trabalham ou têm um negócio: planeje a semana conforme a fase do ciclo, organize o dinheiro e prepare-se para negociar. Assinaturas de 179, 349 e 549 MXN por mês. Os dados de ciclo são de cada usuária.',
        'fr': "Yayika : l'appli pour les femmes qui travaillent ou ont une entreprise : planifier sa semaine selon la phase de son cycle, gérer son argent et se préparer à négocier. Abonnements à 179, 349 et 549 MXN par mois. Les données de cycle appartiennent à chaque utilisatrice.",
        'de': 'Yayika: die App für Frauen, die arbeiten oder ein Business führen: die Woche nach der Zyklusphase planen, Finanzen ordnen und sich aufs Verhandeln vorbereiten. Mitgliedschaften für 179, 349 und 549 MXN im Monat. Die Zyklusdaten gehören jeder Nutzerin selbst.',
    },
}
WHO_LINE = {
    'tuialista': {
        'es': 'Despachos contables, asesores fiscales, gestorías y consultores que atienden a pequeños negocios.',
        'en': 'Accounting firms, tax advisors and consultants who serve small businesses.',
        'pt': 'Escritórios de contabilidade, consultores fiscais e consultores que atendem pequenos negócios.',
        'fr': 'Cabinets comptables, conseillers fiscaux et consultants qui accompagnent les petites entreprises.',
        'de': 'Steuerkanzleien, Buchhaltungsbüros und Berater, die kleine Unternehmen betreuen.',
        'it': 'Studi contabili, consulenti fiscali e consulenti che seguono piccole attività.',
    },
    'lastmile': {
        'es': 'Agencias de Shopify, Tiendanube y WooCommerce, y consultores de logística que asesoran a empresas de reparto.',
        'en': 'Shopify, Tiendanube and WooCommerce agencies, and logistics consultants who advise delivery companies.',
        'pt': 'Agências de Shopify, Nuvemshop e WooCommerce, e consultores de logística que atendem empresas de entrega.',
        'fr': 'Agences Shopify, Tiendanube et WooCommerce, et consultants en logistique qui conseillent des entreprises de livraison.',
        'de': 'Shopify-, Tiendanube- und WooCommerce-Agenturen sowie Logistikberater, die Lieferunternehmen beraten.',
        'it': 'Agenzie Shopify, Tiendanube e WooCommerce, e consulenti logistici che seguono aziende di consegne.',
        'nl': 'Shopify-, Tiendanube- en WooCommerce-bureaus en logistiek adviseurs die bezorgbedrijven adviseren.',
        'zh': 'Shopify、Tiendanube 和 WooCommerce 建站服务商，以及为配送企业提供咨询的物流顾问。',
        'ja': 'Shopify・Tiendanube・WooCommerce の制作代理店、配送会社を支援する物流コンサルタントの方。',
        'ko': 'Shopify, Tiendanube, WooCommerce 에이전시와 배송 회사를 자문하는 물류 컨설턴트.',
        'ar': 'وكالات Shopify وTiendanube وWooCommerce، ومستشارو اللوجستيات الذين يقدّمون المشورة لشركات التوصيل.',
        'hi': 'Shopify, Tiendanube और WooCommerce एजेंसियाँ, और डिलीवरी कंपनियों को सलाह देने वाले लॉजिस्टिक्स कंसल्टेंट।',
    },
    'yayika': {
        'es': 'Creadoras de contenido y redes de mujeres que hablan de ciclo, productividad, dinero o negociación. Solo por solicitud.',
        'en': 'Content creators and women\'s networks who talk about cycles, productivity, money or negotiation. By application only.',
        'pt': 'Criadoras de conteúdo e redes de mulheres que falam de ciclo, produtividade, dinheiro ou negociação. Só por inscrição.',
        'fr': "Créatrices de contenu et réseaux de femmes qui parlent de cycle, de productivité, d'argent ou de négociation. Sur candidature uniquement.",
        'de': 'Content-Creatorinnen und Frauennetzwerke, die über Zyklus, Produktivität, Geld oder Verhandeln sprechen. Nur auf Bewerbung.',
    },
}


def partner_kit(project_id: str, lang: str, config: dict = None, gcfg: dict = None) -> dict:
    """One-pager del programa en Markdown. {'markdown', 'draft', 'missing'}"""
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    k = KIT.get(lang)
    product = (PRODUCT_LINE.get(project_id) or {}).get(lang)
    who = (WHO_LINE.get(project_id) or {}).get(lang)
    if not k or not product or not who:
        return {'ok': False, 'reasons': [f'sin textos del kit en {lang}']}
    t = terms(gcfg)

    def val(key):
        v = t[key]
        if v is None:
            return k['tbd']
        if key == 'commission_pct':
            return f"{v} %"
        if key == 'recurring':
            return k['yes'] if v is True else k['no']
        if key == 'cookie_days':
            return k['days'].format(n=v)
        if key == 'payout' and isinstance(v, dict):
            return v.get(lang) or k['tbd']
        return str(v)

    name = t['name'] or project_id
    lines = [f"# {name} — {k['title']}", '']
    if t['missing']:
        lines += [f"> **{k['draft'].format(missing=', '.join(t['missing']))}**", '']
    lines += [f"## {k['what']}", product, '', f"## {k['who']}", who, '',
              f"## {k['how']}", f"1. {k['s1']}", f"2. {k['s2']}", f"3. {k['s3']}", '',
              f"## {k['terms']}",
              f"- {k['commission']}: {val('commission_pct')}",
              f"- {k['recurring']}: {val('recurring')}",
              f"- {k['cookie']}: {val('cookie_days')}",
              f"- {k['payout']}: {val('payout')}", '',
              f"## {k['rules']}", f"- {k['r1']}", f"- {k['r2']}", '',
              f"## {k['apply']}", val('apply_url'), '']
    return {'ok': True, 'markdown': "\n".join(lines), 'draft': bool(t['missing']),
            'missing': t['missing']}


def write_kits(project_id: str, config: dict, gcfg: dict = None, out_dir: Path = KIT_DIR) -> dict:
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    written, skipped = [], []
    for lang in (config or {}).get('languages') or []:
        kit = partner_kit(project_id, lang, config, gcfg)
        if not kit.get('ok'):
            skipped.append({'language': lang, 'reasons': kit['reasons']})
            continue
        f = Path(out_dir) / project_id / f"{lang}.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(kit['markdown'], encoding='utf-8')
        written.append(str(f))
    return {'project': project_id, 'written': written, 'skipped': skipped,
            'draft': bool(terms(gcfg)['missing'])}


if __name__ == "__main__":
    import os, tempfile, shutil
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp(prefix='partners_'))
    try:
        sp, q = tmp / 'supp.json', tmp / 'q'
        tcfg = {'name': 'TuIAlista', 'domain': 'tuialista.com', 'languages': ['es', 'en', 'pt', 'fr', 'de', 'it'],
                'prospecting': {'sender': {'address': 'Calle 1 #2, Col. Centro, 06000 CDMX, México',
                                           'privacy_url': 'https://tuialista.com/legal/privacidad/'}}}
        g_ok = {'affiliate': {'name': 'Programa de afiliados TuIAlista', 'commission_pct': 30, 'recurring': True,
                              'cookie_days': 'EDGAR decide', 'payout': 'EDGAR decide',
                              'apply_url': 'https://tuialista.com/afiliados/'}}
        prov = {'source_type': 'denue_inegi', 'source_url': 'DENUE', 'collected_at': '2027-01-10'}
        pros = [
            {'name': 'Despacho A', 'email': 'contacto@a.mx', 'website': 'https://a.mx', 'country': 'MX',
             'category': 'contabilidad', 'provenance': prov},
            {'name': 'Juan', 'email': 'juan@gmail.com', 'website': 'https://j.mx', 'country': 'MX',
             'category': 'contabilidad', 'provenance': prov},
            {'name': 'Gestoría B', 'email': 'info@b.es', 'website': 'https://b.es', 'country': 'ES',
             'category': 'gestoría', 'provenance': prov},
            {'name': 'Kanzlei', 'email': 'info@k.de', 'website': 'https://k.de', 'country': 'DE',
             'category': 'Steuer', 'provenance': prov},
        ]
        suppression.add('baja@c.mx', 'baja', path=sp)
        pros.append({'name': 'C', 'email': 'baja@c.mx', 'website': 'https://c.mx', 'country': 'MX',
                     'category': 'contabilidad', 'provenance': prov})
        r = queue_outreach('tuialista', tcfg, 'despachos_mx', pros, g_ok, queue_dir=q, suppression_path=sp)
        assert r['en_cola'] == 1 and r['envia'] is False, r
        reasons = {s['email']: ' '.join(s['reasons']) for s in r['omitidos']}
        assert 'ES' in reasons['info@b.es'] and 'LSSI' in reasons['info@b.es'], 'España: prohibido en frío'
        assert 'UWG' in reasons['info@k.de'] and 'bajas' in reasons['baja@c.mx']
        assert 'personal' in reasons['juan@gmail.com']
        rec = json.loads((q / 'tuialista.jsonl').read_text(encoding='utf-8').splitlines()[0])
        assert rec['status'] == 'pendiente_revision' and '30 % de comisión recurrente' in rec['opener']
        assert queue_outreach('tuialista', tcfg, 'despachos_mx', pros[:1], g_ok, queue_dir=q,
                              suppression_path=sp)['en_cola'] == 0, 'sin duplicados en la cola'
        # gestorías España: solo canales con opt-in
        es = queue_outreach('tuialista', tcfg, 'gestorias_es', pros, g_ok, queue_dir=q, suppression_path=sp)
        assert 'opt-in' in es['error'] and es['optin_channels']
        # sin comisión definida: no se escribe
        g_bad = {'affiliate': {'commission_pct': 'EDGAR decide', 'recurring': 'EDGAR decide',
                               'apply_url': 'EDGAR decide'}}
        rb = queue_outreach('tuialista', tcfg, 'despachos_mx', pros[:1], g_bad, queue_dir=tmp / 'q2',
                            suppression_path=sp)
        assert rb['en_cola'] == 0 and 'comisión sin definir' in ' '.join(rb['omitidos'][0]['reasons'])
        # Yayika: nunca en frío (candado B2C), aunque el segmento sea "en frío"
        ycfg = {'name': 'Yayika', 'prospecting': {'b2c': True}, 'languages': ['es', 'en', 'pt', 'fr', 'de']}
        for s in segments('yayika'):
            assert s['channel'] == APPLICATION
            assert 'B2C' in queue_outreach('yayika', ycfg, s['id'], pros, g_ok, queue_dir=q)['error']
        # kits: términos leídos de config; los faltantes salen "por confirmar" y BORRADOR
        kit = partner_kit('tuialista', 'es', tcfg, g_ok)
        assert kit['ok'] and kit['draft'] and '30 %' in kit['markdown'] and 'por confirmar' in kit['markdown']
        assert 'BORRADOR' in kit['markdown'] and 'cookie_days' in kit['markdown']
        full = {'affiliate': dict(g_ok['affiliate'], cookie_days=60, payout='Mensual por transferencia')}
        k2 = partner_kit('tuialista', 'en', tcfg, full)
        assert not k2['draft'] and '60 days' in k2['markdown'] and 'BORRADOR' not in k2['markdown']
        lm = partner_kit('lastmile', 'ja', {}, {'affiliate': {'commission_pct': 'EDGAR decide'}})
        assert lm['ok'] and '未確定' in lm['markdown']
        langs = {'tuialista': ['es', 'en', 'pt', 'fr', 'de', 'it'],
                 'lastmile': ['es', 'en', 'pt', 'fr', 'de', 'zh', 'ja', 'ko', 'ar', 'hi', 'it', 'nl'],
                 'yayika': ['es', 'en', 'pt', 'fr', 'de']}
        for pid, ls in langs.items():
            for l in ls:
                assert partner_kit(pid, l, {}, g_ok)['ok'], (pid, l)
        w = write_kits('yayika', ycfg, {'affiliate': {}}, out_dir=tmp / 'kits')
        assert len(w['written']) == 5 and w['draft']
        print('OK: socios (puertas de prospección, España solo opt-in, Yayika nunca en frío, '
              'sin comisión definida no se escribe, solo cola) + kit por idioma con términos de config')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
