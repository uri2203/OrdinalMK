"""
OrdinalMK — Crecimiento: programa de referidos de DOBLE LADO.

Referido = un CLIENTE invita a otra persona y, cuando esa persona se vuelve
cliente de verdad, ganan LOS DOS (quien invita y quien llega). Es lo que hizo
Dropbox (espacio extra para ambos): 35 % de sus altas diarias vinieron de
referidos en los primeros 15 meses, pasó de ~100 mil a ~4 millones de
usuarios y el programa dejó un aumento permanente de 60 % en altas
(https://referralrock.com/blog/dropbox-referral-program/).

Diferencia con AFILIADOS (que ya existen en TuIAlista y Yayika):
  - afiliado = SOCIO (contador, consultora, creadora) que gana COMISIÓN en
    dinero por cada venta que trae; se maneja en engine/growth/partners.py y
    en el panel de afiliados de cada producto.
  - referido = CLIENTE que invita a otro cliente; ambos ganan una recompensa
    del producto (p. ej. un mes gratis). Sin dinero de por medio.
Si una venta llega con código de afiliado Y de referido, se paga la del
afiliado y no la de referido (no se pagan dos veces); eso lo decide quien
aplica la recompensa (Edgar) con la bitácora que deja este módulo.

Qué hace:
  - code_for(): código y enlace únicos por cliente (?ref=CODIGO).
  - ingest(): lee los eventos (signup / trial / paid con propiedad `ref`) y
    registra cada referido; bloquea auto-referidos.
  - rewards(): calcula quién califica (el referido pagó y sigue activo
    `min_days_paid` días). Las recompensas las define EDGAR en
    config/growth.yaml; mientras digan "EDGAR decide", quedan en
    'esperando_decision_edgar'. NUNCA se aplican solas: Edgar las aplica
    (p. ej. un cupón en Stripe) y las marca con mark_applied().
  - Textos: mensaje para compartir (lo manda el CLIENTE, no nosotros: nunca
    escribimos a la persona invitada) y correos de recompensa ya aplicada
    (a la cola, con doble opt-in).
"""

import secrets
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.growth import consent, events as ev_mod
from engine.growth.copy_lifecycle import FOOTER
from engine.growth.settings import growth_config, is_unset, link
from engine.growth.store import Store

K_CODE, K_IDX, K_REF, K_REWARD = 'referral_code', 'referral_code_idx', 'referral_event', 'referral_reward'
ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'   # sin 0/O/1/I para dictarlo sin errores
PREFIX = {'tuialista': 'TU', 'lastmile': 'LM', 'yayika': 'YA'}

# Qué es el producto, en boca del cliente que lo recomienda.
PITCH = {
    'tuialista': {
        'es': 'el papeleo de mi negocio (quién me debe, facturas del mes, contratos)',
        'en': 'my business paperwork (who owes me, monthly invoices, contracts)',
        'pt': 'a papelada do meu negócio (quem me deve, notas do mês, contratos)',
        'fr': "la paperasse de mon entreprise (qui me doit de l'argent, factures du mois, contrats)",
        'de': 'den Papierkram meines Unternehmens (wer mir Geld schuldet, Monatsrechnungen, Verträge)',
        'it': 'le pratiche della mia attività (chi mi deve soldi, fatture del mese, contratti)',
    },
    'lastmile': {
        'es': 'el reparto de mi empresa con mi propia marca',
        'en': "my company's deliveries under our own brand",
        'pt': 'as entregas da minha empresa com a nossa marca',
        'fr': 'les livraisons de mon entreprise sous notre propre marque',
        'de': 'die Lieferungen meines Unternehmens unter unserer eigenen Marke',
        'it': 'le consegne della mia azienda con il nostro marchio',
        'nl': 'de leveringen van mijn bedrijf onder ons eigen merk',
        'zh': '公司的自有品牌配送',
        'ja': '自社ブランドでの配送管理',
        'ko': '우리 브랜드로 회사 배송을 관리하는 데',
        'ar': 'إدارة توصيلات شركتي باسم علامتنا',
        'hi': 'अपनी कंपनी की डिलीवरी अपने ब्रांड के साथ संभालने',
    },
    'yayika': {
        'es': 'planear mi semana según mi ciclo, ordenar mi dinero y prepararme para negociar',
        'en': 'planning my week around my cycle, sorting my money and getting ready to negotiate',
        'pt': 'planejar minha semana pelo meu ciclo, organizar meu dinheiro e me preparar para negociar',
        'fr': "planifier ma semaine selon mon cycle, gérer mon argent et me préparer à négocier",
        'de': 'meine Woche nach meinem Zyklus zu planen, mein Geld zu ordnen und mich aufs Verhandeln vorzubereiten',
    },
}

