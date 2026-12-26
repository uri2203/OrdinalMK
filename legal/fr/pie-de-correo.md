# Pied de page légal des e-mails — prospection B2B (français)

**Version :** 3.0 · **Dernière mise à jour :** 25 décembre 2026 · **En vigueur :** à compter de sa publication

Il figure à la fin de chaque e-mail de la campagne Instantly, identique pour tous les contacts, afin qu'il ne manque jamais. OrdinalMK ne remplit que l'objet et le paragraphe d'ouverture (qui indique déjà l'origine de la donnée).

**Variables :**
- `{{origen_dato}}` : variable qu'OrdinalMK envoie à Instantly (par exemple « votre site web » ou « un annuaire public »).
- `{ENLACE_DE_BAJA}` : le lien de désinscription en un clic inséré par Instantly. La campagne doit aussi activer l'en-tête List-Unsubscribe en un clic et l'option « arrêter en cas de réponse ».

## Version France

```
--
Edgar Apolonio Aguilera · TuIAlista
Calle Malitzin, Mz. 10, Lt. 23, Col. Tepeaca, C.P. 01550, Álvaro Obregón, Mexico, Mexique [[CONFIRMAR: por defecto el domicilio fiscal ya publicado; alternativa: apartado postal u oficina virtual registrada a su nombre]]
privacidad@tuialista.com

Ceci est un message commercial. Nous vous écrivons parce que votre adresse e-mail professionnelle figure sur {{origen_dato}} et que notre logiciel est lié à votre activité.
Vous pouvez vous y opposer à tout moment : cliquez ici {ENLACE_DE_BAJA} ou répondez « STOP ». Nous ne vous écrirons plus.
Notice d'information pour les contacts professionnels (origine des données, finalités, vos droits) : [[POR COMPLETAR: URL del aviso para prospectos]]
```

## Version Québec (et Canada francophone)

À utiliser pour tout destinataire au Québec. Uniquement des adresses dont la publication bien en vue est prouvée (URL + texte daté).

```
--
Edgar Apolonio Aguilera · TuIAlista
Calle Malitzin, Mz. 10, Lt. 23, Col. Tepeaca, C.P. 01550, Álvaro Obregón, Mexico, Mexique [[CONFIRMAR: por defecto el domicilio fiscal ya publicado; alternativa: apartado postal u oficina virtual registrada a su nombre]]
privacidad@tuialista.com

Ceci est un message commercial. Nous vous écrivons parce que votre adresse courriel professionnelle est publiée sur {{origen_dato}}, sans mention refusant les messages commerciaux, et que notre logiciel est lié à vos fonctions.
Pour ne plus recevoir de courriels : cliquez ici {ENLACE_DE_BAJA} ou répondez « STOP ». Nous ne vous écrirons plus.
Avis de confidentialité pour les contacts professionnels : [[POR COMPLETAR: URL del aviso para prospectos]]
```

## Pourquoi chaque ligne

| Ligne | Exigée par |
|---|---|
| Nom de l'expéditeur et marque | Identité de l'expéditeur (CNIL ; LCAP / CASL, identification) |
| Adresse postale | LCAP / CASL (coordonnées) ; CAN-SPAM pour les envois vers les États-Unis |
| E-mail de contact | Moyen d'exercer ses droits (RGPD ; LCAP / CASL, coordonnées) |
| « Ceci est un message commercial » | Transparence ; ne pas tromper sur la nature du message |
| Raison de l'envoi et origine de la donnée | RGPD art. 14 (source) ; CNIL B2B (lien avec l'activité) ; LCAP / CASL (publication bien en vue et lien avec les fonctions) |
| Désinscription en un clic et par réponse | RGPD art. 21 (opposition) ; CNIL ; LCAP / CASL (lien actif 60 jours, 10 jours ouvrables) ; exigences de Gmail (RFC 8058) et d'Instantly |
| Lien vers la notice | RGPD art. 14 ; transparence |
| Français au Québec | Charte de la langue française |
