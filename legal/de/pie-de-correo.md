# Rechtliche E-Mail-Fußzeile — B2B-Akquise (Deutsch)

**Version:** 3.0 · **Letzte Aktualisierung:** 25. Dezember 2026 · **Gültig:** ab Veröffentlichung

**Derzeit nicht im Einsatz.** Deutschland, Österreich, die Schweiz und Liechtenstein sind für Kaltakquise gesperrt (siehe Länderrichtlinie). Diese Vorlage dient nur für den Fall, dass ein Land mit deutschsprachigen Empfängern freigegeben wird, zum Beispiel deutschsprachige Unternehmen in einem zulässigen Land. Für DE, AT, CH und LI niemals verwenden.

Sie steht am Ende jeder E-Mail der Instantly-Kampagne, gleich für alle Kontakte, damit sie nie fehlt. OrdinalMK füllt nur den Betreff und den Einleitungsabsatz (der bereits die Herkunft der Angabe nennt).

**Variablen:**
- `{{origen_dato}}`: Variable, die OrdinalMK an Instantly sendet (zum Beispiel „Ihrer Website" oder „einem öffentlichen Verzeichnis"). Deutsche Texte fehlen heute in `messages.py`.
- `{ENLACE_DE_BAJA}`: der Ein-Klick-Abmeldelink, den Instantly einfügt. Die Kampagne muss außerdem den Ein-Klick-Header List-Unsubscribe und „bei Antwort stoppen" aktiviert haben.

## Vorlage

```
--
Edgar Apolonio Aguilera · TuIAlista
Calle Malitzin, Mz. 10, Lt. 23, Col. Tepeaca, C.P. 01550, Álvaro Obregón, Mexiko-Stadt, Mexiko [[CONFIRMAR: por defecto el domicilio fiscal ya publicado; alternativa: apartado postal u oficina virtual registrada a su nombre]]
privacidad@tuialista.com

Dies ist eine Werbe-E-Mail. Wir schreiben Ihnen, weil Ihre geschäftliche E-Mail-Adresse auf {{origen_dato}} steht und unsere Software mit Ihrer Tätigkeit zusammenhängt.
Keine weiteren E-Mails? Klicken Sie hier: {ENLACE_DE_BAJA} oder antworten Sie mit „ABMELDEN". Wir schreiben Ihnen dann nicht mehr.
Datenschutzhinweis für geschäftliche Kontakte: [[POR COMPLETAR: URL del aviso para prospectos]]
```

## Warum jede Zeile

| Zeile | Grund |
|---|---|
| Name des Absenders und Marke | Identität des Absenders in allen Gesetzen zu Werbe-E-Mails |
| Postanschrift | Identifikation des Verantwortlichen; CAN-SPAM bei Versand in die USA |
| Kontakt-E-Mail | Weg zur Ausübung der Rechte (DSGVO) |
| „Dies ist eine Werbe-E-Mail" | Kennzeichnung als Werbung; Transparenz |
| Grund des Erhalts und Herkunft der Angabe | DSGVO Art. 14 (Quelle) |
| Abmeldung per Klick und per Antwort | DSGVO Art. 21 (Widerspruch); Anforderungen von Gmail (RFC 8058) und Instantly |
| Link zum Hinweis | DSGVO Art. 14; Transparenz |
