# Política de prospección por país — correo comercial B2B

**Versión:** 3.0 · **Última actualización:** 25 de diciembre de 2026 · **Vigente:** a partir de su publicación

Esta política dice a qué países se puede escribir en frío (sin consentimiento previo), con qué condiciones y dónde no. El código de envío (`engine/prospecting/compliance.py`, tabla `COUNTRY_RULES`) debe aplicarla. **Regla de fondo: un país que no esté en la tabla como permitido no se contacta.** Es información para operar, no asesoría legal; revisión de abogado pendiente.

## 1. Reglas para todos los países permitidos

1. Solo correos de negocio del dominio del negocio; nunca correos personales (gmail, hotmail, etc.).
2. Mensaje relacionado con la actividad profesional del destinatario.
3. Remitente veraz, asunto no engañoso, identificar que es comercial.
4. Pie legal completo (ver `pie-de-correo`): identidad, domicilio postal, por qué lo recibe, baja de un clic y por respuesta, enlace al aviso.
5. Encabezados `List-Unsubscribe` y `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058).
6. Baja efectiva de inmediato y en la lista de supresión en máximo 48 horas (cumple Gmail 48 h, Australia 5 días hábiles, EE. UU. y Canadá 10 días hábiles). Enlace activo al menos 60 días.
7. Lista de supresión permanente, común a todas las marcas, consultada al guardar y al enviar.
8. No escribir si la página dice que no quiere publicidad.
9. Prueba de origen guardada (fuente, fecha, texto, huella).
10. Máximo [[CONFIRMAR: 3 correos por secuencia; alternativa: 2]] mensajes por contacto; se detiene al responder.
11. Sin seguimiento de aperturas por píxel ni de clics en enlaces [[CONFIRMAR: por defecto desactivado en todas las campañas; alternativa: activarlo solo en EE. UU.]].
12. Borrado automático del contacto sin respuesta a los [[CONFIRMAR: 12 meses desde que obtuvimos el dato; alternativa: 6 meses]].

## 2. Tabla por país

Estados: **Permitido** · **Con condiciones** · **No permitido** (no se envía correo frío; esos negocios llegan por buscadores, anuncios, directorios o alta voluntaria).

| País | Estado (código hoy) | Condiciones que el código debe aplicar | Base |
|---|---|---|---|
| **México** | Con condiciones | Buzón general (contacto@, info@) o empresa confirmada; aviso de privacidad enlazado; oposición en cada correo; domicilio postal; datos de PROFECO en el pie; decir de dónde salió el dato; si el destinatario es persona física, depurar contra el REPEP de PROFECO antes de enviar. | LFPDPPP 2025; LFPC arts. 16, 17, 18, 18 Bis, 76 Bis VI |
| **Estados Unidos** | Permitido | Encabezados veraces; asunto no engañoso; identificar como anuncio; dirección postal válida; baja en ≤10 días hábiles (aplicamos inmediata); enlace activo ≥30 días; no vender ni pasar la lista de bajas. | CAN-SPAM (FTC); multa hasta USD 53,088 por correo |
| **Canadá** | Con condiciones | Solo direcciones publicadas por el propio negocio, sin aviso de "no publicidad", con mensaje relacionado con la función del destinatario; guardar prueba fechada (URL + texto); prohibido usar direcciones compradas o adivinadas por patrón; identificación y baja; enlace ≥60 días; baja ≤10 días hábiles. **Quebec:** enviar en francés. | CASL (CRTC); Carta de la lengua francesa |
| **Francia** | Con condiciones | Mensaje relacionado con la profesión; aviso art. 14 RGPD en el primer correo (fuente del dato); baja en un clic; lista de oposición; contactar dentro del mes siguiente a obtener el dato o borrarlo; representante en la UE designado antes de prospectar con regularidad. Los buzones genéricos (info@, contact@) de personas morales tienen menos requisitos según la CNIL, pero se aplican igual las reglas. | CNIL; RGPD arts. 14, 21, 27 |
| **Brasil** | Con condiciones | Evaluación de interés legítimo publicada (`sender.lia_url`); transparencia (aviso); canal fácil de oposición y eliminación; sin datos sensibles. | LGPD art. 7; Guía ANPD de legítimo interés (feb-2024) |
| **Alemania** | No permitido | Prohibido sin consentimiento previo expreso, también entre empresas. | UWG §7(2) Nr. 2 |
| **Austria** | No permitido | Prohibido sin consentimiento previo, también a empresas. | TKG 2021 §174 |
| **España** | No permitido | Prohibido sin solicitud o autorización expresa previa; la ley no distingue empresas. | LSSI art. 21 (fuente secundaria; BOE no verificado) |
| **Italia** | No permitido | Consentimiento previo, incluso a personas jurídicas; que la dirección sea pública no autoriza. | Codice privacy art. 130; Garante (no verificado) |
| **Países Bajos** | No permitido | Consentimiento previo a consumidores y empresas. | Telecommunicatiewet art. 11.7 |
| **Suiza** | No permitido | Publicidad masiva por correo requiere consentimiento previo; no distingue B2B. | UWG suiza art. 3 |
| **Bélgica** | No permitido | Solo sería viable a direcciones genéricas de personas jurídicas (info@); no a nominativas. Se mantiene bloqueado [[CONFIRMAR: mantener Bélgica bloqueada; alternativa: abrir solo a buzones genéricos de empresas]]. | CDE art. XII.13; RD 4-abr-2003 |
| **Portugal** | No permitido | Régimen opt-out para personas colectivas con lista de oposición (no verificado); nominativas = consentimiento. Bloqueado hasta verificar. | Lei 41/2004 (no verificado) |
| **Reino Unido** | No permitido | Sería viable solo a sociedades ("corporate subscribers") y no a autónomos ni algunas sociedades; correos nominativos con interés legítimo. Bloqueado [[CONFIRMAR: mantener Reino Unido bloqueado; alternativa: abrir solo a sociedades con buzón genérico]]. | PECR; UK GDPR (ICO) |
| **Irlanda, Luxemburgo y resto de la UE/EEE** | No permitido | No revisado en detalle; consentimiento previo como regla del art. 13 ePrivacy. | Directiva 2002/58/CE art. 13 |
| **Perú** | No permitido (no está en la tabla) | Si se habilita: **un solo correo** pidiendo permiso; si no hay respuesta afirmativa, no volver a escribir (secuencia de 1 paso); baja gratuita atendida en 10 días. | Reglamento Ley 29733 (DS 016-2024-JUS) art. 26; Código del Consumidor art. 58.1(e) |
| **Colombia** | No permitido (no está en la tabla) | Si se habilita: enviar solo **lunes a viernes 7:00–19:00 y sábados 8:00–15:00, hora de Bogotá; nunca domingos ni festivos**; baja sencilla; a personas naturales, autorización previa. | Ley 2300 de 2023; Ley 1581 de 2012 |
| **Ecuador** | No permitido (no está en la tabla) | Si se habilita: solo días laborables 8:00–20:00 (hora de Ecuador); no insistir tras la baja. | Ley Orgánica de Defensa del Consumidor art. 55 |
| **Argentina, Chile, Uruguay, Rep. Dominicana y resto de LatAm** | No permitido (no está en la tabla) | Si se habilita: retiro o bloqueo inmediato a pedido; revisar ley local antes. | Ley 25.326 art. 27 (AR); Ley 18.331 art. 21 (UY); Ley 172-13 art. 71 (DO) |
| **Australia** | No permitido | Consentimiento expreso o inferido; prohibido usar listas obtenidas con software de recolección. | Spam Act 2003 (ACMA) |
| **Nueva Zelanda** | No permitido | No revisado en detalle; se trata como consentimiento previo. | — |
| **Sudáfrica** | No permitido | Solo una única solicitud de consentimiento (Formulario 4); silencio no es consentimiento. | POPIA s.69 |
| **Japón, Corea, India, Singapur, China, países del Golfo y resto del mundo** | No permitido | Regímenes de consentimiento previo o no revisados. | — |

## 3. Qué hace el código hoy y qué falta

- Hoy `COUNTRY_RULES` permite MX, US, CA, FR y BR; bloquea DE, AT, ES, IT, PT y GB; cualquier otro país queda bloqueado por defecto. La configuración del proyecto solo pide MX. [[CONFIRMAR: países habilitados MX, US, CA, FR y BR; alternativa: solo MX al encender]]
- Pendiente en código (ver arreglos): horario por país en la campaña, secuencia de un solo paso para países tipo Perú, francés para Quebec, depuración REPEP, borrado por plazo y borrado UE a 30 días, registro de respuestas "BAJA" en la supresión. Países Bajos, Bélgica, Suiza, Liechtenstein y el resto hoy solo quedan bloqueados por la regla por defecto; conviene agregarlos explícitamente a la tabla.

## 4. Cómo agregar un país

1. Revisar su ley de correo comercial y de datos.
2. Escribir la fila en esta política (estado, condiciones, base).
3. Agregarlo a `COUNTRY_RULES` con sus condiciones, y su idioma y oferta en `messages.py` y `projects.yaml`.
4. Crear su campaña en Instantly con horario y pie en su idioma.
5. Actualizar el aviso para prospectos (base legal y derechos de ese país).
