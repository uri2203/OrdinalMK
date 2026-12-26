# Evaluación de interés legítimo (LIA) — Prospección comercial B2B por correo

**Versión:** 3.0 · **Fecha:** 25 de diciembre de 2026 · **Vigente:** a partir de su publicación · **Próxima revisión:** 25 de diciembre de 2027, o antes si cambia el tratamiento

**Responsable:** Edgar Apolonio Aguilera, persona física con actividad empresarial, RFC AOAE781008V98, Calle Malitzin, Manzana 10, Lote 23, Colonia Tepeaca, C.P. 01550, Alcaldía Álvaro Obregón, Ciudad de México, México. Contacto: privacidad@tuialista.com.

**Para qué sirve este documento.** Documenta la prueba de tres pasos (finalidad, necesidad, equilibrio) que exige usar el interés legítimo como base para escribir a negocios que no nos dieron su correo. Sigue el contenido mínimo que piden la ICO (Reino Unido) y la Guía de legítimo interés de la ANPD (Brasil, v1.0, feb-2024). Se publica para Brasil (LGPD) y la Unión Europea (RGPD) y sirve de apoyo en México.

---

## 1. Descripción del tratamiento

| Aspecto | Detalle |
|---|---|
| Actividad | Encontrar negocios cuyo giro encaja con un producto de software propio (hoy TuIAlista, para despachos contables y asesores fiscales), verificar su correo de negocio y enviarles una propuesta breve. |
| Datos | Nombre comercial y razón social; correo de negocio; sitio web; giro; país; prueba de origen (fuente, fecha, texto alrededor del correo y su huella); estado (contactado, respondió, baja, rebote). |
| No se tratan | Datos sensibles, datos de consumidores, teléfono, domicilio, perfiles de comportamiento, compra o venta de listas de personas. |
| Fuentes | Sitio web del propio negocio (respetando robots.txt); DENUE del INEGI (México); base de un proveedor con licencia para prospección (fuera de México); Google Places solo para encontrar la web. |
| Destinatarios | Instantly (envío y bajas), Supabase (almacenamiento), verificador de correo, proveedor de buzones, Render y GitHub (alojamiento). |
| Países donde se usa esta base | Francia (UE) y Brasil. En México la base principal es el consentimiento tácito con aviso y oposición; en EE. UU. y Canadá aplican CAN-SPAM y CASL. |
| Países excluidos | Donde la ley de comunicaciones exige consentimiento previo también entre empresas (Alemania, Austria, España, Italia, Países Bajos, Suiza, entre otros) o no se revisó. Ver política por país. |

## 2. Prueba de finalidad: ¿hay un interés legítimo?

- **Interés:** dar a conocer a empresas un software que les sirve en su trabajo y conseguir clientes. La promoción comercial es un interés reconocido; además, beneficia al destinatario (herramienta útil para su actividad).
- **Es concreto y presente:** cada campaña tiene una oferta definida por idioma y un giro objetivo; si un idioma no tiene oferta, ese país no se contacta.
- **Es lícito:** solo se ejecuta en países cuya ley de comunicaciones electrónicas permite el correo B2B sin consentimiento previo, con las condiciones de la política por país.

**Resultado:** superada.

## 3. Prueba de necesidad: ¿es necesario y proporcionado?

- **Alternativas menos intrusivas** que ya se usan: posicionamiento en buscadores, páginas por caso de uso, directorios, herramientas gratuitas con alta voluntaria. No alcanzan a todos los negocios a los que el producto les sirve, por eso se complementan con un contacto directo limitado.
- **Minimización:** solo datos de contacto de negocio. Se prefiere el buzón general (contacto@, info@); en México el código exige buzón general o empresa confirmada. Se descartan correos personales (gmail, hotmail y similares) y correos que no sean del dominio del negocio.
- **Volumen limitado:** tope diario por buzón con calentamiento progresivo; máximo de [[CONFIRMAR: 3 correos por secuencia; alternativa: 2]] mensajes por contacto si no responde.
- **Conservación limitada:** sin respuesta, borrado a los [[CONFIRMAR: 12 meses desde que obtuvimos el dato; alternativa: 6 meses]]; en la UE, borrado si no se contacta dentro de un mes.

**Resultado:** superada.

## 4. Prueba de equilibrio

### 4.1 Expectativas razonables
- El negocio publicó el correo para ser contactado, o lo reportó a un directorio oficial.
- El mensaje trata de su actividad profesional (requisito de la CNIL en Francia).
- El primer correo dice de dónde salió el dato.
- El dato público es solo un factor de expectativa (ANPD); por eso se suman las salvaguardas siguientes.

### 4.2 Impacto en la persona
- Bajo: un correo de negocio, pocos mensajes, sin consecuencias si no responde.
- Riesgo principal: direcciones nominativas (nombre@empresa) y profesionales independientes, cuyos datos son de una persona física. Mitigación: preferencia por buzones generales; exclusión de correos personales; oposición en un clic.
- Sin datos sensibles, sin decisiones automatizadas con efectos, sin perfiles, sin venta de datos.

### 4.3 Salvaguardas
1. Aviso de privacidad para prospectos enlazado en cada correo (incluye lo que pide el art. 14 RGPD: fuente, finalidad, base, destinatarios, plazos y derechos).
2. Baja en un clic (enlace y encabezado List-Unsubscribe) y por respuesta "BAJA"; sin iniciar sesión.
3. Lista de supresión permanente, común a todas las marcas, revisada al guardar y al enviar.
4. No se escribe si la página dice que no quiere publicidad.
5. Prueba de origen de cada correo (URL o fuente, fecha, texto y huella).
6. Verificación del correo antes de escribir; freno automático si los rebotes superan 3 % o las bajas 2 %.
7. Revisión humana: nada se envía sin aprobación y el envío está apagado hasta que el chequeo previo salga limpio.
8. Reglas por país en el código; país no revisado = no se contacta.
9. Acceso restringido a los datos (base con acceso solo de servidor; panel con contraseña).

### 4.4 Conclusión del equilibrio
Con estas salvaguardas, los intereses y derechos del destinatario no prevalecen sobre el interés legítimo en Francia y Brasil. El derecho de oposición al marketing directo es absoluto y se respeta sin pedir motivos.

**Resultado:** superada, sujeta a que las salvaguardas funcionen en la práctica (ver condiciones).

## 5. Condiciones para que esta evaluación siga siendo válida

- Las salvaguardas 1 a 9 deben estar activas antes de encender el envío. En particular: borrado automático por plazo, borrado en la UE si no se contacta en un mes, baja de un clic con List-Unsubscribe y registro de respuestas "BAJA" en la lista de supresión.
- Representante en la UE designado antes de prospectar en Francia con regularidad: [[POR COMPLETAR: representante en la UE (art. 27 RGPD), nombre y dirección; obligatorio antes de prospectar en Francia con regularidad]].
- Si cambian las fuentes, los datos, el volumen o los países, se repite la evaluación.
- Si la tasa de bajas o quejas sube, se revisa el mensaje y el segmento antes de seguir.

## 6. Decisión

Se adopta el interés legítimo como base para la prospección B2B por correo en Francia y Brasil, con las salvaguardas descritas. Aprobado por: Edgar Apolonio Aguilera · Fecha: [[POR COMPLETAR: fecha de aprobación de la LIA por Edgar]].
