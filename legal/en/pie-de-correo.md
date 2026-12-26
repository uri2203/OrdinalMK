# Legal Email Footer — B2B Prospecting (English)

**Version:** 3.0 · **Last updated:** December 25, 2026 · **Effective:** upon publication

Goes at the end of every email in the Instantly campaign, the same for all contacts, so it is never missing. OrdinalMK only fills in the subject and the opening paragraph (which already says where the data came from).

**Variables:**
- `{{origen_dato}}`: variable OrdinalMK sends to Instantly (for example, "your website" or "a public business directory").
- `{ENLACE_DE_BAJA}`: the one-click unsubscribe link Instantly inserts. The campaign must also have the one-click List-Unsubscribe header and "stop on reply" switched on.

## United States and English-speaking Canada

```
--
Edgar Apolonio Aguilera · TuIAlista
Calle Malitzin, Mz. 10, Lt. 23, Col. Tepeaca, C.P. 01550, Alvaro Obregon, Mexico City, Mexico [[CONFIRMAR: por defecto el domicilio fiscal ya publicado; alternativa: apartado postal u oficina virtual registrada a su nombre]]
privacidad@tuialista.com

This is a commercial message (advertisement). We are writing because your business email appears on {{origen_dato}} and our software relates to your line of work.
Don't want more emails? Click here: {ENLACE_DE_BAJA} or reply "UNSUBSCRIBE". We will not write to you again.
Privacy notice for business contacts: [[POR COMPLETAR: URL del aviso para prospectos]]
```

Canada: send only to addresses with saved proof of conspicuous publication. Quebec: use the French footer.

## Why each line is there

| Line | Required by |
|---|---|
| Sender name and brand | CAN-SPAM (accurate header and sender identity); CASL (identification) |
| Postal address | CAN-SPAM (valid physical postal address); CASL (contact information) |
| Contact email | CASL (contact information); means to exercise rights |
| "This is a commercial message (advertisement)" | CAN-SPAM (identify the message as an ad) |
| Why you received it and where the data came from | CASL (relevance to role, conspicuous publication); GDPR art. 14 (source) |
| One-click and reply opt-out | CAN-SPAM (opt-out, honored within 10 business days, active 30 days); CASL (active 60 days, 10 business days); Gmail sender rules (RFC 8058); Instantly policy |
| Link to notice | Transparency; GDPR art. 14; LGPD |
