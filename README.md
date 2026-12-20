# Gouvernance du cas fraude avec OpenMetadata et Great Expectations

Mini-projet du cours « Stratégie et gouvernance de la data et de l'IA », École Centrale Casablanca, option S2D. Auteur : Ilyas Ben Alla.

Une banque de détail perd 150 M MAD par an à cause de la fraude aux paiements et son moteur de règles n'en bloque que 40 % (hypothèses du cours). Avant d'entraîner un modèle, il faut savoir d'où viennent les données, ce qu'elles veulent dire, lesquelles sont personnelles et si on peut s'y fier. Ce dépôt joue cette phase de prérequis sur un jeu de transactions fictif : catalogue, glossaire et classification dans OpenMetadata, contrôles qualité avec Great Expectations, pseudonymisation des données confiées au prestataire, puis un score présenté au COMEX.

Les données sont fictives. Elles sont produites par `src/generation/generer.py` avec une graine fixe.

## Résultat

| Critère de passage en phase 1 (cours p. 31 et 33) | Données reçues | Après correction |
|---|---|---|
| Score qualité pondéré des 8 règles (seuil 98 %) | 97,83 % | 100 % |
| Complétude des 20 champs clés (seuil 98 %) | 99,80 % | 100 % |
| Lignes en doublon technique (seuil 0) | 200 | 0 |
| Historique de fraudes étiquetées (seuil 24 mois) | 24 mois, 111 fraudes | 24 mois, 111 fraudes |
| Décision | GO sous conditions | GO |

Ce que coûtent les défauts : 28 des 111 fraudes avérées (25 %) tombent sur une ligne défectueuse, pour 554 211,96 MAD de pertes. Les 180 doublons font compter 119 187,73 MAD deux fois. 360 opérations inexploitables sont en quarantaine, dont 4 fraudes avérées.

Les 200 lignes en doublon du tableau et les 180 doublons supprimés ne se contredisent pas. 100 opérations ont été chargées deux fois sous le même identifiant : la règle R6 signale les deux copies, d'où 200 lignes, et on en retire une par paire. 80 autres ont été rechargées sous un nouvel identifiant ; R7 les repère par le couple IBAN, date, montant et commerçant. Au total, 180 copies sont supprimées.

Ces chiffres viennent tous de `livrables/score_qualite.json`, écrit par le notebook.

## La chaîne

```
generer.py ──> CSV et xlsx ──> PostgreSQL fraude-db
                                 depot (brut) ──> 03_remediation.sql ──> operations (corrigé) + qualite.quarantaine
                                                                          └─> 04_prestataire.sql ──> prestataire (pseudonymisé)
PostgreSQL ──> ingestion, lineage, profiler ──> OpenMetadata <── config/catalogue/*.yaml (descriptions, rôles, glossaire, tags)
depot et operations ──> notebook Great Expectations (8 règles) ──> cas de test dans OpenMetadata
                                                                └─> score_qualite.json ──> rapport HTML, support pptx
```

## Livrables

| Livrable | Fichier |
|---|---|
| Captures du catalogue (12) | `livrables/captures/` |
| Notebook Great Expectations exécuté | `notebooks/controle_qualite_gx.ipynb` |
| Rapport qualité HTML pour le COMEX | `livrables/rapport_qualite_comex.html` |
| Data Docs Great Expectations | `livrables/gx_data_docs/index.html` |
| Support de restitution (15 minutes) | `livrables/restitution_comex.pptx` |
| Règle de pseudonymisation | `docs/regle_pseudonymisation.md` |
| Dictionnaire de données (exporté du catalogue) | `docs/dictionnaire_donnees.md` |
| Détection automatique contre classification manuelle | `docs/comparaison_classification.md` |

## Matrice de traçabilité

Chaque difficulté du retour d'expérience (cours p. 32) est reliée au prérequis qui la lève (p. 33), à ce que fait le projet et à sa preuve.

| Difficulté (p. 32) | Prérequis et critère « fait » (p. 33) | Ce que fait le projet | Preuve | Atteint |
|---|---|---|---|---|
| Sources et interlocuteurs difficiles à identifier | Cartographier les sources, nommer les Data Owners : chaque source a un responsable | Service PostgreSQL ingéré, 6 schémas, lineage des vues et de 10 traitements, un propriétaire et un domaine par table | Captures 01, 03, 08 ; `config/catalogue/roles.yaml`, `config/catalogue/lineage.yaml` | Oui : 13 tables sur 13 ont un responsable |
| Valeurs manquantes, formats incohérents | Mesurer la qualité des champs critiques : complétude ≥ 98 % sur les 20 champs clés | 8 règles socle et 9 complémentaires, remédiation, quarantaine, seconde mesure | Notebook, captures 10 à 12, rapport HTML | Oui : 100 % après correction (99,80 % à la réception) |
| Délai d'obtention du dictionnaire de données | Publier le dictionnaire dans le catalogue : accessible en libre-service | Descriptions de toutes les tables et colonnes dans OpenMetadata, export automatique | Capture 02, `docs/dictionnaire_donnees.md` | Oui : 168 colonnes sur 168 |
| Documentation incomplète et pas à jour | Publier le dictionnaire dans le catalogue | Documentation écrite en YAML sous Git et poussée par script, rejouable | `config/catalogue/*.yaml`, `src/catalogue/pousser_catalogue.py` | Oui |
| Documentation technique, sans définition métier | Écrire le glossaire métier : « fraude avérée », « alerte », « faux positif » validés | Glossaire de 18 termes approuvés, reliés entre eux et rattachés aux colonnes | Captures 04, 05, `config/catalogue/glossaire.yaml` | Oui : 168 colonnes sur 168 rattachées à un terme (calcul dans `docs/dictionnaire_donnees.md`) |
| Données à anonymiser pour le prestataire | Pseudonymiser les données du prestataire : règles validées, autorisation CNDP obtenue | Données personnelles taguées (PII, loi 09-08, confidentialité), vue pseudonymisée par HMAC avec clé secrète, 6 tests | Captures 06, 07, 09, `docs/regle_pseudonymisation.md`, `tests/test_pseudonymisation.py` | En partie : règles appliquées et testées ; validation DPO et RSSI et autorisation CNDP restent à obtenir |
| (prérequis sans difficulté associée) | Étiqueter les fraudes confirmées : 24 mois d'historique étiqueté | Fichier des fraudes avérées sur 24 mois, rapproché des transactions | `fraude.fraudes_averees`, notebook section 7 | Oui |

