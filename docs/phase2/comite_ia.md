# Comité IA : décision de go / no go de la phase 2

Compte rendu du 21/12/2026. Fin de la phase 2 de la feuille de route (p. 31, « mois 10 à 18, déploiement : extension aux virements instantanés et à la banque mobile, go/no go si 60 % de fraude bloquée »). Même composition qu'en phase 1 (p. 104), tous les rôles tenus par Ilyas Ben Alla dans ce projet individuel. Les résultats ont été recalculés de bout en bout par `python src/phase2/deploiement.py` avant la séance.

## 1. Tableau de bord COMEX à 18 mois (p. 31)

Les six derniers mois sont rejoués sur les trois canaux : cartes avec le modèle v1.1 mis en production en début de phase ([levee_conditions.md](levee_conditions.md)), virements et paiements mobiles avec le nouveau modèle. Le passage à la banque reprend la méthode de la phase 1 : 250 M MAD de fraude tentée par an (150 M de pertes à 40 % bloqués), multipliés par la part non bloquée.

| KPI | Aujourd'hui (cours) | Cible mois 18 (cours) | Mesuré sur six mois | Ramené à la banque | Atteint |
|---|---|---|---|---|---|
| Part de la fraude bloquée, tous canaux | 40 % | 60 % | 89,9 % (règles : 5,1 %) | 89,9 % ; 71,9 % au scénario prudent | oui |
| Pertes de fraude par an | 150 M MAD | 120 M MAD | 178 763,09 MAD (règles : 1 687 645,63 MAD) | 25,3 M MAD ; 70,3 M au scénario prudent | oui |
| Alertes traitées à la main par an | 250 000 | 175 000 | 631 (règles : 2 051) | 76 914 | oui |
| Cartes bloquées à tort | à mesurer | −30 % | 159 cartes (règles : 970) | −83,6 % | oui |

Le scénario prudent corrige le mélange de canaux de notre simulation, où les virements portent 82 % du montant fraudé, ce que le cours ne dit pas de la banque. Il prend moitié cartes, moitié nouveaux canaux, chacun à son plus mauvais mois : 58,5 % pour les cartes, 85,2 % pour les nouveaux canaux.

Sur les règles actuelles : leurs 523 alertes sur les virements arrivent toutes après l'exécution. Elles ont repéré une partie de la fraude (de 18 % à 64 % du montant selon les mois), mais n'en ont bloqué aucune. C'est la « détection trop tardive » du cours (p. 28), mesurée.

## 2. Critère de go du cours

| Critère | Valeur | Résultat |
|---|---|---|
| 60 % de la fraude bloquée, tous canaux (p. 31) | 89,9 % | atteint |

## 3. Garde-fous (choix du projet, `config/phase2/criteres_go.yaml`, écrits avant le rejeu)

| Garde-fou | Seuil | Valeur | Résultat |
|---|---|---|---|
| Porte qualité des nouvelles sources | ≥ 98 % | 100 % | vert |
| Équité : clients retenus à tort d'une région ou d'une tranche d'âge (groupes d'au moins 100 clients) | ≤ 1,5 fois la moyenne | 1,85 (Oriental) | rouge |
| Robustesse : perte sur T5 (mule neuve) et T6 (fraudeur qui attend) | ≤ 15 points | 6,7 points | vert |
| Dérive : PSI de chaque mois | < 0,25 | 0,02 | vert |
| Temps réel : latence au 99e centile | ≤ 100 ms | une dizaine de ms (9 à 12 ms selon les mesures) | vert |

