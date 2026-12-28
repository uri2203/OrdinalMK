"""
OrdinalMK — Ventas: respuestas entrantes (es/en/pt/fr), por reglas.

Entrada: lo que devuelve la API de correos/unibox de Instantly (from_address_email,
subject, body{text,html}, timestamp_email, campaign_id, lead) o un CSV/JSON/JSONL
exportado (email, subject, body|text, received_at, project). Se ignora el texto
citado (líneas con ">", "El ... escribió:", "On ... wrote:"...), para que el
"responda BAJA" de nuestro propio pie no cuente como baja.

Categorías (en este orden de prioridad; determinista):
  bounce          rebote → lista de bajas permanente (razón 'rebote')
  unsubscribe     BAJA / stop / unsubscribe / descadastrar / désinscrire →
                  lista de bajas permanente AL MOMENTO (suppression.add)
  auto_reply      fuera de oficina → se reprograma (fecha de regreso o +7 días,
                  siguiente martes/miércoles)
  wrong_person    no es la persona / ya no trabaja → los correos que mencione
                  quedan SOLO como sugerencia para revisión humana; nunca se
                  les escribe en automático
  not_interested  no le interesa → se descarta (no vuelve a la secuencia)
  question        pregunta → BORRADOR con respuestas del FAQ + siguiente paso
  interested      le interesa → BORRADOR con el siguiente paso por su cuenta
                  (prueba de TuIAlista, registro al piloto de Last-Mile)
  unknown         → bandeja de revisión humana

Los borradores van a reports/sales/<proyecto>/drafts/ con estado
pending_approval. NADA SE ENVÍA: aprobar solo cambia el estado; Edgar responde
desde la bandeja de Instantly. Si piden llamada, el borrador lo dice: Edgar
atiende por correo.

Proyecto B2C (Yayika): rechazado (sin borradores ni reprogramación). Si aun así
llega una baja o un rebote, se agrega a la lista de bajas, porque eso solo
protege a la persona y no contacta a nadie.
"""

import csv
import hashlib
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from engine.prospecting import icp as icp_mod, messages, store, suppression  # noqa: E402
from engine.sales import common, playbooks  # noqa: E402

FAQ_DIR = Path(__file__).parent / 'faq'
REVIEW_BELOW = 0.6          # confianza menor → también a revisión humana
EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+')