## Ce qui distingue ce rendu

Les défauts du jeu de données sont connus d'avance : 2 240 défauts de 16 types sont injectés et listés ligne par ligne dans `data/raw/manifeste_defauts.csv`. On peut donc mesurer ce que chaque règle détecte vraiment. Les 8 règles socle couvrent entièrement 8 types de défauts, et les règles complémentaires portent ce chiffre à 16 sur 16.

Le jeu est marocain : CIN au format national, IBAN valides au contrôle modulo 97, montants en dirhams, et une classification qui renvoie aux lois 09-08 et 05-20. Descriptions, rôles, glossaire, tags, lineage et règles qualité sont écrits dans `config/` et se réappliquent en une commande. La pseudonymisation tourne dans la base et six tests la vérifient. Enfin, le score est pondéré par la criticité des règles et traduit en décision et en dirhams pour le COMEX.

## Limites connues

- Sur 587 dates mal formées, 291 n'ont été rétablies qu'au jour près : l'heure ou les secondes avaient disparu dans le fichier source.
- Le k-anonymat de la vue du prestataire sur le couple (ville, tranche d'âge) est de 2 : 8 combinaisons sur 72 regroupent moins de 5 clients. Il faudrait regrouper les villes rares par région.
- La détection automatique des données personnelles d'OpenMetadata ne trouve que 4 colonnes personnelles sur 10 et ne reconnaît ni le CIN ni l'IBAN (voir `docs/comparaison_classification.md`).
- Dans OpenMetadata 2.1, le statut des termes du glossaire passe par un circuit d'approbation : les 18 termes sont approuvés.
- Les descriptions affichent « Rédigé par admin » dans l'interface, qui garde le premier auteur d'une description ; les modifications suivantes sont faites avec le compte d'Ilyas Ben Alla.

## Lancer le projet

Prérequis : Docker (6 Go de mémoire et 4 processeurs au moins), Python 3.12, Node.js, Git Bash sous Windows.

```bash
cp .env.example .env                 # remplir POSTGRES_PASSWORD et PSEUDO_HMAC_KEY
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # .venv/bin/python sous Linux
.venv/Scripts/python -m playwright install chromium
bash scripts/tout_lancer.sh
```

`scripts/tout_lancer.sh` démarre OpenMetadata 2.1.2 et la base `fraude-db`, génère et charge les données, corrige, pseudonymise, ingère et documente le catalogue, exécute le notebook (qui publie les résultats dans OpenMetadata), puis produit le rapport, le support et les captures. Le premier démarrage d'OpenMetadata télécharge plusieurs gigaoctets d'images. Interface : http://localhost:8585.

Étape par étape, les commandes sont celles du script, dans le même ordre.

## Structure du dépôt

```
config/catalogue/    descriptions, rôles, glossaire, classification, lineage (YAML)
config/qualite/      règles qualité et paramètres du score (YAML)
config/ingestion/    workflows d'ingestion OpenMetadata
data/raw/            fichiers générés, manifeste des défauts, classeur Excel avec dictionnaire
docker/              compose officiel OpenMetadata 2.1.2 et compose de la base du projet
docs/                règle de pseudonymisation, dictionnaire, comparaison de classification
gx/                  configuration Great Expectations (suites, checkpoints)
gx_om/               connexion de l'action de publication vers OpenMetadata
livrables/           captures, rapport HTML, support, Data Docs, score_qualite.json
notebooks/           notebook de contrôle qualité
scripts/             lancement complet, initialisation et ingestion OpenMetadata
sql/                 schémas, chargement, remédiation, vue prestataire, vue de contrôle
src/                 génération, catalogue, qualité (score), restitution, captures
tests/               générateur, pseudonymisation, score
```

## Versions

OpenMetadata 2.1.2, openmetadata-ingestion 2.1.2.0, Great Expectations 1.25.0, PostgreSQL 16, Python 3.12. Versions exactes dans `requirements.txt`.
