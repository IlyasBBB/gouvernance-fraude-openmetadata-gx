# Fiche modèle : scoring de la fraude sur les cartes (version scoring-cartes-1.0)

Version 1.0 du 21/12/2026. Étape 4 du cycle de vie (cours p. 105) : « Le modèle est-il fiable et robuste ? ». Le livrable attendu est une fiche modèle accompagnée de tests d'attaque. Le modèle est déclaré dans OpenMetadata (service `registre_ia_banque`, modèle `scoring_fraude_cartes`).

## 1. Identité

| Rubrique | Contenu |
|---|---|
| Usage prévu | Donner, en temps réel, une probabilité de fraude à chaque opération carte d'un particulier. Au-dessus du seuil, l'opération est refusée et part en alerte chez un analyste. |
| Usages interdits | Crédit, tarification, marketing, toute décision sur un client autre que le blocage d'une opération suspecte (voir l'analyse d'impact). |
| Propriétaire | Directeur de la monétique (le métier qui l'utilise et en répond, p. 104) |
| Algorithme | `HistGradientBoostingClassifier` de scikit-learn 1.6.1 : 300 itérations, taux d'apprentissage 0,05, 31 feuilles au plus, 40 exemples au moins par feuille |
| Seuil d'alerte | 0,0524 |
| Données | `ia.v_entrainement_cartes`, 18 mois d'entraînement (voir [fiche_donnees.md](fiche_donnees.md)) |
| Fichier | `livrables/phase1/modele_scoring_cartes.joblib` |
| Code | `src/phase1/modele.py` (entraînement, seuil), `src/phase1/controles_ia.py` (contrôles), `src/phase1/pilote.py` (bout en bout) |

## 2. Trois candidats, une règle de choix

Les trois candidats sont jugés sur la même période de validation (6 mois, 256 fraudes). Pour chacun, le seuil minimise le coût total, c'est-à-dire les pertes plus 120 MAD par alerte traitée (p. 30), sans dépasser un budget de 1 298 alertes. Ce budget correspond à la baisse visée par le tableau de bord du cours (250 000 → 210 000 alertes par an, soit −16 %).

| Validation | Règles actuelles | Régression logistique | Gradient boosting |
|---|---|---|---|
| Fraude bloquée (montant) | 40,4 % | 57,6 % | 74,3 % |
| Fraude bloquée (nombre) | 17,6 % | 35,9 % | 55,1 % |
| Alertes | 1 546 | 703 | 363 |
| Précision des alertes | 2,9 % | 13,1 % | 38,8 % |
| AUC ROC | | 0,915 | 0,956 |
| Précision moyenne | | 0,079 | 0,383 |

Règle de sobriété (p. 103, « choisir le plus petit modèle suffisant »), fixée avant le pilote : on garde la régression logistique si elle passe le critère de 50 % en validation et que le boosting gagne moins de 3 points. En validation, la logistique passe (57,6 %) mais le boosting gagne 16,7 points : il est retenu. Le pilote confirme ce choix après coup, la logistique y tombant à 49,5 %, sous le seuil. Entraîner les deux modèles prend moins d'une minute sur le processeur d'un ordinateur portable, et le modèle retenu pèse 663 Ko.

## 3. Résultats au pilote (6 mois jamais vus, en parallèle des règles)

Pendant le pilote, seul le moteur de règles décide. Les colonnes « modèle » donnent ce qui se serait passé si le modèle avait décidé à sa place, sur les mêmes opérations : fraudes bloquées, pertes, alertes, cartes bloquées à tort.

![Comparaison au pilote](../../livrables/phase1/figures/p1_comparaison_pilote.png)

| Pilote | Règles actuelles | Modèle retenu |
|---|---|---|
| Fraude bloquée (montant) | 28,9 % | 69,8 % |
| Fraude bloquée (nombre) | 12,0 % | 55,1 % |
| Pertes | 223 529 MAD | 95 030 MAD |
| Alertes | 1 528 | 360 |
| Précision des alertes | 2,2 % | 43,3 % |
| Cartes bloquées à tort | 970 | 186 |

Par type de fraude (nombre d'opérations bloquées) :

| Type | Fraudes | Règles | Modèle |
|---|---|---|---|
| Fractionnement en ligne | 159 | 4 | 88 |
| Fraude en ligne | 59 | 18 | 43 |
| Carte volée | 48 | 1 | 9 |
| Contrefaçon (piste) | 17 | 11 | 16 |

Le point faible du modèle est la carte volée utilisée avec son code, pour des montants proches des habitudes du client. Seules 9 de ces 48 opérations sont bloquées.

## 4. Transparence : pourquoi le modèle alerte

Au niveau global, on mesure l'importance d'une variable en la brouillant sur la validation : plus la précision du modèle baisse, plus la variable compte.

![Importance des variables](../../livrables/phase1/figures/p1_importance_variables.png)

Les deux premières variables sont le temps écoulé depuis l'opération précédente et l'écart au montant habituel de la carte. Le modèle s'appuie donc sur le comportement de la carte, ce qu'aucune règle commune ne peut faire.

Au niveau de chaque alerte, l'analyste voit les trois variables qui ont le plus poussé le score. La méthode est une occultation : on remet chaque variable à sa valeur habituelle et on regarde de combien le score baisse. Ces raisons sont écrites dans `ia.scores_pilote`. Trois exemples du pilote, toutes des fraudes confirmées :

| Opération | Score | Montant | Raisons affichées à l'analyste |
|---|---|---|---|
| OC2026100271158 | 0,94 | 3 400 MAD, piste | montant rapporté à la médiane passée de la carte (−0,83) ; montant des 24 h (−0,25) ; lecture de la piste (−0,15) |
| OC2026060241811 | 0,93 | 4 618 MAD, en ligne | temps depuis l'opération précédente (−0,58) ; montant des 24 h (−0,33) ; type de commerce jamais vu (−0,07) |
| OC2026070252517 | 0,92 | 25 MAD, en ligne | appareil jamais vu (−0,92) ; réseau jamais vu (−0,88) ; montant rapporté à la médiane passée (−0,47) |

Le troisième exemple est un achat test de 25 MAD, que les règles ne pouvaient pas voir. Le modèle le bloque parce que l'appareil et le réseau sont nouveaux pour cette carte.

## 5. Équité (principe 5, p. 103)

![Équité](../../livrables/phase1/figures/p1_equite.png)

On mesure le taux de cartes bloquées à tort par tranche d'âge et par région, dans les groupes d'au moins 100 cartes actives. Le plus fort écart est Fès-Meknès, à 1,22 fois le taux moyen (7,8 % contre 6,4 %). Le garde-fou est fixé à 1,5. En points, le modèle resserre les écarts : 2,7 points entre le groupe le plus et le moins touché, contre 6 avec les règles. En proportion, le pire groupe est un peu plus loin de la moyenne qu'avec les règles (1,22 contre 1,09), parce que la moyenne elle-même est cinq fois plus basse. Avec les règles, de 30 % à 40 % des cartes de chaque groupe subissaient au moins un refus injustifié en 6 mois ; avec le modèle, de 5 % à 8 %.

## 6. Robustesse : tests d'attaque (principe 2, p. 103)

On modifie les fraudes du pilote comme le ferait un fraudeur qui connaît le modèle, sans changer ni le modèle ni le seuil.

![Robustesse](../../livrables/phase1/figures/p1_robustesse.png)

| Test | Fraude bloquée (montant) | Perte |
|---|---|---|
| T0 pilote tel quel | 69,8 % | |
| T1 chaque achat découpé sous 1 000 MAD | 43,9 % | −25,9 points |
| T2 fraudeur patient, une opération par jour | 58,3 % | −11,5 points |
| T3 imitation complète des habitudes du client (pire cas) | 22,6 % | −47,2 points |
| T4 panne de la donnée appareil et réseau | 58,3 % | −11,5 points |

Le garde-fou demandait au plus 15 points de perte sur les attaques réalistes T1 et T2. T2 passe, T1 non : un fraudeur qui découpe ses achats sous 1 000 MAD fait retomber le modèle sous les 50 %. C'est la condition principale du comité IA (voir [comite_ia.md](comite_ia.md)). T3 est un pire cas théorique : un fraudeur qui reproduit exactement les habitudes de la victime échappe à tout système fondé sur le comportement. Seul un second facteur d'authentification le contre.

## 7. Notice pour l'analyste fraude

- Une alerte du modèle n'est pas une fraude. Au pilote, 43 % des alertes en étaient une, contre 2 % avec les règles.
- Commencer par lire les trois raisons. Si elles tiennent à la nouveauté (appareil, réseau, pays), appeler le client. Si elles tiennent à la vitesse (plusieurs opérations rapprochées), regarder les opérations des dernières 24 h.
- L'analyste peut toujours débloquer la carte. Sa décision est enregistrée et sert au réentraînement suivant.

## 8. Limites

- Données simulées. Les chiffres prouvent la méthode, pas le résultat sur une vraie banque.
- Modèle figé pendant 6 mois : il n'apprend pas les nouvelles méthodes des fraudeurs sans réentraînement.
- Les raisons par alerte décrivent ce qui a fait monter le score. Ce n'est pas une explication causale de la fraude.
