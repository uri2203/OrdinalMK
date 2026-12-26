# Legitimate Interest Assessment (LIA) — B2B Sales Prospecting by Email

**Version:** 3.0 · **Date:** December 25, 2026 · **Effective:** upon publication · **Next review:** December 25, 2027, or earlier if the processing changes

**Controller:** Edgar Apolonio Aguilera, Mexican sole proprietor (persona física con actividad empresarial), RFC AOAE781008V98, Calle Malitzin, Manzana 10, Lote 23, Colonia Tepeaca, C.P. 01550, Alcaldía Álvaro Obregón, Mexico City, Mexico. Contact: privacidad@tuialista.com.

**Purpose of this document.** It records the three-part test (purpose, necessity, balancing) required to rely on legitimate interest to write to businesses that did not give us their email. It follows the minimum content asked for by the ICO (UK) and the ANPD Legitimate Interest Guide (Brazil, v1.0, Feb 2024). It is published for Brazil (LGPD) and the European Union (GDPR) and supports the position in Mexico.

---

## 1. Description of the processing

| Item | Detail |
|---|---|
| Activity | Find businesses whose industry fits one of our own software products (today TuIAlista, for accounting firms and tax advisers), verify their business email and send them a short proposal. |
| Data | Business and legal name; business email; website; industry; country; proof of origin (source, date, text around the email and its fingerprint); status (contacted, replied, unsubscribed, bounced). |
| Not processed | Sensitive data, consumer data, phone, street address, behavioral profiles, buying or selling lists of individuals. |
| Sources | The business's own website (respecting robots.txt); DENUE by INEGI (Mexico); a database from a provider licensed for prospecting (outside Mexico); Google Places only to find the website. |
| Recipients | Instantly (sending and opt-outs), Supabase (storage), email verifier, mailbox provider, Render and GitHub (hosting). |
| Countries where this basis is used | France (EU) and Brazil. In Mexico the main basis is tacit consent with notice and objection; in the US and Canada, CAN-SPAM and CASL apply. |
| Excluded countries | Where communications law requires prior consent even between businesses (Germany, Austria, Spain, Italy, the Netherlands, Switzerland, among others) or that were not reviewed. See the country policy. |

## 2. Purpose test: is there a legitimate interest?

- **Interest:** making businesses aware of software that helps them in their work, and winning customers. Commercial promotion is a recognized interest; it also benefits the recipient (a tool useful for its activity).
- **Specific and current:** each campaign has a defined offer per language and a target industry; if a language has no offer, that country is not contacted.
- **Lawful:** it only runs in countries whose electronic communications law allows B2B email without prior consent, under the conditions of the country policy.

**Result:** passed.

## 3. Necessity test: is it necessary and proportionate?

- **Less intrusive alternatives** already in use: search engine visibility, use-case pages, directories, free tools with voluntary sign-up. They do not reach every business the product can help, so they are complemented by limited direct contact.
- **Minimization:** business contact data only. General mailboxes (contact@, info@) are preferred; in Mexico the code requires a general mailbox or a confirmed company. Personal addresses (gmail, hotmail and similar) and addresses outside the business's domain are discarded.
- **Limited volume:** daily cap per mailbox with gradual warm-up; at most [[CONFIRMAR: 3 correos por secuencia; alternativa: 2]] messages per contact if there is no reply.
- **Limited retention:** with no reply, deletion after [[CONFIRMAR: 12 meses desde que obtuvimos el dato; alternativa: 6 meses]]; in the EU, deletion if not contacted within one month.

**Result:** passed.

## 4. Balancing test

### 4.1 Reasonable expectations
- The business published the email to be contacted, or reported it to an official directory.
- The message concerns its professional activity (CNIL requirement in France).
- The first email says where the data came from.
- Public availability is only one expectation factor (ANPD); hence the additional safeguards below.

### 4.2 Impact on the individual
- Low: one business email, few messages, no consequences if there is no reply.
- Main risk: named addresses (name@company) and sole traders, whose data belongs to a natural person. Mitigation: preference for general mailboxes; exclusion of personal addresses; one-click objection.
- No sensitive data, no automated decisions with effects, no profiling, no sale of data.

### 4.3 Safeguards
1. Prospect privacy notice linked in every email (including what GDPR art. 14 requires: source, purpose, basis, recipients, retention and rights).
2. One-click unsubscribe (link and List-Unsubscribe header) and by replying "UNSUBSCRIBE"; no login.
3. Permanent suppression list shared by all brands, checked when saving and when sending.
4. No email if the page says it does not want advertising.
5. Proof of origin for every email (URL or source, date, text and fingerprint).
6. Email verification before writing; automatic brake if bounces exceed 3% or unsubscribes 2%.
7. Human review: nothing is sent without approval and sending stays off until the preflight check is clean.
8. Country rules in the code; an unreviewed country is not contacted.
9. Restricted access to data (server-only database access; password-protected dashboard).

### 4.4 Balancing conclusion
With these safeguards, the recipient's interests and rights do not override the legitimate interest in France and Brazil. The right to object to direct marketing is absolute and is honored without asking for reasons.

**Result:** passed, provided the safeguards work in practice (see conditions).

## 5. Conditions for this assessment to remain valid

- Safeguards 1 to 9 must be active before sending is switched on. In particular: automatic deletion by retention period, EU deletion if not contacted within one month, one-click unsubscribe with List-Unsubscribe, and logging of "UNSUBSCRIBE" replies to the suppression list.
- EU representative appointed before prospecting in France on a regular basis: [[POR COMPLETAR: representante en la UE (art. 27 RGPD), nombre y dirección; obligatorio antes de prospectar en Francia con regularidad]].
- If sources, data, volume or countries change, the assessment is repeated.
- If the unsubscribe or complaint rate rises, the message and segment are reviewed before continuing.

## 6. Decision

Legitimate interest is adopted as the basis for B2B email prospecting in France and Brazil, with the safeguards described. Approved by: Edgar Apolonio Aguilera · Date: [[POR COMPLETAR: fecha de aprobación de la LIA por Edgar]].

*Spanish is the governing version of this document.*
