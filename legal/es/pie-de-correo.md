# Pie de correo legal — prospección B2B (español)

**Versión:** 3.0 · **Última actualización:** 25 de diciembre de 2026 · **Vigente:** a partir de su publicación

Va al final de cada correo de la campaña en Instantly, igual para todos los contactos, para que nunca falte. OrdinalMK solo llena el asunto y el párrafo de apertura (que ya dice de dónde salió el dato).

**Variables:**
- `{{origen_dato}}`: variable que OrdinalMK manda a Instantly (por ejemplo, "su sitio web" o "el directorio DENUE del INEGI").
- `{ENLACE_DE_BAJA}`: el enlace de baja de un clic que inserta Instantly. La campaña debe tener activado además el encabezado List-Unsubscribe de un clic y "detener al responder".

## Versión México

```
--
Edgar Apolonio Aguilera · TuIAlista
Calle Malitzin, Mz. 10, Lt. 23, Col. Tepeaca, C.P. 01550, Álvaro Obregón, Ciudad de México, México [[CONFIRMAR: por defecto el domicilio fiscal ya publicado; alternativa: apartado postal u oficina virtual registrada a su nombre]]
privacidad@tuialista.com

Este es un mensaje comercial. Le escribimos porque su correo de negocio aparece en {{origen_dato}} y nuestro software se relaciona con su actividad.
¿No quiere recibir más correos? Haga clic aquí: {ENLACE_DE_BAJA} o responda "BAJA". No le volveremos a escribir.
Aviso de privacidad para contactos comerciales: [[POR COMPLETAR: URL del aviso para prospectos]]
PROFECO: www.gob.mx/profeco · 55 5568 8722 / 800 468 8722 [[CONFIRMAR: teléfono de PROFECO vigente al publicar]]
```

## Versión para otros países de habla hispana (solo si se habilitan en la política por país)

```
--
Edgar Apolonio Aguilera · TuIAlista
Calle Malitzin, Mz. 10, Lt. 23, Col. Tepeaca, C.P. 01550, Álvaro Obregón, Ciudad de México, México [[CONFIRMAR: por defecto el domicilio fiscal ya publicado; alternativa: apartado postal u oficina virtual registrada a su nombre]]
privacidad@tuialista.com

Este es un mensaje comercial. Le escribimos porque su correo de negocio aparece en {{origen_dato}} y nuestro software se relaciona con su actividad.
¿No quiere recibir más correos? Haga clic aquí: {ENLACE_DE_BAJA} o responda "BAJA". No le volveremos a escribir.
Aviso de privacidad para contactos comerciales: [[POR COMPLETAR: URL del aviso para prospectos]]
```

## Por qué lleva cada línea

| Línea | Lo pide |
|---|---|
| Nombre del remitente y marca | LFPC art. 17 (datos del proveedor); identidad del remitente en todas las leyes de correo comercial |
| Domicilio postal | LFPC art. 17; CAN-SPAM (dirección postal válida) |
| Correo de contacto | LFPC art. 17 (teléfono o correo); medio para ejercer derechos |
| "Este es un mensaje comercial" | CAN-SPAM (identificar como publicidad); transparencia |
| Por qué lo recibe y de dónde salió el dato | RGPD art. 14 (fuente); CNIL B2B; CASL (relación con su actividad) |
| Baja de un clic y por respuesta | LFPC arts. 17-18 (no ser molestado); CAN-SPAM; CASL; requisitos de Gmail (RFC 8058) y de Instantly |
| Enlace al aviso | LFPDPPP (aviso de privacidad); RGPD art. 14; LGPD |
| PROFECO | LFPC art. 17 (datos de PROFECO en la publicidad) |
