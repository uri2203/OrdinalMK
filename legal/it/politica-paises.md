# Politica di prospezione per paese — e-mail commerciale B2B

**Versione:** 3.0 · **Ultimo aggiornamento:** 25 dicembre 2026 · **In vigore:** dalla pubblicazione

Questa politica indica a quali paesi si può scrivere a freddo (senza consenso preventivo), a quali condizioni e dove no. Il codice di invio (`engine/prospecting/compliance.py`, tabella `COUNTRY_RULES`) deve applicarla. **Regola di fondo: un paese che non figura nella tabella come consentito non viene contattato.** Sono informazioni operative, non consulenza legale; revisione da parte di un avvocato in attesa.

**Italia, San Marino e Svizzera sono bloccate.** Lì non si inviano e-mail a freddo.

## 1. Regole per tutti i paesi consentiti

1. Solo e-mail aziendali del dominio dell'impresa; mai indirizzi personali (gmail, hotmail ecc.).
2. Messaggio legato all'attività professionale del destinatario.
3. Mittente veritiero, oggetto non ingannevole, indicazione che si tratta di comunicazione commerciale.
4. Piè di pagina legale completo (vedi `pie-de-correo`): identità, indirizzo postale, perché la ricevi, disiscrizione con un clic e per risposta, link all'informativa.
5. Intestazioni `List-Unsubscribe` e `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058).
6. Disiscrizione efficace subito e nella lista di esclusione entro 48 ore al massimo (rispetta Gmail 48 h, Australia 5 giorni lavorativi, USA e Canada 10 giorni lavorativi). Link attivo per almeno 60 giorni.
7. Lista di esclusione permanente, comune a tutti i marchi, consultata al salvataggio e all'invio.
8. Non scrivere se la pagina dice che non vuole pubblicità.
9. Prova di provenienza conservata (fonte, data, testo, impronta).
10. Al massimo [[CONFIRMAR: 3 correos por secuencia; alternativa: 2]] messaggi per contatto; stop alla risposta.
11. Nessun tracciamento delle aperture tramite pixel né dei clic sui link [[CONFIRMAR: por defecto desactivado en todas las campañas; alternativa: activarlo solo en EE. UU.]].
12. Cancellazione automatica del contatto senza risposta dopo [[CONFIRMAR: 12 meses desde que obtuvimos el dato; alternativa: 6 meses]].

## 2. Tabella per paese

Stati: **Consentito** · **Con condizioni** · **Non consentito** (nessuna e-mail a freddo; queste imprese arrivano da motori di ricerca, annunci, elenchi o iscrizione volontaria).

| Paese | Stato (codice oggi) | Condizioni che il codice deve applicare | Base |
|---|---|---|---|
| **Messico** | Con condizioni | Casella generica (contacto@, info@) o impresa confermata; link all'informativa; opposizione in ogni e-mail; indirizzo postale; dati della PROFECO nel piè di pagina; indicare da dove proviene il dato; se il destinatario è persona fisica, verificare il REPEP della PROFECO prima dell'invio. | LFPDPPP 2025; LFPC artt. 16, 17, 18, 18 Bis, 76 Bis VI |
| **Stati Uniti** | Consentito | Intestazioni veritiere; oggetto non ingannevole; identificare come pubblicità; indirizzo postale valido; disiscrizione in ≤10 giorni lavorativi (applichiamo subito); link attivo ≥30 giorni; non vendere né cedere la lista delle disiscrizioni. | CAN-SPAM (FTC); sanzione fino a 53.088 USD per e-mail |
| **Canada** | Con condizioni | Solo indirizzi pubblicati dall'impresa stessa, senza avviso di "no pubblicità", con messaggio legato alla funzione del destinatario; conservare prova datata (URL + testo); vietato usare indirizzi acquistati o indovinati per schema; identificazione e disiscrizione; link ≥60 giorni; disiscrizione ≤10 giorni lavorativi. **Québec:** inviare in francese. | CASL (CRTC); Carta della lingua francese |
| **Francia** | Con condizioni | Messaggio legato alla professione; informativa art. 14 GDPR nella prima e-mail (fonte del dato); disiscrizione con un clic; lista di opposizione; contattare entro un mese dall'ottenimento del dato o cancellarlo; rappresentante nell'UE designato prima di prospezioni regolari. Le caselle generiche (info@, contact@) di persone giuridiche hanno meno requisiti secondo la CNIL, ma le regole si applicano comunque. | CNIL; GDPR artt. 14, 21, 27 |
| **Brasile** | Con condizioni | Valutazione del legittimo interesse pubblicata (`sender.lia_url`); trasparenza (informativa); canale semplice di opposizione e cancellazione; nessun dato sensibile. | LGPD art. 7; Guida ANPD sul legittimo interesse (feb. 2024) |
| **Germania** | Non consentito | Vietato senza consenso preventivo espresso, anche tra imprese. | UWG §7(2) Nr. 2 |
| **Austria** | Non consentito | Vietato senza consenso preventivo, anche verso le imprese. | TKG 2021 §174 |
| **Spagna** | Non consentito | Vietato senza richiesta o autorizzazione espressa preventiva; la legge non distingue le imprese. | LSSI art. 21 (fonte secondaria; BOE non verificato) |
| **Italia** | Non consentito | Consenso preventivo, anche verso persone giuridiche; che l'indirizzo sia pubblico non autorizza l'invio. | Codice privacy art. 130; Garante (non verificato) |
| **Paesi Bassi** | Non consentito | Consenso preventivo per consumatori e imprese. | Telecommunicatiewet art. 11.7 |
| **Svizzera** | Non consentito | La pubblicità di massa via e-mail richiede consenso preventivo; non distingue B2B. | LCSl svizzera art. 3 |
| **Belgio** | Non consentito | Sarebbe praticabile solo verso indirizzi generici di persone giuridiche (info@); non verso indirizzi nominativi. Resta bloccato [[CONFIRMAR: mantener Bélgica bloqueada; alternativa: abrir solo a buzones genéricos de empresas]]. | CDE art. XII.13; RD 4 aprile 2003 |
| **Portogallo** | Non consentito | Regime di opposizione (opt-out) per persone giuridiche con lista di opposizione (non verificato); nominativi = consenso. Bloccato fino a verifica. | Lei 41/2004 (non verificato) |
| **Regno Unito** | Non consentito | Praticabile solo verso società ("corporate subscribers"), non verso lavoratori autonomi né alcune società; e-mail nominative con legittimo interesse. Bloccato [[CONFIRMAR: mantener Reino Unido bloqueado; alternativa: abrir solo a sociedades con buzón genérico]]. | PECR; UK GDPR (ICO) |
| **Irlanda, Lussemburgo, San Marino e resto dell'UE/SEE** | Non consentito | Non esaminato in dettaglio; consenso preventivo come regola dell'art. 13 ePrivacy. | Direttiva 2002/58/CE art. 13 |
| **Perù** | Non consentito (non in tabella) | Se abilitato: **una sola e-mail** per chiedere il permesso; senza risposta affermativa, non scrivere più (sequenza di 1 passo); disiscrizione gratuita gestita entro 10 giorni. | Regolamento della Legge 29733 (DS 016-2024-JUS) art. 26; Código del Consumidor art. 58.1(e) |
| **Colombia** | Non consentito (non in tabella) | Se abilitato: inviare solo **dal lunedì al venerdì 7:00–19:00 e il sabato 8:00–15:00, ora di Bogotá; mai la domenica né nei festivi**; disiscrizione semplice; per le persone fisiche, autorizzazione preventiva. | Legge 2300 del 2023; Legge 1581 del 2012 |
| **Ecuador** | Non consentito (non in tabella) | Se abilitato: solo giorni lavorativi 8:00–20:00 (ora dell'Ecuador); non insistere dopo la disiscrizione. | Ley Orgánica de Defensa del Consumidor art. 55 |
| **Argentina, Cile, Uruguay, Rep. Dominicana e resto dell'America Latina** | Non consentito (non in tabella) | Se abilitato: rimozione o blocco immediato su richiesta; esaminare prima la legge locale. | Legge 25.326 art. 27 (AR); Legge 18.331 art. 21 (UY); Legge 172-13 art. 71 (DO) |
| **Australia** | Non consentito | Consenso espresso o desunto; vietato usare liste ottenute con software di raccolta. | Spam Act 2003 (ACMA) |
| **Nuova Zelanda** | Non consentito | Non esaminato in dettaglio; trattato come consenso preventivo. | — |
| **Sudafrica** | Non consentito | Una sola richiesta di consenso (Modulo 4); il silenzio non è consenso. | POPIA s.69 |
| **Giappone, Corea, India, Singapore, Cina, paesi del Golfo e resto del mondo** | Non consentito | Regimi di consenso preventivo o non esaminati. | — |

## 3. Cosa fa il codice oggi e cosa manca

- Oggi `COUNTRY_RULES` consente MX, US, CA, FR e BR; blocca DE, AT, ES, IT, PT e GB; qualsiasi altro paese resta bloccato per impostazione predefinita. La configurazione del progetto chiede solo MX. [[CONFIRMAR: países habilitados MX, US, CA, FR y BR; alternativa: solo MX al encender]]
- Da fare nel codice (vedi correzioni): orari per paese nella campagna, sequenza di un solo passo per paesi come il Perù, francese per il Québec, verifica REPEP, cancellazione a scadenza e cancellazione UE a 30 giorni, registrazione delle risposte "CANCELLAMI"/"BAJA" nella lista di esclusione.

## 4. Come aggiungere un paese

1. Esaminare la sua legge sulle e-mail commerciali e sui dati.
2. Scrivere la sua riga in questa politica (stato, condizioni, base).
3. Aggiungerlo a `COUNTRY_RULES` con le sue condizioni, e la sua lingua e offerta in `messages.py` e `projects.yaml`.
4. Creare la sua campagna in Instantly con orari e piè di pagina nella sua lingua.
5. Aggiornare l'informativa per i prospect (base giuridica e diritti di quel paese).
