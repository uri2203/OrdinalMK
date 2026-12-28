"""
OrdinalMK — Crecimiento: doble opt-in + lista de bajas (reutilizable).

Regla: a una PERSONA solo se le encola un correo de marketing o de ciclo de
vida si:
  1) confirmó su suscripción con doble opt-in (pidió el alta y después hizo
     clic en el enlace de confirmación), y queda la prueba (cuándo, desde
     dónde, para qué), y
  2) no está en la lista de bajas permanente
     (engine/prospecting/suppression.py), que vale para TODOS los proyectos.

Uso (lifecycle, referidos y el módulo de ventas para leads):
    from engine.growth import consent
    r = consent.can_email('tuialista', 'ana@x.com', purpose='lifecycle')
    if r['ok']: ...            # si no, r['reasons'] dice por qué no

Flujo:
  request_optin()  -> registro 'pending' + correo de confirmación a la COLA
                      (lo pidió la persona al registrarse; aun así no se envía
                      solo). Guarda solo el hash del token.
  confirm(token)   -> 'confirmed' con fecha (prueba). Vence a los 7 días.
  withdraw(email)  -> 'withdrawn' + alta en la lista de bajas (permanente).
"""

import hashlib
import re
import secrets
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.growth.store import Store
from engine.prospecting import suppression

KIND = 'consent'
PURPOSES = ('lifecycle', 'marketing', 'referral')
TOKEN_TTL_DAYS = 7
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[a-z]{2,}$', re.I)

# Correo de confirmación (lo pidió la persona). {brand} {link}
CONFIRM_COPY = {
    'es': ("Confirma tu correo para {brand}",
           "Hola. Pediste recibir correos de {brand}. Para confirmarlo, abre este enlace: {link}\n"
           "Si no fuiste tú, ignora este mensaje y no te volveremos a escribir."),
    'en': ("Confirm your email for {brand}",
           "Hi. You asked to get emails from {brand}. To confirm, open this link: {link}\n"
           "If this wasn't you, ignore this message and we won't write again."),
    'pt': ("Confirme seu e-mail para {brand}",
           "Olá. Você pediu para receber e-mails de {brand}. Para confirmar, abra este link: {link}\n"
           "Se não foi você, ignore esta mensagem e não vamos escrever de novo."),
    'fr': ("Confirmez votre adresse pour {brand}",
           "Bonjour. Vous avez demandé à recevoir les e-mails de {brand}. Pour confirmer, ouvrez ce lien : {link}\n"
           "Si ce n'était pas vous, ignorez ce message : nous ne vous écrirons plus."),
    'de': ("Bestätige deine E-Mail für {brand}",
           "Hallo. Du möchtest E-Mails von {brand} erhalten. Zum Bestätigen öffne diesen Link: {link}\n"
           "Warst du das nicht, ignoriere diese Nachricht; wir schreiben dir dann nicht mehr."),
    'it': ("Conferma la tua email per {brand}",
           "Ciao. Hai chiesto di ricevere email da {brand}. Per confermare, apri questo link: {link}\n"
           "Se non sei stato tu, ignora questo messaggio e non ti scriveremo più."),
    'nl': ("Bevestig je e-mailadres voor {brand}",
           "Hallo. Je hebt gevraagd om e-mails van {brand} te ontvangen. Open deze link om dat te bevestigen: {link}\n"
           "Was jij dit niet? Negeer dit bericht, dan schrijven we je niet meer."),
    'zh': ("确认你在 {brand} 的邮箱",
           "你好。你申请接收 {brand} 的邮件。请打开此链接确认：{link}\n"
           "如果不是你本人操作，请忽略本邮件，我们不会再联系你。"),
    'ja': ("{brand} のメールアドレスを確認してください",
           "こんにちは。{brand} からのメール受信をお申し込みいただきました。確認するには次のリンクを開いてください：{link}\n"
           "お心当たりがない場合はこのメールを無視してください。今後ご連絡することはありません。"),
    'ko': ("{brand} 이메일 주소를 확인해 주세요",
           "안녕하세요. {brand}의 이메일 수신을 신청하셨습니다. 확인하려면 이 링크를 여세요: {link}\n"
           "본인이 신청하지 않았다면 이 메일을 무시하세요. 더 이상 연락드리지 않습니다."),
    'ar': ("أكّد بريدك الإلكتروني لدى {brand}",
           "مرحبًا. طلبت تلقي رسائل من {brand}. للتأكيد، افتح هذا الرابط: {link}\n"
           "إذا لم تكن أنت، فتجاهل هذه الرسالة ولن نراسلك مرة أخرى."),
    'hi': ("{brand} के लिए अपना ईमेल पक्का करें",
           "नमस्ते। आपने {brand} से ईमेल पाने का अनुरोध किया है। पुष्टि के लिए यह लिंक खोलें: {link}\n"
           "अगर यह आपने नहीं किया, तो इस संदेश को अनदेखा करें; हम आपको दोबारा नहीं लिखेंगे।"),
}


