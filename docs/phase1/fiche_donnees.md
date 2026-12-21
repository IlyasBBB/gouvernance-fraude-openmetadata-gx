# Fiche des données du modèle de scoring des cartes

Version 1.0 du 21/12/2026. Étape 3 du cycle de vie (cours p. 105) : « Données légales, représentatives, de qualité ? ». Le cours rattache cette étape aux chantiers de la gouvernance des données : qualité, lineage, classification, propriétaires. Il ajoute : « Un modèle n'est jamais plus fiable que les données qui l'ont entraîné. »

## 1. Sources et propriétaires

| Table (catalogue OpenMetadata) | Contenu | Propriétaire |
|---|---|---|
| `depot.operations_cartes_brutes` | Extraction du système monétique, telle que reçue : 278 041 lignes | Direction de la monétique (Data Owner), DSI (Data Custodian) |
| `depot.porteurs_cartes_bruts` | 3 000 porteurs de carte (identité, numéro de carte) | Direction de la monétique |
| `depot.fraudes_cartes_brutes` | 1 208 fraudes confirmées par l'équipe fraude | Équipe fraude |
| `operations.operations_cartes` | 275 690 opérations après correction | Direction de la monétique |
| `fraude.fraudes_cartes` | 1 195 étiquettes retenues | Équipe fraude |
| `ia.v_entrainement_cartes` | Vue pseudonymisée, seule source lue par le modèle | Équipe IA |

Le jeu est fictif, généré par `src/phase1/generer_cartes.py`, comme celui de la phase 0. Ce choix est autorisé par l'enseignant.

## 2. Période et découpage

| Période | Dates | Opérations | Fraudes | Usage |
|---|---|---|---|---|
| Chauffe | 01/11/2023 au 30/04/2024 | environ 45 900 | 0 | Sert seulement à connaître les habitudes des cartes. Sans elle, toutes les cartes paraîtraient « nouvelles » au début de l'historique. |
| Entraînement | 01/05/2024 au 31/10/2025 (18 mois) | 137 740 | 656, dont 622 confirmées avant le 01/11/2025 | Apprendre |
| Validation | 01/11/2025 au 30/04/2026 (6 mois) | 45 460 | 256 | Choisir le modèle et le seuil |
| Pilote | 01/05/2026 au 31/10/2026 (6 mois) | 46 583 | 283 | Mesurer, en parallèle des règles |

Entraînement et validation font les 24 mois d'historique étiqueté exigés en sortie de phase 0 (p. 33). Le découpage suit le temps, il n'est jamais aléatoire : on apprend sur le passé et on mesure sur l'avenir, comme en production.

Maturité des étiquettes : une fraude est confirmée de 1 à 40 jours après l'opération. À la fin de l'entraînement, 34 des 656 fraudes de la période n'étaient pas encore confirmées. Le modèle a appris sans elles, comme il l'aurait fait en vrai.

## 3. Porte qualité (avant tout entraînement)

Règles dans `config/phase1/regles_qualite_cartes.yaml`, contrôles Great Expectations publiés dans OpenMetadata, même score pondéré et même seuil de 98 % qu'en phase 0.

| Règle | Dimension | Criticité | Ce qu'elle vérifie |
|---|---|---|---|
| Q1 | Complétude | critique | montant renseigné |
| Q2 | Complétude | critique | horodatage renseigné |
| Q3 | Complétude | majeure | code MCC renseigné |
| Q4 | Validité | critique | horodatage au format AAAA-MM-JJ HH:MM:SS |
| Q5 | Validité | majeure | montant au format 1234.56 |
| Q6 | Exactitude | majeure | clé de Luhn du numéro de carte juste |
| Q7 | Validité | mineure | code pays en deux majuscules |
| Q8 | Unicité | critique | identifiant d'opération unique |
| E1 | Cohérence | critique | chaque fraude vise une opération connue |
| E2 | Cohérence | majeure | chaque fraude est confirmée après son opération |

| | Données reçues | Données corrigées |
|---|---|---|
| Score qualité | 99,76 % | 100 % |
| Complétude des champs clés | 99,97 % | 100 % |
| Décision | GO SOUS CONDITIONS (2 248 lignes concernées par un doublon, soit 1 124 copies) | GO |

Comme en phase 0, le contrôle d'unicité compte toutes les lignes qui partagent un identifiant, l'original comme la copie : 2 248 lignes signalées pour 1 124 copies supprimées. La porte détecte 100 % des huit défauts injectés (P01 à P08, 3 848 au total, listés dans `data/raw/phase1/manifeste_defauts_phase1.csv`).

