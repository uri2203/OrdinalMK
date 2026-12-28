"""
OrdinalMK — Ventas: el módulo que vende por Edgar sin que él prospecte ni llame.

  sequences.py  secuencias de 4–5 toques por proyecto × país × idioma (solo arma
                el payload para Instantly; no envía)
  replies.py    clasifica respuestas, aplica bajas al instante y deja BORRADORES
                de respuesta para que Edgar los apruebe (no envía)
  scoring.py    puntaje de prospectos y de usuarios en prueba (PQL) con razones
  pipeline.py   etapas tipo CRM y reporte semanal del embudo

Nada de este paquete envía correos. Todo lo que sale a un tercero sigue detrás
de prospecting.send_enabled + preflight + compliance + suppression + guard +
warmup (engine/prospecting/). Los proyectos B2C (Yayika) se rechazan en cada
punto de entrada de outbound. Ver estrategia/VENTAS.md.
"""