# Patrones sobre texto sin acentos y en minúsculas.
P = {
    'unsubscribe': [
        r'\bdar(me|nos|lo|la)?\s+de\s+baja\b', r'\b(denme|deme|denos)\s+de\s+baja\b',
        r'\bbaja\s*[,.]?\s*(por\s+favor|gracias)\b', r'\bfavor\s+de\s+dar(me|nos)?\s+de\s+baja',
        r'\bno\s+(me|nos)\s+(vuelva|vuelvan)\s+a\s+(escribir|contactar|enviar|mandar)',
        r'\bno\s+(me|nos)\s+(escriba|escriban|envie|envien|contacte|contacten|mande|manden)\b',
        r'\bno\s+(quiero|queremos|deseo|deseamos)\s+(recibir|que\s+me\s+escriban|mas\s+correos)',
        r'\bno\s+(enviarme|enviarnos|escribirme|escribirnos|contactarme|contactarnos|mandarme|mandarnos)\b',
        r'\b(quit|elimin|borr|sac)(e|en)(me|nos)\s+de\s+(su|la|sus)\s+(lista|base|listas)',
        r'\bunsubscribe\b', r'\bremove\s+(me|us|my\s+e-?mail|our\s+e-?mail)\b',
        r'\btake\s+(me|us)\s+off\b', r'\bstop\s+(emailing|sending|contacting|writing)\b',
        r"\b(do\s+not|don'?t|dont)\s+(email|contact|write\s+to|e-mail)\s+(me|us)\b",
        r'\bopt\s*-?\s*out\b', r'\bno\s+more\s+e-?mails\b',
        r'\bdescadastr', r'\bremov(a|er|am)\s+(o\s+)?(meu|nosso)?\s*(e-?mail|contato|endereco)',
        r'\bnao\s+(quero|queremos|desejo|desejamos)\s+(mais\s+)?receber',
        r'\bpar(e|em)\s+de\s+(enviar|mandar|escrever)', r'\bsair\s+da\s+(sua\s+)?lista',
        r'\bcancelar\s+(a\s+)?inscricao', r'\bnao\s+(me|nos)\s+(envie|enviem|mande|mandem|escreva)',
        r'\bdesinscri', r'\bdesabonn', r'\bretire[rz]?\s*-?\s*moi', r'\bretirez\s*-?\s*nous',
        r"\bne\s+plus\s+(recevoir|m'?\s*ecrire|me\s+contacter|nous\s+contacter)",
        r"\barretez\s+de\s+(m|nous)", r"\bne\s+(m|nous)\s*'?\s*(ecrivez|contactez|envoyez)\s+plus",
        r'\bsupprime[rz]\s+(mon|notre)\s+(adresse|e-?mail)',
    ],
    'unsubscribe_line': [
        r'^\W*(baja|stop|unsubscribe|remove|sair|descadastrar|desinscription|desinscrire|'
        r'desabonner|alto)\W*(por\s+favor|please|merci|obrigad[oa]|gracias)?\W*$',
    ],
    'bounce_from': [r'mailer-daemon', r'postmaster@', r'mail\s*delivery'],
    'bounce': [
        r'\bundeliverable\b', r'delivery\s+status\s+notification', r'mail\s+delivery\s+(failed|subsystem)',
        r'returned\s+mail', r'failure\s+notice', r'no\s+se\s+(pudo|ha\s+podido)\s+entregar',
        r'non\s+remis', r'non\s+distribuable', r'nao\s+(foi\s+)?entregue', r'falha\s+na\s+entrega',
        r'\b550[\s-]5\.1\.1\b', r'address\s+not\s+found', r'user\s+unknown', r'no\s+such\s+user',
        r'mailbox\s+(unavailable|not\s+found)', r'recipient\s+address\s+rejected',
    ],
    'auto_reply': [
        r'out\s+of\s+(the\s+)?office', r'automatic\s+reply', r'auto(matic)?[\s-]?reply', r'autoreply',
        r'respuesta\s+automatica', r'fuera\s+de\s+(la\s+)?oficina', r'estare\s+fuera',
        r'(estoy|me\s+encuentro|estare)\s+de\s+vacaciones', r'\bausente\b', r'\bausencia\b',
        r"i\s*('?m|\s+am)\s+(currently\s+)?(away|out)", r'\bon\s+(vacation|holiday|leave)\b',
        r'i\s+will\s+(be\s+back|return)', r'resposta\s+automatica', r'estou\s+fora',
        r'estarei\s+fora', r'em\s+ferias', r'fora\s+do\s+escritorio', r'reponse\s+automatique',
        r'je\s+suis\s+absent', r'en\s+conge', r"message\s+d'?\s*absence", r'abwesenheit',
    ],
    'wrong_person': [
        r'no\s+soy\s+(la\s+persona|el\s+encargado|la\s+encargada|quien|el\s+indicado|la\s+indicada)',
        r'ya\s+no\s+(trabaja|labora|esta|colabora)\s+(aqui|con\s+nosotros|en\s+la\s+empresa)',
        r'no\s+trabajo\s+(aqui|en\s+esa|en\s+la)', r'le\s+corresponde\s+a',
        r'(el|la)\s+encargad[oa]\s+es', r'wrong\s+person', r'not\s+the\s+right\s+(person|contact)',
        r'no\s+longer\s+(with|works|at|employed)', r'left\s+the\s+company', r'the\s+right\s+person\s+is',
        r'pessoa\s+errada', r'nao\s+sou\s+(a\s+pessoa|o\s+responsavel|a\s+responsavel)',
        r'nao\s+trabalha\s+mais', r'o\s+responsavel\s+e', r'mauvaise\s+personne',
        r'pas\s+la\s+bonne\s+personne', r'ne\s+travaille\s+plus', r'la\s+personne\s+en\s+charge',
        # "escríbale a / contact / fale com…" solo cuenta si va seguido de OTRO correo
        # (así "please email me" o "contactez-moi" no se confunden con un referido)
        r'(contact|reach\s+out\s+to|e-?mail|escribale\s+a|escribanle\s+a|contacte\s+a|dirijase\s+a|'
        r'fale\s+com|entre\s+em\s+contato\s+com|contactez|adressez\s*-?\s*vous\s+a)[^\n@]{0,40}'
        r'[\w.+-]+@[\w-]+\.',
    ],
    'not_interested': [
        r'\bno\s+(nos|me|les)\s+interesa', r'no\s+estamos\s+interesad', r'no\s+estoy\s+interesad',
        r'\bno,?\s+gracias\b', r'\bya\s+(tenemos|contamos\s+con|usamos|trabajamos\s+con)\b',
        r'\bno\s+lo\s+necesitamos\b', r'\bno\s+necesitamos\b', r'\bno\s+por\s+ahora\b',
        r'\bpor\s+el\s+momento\s+no\b', r'not\s+interested', r'\bno\s+thanks?\b', r'no\s+thank\s+you',
        r'we\s+already\s+(have|use)', r"we'?re\s+all\s+set", r'not\s+a\s+(good\s+)?fit',
        r'not\s+right\s+now', r"(don'?t|do\s+not)\s+need", r'nao\s+(temos|tenho)\s+interesse',
        r'sem\s+interesse', r'nao,?\s+obrigad', r'ja\s+(temos|usamos)', r'nao\s+precisamos',
        r'pas\s+interesse', r'non,?\s+merci', r'nous\s+avons\s+deja', r'pas\s+besoin',
        r'ne\s+sommes\s+pas\s+interesse',
    ],
    'interested': [
        r'\b(me|nos)\s+interesa', r'\bmande(me|nos)\b', r'\benvie(me|nos)\b', r'\benviame\b',
        r'\bcuente(me|nos)\b', r'\bquiero\s+(probar|saber|mas|verlo)', r'\bquisiera\b',
        r'\bme\s+gustaria\b', r'\badelante\b', r'\bcon\s+gusto\b', r'\bsi,?\s+por\s+favor\b',
        r'\binterested\b', r'sounds\s+(good|interesting|great)', r'\bsend\s+(me|it|over|the)\b',
        r'tell\s+me\s+more', r"\bi'?d\s+like\b", r'\bwould\s+like\b', r'\byes,?\s+please\b',
        r'\bgo\s+ahead\b', r'tenho\s+interesse', r'temos\s+interesse', r'\bme\s+(mande|envie)\b',
        r'pode\s+(mandar|enviar)', r'\bgostaria\b', r'\bquero\s+(testar|saber)', r'\binteresse\b',
        r'\benvoyez', r'je\s+veux\s+bien', r'\bvolontiers\b', r'pourquoi\s+pas',
        r'\be-?mail\s+me\b', r'\bmore\s+(info|information|details)\b',
        r'\bmas\s+(informacion|info|detalles)\b', r'\bmais\s+(informacoes|detalhes)\b',
        r"\bplus\s+d'?\s*(informations|infos|details)\b",
    ],
    'bare_yes': [r'^\W*(si|yes|sim|oui|ok|okay|claro|sure|va|dale)\W*(gracias|thanks|merci|obrigad[oa])?\W*$'],
    'call': [r'\bllamad', r'\bllam(e|ar|eme|enos)\b', r'\bagend', r'\breunion', r'videollamada',
             r'\bzoom\b', r'\bmeet\b', r'\bcall\b', r'\bphone\b', r'\bmeeting\b', r'ligacao',
             r'\bligar\b', r'reuniao', r'\bappel', r'telephone', r'rendez-vous', r'whatsapp'],
}
QUOTE_MARKERS = [
    r'^\s*>', r'^\s*el\s.+escribi[oó]:\s*$', r'^\s*on\s.+wrote:\s*$', r'^\s*em\s.+escreveu:\s*$',
    r'^\s*le\s.+a\s+[ée]crit\s*:\s*$', r'^\s*-{2,}\s*(original|mensaje original|message d.origine|'
    r'mensagem original)', r'^\s*(de|from|von)\s*:\s.+@', r'^\s*_{5,}\s*$',
]
LANG_HINTS = {
    'es': ['gracias', 'hola', 'favor', 'usted', 'nosotros', 'correo', 'interesa', 'baja', 'cuanto',
           'cuesta', 'estoy', 'saludos', 'precio', 'mande', 'que', 'los', 'las', 'tiene', 'tenemos',
           'pero', 'para', 'por', 'esta', 'mas', 'quiero', 'si'],
    'en': ['thanks', 'thank', 'hello', 'please', 'email', 'interested', 'the', 'you', 'regards',
           'price', 'send', 'would', 'we', 'already', 'can', 'what', 'how', 'is', 'are', 'not',
           'yes', 'it', 'me', 'our', 'use'],
    'pt': ['obrigado', 'obrigada', 'ola', 'voce', 'voces', 'nao', 'quero', 'interesse', 'preco',
           'abracos', 'enviar', 'quanto', 'custa', 'tenho', 'temos', 'sim', 'pode', 'muito', 'gostaria',
           'mais', 'ja', 'em'],
    'fr': ['merci', 'bonjour', 'vous', 'nous', 'interesse', 'prix', 'cordialement', 'envoyez',
           'pas', 'oui', 'combien', 'coute', 'ne', 'plus', 'je', 'est', 'avons', 'mon', 'notre',
           'moi', 'lien', 'non'],
}
MONTH_NUM = {}
for _lang, _ms in common.MONTHS.items():
    for _i, _m in enumerate(_ms, start=1):
        MONTH_NUM[common.strip_accents(_m)] = _i
