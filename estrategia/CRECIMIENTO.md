# Crecimiento en OrdinalMK (`engine/growth/`)

Objetivo: que los clientes lleguen y se queden **sin que vendas en persona**, y medir cada semana si de verdad está creciendo. Todo está construido con una regla: **nada se envía ni se publica solo**.

- Correos → cola de borradores (`reports/email_queue/queue.jsonl`, `status: draft`).
- Páginas → bandeja de revisión (`content/<proyecto>/_held/`, se aprueban con `scripts/review.py` o el panel).
- Kits y textos de lanzamiento → archivos `.md` que tú subes a mano.
- Correo a personas → solo con **doble opt-in** registrado y fuera de la **lista de bajas** (la misma de la prospección, permanente para los tres proyectos).
- Cualquier valor que diga `"EDGAR decide"` en `config/growth.yaml` cuenta como no configurado: lo que dependa de él se detiene y dice qué falta. Nada se inventa.

Para ver qué te falta configurar en cada proyecto:

```
python scripts/growth.py status
```

---

## 1. Qué hace cada pieza

| Pieza | Archivo | Qué hace | ¿Automático? |
|---|---|---|---|
| Ciclo de vida | `lifecycle.py` (+ `copy_lifecycle.py`) | Correos por comportamiento: bienvenida, empujón si no se activa, cuenta regresiva de la prueba, avance propio, prueba terminada, recuperación, petición de reseña. | Corre en la corrida diaria **solo** si `lifecycle.enabled: true`. Solo encola. |
| Doble opt-in | `consent.py` | Registra la solicitud de alta, encola el correo de confirmación, guarda la prueba (fecha, origen) y la baja. `can_email()` lo usan lifecycle, referidos y el módulo de ventas. | Lo llama tu portal/app al registrar y al confirmar. |
| Eventos | `events.py` | Junta los eventos de producto (`trial_started`, `recipe_run`, `shipment_created`, `cycle_logged`…) con las conversiones de Stripe que ya existían. | Los registra tu producto (webhook o CLI). |
| Referidos | `referral.py` | Código y enlace por cliente, bitácora de referidos, recompensas de doble lado calculadas (no aplicadas), textos para compartir y avisos. | Si `referral.enabled: true`. Las recompensas las aplicas tú. |
| Socios / afiliados | `partners.py` | Segmentos por proyecto, cola de primeros contactos B2B (con todas las puertas de la prospección) y kit del programa por idioma. | No. Tú corres la cola y revisas. |
| Comparaciones | `comparisons.py` | Páginas "alternativa a X" y "{marca} vs X" solo con datos con fuente y fecha. | Se generan a diario **a revisión**; tú apruebas. |
| Lanzamiento | `launch.py` | Product Hunt, directorios, fichas de tiendas (Yayika) y checklist con fechas. | No. Genera `estrategia/lanzamiento/`. |
| Experimentos + North Star | `experiments.py` | Registro de experimentos con control y reporte semanal por producto. | El reporte se escribe a diario en `reports/growth/`. |

### 1.1 Journeys de ciclo de vida

Cada paso tiene: cuándo toca (días después del evento ancla), condiciones de salida, si lleva grupo de control y ventana (si se pasa, no sale tarde). Máximo **1 correo de ciclo de vida por persona al día**. Si falta un enlace en `links`, ese paso no sale y el resultado dice cuál falta. Todos llevan pie con el enlace de baja.

**TuIAlista** (evento de activación: `recipe_run`, prueba de 7 días)

| Paso | Día | Sale si… | Control |
|---|---|---|---|
| Bienvenida: corre tu primera receta | 0 | — | no |
| Empujón: ¿te atoraste? (+ herramienta gratis) | 3 | ya corrió una receta o pagó | **50 %** |
| Tu avance (recetas corridas, agentes usados) | 4 | pagó; solo si ya corrió receta | no |
| Te quedan 2 días | 5 | pagó | no |
| Mañana termina tu prueba | 6 | pagó | no |
| Terminó tu prueba | 7 | pagó | no |
| Recuperación | 30 días tras cancelar | volvió a pagar | no |
| Reseña honesta (G2/Capterra) | 14 días tras el primer pago | canceló; sin `review_links` no sale | no |

**Last-Mile** (activación: `shipment_created`)

| Paso | Día | Sale si… | Control |
|---|---|---|---|
| Bienvenida al piloto: crea tu empresa | 0 | ya creó la empresa | no |
| Da de alta a tu primer repartidor | 1 | ya lo hizo | no |
| ¿Creamos tu primer envío? | 3 | ya tiene envíos | **50 %** |
| Página de rastreo con tu marca | 7 | ya la compartió | no |
| CFDI 4.0 con Carta Porte (**solo México**) | 14 | ya lo configuró | no |
| Reseña honesta | 30 días tras el primer pago | canceló | no |

**Yayika** (activación: `cycle_logged`)