# {brand} {pitch} {reward} {link}
SHARE = {
    'es': "Uso {brand} para {pitch}. Si entras con mi enlace, {reward}: {link}",
    'en': "I use {brand} for {pitch}. If you join with my link, {reward}: {link}",
    'pt': "Uso o {brand} para {pitch}. Se você entrar pelo meu link, {reward}: {link}",
    'fr': "J'utilise {brand} pour {pitch}. Si tu t'inscris avec mon lien, {reward} : {link}",
    'de': "Ich nutze {brand} für {pitch}. Wenn du dich über meinen Link anmeldest, {reward}: {link}",
    'it': "Uso {brand} per {pitch}. Se ti iscrivi con il mio link, {reward}: {link}",
    'nl': "Ik gebruik {brand} voor {pitch}. Als je je via mijn link aanmeldt, {reward}: {link}",
    'zh': "我在用 {brand} 来管理{pitch}。用我的链接注册，{reward}：{link}",
    'ja': "{pitch}に {brand} を使っています。私のリンクから登録すると、{reward}：{link}",
    'ko': "저는 {pitch} {brand}를 쓰고 있어요. 제 링크로 가입하면 {reward}: {link}",
    'ar': "أستخدم {brand} في {pitch}. إذا اشتركت عبر رابطي، {reward}: {link}",
    'hi': "मैं {pitch} के लिए {brand} इस्तेमाल करता/करती हूँ। मेरे लिंक से जुड़ें तो {reward}: {link}",
}

