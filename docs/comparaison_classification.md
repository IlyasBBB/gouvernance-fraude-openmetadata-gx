# Détection automatique des données personnelles : ce que l'outil trouve seul

OpenMetadata 2.1 propose une classification automatique des données personnelles (workflow `AutoClassification`). Nous l'avons lancée le 20/12/2026 sur une copie non taguée de `operations.transactions` (schéma temporaire `essai_pii`, supprimé ensuite), avec un seuil de confiance de 80, puis comparée à notre classification manuelle (`config/catalogue/classification.yaml`).

| Colonne | Classement manuel | Détection automatique | Écart |
|---|---|---|---|
| nom_client | PII.Sensitive, Loi_09_08.DonneePersonnelle | rien | oubli |
| prenom_client | PII.Sensitive, Loi_09_08.DonneePersonnelle | rien | oubli |
| cin | PII.Sensitive, Loi_09_08.IdentifiantNational | rien | oubli |
| iban | PII.Sensitive, Loi_09_08.DonneeBancaire | rien | oubli |
| date_naissance | PII.Sensitive | PII.NonSensitive | sous-classé |
| telephone | PII.Sensitive | PII.NonSensitive | sous-classé |
| email | PII.Sensitive | PII.Sensitive | identique |
| adresse_ip | PII.Sensitive | PII.Sensitive | identique |
| id_client | PII.NonSensitive | rien | oubli |
| id_appareil | PII.NonSensitive | rien | oubli |
| pays_transaction | aucun tag PII | PII.Sensitive | faux positif |
| horodatage_transaction | aucun tag PII | PII.NonSensitive | faux positif |
| date_chargement | aucun tag PII | PII.NonSensitive | faux positif |

Sur les 10 colonnes personnelles, l'outil en repère 4, dont 2 au bon niveau. Il ne reconnaît ni le CIN marocain ni l'IBAN, qui sont pourtant les deux identifiants les plus sensibles du fichier (autorisation CNDP pour le CIN, art. 12 e de la loi 09-08). Il classe en revanche le pays de l'opération comme donnée sensible et deux dates comme données personnelles.

Nous gardons donc la classification manuelle comme référence. La détection automatique reste utile pour repérer une nouvelle colonne d'e-mail ou d'adresse IP quand un système source change, mais chaque proposition doit être validée par le Data Steward avant d'être appliquée. On remarque aussi que l'outil ne revient pas sur une colonne déjà taguée à la main : lancé sur les tables du catalogue, il n'a traité que les colonnes sans tag PII.
