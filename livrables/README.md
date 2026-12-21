# Livrables

Ce dossier rassemble ce qui se lit sans lancer le projet. Tout y est produit par les scripts du dépôt (voir `scripts/tout_lancer.sh`) à partir de `score_qualite.json` et du catalogue OpenMetadata.

| Fichier | Contenu |
|---|---|
| [`rapport_projet.pdf`](rapport_projet.pdf) | Rapport complet du projet (55 pages), phases 0 et 1 : partie I, les cinq étapes de l'énoncé avec leurs captures ; partie II, le pilote de scoring des cartes, du cadrage à la décision du comité IA ; traçabilité, limites, annexes |
| [`phase1/`](phase1/) | Phase 1 : `resultats_pilote.json` (tous les chiffres du pilote), `modele_scoring_cartes.joblib` (le modèle et son seuil), `figures/` |
| [`rapport_qualite_comex.html`](rapport_qualite_comex.html) | Rapport qualité destiné au comité exécutif : score avant et après correction, décision, coût des défauts en dirhams. À ouvrir dans un navigateur, il ne dépend d'aucune ressource externe |
| [`restitution_comex.pptx`](restitution_comex.pptx) | Présentation de synthèse pour le COMEX (13 diapositives, avec notes de l'orateur) |
| [`score_qualite.json`](score_qualite.json) | Tous les chiffres du projet, écrits par le notebook : score par règle et par dimension, décision, matrice de détection des défauts, impacts en MAD |
| [`captures/`](captures/) | 18 captures du catalogue OpenMetadata, prises automatiquement par `src/captures/capturer.py` (01 à 12 à la fin de la phase 0, 13 à 18 pour la phase 1) |
| [`gx_data_docs/`](gx_data_docs/index.html) | Data Docs générés par Great Expectations : détail ligne par ligne de chaque exécution des règles |

## Captures du catalogue

| N° | Ce qu'elle montre | Étape |
|---|---|---|
| [01](captures/01_service_postgres_ingere.png) | Service PostgreSQL ingéré, base et schémas | 1. Installer |
| [02](captures/02_table_transactions_description.png) | Table des transactions décrite, propriétaire et domaine | 2. Documenter |
| [03](captures/03_data_owner_et_roles.png) | Les sept équipes de gouvernance (cinq de la phase 0, le comité IA et l'équipe IA de la phase 1) | 2. Documenter |
| [04](captures/04_glossaire_termes.png) | Glossaire unique « Monétique et fraude », 26 termes approuvés (18 de la phase 0, 8 de la phase 1) | 2. Documenter |
| [05](captures/05_glossaire_terme_fraude_averee.png) | Fiche du terme « Fraude avérée » | 2. Documenter |
| [06](captures/06_tags_donnees_personnelles.png) | Colonne CIN taguée (Secret, IdentifiantNational, Sensitive) | 3. Classer |
| [07](captures/07_classification_confidentialite.png) | Classification interne de confidentialité | 3. Classer |
| [08](captures/08_lineage_depot_vers_prestataire.png) | Lineage, du fichier reçu à la vue du prestataire | 1 et 3 |
| [09](captures/09_vue_prestataire_pseudonymisee.png) | Vue pseudonymisée du prestataire | 3. Classer |
| [10](captures/10_profilage_completude.png) | Profilage de la table brute | 1. Installer |
| [11](captures/11_data_quality_resultats_gx.png) | Résultats Great Expectations sur les données reçues : 8 échecs | 5. Restituer |
| [12](captures/12_data_quality_apres_correction.png) | Les mêmes règles après correction : 8 succès | 5. Restituer |
| [13](captures/13_p1_registre_modele_ia.png) | Le modèle de scoring inscrit au registre des systèmes d'IA | Phase 1 |
| [14](captures/14_p1_variables_du_modele.png) | Les 21 variables du modèle, reliées à leurs colonnes sources | Phase 1 |
| [15](captures/15_p1_lineage_modele.png) | Lineage : vue d'entraînement, modèle, journal du pilote | Phase 1 |
| [16](captures/16_p1_vue_entrainement_pseudonymisee.png) | Vue d'entraînement pseudonymisée, colonnes taguées VariableModele | Phase 1 |
| [17](captures/17_p1_porte_qualite_cartes.png) | Porte qualité de l'historique cartes après correction | Phase 1 |
| [18](captures/18_p1_glossaire_mode_parallele.png) | Terme de glossaire « Mode parallèle », ajouté en phase 1 | Phase 1 |

Toutes les captures montrent le catalogue final, après la phase 1. Elles sont prises en haute définition (2 416 pixels de large).
