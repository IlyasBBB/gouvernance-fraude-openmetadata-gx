# Fiche cas d'usage, phase 1 : scoring de la fraude sur les cartes

Version 1.0 du 21/12/2026. Rédaction : Ilyas Ben Alla. Gabarit : fiche cas d'usage du cours (p. 29), restreinte au périmètre de la phase 1.

| Rubrique | Contenu |
|---|---|
| Problème | 150 M MAD de pertes de fraude par an. Le moteur de règles bloque 40 % de la fraude et produit 250 000 alertes par an, dont plus de 9 sur 10 sont injustifiées (p. 28). Ses seuils de montant, de pays et d'horaire sont connus des fraudeurs, qui les contournent. Dans notre historique, la part bloquée (en montant) varie d'un trimestre à l'autre mais recule nettement : de 53 % à 72 % selon les trimestres de 2024, de 41 % à 49 % en 2025, puis de 27 % à 37 % en 2026. |
| Objectif de la phase 1 | Faire mieux que les règles sur les cartes, avec moins d'alertes. Critère de go du cours (p. 31) : 50 % de la fraude bloquée et des alertes en baisse. |
| Périmètre | Cartes des particuliers : achats en magasin (puce, sans contact, piste), retraits et paiements en ligne. Hors entreprises. Les virements instantanés et la banque mobile relèvent de la phase 2. |
| Durée | Pilote de 6 mois, du 01/05/2026 au 31/10/2026, en parallèle des règles (p. 29 et 31). |
| Sponsor | Directeur des risques. |
| Data Owner et propriétaire du modèle | Directeur de la monétique. Le cours confie le modèle au « métier qui l'utilise et en répond » (p. 104). |
| Chef de projet | Data Office. |
| Données nécessaires | Opérations cartes, référentiel des porteurs, appareils et réseaux des paiements en ligne, historique des fraudes confirmées (p. 29), sur 24 mois (p. 33). |
| KPI de succès | Part de la fraude bloquée (en montant), volume d'alertes, cartes bloquées à tort (p. 29 et 31). |
| Décision demandée | Mise en production du modèle sur les cartes, avec les conditions du comité IA (voir [comite_ia.md](comite_ia.md)). |

## Le besoin justifie-t-il une IA ?

C'est la question de l'étape 1 du cycle de vie (p. 105). La réponse est oui, pour trois raisons mesurées sur nos données.

1. Les règles figées s'usent. Elles bloquaient 40,4 % de la fraude (en montant) pendant les 6 mois de validation, puis seulement 28,9 % pendant le pilote, une fois que les fraudeurs ont appris à passer sous les seuils.
2. Les règles ne connaissent pas le client. Un achat de 3 000 MAD n'a pas le même sens sur une carte qui dépense 200 MAD par opération et sur une carte qui dépense 2 500 MAD. Un modèle qui apprend les habitudes de chaque carte fait cette différence, ce qu'une règle commune à 6 millions de clients ne peut pas faire.
3. Les étiquettes existent désormais. La phase 0 a produit 24 mois de fraudes confirmées et rattachées à leur opération, ce qui manquait au départ (p. 28, « pas d'apprentissage »).

Le principe « choisir le plus petit modèle suffisant » (p. 103) impose d'essayer d'abord un modèle simple. La règle est fixée avant de regarder le pilote : on garde la régression logistique si elle passe 50 % en validation et si un modèle plus riche (gradient boosting) gagne moins de 3 points. En validation, la logistique bloque 57,6 % de la fraude et le boosting 74,3 %. L'écart de 16,7 points justifie le boosting. Le pilote le confirme ensuite : la logistique y tombe à 49,5 %, sous le seuil.

## Ce que la phase 1 ne traite pas

Le cours (p. 28) liste cinq limites du dispositif actuel. La phase 1 en traite trois : les règles figées, les faux positifs et l'absence d'apprentissage. Les deux autres sont renvoyées à la phase 2 :

- la détection trop tardive sur les virements instantanés, qui demande un scoring avant le départ des fonds sur un autre canal ;
- les silos entre cartes, virements et mobile, qui demandent de rapprocher le même client entre canaux (le CIN pseudonymisé de la phase 0 le permet).