MONTH_NUM.update({'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'jun': 6, 'jul': 7, 'aug': 8,
                  'sep': 9, 'sept': 9, 'oct': 10, 'nov': 11, 'dec': 12, 'ene': 1, 'abr': 4,
                  'ago': 8, 'dic': 12, 'fev': 2, 'out': 10, 'dez': 12})


# ── entrada ───────────────────────────────────────────────────────────────
def _strip_html(h: str) -> str:
    t = re.sub(r'(?i)<br\s*/?>|</p>|</div>', '\n', h or '')
    t = re.sub(r'<[^>]+>', '', t)
    return re.sub(r'&nbsp;', ' ', t)


def _addr(v) -> str:
    if isinstance(v, list):
        v = v[0] if v else ''
    if isinstance(v, dict):
        v = v.get('email') or v.get('address') or ''
    m = EMAIL_RE.search(str(v or ''))
    return m.group(0).lower() if m else ''


def normalize(item: dict, default_project: str = '') -> dict:
    """Une el formato de Instantly y el de un CSV/JSON exportado."""
    body = item.get('body')
    if isinstance(body, dict):
        text = body.get('text') or _strip_html(body.get('html', ''))
    else:
        text = body or item.get('text') or item.get('content_preview') or item.get('message') or ''
    email = _addr(item.get('from_address_email') or item.get('from_email') or item.get('from')
                  or item.get('email'))
    lead = _addr(item.get('lead_email') or item.get('lead'))
    subject = str(item.get('subject') or '')
    received = str(item.get('timestamp_email') or item.get('timestamp_created')
                   or item.get('received_at') or item.get('ts') or item.get('date') or '')
    rid = str(item.get('id') or item.get('message_id') or '')
    if not rid:
        rid = hashlib.sha256(f'{email}|{subject}|{text}|{received}'.encode()).hexdigest()[:16]
    return {'id': rid, 'email': email, 'lead_email': lead, 'subject': subject,
            'text': str(text), 'received_at': received,
            'campaign_id': str(item.get('campaign_id') or item.get('campaign') or ''),
            'project': str(item.get('project') or default_project or ''),
            'language': str(item.get('language') or ''),
            'direction': str(item.get('direction') or '')}


