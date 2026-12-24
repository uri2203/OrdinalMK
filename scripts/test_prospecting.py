#!/usr/bin/env python
"""Corre las pruebas offline de la prospección (no toca red ni envía nada)."""
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
for k in ('SUPABASE_URL', 'SUPABASE_SERVICE_ROLE_KEY', 'INSTANTLY_API_KEY',
          'ZEROBOUNCE_API_KEY', 'MILLIONVERIFIER_API_KEY', 'RESEND_API_KEY',
          'ANTHROPIC_API_KEY', 'GOOGLE_PLACES_API_KEY', 'INEGI_DENUE_TOKEN'):
    os.environ.pop(k, None)

MODULES = ['icp', 'compliance', 'suppression', 'verify', 'warmup', 'guard', 'messages',
           'sender_instantly', 'source_denue', 'source_csv', 'enrich', 'store',
           'outreach', 'pipeline']
failed = []
for m in MODULES:
    try:
        runpy.run_path(str(ROOT / 'engine' / 'prospecting' / f'{m}.py'), run_name='__main__')
    except SystemExit:
        pass
    except Exception as e:
        failed.append((m, e))
        print(f'FALLÓ {m}: {e!r}')
print('\n' + ('TODO OK' if not failed else f'{len(failed)} módulos fallaron'))
sys.exit(1 if failed else 0)
