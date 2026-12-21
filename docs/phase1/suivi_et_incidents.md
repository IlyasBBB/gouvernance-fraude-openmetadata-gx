# Tableau de suivi et journal d'incidents du modèle de scoring

Version 1.0 du 21/12/2026. Étape 6 du cycle de vie (cours p. 105) : « Le modèle dérive-t-il ? Quand l'arrêter ? ». Livrables attendus : un tableau de suivi et un journal d'incidents. Le contrôle « en production » du cours (p. 104) demande un contrôle humain et le suivi de la dérive. Le contrôle « toujours » demande un journal des incidents et des audits.

## 1. Tableau de suivi mensuel du pilote

![Suivi mensuel](../../livrables/phase1/figures/p1_suivi_mensuel.png)

| Mois | Fraudes | Fraude bloquée, modèle | Fraude bloquée, règles | Alertes modèle | Alertes règles | PSI le plus élevé |
|---|---|---|---|---|---|---|
| 2026-05 | 32 | 57,8 % | 24,0 % | 59 | 270 | 0,086 (type de commerce nouveau) |
| 2026-06 | 46 | 72,3 % | 28,8 % | 45 | 233 | 0,079 (type de commerce nouveau) |
| 2026-07 | 42 | 76,1 % | 3,2 % | 66 | 241 | 0,089 (type de commerce nouveau) |
| 2026-08 | 59 | 70,7 % | 40,2 % | 68 | 258 | 0,095 (type de commerce nouveau) |
| 2026-09 | 64 | 63,0 % | 28,6 % | 77 | 257 | 0,095 (type de commerce nouveau) |
| 2026-10 | 40 | 76,8 % | 31,1 % | 45 | 269 | 0,111 (type de commerce nouveau) |

Le modèle reste au-dessus de 50 % chaque mois. Les règles varient beaucoup (de 3,2 % à 40,2 %), parce qu'elles bloquent surtout quelques grosses fraudes : un mois sans grosse contrefaçon les fait chuter.

Le PSI (indice de stabilité de la population) compare la distribution de chaque variable à celle de l'entraînement, sur toutes les opérations du mois. Le tableau garde, chaque mois, la variable qui a le plus bougé.

Un second indicateur suit les fraudes elles-mêmes : le PSI du montant des opérations frauduleuses du mois, comparé aux fraudes de l'entraînement. Il vaut 1,92 ; 0,145 ; 1,799 ; 0,484 ; 0,616 et 1,223 de mai à octobre, bien au-dessus de 0,25. Deux raisons à cela. D'abord, il porte sur 32 à 64 fraudes par mois, trop peu pour une mesure stable sur dix tranches. Ensuite, les fraudeurs ont vraiment changé de montants : ils restent sous les seuils et fractionnent leurs achats. Le modèle doit suivre ce changement de comportement, qui vient des fraudeurs et non d'un défaut des données. Cet indicateur ne déclenche pas d'arrêt, puisque la performance du mois reste au-dessus de 50 %. Il est inscrit au journal (I-05) et nourrit la condition C1.

## 2. Règles de suivi et d'arrêt

Seuils écrits dans `config/phase1/criteres_go.yaml`.

| Signal | Seuil | Action |
|---|---|---|
| PSI d'une variable | > 0,10 | Analyse par l'équipe IA dans le mois, inscrite au journal |
| PSI d'une variable | > 0,25 | Réentraînement, ou retour aux règles si le réentraînement ne suffit pas |
| Fraude bloquée sur un mois | < 50 % | Analyse. Deux mois de suite : retour aux règles et réentraînement. |
| Cartes bloquées à tort sur un mois | au-dessus du niveau des règles | Retour aux règles immédiat |
| Écart d'équité d'un groupe | > 1,5 fois la moyenne | Suspension pour ce groupe et analyse |
| Réentraînement planifié | tous les 6 mois | Même porte qualité, mêmes tests, nouveau passage en comité IA |

Retrait du modèle : sur décision du comité IA, si deux réentraînements successifs n'ont pas ramené la fraude bloquée au-dessus de 50 %, ou si la finalité du traitement change. Le moteur de règles reste installé et peut reprendre la main sans délai.

## 3. Journal d'incidents

| N° | Date | Constat | Gravité | Décision | Statut |
|---|---|---|---|---|---|
| I-01 | 21/12/2026 | Test d'attaque T1 : un fraudeur qui découpe ses achats sous 1 000 MAD fait perdre 25,9 points (69,8 % → 43,9 %). | Majeure | Condition C1 du comité IA : réentraîner avec des fraudes fractionnées et ajouter un cumul sur 7 jours. Règle de cumul simple gardée en attendant (C3). | Ouvert |
| I-02 | 21/12/2026 | PSI de 0,111 en octobre 2026 sur la variable « type de commerce jamais vu sur la carte », au-dessus du seuil d'analyse de 0,10. | Mineure | Analyse : avec le temps, les cartes ont un historique plus long, donc moins de commerces « nouveaux ». La part de ces opérations passe de 8,6 % à l'entraînement à 1,8 % en octobre. C'est un effet de calendrier et non une attaque. La performance du mois est bonne (76,8 %). À surveiller au prochain réentraînement. | Clos |
| I-03 | 21/12/2026 | Six étiquettes de fraude perdues : leur opération est en quarantaine (horodatage ou MCC absent). | Mineure | Signalé à l'équipe fraude et à la DSI pour correction à la source. Perte chiffrée dans la fiche des données. | Ouvert |
| I-04 | 21/12/2026 | Cartes volées utilisées avec leur code : 9 opérations bloquées sur 48 au pilote. | Moyenne | Variable à étudier au prochain réentraînement : distance entre le lieu de l'opération et la dernière opération de la carte. | Ouvert |
| I-05 | 21/12/2026 | Le montant des fraudes du pilote s'écarte de celui de l'entraînement (PSI de 0,145 à 1,92 selon le mois). | Moyenne | Les fraudeurs passent sous les seuils et fractionnent. Pas d'arrêt, la performance tient. Le réentraînement C1 inclura ces fraudes récentes. | Ouvert |

## 4. Audit

Chaque décision du pilote est dans la table `ia.scores_pilote`, soit 1 825 opérations alertées par le modèle, par les règles ou par les deux. Chaque ligne garde le score, les deux décisions, les raisons, la version du modèle et la date. Le lineage OpenMetadata relie cette table au modèle, puis à la vue d'entraînement et aux tables sources. Un auditeur remonte ainsi d'une décision jusqu'à la ligne reçue du système monétique.
