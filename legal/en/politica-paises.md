# Country Prospecting Policy — B2B Commercial Email

**Version:** 3.0 · **Last updated:** December 25, 2026 · **Effective:** upon publication

This policy says which countries may be emailed cold (without prior consent), under which conditions, and where not. The sending code (`engine/prospecting/compliance.py`, table `COUNTRY_RULES`) must enforce it. **Core rule: a country not listed as allowed is not contacted.** This is operating information, not legal advice; lawyer review pending. Spanish is the governing version.

## 1. Rules for every allowed country

1. Only business addresses on the business's domain; never personal addresses (gmail, hotmail, etc.).
2. Message relevant to the recipient's professional activity.
3. Accurate sender, non-misleading subject, identified as commercial.
4. Full legal footer (see `pie-de-correo`): identity, postal address, why they got it, one-click and reply opt-out, link to the notice.
5. `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` headers (RFC 8058).
6. Opt-out effective immediately and on the suppression list within 48 hours at most (meets Gmail 48 h, Australia 5 business days, US and Canada 10 business days). Link active for at least 60 days.
7. Permanent suppression list shared by all brands, checked when saving and when sending.
8. Do not write if the page says it does not want advertising.
9. Proof of origin kept (source, date, text, fingerprint).
10. At most [[CONFIRMAR: 3 correos por secuencia; alternativa: 2]] messages per contact; stops on reply.
11. No pixel open tracking or link click tracking [[CONFIRMAR: por defecto desactivado en todas las campañas; alternativa: activarlo solo en EE. UU.]].
12. Automatic deletion of contacts with no reply after [[CONFIRMAR: 12 meses desde que obtuvimos el dato; alternativa: 6 meses]].

## 2. Country table

Statuses: **Allowed** · **With conditions** · **Not allowed** (no cold email; those businesses are reached through search, ads, directories or voluntary sign-up).