def load_file(path) -> list:
    """Lee respuestas de un .csv, .json (lista o {'items': [...]}) o .jsonl."""
    p = Path(path)
    raw = p.read_text(encoding='utf-8-sig')
    if p.suffix.lower() == '.csv':
        return list(csv.DictReader(raw.splitlines()))
    if p.suffix.lower() == '.jsonl':
        return [json.loads(l) for l in raw.splitlines() if l.strip()]
    data = json.loads(raw)
    if isinstance(data, dict):
        for k in ('items', 'data', 'replies', 'emails'):
            if isinstance(data.get(k), list):
                return data[k]
        return [data]
    return list(data)


def strip_quoted(text: str) -> str:
    """Quita el texto citado (lo que ya habíamos enviado)."""
    out = []
    for line in (text or '').replace('\r\n', '\n').split('\n'):
        if any(re.search(m, line, re.I) for m in QUOTE_MARKERS):
            break
        out.append(line)
    return '\n'.join(out).strip()


# ── clasificación ─────────────────────────────────────────────────────────
def _hits(key: str, text: str, flags=0) -> list:
    return [p for p in P[key] if re.search(p, text, flags)]


def detect_language(text: str, fallback: str = 'es') -> str:
    t = ' ' + common.strip_accents(text) + ' '
    scores = {l: sum(1 for w in ws if re.search(r'\b' + re.escape(common.strip_accents(w)) + r'\b', t))
              for l, ws in LANG_HINTS.items()}
    best = max(scores.values())
    if best == 0:
        return fallback
    tied = [l for l, s in scores.items() if s == best]
    return fallback if fallback in tied else tied[0]


