"""
OrdinalMK — Prospección: freno automático (protege el dominio y la cuenta).

Antes de meter leads nuevos se revisan los números de la campaña. Si se pasan
los umbrales, se PAUSA la prospección de ese proyecto y nadie la despausa sin
hacerlo a mano (panel o CLI) después de revisar.

Umbrales (configurables en prospecting.guard):
  max_bounce_rate        0.03   (3%; Instantly y los buzones toleran poco más)
  max_unsubscribe_rate   0.02   (2%; muchas bajas = mensaje o lista equivocados)
  min_sample             30     (no juzga con menos de 30 contactados)

El estado de pausa vive en Supabase (outreach_state) para no perderse.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from engine.prospecting import supa

REPO_ROOT = Path(__file__).parent.parent.parent
LOCAL_STATE = REPO_ROOT / "reports" / "outreach_state.json"
TABLE = 'outreach_state'

DEFAULTS = {'max_bounce_rate': 0.03, 'max_unsubscribe_rate': 0.02, 'min_sample': 30}


def evaluate(counts: dict, cfg: dict = None) -> dict:
    c = dict(DEFAULTS, **(cfg or {}))
    sent = int(counts.get('contacted', 0))
    if sent < c['min_sample']:
        return {'pause': False, 'reason': f'muestra chica ({sent})'}
    bounce = counts.get('bounced', 0) / sent
    unsub = counts.get('unsubscribed', 0) / sent
    if bounce > c['max_bounce_rate']:
        return {'pause': True, 'reason': f'rebotes {bounce:.1%} > {c["max_bounce_rate"]:.0%}'}
    if unsub > c['max_unsubscribe_rate']:
        return {'pause': True, 'reason': f'bajas {unsub:.1%} > {c["max_unsubscribe_rate"]:.0%}'}
    return {'pause': False, 'reason': f'ok (rebotes {bounce:.1%}, bajas {unsub:.1%})'}


def get_state(project_id: str, path: Path = LOCAL_STATE) -> dict:
    if supa.available():
        rows = supa.select(TABLE, {'select': '*', 'project': f'eq.{project_id}'})
        return rows[0] if rows else {'project': project_id, 'paused': False}
    if path.exists():
        try:
            return json.loads(path.read_text(encoding='utf-8')).get(
                project_id, {'project': project_id, 'paused': False})
        except Exception:
            pass
    return {'project': project_id, 'paused': False}


def set_paused(project_id: str, paused: bool, reason: str, path: Path = LOCAL_STATE) -> None:
    row = {'project': project_id, 'paused': paused, 'reason': reason[:300],
           'updated_at': datetime.now(timezone.utc).isoformat()}
    if supa.available():
        supa.upsert(TABLE, [row], on_conflict='project')
        return
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except Exception:
            data = {}
    data[project_id] = row
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == "__main__":
    import tempfile, os
    os.environ.pop('SUPABASE_URL', None)
    assert not evaluate({'contacted': 10, 'bounced': 5})['pause'], 'muestra chica'
    assert evaluate({'contacted': 100, 'bounced': 4})['pause']
    assert evaluate({'contacted': 100, 'unsubscribed': 3})['pause']
    assert not evaluate({'contacted': 100, 'bounced': 2, 'unsubscribed': 1})['pause']
    tmp = Path(tempfile.mkdtemp()) / 'st.json'
    assert not get_state('t', path=tmp)['paused']
    set_paused('t', True, 'rebotes', path=tmp)
    assert get_state('t', path=tmp)['paused']
    print('OK: freno por rebotes y bajas; pausa persistente')
