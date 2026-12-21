# Fiche cas d'usage, phase 2 : virements instantanés et banque mobile

Version 1.0 du 21/12/2026. Rédaction : Ilyas Ben Alla. Gabarit : fiche cas d'usage du cours (p. 29), appliquée au périmètre de la phase 2 de la feuille de route (p. 31, « mois 10 à 18, déploiement »).

| Rubrique | Contenu |
|---|---|
| Problème | Deux des cinq limites du dispositif actuel (p. 28) restent ouvertes après la phase 1. La détection est trop tardive : sur un virement instantané, l'alerte du moteur de règles arrive après le départ des fonds. Les données sont en silos : cartes, virements et banque mobile ne sont pas croisés pour un même client. Sur nos six derniers mois, le moteur a levé 523 alertes sur les virements, toutes après l'exécution, et n'a empêché aucune perte sur ces canaux. |
| Objectif de la phase 2 | Étendre le scoring aux virements instantanés et à la banque mobile, avec une décision prise avant l'exécution. Critère de go du cours (p. 31) : 60 % de la fraude bloquée, tous canaux confondus. |
| Périmètre | Virements instantanés et paiements mobiles des particuliers, plus le journal de sécurité de la banque mobile. Les cartes restent scorées par le modèle de la phase 1, mis en production en version 1.1 ([levee_conditions.md](levee_conditions.md)). |
| Durée | Mois 10 à 18 de la feuille de route. Dans le projet : les six derniers mois de l'historique (01/05/2026 au 31/10/2026) rejoués opération par opération, sur les trois canaux. |
| Sponsor | Directeur des risques. |
| Data Owner et propriétaire du modèle | Directeur de la monétique pour les données ; le même directeur répond du modèle des nouveaux canaux (p. 104). |
| Chef de projet | Data Office. |
| Données nécessaires | Virements et paiements mobiles (263 788 lignes reçues), journal de sécurité de la banque mobile (30 700 événements), IBAN des comptes, fraudes confirmées (696), et les données cartes de la phase 1 pour les mêmes 3 000 clients. |
| KPI de succès | Les quatre KPI du tableau de bord COMEX à 18 mois (p. 31) : 60 % de fraude bloquée, 120 M MAD de pertes par an, 175 000 alertes par an, cartes bloquées à tort en baisse de 30 %. |
| Décision demandée | Mise en service du modèle des nouveaux canaux, avec les conditions du comité IA ([comite_ia.md](comite_ia.md)). |

## Pourquoi un modèle, et pourquoi avant l'exécution

Un virement instantané part en quelques secondes et ne se rappelle pas. Une alerte levée après coup sert à l'enquête, pas à protéger le client : c'est ce qui se passe aujourd'hui sur 100 % des alertes de nos virements. La seule décision utile est donc prise pendant l'autorisation : exécuter le virement, ou le retenir le temps de joindre le client. Cela impose un score calculé en temps réel. Nous avons fixé un budget de 100 ms au 99e centile ; le modèle retenu répond en une dizaine de millisecondes.

Les règles ne voient pas non plus ce qui se passe autour du virement. Dans nos fraudes, le schéma le plus coûteux est la prise de contrôle de compte : le fraudeur enrôle son téléphone, ajoute un bénéficiaire, puis vide le compte vers un compte mule. Chacune de ces étapes est banale prise seule. Leur enchaînement en quelques heures ne l'est pas, mais il est réparti entre deux systèmes : le journal de la banque mobile et le système de paiement. C'est la limite « silos » du cours, et c'est elle que la phase 2 lève.

## Ce que la phase 2 apporte de nouveau

1. **Deux sources gouvernées de plus.** Mêmes règles que les phases 0 et 1 : dépôt brut, remédiation, quarantaine, porte qualité Great Expectations publiée dans OpenMetadata, seuil de 98 %.
2. **Une vue 360 du client sans lever le pseudonyme.** Les trois canaux sont rapprochés par la même clé HMAC que la phase 0 (`ia.v_pont_cartes_clients`). La règle qualité S1 vérifie que chaque opération retrouve son client : 100 %.
3. **Huit variables croisées.** Temps écoulé depuis l'enrôlement d'un appareil, l'ajout d'un bénéficiaire, un changement de plafond ou de numéro, un échec de connexion ; fraude ou alerte récente sur la carte du même client ; bénéficiaire déjà reconnu comme compte mule dans la fraude d'un autre client.
4. **Une décision avant l'exécution**, journalisée avec ses raisons dans `ia.scores_deploiement`.

## Ce que la phase 2 ne traite pas

- Les entreprises et les virements de masse, hors du périmètre des particuliers fixé au départ.
- L'exploitation au-delà du mois 18, où s'arrête la feuille de route du cours : supervision continue et réentraînement régulier. Nos contrôles de dérive mensuels en posent la base, sans plus.
