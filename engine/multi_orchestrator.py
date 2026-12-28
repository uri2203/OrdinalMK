"""
OrdinalMK — Multi-Project Orchestrator
Manages marketing automation for ALL projects from one engine.
Each project gets its own content, emails, landing pages, and deploy.
"""

import json
import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from config.projects import active_languages
from engine.governance import (
    active_projects_ordered, articles_per_day, project_priority)
from engine.quality.gate import evaluate as quality_evaluate
from engine.authority.topical import build_internal_links
from engine.authority.cannibalization import detect as detect_cannibalization
from engine.distribution.repurpose import repurpose_and_save
from engine.publishers.content_publisher import ContentPublisher
from engine.publishers.email_automation import EmailAutomation
from engine.publishers.landing_page import LandingPageGenerator
from engine.publishers.seo_optimizer import SEOOptimizer
from engine.distribution.regional import RegionalDistributor
from engine.distribution.email_segmentation import EmailSegmentation
from engine.distribution.multilang_landing import MultilangLandingPageGenerator


class MultiProjectOrchestrator:
    """Orchestrates marketing for ALL projects."""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config" / "projects.yaml"
        
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.projects = self.config.get('projects', {})
        self.engine_config = self.config.get('engine', {})
        self.results = {}
    
    def run_all_projects(self) -> dict:
        """Run marketing automation for ALL projects."""
        print(f"\n{'='*60}")
        print(f"OrdinalMK — Multi-Project Marketing Engine")
        print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Projects: {', '.join(self.projects.keys())}")
        print(f"{'='*60}\n")
        
        for project_id, project_config in self.projects.items():
            print(f"\n{'-'*60}")
            print(f"  PROJECT: {project_config['name']}")
            print(f"  {project_config['concept']}")
            print(f"{'-'*60}")
            
            result = self._run_project(project_id, project_config)
            self.results[project_id] = result
        
        # Summary
        self._print_summary()
        
        # Save results
        self._save_results()
        
        return self.results
    
    def run_project(self, project_id: str) -> dict:
        """Run marketing for a single project."""
        if project_id not in self.projects:
            return {'error': f'Project {project_id} not found'}

        return self._run_project(project_id, self.projects[project_id])

    def run_all_active(self) -> dict:
        """Corrida diaria autónoma: solo proyectos HABILITADOS, en orden de
        prioridad (gobierno). Es el punto de entrada para el cron diario."""
        ordered = active_projects_ordered(self.projects)
        print(f"\n{'='*60}")
        print(f"OrdinalMK — Corrida diaria (proyectos activos)")
        print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Activos por prioridad: " +
              ", ".join(f"{pid}({project_priority(cfg)})" for pid, cfg in ordered))
        print(f"{'='*60}")

        for project_id, project_config in ordered:
            print(f"\n{'-'*60}")
            print(f"  PROJECT: {project_config.get('name', project_id)}")
            print(f"{'-'*60}")
            self.results[project_id] = self._run_project(project_id, project_config)

        self._print_summary()
        self._save_results()
        return self.results
    
    def _run_project(self, project_id: str, config: dict) -> dict:
        """Run all marketing tasks for one project."""
        result = {
            'project': project_id,
            'name': config['name'],
            'started_at': datetime.now().isoformat(),
            'tasks': {}
        }
        
        languages = active_languages(config)
        
        # 1. Content
        print(f"\n  [1/7] Generating content...")
        result['tasks']['content'] = self._generate_content(project_id, config)
        
        # 2. Landing Pages (multi-lang)
        print(f"  [2/7] Creating multi-language landing pages...")
        result['tasks']['landing'] = self._create_multilang_landing(project_id, config)
        
        # 3. SEO (multi-lang)
        print(f"  [3/7] Optimizing SEO (multi-language)...")
        result['tasks']['seo'] = self._optimize_seo_multilang(project_id, config)
        
        # 4. Email Segmentation
        print(f"  [4/7] Setting up email segmentation...")
        result['tasks']['email'] = self._setup_email_segmentation(project_id, config)
        
        # 5. Distribution Report
        print(f"  [5/7] Generating distribution report...")
        result['tasks']['distribution'] = self._generate_distribution_report(project_id, config)
        
        # 6. Deploy (push to GitHub)
        print(f"  [6/7] Deploying to GitHub...")
        result['tasks']['deploy'] = self._deploy(project_id, config)

        # 7. Recomendaciones del director (medición + huecos + canibalización)
        print(f"  [7/7] Recomendaciones del director...")
        result['tasks']['recommendations'] = self._recommendations(project_id, config)

        # Publicar/encolar los snippets de redes generados
        try:
            from engine.distribution.social_publisher import publish_all as social_publish
            s = social_publish(project_id, config)
            if s['posted'] or s['queued']:
                print(f"    Redes: {s['posted']} publicados, {s['queued']} en cola")
        except Exception as e:
            print(f"    [redes omitido] {e}")

        # Campañas de anuncios listas para lanzar (no gasta; el dueño aprueba)
        try:
            from engine.ads.campaigns import generate as gen_campaign
            gen_campaign(project_id, config)
        except Exception as e:
            print(f"    [ads omitido] {e}")

        # Reporte por proyecto (JSON + HTML en reports/generated/)
        try:
            from engine.reporting.report import generate as gen_report
            gen_report(project_id, config)
            print(f"    Reporte guardado: reports/generated/{project_id}.html")
        except Exception as e:
            print(f"    [reporte omitido] {e}")

        # SEO técnico avanzado ("Hulk"): programático, indexación, SERP,
        # refresco, backlinks, local y alertas. Todo con fallback; nunca rompe.
        print(f"    SEO avanzado (programático, indexación, SERP, backlinks, local)...")
        result['tasks']['advanced'] = self._advanced_seo(project_id, config, languages)

        # ── growth/crecimiento (engine/growth): nada envía ni publica ──
        # lifecycle solo con config/growth.yaml -> lifecycle.enabled: true (encola).
        try:
            from engine.growth.runner import run_growth
            result['tasks']['growth'] = run_growth(project_id, config)
        except Exception as e:
            result['tasks']['growth'] = {'error': str(e)}
        # ── fin growth ──

        result['completed_at'] = datetime.now().isoformat()
        result['status'] = 'completed'

        return result

    def _advanced_seo(self, project_id: str, config: dict, languages: list) -> dict:
        """Cablea los módulos SEO avanzados. Cada bloque es tolerante a fallos."""
        out = {}
        prog_urls = []
        # 1) SEO programático (páginas a escala). Solo se arman las que tienen
        #    datos únicos suficientes, y van a REVISIÓN humana: aquí no se
        #    publica nada nuevo. A indexación solo van las ya aprobadas.
        try:
            from engine.seo.programmatic import generate as prog_gen
            r = prog_gen(project_id, config, langs=languages,
                         max_pages=(config.get('programmatic', {}) or {}).get('max_pages'))
            out['programmatic'] = {'generated': r.get('generated', 0),
                                   'published': r.get('published', 0),
                                   'en_revision': r.get('queued', 0),
                                   'sin_datos_unicos': len(r.get('skipped', []))}
            prog_urls = [p['url'] for p in r.get('pages', [])]
            if r.get('queued'):
                print(f"    Programáticas: {r['queued']} nuevas en revisión "
                      f"(python scripts/review.py list {project_id})")
        except Exception as e:
            out['programmatic'] = {'error': str(e)}
        # 2) Indexación (empuja las URLs ya aprobadas)
        try:
            from engine.seo.indexing import submit as idx_submit
            r = idx_submit(project_id, prog_urls, config)
            out['indexing'] = {'urls': r.get('urls', 0)}
        except Exception as e:
            out['indexing'] = {'error': str(e)}
        # 3) SERP tracking + movers
        try:
            from engine.measurement.serp_tracker import track, movers
            track(project_id, config)
            out['serp'] = movers(project_id)
        except Exception as e:
            out['serp'] = {'error': str(e)}
        # 4) Refresco de contenido (ejecuta reescritura solo si hay IA)
        try:
            from engine.authority.refresh import run as refresh_run
            dropped = [d['keyword'] for d in ((out.get('serp') or {}).get('down') or [])]
            r = refresh_run(project_id, config, dropped_keywords=dropped,
                            execute=bool(os.environ.get('ANTHROPIC_API_KEY')
                                         or os.environ.get('ANTHROPIC_AUTH_TOKEN')))
            out['refresh'] = {'stale': r.get('stale', 0), 'refreshed': len(r.get('refreshed', []))}
        except Exception as e:
            out['refresh'] = {'error': str(e)}
        # 5) Backlinks: siembra targets por nicho
        try:
            from engine.authority.backlinks import suggest_targets, add_targets, summary as bl_sum
            add_targets(project_id, [{'name': t['query'], 'kind': t['kind']}
                                     for t in suggest_targets(config)])
            out['backlinks'] = bl_sum(project_id)['counts']
        except Exception as e:
            out['backlinks'] = {'error': str(e)}
        # 6) SEO local: encola directorios + post GBP
        try:
            from engine.seo.local import submit as local_submit
            r = local_submit(project_id, config)
            out['local'] = {'directories': r.get('directories', 0)}
        except Exception as e:
            out['local'] = {'error': str(e)}
        # 7) Alertas: caídas de ranking + contenido en revisión
        try:
            from engine.ops.alerts import run as alerts_run
            from engine.review.queue import list_held
            alerts_run(project_id, config, movers=out.get('serp'),
                       held=len(list_held(project_id)))
        except Exception as e:
            out['alerts'] = {'error': str(e)}
        return out

    def _generate_content(self, project_id: str, config: dict) -> dict:
        """Generate content for a project."""
        try:
            # El publisher recibe TODA la config del proyecto: así usa la marca,
            # el dominio, la audiencia, el tono y las keywords correctos (y no
            # queda cableado a una sola marca).
            publisher = ContentPublisher(project_id, config)

            # Generate calendar
            calendar = publisher.get_content_calendar(7)

            # Cuota de gobierno: cuántos artículos produce esta corrida
            quota = articles_per_day(config, self.engine_config)

            # Generate + puerta de calidad + publicar
            published = held = blocked = 0
            for item in calendar[:quota]:
                article = publisher.generate_article(item['topic'], item['language'])
                gate = quality_evaluate(article)

                if gate['decision'] == 'publish':
                    result = publisher.publish_article(article)
                    if result['status'] == 'published':
                        published += 1
                        print(f"    Publicado: {result['slug'][:50]}... ({result['language']}) SEO:{result['seo_score']}")
                        # Repurposing multi-canal: snippets de redes + email
                        article['project'] = project_id
                        try:
                            repurpose_and_save(article, config)
                        except Exception as e:
                            print(f"      [repurpose omitido] {e}")
                elif gate['decision'] == 'hold_review':
                    self._hold_article(project_id, article, gate)
                    held += 1
                    print(f"    En revisión [{item['language']}]: {article['slug'][:40]}... (fiscal/legal: {', '.join(gate['flags'])})")
                else:  # blocked
                    self._hold_article(project_id, article, gate)
                    blocked += 1
                    print(f"    Bloqueado [{item['language']}]: {article['slug'][:40]}... ({'; '.join(gate['reasons'])})")

            # Autoridad temática: enlaza toda la biblioteca publicada (no solo
            # los de esta corrida) y detecta la página pilar por idioma.
            links = build_internal_links(project_id, config)
            if links['injected']:
                print(f"    Enlaces internos: {links['injected']} inyectados en {links['articles']} artículos; pilares: {links['pillars']}")

            # Guardia anti-canibalización: avisa si dos páginas compiten por la
            # misma keyword (se hundirían entre sí en Google).
            collisions = detect_cannibalization(project_id, config)
            if collisions:
                print(f"    ⚠ Canibalización: {len(collisions)} colisión(es) → " +
                      "; ".join(f"{c['slugs']} ({c['reason']})" for c in collisions[:3]))

            return {'status': 'ok', 'count': published, 'held': held,
                    'blocked': blocked, 'links': links['injected'],
                    'cannibalization': len(collisions)}
        except Exception as e:
            print(f"    Error: {e}")
            return {'status': 'error', 'message': str(e)}

    def _recommendations(self, project_id: str, config: dict) -> dict:
        """Genera y guarda recomendaciones accionables priorizadas del director."""
        try:
            from engine.intelligence.recommendations import generate_and_save
            out = generate_and_save(project_id, config)
            top = out['recommendations'][:3]
            if top:
                print(f"    {out['count']} recomendaciones (GSC={'sí' if out['gsc_available'] else 'no'}). Top:")
                for r in top:
                    print(f"      • {r['action']}")
            else:
                print("    Sin recomendaciones aún (falta contenido/medición).")
            return {'status': 'ok', 'count': out['count'], 'gsc': out['gsc_available']}
        except Exception as e:
            print(f"    Error: {e}")
            return {'status': 'error', 'message': str(e)}

    def _hold_article(self, project_id: str, article: dict, gate: dict) -> None:
        """Guarda un artículo NO publicado (bloqueado o en revisión) con el motivo.

        Los de 'hold_review' esperan visto bueno humano antes de publicarse;
        los 'blocked' quedan como registro de por qué no pasaron.
        """
        out = Path(__file__).parent.parent / "content" / project_id / "_held"
        out.mkdir(parents=True, exist_ok=True)
        payload = {**article, 'gate': gate}
        with open(out / f"{article['slug']}.json", 'w', encoding='utf-8') as f:
            json.dump(payload, f, indent=2, ensure_ascii=False, default=str)
    
    def _create_landing(self, project_id: str, config: dict) -> dict:
        """Create landing pages for a project."""
        try:
            landing_gen = LandingPageGenerator(project_id)
            
            created = 0
            for lp_config in config.get('landing_pages', []):
                products = config.get('products', [{}])
                main_product = products[0] if products else {}
                
                result = landing_gen.create_landing_page({
                    'title': f"{config['name']} - {lp_config.get('headline', '')}",
                    'headline': lp_config.get('headline', config.get('tagline', '')),
                    'subtitle': lp_config.get('subtitle', config.get('concept', '')),
                    'language': config.get('primary_language', 'es'),
                    'price': f"${main_product.get('price', 0)} {main_product.get('currency', 'USD')}/mo" if main_product.get('price', 0) > 0 else "Gratis",
                    'price_name': main_product.get('name', ''),
                    'stripe_link': main_product.get('stripe_link', '#'),
                    'meta_description': f"{config['name']} - {config['concept']}"
                })
                
                if result['status'] == 'created':
                    created += 1
                    print(f"    Landing: {lp_config['name']}")
            
            return {'status': 'ok', 'count': created}
        except Exception as e:
            print(f"    Error: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _create_multilang_landing(self, project_id: str, config: dict) -> dict:
        """Create multi-language landing pages with hreflang."""
        try:
            languages = active_languages(config)
            landing_gen = MultilangLandingPageGenerator(
                project_id, languages,
                domain=config.get('domain'),
                brand=config.get('name'),
                theme=config.get('theme'),
                og_image=config.get('og_image'),
            )
            
            created = 0
            
            # Generate main landing in all languages
            # El contenido de la landing viene del bloque `landing:` por idioma en
            # projects.yaml. `concept` puede ser un string (descripción corta), no
            # sirve como contenido multi-idioma; por eso NO se usa aquí.
            _landing = config.get('landing')
            concept = _landing if isinstance(_landing, dict) else {}
            pricing = config.get('pricing', {})
            testimonials = config.get('testimonials', [])
            
            results = landing_gen.generate_multilang_landing(
                slug='index',
                content=concept,
                pricing=pricing,
                testimonials=testimonials
            )
            
            created = len(results)
            for lang, path in results.items():
                print(f"    Landing [{lang}]: {path}")
            
            return {'status': 'ok', 'count': created, 'languages': list(results.keys())}
        except Exception as e:
            print(f"    Error: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _optimize_seo(self, project_id: str, config: dict) -> dict:
        """Generate SEO assets for a project."""
        try:
            seo = SEOOptimizer(project_id, config['domain'])
            
            # Generate sitemap
            pages = [{'slug': '', 'url': f"https://{config['domain']}/", 'priority': '1.0'}]
            for lp in config.get('landing_pages', []):
                pages.append({
                    'slug': lp.get('slug', '').lstrip('/'),
                    'url': f"https://{config['domain']}{lp.get('slug', '')}",
                    'priority': '0.8'
                })
            
            sitemap = seo.generate_sitemap(pages)
            robots = seo.generate_robots_txt()
            
            print(f"    Sitemap: {sitemap}")
            print(f"    Robots: {robots}")
            
            return {'status': 'ok'}
        except Exception as e:
            print(f"    Error: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _optimize_seo_multilang(self, project_id: str, config: dict) -> dict:
        """Generate multi-language SEO assets with hreflang."""
        try:
            languages = active_languages(config)
            distributor = RegionalDistributor(project_id, languages, domain=config.get('domain'))
            
            # Generate sitemaps per language
            sitemaps = distributor.generate_sitemap_per_language()
            
            for lang, sitemap_path in sitemaps.items():
                print(f"    Sitemap [{lang}]: {sitemap_path}")
            
            # Generate robots.txt
            robots_content = f"""User-agent: *
Allow: /

Sitemap: https://{config['domain']}/sitemap_index.xml

# OrdinalMK — Multi-language SEO
# Languages: {', '.join(languages)}
"""
            robots_path = Path(__file__).parent.parent / "published" / project_id / "robots.txt"
            robots_path.parent.mkdir(parents=True, exist_ok=True)
            with open(robots_path, 'w', encoding='utf-8') as f:
                f.write(robots_content)
            
            print(f"    Robots: {robots_path}")
            
            return {'status': 'ok', 'sitemaps': list(sitemaps.keys())}
        except Exception as e:
            print(f"    Error: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _setup_email_segmentation(self, project_id: str, config: dict) -> dict:
        """Set up email segmentation by language."""
        try:
            languages = active_languages(config)
            email_engine = EmailSegmentation(project_id, languages)
            
            # Generate segmentation report
            report = email_engine.get_segmentation_report()
            
            for lang, data in report['campaigns'].items():
                print(f"    Email [{lang}]: {data['name']} - {len(data['templates'])} templates")
            
            # Save report
            output_dir = Path(__file__).parent.parent / "published" / project_id
            output_dir.mkdir(parents=True, exist_ok=True)
            report_path = output_dir / "email_segmentation.json"
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, default=str)
            
            return {'status': 'ok', 'languages': list(report['campaigns'].keys())}
        except Exception as e:
            print(f"    Error: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _generate_distribution_report(self, project_id: str, config: dict) -> dict:
        """Generate comprehensive distribution report."""
        try:
            languages = active_languages(config)
            distributor = RegionalDistributor(project_id, languages, domain=config.get('domain'))
            
            report = distributor.get_region_report()
            
            for lang, data in report['regions'].items():
                print(f"    Region [{lang}]: {data['name']} - {data['pages_published']} pages, {len(data['countries'])} countries")
            
            # Save report
            output_dir = Path(__file__).parent.parent / "published" / project_id
            output_dir.mkdir(parents=True, exist_ok=True)
            report_path = output_dir / "distribution_report.json"
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, default=str)
            
            return {'status': 'ok', 'regions': list(report['regions'].keys())}
        except Exception as e:
            print(f"    Error: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _deploy(self, project_id: str, config: dict) -> dict:
        """Publica las landings en el repo/dominio de CADA marca, bajo /lp/.

        Cada proyecto se sirve en su propio dominio (tuialista.com, yayika.com, …)
        desde su propio repo (`github_repo`). Este paso clona ese repo, copia las
        landings bajo un subpath dedicado (`lp/` por defecto), escribe un sitemap
        propio en `lp/sitemap.xml` y referencia ese sitemap en `robots.txt`
        (append, sin pisar nada). NO toca páginas existentes ni el sitemap
        principal del sitio.

        Requiere un token con acceso de escritura a los repos de marca en la env
        `GH_TOKEN` (o `GITHUB_TOKEN`). Con `ORDINALMK_DRY_RUN=1` hace todo menos
        el commit/push (para validar sin publicar).
        """
        import os, tempfile, subprocess, shutil
        try:
            deploy_config = config.get('deploy', {})
            repo = config.get('github_repo') or deploy_config.get('repo', '')
            branch = deploy_config.get('branch', 'main')
            pages_root = deploy_config.get('pages_root', config.get('pages_root', ''))  # '' = raíz del repo
            lp_path = (deploy_config.get('lp_path', 'lp')).strip('/')
            domain = (config.get('domain') or '').strip('/')
            dry = os.getenv('ORDINALMK_DRY_RUN') == '1'

            # `auto_deploy: false` apaga la publicacion de ESE proyecto sin
            # tener que borrar su bloque deploy. La clave ya estaba en
            # projects.yaml desde el principio, pero no la leia nadie.
            if not deploy_config.get('auto_deploy', True):
                return {'status': 'skipped', 'message': 'auto_deploy: false en projects.yaml'}

            if not repo or not domain:
                return {'status': 'skipped', 'message': 'sin github_repo/domain'}

            published_dir = Path(__file__).parent.parent / "published" / project_id
            # Que se publica de cada idioma ACTIVO (lanzamiento por fases):
            #   published/<p>/<lang>/*.html      -> la landing principal
            #   published/<p>/<lang>/lp/*.html   -> las landings PROGRAMATICAS
            #                                      (giro x ciudad x idioma)
            # Las programaticas se quedaban fuera: el glob no entra en
            # subcarpetas, asi que de las 45 de tuialista solo salian los 5
            # index.html. El filtro estaba para excluir la carpeta legacy
            # `landing/` (generador viejo, SEO débil) y de paso se comia lo bueno.
            # Se lleva el idioma junto al archivo porque NO se puede deducir de
            # f.parent.name: para <lang>/lp/x.html eso daria 'lp'.
            LEGACY_DIRS = {'landing'}
            languages = active_languages(config)
            landings = []          # [(lang, Path)]
            if published_dir.exists():
                if languages:
                    lang_dirs = [published_dir / _lg for _lg in languages]
                else:
                    lang_dirs = [d for d in sorted(published_dir.iterdir())
                                 if d.is_dir() and d.name not in LEGACY_DIRS]
                _vistos = set()
                for _d in lang_dirs:
                    if not _d.is_dir():
                        continue
                    for _f in sorted(_d.glob('*.html')) + sorted((_d / 'lp').glob('*.html')):
                        _clave = (_d.name, _f.name)
                        if _clave in _vistos:      # la landing principal gana
                            continue
                        _vistos.add(_clave)
                        landings.append((_d.name, _f))
            if not landings:
                return {'status': 'skipped', 'message': 'no hay landings que publicar'}

            token = os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN', '')
            if not token and not dry:
                return {'status': 'skipped', 'message': 'falta GH_TOKEN con acceso al repo de marca'}
            auth_url = (f"https://x-access-token:{token}@github.com/{repo}.git"
                        if token else f"https://github.com/{repo}.git")

            tmp = Path(tempfile.mkdtemp(prefix='ordinalmk_'))
            try:
                subprocess.run(['git', 'clone', '--depth', '1', '--branch', branch, auth_url, str(tmp)],
                               check=True, capture_output=True)
                root = (tmp / pages_root) if pages_root else tmp
                lp_dir = root / lp_path

                # 1) Copiar landings: published/<p>/<lang>/<slug>.html -> <root>/lp/<lang>/<slug>.html
                url_entries = []
                for lang, f in landings:
                    dest = lp_dir / lang / f.name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, dest)
                    slug = f.stem
                    loc = (f"https://{domain}/{lp_path}/{lang}/"
                           if slug == 'index' else f"https://{domain}/{lp_path}/{lang}/{slug}")
                    url_entries.append(f"  <url><loc>{loc}</loc><changefreq>weekly</changefreq><priority>0.7</priority></url>")

                # 2) Sitemap propio de /lp/ (no toca el sitemap principal del sitio)
                lp_dir.mkdir(parents=True, exist_ok=True)
                sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                           + "\n".join(url_entries) + "\n</urlset>\n")
                (lp_dir / 'sitemap.xml').write_text(sitemap, encoding='utf-8')

                # 3) robots.txt: referenciar el sitemap de /lp/ (append, sin pisar)
                robots = root / 'robots.txt'
                sm_line = f"Sitemap: https://{domain}/{lp_path}/sitemap.xml"
                if robots.exists():
                    txt = robots.read_text(encoding='utf-8')
                    if sm_line not in txt:
                        robots.write_text(txt.rstrip() + "\n" + sm_line + "\n", encoding='utf-8')
                else:
                    robots.write_text(f"User-agent: *\nAllow: /\n\n{sm_line}\n", encoding='utf-8')

                if dry:
                    diff = subprocess.run(['git', '-C', str(tmp), 'add', '-A'], capture_output=True)
                    st = subprocess.run(['git', '-C', str(tmp), 'status', '--short'], capture_output=True, text=True)
                    print(f"    [DRY-RUN] {repo}: se publicarían {len(landings)} landings en /{lp_path}/")
                    print("    " + st.stdout.replace("\n", "\n    ").strip())
                    return {'status': 'dry-run', 'repo': repo, 'landings': len(landings),
                            'url': f"https://{domain}/{lp_path}/"}

                subprocess.run(['git', '-C', str(tmp), 'add', '-A'], check=True, capture_output=True)
                staged = subprocess.run(['git', '-C', str(tmp), 'diff', '--staged', '--quiet'])
                if staged.returncode != 0:
                    subprocess.run(['git', '-C', str(tmp),
                                    '-c', 'user.name=OrdinalMK Bot', '-c', 'user.email=bot@ordinalmk.dev',
                                    'commit', '-m', f'marketing(lp): landings de {project_id}'],
                                   check=True, capture_output=True)
                    subprocess.run(['git', '-C', str(tmp), 'push', 'origin', branch], check=True, capture_output=True)
                    print(f"    Publicado en {repo} -> https://{domain}/{lp_path}/ ({len(landings)} landings)")
                else:
                    print(f"    {repo}: sin cambios (ya al día)")
                return {'status': 'ok', 'repo': repo, 'url': f"https://{domain}/{lp_path}/", 'landings': len(landings)}
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        except subprocess.CalledProcessError as e:
            return {'status': 'error', 'message': f"git: {(e.stderr or b'').decode('utf-8', 'ignore')[:200]}"}
        except Exception as e:
            print(f"    Error: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _print_summary(self):
        """Print execution summary."""
        print(f"\n{'='*60}")
        print("SUMMARY")
        print(f"{'='*60}")
        
        for project_id, result in self.results.items():
            status = result.get('status', 'unknown')
            tasks = result.get('tasks', {})
            
            content_count = tasks.get('content', {}).get('count', 0)
            landing_count = tasks.get('landing', {}).get('count', 0)
            email_langs = tasks.get('email', {}).get('languages', [])
            seo_langs = tasks.get('seo', {}).get('sitemaps', [])
            dist_regions = tasks.get('distribution', {}).get('regions', [])
            
            print(f"\n  {result['name']}:")
            print(f"    Status: {status}")
            print(f"    Articles: {content_count}")
            print(f"    Landing pages: {landing_count} (multi-lang)")
            print(f"    Email: {', '.join(email_langs)}")
            print(f"    SEO: {', '.join(seo_langs)}")
            print(f"    Regions: {', '.join(dist_regions)}")
            print(f"    Deploy: {tasks.get('deploy', {}).get('status', 'N/A')}")
    
    def _save_results(self):
        """Save results to file."""
        output_dir = Path(__file__).parent.parent / "docs" / "data"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        filepath = output_dir / "marketing_report.json"
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump({
                'generated_at': datetime.now().isoformat(),
                'projects': self.results
            }, f, indent=2, default=str)
        
        print(f"\n  Report: {filepath}")
    
    def list_projects(self) -> list:
        """List all configured projects."""
        return [
            {
                'id': pid,
                'name': p['name'],
                'concept': p['concept'],
                'domain': p['domain'],
                'languages': p.get('languages', []),
                'content_topics': len(p.get('content', {}).get('topics', {}).get(p.get('primary_language', 'es'), []))
            }
            for pid, p in self.projects.items()
        ]


# --------------------------------------------------
# CLI
# --------------------------------------------------
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='OrdinalMK Multi-Project Orchestrator')
    parser.add_argument('command', choices=['run', 'run-active', 'run-project', 'list'],
                       help='Command to execute')
    parser.add_argument('--project', '-p', help='Project ID (for run-project)')
    parser.add_argument('--config', '-c', help='Config file path')
    
    args = parser.parse_args()
    
    orchestrator = MultiProjectOrchestrator(args.config)
    
    if args.command == 'run':
        orchestrator.run_all_projects()

    elif args.command == 'run-active':
        orchestrator.run_all_active()

    elif args.command == 'run-project':
        if not args.project:
            print("Error: --project required")
            sys.exit(1)
        orchestrator.run_project(args.project)
    
    elif args.command == 'list':
        projects = orchestrator.list_projects()
        print(f"\nOrdinalMK — {len(projects)} Projects Configured:\n")
        for p in projects:
            print(f"  {p['id']}:")
            print(f"    Name: {p['name']}")
            print(f"    Concept: {p['concept']}")
            print(f"    Domain: {p['domain']}")
            print(f"    Languages: {', '.join(p['languages'])}")
            print(f"    Content topics: {p['content_topics']}")
            print()
