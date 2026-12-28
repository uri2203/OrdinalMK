"""
OrdinalMK — Indexación automática (Google Indexing API + IndexNow).

Publicar no basta: Google puede tardar SEMANAS en encontrar una página. Este
módulo empuja las URLs nuevas/actualizadas a los buscadores en minutos:

  - IndexNow (Bing, Yandex, Seznam, Naver): POST simple con una clave. Requiere
    subir un archivo <key>.txt a la raíz del dominio (se documenta en el manifest).
  - Google Indexing API: notifica URL_UPDATED (requiere service account con el
    permiso "Owner" en Search Console del dominio). OJO: Google SOLO la admite
    para páginas con datos estructurados JobPosting o BroadcastEvent (dentro
    de un VideoObject, para transmisiones en vivo). Mandarle landings o
    artículos normales viola sus términos y puede costar la cuota o el acceso.
    Por eso aquí solo van a esa API las URLs marcadas con uno de esos tipos.
  - Search Console (webmasters v3, sitemaps.submit): para TODAS las demás URLs
    se reenvía el sitemap del dominio, que es la vía que Google sí acepta:
      PUT https://www.googleapis.com/webmasters/v3/sites/{siteUrl}/sitemaps/{feedpath}
    Con las mismas credenciales de service account (scope webmasters).

Cómo se marca una URL para la Indexing API: en vez de un string, pasa un dict
    {'url': 'https://.../vacante-123', 'schema_type': 'JobPosting'}
(también acepta 'schema_types' / 'structured_data' como lista de tipos).
Un string simple = página normal = va por sitemap.

Todo con fallback: sin credenciales, encola a archivo (dry-run) y no rompe.
Las funciones que construyen payloads y deciden la ruta son puras (testeables
sin red).

Cola: reports/index_queue/<project>.jsonl
Env: INDEXNOW_KEY, GOOGLE_INDEXING_CREDENTIALS (o GSC_CREDENTIALS).
Config opcional por proyecto:
    seo:
      search_console_site: "sc-domain:tuialista.com"   # propiedad en GSC
      sitemaps: ["https://tuialista.com/sitemap.xml"]  # feeds a reenviar
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

REPO_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

QUEUE_DIR = REPO_ROOT / "reports" / "index_queue"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
GOOGLE_ENDPOINT = "https://indexing.googleapis.com/v3/urlNotifications:publish"
GSC_SITEMAPS_ENDPOINT = "https://www.googleapis.com/webmasters/v3/sites/{site}/sitemaps/{feed}"
# Únicos tipos de datos estructurados que Google admite en la Indexing API.
GOOGLE_INDEXING_TYPES = frozenset({'JobPosting', 'BroadcastEvent'})


def _host(url_or_domain: str) -> str:
    h = (url_or_domain or '').replace('https://', '').replace('http://', '').strip('/')
    return h.split('/')[0]


def _url_of(entry) -> str:
    if isinstance(entry, dict):
        return (entry.get('url') or '').strip()
    return (entry or '').strip() if isinstance(entry, str) else ''


def schema_types(entry) -> set:
    """Tipos de datos estructurados declarados para una URL (función pura)."""
    if not isinstance(entry, dict):
        return set()
    out = set()
    for key in ('schema_type', 'schema_types', 'structured_data'):
        v = entry.get(key)
        if isinstance(v, str):
            out.add(v.strip())
        elif isinstance(v, (list, tuple, set)):
            out.update(str(x).strip() for x in v if x)
    return {t for t in out if t}


def google_indexing_eligible(entry) -> bool:
    """¿Admite Google esta URL en la Indexing API? Solo JobPosting/BroadcastEvent."""
    return bool(schema_types(entry) & GOOGLE_INDEXING_TYPES)


def route_for_google(entries: list) -> dict:
    """Decide por dónde va cada URL a Google (función pura).

    {'indexing_api': [urls con JobPosting/BroadcastEvent],
     'sitemap':      [todas las demás, se cubren reenviando el sitemap]}
    """
    api, rest, seen = [], [], set()
    for e in entries or []:
        u = _url_of(e)
        if not u or u in seen:
            continue
        seen.add(u)
        (api if google_indexing_eligible(e) else rest).append(u)
    return {'indexing_api': api, 'sitemap': rest}


def search_console_site(config: dict) -> str:
    """Propiedad de Search Console: seo.search_console_site o https://<dominio>/."""
    site = ((config or {}).get('seo') or {}).get('search_console_site')
    if site:
        return site
    host = _host((config or {}).get('domain', ''))
    return f"https://{host}/" if host else ''