| Country | Status (code today) | Conditions the code must enforce | Basis |
|---|---|---|---|
| **Mexico** | With conditions | General mailbox (contacto@, info@) or confirmed company; privacy notice linked; objection in every email; postal address; PROFECO details in footer; say where the data came from; if the recipient is an individual, screen against PROFECO's REPEP before sending. | LFPDPPP 2025; LFPC arts. 16, 17, 18, 18 Bis, 76 Bis VI |
| **United States** | Allowed | Accurate headers; non-misleading subject; identify as ad; valid postal address; opt-out within ≤10 business days (we apply immediately); link active ≥30 days; never sell or transfer the opt-out list. | CAN-SPAM (FTC); penalty up to USD 53,088 per email |
| **Canada** | With conditions | Only addresses published by the business itself, with no "no solicitation" notice, and a message relevant to the recipient's role; keep dated proof (URL + text); no bought or pattern-guessed addresses; identification and opt-out; link ≥60 days; opt-out ≤10 business days. **Quebec:** send in French. | CASL (CRTC); Charter of the French Language |
| **France** | With conditions | Message related to the profession; GDPR art. 14 notice in the first email (data source); one-click opt-out; objection list; contact within one month of obtaining the data or delete it; EU representative appointed before regular prospecting. Generic mailboxes (info@, contact@) of legal entities have fewer requirements per the CNIL, but the rules are applied anyway. | CNIL; GDPR arts. 14, 21, 27 |
| **Brazil** | With conditions | Legitimate interest assessment published (`sender.lia_url`); transparency (notice); easy objection and deletion channel; no sensitive data. | LGPD art. 7; ANPD Legitimate Interest Guide (Feb 2024) |
| **Germany** | Not allowed | Prohibited without prior express consent, also between businesses. | UWG §7(2) No. 2 |
| **Austria** | Not allowed | Prohibited without prior consent, also to businesses. | TKG 2021 §174 |
| **Spain** | Not allowed | Prohibited without prior request or express authorization; the law does not distinguish businesses. | LSSI art. 21 (secondary source; BOE not verified) |
| **Italy** | Not allowed | Prior consent, even for legal entities; a public address does not authorize sending. | Privacy Code art. 130; Garante (not verified) |
| **Netherlands** | Not allowed | Prior consent for consumers and businesses. | Telecommunicatiewet art. 11.7 |
| **Switzerland** | Not allowed | Mass email advertising requires prior consent; no B2B distinction. | Swiss UWG art. 3 |
| **Belgium** | Not allowed | Would only be viable to generic addresses of legal entities (info@), not named ones. Kept blocked [[CONFIRMAR: mantener Bélgica bloqueada; alternativa: abrir solo a buzones genéricos de empresas]]. | CDE art. XII.13; Royal Decree 4 Apr 2003 |
| **Portugal** | Not allowed | Opt-out regime for legal entities with an objection list (not verified); named addresses = consent. Blocked until verified. | Lei 41/2004 (not verified) |
| **United Kingdom** | Not allowed | Would be viable only to corporate subscribers, not sole traders or some partnerships; named addresses under legitimate interest. Blocked [[CONFIRMAR: mantener Reino Unido bloqueado; alternativa: abrir solo a sociedades con buzón genérico]]. | PECR; UK GDPR (ICO) |
| **Ireland, Luxembourg and rest of EU/EEA** | Not allowed | Not reviewed in detail; prior consent as the ePrivacy art. 13 rule. | Directive 2002/58/EC art. 13 |
| **Peru** | Not allowed (not in table) | If enabled: **a single email** asking for permission; without a positive reply, never write again (1-step sequence); free opt-out handled within 10 days. | Regulation of Law 29733 (DS 016-2024-JUS) art. 26; Consumer Code art. 58.1(e) |
| **Colombia** | Not allowed (not in table) | If enabled: send only **Monday–Friday 7:00–19:00 and Saturday 8:00–15:00, Bogotá time; never Sundays or public holidays**; simple opt-out; prior authorization for natural persons. | Law 2300 of 2023; Law 1581 of 2012 |
| **Ecuador** | Not allowed (not in table) | If enabled: only working days 8:00–20:00 (Ecuador time); do not insist after opt-out. | Organic Consumer Protection Law art. 55 |
| **Argentina, Chile, Uruguay, Dominican Rep. and rest of Latin America** | Not allowed (not in table) | If enabled: immediate removal or blocking on request; review local law first. | Law 25.326 art. 27 (AR); Law 18.331 art. 21 (UY); Law 172-13 art. 71 (DO) |
| **Australia** | Not allowed | Express or inferred consent; lists obtained with harvesting software are prohibited. | Spam Act 2003 (ACMA) |
| **New Zealand** | Not allowed | Not reviewed in detail; treated as prior consent. | — |
| **South Africa** | Not allowed | Only one single consent request (Form 4); silence is not consent. | POPIA s.69 |
| **Japan, Korea, India, Singapore, China, Gulf states and rest of the world** | Not allowed | Prior-consent regimes or not reviewed. | — |

## 3. What the code does today and what is missing

- Today `COUNTRY_RULES` allows MX, US, CA, FR and BR; blocks DE, AT, ES, IT, PT and GB; any other country is blocked by default. The project configuration only asks for MX. [[CONFIRMAR: países habilitados MX, US, CA, FR y BR; alternativa: solo MX al encender]]
- Pending in code (see code fixes): per-country sending hours in the campaign, single-step sequence for Peru-type countries, French for Quebec, REPEP screening, retention deletion and 30-day EU deletion, logging "UNSUBSCRIBE" replies into suppression. The Netherlands, Belgium, Switzerland, Liechtenstein and the rest are blocked today only by the default rule; they should be added to the table explicitly.

## 4. How to add a country

1. Review its commercial email and data protection law.
2. Write its row in this policy (status, conditions, basis).
3. Add it to `COUNTRY_RULES` with its conditions, and its language and offer in `messages.py` and `projects.yaml`.
4. Create its Instantly campaign with sending hours and a footer in its language.
5. Update the prospect privacy notice (legal basis and rights for that country).
