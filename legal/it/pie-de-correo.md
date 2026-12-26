# Piè di pagina legale delle e-mail — prospezione B2B (italiano)

**Versione:** 3.0 · **Ultimo aggiornamento:** 25 dicembre 2026 · **In vigore:** dalla pubblicazione

**Oggi non in uso.** Italia, San Marino e Svizzera sono bloccate per le e-mail a freddo (vedi politica per paese). Questo modello serve solo se si abilita un paese con destinatari di lingua italiana. Non usarlo mai per IT, SM o CH.

Va alla fine di ogni e-mail della campagna in Instantly, uguale per tutti i contatti, perché non manchi mai. OrdinalMK compila solo l'oggetto e il paragrafo di apertura (che dice già da dove proviene il dato).

**Variabili:**
- `{{origen_dato}}`: variabile che OrdinalMK invia a Instantly (per esempio "il tuo sito web" o "un elenco pubblico"). Oggi `messages.py` non ha testi in italiano.
- `{ENLACE_DE_BAJA}`: il link di disiscrizione con un clic inserito da Instantly. La campagna deve avere attivi anche l'intestazione List-Unsubscribe con un clic e "fermati alla risposta".

## Modello

```
--
Edgar Apolonio Aguilera · TuIAlista
Calle Malitzin, Mz. 10, Lt. 23, Col. Tepeaca, C.P. 01550, Álvaro Obregón, Città del Messico, Messico [[CONFIRMAR: por defecto el domicilio fiscal ya publicado; alternativa: apartado postal u oficina virtual registrada a su nombre]]
privacidad@tuialista.com

Questo è un messaggio commerciale. Ti scriviamo perché il tuo indirizzo e-mail aziendale compare su {{origen_dato}} e il nostro software riguarda la tua attività.
Non vuoi ricevere altre e-mail? Clicca qui: {ENLACE_DE_BAJA} o rispondi "CANCELLAMI". Non ti scriveremo più.
Informativa privacy per i contatti commerciali: [[POR COMPLETAR: URL del aviso para prospectos]]
```

## Perché c'è ogni riga

| Riga | Motivo |
|---|---|
| Nome del mittente e marchio | Identità del mittente in tutte le leggi sulle e-mail commerciali |
| Indirizzo postale | Identificazione del titolare; CAN-SPAM per invii verso gli USA |
| E-mail di contatto | Canale per esercitare i diritti (GDPR) |
| "Questo è un messaggio commerciale" | Trasparenza sulla natura del messaggio |
| Perché la ricevi e da dove proviene il dato | GDPR art. 14 (fonte) |
| Disiscrizione con un clic e per risposta | GDPR art. 21 (opposizione); requisiti di Gmail (RFC 8058) e di Instantly |
| Link all'informativa | GDPR art. 14; trasparenza |