| Paso | Día | Sale si… | Control |
|---|---|---|---|
| Bienvenida a fundadoras + calculadora de fase | 0 | — | no |
| Registra tu ciclo | 2 | ya lo registró | **50 %** |
| Tu semana por fases | 7 | — | no |
| ¿Cómo te ha ido? (opinión honesta; si quiere, se publica tal cual) | 25 | canceló | no |
| Recuperación de membresía | 30 días tras cancelar | volvió a pagar | no |

En Yayika ningún correo lleva datos del ciclo (se dice en el correo del día 7).

Idiomas: TuIAlista 6 (es en pt fr de it), Last-Mile 12 (es en pt fr de zh ja ko ar hi it nl), Yayika 5 (es en pt fr de). La prueba revisa que cada paso tenga texto en todos.

### 1.2 Referidos vs. afiliados

- **Afiliado** = socio (despacho, agencia, creadora) que gana **comisión en dinero** por cada venta. Ya existe en TuIAlista (30 % recurrente) y en Yayika ("Gana con Yayika"). Lo maneja `partners.py` + el panel de afiliados de cada producto.
- **Referido** = un **cliente** invita a otro; cuando el invitado paga y sigue activo (`min_days_paid`), **ganan los dos** una recompensa del producto. Sin dinero.
- Si una venta trae código de afiliado y de referido, se paga solo la del afiliado (lo decides tú al aplicar; la bitácora te muestra los dos).
- El mensaje para invitar lo manda **el cliente** desde su cuenta; OrdinalMK nunca le escribe a la persona invitada.

### 1.3 Socios: quién y por dónde

| Proyecto | Segmento | Canal |
|---|---|---|
| TuIAlista | Despachos contables y consultores en México | Correo B2B a la **cola** con las puertas de la prospección (país, bajas, correo de negocio, prueba de origen, aviso de privacidad, domicilio). |
| TuIAlista | Gestorías en España | **Solo opt-in**: formulario de socios, boletines de asociaciones que escriben a sus suscriptores, eventos con inscripción, contenido. En España el correo comercial sin autorización previa está prohibido (LSSI art. 21). |
| Last-Mile | Agencias Shopify / Tiendanube / WooCommerce (MX, BR) y consultores de logística (MX) | Correo B2B a la cola con las mismas puertas (Brasil exige la evaluación de interés legítimo, `lia_url`). |
| Yayika | Creadoras y redes de mujeres | **Solo formulario de solicitud.** Nunca correo ni mensajes en frío (candado B2C). |

Sin comisión definida (`affiliate.commission_pct` / `recurring`) y sin `apply_url`, no se escribe a nadie. Los kits (`estrategia/socios/<proyecto>/<idioma>.md`) leen los términos de `growth.yaml`; lo que falta sale "por confirmar" y el kit queda marcado **BORRADOR**.

### 1.4 Comparaciones

Datos sembrados (con fuente y fecha):

- Onfleet: desde 619 USD/mes con 2,500 tareas; Scale desde 1,349; Enterprise típicamente desde 3,099 — https://onfleet.com/pricing (dic 2026).
- Shipday: Basic gratis hasta 300 pedidos/mes; Branded Elite desde 99 USD — https://shipday.com/pricing (dic 2026).
- MyFlo: membresía Cycle Syncing 28 USD/mes o 279.99/año, ficha en inglés — https://apps.apple.com/us/app/-/id1152657123 (nov 2026).
- AnythingLLM: chat local gratuito y de código abierto que el usuario configura — https://github.com/mintplex-labs/anything-llm. **Sin fecha de consulta**: las páginas de TuIAlista quedan bloqueadas hasta que verifiques y pongas `as_of` en `comparisons.py`.

Reglas: sin fuente https o sin fecha → bloqueada; dato con más de 180 días → bloqueada; cada línea de "cuándo conviene cada uno" apunta a los datos que la respaldan. Las páginas también dicen lo que juega en contra nuestra (p. ej. "Shipday Basic es gratis; Last-Mile no tiene plan gratuito"). Las aprobadas se escriben en `published/<p>/<idioma>/lp/` y el deploy las sube con las demás landings.

---

## 2. Investigación que respalda esto

- **Customer.io, playbook de activación** — https://customer.io/learn/product-led-growth/saas-activation-playbook
  - Elegir **un** evento de activación por producto.
  - Onboarding por comportamiento: empujón **3 días** después del alta si no se activó, que se cancela al activarse, con **50 % de control** para medirlo.
  - Correos de cuenta regresiva **7 días y 1 día** antes de que venza la prueba y aviso de prueba terminada (nuestra prueba es de 7 días: avisamos a 2 días y a 1 día).
  - Personalizar con el **avance real** de la persona.
  - Onboarding **localizado** subió conversiones 6–7 % (Notion).
  - StatusPage puntuó a sus usuarios de prueba y subió la conversión de prueba a pago **2.4×** (la puntuación de leads/PQL vive en el módulo de ventas).
  - Mediana de conversión gratis → pago: **8 % en 6 meses** (200 productos B2B, ene 2026). Referencia, no meta.
- **Dropbox, referidos de doble lado** — https://referralrock.com/blog/dropbox-referral-program/
  - Ambos lados recibían espacio extra. **35 %** de las altas diarias vinieron de referidos en los primeros 15 meses; de ~100 mil a ~4 millones de usuarios; aumento permanente de **60 %** en altas atribuido al programa.

