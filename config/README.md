# Configuration

Toute la gouvernance du projet est écrite ici, en YAML, plutôt que saisie à la main dans l'interface d'OpenMetadata. Les fichiers sont versionnés et réappliqués par script : si le catalogue est réinstallé, la documentation revient à l'identique.

## `catalogue/` : envoyé dans OpenMetadata par `src/catalogue/pousser_catalogue.py`

| Fichier | Contenu |
|---|---|
| [`descriptions.yaml`](catalogue/descriptions.yaml) | Description de chaque table et de chaque colonne (168 colonnes) |
| [`roles.yaml`](catalogue/roles.yaml) | Utilisateur, domaine « Monétique et fraude », cinq équipes et propriétaire de chaque schéma |
| [`glossaire.yaml`](catalogue/glossaire.yaml) | Les 18 termes du glossaire : définition, synonymes, termes liés, colonnes rattachées |
| [`classification.yaml`](catalogue/classification.yaml) | Classifications Loi_09_08, Confidentialite et Qualite, tags par colonne et niveau de chaque table |
| [`lineage.yaml`](catalogue/lineage.yaml) | Les 10 liens de lineage des traitements SQL, qu'OpenMetadata ne peut pas déduire seul |

## `qualite/` : lu par le notebook

| Fichier | Contenu |
|---|---|
| [`regles.yaml`](qualite/regles.yaml) | Les 8 règles socle (R1 à R8) et les 9 complémentaires (C1 à C9) : expectation, colonne, dimension, criticité, justification, défauts visés |
| [`score.yaml`](qualite/score.yaml) | Poids par criticité, seuils de la décision go / no go, hypothèses chiffrées du cours |

## `ingestion/` : workflows lancés par `scripts/ingerer.sh`

Métadonnées, lineage des vues, profilage, et classification automatique (utilisée seulement pour la comparaison de `docs/comparaison_classification.md`). Le jeton d'accès est lu dans `.env`.
