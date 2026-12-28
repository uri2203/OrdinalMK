"""
OrdinalMK — Crecimiento: almacén clave-valor (Supabase o archivo local).

Todo lo que no se puede perder (consentimientos, qué correo de ciclo de vida
ya se encoló, códigos y eventos de referidos, eventos de producto) vive en
Supabase, tabla `growth_records` (ver sql/growth.sql). En Render gratis y en
GitHub Actions el disco se borra: un archivo borrado significaría volver a
encolar correos ya enviados o perder un consentimiento.

Sin SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY se usa
reports/growth/state/<kind>/<project>.json (solo pruebas / tu PC).

Una fila = (kind, project, key) -> data (dict). Kinds usados:
  consent, lifecycle, referral_code, referral_event, event
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.prospecting import supa

STATE_DIR = REPO_ROOT / "reports" / "growth" / "state"
TABLE = 'growth_records'


class Store:
    """Almacén por (kind, project, key). base=None -> producción (Supabase si hay)."""

    def __init__(self, base: Path = None):
        self.base = Path(base) if base else STATE_DIR
        self.use_supa = base is None and supa.available()

    @property
    def backend(self) -> str:
        return 'supabase' if self.use_supa else 'local'

    # ── local ──
    def _file(self, kind: str, project: str) -> Path:
        return self.base / kind / f"{project}.json"

    def _load(self, kind: str, project: str) -> dict:
        f = self._file(kind, project)
        if not f.exists():
            return {}
        try:
            return json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            return {}

    def _save(self, kind: str, project: str, data: dict) -> None:
        f = self._file(kind, project)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding='utf-8')

    # ── API ──
    def get(self, kind: str, project: str, key: str) -> dict:
        if self.use_supa:
            rows = supa.select(TABLE, {'select': 'data', 'kind': f'eq.{kind}',
                                       'project': f'eq.{project}', 'key': f'eq.{key}'})
            return rows[0]['data'] if rows else None
        return self._load(kind, project).get(key)

    def put(self, kind: str, project: str, key: str, data: dict) -> dict:
        row = dict(data)
        row.setdefault('updated_at', datetime.now(timezone.utc).isoformat())
        if self.use_supa:
            supa.upsert(TABLE, [{'kind': kind, 'project': project, 'key': key, 'data': row,
                                 'updated_at': row['updated_at']}],
                        on_conflict='kind,project,key')
            return row
        d = self._load(kind, project)
        d[key] = row
        self._save(kind, project, d)
        return row

    def put_new(self, kind: str, project: str, key: str, data: dict) -> bool:
        """Inserta solo si la clave no existe (idempotente). True si insertó."""
        if self.get(kind, project, key) is not None:
            return False
        self.put(kind, project, key, data)
        return True

    def all(self, kind: str, project: str) -> dict:
        if self.use_supa:
            rows = supa.select(TABLE, {'select': 'key,data', 'kind': f'eq.{kind}',
                                       'project': f'eq.{project}', 'limit': 100000})
            return {r['key']: r['data'] for r in rows}
        return self._load(kind, project)


if __name__ == "__main__":
    import os, tempfile, shutil
    os.environ.pop('SUPABASE_URL', None)
    tmp = Path(tempfile.mkdtemp(prefix='gstore_'))
    try:
        s = Store(tmp)
        assert s.backend == 'local' and s.get('consent', 'p', 'a') is None
        s.put('consent', 'p', 'a', {'status': 'pending'})
        assert s.get('consent', 'p', 'a')['status'] == 'pending'
        assert s.put_new('consent', 'p', 'a', {'status': 'x'}) is False
        assert s.put_new('consent', 'p', 'b', {'status': 'y'}) is True
        assert set(s.all('consent', 'p')) == {'a', 'b'} and s.all('consent', 'otro') == {}
        assert Store().backend == 'local', 'sin Supabase -> local'
        print('OK: almacén de crecimiento (get/put/put_new idempotente/all), backend local en pruebas')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