def sitemap_feeds(config: dict) -> list:
    """Sitemaps a reenviar: seo.sitemaps, o el sitemap raíz + el de /lp/ si el
    proyecto publica landings con deploy."""
    cfg = config or {}
    feeds = (cfg.get('seo') or {}).get('sitemaps')
    if feeds:
        return [f for f in feeds if f]
    host = _host(cfg.get('domain', ''))
    if not host:
        return []
    out = [f"https://{host}/sitemap.xml"]
    deploy = cfg.get('deploy') or {}
    if deploy.get('auto_deploy', False):
        lp = (deploy.get('lp_path') or 'lp').strip('/')
        out.append(f"https://{host}/{lp}/sitemap.xml")
    return out


def sitemap_submit_request(site_url: str, feedpath: str) -> dict:
    """Petición de Search Console sitemaps.submit (función pura)."""
    return {'method': 'PUT',
            'url': GSC_SITEMAPS_ENDPOINT.format(site=quote(site_url, safe=''),
                                                feed=quote(feedpath, safe=''))}


def indexnow_payload(host: str, key: str, urls: list, key_location: str = None) -> dict:
    """Construye el cuerpo JSON de IndexNow (función pura)."""
    body = {'host': host, 'key': key, 'urlList': list(urls)}
    body['keyLocation'] = key_location or f"https://{host}/{key}.txt"
    return body


def _enqueue(project_id: str, urls: list, engine: str, reason: str,
             queue_dir: Path = QUEUE_DIR) -> dict:
    queue_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).isoformat()
    with open(queue_dir / f"{project_id}.jsonl", 'a', encoding='utf-8') as f:
        for u in urls:
            f.write(json.dumps({'url': u, 'engine': engine, 'ts': ts,
                                'status': 'queued', 'reason': reason},
                               ensure_ascii=False) + "\n")
    return {'engine': engine, 'queued': len(urls), 'reason': reason}


def submit_indexnow(project_id: str, urls: list, config: dict,
                    queue_dir: Path = QUEUE_DIR) -> dict:
    key = os.environ.get('INDEXNOW_KEY')
    host = _host(config.get('domain', ''))
    if not urls:
        return {'engine': 'indexnow', 'sent': 0, 'reason': 'sin urls'}
    if not key or not host:
        return _enqueue(project_id, urls, 'indexnow',
                        'falta INDEXNOW_KEY o domain', queue_dir)
    try:
        import requests
        body = indexnow_payload(host, key, urls)
        r = requests.post(INDEXNOW_ENDPOINT, json=body, timeout=15)
        ok = r.status_code in (200, 202)
        if not ok:
            return _enqueue(project_id, urls, 'indexnow', f'http {r.status_code}', queue_dir)
        return {'engine': 'indexnow', 'sent': len(urls), 'status': r.status_code}
    except Exception as e:
        return _enqueue(project_id, urls, 'indexnow', f'error {type(e).__name__}', queue_dir)


def _creds_path() -> str:
    return os.environ.get('GOOGLE_INDEXING_CREDENTIALS') or os.environ.get('GSC_CREDENTIALS') or ''


def submit_google(project_id: str, urls: list, config: dict,
                  queue_dir: Path = QUEUE_DIR) -> dict:
    """Indexing API de Google. SOLO recibe URLs con JobPosting/BroadcastEvent;
    cualquier otra se descarta aquí (va por sitemap con submit_sitemaps)."""
    routed = route_for_google(urls)
    urls = routed['indexing_api']
    creds_path = _creds_path()
    if not urls:
        return {'engine': 'google', 'sent': 0,
                'reason': 'ninguna url con JobPosting/BroadcastEvent (las demás van por sitemap)'}
    if not creds_path or not Path(creds_path).exists():
        return _enqueue(project_id, urls, 'google',
                        'falta GOOGLE_INDEXING_CREDENTIALS', queue_dir)
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
        scopes = ['https://www.googleapis.com/auth/indexing']
        creds = service_account.Credentials.from_service_account_file(creds_path, scopes=scopes)
        session = AuthorizedSession(creds)
        sent = 0
        for u in urls:
            resp = session.post(GOOGLE_ENDPOINT, json={'url': u, 'type': 'URL_UPDATED'}, timeout=15)
            if resp.status_code == 200:
                sent += 1
        return {'engine': 'google', 'sent': sent, 'total': len(urls)}
    except Exception as e:
        return _enqueue(project_id, urls, 'google', f'error {type(e).__name__}', queue_dir)


