# Comité IA : décision de go / no go à la fin du pilote cartes

Compte rendu du 21/12/2026. Étape 5 du cycle de vie (cours p. 105) : « Qui supervise ? L'utilisateur est-il informé ? ». Le livrable attendu est le go du comité IA.

Composition prévue par le cours (p. 104) : sponsor au COMEX (Directeur des risques), responsable IA, propriétaire du modèle (Directeur de la monétique), experts associés (Data Office, DPO, RSSI, juridique). Projet individuel : tous ces rôles sont tenus par Ilyas Ben Alla, comme dans OpenMetadata (équipes « Comité IA » et « Équipe IA »).

Validation, contrôle « pendant » du cours (p. 104) : avant la décision, les résultats ont été recalculés de bout en bout par `python src/phase1/pilote.py`, à partir de la base. Le cours demande que cette validation soit faite par une équipe indépendante. Dans ce projet individuel, ce n'est pas possible : c'est une limite assumée.

## 1. Tableau de bord COMEX (p. 31)

Le cours fixe, pour la fin du pilote, des cibles à l'échelle de la banque. Nos valeurs appliquent les variations mesurées au pilote aux volumes du cours (calcul détaillé dans [business_case.md](business_case.md)).

| KPI | Aujourd'hui (cours) | Cible fin du pilote (cours) | Mesuré au pilote | Ramené à la banque | Atteint |
|---|---|---|---|---|---|
| Part de la fraude bloquée | 40 % | 50 % | 69,8 % (règles : 28,9 %) | 69,8 % (57,8 % au pire mois) | oui |
| Pertes de fraude par an | 150 M MAD | 135 M MAD | 95 030 MAD sur 6 mois (règles : 223 529 MAD) | 75,5 M MAD (105,5 M au scénario prudent) | oui |
| Alertes traitées à la main par an | 250 000 | 210 000 | 360 en 6 mois (règles : 1 528) | 58 901 | oui |
| Cartes bloquées à tort | à mesurer | −20 % | 186 cartes (règles : 970) | −80,8 % | oui |

## 2. Critères de go du cours (p. 31)

| Critère | Valeur | Résultat |
|---|---|---|
| 50 % de fraude bloquée | 69,8 % | atteint |
| Alertes en baisse | 360 contre 1 528 | atteint |

## 3. Garde-fous d'une IA de confiance (p. 103 à 105)

Ces seuils sont un choix du projet, écrits avant le pilote dans `config/phase1/criteres_go.yaml`. Un garde-fou au rouge transforme le GO en GO SOUS CONDITIONS.

| Garde-fou | Seuil | Valeur | Résultat |
|---|---|---|---|
| Porte qualité de l'historique d'entraînement | ≥ 98 % | 100 % | vert |
| Équité : taux de cartes bloquées à tort d'un groupe | ≤ 1,5 fois la moyenne | 1,22 (Fès-Meknès) | vert |
| Robustesse : perte sur les attaques T1 et T2 | ≤ 15 points | 25,9 points (T1, achats découpés sous 1 000 MAD) | rouge |
| Dérive : PSI de chaque mois du pilote | < 0,25 | 0,111 au plus | vert |

Règle de choix du modèle (principe de sobriété, p. 103), appliquée sur la validation et non sur le pilote : garder la régression logistique si elle passe 50 % et si le gradient boosting gagne moins de 3 points. En validation, la logistique atteint 57,6 % et le boosting 74,3 %, soit 16,7 points d'écart : le boosting est retenu. Au pilote, la logistique tombe à 49,5 %, ce qui confirme le choix après coup.

## 4. Les sept principes d'une IA de confiance (p. 103)

