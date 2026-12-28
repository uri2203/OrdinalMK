#!/usr/bin/env python
"""Corre las pruebas offline del SEO (indexación, programáticas, puerta de
calidad y bandeja de revisión). No toca red ni publica nada."""
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
for k in ('INDEXNOW_KEY', 'GOOGLE_INDEXING_CREDENTIALS', 'GSC_CREDENTIALS',
          'ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN'):
    os.environ.pop(k, None)

MODULES = ['engine/seo/indexing.py', 'engine/quality/gate.py',
           'engine/seo/programmatic.py', 'engine/review/queue.py']
failed = []
for m in MODULES:
    try:
        runpy.run_path(str(ROOT / m), run_name='__main__')
    except SystemExit:
        pass
    except Exception as e:
        failed.append((m, e))
        print(f'FALLÓ {m}: {e!r}')
print('\n' + ('TODO OK' if not failed else f'{len(failed)} módulos fallaron'))
sys.exit(1 if failed else 0)
