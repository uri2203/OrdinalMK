# Ventas automáticas en OrdinalMK

Este módulo hace la parte de ventas por ti: no tienes que prospectar ni hacer
llamadas. Arma las secuencias de correo, lee las respuestas, aplica las bajas
al instante, puntúa prospectos y usuarios en prueba, y te deja **borradores**
listos para que solo los apruebes. **No envía nada.** Todo lo que sale a un
tercero sigue detrás de los candados de la prospección (`engine/prospecting/`):
`send_enabled`, chequeo previo, reglas por país, lista de bajas, freno y
calentamiento. Las cuentas y llaves son las de [PROSPECCION.md](../PROSPECCION.md).

| Proyecto | Qué hace ventas |
| --- | --- |
| TuIAlista (B2B) | Secuencia de 5 toques en es/en/pt/fr para MX, US, CA, BR y FR; respuestas con enlace a la prueba de 7 días; PQL por agente activado o primera receta |
| Last-Mile (B2B) | Secuencia de 5 toques en es/en/pt para MX, US, CA y BR con el programa piloto (desde el 14 de enero de 2027); respuestas con el registro al piloto; PQL por primer envío o primer repartidor |
| Yayika (B2C) | **Nada de outbound, nunca.** Solo puntaje de sus propias usuarias (primer ciclo registrado) y, si ellas aceptaron correos, un borrador de fin de prueba |

## Las cuatro piezas

1. **Secuencias** (`engine/sales/sequences.py`). Por proyecto × país × idioma:
   días 0, 2–3, 6–7, 13–14 y 20–21 (el último, de despedida, es opcional).
   - Paso 1: problema primero, un solo llamado a la acción, sin enlace y con
     menos de 80 palabras contando la línea de dónde salió su correo.
   - Paso 2: corto y en el mismo hilo, como respuesta.
   - Pasos 3–5: algo nuevo cada vez (la herramienta gratis «Quién te debe», cómo
     funciona, el piloto de Last-Mile, una duda común) y una despedida.
   - Cada correo lleva el pie legal del país: firma, empresa y domicilio, de
     dónde salió el dato, aviso de privacidad, «mensaje comercial» en EE. UU.,
     interés legítimo en Brasil y la baja por respuesta en su idioma (BAJA,
     STOP, SAIR).
   - Calendario: el primer correo sale martes o miércoles; los siguientes caen en
     martes/miércoles cuando la ventana lo permite y nunca en fin de semana.
   - Sale un payload listo para crear la campaña en Instantly (`campaign_payload`).
     `create_campaign` existe pero está **apagado**: solo llamaría a la API con
     `send_enabled: true`, `sequence.instantly_create_enabled: true`,
     `INSTANTLY_API_KEY` y el chequeo previo limpio.
   - Países prohibidos (Alemania, España, Austria, Italia, Portugal, Reino Unido
     y cualquiera no revisado) no generan secuencia. Un país sin textos en su
     idioma tampoco: no se inventa qué venderle.

2. **Respuestas** (`engine/sales/replies.py`). Lee lo que exportas de la bandeja
   de Instantly (CSV/JSON) o el formato de su API, quita el texto citado (para
   que nuestro propio «responda BAJA» no cuente) y clasifica por reglas en
   es/en/pt/fr:
   - **Baja** (BAJA, stop, unsubscribe, descadastrar, désinscrire…) → lista de
     bajas permanente en ese momento.
   - **Rebote** → lista de bajas permanente.
   - **Fuera de oficina** → se reprograma para un día hábil después de su
     regreso (o +7 días), en martes o miércoles.
   - **No es la persona** → los correos que mencione quedan como *sugerencia*
     para que tú decidas; nunca se les escribe solos.
   - **No le interesa** → se descarta.
   - **Pregunta / le interesa** → borrador con las respuestas del FAQ del
     proyecto (`engine/sales/faq/`) y el siguiente paso por su cuenta (prueba de
     TuIAlista, registro al piloto de Last-Mile). Si piden llamada, el borrador
     dice que atiendes por correo.
   - **No se entiende** → bandeja de revisión.

