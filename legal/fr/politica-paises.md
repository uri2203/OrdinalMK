# Politique de prospection par pays — e-mail commercial B2B

**Version :** 3.0 · **Dernière mise à jour :** 25 décembre 2026 · **En vigueur :** à compter de sa publication

Cette politique indique vers quels pays on peut écrire à froid (sans consentement préalable), à quelles conditions, et où c'est exclu. Le code d'envoi (`engine/prospecting/compliance.py`, table `COUNTRY_RULES`) doit l'appliquer. **Règle de fond : un pays qui ne figure pas dans la table comme autorisé n'est pas contacté.** Il s'agit d'informations opérationnelles, pas d'un avis juridique ; relecture par un avocat en attente.

## 1. Règles pour tous les pays autorisés

1. Uniquement des adresses professionnelles du domaine de l'entreprise ; jamais d'adresses personnelles (gmail, hotmail, etc.).
2. Message lié à l'activité professionnelle du destinataire.
3. Expéditeur véridique, objet non trompeur, caractère commercial indiqué.
4. Pied de page légal complet (voir `pie-de-correo`) : identité, adresse postale, raison de l'envoi, désinscription en un clic et par réponse, lien vers la notice.
5. En-têtes `List-Unsubscribe` et `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058).
6. Désinscription effective immédiatement et inscrite sur la liste d'opposition sous 48 heures au maximum (respecte Gmail 48 h, Australie 5 jours ouvrables, États-Unis et Canada 10 jours ouvrables). Lien actif au moins 60 jours.
7. Liste d'opposition permanente, commune à toutes les marques, consultée à l'enregistrement et à l'envoi.
8. Ne pas écrire si la page indique refuser la publicité.
9. Preuve d'origine conservée (source, date, texte, empreinte).
10. Au maximum [[CONFIRMAR: 3 correos por secuencia; alternativa: 2]] messages par contact ; arrêt dès la réponse.
11. Pas de suivi des ouvertures par pixel ni des clics sur les liens [[CONFIRMAR: por defecto desactivado en todas las campañas; alternativa: activarlo solo en EE. UU.]].
12. Suppression automatique du contact sans réponse au bout de [[CONFIRMAR: 12 meses desde que obtuvimos el dato; alternativa: 6 meses]].

## 2. Table par pays

Statuts : **Autorisé** · **Sous conditions** · **Non autorisé** (pas d'e-mail à froid ; ces entreprises arrivent par les moteurs de recherche, les annonces, les annuaires ou l'inscription volontaire).

| Pays | Statut (code actuel) | Conditions que le code doit appliquer | Base |
|---|---|---|---|
| **Mexique** | Sous conditions | Adresse générique (contacto@, info@) ou entreprise confirmée ; lien vers la notice ; opposition dans chaque e-mail ; adresse postale ; coordonnées de la PROFECO dans le pied de page ; indiquer l'origine de la donnée ; si le destinataire est une personne physique, vérifier le REPEP de la PROFECO avant l'envoi. | LFPDPPP 2025 ; LFPC art. 16, 17, 18, 18 Bis, 76 Bis VI |
| **États-Unis** | Autorisé | En-têtes véridiques ; objet non trompeur ; identification comme publicité ; adresse postale valide ; désinscription sous ≤10 jours ouvrables (nous l'appliquons immédiatement) ; lien actif ≥30 jours ; ne pas vendre ni transmettre la liste des désinscrits. | CAN-SPAM (FTC) ; amende jusqu'à 53 088 USD par e-mail |
| **Canada** | Sous conditions | Uniquement des adresses publiées par l'entreprise elle-même, sans mention refusant la publicité, avec un message lié à la fonction du destinataire ; conserver une preuve datée (URL + texte) ; interdiction d'utiliser des adresses achetées ou devinées par motif ; identification et désinscription ; lien ≥60 jours ; désinscription ≤10 jours ouvrables. **Québec :** envoyer en français. | LCAP / CASL (CRTC) ; Charte de la langue française |
| **France** | Sous conditions | Message lié à la profession ; information de l'art. 14 RGPD dans le premier e-mail (origine de la donnée) ; désinscription en un clic ; liste d'opposition ; contacter dans le mois suivant la collecte ou supprimer la donnée ; représentant dans l'UE désigné avant toute prospection régulière. Les adresses génériques (info@, contact@) de personnes morales sont soumises à moins d'exigences selon la CNIL, mais les règles s'appliquent quand même. | CNIL ; RGPD art. 14, 21, 27 |
| **Brésil** | Sous conditions | Évaluation de l'intérêt légitime publiée (`sender.lia_url`) ; transparence (notice) ; canal simple d'opposition et de suppression ; pas de données sensibles. | LGPD art. 7 ; Guide de l'ANPD sur l'intérêt légitime (fév. 2024) |
| **Allemagne** | Non autorisé | Interdit sans consentement préalable exprès, y compris entre entreprises. | UWG §7(2) Nr. 2 |
| **Autriche** | Non autorisé | Interdit sans consentement préalable, y compris vers les entreprises. | TKG 2021 §174 |
| **Espagne** | Non autorisé | Interdit sans demande ou autorisation expresse préalable ; la loi ne distingue pas les entreprises. | LSSI art. 21 (source secondaire ; BOE non vérifié) |
| **Italie** | Non autorisé | Consentement préalable, y compris pour les personnes morales ; une adresse publique n'autorise pas l'envoi. | Codice privacy art. 130 ; Garante (non vérifié) |
| **Pays-Bas** | Non autorisé | Consentement préalable pour les consommateurs et les entreprises. | Telecommunicatiewet art. 11.7 |
| **Suisse** | Non autorisé | La publicité de masse par e-mail exige un consentement préalable ; pas de distinction B2B. | LCD suisse art. 3 |
| **Belgique** | Non autorisé | Ne serait envisageable que vers les adresses génériques de personnes morales (info@), pas vers les adresses nominatives. Reste bloquée [[CONFIRMAR: mantener Bélgica bloqueada; alternativa: abrir solo a buzones genéricos de empresas]]. | CDE art. XII.13 ; AR du 4 avril 2003 |
| **Portugal** | Non autorisé | Régime d'opposition (opt-out) pour les personnes morales avec liste d'opposition (non vérifié) ; adresses nominatives = consentement. Bloqué jusqu'à vérification. | Lei 41/2004 (non vérifié) |
| **Royaume-Uni** | Non autorisé | Envisageable uniquement vers les sociétés (« corporate subscribers »), pas vers les indépendants ni certaines sociétés ; e-mails nominatifs avec intérêt légitime. Bloqué [[CONFIRMAR: mantener Reino Unido bloqueado; alternativa: abrir solo a sociedades con buzón genérico]]. | PECR ; UK GDPR (ICO) |
| **Irlande, Luxembourg et reste de l'UE/EEE** | Non autorisé | Non examiné en détail ; consentement préalable comme règle de l'art. 13 ePrivacy. | Directive 2002/58/CE art. 13 |
| **Pérou** | Non autorisé (absent de la table) | Si activé : **un seul e-mail** pour demander l'autorisation ; sans réponse positive, ne plus écrire (séquence d'une étape) ; désinscription gratuite traitée sous 10 jours. | Règlement de la loi 29733 (DS 016-2024-JUS) art. 26 ; Código del Consumidor art. 58.1(e) |
| **Colombie** | Non autorisé (absent de la table) | Si activé : envoyer uniquement **du lundi au vendredi 7 h–19 h et le samedi 8 h–15 h, heure de Bogotá ; jamais le dimanche ni les jours fériés** ; désinscription simple ; pour les personnes physiques, autorisation préalable. | Loi 2300 de 2023 ; Loi 1581 de 2012 |
| **Équateur** | Non autorisé (absent de la table) | Si activé : uniquement les jours ouvrables 8 h–20 h (heure de l'Équateur) ; ne pas insister après la désinscription. | Ley Orgánica de Defensa del Consumidor art. 55 |
| **Argentine, Chili, Uruguay, Rép. dominicaine et reste de l'Amérique latine** | Non autorisé (absent de la table) | Si activé : retrait ou blocage immédiat sur demande ; examiner la loi locale avant. | Loi 25.326 art. 27 (AR) ; Loi 18.331 art. 21 (UY) ; Loi 172-13 art. 71 (DO) |
| **Australie** | Non autorisé | Consentement exprès ou déduit ; interdiction d'utiliser des listes obtenues par logiciel de collecte. | Spam Act 2003 (ACMA) |
| **Nouvelle-Zélande** | Non autorisé | Non examiné en détail ; traité comme consentement préalable. | — |
| **Afrique du Sud** | Non autorisé | Une seule demande de consentement (formulaire 4) ; le silence ne vaut pas consentement. | POPIA s.69 |
| **Japon, Corée, Inde, Singapour, Chine, pays du Golfe et reste du monde** | Non autorisé | Régimes de consentement préalable ou non examinés. | — |

## 3. Ce que fait le code aujourd'hui et ce qui manque

- Aujourd'hui, `COUNTRY_RULES` autorise MX, US, CA, FR et BR ; bloque DE, AT, ES, IT, PT et GB ; tout autre pays est bloqué par défaut. La configuration du projet ne demande que MX. [[CONFIRMAR: países habilitados MX, US, CA, FR y BR; alternativa: solo MX al encender]]
- À faire dans le code (voir corrections) : horaires par pays dans la campagne, séquence d'une seule étape pour les pays de type Pérou, français pour le Québec, vérification REPEP, suppression à échéance et suppression UE à 30 jours, enregistrement des réponses « STOP »/« BAJA » dans la liste d'opposition.

## 4. Ajouter un pays

1. Examiner sa loi sur l'e-mail commercial et sur les données.
2. Rédiger sa ligne dans cette politique (statut, conditions, base).
3. L'ajouter à `COUNTRY_RULES` avec ses conditions, ainsi que sa langue et son offre dans `messages.py` et `projects.yaml`.
4. Créer sa campagne dans Instantly avec horaires et pied de page dans sa langue.
5. Mettre à jour la notice pour les prospects (base juridique et droits de ce pays).