---

## 3. Qué es automático y qué espera por ti

| Automático hoy (sin tocar nada) | Espera por ti |
|---|---|
| Generar comparaciones que pasan la puerta → bandeja de revisión | Aprobar o rechazar cada comparación |
| Reporte semanal North Star en `reports/growth/` | Abrir el reporte y decidir |
| — | Encender lifecycle (`lifecycle.enabled`) |
| — | Encender referidos (`referral.enabled`) y definir recompensas |
| — | Definir términos de afiliados de Last-Mile y Yayika; `cookie_days`, `payout` y `apply_url` de TuIAlista |
| — | Crear perfiles en directorios / Product Hunt / tiendas y pegar las URLs de reseñas |
| — | Enviar de verdad los borradores (hoy no hay ningún envío automático) |

---

## 4. Tus pasos para encender cada pieza

Nada de esto abre cuentas ni compra nada; lo haces tú cuando quieras.

### 4.1 Base (una sola vez)
1. En Supabase (el mismo proyecto de la prospección), corre `sql/growth.sql`. Sin Supabase, lifecycle se niega a correr: en Render y GitHub Actions el disco se borra y se repetirían correos.
2. En el servidor: `SUPABASE_URL` y `SUPABASE_SERVICE_ROLE_KEY` (ya los usa la prospección).
3. En cada producto, cuando alguien se registra: `consent.request_optin(...)`; cuando hace clic en el enlace: `consent.confirm(token)`; en el enlace de baja: `consent.withdraw(email)`.
4. Tu producto manda eventos: `python scripts/growth.py event <proyecto> --name trial_started --user u1 --email a@x.com --lang es --country MX` (o llama a `engine.growth.events.record`). Para referidos, incluye `--prop ref=CODIGO` en el alta y el pago.

### 4.2 Ciclo de vida
1. Llena en `config/growth.yaml → links` las URLs que dicen "EDGAR decide" (baja, confirmación, portal, guías).
2. Revisa qué saldría sin escribir nada: `python scripts/growth.py lifecycle plan tuialista`.
3. Pon `lifecycle.enabled: true` en ese proyecto. La corrida diaria encola borradores; revisa `reports/email_queue/queue.jsonl`.
4. Cuando tengas reseñas en G2/Capterra, pega las URLs en `review_links`.
5. Marca el experimento del empujón como corriendo: `python scripts/growth.py exp update --id tuialista-empujon-d3 --status corriendo --start 2027-02-16`.

### 4.3 Referidos
1. Define en `referral.reward` qué gana cada lado y en `referral.reward_text.<idioma>` cómo se dice (p. ej. "los dos reciben 1 mes gratis de un agente").
2. Pon `referral.enabled: true`.
3. Muestra a cada cliente su enlace (`python scripts/growth.py referral code tuialista --user u1`) y su texto (`... referral share ...`).
4. Cada semana: `python scripts/growth.py referral rewards tuialista` → aplica tú la recompensa (p. ej. cupón en Stripe) → `python scripts/growth.py referral apply tuialista --key <key>` → el aviso queda en la cola.

### 4.4 Socios
1. Completa `affiliate:` en `growth.yaml` (comisión, recurrente, vigencia, pago, URL de solicitud) y regenera kits: `python scripts/growth.py docs`.
2. Para B2B en México: exporta prospectos a CSV (columnas `email, company, website, country, category, provider`) y `python scripts/growth.py partners queue tuialista --segment despachos_mx --csv archivo.csv`. Revisa `reports/growth/partners_queue/`. Para enviar de verdad haría falta una campaña de socios en Instantly con el mismo blindaje de `PROSPECCION.md` (hoy no existe).
3. España y Yayika: solo los canales con opt-in de la tabla 1.3.

### 4.5 Comparaciones
1. Para TuIAlista: verifica AnythingLLM y pon `as_of` en `comparisons.py`.
2. Aprueba en la bandeja: `python scripts/review.py list lastmile` y `approve`.
3. Cada 6 meses revisa precios de competidores y actualiza `as_of` (si no, se bloquean solas).

### 4.6 Lanzamiento
Sigue `estrategia/lanzamiento/<proyecto>/checklist.md`. Fechas: Last-Mile piloto 14 ene 2027, México 9 feb, mundo 9 mar; Yayika web 1 feb (MX, US, CA, CH, AU) y 1 mar (UE, GB, CO, CL, PE), tiendas ~15 mar; TuIAlista: pon `launch.date` y regenera (`python scripts/growth.py docs`).

> Ojo: si el repo de OrdinalMK sirve `docs/` con GitHub Pages, `estrategia/lanzamiento/` y `estrategia/socios/` quedarían visibles en la web. Los kits marcados BORRADOR no deberían estar públicos; si Pages está encendido, muévelos o exclúyelos antes de subir la rama.

---

## 5. Pruebas

```
python scripts/test_growth.py      # crecimiento (offline, nada sale)
python scripts/test_seo.py
python scripts/test_prospecting.py
```