# Correos cuando Edgar YA aplicó la recompensa. {brand} {reward}
REWARD_REFERRER = {
    'es': ("Tu recompensa por recomendar {brand}", "Alguien que invitaste ya es cliente de {brand}. Ya aplicamos la recompensa del programa de referidos: {reward}. Gracias por recomendarnos."),
    'en': ("Your reward for recommending {brand}", "Someone you invited is now a {brand} customer. We've applied the referral reward: {reward}. Thanks for recommending us."),
    'pt': ("Sua recompensa por indicar o {brand}", "Alguém que você convidou já é cliente do {brand}. Já aplicamos a recompensa do programa de indicação: {reward}. Obrigado por nos indicar."),
    'fr': ("Votre récompense pour avoir recommandé {brand}", "Une personne que vous avez invitée est maintenant cliente de {brand}. Nous avons appliqué la récompense de parrainage : {reward}. Merci de nous avoir recommandés."),
    'de': ("Deine Prämie für die Empfehlung von {brand}", "Jemand, den du eingeladen hast, ist jetzt Kunde von {brand}. Wir haben die Empfehlungsprämie angewendet: {reward}. Danke für deine Empfehlung."),
    'it': ("Il tuo premio per aver consigliato {brand}", "Una persona che hai invitato ora è cliente di {brand}. Abbiamo applicato il premio del programma referral: {reward}. Grazie per averci consigliato."),
    'nl': ("Je beloning voor het aanbevelen van {brand}", "Iemand die je hebt uitgenodigd is nu klant van {brand}. We hebben de verwijsbeloning toegepast: {reward}. Bedankt voor je aanbeveling."),
    'zh': ("感谢推荐 {brand} 的奖励", "你邀请的朋友已成为 {brand} 的客户。推荐奖励已为你生效：{reward}。感谢你的推荐。"),
    'ja': ("{brand} をご紹介いただいた特典", "ご紹介いただいた方が {brand} のお客様になりました。紹介特典を適用しました：{reward}。ご紹介ありがとうございます。"),
    'ko': ("{brand} 추천 보상", "초대하신 분이 {brand} 고객이 되었습니다. 추천 보상을 적용했습니다: {reward}. 추천해 주셔서 감사합니다."),
    'ar': ("مكافأتك على ترشيح {brand}", "أصبح شخص دعوته عميلًا لدى {brand}. طبّقنا مكافأة برنامج الإحالة: {reward}. شكرًا لترشيحك لنا."),
    'hi': ("{brand} की सिफ़ारिश करने का आपका इनाम", "आपके बुलाए किसी व्यक्ति ने {brand} लेना शुरू कर दिया है। हमने रेफ़रल इनाम लागू कर दिया है: {reward}। हमारी सिफ़ारिश करने के लिए धन्यवाद।"),
}
REWARD_REFERRED = {
    'es': ("Tu recompensa por llegar con una invitación", "Llegaste a {brand} con la invitación de alguien. Ya aplicamos la recompensa del programa de referidos: {reward}."),
    'en': ("Your reward for joining by invitation", "You joined {brand} through someone's invitation. We've applied the referral reward: {reward}."),
    'pt': ("Sua recompensa por chegar com um convite", "Você chegou ao {brand} pelo convite de alguém. Já aplicamos a recompensa do programa de indicação: {reward}."),
    'fr': ("Votre récompense pour être venu sur invitation", "Vous avez rejoint {brand} grâce à une invitation. Nous avons appliqué la récompense de parrainage : {reward}."),
    'de': ("Deine Prämie für die Anmeldung per Einladung", "Du bist über eine Einladung zu {brand} gekommen. Wir haben die Empfehlungsprämie angewendet: {reward}."),
    'it': ("Il tuo premio per essere arrivato con un invito", "Sei arrivato su {brand} con l'invito di qualcuno. Abbiamo applicato il premio del programma referral: {reward}."),
    'nl': ("Je beloning voor aanmelden via een uitnodiging", "Je bent bij {brand} gekomen via een uitnodiging. We hebben de verwijsbeloning toegepast: {reward}."),
    'zh': ("受邀加入的奖励", "你通过朋友的邀请加入了 {brand}。推荐奖励已为你生效：{reward}。"),
    'ja': ("ご招待で登録いただいた特典", "ご招待経由で {brand} にご登録いただきました。紹介特典を適用しました：{reward}。"),
    'ko': ("초대로 가입하신 보상", "초대를 통해 {brand}에 가입하셨습니다. 추천 보상을 적용했습니다: {reward}."),
    'ar': ("مكافأتك على الانضمام بدعوة", "انضممت إلى {brand} بدعوة من شخص ما. طبّقنا مكافأة برنامج الإحالة: {reward}."),
    'hi': ("निमंत्रण से जुड़ने का आपका इनाम", "आप किसी के निमंत्रण से {brand} से जुड़े हैं। हमने रेफ़रल इनाम लागू कर दिया है: {reward}।"),
}


def _now(now=None):
    return now or datetime.now(timezone.utc)


def _new_code(project_id: str) -> str:
    return PREFIX.get(project_id, 'RF') + ''.join(secrets.choice(ALPHABET) for _ in range(6))


def code_for(project_id: str, user_id: str, email: str = '', store: Store = None) -> str:
    """Código único y estable del cliente (se crea la primera vez)."""
    store = store or Store()
    rec = store.get(K_CODE, project_id, str(user_id))
    if rec:
        return rec['code']
    for _ in range(20):
        code = _new_code(project_id)
        if store.put_new(K_IDX, project_id, code, {'user_id': str(user_id)}):
            store.put(K_CODE, project_id, str(user_id), {'code': code, 'user_id': str(user_id),
                                                        'email': (email or '').strip().lower(),
                                                        'created_at': _now().isoformat()})
            return code
    raise RuntimeError('no se pudo generar un código único')


