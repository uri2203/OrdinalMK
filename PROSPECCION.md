# Prospección B2B blindada (OrdinalMK)

La prospección busca negocios, saca su correo de negocio, los filtra por ley y
por bajas, y mete a los que pasan en una campaña de **Instantly**, que es quien
envía. Está hecha para correr sola, pero el envío queda **apagado** hasta que
el chequeo previo salga limpio:

```bash
python scripts/prospect.py preflight tuialista
```

## Por qué así

| Riesgo | Cómo se blinda |
| --- | --- |
| Que cierren la cuenta de envío | No se usa Resend ni Google Workspace para correo frío: sus políticas lo prohíben. Se usa Instantly, hecho para outbound B2B, con **buzones en un dominio aparte**. Si algo sale mal, se quema ese dominio, no `tuialista.com` ni el correo de tus clientes. |
| Rebotes | Cada correo se verifica (ZeroBounce o MillionVerifier) antes de entrar. Solo `valid` pasa. Los inválidos van a la lista de bajas. |
| Escribirle a quien pidió baja | Lista de bajas **permanente en Supabase** (no en archivos que Render borra). Se revisa al guardar y al enviar. El paso diario trae las bajas y rebotes de Instantly. |
| Baja de un clic | La pone Instantly en cada correo (enlace + encabezado List-Unsubscribe) y además detiene la secuencia cuando alguien responde. |
| Dominio nuevo que cae a spam | Calentamiento: 3 semanas solo warmup, luego 5 → 10 → 20 → 30 por buzón al día. |
| Que una mala lista siga quemando | Freno automático: si los rebotes pasan de 3% o las bajas de 2%, se pausa el proyecto hasta que lo revises. |
| Ley por país | Tabla en `engine/prospecting/compliance.py`. País no listado = no se contacta. |
| Prueba de origen | Cada contacto guarda de qué página o fuente salió, cuándo y el texto alrededor del correo (con huella). Si la página dice "no aceptamos publicidad", no se le escribe. |
| Textos engañosos | El texto sale de la oferta configurada; se bloquean promesas como "tus datos nunca salen" o "100%". |

## Países

| País | Estado | Qué exige el código |
| --- | --- | --- |
| México | Sí, con condiciones | Correo de negocio del dominio del negocio, buzón de puesto (contacto@, info@) o empresa confirmada, aviso de privacidad, domicilio postal, baja |
| Estados Unidos | Sí | Domicilio postal, baja, encabezados veraces (CAN-SPAM) |
| Canadá | Sí, con condiciones | Prueba de que el correo estaba publicado sin "no publicidad" y mensaje relevante a su giro (CASL) |
| Francia | Sí, con condiciones | Relación con su actividad, decir de dónde salió el dato, baja (CNIL) |
| Brasil | Sí, con condiciones | Evaluación de interés legítimo publicada (`sender.lia_url`), transparencia, baja (LGPD) |
| Alemania, Austria, España, Italia, Portugal, Reino Unido y cualquier otro | **No** | Esos llegan por SEO, anuncios, directorios y alta voluntaria |

Para agregar un país hay que revisar su ley y editar `COUNTRY_RULES`; es a propósito.

## Fuentes de datos

- **México: DENUE del INEGI** (`source_denue.py`). Oficial, trae correo y web que el negocio reportó. Token gratis registrándose en el INEGI.
- **Fuera de México: CSV de un proveedor con licencia para outbound** (por ejemplo la búsqueda de leads de Instantly o Apollo): `python scripts/prospect.py import tuialista archivo.csv Instantly`. Columnas: email, company, website, country, category, provider.
- **Google Places** solo sirve para hallar la web del negocio; no se guarda su teléfono ni dirección.

## Cuentas que te tocan (en este orden)

1. **Dominio de envío aparte** (no subdominio de tuialista.com), con al menos un mes de antigüedad antes de contactar a nadie.
2. **2 o 3 buzones** en ese dominio (Google Workspace o Microsoft 365) con SPF, DKIM y DMARC, conectados a Instantly. Hay un riesgo que no se elimina: Google Workspace prohíbe correo comercial masivo no solicitado. Volumen bajo y personalizado lo hace tolerable, pero si Google cierra un buzón, se pierde solo ese buzón del dominio aparte.
3. **Instantly**: crear una campaña por país (MX primero) con la plantilla de abajo, warmup activado, enlace de baja y "detener al responder". Copiar su id a `INSTANTLY_CAMPAIGN_MX`.
4. **Supabase**: correr `sql/outreach.sql` y poner `SUPABASE_URL` y `SUPABASE_SERVICE_ROLE_KEY` en Render y en los secretos de GitHub.
5. **Verificador**: `ZEROBOUNCE_API_KEY` o `MILLIONVERIFIER_API_KEY`.
6. **INEGI**: `INEGI_DENUE_TOKEN`.
7. En `config/projects.yaml`: `sending.domain`, `sending.domain_ready_since`, `sending.mailboxes`, `sender.address` (domicilio completo) y, cuando `preflight` salga limpio, `send_enabled: true`.

## Plantilla de campaña en Instantly (MX)

```
Asunto: {{asunto}}

{{personalization}}

Edgar
TuIAlista · {domicilio postal completo}
Aviso de privacidad: https://tuialista.com/legal/privacidad/
Si no quiere recibir más correos, responda "baja" o use este enlace: {enlace de baja de Instantly}
```

OrdinalMK llena `asunto` y `personalization` (dice de dónde salió el dato). El
resto es fijo en la campaña para que nunca falte identidad, domicilio, aviso y baja.

## Comandos

```bash
python scripts/prospect.py preflight tuialista   # qué falta para enviar
python scripts/prospect.py discover tuialista    # DENUE -> filtra -> guarda
python scripts/prospect.py approve tuialista all
python scripts/prospect.py plan tuialista        # a quién sí y por qué a quién no (no envía)
python scripts/prospect.py send tuialista        # mete a Instantly
python scripts/prospect.py health tuialista      # trae bajas/rebotes y frena si hace falta
python scripts/test_prospecting.py               # pruebas offline
```

Secuencias de varios toques, respuestas, puntajes y embudo: ver [estrategia/VENTAS.md](estrategia/VENTAS.md).

Esto es información general basada en las fuentes citadas en el código, no una opinión legal.
