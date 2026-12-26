# Textos legales de OrdinalMK (prospección B2B por correo)

**Estado: borrador; pendiente de revisión por abogado; OrdinalMK sigue apagado** (`prospecting.send_enabled: false`).

Versión 3.0 · 25 de diciembre de 2026 · vigentes a partir de su publicación. El español es la versión rectora, salvo donde la ley local exija que prevalezca el idioma de la persona (por ejemplo, francés en Quebec).

Los marcadores `[[POR COMPLETAR: …]]` y `[[CONFIRMAR: …]]` son decisiones o datos que faltan; ninguno de estos textos se publica con marcadores.

## Archivos por idioma

| Archivo | Qué es | es | en | pt | fr | de | it |
|---|---|---|---|---|---|---|---|
| `aviso-prospectos.md` | Aviso de privacidad para contactos comerciales: datos, fuentes, base legal, proveedores, plazos, baja y derechos por país | [es](es/aviso-prospectos.md) | [en](en/aviso-prospectos.md) | [pt](pt/aviso-prospectos.md) | [fr](fr/aviso-prospectos.md) | [de](de/aviso-prospectos.md) | [it](it/aviso-prospectos.md) |
| `politica-paises.md` | Política de prospección por país: a quién se puede escribir en frío, con qué condiciones y dónde no (la aplica `engine/prospecting/compliance.py`) | [es](es/politica-paises.md) | [en](en/politica-paises.md) | [pt](pt/politica-paises.md) | [fr](fr/politica-paises.md) | [de](de/politica-paises.md) | [it](it/politica-paises.md) |
| `pie-de-correo.md` | Pie legal que va en la plantilla de cada campaña de Instantly, con su justificación por línea | [es](es/pie-de-correo.md) | [en](en/pie-de-correo.md) | [pt](pt/pie-de-correo.md) (Brasil) | [fr](fr/pie-de-correo.md) (Francia y Quebec) | [de](de/pie-de-correo.md) (no se usa hoy) | [it](it/pie-de-correo.md) (no se usa hoy) |
| `evaluacion-interes-legitimo.md` | Evaluación de interés legítimo (LIA) para Brasil (LGPD) y la UE (RGPD) | [es](es/evaluacion-interes-legitimo.md) | [en](en/evaluacion-interes-legitimo.md) | — | — | — | — |

La LIA solo existe en español e inglés: es un documento de cumplimiento, no un aviso al público; para Brasil puede traducirse cuando se publique `sender.lia_url`.

## Dónde se usan

- El pie de correo vive en la plantilla de cada campaña de Instantly (no en el código). `engine/prospecting/messages.py` solo escribe el asunto y el párrafo de apertura.
- `config/projects.yaml` → `prospecting.sender.privacy_url` debe apuntar a la URL pública del aviso para prospectos (hoy apunta al aviso del producto TuIAlista) y `sender.lia_url` a la LIA publicada.
- Lo que el código debe cambiar para que estos textos sean verdad está en la carpeta de trabajo del blindaje legal (`arreglos-de-codigo.md`).

Esto es información para operar, no asesoría legal.