def _now(now=None) -> datetime:
    return now or datetime.now(timezone.utc)


def _norm(email: str) -> str:
    return (email or '').strip().lower()


def _hash(token: str) -> str:
    return hashlib.sha256((token or '').encode('utf-8')).hexdigest()


def valid_email(email: str) -> bool:
    return bool(EMAIL_RE.match(_norm(email)))


def get(project_id: str, email: str, store: Store = None) -> dict:
    return (store or Store()).get(KIND, project_id, _norm(email))


def request_optin(project_id: str, email: str, language: str = 'es', source: str = '',
                  purposes=('lifecycle',), store: Store = None, now: datetime = None,
                  project_config: dict = None, confirm_url: str = '',
                  queue_dir: Path = None, suppression_path: Path = None) -> dict:
    """Registra la solicitud de alta y encola el correo de confirmación.

    No hace nada si el correo es inválido o está en la lista de bajas, ni si ya
    estaba confirmado. Sin `confirm_url` (https) registra el 'pending' pero no
    encola correo y lo dice."""
    store = store or Store()
    e = _norm(email)
    if not valid_email(e):
        return {'ok': False, 'reasons': ['correo inválido']}
    sp = {'path': suppression_path} if suppression_path else {}
    if suppression.is_suppressed(e, **sp):
        return {'ok': False, 'reasons': ['está en la lista de bajas']}
    bad = [p for p in purposes if p not in PURPOSES]
    if bad:
        return {'ok': False, 'reasons': [f'propósito desconocido: {", ".join(bad)}']}
    current = store.get(KIND, project_id, e) or {}
    if current.get('status') == 'confirmed' and set(purposes) <= set(current.get('purposes', [])):
        return {'ok': True, 'already_confirmed': True, 'reasons': []}
    token = secrets.token_urlsafe(24)
    ts = _now(now).isoformat()
    rec = {'email': e, 'project': project_id, 'status': 'pending', 'language': language,
           'purposes': sorted(set(purposes)),
           'source': (source or '')[:200], 'requested_at': ts, 'token_sha256': _hash(token),
           'history': (current.get('history') or []) + [{'at': ts, 'event': 'requested',
                                                         'source': (source or '')[:200]}]}
    if current.get('status') == 'confirmed':
        # Ampliar propósitos de alguien ya confirmado: sigue confirmado para
        # lo que ya tenía; lo nuevo espera su propio clic.
        rec['status'] = 'confirmed'
        rec['confirmed_at'] = current.get('confirmed_at')
        rec['purposes'] = current.get('purposes', [])
        rec['pending_purposes'] = sorted(set(purposes) - set(current.get('purposes', [])))
    store.put(KIND, project_id, e, rec)
    out = {'ok': True, 'token': token, 'queued': False, 'reasons': []}
    if not confirm_url.startswith('https://'):
        out['reasons'].append('sin URL de confirmación https (links.confirm_optin): '
                              'no se encoló el correo de confirmación')
        return out
    lang = language if language in CONFIRM_COPY else 'en'
    brand = (project_config or {}).get('name', project_id)
    subject, body = CONFIRM_COPY[lang]
    sep = '&' if '?' in confirm_url else '?'
    link = f"{confirm_url}{sep}token={token}"
    from engine.distribution import email_sender
    from_addr = ((project_config or {}).get('email') or {}).get('from') or ''
    kw = {'queue_dir': queue_dir} if queue_dir else {}
    email_sender.enqueue(e, subject.format(brand=brand), body.format(brand=brand, link=link),
                         from_addr, meta={'project': project_id, 'kind': 'optin_confirm',
                                          'language': lang}, **kw)
    out['queued'] = True
    return out