def link_for(project_id: str, code: str, gcfg: dict = None) -> str:
    gcfg = gcfg if gcfg is not None else growth_config(project_id)
    base = (gcfg.get('referral') or {}).get('landing_url') or ''
    if is_unset(base) or not str(base).startswith('https://'):
        return ''
    sep = '&' if '?' in base else '?'
    return f"{base}{sep}ref={code}&utm_source=referral&utm_medium=customer"


def owner_of(project_id: str, code: str, store: Store = None) -> dict:
    store = store or Store()
    idx = store.get(K_IDX, project_id, (code or '').strip().upper())
    if not idx:
        return None
    return store.get(K_CODE, project_id, idx['user_id'])


def record_referral(project_id: str, code: str, referred_user_id: str, referred_email: str = '',
                    event: str = 'signup', ts: str = None, store: Store = None) -> dict:
    """Registra un paso del referido (signup / trial_started / paid). Bloquea
    códigos inexistentes y auto-referidos."""
    store = store or Store()
    owner = owner_of(project_id, code, store)
    if not owner:
        return {'ok': False, 'reasons': ['código de referido inexistente']}
    remail = (referred_email or '').strip().lower()
    if str(referred_user_id) == owner['user_id'] or (remail and remail == owner.get('email')):
        return {'ok': False, 'reasons': ['auto-referido: no cuenta']}
    key = f"{code.upper()}|{referred_user_id}|{event}"
    rec = {'code': code.upper(), 'referrer': owner['user_id'], 'referred': str(referred_user_id),
           'referred_email': remail, 'event': event, 'ts': ts or _now().isoformat()}
    inserted = store.put_new(K_REF, project_id, key, rec)
    return {'ok': True, 'duplicate': not inserted}


def ingest(project_id: str, store: Store = None, conv_dir: Path = None) -> dict:
    """Pasa a la bitácora de referidos los eventos que traen `ref`."""
    store = store or Store()
    ok = dup = bad = 0
    for e in ev_mod.load(project_id, store=store, conv_dir=conv_dir):
        code = e.get('ref') or e.get('referral_code')
        if not code:
            continue
        r = record_referral(project_id, str(code), ev_mod._uid(e), e.get('email', ''),
                            e['name'], e.get('ts'), store)
        if not r['ok']:
            bad += 1
        elif r['duplicate']:
            dup += 1
        else:
            ok += 1
    return {'project': project_id, 'nuevos': ok, 'repetidos': dup, 'rechazados': bad}


def rewards_configured(gcfg: dict) -> bool:
    rw = ((gcfg.get('referral') or {}).get('reward') or {})
    return not is_unset(rw.get('referrer')) and not is_unset(rw.get('referred'))


def rewards(project_id: str, gcfg: dict = None, now: datetime = None, store: Store = None,
            conv_dir: Path = None, write: bool = True) -> dict:
    """Calcula recompensas de doble lado. No aplica nada: deja la bitácora."""
    gcfg = gcfg if gcfg is not None else growth_config(project_id)
    store = store or Store()
    now = _now(now)
    ref = gcfg.get('referral') or {}
    qual = ref.get('qualifying_event') or 'paid'
    try:
        min_days = int(ref.get('min_days_paid', 14))
    except (TypeError, ValueError):
        min_days = 14
    cap = ref.get('max_rewards_per_referrer')
    cap = None if is_unset(cap) else int(cap)
    configured = rewards_configured(gcfg)
    status_new = 'pendiente_aplicar' if configured else 'esperando_decision_edgar'
    users = ev_mod.users(ev_mod.load(project_id, store=store, conv_dir=conv_dir))
    ledger = store.all(K_REWARD, project_id) or {}
    per_referrer = {}
    for r in ledger.values():
        if r.get('side') == 'referrer':
            per_referrer[r['referrer']] = per_referrer.get(r['referrer'], 0) + 1
    referred_pairs = {}
    for r in (store.all(K_REF, project_id) or {}).values():
        referred_pairs.setdefault((r['code'], r['referrer'], r['referred']), r)
    new, waiting = [], 0
    for (code, referrer, referred), r in sorted(referred_pairs.items()):
        u = users.get(referred)
        if not u or qual not in u['first']:
            waiting += 1
            continue
        since = u['first'][qual]
        if now - since < timedelta(days=min_days) or ev_mod.happened_after(u, 'canceled', since, now):
            waiting += 1
            continue
        for side, who in (('referrer', referrer), ('referred', referred)):
            key = f"{code}|{referred}|{side}"
            if key in ledger:
                continue
            if side == 'referrer' and cap is not None and per_referrer.get(referrer, 0) >= cap:
                continue
            row = {'code': code, 'referrer': referrer, 'referred': referred, 'side': side,
                   'user_id': who, 'status': status_new,
                   'reward': (ref.get('reward') or {}).get(side), 'qualified_at': now.isoformat()}
            if write:
                store.put(K_REWARD, project_id, key, row)
            ledger[key] = row
            new.append(dict(row, key=key))
            if side == 'referrer':
                per_referrer[referrer] = per_referrer.get(referrer, 0) + 1
    return {'project': project_id, 'nuevas': new, 'en_espera': waiting,
            'recompensas_configuradas': configured}