def submit_sitemaps(project_id: str, config: dict, queue_dir: Path = QUEUE_DIR,
                    feeds: list = None) -> dict:
    """Reenvía el/los sitemap(s) a Google por Search Console (sitemaps.submit).
    Sin credenciales o con error, encola los feeds; nunca rompe."""
    feeds = list(feeds) if feeds is not None else sitemap_feeds(config)
    site = search_console_site(config)
    if not feeds or not site:
        return {'engine': 'google_sitemap', 'sent': 0, 'reason': 'sin sitemap o sin dominio'}
    creds_path = _creds_path()
    if not creds_path or not Path(creds_path).exists():
        return _enqueue(project_id, feeds, 'google_sitemap',
                        'falta GOOGLE_INDEXING_CREDENTIALS', queue_dir)
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
        scopes = ['https://www.googleapis.com/auth/webmasters']
        creds = service_account.Credentials.from_service_account_file(creds_path, scopes=scopes)
        session = AuthorizedSession(creds)
        sent, failed = 0, []
        for feed in feeds:
            req = sitemap_submit_request(site, feed)
            resp = session.put(req['url'], timeout=15)
            if resp.status_code in (200, 204):
                sent += 1
            else:
                failed.append((feed, resp.status_code))
        for feed, code in failed:
            _enqueue(project_id, [feed], 'google_sitemap', f'http {code}', queue_dir)
        return {'engine': 'google_sitemap', 'sent': sent, 'total': len(feeds), 'site': site}
    except Exception as e:
        return _enqueue(project_id, feeds, 'google_sitemap', f'error {type(e).__name__}', queue_dir)


def submit(project_id: str, urls: list, config: dict,
           queue_dir: Path = QUEUE_DIR) -> dict:
    """Empuja a IndexNow (todas) + Google (Indexing API solo para JobPosting/
    BroadcastEvent; el resto, reenviando el sitemap por Search Console).
    Lo que falle se encola. Nunca rompe.

    `urls`: strings (páginas normales) o dicts {'url', 'schema_type'}."""
    entries = [e for e in (urls or []) if _url_of(e)]
    plain = [_url_of(e) for e in entries]
    routed = route_for_google(entries)
    google_sitemap = (submit_sitemaps(project_id, config, queue_dir)
                      if routed['sitemap'] else
                      {'engine': 'google_sitemap', 'sent': 0, 'reason': 'sin urls normales'})
    return {
        'project': project_id,
        'urls': len(plain),
        'routing': {'indexing_api': len(routed['indexing_api']),
                    'sitemap': len(routed['sitemap'])},
        'indexnow': submit_indexnow(project_id, plain, config, queue_dir),
        'google': submit_google(project_id, entries, config, queue_dir),
        'google_sitemap': google_sitemap,
    }


def pending(project_id: str, queue_dir: Path = QUEUE_DIR) -> int:
    f = queue_dir / f"{project_id}.jsonl"
    if not f.exists():
        return 0
    return sum(1 for line in f.read_text(encoding='utf-8').splitlines() if line.strip())