def classify(reply: dict) -> dict:
    """{'category', 'confidence', 'signals', 'language', 'clean_text', 'asks_for_call'}"""
    r = reply if 'clean_text' in reply else dict(reply)
    clean = strip_quoted(r.get('text', ''))
    subj = common.strip_accents(r.get('subject', ''))
    t = common.strip_accents(clean)
    lang = r.get('language') or detect_language(clean + ' ' + r.get('subject', ''),
                                                r.get('lang_fallback') or 'es')
    sig = {}

    def out(cat, conf):
        return {'category': cat, 'confidence': conf, 'signals': sig, 'language': lang,
                'clean_text': clean, 'asks_for_call': bool(_hits('call', t))}

    sender = (r.get('email') or '').lower()
    if r.get('is_bounce') or any(re.search(p, sender) for p in P['bounce_from']):
        sig['bounce'] = ['remitente de rebote']
        return out('bounce', 0.95)
    b = _hits('bounce', subj + '\n' + common.strip_accents(r.get('text', '')))
    if len(b) >= 2 or (b and any(re.search(p, subj) for p in P['bounce'])):
        sig['bounce'] = b
        return out('bounce', 0.9)
    u = _hits('unsubscribe', t)
    ul = _hits('unsubscribe_line', t, re.M)
    if u or ul:
        sig['unsubscribe'] = u + ul
        return out('unsubscribe', 0.95 if u else 0.9)
    a = _hits('auto_reply', subj + '\n' + t)
    if a or r.get('is_auto_reply'):
        sig['auto_reply'] = a
        return out('auto_reply', 0.9 if any(re.search(p, subj) for p in P['auto_reply']) else 0.8)
    w = _hits('wrong_person', t)
    if w:
        sig['wrong_person'] = w
        return out('wrong_person', 0.8)
    n = _hits('not_interested', t)
    if n:
        sig['not_interested'] = n
        return out('not_interested', 0.85)
    i = _hits('interested', t)
    yes = _hits('bare_yes', t, re.M)
    q = ('?' in clean) or ('¿' in clean)
    if q:
        sig['question'] = ['signo de pregunta']
        if i:
            sig['interested'] = i
        return out('question', 0.75 if i else 0.7)
    if i:
        sig['interested'] = i
        return out('interested', 0.8)
    if yes:
        sig['interested'] = yes
        return out('interested', 0.6)
    return out('unknown', 0.0)


# ── fechas de regreso (fuera de oficina) ──────────────────────────────────
def _parse_received(s: str) -> date:
    try:
        return datetime.fromisoformat(s.replace('Z', '+00:00')).date()
    except (ValueError, AttributeError):
        return date.today()


