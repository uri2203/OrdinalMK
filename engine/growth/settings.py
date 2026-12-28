"""
OrdinalMK — Crecimiento: configuración (config/growth.yaml).

Cada proyecto tiene su bloque en config/growth.yaml. Un proyecto de
projects.yaml puede, además, traer un bloque `growth:` que se fusiona encima
(útil para overrides puntuales). Cualquier valor que contenga "EDGAR decide"
cuenta como NO configurado (is_unset): lo que dependa de él se detiene y lo
dice, nunca se inventa.
"""

import copy
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

GROWTH_FILE = REPO_ROOT / "config" / "growth.yaml"
PLACEHOLDER = "edgar decide"


def is_unset(value) -> bool:
    """True si el valor falta o es un marcador "EDGAR decide"."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip() or PLACEHOLDER in value.strip().lower()
    if isinstance(value, (list, dict)):
        return len(value) == 0
    return False


def _merge(base: dict, extra: dict) -> dict:
    out = copy.deepcopy(base or {})
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_file(path: Path = GROWTH_FILE) -> dict:
    if not Path(path).exists():
        return {}
    import yaml
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def growth_config(project_id: str, project_config: dict = None, data: dict = None) -> dict:
    """Bloque de crecimiento de un proyecto = defaults + growth.yaml + projects.yaml:growth."""
    data = load_file() if data is None else data
    defaults = data.get('defaults') or {}
    proj = (data.get('projects') or {}).get(project_id) or {}
    merged = _merge(defaults, proj)
    merged = _merge(merged, (project_config or {}).get('growth') or {})
    return merged


def link(gcfg: dict, name: str) -> str:
    """URL configurada o '' si falta / es marcador. Solo https."""
    v = (gcfg.get('links') or {}).get(name)
    if is_unset(v) or not str(v).startswith('https://'):
        return ''
    return str(v).strip()


def holdout_pct(gcfg: dict) -> int:
    try:
        return max(0, min(100, int(gcfg.get('holdout_pct', 50))))
    except (TypeError, ValueError):
        return 50


def load_projects() -> dict:
    """projects.yaml completo (con overrides del panel)."""
    from config.projects import load_config
    return (load_config() or {}).get('projects') or {}


if __name__ == "__main__":
    assert is_unset(None) and is_unset('') and is_unset('EDGAR decide') and is_unset('  edgar DECIDE (p. ej.)')
    assert not is_unset(30) and not is_unset(False) and not is_unset('https://x.com')
    data = {'defaults': {'holdout_pct': 50, 'links': {'a': 'https://a'}},
            'projects': {'p': {'links': {'b': 'EDGAR decide', 'c': 'http://inseguro'}}}}
    g = growth_config('p', {'growth': {'holdout_pct': 20}}, data=data)
    assert g['holdout_pct'] == 20 and link(g, 'a') == 'https://a'
    assert link(g, 'b') == '' and link(g, 'c') == '', 'marcador y http no cuentan'
    real = growth_config('tuialista')
    assert real['affiliate']['commission_pct'] == 30 and real['lifecycle']['enabled'] is False
    for pid in ('tuialista', 'lastmile', 'yayika'):
        assert growth_config(pid)['lifecycle']['enabled'] is False, 'apagado por defecto'
    print('OK: config de crecimiento (defaults + growth.yaml + override), marcadores EDGAR decide')
