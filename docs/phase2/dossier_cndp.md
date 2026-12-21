# Dossier de demande d'autorisation à la CNDP : scoring de la fraude aux paiements

Version 1.0 du 21/12/2026, préparée pour le DPO (condition C2 du comité IA). Le cours rappelle que le scoring de fraude est « un profilage soumis à la loi 09-08 et à l'autorisation de la CNDP » (p. 30) et que tout modèle entraîné sur des données de clients est concerné (p. 109). Ce document rassemble ce que la demande doit décrire. Il ne remplace pas le formulaire officiel de la CNDP, que le DPO remplit à partir de ces éléments.

## 1. Le traitement

| Rubrique | Contenu |
|---|---|
| Responsable du traitement | La banque (Direction des risques, sponsor du projet) |
| Propriétaire du modèle | Directeur de la monétique |
| Finalité unique | Détecter en temps réel les opérations frauduleuses sur les cartes, les virements instantanés et la banque mobile des clients particuliers, pour bloquer ou retenir l'opération avant le débit |
| Finalités exclues | Octroi de crédit, tarification, marketing, toute décision sur le client autre que le blocage ou la retenue d'une opération |
| Personnes concernées | Clients particuliers porteurs de carte ou utilisateurs de la banque mobile |
| Base légale | Exécution du contrat bancaire et intérêt légitime de la banque à protéger ses clients contre la fraude |

## 2. Les données

| Catégorie | Données | Forme dans le modèle |
|---|---|---|
| Opérations | montant, date, commerçant et type de commerce, lieu, mode de saisie, canal | en clair, nécessaires au scoring |
| Identifiants | numéro de carte, identifiant client, IBAN, CIN | pseudonymes HMAC-SHA256, clé gardée hors du catalogue ; le CIN n'est jamais lu par le modèle |
| Appareil et connexion | identifiant d'appareil, adresse IP, connexions à la banque mobile | pseudonyme pour l'appareil, IP réduite au réseau |
| Bénéficiaires de virement | IBAN du bénéficiaire | pseudonyme |
| Exclues du modèle | nom, prénom, date de naissance, adresse, téléphone, e-mail, ville de résidence | absentes de la vue d'entraînement |

L'âge (en tranche de 15 ans) et la région servent uniquement à mesurer l'équité des décisions et ne sont jamais donnés au modèle.

## 3. Points qui demandent l'autorisation préalable (loi 09-08, art. 12)

- **Profilage automatisé** des clients à partir de leurs habitudes de paiement.
- **Interconnexion de fichiers** : en phase 2, les opérations de carte, de virement et de banque mobile d'un même client sont rapprochées par un pseudonyme commun. Ce rapprochement sert seulement à détecter la fraude.
- **CIN** : présent dans les systèmes sources, il n'entre pas dans le modèle ; la demande le précise pour réduire son périmètre.

## 4. Destinataires, hébergement et transferts

Les données restent dans la base de la banque, au Maroc (loi 05-20, art. 11). Aucun transfert à l'étranger. Le prestataire éventuel n'accède qu'à des vues pseudonymisées, sans copie. Les analystes fraude voient l'opération alertée et les raisons de l'alerte.

## 5. Durées de conservation

| Données | Durée proposée |
|---|---|
| Opérations et étiquettes de fraude utilisées pour l'entraînement | 24 mois glissants (le cours demande 24 mois d'historique étiqueté, p. 33) |
| Journal des décisions du modèle | 5 ans, pour le contrôle interne et les audits de Bank Al-Maghrib |
| Scores des opérations non alertées | 3 mois |

## 6. Droits et information des personnes

- Les conditions générales de la carte et de la banque mobile informent le client que ses opérations sont analysées par un traitement automatisé contre la fraude.
- Un blocage ou une retenue peut toujours être levé par un analyste ; le client est prévenu et peut appeler la banque.
- Droits d'accès, de rectification et d'opposition exercés auprès du DPO. L'opposition au scoring ne peut pas désactiver la protection contre la fraude, mais elle donne droit à une revue humaine de chaque décision qui concerne le client.

## 7. Sécurité

Pseudonymisation HMAC avec clé hors catalogue, rôles PostgreSQL séparés (l'équipe IA ne lit que les vues pseudonymisées), classification des tables dans le catalogue, journal de chaque décision, revue humaine des blocages.

## 8. Pièces jointes

[Analyse d'impact de la phase 1](../phase1/analyse_impact.md), [analyse d'impact de la phase 2](analyse_impact.md), [fiche des données](../phase1/fiche_donnees.md), [fiche modèle](../phase1/fiche_modele.md), [règle de pseudonymisation](../regle_pseudonymisation.md).