Sur l'équité, le comité note deux choses. L'écart de l'Oriental repose sur 11 clients : l'intervalle de confiance à 95 % de leur taux va de 5,3 % à 16,1 %, pour une moyenne de 5,1 %. Le signal est faible mais ne peut pas être écarté. Tanger-Tétouan-Al Hoceïma, plus peuplée (30 clients sur 361, de 5,9 % à 11,6 %), se trouve aussi au-dessus de la moyenne. Aucune variable du modèle ne désigne la région ; la cause probable est indirecte (réseaux internet ou habitudes de virement propres à ces régions). Béni Mellal-Khénifra est encore plus haut (2,03), mais sur 58 clients et 6 retenus à tort : sous le seuil de 100 clients fixé pour le calcul, il n'entre pas dans le garde-fou, et il est suivi avec les deux autres. Il faut expliquer ces écarts avant d'étendre le service.

## 4. Les sept principes d'une IA de confiance (p. 103), ce qui change en phase 2

| Principe | Preuve en phase 2 |
|---|---|
| 1. Contrôle humain | Le virement est retenu, pas refusé : l'analyste le libère ou le bloque après avoir joint le client |
| 2. Robustesse et sécurité | Tests T5 à T8, latence mesurée, rôle `equipe_ia` limité aux vues pseudonymisées |
| 3. Vie privée et données | Rapprochement des canaux par pseudonyme HMAC ; interconnexion déclarée dans le [dossier CNDP](dossier_cndp.md) |
| 4. Transparence | Trois raisons en clair par alerte, dans `ia.scores_deploiement` (exemple : « temps depuis l'ajout d'un bénéficiaire ; bénéficiaire jamais payé par ce client ; montant de l'opération ») |
| 5. Équité | Mesurée par âge et par région, garde-fou au rouge, condition C5 |
| 6. Impact social et environnemental | Moins de cinq secondes d'entraînement sur un portable ; règle de sobriété complétée pour ne pas multiplier les alertes ; 631 alertes au lieu de 2 051 |
| 7. Responsabilité | Propriétaire nommé, modèle inscrit au registre d'OpenMetadata, journal de chaque décision |

## 5. Décision

**GO SOUS CONDITIONS** pour la mise en service du modèle `scoring-canaux-1.0` sur les virements instantanés et les paiements mobiles des particuliers.

Le critère du cours est atteint largement sur les six mois, et encore à 71,9 % dans le scénario prudent. Le comité ne donne pas un GO sans réserve à cause de l'écart d'équité régional.

| N° | Condition | Responsable | Échéance | Critère « fait » |
|---|---|---|---|---|
| C5 | Expliquer l'écart de l'Oriental, de Tanger-Tétouan-Al Hoceïma et de Béni Mellal-Khénifra, et le corriger s'il vient d'une variable (réseau internet, montant habituel) | Équipe IA | avant l'extension à toute la banque | Rapport au plus 1,5 sur trois mois de production |
| C6 | Compléter la demande CNDP avec l'interconnexion des fichiers cartes, virements et banque mobile | DPO | avant la mise en service | Accusé de réception |
| C7 | Retirer du modèle les deux variables venues des cartes si elles n'apportent toujours rien au premier réentraînement (minimisation, loi 09-08) | Équipe IA | premier réentraînement | Variables retirées ou gain mesuré |
| C8 | Former les analystes au rappel des clients manipulés : questions ouvertes, jamais « confirmez-vous ce virement ? » | Équipe fraude | avant la mise en service | Tous les analystes formés ([notice_analystes.md](notice_analystes.md)) |

Pendant C5, le service démarre sur toutes les régions avec un suivi mensuel du taux de clients retenus à tort par région. Si une région dépasse deux fois la moyenne sur un mois, son seuil d'alerte est relevé en attendant l'analyse.

## 6. Supervision

- Retour en arrière : le moteur de règles reste installé. Seuils d'arrêt : PSI au-delà de 0,25, fraude retenue sous 60 % deux mois de suite, latence au 99e centile au-delà de 100 ms.
- Journal : chaque opération retenue par le modèle ou alertée par les règles est tracée dans `ia.scores_deploiement` (764 lignes sur les six mois), avec la version, le score et les raisons.
- Après le mois 18, où s'arrête la feuille de route du cours : supervision continue et réentraînement régulier. Les conditions C5 et C7 en sont les premières tâches.