def mark_applied(project_id: str, key: str, store: Store = None, note: str = '') -> dict:
    """Edgar ya aplicó la recompensa (p. ej. cupón en Stripe)."""
    store = store or Store()
    row = store.get(K_REWARD, project_id, key)
    if not row:
        return {'ok': False, 'reasons': ['no existe esa recompensa']}
    if row.get('status') == 'esperando_decision_edgar':
        return {'ok': False, 'reasons': ['primero define la recompensa en config/growth.yaml']}
    row = dict(row, status='aplicada', applied_at=_now().isoformat(), note=note[:200])
    store.put(K_REWARD, project_id, key, row)
    return {'ok': True}


def reward_text(gcfg: dict, lang: str) -> str:
    t = ((gcfg.get('referral') or {}).get('reward_text') or {}).get(lang)
    return '' if is_unset(t) else str(t).strip()


def share_message(project_id: str, lang: str, link_url: str, config: dict = None,
                  gcfg: dict = None) -> dict:
    """Texto que el CLIENTE copia y manda él mismo. Sin recompensa definida
    en ese idioma, no hay texto (no se promete lo que no existe)."""
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    reward = reward_text(gcfg, lang)
    reasons = []
    if not reward:
        reasons.append(f'falta referral.reward_text.{lang} (EDGAR decide la recompensa)')
    if not link_url.startswith('https://'):
        reasons.append('falta el enlace https (referral.landing_url)')
    pitch = (PITCH.get(project_id) or {}).get(lang)
    if not pitch or lang not in SHARE:
        reasons.append(f'sin texto en {lang}')
    if reasons:
        return {'ok': False, 'reasons': reasons}
    brand = (config or {}).get('name') or {'tuialista': 'TuIAlista', 'lastmile': 'Last-Mile',
                                           'yayika': 'Yayika'}.get(project_id, project_id)
    return {'ok': True, 'text': SHARE[lang].format(brand=brand, pitch=pitch, reward=reward,
                                                   link=link_url), 'reasons': []}