Ce que la remédiation (`sql/11_remediation_cartes.sql`) en fait :

| Défaut | Traitement |
|---|---|
| 1 124 doublons techniques | supprimés |
| 405 horodatages absents et 824 codes MCC absents (2 lignes cumulent les deux, comptées avec les horodatages : 822 lignes au motif MCC) | mis en quarantaine (`qualite.quarantaine_cartes`) : on ne les invente pas |
| 398 numéros de carte à la clé fausse | corrigés depuis le référentiel des porteurs |
| Montants au format français, pays en minuscules | normalisés |
| 3 fraudes sans opération, 4 confirmées avant leur opération | écartées des étiquettes |
| 6 fraudes dont l'opération est en quarantaine | écartées : perte d'étiquettes acceptée et chiffrée |

## 4. Données légales : minimisation et pseudonymisation

Le modèle ne lit que `ia.v_entrainement_cartes` (cours p. 103, principe « vie privée et données »).

| Donnée | Dans la vue | Méthode |
|---|---|---|
| Nom, prénom, CIN, date de naissance, ville de résidence | absentes | suppression |
| Numéro de carte | `carte_pseudo` | HMAC-SHA256 avec la clé de la phase 0, gardée dans le schéma `securite` |
| Identifiant d'appareil | `appareil_pseudo` | HMAC-SHA256 |
| Adresse IP | `reseau_ip` | troncature au réseau (/24) |
| Montant, date, commerce, lieu, mode de saisie | conservés | nécessaires au scoring |

La tranche d'âge et la région sont dans une vue à part, `ia.v_groupes_equite`. Elles servent à mesurer l'équité et ne sont jamais données au modèle.

## 5. Variables du modèle

Les 21 variables sont listées avec leur libellé et leurs colonnes sources dans `config/phase1/variables.yaml`. Dans OpenMetadata, chaque variable de l'entité ML Model est reliée à ses colonnes, ce qui donne le lineage colonne → variable → modèle. Chaque variable n'utilise que le passé de la carte au moment de l'opération, ce que le système monétique connaît en temps réel.

| Famille | Variables |
|---|---|
| Montant | montant (log) |
| Habitudes | montant rapporté à la médiane passée de la carte, historique de moins de 5 opérations |
| Vitesse | opérations dans l'heure et dans les 24 h, montant des 24 h, temps depuis l'opération précédente |
| Nouveauté | appareil, réseau, pays, type de commerce jamais vus sur la carte, paiement hors de la ville habituelle |
| Contexte | étranger, heure, nuit, retrait, commerce à risque, mode de saisie (puce, sans contact, piste, en ligne) |

Colonnes volontairement écartées : le score et la décision du moteur de règles (le modèle doit être jugé seul), l'identifiant du commerçant (trop de valeurs, risque d'apprendre par cœur), l'âge et la région (attributs d'équité).

## 6. Représentativité et tests de biais

Taux de fraude par tranche d'âge sur la période d'entraînement :

| Tranche d'âge | Opérations | Fraudes | Taux |
|---|---|---|---|
| 18-29 | 20 127 | 62 | 0,31 % |
| 30-44 | 37 041 | 177 | 0,48 % |
| 45-59 | 35 042 | 165 | 0,47 % |
| 60+ | 45 530 | 252 | 0,55 % |

Toutes les tranches sont représentées. Les plus jeunes ont moins de fraudes, parce qu'ils ont moins d'opérations et des montants plus faibles. Le modèle ne lit pas l'âge. L'effet de ces écarts sur les décisions est mesuré au pilote (fiche modèle, section équité) : aucun groupe ne dépasse 1,22 fois le taux moyen de cartes bloquées à tort.

## 7. Limites connues des données

- Environ 8 % des fraudes simulées n'ont jamais été déclarées (98 opérations). Elles restent comptées comme légitimes, comme dans une vraie banque où le client ne voit pas toujours un petit débit. Le modèle et ses mesures en sont un peu pénalisés.
- Les fraudes simulées suivent quatre scénarios (carte volée, contrefaçon, fraude en ligne, fractionnement). Les vraies fraudes sont plus variées.
- Le volume reste réduit (3 000 cartes). À l'échelle de la banque du cours (6 millions de clients), les écarts entre groupes se mesureraient avec plus de précision.