def confirm(project_id: str, token: str, store: Store = None, now: datetime = None,
            meta: dict = None) -> dict:
    """La persona hizo clic: queda 'confirmed' con la prueba."""
    store = store or Store()
    h = _hash(token)
    for key, rec in (store.all(KIND, project_id) or {}).items():
        if rec.get('token_sha256') != h:
            continue
        req = datetime.fromisoformat(rec['requested_at'])
        if _now(now) - req > timedelta(days=TOKEN_TTL_DAYS):
            return {'ok': False, 'reasons': ['enlace vencido: pide el alta otra vez']}
        if rec.get('status') == 'withdrawn':
            return {'ok': False, 'reasons': ['se dio de baja; necesita pedir el alta otra vez']}
        ts = _now(now).isoformat()
        rec = dict(rec)
        rec['purposes'] = sorted(set(rec.get('purposes', [])) | set(rec.pop('pending_purposes', [])))
        rec['status'] = 'confirmed'
        rec['confirmed_at'] = ts
        rec['token_sha256'] = ''          # un solo uso
        ev = {'at': ts, 'event': 'confirmed'}
        for k in ('ip', 'user_agent'):
            if meta and meta.get(k):
                ev[k] = str(meta[k])[:200]
        rec['history'] = (rec.get('history') or []) + [ev]
        store.put(KIND, project_id, key, rec)
        return {'ok': True, 'email': key, 'reasons': []}
    return {'ok': False, 'reasons': ['token inválido o ya usado']}


def withdraw(project_id: str, email: str, reason: str = 'baja', store: Store = None,
             now: datetime = None, suppression_path: Path = None) -> dict:
    """Baja: queda 'withdrawn' y entra a la lista de bajas permanente."""
    store = store or Store()
    e = _norm(email)
    ts = _now(now).isoformat()
    rec = dict(store.get(KIND, project_id, e) or {'email': e, 'project': project_id})
    rec['status'] = 'withdrawn'
    rec['withdrawn_at'] = ts
    rec['token_sha256'] = ''
    rec['history'] = (rec.get('history') or []) + [{'at': ts, 'event': 'withdrawn', 'reason': reason}]
    store.put(KIND, project_id, e, rec)
    sp = {'path': suppression_path} if suppression_path else {}
    suppression.add(e, reason if reason in suppression.REASONS else 'baja',
                    source=f'growth:{project_id}', **sp)
    return {'ok': True, 'email': e}


def has_consent(project_id: str, email: str, purpose: str = 'lifecycle', store: Store = None) -> bool:
    rec = get(project_id, email, store)
    return bool(rec and rec.get('status') == 'confirmed' and rec.get('confirmed_at')
                and purpose in (rec.get('purposes') or []))