| Principe | Risque visé (cours) | Preuve dans le projet | Où |
|---|---|---|---|
| 1. Contrôle humain | Décision automatique non contestable | Chaque blocage est revu par un analyste, qui peut l'annuler ; le moteur de règles reste en place | ce document, section 7 |
| 2. Robustesse et sécurité | Attaques, cas limites | Tests d'attaque T1 à T4 ; garde-fou rouge sur T1 ; rôles PostgreSQL séparés | [fiche_modele.md](fiche_modele.md), section 6 |
| 3. Vie privée et données | Fuite, shadow AI | Entraînement sur une vue pseudonymisée (HMAC), sans nom, CIN ni date de naissance | [fiche_donnees.md](fiche_donnees.md), section 4 |
| 4. Transparence | Résultat inexpliqué | Trois raisons en clair pour chaque alerte ; importance des variables ; notice de l'analyste | [fiche_modele.md](fiche_modele.md), sections 4 et 7 |
| 5. Équité | Biais | Taux de cartes bloquées à tort par âge et par région, garde-fou à 1,5 fois la moyenne | [fiche_modele.md](fiche_modele.md), section 5 |
| 6. Impact social et environnemental | Emplois, énergie | Plus petit modèle suffisant (règle de choix ci-dessus) ; moins d'une minute d'entraînement sur un ordinateur portable, sans carte graphique ; 360 alertes au lieu de 1 528 sur 6 mois, soit moins de travail répétitif pour les analystes, à réaffecter aux enquêtes plutôt qu'à supprimer des postes | ce document, section 3 |
| 7. Responsabilité | Personne ne répond des erreurs | Propriétaire nommé (Directeur de la monétique), journal de chaque décision (`ia.scores_pilote`), journal d'incidents | ce document, section 7 ; [suivi_et_incidents.md](suivi_et_incidents.md) |

## 5. Correspondance avec les référentiels cités par le cours (p. 104)

Le cours cite deux référentiels pour structurer la démarche : le NIST AI RMF (2023), en quatre fonctions, et la norme ISO/IEC 42001 (2023), certifiable, pour le système de management de l'IA.

| Fonction du NIST AI RMF | Ce qu'elle demande | Où c'est fait |
|---|---|---|
| Gouverner | Rôles, politiques, responsabilités | Comité IA et équipe IA dans OpenMetadata, registre des systèmes, critères écrits avant le pilote (`config/phase1/criteres_go.yaml`) |
| Cartographier | Contexte, usage, impacts | [fiche_cas_usage.md](fiche_cas_usage.md), [analyse_impact.md](analyse_impact.md) |
| Mesurer | Performance, équité, robustesse | Porte qualité, comparaison des candidats, tests d'équité et d'attaque ([fiche_modele.md](fiche_modele.md)) |
| Gérer | Traiter les risques, suivre, réagir | Conditions C1 à C4 ci-dessous, suivi mensuel et journal d'incidents ([suivi_et_incidents.md](suivi_et_incidents.md)) |

ISO/IEC 42001 : la démarche en reprend les briques (politique, rôles, évaluation des risques, contrôles, surveillance, amélioration continue), mais aucune certification n'est visée à ce stade. Elle concernerait l'ensemble des systèmes d'IA de la banque, pas un seul modèle.

## 6. Décision

**GO SOUS CONDITIONS** pour la mise en production du modèle `scoring-cartes-1.0` sur les cartes des particuliers.

Les critères du cours sont atteints avec de la marge, et le modèle est plus juste que les règles pour chaque groupe de clients. Le comité ne donne pas un GO sans réserve : un fraudeur qui découpe ses achats en petits montants fait retomber la détection sous le seuil.

Conditions à lever avant la production :

| N° | Condition | Responsable | Échéance | Critère « fait » |
|---|---|---|---|---|
| C1 | Réentraîner le modèle avec des exemples de fraude fractionnée et ajouter une variable de cumul sur 7 jours | Équipe IA | mois 10 | Test T1 : perte ≤ 15 points |
| C2 | Déposer la demande d'autorisation de profilage auprès de la CNDP | DPO | avant la mise en production | Accusé de réception de la CNDP |
| C3 | Garder une règle de cumul simple à côté du modèle tant que C1 n'est pas levée | Direction de la monétique | dès la production | Règle active, alertes comptées à part |
| C4 | Former les analystes à la lecture des raisons d'alerte (notice de la fiche modèle) | Équipe fraude | avant la mise en production | Tous les analystes formés |

## 7. Supervision en production

- Contrôle humain (p. 103) : chaque blocage est revu par un analyste, qui peut l'annuler. Sa décision est enregistrée.
- Information des clients : les conditions générales de la carte doivent dire que les opérations sont analysées par un traitement automatisé contre la fraude, et qu'un blocage peut être levé en appelant la banque. Ce texte est à rédiger avec le DPO en même temps que la demande CNDP (condition C2).
- Retour en arrière : le moteur de règles reste installé. Les seuils d'arrêt sont dans [suivi_et_incidents.md](suivi_et_incidents.md).
- Responsabilité (p. 103, principe 7) : chaque décision du modèle est tracée dans `ia.scores_pilote`, avec la version, le score et les raisons.
