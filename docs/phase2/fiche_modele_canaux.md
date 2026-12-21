# Fiche modèle : scoring de la fraude sur les virements instantanés et la banque mobile (scoring-canaux-1.0)

Version 1.0 du 21/12/2026. Étape 4 du cycle de vie (cours p. 105). Le modèle est déclaré dans OpenMetadata (service `registre_ia_banque`, modèle `scoring_fraude_canaux`), avec ses 21 variables reliées aux colonnes qui les calculent. Tous les chiffres viennent de `livrables/phase2/resultats_deploiement.json`, produit par `python src/phase2/deploiement.py`.

## 1. Identité

| Rubrique | Contenu |
|---|---|
| Usage prévu | Donner une probabilité de fraude à chaque virement instantané et à chaque paiement mobile d'un particulier, **avant son exécution**. Au-dessus du seuil, l'opération est retenue et le client est rappelé. |
| Usages interdits | Crédit, tarification, marketing, toute décision sur un client autre que la retenue d'une opération suspecte ([analyse_impact.md](analyse_impact.md)). |
| Propriétaire | Directeur de la monétique |
| Algorithme | `HistGradientBoostingClassifier` de scikit-learn 1.6.1, mêmes réglages que le modèle cartes |
| Seuil | 0,0317 |
| Données | `ia.v_entrainement_canaux`, `ia.v_evenements_mobile`, `ia.v_entrainement_cartes` reliée par `ia.v_pont_cartes_clients` |
| Fichier | `livrables/phase2/modele_scoring_canaux.joblib` |
| Code | `src/phase2/variables_canaux.py` (variables), `src/phase2/deploiement.py` (bout en bout) |

## 2. Données et périodes

Mêmes découpes que la phase 1 : six mois de chauffe pour que chaque client ait un passé, dix-huit mois d'entraînement, six mois de validation, puis les six derniers mois rejoués. Les étiquettes d'entraînement sont celles qui étaient confirmées à la fin de la période (maturité des étiquettes, comme en phase 1).

| Période | Opérations | Fraudes | Montant fraudé |
|---|---|---|---|
| Entraînement | 131 664 | 358 | 4 768 984,62 MAD |
| Validation | 42 860 | 167 | 1 784 563,71 MAD |
| Six derniers mois | 43 921 | 166 | 1 464 116,96 MAD |

## 3. Variables

Treize variables décrivent l'opération sur son propre canal : montant, montant rapporté à la médiane passée du client, heure, vitesse sur une heure et vingt-quatre heures, bénéficiaire, appareil et réseau jamais vus. Huit variables croisent les silos :

- temps écoulé depuis l'enrôlement d'un appareil, l'ajout d'un bénéficiaire, un changement de plafond, un changement de numéro, un échec de connexion (journal de la banque mobile) ;
- temps écoulé depuis une fraude confirmée ou une alerte sur la carte du même client (pont carte vers client) ;
- bénéficiaire déjà reconnu comme compte mule dans une fraude confirmée **avant** l'opération.

Une information n'est utilisée que si elle existait au moment de l'opération. Par exemple, un compte mule n'est connu qu'à partir de la date de confirmation de la première fraude vers lui.

## 4. Trois candidats, une règle de choix

Seuil choisi pour chaque candidat sur la validation : coût minimal (pertes plus 120 MAD par alerte, p. 30) sous un budget de 1 083 alertes. Ce budget applique aux nouveaux canaux la baisse visée au mois 18 (de 250 000 à 175 000 alertes par an, p. 31).

| Validation | Règles actuelles | Régression logistique | Gradient boosting | Boosting sans variables croisées |
|---|---|---|---|---|
| Fraude retenue avant exécution (montant) | 0,0 % | 96,0 % | 98,5 % | 86,5 % |
| Fraude retenue (nombre) | 0,0 % | 83,2 % | 85,6 % | 70,7 % |
| Alertes | 0 avant exécution | 930 | 300 | 289 |
| Précision des alertes | | 14,9 % | 47,7 % | 40,8 % |
| Clients retenus à tort | | 551 | 142 | 157 |
| AUC ROC | | 0,987 | 0,991 | 0,987 |

