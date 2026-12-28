"""
OrdinalMK — Crecimiento: lo que corre en la corrida diaria (orquestador).

Cada bloque es tolerante a fallos y NADA se envía ni se publica:
  - lifecycle: solo si config/growth.yaml -> lifecycle.enabled (y con
    Supabase o local_state_ok); encola borradores.
  - referidos: solo si referral.enabled; bitácora + recompensas calculadas
    (Edgar las aplica) + aviso a la cola de lo ya aplicado.
  - comparaciones: las que pasan la puerta van a la bandeja de revisión.
  - North Star semanal: reports/growth/<proyecto>-<semana>.md/json.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.growth.settings import growth_config


def run_growth(project_id: str, config: dict, now=None) -> dict:
    gcfg = growth_config(project_id, config)
    out = {}
    try:
        from engine.growth import lifecycle
        out['lifecycle'] = lifecycle.run_if_enabled(project_id, config, gcfg, now=now)
    except Exception as e:
        out['lifecycle'] = {'error': str(e)}
    try:
        if (gcfg.get('referral') or {}).get('enabled'):
            from engine.growth import referral
            out['referral'] = {'ingest': referral.ingest(project_id),
                               'rewards': len(referral.rewards(project_id, gcfg, now=now)['nuevas']),
                               'emails': referral.queue_reward_emails(project_id, config, gcfg)['queued']}
        else:
            out['referral'] = {'skipped': 'referral.enabled: false'}
    except Exception as e:
        out['referral'] = {'error': str(e)}
    try:
        from engine.growth import comparisons
        c = comparisons.generate(project_id, config, gcfg=gcfg)
        out['comparisons'] = {'review': len(c['review']), 'blocked': len(c['blocked']),
                              'published': len(c['published'])}
    except Exception as e:
        out['comparisons'] = {'error': str(e)}
    try:
        from engine.growth import experiments
        rep = experiments.weekly_report(project_id, config, gcfg, now=now)
        out['north_star'] = rep['north_star']
    except Exception as e:
        out['north_star'] = {'error': str(e)}
    return out


if __name__ == "__main__":
    import os
    os.environ.pop('SUPABASE_URL', None)
    cfg = {'name': 'Yayika', 'languages': ['es'], 'domain': 'yayika.com', 'products': [{'price': 99}]}
    # sin escribir a disco: solo comprobamos que el interruptor apagado no hace nada
    from engine.growth import lifecycle
    assert 'skipped' in lifecycle.run_if_enabled('yayika', cfg, growth_config('yayika'))
    print('OK: runner (lifecycle apagado por defecto, bloques tolerantes a fallos)')