def queue_reward_emails(project_id: str, config: dict, gcfg: dict = None, store: Store = None,
                        queue_dir: Path = None, suppression_path: Path = None,
                        conv_dir: Path = None) -> dict:
    """Encola (no envía) el aviso de recompensa YA aplicada, con doble opt-in."""
    gcfg = gcfg if gcfg is not None else growth_config(project_id, config)
    store = store or Store()
    from engine.distribution import email_sender
    users = ev_mod.users(ev_mod.load(project_id, store=store, conv_dir=conv_dir))
    unsub = link(gcfg, 'unsubscribe')
    from_addr = ((config or {}).get('email') or {}).get('from') or ''
    queued, blocked = 0, []
    for key, row in (store.all(K_REWARD, project_id) or {}).items():
        if row.get('status') != 'aplicada' or row.get('emailed_at'):
            continue
        u = users.get(row['user_id']) or {}
        email = u.get('email') or ''
        lang = (u.get('language') or (config or {}).get('primary_language') or 'es')
        copy = REWARD_REFERRER if row['side'] == 'referrer' else REWARD_REFERRED
        lang = lang if lang in copy else 'en'
        reward = reward_text(gcfg, lang)
        chk = consent.can_email(project_id, email, 'lifecycle', store=store,
                                suppression_path=suppression_path)
        why = list(chk['reasons'])
        if not reward:
            why.append(f'falta referral.reward_text.{lang}')
        if not unsub:
            why.append('falta links.unsubscribe')
        if why:
            blocked.append({'key': key, 'reasons': why})
            continue
        brand = (config or {}).get('name', project_id)
        subject, body = copy[lang]
        body = body.format(brand=brand, reward=reward) + "\n\n" + \
            FOOTER[lang].format(brand=brand, link_unsubscribe=unsub)
        kw = {'queue_dir': queue_dir} if queue_dir else {}
        email_sender.enqueue(email, subject.format(brand=brand), body, from_addr,
                             meta={'project': project_id, 'kind': 'referral_reward',
                                   'side': row['side'], 'language': lang}, **kw)
        store.put(K_REWARD, project_id, key, dict(row, emailed_at=_now().isoformat()))
        queued += 1
    return {'project': project_id, 'queued': queued, 'blocked': blocked}