En phase 1, la règle de sobriété (p. 103) gardait la régression logistique si elle passait le seuil du cours et si le boosting gagnait moins de 3 points. Appliquée telle quelle, elle aurait retenu ici la logistique (2,5 points d'écart), qui émet pourtant trois fois plus d'alertes et retient à tort quatre fois plus de clients. Nous avons donc complété la règle avant de regarder les six derniers mois : le modèle simple doit aussi rester sous 1,2 fois les alertes du boosting. Ce n'est pas le cas (930 contre 300). Le boosting est retenu.

## 5. Résultats sur les six derniers mois

![Fraude bloquée par canal](../../livrables/phase2/figures/p2_tous_canaux.png)

| Six derniers mois | Règles actuelles | Modèle |
|---|---|---|
| Fraude retenue avant exécution (montant) | 0,0 % | 94,8 % |
| Virements instantanés | 0,0 % | 95,6 % |
| Paiements mobiles | 0,0 % | 73,8 % |
| Pertes | 1 464 116,96 MAD | 76 742,71 MAD |
| Alertes | 523, toutes après l'exécution | 298, avant l'exécution |
| Précision des alertes | | 45,3 % |
| Clients retenus à tort | | 152 |

Par type de fraude : 56 prises de contrôle de compte retenues sur 56, 37 manipulations sur 43, 42 vols de téléphone sur 67. Le vol de téléphone reste le point faible : le voleur paie de petites sommes chez des commerçants, depuis l'appareil habituel du client.

## 6. Ce que rapporte la levée des silos

À nombre d'alertes presque égal (287 contre 298), le même boosting privé des huit variables croisées retient 84,2 % de la fraude au lieu de 94,8 %. Les pertes triplent : 231 359,13 MAD au lieu de 76 742,71 MAD.

![Avec et sans variables croisées](../../livrables/phase2/figures/p2_silos.png)

Les deux variables les plus importantes viennent de la banque mobile : le temps depuis l'ajout d'un bénéficiaire et le temps depuis l'enrôlement d'un appareil. Le compte mule déjà connu arrive en sixième position. Les deux variables venues des cartes n'apportent rien de mesurable (importance nulle, test T7 à 0,4 point). Une fraude carte n'annonce donc pas, dans nos données, une prise de contrôle du compte. Ce constat est repris par le comité IA au titre de la minimisation des données.

![Importance des variables](../../livrables/phase2/figures/p2_importance.png)

## 7. Contrôles

| Contrôle | Résultat |
|---|---|
| Temps réel | 1 500 opérations scorées une par une : de 2 à 5 ms au 50e centile et de 9 à 12 ms au 99e selon les mesures, sur un ordinateur portable. Budget : 100 ms au 99e centile. La valeur de la dernière mesure est dans le fichier de résultats. |
| Équité (clients retenus à tort, rapport à la moyenne de 5,1 %) | Âge : de 0,80 à 1,17. Région : Oriental 1,85 (11 clients sur 117), Tanger-Tétouan-Al Hoceïma 1,63 (30 sur 361). Seuil : 1,5. |
| Dérive | PSI le plus élevé d'un mois : 0,02 (seuil d'arrêt 0,25) |
| Fraude retenue par mois | De 85,2 % (octobre) à 99,5 % |

## 8. Tests d'attaque

On modifie seulement les fraudes des six derniers mois et on mesure la fraude retenue.

![Tests d'attaque](../../livrables/phase2/figures/p2_robustesse.png)

| Test | Fraude retenue | Perte |
|---|---|---|
| T0 référence | 94,8 % | |
| T5 compte mule jamais vu | 88,1 % | 6,7 points |
| T6 fraudeur qui attend quatre jours après l'enrôlement | 88,1 % | 6,7 points |
| T7 aucun signal venant de la carte | 94,4 % | 0,4 point |
| T8 imitation complète des habitudes (pire cas) | 29,1 % | 65,7 points |

T5 et T6 sont les deux contournements réalistes : le garde-fou (15 points au plus) est respecté. T8 suppose un fraudeur qui connaît les montants, les bénéficiaires, l'appareil et le réseau du client. C'est la limite de tout modèle comportemental, et la raison pour laquelle l'authentification forte de l'appareil reste indispensable.

## 9. Limites

- Données simulées. Le modèle profite d'une simulation où les fraudes laissent des traces nettes dans le journal mobile. Sur des données réelles, nous attendons des taux plus bas.
- Les six derniers mois sont rejoués, pas vécus : la réaction des fraudeurs au nouveau système n'est pas mesurée.
- Dans la simulation, le moteur de règles ne lève jamais d'alerte sur les paiements mobiles : le 0 % des règles sur ce canal vient du jeu de données lui-même.
- Le rappel du client par l'analyste n'est pas simulé. Une manipulation retenue peut être confirmée par la victime elle-même.