def return_date(text: str, received: date, lang: str = 'es') -> date:
    """La fecha más lejana (dentro de 90 días) que aparezca en el aviso."""
    t = common.strip_accents(text)
    found = []

    def add(y, m, d):
        try:
            x = date(y, m, d)
        except ValueError:
            return
        if not y_given and x < received:
            try:
                x = date(y + 1, m, d)
            except ValueError:
                return
        if received <= x <= received + timedelta(days=90):
            found.append(x)

    for m in re.finditer(r'\b(\d{4})-(\d{2})-(\d{2})\b', t):
        y_given = True
        add(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    for m in re.finditer(r'\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b', t):
        y_given = bool(m.group(3))
        y = int(m.group(3)) if m.group(3) else received.year
        y = y + 2000 if y < 100 else y
        a, b = int(m.group(1)), int(m.group(2))
        mo, d = (a, b) if lang == 'en' else (b, a)
        add(y, mo, d)
    names = '|'.join(sorted(MONTH_NUM, key=len, reverse=True))
    for m in re.finditer(r'\b(\d{1,2})(?:er)?\s+(?:de\s+)?(' + names + r')\.?(?:\s+(?:de\s+)?(\d{4}))?\b', t):
        y_given = bool(m.group(3))
        add(int(m.group(3)) if m.group(3) else received.year, MONTH_NUM[m.group(2)], int(m.group(1)))
    for m in re.finditer(r'\b(' + names + r')\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?\b', t):
        y_given = bool(m.group(3))
        add(int(m.group(3)) if m.group(3) else received.year, MONTH_NUM[m.group(1)], int(m.group(2)))
    return max(found) if found else None


def resume_date(text: str, received: date, lang: str = 'es') -> dict:
    back = return_date(text, received, lang)
    base = common.add_business_days(back, 1) if back else received + timedelta(days=7)
    return {'return_date': back.isoformat() if back else None,
            'resume_on': common.next_weekday(base, ['tue', 'wed']).isoformat(),
            'rule': 'un día hábil después del regreso' if back else 'sin fecha: +7 días'}


# ── FAQ y borradores ──────────────────────────────────────────────────────
def load_faq(project_id: str, faq_dir: Path = FAQ_DIR) -> list:
    f = faq_dir / f'{project_id}.json'
    if not f.exists():
        return []
    try:
        return json.loads(f.read_text(encoding='utf-8')).get('entries', [])
    except Exception:
        return []


def faq_answers(project_id: str, config: dict, text: str, lang: str, faq_dir: Path = FAQ_DIR) -> list:
    t = common.strip_accents(text)
    facts = common.product_facts(project_id, config, lang)
    out = []
    for e in load_faq(project_id, faq_dir):
        pats = (e.get('patterns') or {}).get(lang) or []
        ans = (e.get('answer') or {}).get(lang)
        if not ans or not any(re.search(r'\b' + re.escape(p) + r'\b', t) for p in pats):
            continue
        try:
            out.append({'id': e['id'], 'answer': common.fill(ans, facts)})
        except common.MissingFact:
            continue
    return out


def _draft_lang(project_id: str, detected: str, fallback: str) -> str:
    ns = playbooks.get(project_id).get('next_step') or {}
    for l in (detected, fallback, 'es'):
        if l in ns and l in playbooks.REPLY_TEMPLATES:
            return l
    return next(iter(ns), 'es')


def build_draft(project_id: str, config: dict, reply: dict, cls: dict, fallback_lang: str = 'es',
                faq_dir: Path = FAQ_DIR) -> dict:
    lang = _draft_lang(project_id, cls['language'], fallback_lang)
    tpl = playbooks.REPLY_TEMPLATES[lang]
    facts = common.product_facts(project_id, config, lang)
    answers = faq_answers(project_id, config, cls['clean_text'], lang, faq_dir) \
        if cls['category'] == 'question' else []
    problems = []
    try:
        next_step = common.fill(playbooks.get(project_id)['next_step'][lang], facts)
    except (common.MissingFact, KeyError) as e:
        next_step = ''
        problems.append(f'falta el dato {e} para el siguiente paso')
    snd = icp_mod.sender(config)
    middle = [tpl['thanks']] + [a['answer'] for a in answers]
    if cls['asks_for_call']:
        middle.append(tpl['call'])
    if next_step:
        middle.append(next_step)
    sign = snd.get('from_name') or snd.get('company', '')
    unsub = common.UNSUBSCRIBE_TEXT.get(lang, '')
    body = (tpl['greeting'] + '\n\n' + '\n\n'.join(middle) + '\n\n' + tpl['close']
            + '\n\n' + sign + ('\n' + unsub if unsub else ''))
    problems += [f'frase prohibida: {b}' for b in messages.banned_phrases(body)]
    needs = cls['category'] == 'question' and not answers
    subj = reply.get('subject') or ''
    return {
        'id': f"reply-{reply['id']}", 'project': project_id, 'kind': 'reply',
        'status': 'pending_approval', 'to': reply.get('email'),
        'subject': subj if subj.lower().startswith('re:') else f'Re: {subj}'.strip(),
        'body': body, 'language': lang, 'category': cls['category'],
        'faq_matched': [a['id'] for a in answers], 'needs_edgar_answer': needs,
        'asks_for_call': cls['asks_for_call'], 'problems': problems,
        'their_message': cls['clean_text'][:2000], 'from_reply': reply['id'],
        'created_at': common.now_iso(), 'sent': False,
        'how_to_send': 'Revísalo y respóndelo tú desde la bandeja de Instantly. OrdinalMK no envía.',
    }


# ── colas ─────────────────────────────────────────────────────────────────
def _paths(project_id: str, base: Path) -> dict:
    d = common.project_dir(project_id, base)
    return {'log': d / 'replies.jsonl', 'review': d / 'review.jsonl',
            'reschedule': d / 'reschedule.jsonl', 'drafts': d / 'drafts'}


def processed_ids(project_id: str, base: Path = None) -> set:
    return {r.get('id') for r in common.read_jsonl(_paths(project_id, base)['log'])}


def _set_status(project_id, email, status, store_base):
    if not email:
        return False
    try:
        kw = {'base': store_base} if store_base else {}
        return store.update_status(project_id, email, status, **kw)
    except Exception:
        return False


def _lead_lang(project_id, email, store_base, config) -> str:
    kw = {'base': store_base} if store_base else {}
    try:
        for r in store.load(project_id, **kw):
            if (r.get('email') or '').lower() == email:
                return messages.language_for(r.get('country')) or 'es'
    except Exception:
        pass
    return config.get('primary_language', 'es')


def process_reply(raw: dict, project_id: str, config: dict, base: Path = None,
                  store_base: Path = None, suppression_path: Path = None,
                  faq_dir: Path = FAQ_DIR) -> dict:
    """Clasifica una respuesta y aplica SOLO acciones internas. Nunca envía."""
    r = raw if 'clean_text' in raw else normalize(raw, project_id)
    paths = _paths(project_id, base)
    if r['id'] in processed_ids(project_id, base):
        return {'id': r['id'], 'skipped': 'ya procesada'}
    r.setdefault('lang_fallback', _lead_lang(project_id, r['email'], store_base, config))
    cls = classify(r)
    rec = {'id': r['id'], 'email': r['email'], 'category': cls['category'],
           'confidence': cls['confidence'], 'language': cls['language'],
           'signals': cls['signals'], 'received_at': r['received_at'],
           'processed_at': common.now_iso(), 'actions': [], 'sent': False}
    skw = {'path': suppression_path} if suppression_path else {}
    target = r['email']
    if cls['category'] == 'bounce':
        target = r.get('lead_email') or next(
            (e.lower() for e in EMAIL_RE.findall(r['text'])
             if not re.search(r'mailer-daemon|postmaster', e, re.I)), '')
        rec['email'] = target

    # Bajas y rebotes: siempre, también en B2C (proteger nunca contacta a nadie).
    if cls['category'] in ('unsubscribe', 'bounce') and target:
        suppression.add(target, 'baja' if cls['category'] == 'unsubscribe' else 'rebote',
                        source=f"respuesta:{r['id']}", **skw)
        rec['actions'].append({'type': 'suppressed', 'value': target})
        if _set_status(project_id, target, 'descartado', store_base):
            rec['actions'].append({'type': 'status', 'value': 'descartado'})

    refusal = common.b2c_refusal(project_id, config, 'respuestas de outbound')
    if refusal:
        rec.update(refused=True, reason=refusal['reason'])
        common.append_jsonl(paths['log'], rec)
        return rec

    cat = cls['category']
    if cat == 'bounce' and not target:
        common.append_jsonl(paths['review'], {'id': r['id'], 'category': 'bounce',
                                              'reason': 'rebote sin correo identificable',
                                              'text': cls['clean_text'][:1000]})
        rec['actions'].append({'type': 'review'})
    elif cat == 'auto_reply':
        rd = resume_date(cls['clean_text'] or r['text'], _parse_received(r['received_at']),
                         cls['language'])
        row = dict(rd, email=r['email'], from_reply=r['id'], campaign_id=r['campaign_id'],
                   created_at=common.now_iso())
        common.append_jsonl(paths['reschedule'], row)
        rec['actions'].append({'type': 'reschedule', **rd})
    elif cat == 'wrong_person':
        own = {common.strip_accents(r['email'])}
        snd = icp_mod.sender(config)
        own_domains = {(snd.get(k) or '').split('@')[-1] for k in ('from_email', 'reply_to')} - {''}
        refs = sorted({e.lower() for e in EMAIL_RE.findall(cls['clean_text'])
                       if e.lower() not in own and e.lower().split('@')[-1] not in own_domains})
        common.append_jsonl(paths['review'], {
            'id': r['id'], 'email': r['email'], 'category': 'wrong_person',
            'referred_suggestions': refs, 'never_auto_contact': True,
            'note': 'Sugerencias para revisión humana. OrdinalMK nunca les escribe en automático; '
                    'si alguno aplica, entra por el flujo normal (reglas del país, bajas, aprobación).',
            'text': cls['clean_text'][:1000], 'created_at': common.now_iso()})
        rec['actions'].append({'type': 'review', 'referred_suggestions': refs})
        if _set_status(project_id, r['email'], 'descartado', store_base):
            rec['actions'].append({'type': 'status', 'value': 'descartado'})
    elif cat == 'not_interested':
        if _set_status(project_id, r['email'], 'descartado', store_base):
            rec['actions'].append({'type': 'status', 'value': 'descartado'})
        rec['actions'].append({'type': 'stop_sequence'})
    elif cat in ('interested', 'question'):
        _set_status(project_id, r['email'], 'respondio', store_base)
        draft = build_draft(project_id, config, r, cls,
                            _lead_lang(project_id, r['email'], store_base, config), faq_dir)
        common.write_json(paths['drafts'] / f"{draft['id']}.json", draft)
        rec['actions'].append({'type': 'draft', 'id': draft['id']})
        if draft['needs_edgar_answer'] or cls['confidence'] < REVIEW_BELOW:
            common.append_jsonl(paths['review'], {'id': r['id'], 'email': r['email'],
                                                  'category': cat, 'draft': draft['id'],
                                                  'reason': 'pregunta sin respuesta en el FAQ'
                                                  if draft['needs_edgar_answer'] else 'confianza baja',
                                                  'text': cls['clean_text'][:1000]})
            rec['actions'].append({'type': 'review'})
    if cat == 'unknown':
        common.append_jsonl(paths['review'], {'id': r['id'], 'email': r['email'],
                                              'category': 'unknown', 'reason': 'sin regla',
                                              'text': cls['clean_text'][:1000],
                                              'created_at': common.now_iso()})
        rec['actions'].append({'type': 'review'})
    common.append_jsonl(paths['log'], rec)
    return rec


def import_replies(items: list, default_project: str = '', configs: dict = None,
                   base: Path = None, store_base: Path = None,
                   suppression_path: Path = None) -> dict:
    """Procesa una lista (de load_file o de la API). Cada respuesta va a su
    proyecto (campo project) o al default. configs: {project_id: config}."""
    out = {'processed': 0, 'skipped': 0, 'by_category': {}, 'records': []}
    for raw in items:
        r = normalize(raw, default_project)
        if r['direction'].lower() in ('out', 'outbound', 'sent'):
            out['skipped'] += 1
            continue
        pid = r['project']
        if not pid:
            out['skipped'] += 1
            out['records'].append({'id': r['id'], 'skipped': 'sin proyecto'})
            continue
        cfg = (configs or {}).get(pid)
        if cfg is None:
            cfg = common.load_project(pid)
        rec = process_reply(r, pid, cfg, base, store_base, suppression_path)
        if rec.get('skipped'):
            out['skipped'] += 1
        else:
            out['processed'] += 1
            out['by_category'][rec['category']] = out['by_category'].get(rec['category'], 0) + 1
        out['records'].append(rec)
    return out


def list_drafts(project_id: str, status: str = None, base: Path = None) -> list:
    d = _paths(project_id, base)['drafts']
    items = []
    for f in sorted(d.glob('*.json')):
        try:
            x = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        if status is None or x.get('status') == status:
            items.append(x)
    return items


def set_draft_status(project_id: str, draft_id: str, status: str, base: Path = None,
                     reviewer: str = 'Edgar') -> dict:
    """approved/rejected. Aprobar NO envía: deja el texto listo para que Edgar
    lo mande desde Instantly."""
    if status not in ('approved', 'rejected', 'pending_approval'):
        raise ValueError('estado inválido')
    f = _paths(project_id, base)['drafts'] / f'{draft_id}.json'
    if not f.exists():
        return {'error': f'no existe el borrador {draft_id}'}
    x = json.loads(f.read_text(encoding='utf-8'))
    x.update(status=status, reviewed_by=reviewer, reviewed_at=common.now_iso(), sent=False)
    common.write_json(f, x)
    return x


if __name__ == "__main__":
    import os
    import tempfile
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp(prefix='replies_'))
    sup = tmp / 'sup.json'
    cfg = {'name': 'TuIAlista', 'primary_language': 'es',
           'landing': {'es': {'cta_link': 'https://tuialista.com/catalogo/'},
                       'en': {'cta_link': 'https://tuialista.com/catalogo/'}},
           'products': [{'name': 'A', 'price': 19, 'currency': 'USD', 'trial_days': 7}],
           'prospecting': {'sender': {'from_name': 'Edgar de TuIAlista'}}}
    c = classify(normalize({'from': 'a@x.mx', 'subject': 'Re: hola',
                            'body': 'BAJA\n\nEl lun, 4 ene 2027 Edgar escribió:\n> responda BAJA'}))
    assert c['category'] == 'unsubscribe', c
    c2 = classify(normalize({'from': 'a@x.mx', 'subject': 'Re: x',
                             'body': 'Me interesa, gracias.\n\nOn Mon, Edgar wrote:\n> Reply STOP'}))
    assert c2['category'] == 'interested', c2
    assert classify(normalize({'from': 'a@x.mx', 'body': 'No nos interesa, gracias'}))['category'] \
        == 'not_interested'
    assert classify(normalize({'from': 'a@x.mx', 'body': 'La temporada baja nos pegó.'}))[
        'category'] == 'unknown'
    assert classify(normalize({'from': 'a@x.com', 'body': 'Please email me the details.'}))[
        'category'] == 'interested'
    assert classify(normalize({'from': 'a@x.com', 'body': 'Please contact maria@x.com instead.'}))[
        'category'] == 'wrong_person'
    rd = resume_date('Estoy de vacaciones, regreso el 11 de enero.', date(2027, 1, 4))
    assert rd['return_date'] == '2027-01-11' and rd['resume_on'] == '2027-01-12', rd
    rec = process_reply({'id': 'r1', 'from': 'contacto@a.mx', 'subject': 'Re: TuIAlista',
                         'body': '¿Cuánto cuesta? Nos interesa.'}, 'tuialista', cfg,
                        base=tmp, store_base=tmp / 'p', suppression_path=sup)
    assert rec['category'] == 'question' and rec['actions'][0]['type'] == 'draft', rec
    d = list_drafts('tuialista', base=tmp)[0]
    assert '19 USD' in d['body'] and 'https://tuialista.com/catalogo/' in d['body'] and not d['sent']
    assert process_reply({'id': 'r1', 'from': 'contacto@a.mx', 'body': 'x'}, 'tuialista', cfg,
                         base=tmp, suppression_path=sup).get('skipped')
    print('OK: clasificación con texto citado ignorado, reprogramación, borrador sin envío')