3. **Puntajes** (`engine/sales/scoring.py`). Cada puntaje dice qué sumó y qué
   restó, y da un nivel hot/warm/cold.
   - Prospectos: giro del ICP, país permitido, correo verificado, persona o
     buzón de puesto, dominio de negocio, tamaño, y sus respuestas.
   - Usuarios en prueba (PQL): empezó la prueba, se activó, días con actividad,
     uso de la herramienta gratis. Sin activación no pasa de warm.
   - Los PQL calientes que no han pagado generan un borrador de fin de prueba
     (`--drafts`). Nunca llamadas.

4. **Pipeline** (`engine/sales/pipeline.py`). Etapas: prospecto → contactado →
   respondió → interesado → prueba/piloto → activado → pagó (y perdido o
   canceló). Reporte semanal en `reports/sales/<proyecto>/pipeline-AAAA-Wss.json`
   y `.md`, con las tasas de conversión junto a referencias externas marcadas
   como externas.

## La investigación detrás

- **Instantly 2026 Cold Email Benchmark** (datos de la plataforma, 2025):
  respuesta promedio 3.43%, cuartil superior 5.5%+, élite 10.7%+; el 58% de las
  respuestas llega al primer correo y el 42% a los seguimientos; la secuencia
  óptima es de 4 a 7 toques; martes y miércoles son los mejores días y el
  miércoles el más alto; los mejores escriben primeros correos de menos de 80
  palabras; un paso 2 escrito como respuesta gana ~30% a un recordatorio formal;
  rebote por debajo de 2%, verificando antes de enviar.
  https://instantly.ai/cold-email-benchmark-report-2026
- **Gainsight / Product-Led Growth Index 2022**: las pruebas gratis que usan PQL
  convierten 2.8x más que las que no.
  https://www.gainsight.com/resource/benchmark-product-qualified-lead-pql-conversion-rates/
- **Customer.io, SaaS activation playbook**: un solo evento de activación;
  avisos por comportamiento (3 días después del alta si no se activó, salir al
  activarse, 50% de grupo de control); puntuar a quien está en prueba y pasar a
  acción a los PQL; mediana de gratis→pago de 8% en 6 meses para 200 productos
  B2B (enero 2026).
  https://customer.io/learn/product-led-growth/saas-activation-playbook

Esas cifras son de otras empresas. El reporte semanal las pone al lado de las
nuestras solo para saber si vamos bien; no son promesas.

## Qué es automático y qué espera tu aprobación

| Automático (sin enviar nada) | Espera tu aprobación o tus manos |
| --- | --- |
| Armar secuencias y payloads de campaña | Crear la campaña en Instantly (a mano, o con el interruptor de `create_campaign`) |
| Clasificar respuestas | Mandar cualquier borrador de respuesta (lo apruebas y lo respondes desde Instantly) |
| Bajas y rebotes a la lista permanente | Escribirle a un contacto sugerido por «no soy la persona» |
| Reprogramar a quien está fuera de oficina | Volver a meter a la campaña a los reprogramados |
| Puntajes y borradores de fin de prueba | Mandar el correo de fin de prueba |
| Reporte semanal del embudo | Encender el envío (`send_enabled`) |

Aprobar un borrador (`replies approve`) **no lo envía**: solo lo marca. Lo
copias y respondes desde la bandeja de Instantly.

## Para encenderlo (cuando termines tus proyectos)

No hay nada nuevo que comprar: usa las mismas cuentas de
[PROSPECCION.md](../PROSPECCION.md) (dominio de envío aparte, buzones,
Instantly, Supabase, verificador, token del INEGI). Lo único que hay que
confirmar es que tu plan de Instantly incluya acceso a la API v2, que la
prospección ya necesitaba para meter leads.

1. Completa lo de PROSPECCION.md hasta que esto salga limpio:
   `python scripts/prospect.py preflight tuialista` (y `lastmile`).
2. Llena lo que hoy falta en `config/projects.yaml` → `prospecting.sender`:
   - TuIAlista: `address` (calle y número, colonia, CP, ciudad, país).
   - Last-Mile: `address` y `privacy_url` (aviso de privacidad publicado).
   - Brasil, en ambos: `lia_url` (evaluación de interés legítimo publicada).