if __name__ == "__main__":
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp(prefix='idx_'))
    try:
        cfg = {'domain': 'tuialista.com'}
        urls = ['https://tuialista.com/es/lp/despacho-contable-guadalajara/',
                'https://tuialista.com/es/lp/asesoria-fiscal-monterrey/']

        # 1) payload de IndexNow (puro)
        body = indexnow_payload('tuialista.com', 'ABC123', urls)
        print('payload keys:', sorted(body.keys()))
        assert body['host'] == 'tuialista.com' and body['key'] == 'ABC123'
        assert body['keyLocation'] == 'https://tuialista.com/ABC123.txt'
        assert body['urlList'] == urls

        # 2) ruteo a Google (puro): solo JobPosting/BroadcastEvent van a la
        #    Indexing API; landings/artículos normales van por sitemap
        job = {'url': 'https://tuialista.com/empleos/contador-cdmx/', 'schema_type': 'JobPosting'}
        live = {'url': 'https://tuialista.com/en-vivo/demo/', 'structured_data': ['VideoObject', 'BroadcastEvent']}
        art = {'url': 'https://tuialista.com/blog/facturas/', 'schema_type': 'Article'}
        r = route_for_google(urls + [job, live, art, urls[0], '', None])
        assert r['indexing_api'] == [job['url'], live['url']], r
        assert r['sitemap'] == urls + [art['url']], 'normales + Article por sitemap, sin duplicados'
        assert google_indexing_eligible(job) and google_indexing_eligible(live)
        assert not google_indexing_eligible(art) and not google_indexing_eligible(urls[0])
        assert not google_indexing_eligible({'url': 'x', 'schema_type': 'jobposting'}), 'tipo exacto'
        assert route_for_google([]) == {'indexing_api': [], 'sitemap': []}

        # 3) petición de Search Console sitemaps.submit (pura, url-encoded)
        req = sitemap_submit_request('sc-domain:tuialista.com', 'https://tuialista.com/sitemap.xml')
        assert req['method'] == 'PUT'
        assert req['url'] == ('https://www.googleapis.com/webmasters/v3/sites/'
                              'sc-domain%3Atuialista.com/sitemaps/'
                              'https%3A%2F%2Ftuialista.com%2Fsitemap.xml'), req['url']
        assert search_console_site(cfg) == 'https://tuialista.com/'
        assert search_console_site({'seo': {'search_console_site': 'sc-domain:x.com'}}) == 'sc-domain:x.com'
        assert sitemap_feeds(cfg) == ['https://tuialista.com/sitemap.xml']
        assert sitemap_feeds({'domain': 'tuialista.com', 'deploy': {'auto_deploy': True}}) == [
            'https://tuialista.com/sitemap.xml', 'https://tuialista.com/lp/sitemap.xml']
        assert sitemap_feeds({'domain': 'x.com', 'seo': {'sitemaps': ['https://x.com/s.xml']}}) == ['https://x.com/s.xml']

        # 4) sin credenciales: páginas normales -> IndexNow encola las 2 URLs,
        #    Google NO recibe ninguna en la Indexing API y el sitemap se encola
        os.environ.pop('INDEXNOW_KEY', None)
        os.environ.pop('GOOGLE_INDEXING_CREDENTIALS', None)
        os.environ.pop('GSC_CREDENTIALS', None)
        res = submit('demo', urls, cfg, queue_dir=tmp)
        print('resultado:', res['indexnow']['reason'], '|', res['google']['reason'],
              '|', res['google_sitemap']['reason'])
        assert res['indexnow'].get('queued') == 2
        assert res['google'].get('sent') == 0 and 'queued' not in res['google']
        assert res['google_sitemap'].get('queued') == 1 and res['google_sitemap']['engine'] == 'google_sitemap'
        assert res['routing'] == {'indexing_api': 0, 'sitemap': 2}
        assert pending('demo', queue_dir=tmp) == 3, '2 IndexNow + 1 sitemap en cola'

        # 5) con una vacante: va a la Indexing API (se encola sin credenciales) y
        #    no hace falta reenviar sitemap si no hay páginas normales
        res2 = submit('demo2', [job], cfg, queue_dir=tmp)
        assert res2['google'].get('queued') == 1 and res2['google_sitemap']['sent'] == 0
        assert res2['indexnow'].get('queued') == 1, 'IndexNow recibe todas, sin cambios'

        # 6) host limpio desde url completa
        assert _host('https://www.tuialista.com/algo') == 'www.tuialista.com'

        # 7) sin urls -> no encola
        empty = submit('demo', [], cfg, queue_dir=tmp)
        assert empty['indexnow']['sent'] == 0
        print('en cola:', pending('demo', queue_dir=tmp))
        print('OK: indexacion (IndexNow igual; Indexing API solo JobPosting/BroadcastEvent; resto por sitemap en Search Console; fallback a cola)')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