def can_email(project_id: str, email: str, purpose: str = 'lifecycle', store: Store = None,
              suppression_path: Path = None) -> dict:
    """{'ok': bool, 'reasons': [...]}: doble opt-in confirmado + fuera de bajas."""
    reasons = []
    e = _norm(email)
    if not valid_email(e):
        reasons.append('correo inválido')
    else:
        sp = {'path': suppression_path} if suppression_path else {}
        if suppression.is_suppressed(e, **sp):
            reasons.append('está en la lista de bajas')
        if not has_consent(project_id, e, purpose, store):
            reasons.append(f'sin doble opt-in confirmado para "{purpose}"')
    return {'ok': not reasons, 'reasons': reasons}


def checker(project_id: str, purpose: str = 'lifecycle', store: Store = None,
            suppression_path: Path = None):
    """Función email -> resultado, para pasarla como `can_email` a otros módulos."""
    return lambda email: can_email(project_id, email, purpose, store, suppression_path)


if __name__ == "__main__":
    import os, tempfile, shutil
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp(prefix='consent_'))
    try:
        st, sp, q = Store(tmp / 's'), tmp / 'supp.json', tmp / 'q'
        t0 = datetime(2027, 1, 10, tzinfo=timezone.utc)
        cfg = {'name': 'TuIAlista', 'email': {'from': 'TuIAlista <hello@tuialista.com>'}}
        assert not can_email('p', 'ana@x.com', store=st, suppression_path=sp)['ok']
        r = request_optin('p', 'Ana@X.com', 'es', source='registro', store=st, now=t0,
                          project_config=cfg, confirm_url='https://tuialista.com/confirmar',
                          queue_dir=q, suppression_path=sp)
        assert r['ok'] and r['queued'] and r['token']
        assert get('p', 'ana@x.com', st)['status'] == 'pending'
        assert r['token'] not in str(get('p', 'ana@x.com', st)), 'solo se guarda el hash'
        assert not can_email('p', 'ana@x.com', store=st, suppression_path=sp)['ok'], 'pendiente no basta'
        from engine.distribution.email_sender import load_queue
        assert 'token=' in load_queue(q)[0]['body'] and load_queue(q)[0]['status'] == 'draft'
        assert not confirm('p', 'malo', store=st, now=t0)['ok']
        c = confirm('p', r['token'], store=st, now=t0 + timedelta(hours=1), meta={'ip': '1.2.3.4'})
        assert c['ok'] and can_email('p', 'ana@x.com', store=st, suppression_path=sp)['ok']
        assert not confirm('p', r['token'], store=st, now=t0)['ok'], 'token de un solo uso'
        assert not can_email('p', 'ana@x.com', 'marketing', store=st, suppression_path=sp)['ok'], \
            'solo para el propósito confirmado'
        assert not can_email('otro', 'ana@x.com', store=st, suppression_path=sp)['ok'], 'por proyecto'
        # vencido
        r2 = request_optin('p', 'beto@x.com', 'en', store=st, now=t0, suppression_path=sp)
        assert r2['ok'] and not r2['queued'] and r2['reasons'], 'sin URL no encola'
        assert not confirm('p', r2['token'], store=st, now=t0 + timedelta(days=8))['ok']
        # baja: retira y suprime para siempre (también otros proyectos)
        withdraw('p', 'ana@x.com', store=st, suppression_path=sp)
        res = can_email('p', 'ana@x.com', store=st, suppression_path=sp)
        assert not res['ok'] and any('bajas' in x for x in res['reasons'])
        assert not request_optin('q', 'ana@x.com', store=st, suppression_path=sp)['ok'], \
            'quien pidió baja no recibe ni el opt-in'
        assert not request_optin('p', 'no-es-correo', store=st, suppression_path=sp)['ok']
        assert set(CONFIRM_COPY) >= {'es', 'en', 'pt', 'fr', 'de', 'it', 'nl', 'zh', 'ja', 'ko', 'ar', 'hi'}
        assert all('{link}' in b for _, b in CONFIRM_COPY.values())
        print('OK: doble opt-in (pendiente != confirmado, token hash de un uso, vence), '
              'por propósito y proyecto, baja -> supresión permanente')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
