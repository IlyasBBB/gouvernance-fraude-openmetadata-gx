# Levée des conditions de la phase 1 et mise en production du scoring des cartes

Compte rendu du comité IA du 21/12/2026. Le cours prévoit pour la phase 1 un « modèle de scoring en parallèle des règles, **puis en production** » (p. 31). Le comité de fin de pilote avait rendu un GO sous conditions ([../phase1/comite_ia.md](../phase1/comite_ia.md)). Ce document vérifie chaque condition avant la mise en production, qui ouvre la phase 2. Les chiffres viennent de `livrables/phase2/conditions_phase1.json`, produit par `python src/phase2/conditions_phase1.py`.

## C1. Réentraîner contre le fractionnement

Critère fixé par le comité : le test d'attaque T1 (chaque achat découpé sous 1 000 MAD) doit faire perdre au plus 15 points de fraude bloquée.

Ce qui a été fait :

- trois variables de cumul sur 7 jours ont été ajoutées ([config/phase2/variables_v11.yaml](../../config/phase2/variables_v11.yaml)) : nombre d'opérations, montant dépensé, et cumul rapporté au montant habituel de la carte. Un fraudeur qui découpe ses achats garde un cumul élevé, même si chaque achat est petit ;
- l'entraînement a été complété par 284 copies fractionnées des fraudes connues de la période d'entraînement. La validation et le pilote n'ont pas été touchés ;
- le seuil a été choisi sur la validation, avec la même règle (coût minimal sous budget d'alertes) et le même budget qu'en phase 1.

| Pilote (01/05 au 31/10/2026) | v1.0 | v1.1 |
|---|---|---|
| Fraude bloquée (montant) | 69,8 % | 67,5 % |
| Fraude bloquée (nombre) | 55,1 % | 55,1 % |
| Alertes | 360 | 333 |
| Précision des alertes | 43,3 % | 46,8 % |
| Cartes bloquées à tort | 186 | 159 |

| Test d'attaque | v1.0 | v1.1 |
|---|---|---|
| T1 montants découpés sous 1 000 MAD | 43,9 % (−25,9 points) | 53,8 % (−13,7 points) |
| T2 fraudeur patient | 58,3 % (−11,5 points) | 58,9 % (−8,6 points) |
| T3 imitation complète des habitudes | 22,6 % | 42,0 % |
| T4 panne de la donnée appareil | 58,3 % | 56,3 % |

La condition est levée : le test T1 ne fait plus perdre que 13,7 points, et la détection reste au-dessus de 50 % sous les attaques réalistes T1, T2 et T4 (le pire cas T3, imitation complète, donne 42,0 %). La v1.1 bloque 2,3 points de moins en montant sur le pilote tel quel, mais avec moins d'alertes et 27 clients honnêtes de moins bloqués à tort. L'écart d'équité le plus fort passe de 1,22 à 1,25 fois la moyenne, toujours sous le garde-fou de 1,5.

## C2. Autorisation de profilage auprès de la CNDP

Le dossier est rédigé ([dossier_cndp.md](dossier_cndp.md)) et prêt à être déposé par le DPO. La mise en production réelle reste suspendue à l'accusé de réception ; dans ce projet, le dépôt ne peut pas être fait. C'est une limite assumée, reprise par le comité IA de la phase 2 (condition C6, [comite_ia.md](comite_ia.md)).

## C3. Règle de cumul en attendant C1

La règle prévue pour couvrir la période avant le réentraînement : alerte si le montant dépensé avec la carte sur 24 heures dépasse cinq fois son montant habituel et 3 000 MAD. C1 étant levée, la règle n'est pas activée ; elle reste écrite comme solution de repli si la v1.1 devait être retirée.

## C4. Formation des analystes

La notice ([notice_analystes.md](notice_analystes.md)) explique comment lire les trois raisons affichées pour chaque alerte et quoi faire selon leur nature. Elle sert de support à une séance de formation d'une heure.

## Décision

**GO pour la mise en production du modèle cartes v1.1** (`scoring-cartes-1.1`), qui remplace la v1.0 dans le registre des systèmes d'IA. Le moteur de règles reste installé comme solution de repli. Le suivi mensuel de la phase 1 continue sur la v1.1, avec les mêmes seuils d'analyse et d'arrêt.