3. Revisa lo que cada secuencia marca en `verify_before_send`:
   - TuIAlista, paso 1 en español: el cruce de facturas PPD con complementos es
     del agente de Facturas (PR #31); que ya esté en el instalador publicado.
   - TuIAlista fuera de México: que la herramienta «Quién te debe» sirva con
     facturas de ese país.
   - Last-Mile: la fecha del piloto (14 de enero de 2027) y que el registro esté
     en el enlace del piloto; fuera de México, que el piloto acepte ese país.
4. Genera las secuencias y revísalas:
   `python scripts/sales.py sequences tuialista MX --write`
   Quedan en `reports/sales/tuialista/sequences/MX-es.json` con el payload.
5. Crea en Instantly una campaña por país con esos pasos (o, más adelante, pon
   `prospecting.sequence.instantly_create_enabled: true` y `create_campaign` lo
   hace). En la campaña: «detener al responder», enlace de baja activado,
   sin seguimiento de aperturas ni clics. Antes de usar `create_campaign`,
   confirma en la documentación de la API v2 de Instantly que `delay` de cada
   paso son los días antes del siguiente y que la zona horaria es válida.
   Copia el id a `INSTANTLY_CAMPAIGN_MX` (como ya dice PROSPECCION.md).
6. Pon `prospecting.sequence.use_for_leads: true` para que los leads que entran
   a Instantly lleven el primer toque de la secuencia (y los nuevos entren solo
   martes y miércoles). Sin eso, se sigue usando `prospecting.offer` como hoy.
7. Cuando el chequeo previo salga limpio: `send_enabled: true`.
8. Cada día o cada semana: exporta las respuestas de la bandeja de Instantly e
   impórtalas, revisa los borradores y mira el reporte:

```bash
python scripts/sales.py replies import respuestas.csv tuialista
python scripts/sales.py replies drafts tuialista pending_approval
python scripts/sales.py replies approve tuialista reply-<id>
python scripts/sales.py score tuialista eventos.jsonl --drafts
python scripts/sales.py pipeline tuialista
python scripts/test_sales.py        # pruebas offline
```

El CSV de respuestas necesita las columnas `email, subject, body` (y `project`
si mezclas proyectos, o pásalo como último argumento).

## Eventos que deben mandar los productos (para los PQL)

El endpoint todavía no existe. Mientras, los eventos se leen de
`reports/conversions/<proyecto>.jsonl` (los mismos de `conversions.py`) o de un
JSON/JSONL que pases a `score`. Una línea por evento:

```json
{"project": "tuialista", "user_id": "u_123", "email": "contacto@empresa.mx",
 "event": "trial_started", "ts": "2027-01-12T15:04:05Z",
 "props": {"trial_ends_at": "2027-01-19", "language": "es", "email_opt_in": true}}
```

| Proyecto | Eventos |
| --- | --- |
| Todos | `trial_started` (o `pilot_started`), `session`, `paid`, `canceled` |
| TuIAlista | activación: `first_recipe_run` o `agent_activated`; `free_tool_used` |
| Last-Mile | activación: `first_shipment_created` o `first_driver_added` |
| Yayika | activación: `first_cycle_logged`; `email_opt_in: true` para que haya borrador |

## Configuración opcional

Nada es obligatorio; sin esto se usan los playbooks de `engine/sales/playbooks.py`.

```yaml
prospecting:
  sequence:
    use_for_leads: false             # primer toque de la secuencia en los leads
    include_breakup: true            # 5.º paso de despedida
    markets: {MX: es}                # limitar países
    facts: {pilot_start: "2027-01-14"}
    steps: {es: [...]}               # reemplazar los textos de un idioma
    window: {from: "09:00", to: "13:00"}
    instantly_create_enabled: false
sales:
  scoring:
    prospect: {hot: 70, warm: 40}
    pql: {hot: 60, warm: 30}
```

Esto es información general basada en las fuentes citadas, no una opinión legal.
