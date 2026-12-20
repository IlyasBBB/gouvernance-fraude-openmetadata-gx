# Règle de pseudonymisation des transactions envoyées au prestataire

Version 1.0 du 20/12/2026. Rédaction : Ilyas Ben Alla (Data Steward fraude). Validation attendue : DPO et RSSI, comme le prévoit le plan des prérequis du cours (p. 33).

## Pourquoi cette règle

La banque veut confier à un prestataire externe la construction d'un modèle de détection de fraude. Le fichier de transactions contient le nom, le prénom, le CIN, la date de naissance, le téléphone, l'e-mail, l'IBAN et l'adresse IP de chaque client. Lors du projet décrit dans le cours, les équipes se reposaient sans cesse la même question : qu'a-t-on le droit d'envoyer, et sous quelle forme ? Ce document y répond colonne par colonne, une fois pour toutes.

La règle est appliquée dans la base par la vue `prestataire.v_transactions_pseudonymisees`. Le prestataire n'a accès qu'à cette vue, jamais aux tables `depot` ni `operations`.

## Ce que dit le droit marocain

- Loi 09-08, article 4 : un traitement de données personnelles suppose le consentement de la personne ou une base légale. Le contrat bancaire couvre la lutte contre la fraude, pas la remise des données en clair à un tiers.
- Loi 09-08, article 12, alinéa e : tout traitement qui comporte le numéro de la carte d'identité nationale demande une autorisation préalable de la CNDP. Ne pas transmettre le CIN en clair réduit le périmètre de la demande.
- Transfert à un prestataire (cours p. 83) : la simple consultation des données par un prestataire situé à l'étranger est un transfert. Si le prestataire est hors du Maroc, une autorisation de transfert s'ajoute.
- Loi 05-20, article 11 : les données sensibles d'une entité d'importance vitale (le secteur financier en fait partie) restent hébergées sur le territoire national. La vue est donc servie depuis la base de la banque ; le prestataire s'y connecte, il ne reçoit pas de copie.

Une donnée pseudonymisée reste une donnée personnelle au sens de la loi 09-08, car la banque garde la clé qui permet de revenir à la personne. La pseudonymisation diminue le risque en cas de fuite chez le prestataire. Elle ne dispense pas de déclarer le traitement à la CNDP.

## Règle colonne par colonne

Les méthodes reprennent celles présentées dans le cours (p. 77).

| Colonne source | Méthode | Colonne dans la vue | Exemple avant | Exemple après | Raison |
|---|---|---|---|---|---|
| nom_client, prenom_client | Suppression | (absente) | Benjelloun Salma | | Le modèle n'a aucun besoin du nom. |
| cin | Pseudonyme HMAC-SHA256 avec clé secrète, 16 caractères | cin_pseudo | BK482913 | 7c1e…a94f | Permet de relier les opérations d'un même client sans révéler le CIN. |
| id_client | Pseudonyme HMAC-SHA256 | client_pseudo | CLI0000452 | 0d93…11be | L'identifiant interne suffit à retrouver le client dans le SI de la banque. |
| date_naissance | Intervalle de 10 ans | tranche_age | 1988-06-02 | 30-39 | L'âge compte pour le risque, la date exacte non. |
| telephone | Suppression | (absente) | +212661234567 | | Inutile pour le modèle. |
| email | Suppression | (absente) | s.benjelloun@exemple.ma | | Inutile pour le modèle. |
| iban | Masquage partiel : on garde le code banque, le reste est remplacé par un pseudonyme du compte | code_banque, compte_pseudo | MA64007780000…31 | 007, 5be2…c07a | La banque du compte débité est un signal de fraude ; le numéro de compte ne l'est pas. |
| adresse_ip | Troncature au /24 | reseau_ip | 196.200.14.87 | 196.200.14.0 | Le réseau d'origine aide à repérer une connexion inhabituelle sans désigner une machine. |
| id_appareil | Pseudonyme HMAC-SHA256 | appareil_pseudo | DEV-7f3a19c2 | 41aa…e0d3 | Un nouvel appareil est un signal de fraude ; il faut pouvoir comparer, pas lire. |
| montant, devise, horodatage, canal, type d'opération, statut, MCC, commerçant, ville, pays, score du moteur, alerte | Conservées | mêmes noms | | | Ce sont les variables du modèle. Aucune ne désigne seule une personne. |

Les pseudonymes sont stables : un même CIN donne toujours le même `cin_pseudo`. Le prestataire peut donc suivre l'historique d'un client sans savoir qui il est.

## La clé secrète

Le HMAC sans clé serait cassable : il suffirait de calculer le hachage de tous les CIN possibles. La clé empêche ce calcul.

- Dans le projet, la clé est la variable `PSEUDO_HMAC_KEY` du fichier `.env`, qui n'est jamais versionné.
- En production, elle serait gardée dans un coffre de secrets dont seuls le DPO et le RSSI ont l'accès.
- Le prestataire ne la reçoit jamais.
- Changer la clé change tous les pseudonymes. On ne la change donc qu'en cas de fuite, et on renvoie alors un jeu complet.

## Ce que le prestataire peut faire et ne peut pas faire

Il peut lire la vue pseudonymisée, entraîner et tester des modèles dessus, et rendre des scores rattachés à `id_transaction`. La banque fait elle-même le lien avec le client.

Il ne peut pas copier les données hors de l'environnement de la banque, tenter de retrouver l'identité d'un client, croiser la vue avec une autre source de données personnelles, ni conserver les données après la fin du contrat.

## Contrôles

La règle est vérifiée par des tests automatiques (`tests/test_pseudonymisation.py`) :

1. aucune valeur de CIN, de nom, d'IBAN complet, de téléphone ou d'e-mail de la table source ne se retrouve dans la vue ;
2. un même client garde le même pseudonyme sur toutes ses opérations ;
3. le k-anonymat de la vue est calculé sur le couple ville et tranche d'âge : chaque combinaison doit regrouper au moins k clients. La valeur obtenue est reportée dans le README.
