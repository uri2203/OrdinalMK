"""
OrdinalMK — Prospección: pipeline por proyecto.

Orquesta el embudo de prospección:
  descubrir (Places) -> enriquecer (correo) -> guardar como 'nuevo' (cola de
  aprobación).  Luego, tras aprobación humana:  enviar outreach.

Segmentado por proyecto. El envío NUNCA es automático desde 'nuevo': requiere
que un humano apruebe (store.update_status -> 'aprobado').
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from engine.prospecting import icp as icp_mod
from engine.prospecting import discovery, enrich as enrich_mod, store, outreach
from engine.prospecting import compliance, suppression, source_denue


def _places_prospects(icp: dict, country: str) -> list:
    """Google Places solo para encontrar la WEB del negocio. No se guarda
    teléfono ni dirección de Places (sus términos limitan qué se puede
    almacenar); el correo y la prueba de origen salen de la web del negocio."""
    disc = discovery.discover(icp['categories'], icp['locations'],
                              max_results=icp['max_discover_per_run'],
                              language=icp['language'])
    if not disc['available']:
        return []
    out = []
    for p in disc['prospects']:
        out.append({'name': p.get('name', ''), 'website': p.get('website', ''),
                    'place_id': p.get('place_id', ''), 'query': p.get('query', ''),
                    'category': p.get('query', ''), 'country': country})
    return out


def discover_project(project_id: str, config: dict, prospects: list = None,
                     base: Path = None) -> dict:
    """Descubre + enriquece + filtra + guarda prospectos nuevos de un proyecto.
    `prospects` opcional permite inyectar una lista (test / CSV de proveedor).

    Fuentes (prospecting.sources, en orden): denue (México, oficial),
    places (solo para hallar la web), csv (proveedor con licencia; vía CLI).
    Antes de guardar se descartan: bajas, países bloqueados y correos que no
    pasan las reglas; quedan registrados con la razón para auditoría."""
    icp = icp_mod.get_icp(config)
    if not icp['enabled']:
        return {'project': project_id, 'skipped': 'prospección desactivada'}

    kwargs = {'base': base} if base else {}
    default_country = (icp['countries'] or ['MX'])[0]

    if prospects is None:
        prospects = []
        for src in icp['sources']:
            if src == 'denue' and source_denue.available():
                for cat in icp['categories']:
                    prospects += source_denue.search(cat)[:icp['max_discover_per_run']]
            elif src == 'places':
                prospects += _places_prospects(icp, default_country)
        if not prospects:
            return {'project': project_id, 'available': False,
                    'reason': 'sin fuente disponible (INEGI_DENUE_TOKEN o GOOGLE_PLACES_API_KEY)'}

    enriched = []
    for p in prospects:
        p = dict(p)
        p.setdefault('country', default_country)
        if not p.get('email') or not p.get('provenance'):
            p = enrich_mod.enrich(p) if p.get('website') else p
        enriched.append(p)

    keep, rejected = [], []
    for p in enriched:
        if not p.get('email'):
            continue
        reasons = []
        if suppression.is_suppressed(p['email']):
            reasons.append('lista de bajas')
        c = compliance.check(p, icp['sender'])
        # las condiciones del remitente se revisan al enviar; aquí solo lo del prospecto
        reasons += [r for r in c['reasons'] if 'sender.' not in r]
        if reasons:
            rejected.append({'email': p['email'], 'reasons': reasons})
        else:
            keep.append(p)

    res = store.add_prospects(project_id, keep, **kwargs)
    return {'project': project_id, 'available': True,
            'descubiertos': len(enriched), 'con_correo': len([p for p in enriched if p.get('email')]),
            'nuevos_guardados': res['added'], 'descartados': rejected, 'total': res['total']}


def approve_all_new(project_id: str, base: Path = None) -> int:
    """Aprueba todos los prospectos 'nuevo' que tengan correo (uso masivo)."""
    kwargs = {'base': base} if base else {}
    n = 0
    for p in store.by_status(project_id, 'nuevo', **kwargs):
        if p.get('email'):
            store.update_status(project_id, p.get('key') or p['email'], 'aprobado', **kwargs)
            n += 1
    return n


def send_project(project_id: str, config: dict, base: Path = None) -> dict:
    return outreach.send_to_approved(project_id, config, base=base) if base \
        else outreach.send_to_approved(project_id, config)


if __name__ == "__main__":
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp(prefix='pipeline_'))
    try:
        cfg = {
            'name': 'TuIAlista', 'domain': 'tuialista.com', 'primary_language': 'es',
            'concept': 'agentes de IA locales', 'landing': {'es': {'cta_link': 'https://tuialista.com/'}},
            'prospecting': {'enabled': True, 'max_emails_per_day': 5,
                            'categories': ['despacho contable'], 'locations': ['CDMX'],
                            'sender': {'from_name': 'TuIAlista', 'from_email': 'hola@mail.tuialista.com',
                                       'company': 'TuIAlista', 'address': 'México'}},
        }
        base = tmp / 'prospects'
        # Inyecto 2 prospectos (con correo) como si vinieran de Places+enrich
        injected = [
            {'name': 'Despacho A', 'website': 'https://a.mx', 'email': 'contacto@a.mx', 'query': 'despacho contable en CDMX',
             'category': 'despacho contable', 'country': 'MX', 'provenance': {'source_url': 'https://a.mx/contacto', 'collected_at': 'hoy'}},
            {'name': 'Despacho B', 'website': 'https://b.mx', 'email': 'info@b.mx', 'query': 'despacho contable en CDMX',
             'category': 'despacho contable', 'country': 'MX', 'provenance': {'source_url': 'https://b.mx/contacto', 'collected_at': 'hoy'}},
            {'name': 'Kanzlei', 'website': 'https://k.de', 'email': 'info@k.de', 'category': 'Steuerberater',
             'country': 'DE', 'provenance': {'source_url': 'https://k.de', 'collected_at': 'hoy'}},
        ]
        r = discover_project('demo', cfg, prospects=injected, base=base)
        print('discover:', {k: r[k] for k in ('con_correo', 'nuevos_guardados')}, '| descartados:', r['descartados'])
        assert r['con_correo'] == 3 and r['nuevos_guardados'] == 2, r
        assert r['descartados'][0]['email'] == 'info@k.de', 'Alemania no se guarda'

        # Puerta humana + cuenta: sin aprobar no hay a quién; aprobados pero
        # sin cuenta blindada, el envío se niega.
        out0 = outreach.send_to_approved('demo', cfg, base=base, dry_run=True)
        assert out0['aprobados'] == 0, 'sin aprobar no hay a quién enviar'
        n = approve_all_new('demo', base=base)
        out = outreach.send_to_approved('demo', cfg, base=base, dry_run=False)
        assert n == 2 and out.get('error') == 'envío bloqueado', out
        print('OK: pipeline descubrir->filtrar->guardar + puerta humana + envío bloqueado sin cuenta blindada')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