if __name__ == "__main__":
    import os, tempfile, shutil
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp(prefix='referral_'))
    try:
        st, cd, q, sp = Store(tmp / 's'), tmp / 'c', tmp / 'q', tmp / 'supp.json'
        g = {'referral': {'landing_url': 'https://tuialista.com/', 'qualifying_event': 'paid',
                          'min_days_paid': 14, 'max_rewards_per_referrer': 'EDGAR decide',
                          'reward': {'referrer': 'EDGAR decide', 'referred': 'EDGAR decide'},
                          'reward_text': {'es': 'EDGAR decide'}},
             'links': {'unsubscribe': 'https://tuialista.com/baja'}}
        cfg = {'name': 'TuIAlista', 'primary_language': 'es', 'email': {'from': 'x <h@tuialista.com>'}}
        c1 = code_for('tuialista', 'ana', 'ana@x.com', store=st)
        assert c1.startswith('TU') and len(c1) == 8 and code_for('tuialista', 'ana', store=st) == c1
        assert code_for('tuialista', 'beto', store=st) != c1, 'únicos'
        lk = link_for('tuialista', c1, g)
        assert lk.startswith('https://tuialista.com/?ref=' + c1)
        assert link_for('tuialista', c1, {'referral': {'landing_url': 'EDGAR decide'}}) == ''
        # auto-referido y código falso
        assert not record_referral('tuialista', c1, 'ana', store=st)['ok']
        assert not record_referral('tuialista', c1, 'otra', 'ANA@x.com', store=st)['ok']
        assert not record_referral('tuialista', 'TUXXXXXX', 'c', store=st)['ok']
        # eventos del referido con `ref`
        t0 = datetime(2027, 2, 1, tzinfo=timezone.utc)
        ev_mod.record('tuialista', {'name': 'trial_started', 'user_id': 'caro', 'email': 'caro@y.com',
                                    'ref': c1, 'ts': t0.isoformat(), 'language': 'es'}, store=st)
        ev_mod.record('tuialista', {'name': 'paid', 'user_id': 'caro', 'ref': c1,
                                    'ts': (t0 + timedelta(days=7)).isoformat()}, store=st)
        ev_mod.record('tuialista', {'name': 'trial_started', 'user_id': 'ana', 'email': 'ana@x.com',
                                    'ref': c1, 'ts': t0.isoformat(), 'language': 'es'}, store=st)
        ing = ingest('tuialista', store=st, conv_dir=cd)
        assert ing == {'project': 'tuialista', 'nuevos': 2, 'repetidos': 0, 'rechazados': 1}, ing
        assert ingest('tuialista', store=st, conv_dir=cd)['repetidos'] == 2, 'idempotente'
        # antes de 14 días pagando: espera
        r = rewards('tuialista', g, now=t0 + timedelta(days=10), store=st, conv_dir=cd)
        assert not r['nuevas'] and r['en_espera'] == 1
        # 14+ días: califica, de DOBLE LADO, pero sin recompensa definida -> espera a Edgar
        r = rewards('tuialista', g, now=t0 + timedelta(days=22), store=st, conv_dir=cd)
        assert {x['side'] for x in r['nuevas']} == {'referrer', 'referred'}
        assert all(x['status'] == 'esperando_decision_edgar' for x in r['nuevas'])
        assert not mark_applied('tuialista', r['nuevas'][0]['key'], store=st)['ok']
        assert not share_message('tuialista', 'es', lk, cfg, g)['ok'], 'sin recompensa no hay texto'
        # Edgar define la recompensa
        g2 = {**g, 'referral': {**g['referral'], 'reward': {'referrer': '1 mes gratis', 'referred': '1 mes gratis'},
                                        'reward_text': {'es': 'los dos recibimos 1 mes gratis'}}}
        st2 = Store(tmp / 's2')
        c2 = code_for('tuialista', 'ana', 'ana@x.com', store=st2)
        ev_mod.record('tuialista', {'name': 'paid', 'user_id': 'dani', 'email': 'dani@y.com', 'ref': c2,
                                    'language': 'es', 'ts': t0.isoformat()}, store=st2)
        ev_mod.record('tuialista', {'name': 'trial_started', 'user_id': 'ana', 'email': 'ana@x.com',
                                    'language': 'es', 'ts': t0.isoformat()}, store=st2)
        ingest('tuialista', store=st2, conv_dir=cd)
        r2 = rewards('tuialista', g2, now=t0 + timedelta(days=15), store=st2, conv_dir=cd)
        assert all(x['status'] == 'pendiente_aplicar' for x in r2['nuevas']) and len(r2['nuevas']) == 2
        assert not rewards('tuialista', g2, now=t0 + timedelta(days=16), store=st2, conv_dir=cd)['nuevas']
        sm = share_message('tuialista', 'es', link_for('tuialista', c2, g2), cfg, g2)
        assert sm['ok'] and 'los dos recibimos 1 mes gratis' in sm['text'] and c2 in sm['text']
        # nada se avisa hasta que Edgar la aplica; y solo con doble opt-in
        assert queue_reward_emails('tuialista', cfg, g2, store=st2, queue_dir=q,
                                   suppression_path=sp, conv_dir=cd)['queued'] == 0
        for x in r2['nuevas']:
            assert mark_applied('tuialista', x['key'], store=st2)['ok']
        qr = queue_reward_emails('tuialista', cfg, g2, store=st2, queue_dir=q, suppression_path=sp,
                                 conv_dir=cd)
        assert qr['queued'] == 0 and len(qr['blocked']) == 2, 'sin consentimiento no sale'
        for em in ('ana@x.com', 'dani@y.com'):
            tk = consent.request_optin('tuialista', em, store=st2, suppression_path=sp)['token']
            consent.confirm('tuialista', tk, store=st2)
        qr = queue_reward_emails('tuialista', cfg, g2, store=st2, queue_dir=q, suppression_path=sp,
                                 conv_dir=cd)
        assert qr['queued'] == 2 and queue_reward_emails('tuialista', cfg, g2, store=st2, queue_dir=q,
                                                         suppression_path=sp, conv_dir=cd)['queued'] == 0
        # cobertura de textos por idioma del proyecto
        langs = {'tuialista': ['es', 'en', 'pt', 'fr', 'de', 'it'],
                 'lastmile': ['es', 'en', 'pt', 'fr', 'de', 'zh', 'ja', 'ko', 'ar', 'hi', 'it', 'nl'],
                 'yayika': ['es', 'en', 'pt', 'fr', 'de']}
        for pid, ls in langs.items():
            for l in ls:
                assert l in PITCH[pid] and l in SHARE and l in REWARD_REFERRER and l in REWARD_REFERRED, (pid, l)
        print('OK: referidos de doble lado (código único, sin auto-referidos, califica tras pagar y '
              'seguir activo, recompensa la decide Edgar, nunca se aplica sola, aviso con opt-in)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
