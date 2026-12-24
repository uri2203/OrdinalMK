"""
OrdinalMK — Prospección: lista de bajas PERMANENTE (supresión).

Regla de oro: quien pidió baja, rebotó o se quejó no vuelve a recibir nada,
nunca, de ningún proyecto ni con ningún correo de su mismo dominio si así se
marcó. Se consulta ANTES de guardar un prospecto y otra vez ANTES de enviar.

Backend:
  - Supabase, tabla `outreach_suppression` (ver sql/outreach.sql). Obligatorio
    para enviar de verdad.
  - Archivo local reports/suppression.json SOLO para pruebas (dry-run).

Fuentes de bajas que entran aquí:
  - Respuestas BAJA/unsubscribe y bajas de un clic que registra Instantly
    (sync_from_instantly trae su lista de bloqueo y sus leads dados de baja o
    rebotados).
  - Altas manuales desde el panel o CLI (add).
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from engine.prospecting import supa

REPO_ROOT = Path(__file__).parent.parent.parent
LOCAL_FILE = REPO_ROOT / "reports" / "suppression.json"
TABLE = 'outreach_suppression'

REASONS = ('baja', 'rebote', 'queja', 'manual', 'no_contactar_pais', 'pidio_no_publicidad')


def _norm(value: str) -> str:
    return (value or '').strip().lower()


def _domain(email: str) -> str:
    return _norm(email).split('@')[-1] if '@' in (email or '') else _norm(email)


def backend() -> str:
    return 'supabase' if supa.available() else 'local'


# ── backend local (solo pruebas) ──────────────────────────────────────────
def _load_local(path: Path) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding='utf-8'))
        except Exception:
            return {}
    return {}


def _save_local(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


# ── API ───────────────────────────────────────────────────────────────────
def add(value: str, reason: str, source: str = '', is_domain: bool = False,
        path: Path = LOCAL_FILE) -> None:
    """Agrega un correo (o dominio entero) a la lista de bajas. Idempotente:
    si ya estaba, conserva la primera razón y fecha."""
    v = _norm(value)
    if not v:
        return
    if reason not in REASONS:
        reason = 'manual'
    row = {'value': v, 'is_domain': bool(is_domain), 'reason': reason,
           'source': source[:200], 'created_at': datetime.now(timezone.utc).isoformat()}
    if supa.available():
        supa.insert_ignore(TABLE, [row], on_conflict='value')
        return
    data = _load_local(path)
    data.setdefault(v, row)
    _save_local(path, data)


def is_suppressed(email: str, path: Path = LOCAL_FILE) -> bool:
    e, d = _norm(email), _domain(email)
    if not e:
        return True  # sin correo = no se contacta
    if supa.available():
        rows = supa.select(TABLE, {'select': 'value,is_domain',
                                   'value': f'in.("{e}","{d}")'})
        return any(r['value'] == e or (r['value'] == d and r.get('is_domain'))
                   for r in rows)
    data = _load_local(path)
    if e in data:
        return True
    return bool(data.get(d, {}).get('is_domain'))


def sync_from_instantly(api_key: str = None) -> dict:
    """Trae a la supresión permanente todo lo que Instantly marcó como baja,
    rebote o bloqueo (no se pierde aunque se borre la campaña)."""
    from engine.prospecting import sender_instantly as inst
    added = 0
    for value, is_domain in inst.iter_blocklist(api_key):
        add(value, 'baja', source='instantly:blocklist', is_domain=is_domain)
        added += 1
    for email, status in inst.iter_suppressed_leads(api_key):
        add(email, 'rebote' if status == -1 else 'baja', source='instantly:lead')
        added += 1
    return {'synced': added, 'backend': backend()}


if __name__ == "__main__":
    import tempfile, os
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp()) / 's.json'
    assert not is_suppressed('a@x.mx', path=tmp)
    add('A@X.mx', 'baja', source='respuesta', path=tmp)
    assert is_suppressed('a@x.mx', path=tmp), 'baja por correo'
    assert not is_suppressed('b@x.mx', path=tmp), 'otro correo del dominio sigue permitido'
    add('y.com', 'queja', is_domain=True, path=tmp)
    assert is_suppressed('cualquiera@y.com', path=tmp), 'baja por dominio'
    add('a@x.mx', 'rebote', path=tmp)
    assert _load_local(tmp)['a@x.mx']['reason'] == 'baja', 'conserva la primera razón'
    assert is_suppressed(''), 'sin correo nunca se contacta'
    print('OK: bajas por correo y dominio, idempotente, backend', backend())
