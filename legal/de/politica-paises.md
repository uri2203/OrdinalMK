# Länderrichtlinie für Akquise — geschäftliche Werbe-E-Mails (B2B)

**Version:** 3.0 · **Letzte Aktualisierung:** 25. Dezember 2026 · **Gültig:** ab Veröffentlichung

Diese Richtlinie legt fest, in welche Länder ohne vorherige Einwilligung („kalt") geschrieben werden darf, unter welchen Bedingungen und wohin nicht. Der Versandcode (`engine/prospecting/compliance.py`, Tabelle `COUNTRY_RULES`) muss sie umsetzen. **Grundregel: Ein Land, das nicht als zulässig in der Tabelle steht, wird nicht kontaktiert.** Dies sind Betriebsinformationen, keine Rechtsberatung; anwaltliche Prüfung steht aus.

**Deutschland, Österreich, die Schweiz und Liechtenstein sind gesperrt.** In diese Länder werden keine Kaltakquise-E-Mails versendet.

## 1. Regeln für alle zulässigen Länder

1. Nur geschäftliche E-Mails der Unternehmensdomain; niemals private Adressen (gmail, hotmail usw.).
2. Nachricht mit Bezug zur beruflichen Tätigkeit des Empfängers.
3. Wahrer Absender, nicht irreführender Betreff, Kennzeichnung als Werbung.
4. Vollständige rechtliche Fußzeile (siehe `pie-de-correo`): Identität, Postanschrift, Grund des Erhalts, Abmeldung per Klick und per Antwort, Link zum Hinweis.
5. Header `List-Unsubscribe` und `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058).
6. Abmeldung sofort wirksam und spätestens nach 48 Stunden auf der Sperrliste (erfüllt Gmail 48 h, Australien 5 Werktage, USA und Kanada 10 Werktage). Link mindestens 60 Tage aktiv.
7. Dauerhafte Sperrliste, gemeinsam für alle Marken, geprüft beim Speichern und beim Versand.
8. Nicht schreiben, wenn die Seite Werbung ausschließt.
9. Herkunftsnachweis gespeichert (Quelle, Datum, Text, Hash).
10. Höchstens [[CONFIRMAR: 3 correos por secuencia; alternativa: 2]] Nachrichten pro Kontakt; Stopp bei Antwort.
11. Kein Öffnungs-Tracking per Pixel und kein Klick-Tracking [[CONFIRMAR: por defecto desactivado en todas las campañas; alternativa: activarlo solo en EE. UU.]].
12. Automatische Löschung von Kontakten ohne Antwort nach [[CONFIRMAR: 12 meses desde que obtuvimos el dato; alternativa: 6 meses]].

## 2. Ländertabelle

Status: **Zulässig** · **Unter Bedingungen** · **Nicht zulässig** (keine Kaltakquise-E-Mail; diese Unternehmen kommen über Suchmaschinen, Anzeigen, Verzeichnisse oder freiwillige Anmeldung).

| Land | Status (Code heute) | Bedingungen, die der Code umsetzen muss | Grundlage |
|---|---|---|---|
| **Mexiko** | Unter Bedingungen | Allgemeines Postfach (contacto@, info@) oder bestätigtes Unternehmen; Link zum Datenschutzhinweis; Widerspruch in jeder E-Mail; Postanschrift; PROFECO-Angaben in der Fußzeile; Herkunft der Angabe nennen; ist der Empfänger eine natürliche Person, vor dem Versand gegen das REPEP der PROFECO abgleichen. | LFPDPPP 2025; LFPC Art. 16, 17, 18, 18 Bis, 76 Bis VI |
| **Vereinigte Staaten** | Zulässig | Wahre Header; nicht irreführender Betreff; Kennzeichnung als Werbung; gültige Postanschrift; Abmeldung in ≤10 Werktagen (wir setzen sofort um); Link ≥30 Tage aktiv; Abmeldeliste nicht verkaufen oder weitergeben. | CAN-SPAM (FTC); Bußgeld bis 53.088 USD pro E-Mail |
| **Kanada** | Unter Bedingungen | Nur vom Unternehmen selbst veröffentlichte Adressen, ohne Werbeverbot, mit Nachricht zur Funktion des Empfängers; datierten Nachweis speichern (URL + Text); gekaufte oder per Muster erratene Adressen verboten; Identifikation und Abmeldung; Link ≥60 Tage; Abmeldung ≤10 Werktage. **Québec:** auf Französisch senden. | CASL (CRTC); Charta der französischen Sprache |
| **Frankreich** | Unter Bedingungen | Nachricht mit Bezug zum Beruf; Information nach Art. 14 DSGVO in der ersten E-Mail (Herkunft der Angabe); Abmeldung per Klick; Widerspruchsliste; Kontakt innerhalb eines Monats nach Erhebung oder Löschung; EU-Vertreter vor regelmäßiger Akquise benannt. Allgemeine Postfächer (info@, contact@) juristischer Personen haben laut CNIL weniger Anforderungen, die Regeln gelten trotzdem. | CNIL; DSGVO Art. 14, 21, 27 |
| **Brasilien** | Unter Bedingungen | Veröffentlichte Interessenabwägung (`sender.lia_url`); Transparenz (Hinweis); einfacher Kanal für Widerspruch und Löschung; keine sensiblen Daten. | LGPD Art. 7; Leitfaden der ANPD zum berechtigten Interesse (Feb. 2024) |
| **Deutschland** | Nicht zulässig | Ohne vorherige ausdrückliche Einwilligung verboten, auch zwischen Unternehmen. | UWG §7(2) Nr. 2 |
| **Österreich** | Nicht zulässig | Ohne vorherige Einwilligung verboten, auch gegenüber Unternehmen. | TKG 2021 §174 |
| **Spanien** | Nicht zulässig | Ohne vorherige Anfrage oder ausdrückliche Genehmigung verboten; keine Unterscheidung nach Unternehmen. | LSSI Art. 21 (Sekundärquelle; BOE nicht geprüft) |
| **Italien** | Nicht zulässig | Vorherige Einwilligung, auch bei juristischen Personen; eine öffentliche Adresse genügt nicht. | Codice privacy Art. 130; Garante (nicht geprüft) |
| **Niederlande** | Nicht zulässig | Vorherige Einwilligung für Verbraucher und Unternehmen. | Telecommunicatiewet Art. 11.7 |
| **Schweiz** | Nicht zulässig | Massenwerbung per E-Mail erfordert vorherige Einwilligung; keine B2B-Unterscheidung. | UWG (CH) Art. 3 |
| **Belgien** | Nicht zulässig | Nur an allgemeine Adressen juristischer Personen (info@) denkbar, nicht an personenbezogene. Bleibt gesperrt [[CONFIRMAR: mantener Bélgica bloqueada; alternativa: abrir solo a buzones genéricos de empresas]]. | CDE Art. XII.13; KE vom 4. April 2003 |
| **Portugal** | Nicht zulässig | Widerspruchsmodell (Opt-out) für juristische Personen mit Widerspruchsliste (nicht geprüft); personenbezogene Adressen = Einwilligung. Gesperrt bis zur Prüfung. | Lei 41/2004 (nicht geprüft) |
| **Vereinigtes Königreich** | Nicht zulässig | Nur an Gesellschaften („corporate subscribers") denkbar, nicht an Selbstständige und manche Gesellschaften; personenbezogene E-Mails mit berechtigtem Interesse. Gesperrt [[CONFIRMAR: mantener Reino Unido bloqueado; alternativa: abrir solo a sociedades con buzón genérico]]. | PECR; UK GDPR (ICO) |
| **Irland, Luxemburg, Liechtenstein und übrige EU/EWR** | Nicht zulässig | Nicht im Detail geprüft; vorherige Einwilligung als Regel nach Art. 13 ePrivacy. | Richtlinie 2002/58/EG Art. 13 |
| **Peru** | Nicht zulässig (nicht in der Tabelle) | Falls freigegeben: **nur eine E-Mail** mit Bitte um Erlaubnis; ohne Zustimmung nicht erneut schreiben (Sequenz mit 1 Schritt); kostenlose Abmeldung binnen 10 Tagen. | Verordnung zum Gesetz 29733 (DS 016-2024-JUS) Art. 26; Código del Consumidor Art. 58.1(e) |
| **Kolumbien** | Nicht zulässig (nicht in der Tabelle) | Falls freigegeben: nur **Mo–Fr 7–19 Uhr und Sa 8–15 Uhr Ortszeit Bogotá; nie sonn- oder feiertags**; einfache Abmeldung; bei natürlichen Personen vorherige Erlaubnis. | Gesetz 2300 von 2023; Gesetz 1581 von 2012 |
| **Ecuador** | Nicht zulässig (nicht in der Tabelle) | Falls freigegeben: nur Werktage 8–20 Uhr (Ortszeit Ecuador); nach Abmeldung nicht nachhaken. | Ley Orgánica de Defensa del Consumidor Art. 55 |
| **Argentinien, Chile, Uruguay, Dominikanische Republik und übriges Lateinamerika** | Nicht zulässig (nicht in der Tabelle) | Falls freigegeben: sofortige Löschung oder Sperre auf Verlangen; lokales Recht vorher prüfen. | Gesetz 25.326 Art. 27 (AR); Gesetz 18.331 Art. 21 (UY); Gesetz 172-13 Art. 71 (DO) |
| **Australien** | Nicht zulässig | Ausdrückliche oder abgeleitete Einwilligung; mit Sammelsoftware gewonnene Listen verboten. | Spam Act 2003 (ACMA) |
| **Neuseeland** | Nicht zulässig | Nicht im Detail geprüft; als vorherige Einwilligung behandelt. | — |
| **Südafrika** | Nicht zulässig | Nur eine einzige Einwilligungsanfrage (Formular 4); Schweigen ist keine Einwilligung. | POPIA s.69 |
| **Japan, Korea, Indien, Singapur, China, Golfstaaten und übrige Welt** | Nicht zulässig | Einwilligungsregime oder nicht geprüft. | — |

## 3. Was der Code heute tut und was fehlt

- Heute erlaubt `COUNTRY_RULES` MX, US, CA, FR und BR; sperrt DE, AT, ES, IT, PT und GB; jedes andere Land ist standardmäßig gesperrt. Die Projektkonfiguration fordert nur MX an. [[CONFIRMAR: países habilitados MX, US, CA, FR y BR; alternativa: solo MX al encender]]
- Offen im Code (siehe Korrekturen): Versandzeiten pro Land in der Kampagne, Sequenz mit nur einem Schritt für Länder wie Peru, Französisch für Québec, REPEP-Abgleich, Löschung nach Frist und EU-Löschung nach 30 Tagen, Übernahme von „ABMELDEN"/„BAJA"-Antworten in die Sperrliste. Schweiz (CH) und Liechtenstein (LI) sind heute nur über die Standardsperre gesperrt; ausdrücklich in die Tabelle aufnehmen.

## 4. Ein Land hinzufügen

1. Sein Recht zu Werbe-E-Mails und Datenschutz prüfen.
2. Seine Zeile in dieser Richtlinie schreiben (Status, Bedingungen, Grundlage).
3. Es mit seinen Bedingungen zu `COUNTRY_RULES` hinzufügen, dazu Sprache und Angebot in `messages.py` und `projects.yaml`.
4. Seine Kampagne in Instantly mit Versandzeiten und Fußzeile in seiner Sprache anlegen.
5. Den Hinweis für Interessenten aktualisieren (Rechtsgrundlage und Rechte dieses Landes).
