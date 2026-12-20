# Gouvernance des données d'un cas de fraude aux paiements

![OpenMetadata 2.1.2](https://img.shields.io/badge/OpenMetadata-2.1.2-1F4E5F)
![Great Expectations 1.25](https://img.shields.io/badge/Great%20Expectations-1.25.0-1F4E5F)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-1F4E5F)
![Python 3.12](https://img.shields.io/badge/Python-3.12-1F4E5F)
![Docker](https://img.shields.io/badge/Docker-Compose-1F4E5F)

Mini-projet du cours « Stratégie et gouvernance de la data et de l'IA », École Centrale Casablanca, option S2D (sciences des données). Auteur : **Ilyas Ben Alla**.

Une banque de détail marocaine veut remplacer son moteur de règles antifraude par un modèle d'apprentissage confié à un prestataire. Le cours chiffre l'enjeu à 150 M MAD de pertes par an, avec un moteur qui ne bloque que 40 % de la fraude (hypothèses illustratives). Avant d'entraîner un modèle, il faut savoir d'où viennent les données, ce qu'elles veulent dire, lesquelles sont personnelles et si l'on peut s'y fier.

Ce dépôt joue cette phase de prérequis de bout en bout, sur un jeu de transactions fictif :

- un **catalogue OpenMetadata** où chaque table et chaque colonne est décrite, a un responsable et un terme de glossaire ;
- une **classification des données personnelles** fondée sur les lois marocaines 09-08 et 05-20, et une **pseudonymisation** des données confiées au prestataire, appliquée en SQL et testée ;
- des **contrôles qualité Great Expectations**, une correction des données avec quarantaine motivée, et une seconde mesure ;
- un **score qualité** traduit en dirhams et en décision go / no go pour le comité exécutif.

> **Le rapport complet du projet est [`livrables/rapport_projet.pdf`](livrables/rapport_projet.pdf)** (29 pages, captures comprises). Ce README résume la démarche et sert de plan du dépôt.

## Résultats

| Critère de passage en phase 1 (cours p. 31 et 33) | Données reçues | Après correction |
|---|---|---|
| Score qualité pondéré des 8 règles (seuil 98 %) | 97,83 % | 100 % |
| Complétude des 20 champs clés (seuil 98 %) | 99,80 % | 100 % |
| Lignes en doublon technique (seuil 0) | 200 | 0 |
| Historique de fraudes étiquetées (seuil 24 mois) | 24 mois, 111 fraudes | 24 mois, 111 fraudes |
| **Décision** | **GO sous conditions** | **GO** |

Ce que coûtent les défauts : 28 des 111 fraudes avérées (25 %) tombent sur une ligne défectueuse, pour 554 211,96 MAD de pertes. Ce sont précisément les exemples dont un modèle a besoin. Les doublons font compter 119 187,73 MAD deux fois, et 360 opérations inexploitables sont en quarantaine, dont 4 fraudes avérées.

Les 200 lignes en doublon du tableau et les 180 doublons supprimés ne se contredisent pas. 100 opérations ont été chargées deux fois sous le même identifiant : la règle R6 signale les deux copies, d'où 200 lignes, et on en retire une par paire. 80 autres ont été rechargées sous un nouvel identifiant ; R7 les repère par le quadruplet IBAN, date, montant et commerçant. Au total, 180 copies sont supprimées.

Tous ces chiffres viennent de [`livrables/score_qualite.json`](livrables/score_qualite.json), écrit par le notebook. Le rapport PDF, le rapport HTML et la présentation sont produits à partir de ce seul fichier.

## Où trouver chaque livrable

Les cinq étapes de l'énoncé, et l'endroit exact où chacune est réalisée et prouvée.

| Étape de l'énoncé | Ce qui a été fait | Où le voir |
|---|---|---|
| **1. Installer** | OpenMetadata 2.1.2 sous Docker, CSV chargés dans PostgreSQL, service ingéré (métadonnées, lineage, profilage) | [`docker/`](docker/), [`sql/01_schemas.sql`](sql/01_schemas.sql), [`sql/02_depot.sql`](sql/02_depot.sql), [`config/ingestion/`](config/ingestion/), capture [01](livrables/captures/01_service_postgres_ingere.png) |
| **2. Documenter** | 13 tables et 168 colonnes décrites, un propriétaire par table, 5 équipes, glossaire de 18 termes approuvés couvrant 168 colonnes sur 168 | [`config/catalogue/`](config/catalogue/), [`docs/dictionnaire_donnees.md`](docs/dictionnaire_donnees.md), captures [02](livrables/captures/02_table_transactions_description.png) à [05](livrables/captures/05_glossaire_terme_fraude_averee.png) |
| **3. Classer** | 10 colonnes personnelles taguées (PII, loi 09-08, confidentialité), règle de pseudonymisation écrite, appliquée par une vue SQL, vérifiée par 6 tests | [`docs/regle_pseudonymisation.md`](docs/regle_pseudonymisation.md), [`sql/04_prestataire.sql`](sql/04_prestataire.sql), [`tests/test_pseudonymisation.py`](tests/test_pseudonymisation.py), captures [06](livrables/captures/06_tags_donnees_personnelles.png) à [09](livrables/captures/09_vue_prestataire_pseudonymisee.png) |
| **4. Contrôler** | 8 expectations socle (complétude, format, doublons, montants positifs) et 9 complémentaires, remédiation et quarantaine | [`notebooks/controle_qualite_gx.ipynb`](notebooks/controle_qualite_gx.ipynb) (exécuté), [`config/qualite/regles.yaml`](config/qualite/regles.yaml), [`sql/03_remediation.sql`](sql/03_remediation.sql) |
| **5. Restituer** | Résultats publiés dans OpenMetadata (16 cas de test), score pondéré, rapport qualité HTML pour le COMEX, rapport de projet PDF | [`livrables/`](livrables/), captures [11](livrables/captures/11_data_quality_resultats_gx.png) et [12](livrables/captures/12_data_quality_apres_correction.png) |

Le dossier [`livrables/`](livrables/) a son propre README qui décrit chaque fichier.

## Architecture

```mermaid
flowchart LR
    G["Génération<br/>generer.py"] --> D["Zone de dépôt<br/>schéma depot"]
    D --> R["Remédiation<br/>03_remediation.sql"]
    R --> O["Données corrigées<br/>operations, referentiel"]
    R --> Q["Quarantaine<br/>qualite.quarantaine"]
    O --> P["Vue prestataire<br/>pseudonymisée"]
    D --> GX["Contrôles<br/>Great Expectations"]
    O --> GX
    GX --> S["score_qualite.json"]
    S --> L["Rapports PDF et HTML,<br/>présentation"]
    GX --> OM[("OpenMetadata")]
    Y["config/catalogue/*.yaml"] --> OM
    D -. ingestion, lineage, profilage .-> OM
```

Trois choix structurent le projet.

1. **Des défauts connus d'avance.** Le générateur injecte 2 240 défauts de 16 types (montant écrit à la française, date dans un autre format, CIN en minuscules, IBAN à clé fausse…) et les liste un par un dans [`data/raw/manifeste_defauts.csv`](data/raw/manifeste_defauts.csv). On mesure donc ce que chaque règle détecte vraiment : les 8 règles socle couvrent entièrement 8 types de défauts, les règles complémentaires portent ce chiffre à 16 sur 16.
2. **La gouvernance écrite dans des fichiers.** Descriptions, rôles, glossaire, tags, lineage et règles qualité sont décrits en YAML dans [`config/`](config/), versionnés et poussés dans OpenMetadata par script. Si le catalogue est réinstallé, la documentation revient en une commande.
3. **Des zones de données séparées.** Les fichiers reçus ne sont jamais modifiés. La correction produit de nouvelles tables, ce qui ne peut pas être corrigé part en quarantaine avec son motif, et le prestataire ne voit qu'une vue pseudonymisée.

## Démarche, étape par étape

### 1. Installer

OpenMetadata tourne avec le Docker Compose officiel de la version 2.1.2. La base des transactions est un conteneur PostgreSQL 16 séparé (`fraude-db`) sur le même réseau Docker. Les CSV sont chargés tels quels dans le schéma `depot`, toutes les colonnes en texte : un montant « 1 250,50 » doit arriver en base pour être mesuré, pas faire échouer le chargement. Le service `banque_fraude_pg` est ingéré par trois workflows (métadonnées, lineage, profilage) ; les traitements qui ne sont pas des vues sont déclarés dans [`config/catalogue/lineage.yaml`](config/catalogue/lineage.yaml), soit 10 liens de lineage en plus.

### 2. Documenter

Les 13 tables et vues et leurs 168 colonnes sont décrites dans [`config/catalogue/descriptions.yaml`](config/catalogue/descriptions.yaml). Chaque table a un propriétaire et appartient au domaine « Monétique et fraude » ; cinq équipes (Data Office, Direction de la monétique, Équipe fraude, DSI, Conformité DPO et RSSI) reprennent l'organisation du cours. Le glossaire compte 18 termes approuvés, dont les trois que le cours demande de valider : fraude avérée, alerte, faux positif. Le dictionnaire de données est exporté du catalogue lui-même.

### 3. Classer et protéger

Deux classifications s'ajoutent à celle d'OpenMetadata : `Loi_09_08` (donnée personnelle, CIN soumis à autorisation de la CNDP, donnée bancaire) et `Confidentialite` (quatre niveaux internes, en application de la loi 05-20). La détection automatique d'OpenMetadata, testée à part, ne trouve que 4 colonnes personnelles sur 10 et ne reconnaît ni le CIN ni l'IBAN ([comparaison](docs/comparaison_classification.md)). La [règle de pseudonymisation](docs/regle_pseudonymisation.md) supprime les noms, le téléphone et l'e-mail, remplace le CIN et les identifiants par des pseudonymes HMAC-SHA256 à clé secrète, généralise la date de naissance en tranche d'âge et tronque l'adresse IP.

### 4. Contrôler

Les règles sont décrites dans [`config/qualite/regles.yaml`](config/qualite/regles.yaml), chacune avec sa dimension, sa criticité et sa justification métier. Le notebook les exécute par des checkpoints Great Expectations sur les données reçues, puis sur les données corrigées, et publie chaque résultat dans OpenMetadata.

| Règle | Contrôle | Données reçues | Après correction |
|---|---|---|---|
| R1 | Montant renseigné | 98,82 % | 100 % |
| R2 | Date renseignée | 99,31 % | 100 % |
| R3 | Date au format AAAA-MM-JJ HH:MM:SS | 94,11 % | 100 % |
| R4 | CIN bien formé | 98,53 % | 100 % |
| R5 | IBAN marocain bien formé | 98,82 % | 100 % |
| R6 | Identifiant unique | 98,04 % | 100 % |
| R7 | Même opération jamais chargée deux fois | 96,46 % | 100 % |
| R8 | Montant strictement positif | 99,12 % | 100 % |

Le script [`sql/03_remediation.sql`](sql/03_remediation.sql) normalise les formats, reprend le CIN et l'IBAN de chaque client dans un référentiel, supprime les doublons et met en quarantaine ce qui ne peut pas être corrigé sans revenir à la source : 9 640 lignes propres, 360 en quarantaine, 180 copies supprimées.

### 5. Restituer

Le score global est la moyenne des 8 règles socle pondérée par leur criticité (critique 3, majeure 2). Les seuils de décision viennent du cours et sont écrits dans [`config/qualite/score.yaml`](config/qualite/score.yaml). Les 16 cas de test publiés dans OpenMetadata portent le nom de leur règle. Le [rapport qualité HTML](livrables/rapport_qualite_comex.html) s'adresse au comité exécutif ; le [rapport de projet PDF](livrables/rapport_projet.pdf) détaille toute la démarche.

## Organisation du dépôt

```
gouvernance-fraude/
├── livrables/        Ce qui se lit : rapports PDF et HTML, captures, présentation, score, Data Docs
├── docs/             Règle de pseudonymisation, dictionnaire de données, comparaison des classifications
├── notebooks/        Notebook Great Expectations exécuté (contrôles, score, impacts)
├── config/
│   ├── catalogue/    Descriptions, rôles, glossaire, classification, lineage (YAML poussé dans OpenMetadata)
│   ├── qualite/      Règles qualité et paramètres du score
│   └── ingestion/    Workflows d'ingestion OpenMetadata
├── sql/              Création des schémas, chargement, remédiation, vue prestataire, vue de contrôle
├── src/
│   ├── generation/   Générateur du jeu de données et du manifeste des défauts
│   ├── catalogue/    Envoi de la configuration à OpenMetadata, export du dictionnaire
│   ├── qualite/      Calcul du score, nommage des cas de test
│   ├── restitution/  Rapports HTML et PDF, présentation
│   └── captures/     Captures automatiques du catalogue
├── gx/               Contexte Great Expectations (suites, checkpoints, connexion à OpenMetadata)
├── data/raw/         Fichiers générés, manifeste des défauts, classeur Excel
├── docker/           Docker Compose d'OpenMetadata 2.1.2 et de la base du projet
├── scripts/          Lancement complet, initialisation et ingestion OpenMetadata
└── tests/            19 tests : générateur, pseudonymisation, score
```

Les dossiers `livrables/`, `config/`, `sql/`, `src/`, `data/` et `gx/` ont chacun un court README.

## Lancer le projet

Prérequis : Docker (6 Go de mémoire et 4 processeurs au moins), Python 3.12, Node.js et, sous Windows, Git Bash.

```bash
cp .env.example .env                 # renseigner POSTGRES_PASSWORD et PSEUDO_HMAC_KEY
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # .venv/bin/python sous Linux
.venv/Scripts/python -m playwright install chromium
bash scripts/tout_lancer.sh
```

[`scripts/tout_lancer.sh`](scripts/tout_lancer.sh) démarre OpenMetadata et la base, génère et charge les données, corrige, pseudonymise, ingère et documente le catalogue, exécute le notebook, prend les captures, produit les rapports et la présentation, puis lance les tests. Le premier démarrage d'OpenMetadata télécharge plusieurs gigaoctets d'images. Interface : http://localhost:8585.

## Limites connues

- Le k-anonymat de la vue du prestataire sur le couple (ville, tranche d'âge) vaut 2 : 8 combinaisons sur 72 regroupent moins de 5 clients. Il faudrait regrouper les villes rares par région.
- La règle de pseudonymisation est appliquée et testée, mais l'avis du DPO et du RSSI et l'autorisation de la CNDP restent à obtenir.
- Sur 587 dates mal formées, 291 ne sont rétablies qu'au jour près : l'heure ou les secondes avaient disparu dans le fichier source.
- L'interface d'OpenMetadata affiche « Rédigé par admin » sur les descriptions, car elle garde le premier auteur ; les modifications suivantes sont faites avec le compte d'Ilyas Ben Alla.
- Les données sont fictives, générées par [`src/generation/generer.py`](src/generation/generer.py) avec une graine fixe.

## Technologies et compétences

Gouvernance des données (catalogue, glossaire métier, rôles Data Owner et Data Steward, lineage), qualité des données (dimensions, règles, score pondéré, remédiation), protection des données personnelles (lois 09-08 et 05-20, pseudonymisation HMAC, k-anonymat), OpenMetadata (API REST, workflows d'ingestion), Great Expectations, PostgreSQL et SQL, Python (pandas, pytest, Playwright), Docker Compose.

## Auteur

Ilyas Ben Alla, élève ingénieur à l'École Centrale Casablanca, option sciences des données.
