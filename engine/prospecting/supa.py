"""
OrdinalMK — Prospección: acceso mínimo a Supabase (REST/PostgREST).

Todo lo que NO se puede perder (lista de bajas, prospectos, estado de pausa)
vive en Supabase, no en archivos: en Render gratis el disco se borra en cada
reinicio y un archivo borrado significa volver a escribirle a quien pidió baja.

Env:
  SUPABASE_URL                 https://<proyecto>.supabase.co
  SUPABASE_SERVICE_ROLE_KEY    llave de servicio (solo en el servidor; nunca en
                               el navegador ni en el repo)

Sin esas variables, available() es False y los módulos que dependen de esto
se niegan a ENVIAR (pueden seguir en modo prueba con archivos locales).
"""

import os


def _url() -> str:
    return (os.environ.get('SUPABASE_URL') or '').rstrip('/')


def _key() -> str:
    return os.environ.get('SUPABASE_SERVICE_ROLE_KEY') or ''


def available() -> bool:
    return bool(_url() and _key())


def _headers(extra: dict = None) -> dict:
    h = {'apikey': _key(), 'Authorization': f'Bearer {_key()}',
         'Content-Type': 'application/json'}
    if extra:
        h.update(extra)
    return h


def select(table: str, params: dict, timeout: int = 20) -> list:
    import requests
    r = requests.get(f"{_url()}/rest/v1/{table}", headers=_headers(),
                     params=params, timeout=timeout)
    r.raise_for_status()
    return r.json()


def upsert(table: str, rows: list, on_conflict: str, timeout: int = 20) -> None:
    if not rows:
        return
    import requests
    r = requests.post(f"{_url()}/rest/v1/{table}", headers=_headers(
        {'Prefer': 'resolution=merge-duplicates,return=minimal'}),
        params={'on_conflict': on_conflict}, json=rows, timeout=timeout)
    r.raise_for_status()


def insert_ignore(table: str, rows: list, on_conflict: str, timeout: int = 20) -> None:
    """Inserta y deja intactas las filas que ya existían (no pisa una baja)."""
    if not rows:
        return
    import requests
    r = requests.post(f"{_url()}/rest/v1/{table}", headers=_headers(
        {'Prefer': 'resolution=ignore-duplicates,return=minimal'}),
        params={'on_conflict': on_conflict}, json=rows, timeout=timeout)
    r.raise_for_status()
