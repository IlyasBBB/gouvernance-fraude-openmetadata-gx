# Livrables

Ce dossier rassemble ce qui se lit sans lancer le projet. Tout y est produit par les scripts du dépôt (voir `scripts/tout_lancer.sh`) à partir de `score_qualite.json` et du catalogue OpenMetadata.

| Fichier | Contenu |
|---|---|
| [`rapport_projet.pdf`](rapport_projet.pdf) | Rapport complet du projet (29 pages) : contexte, architecture, les cinq étapes avec leurs captures, règles, résultats, score, limites, annexes |
| [`rapport_qualite_comex.html`](rapport_qualite_comex.html) | Rapport qualité destiné au comité exécutif : score avant et après correction, décision, coût des défauts en dirhams. À ouvrir dans un navigateur, il ne dépend d'aucune ressource externe |
| [`restitution_comex.pptx`](restitution_comex.pptx) | Présentation de synthèse pour le COMEX (13 diapositives, avec notes de l'orateur) |
| [`score_qualite.json`](score_qualite.json) | Tous les chiffres du projet, écrits par le notebook : score par règle et par dimension, décision, matrice de détection des défauts, impacts en MAD |
| [`captures/`](captures/) | 12 captures du catalogue OpenMetadata, prises automatiquement par `src/captures/capturer.py` |
| [`gx_data_docs/`](gx_data_docs/index.html) | Data Docs générés par Great Expectations : détail ligne par ligne de chaque exécution des règles |

## Captures du catalogue

| N° | Ce qu'elle montre | Étape |
|---|---|---|
| [01](captures/01_service_postgres_ingere.png) | Service PostgreSQL ingéré, base et schémas | 1. Installer |
| [02](captures/02_table_transactions_description.png) | Table des transactions décrite, propriétaire et domaine | 2. Documenter |
| [03](captures/03_data_owner_et_roles.png) | Les cinq équipes de gouvernance et leur rôle | 2. Documenter |
| [04](captures/04_glossaire_termes.png) | Glossaire « Monétique et fraude », 18 termes approuvés | 2. Documenter |
| [05](captures/05_glossaire_terme_fraude_averee.png) | Fiche du terme « Fraude avérée » | 2. Documenter |
| [06](captures/06_tags_donnees_personnelles.png) | Colonne CIN taguée (Secret, IdentifiantNational, Sensitive) | 3. Classer |
| [07](captures/07_classification_confidentialite.png) | Classification interne de confidentialité | 3. Classer |
| [08](captures/08_lineage_depot_vers_prestataire.png) | Lineage, du fichier reçu à la vue du prestataire | 1 et 3 |
| [09](captures/09_vue_prestataire_pseudonymisee.png) | Vue pseudonymisée du prestataire | 3. Classer |
| [10](captures/10_profilage_completude.png) | Profilage de la table brute | 1. Installer |
| [11](captures/11_data_quality_resultats_gx.png) | Résultats Great Expectations sur les données reçues : 8 échecs | 5. Restituer |
| [12](captures/12_data_quality_apres_correction.png) | Les mêmes règles après correction : 8 succès | 5. Restituer |
