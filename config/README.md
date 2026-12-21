# Configuration

Toute la gouvernance du projet est écrite ici, en YAML, plutôt que saisie à la main dans l'interface d'OpenMetadata. Les fichiers sont versionnés et réappliqués par script : si le catalogue est réinstallé, la documentation revient à l'identique.

## `catalogue/` : envoyé dans OpenMetadata par `src/catalogue/pousser_catalogue.py`

| Fichier | Contenu |
|---|---|
| [`descriptions.yaml`](catalogue/descriptions.yaml) | Description de chaque table et de chaque colonne (462 colonnes sur 44 tables et vues, phases 1 et 2 comprises) |
| [`roles.yaml`](catalogue/roles.yaml) | Utilisateur, domaine « Monétique et fraude », sept équipes (dont le comité IA et l'équipe IA de la phase 1) et propriétaire de chaque schéma |
| [`glossaire.yaml`](catalogue/glossaire.yaml) | Les 33 termes du glossaire (18 en phase 0, 8 ajoutés en phase 1, 7 en phase 2) : définition, synonymes, termes liés, colonnes rattachées |
| [`classification.yaml`](catalogue/classification.yaml) | Classifications Loi_09_08, Confidentialite, Qualite et Usage_IA (phase 1), tags par colonne et niveau de chaque table |
| [`lineage.yaml`](catalogue/lineage.yaml) | Les 22 liens de lineage des traitements SQL (10 en phase 0, 6 en phase 1, 6 en phase 2), qu'OpenMetadata ne peut pas déduire seul |

## `qualite/` : lu par le notebook

| Fichier | Contenu |
|---|---|
| [`regles.yaml`](qualite/regles.yaml) | Les 8 règles socle (R1 à R8) et les 9 complémentaires (C1 à C9) : expectation, colonne, dimension, criticité, justification, défauts visés |
| [`score.yaml`](qualite/score.yaml) | Poids par criticité, seuils de la décision go / no go, hypothèses chiffrées du cours |

## `ingestion/` : workflows lancés par `scripts/ingerer.sh`

Métadonnées, lineage des vues, profilage, et classification automatique (utilisée seulement pour la comparaison de `docs/comparaison_classification.md`). Le jeton d'accès est lu dans `.env`.

## `phase1/` : pilote de scoring des cartes

| Fichier | Contenu |
|---|---|
| [`criteres_go.yaml`](phase1/criteres_go.yaml) | Calendrier du pilote, critères de go du cours (p. 31), tableau de bord COMEX, hypothèses de la banque, garde-fous d'une IA de confiance |
| [`regles_qualite_cartes.yaml`](phase1/regles_qualite_cartes.yaml) | Porte qualité : 8 règles sur les opérations (Q1 à Q8), 2 sur les étiquettes (E1, E2), champs clés |
| [`variables.yaml`](phase1/variables.yaml) | Les 21 variables du modèle, leur libellé et leurs colonnes sources, et les colonnes volontairement exclues |

## `phase2/` : déploiement aux virements instantanés et à la banque mobile

| Fichier | Contenu |
|---|---|
| [`criteres_go.yaml`](phase2/criteres_go.yaml) | Go/no go à 60 % (p. 31), tableau de bord du mois 18, budget de latence, garde-fous dont la règle de sobriété complétée |
| [`regles_qualite_canaux.yaml`](phase2/regles_qualite_canaux.yaml) | Porte qualité des nouveaux canaux : V1 à V8 sur les opérations, S1 sur le rapprochement des silos |
| [`variables_v11.yaml`](phase2/variables_v11.yaml) | Libellés des trois variables de cumul du modèle cartes v1.1 |
