# Code source

| Dossier | Fichier | Rôle |
|---|---|---|
| `generation/` | [`generer.py`](generation/generer.py) | Génère les transactions, alertes et fraudes avérées (graine fixe 2026), injecte les 16 types de défauts et écrit le manifeste |
| `catalogue/` | [`pousser_catalogue.py`](catalogue/pousser_catalogue.py) | Envoie `config/catalogue/*.yaml` dans OpenMetadata par son API : descriptions, rôles, glossaire, tags, lineage |
| | [`exporter_dictionnaire.py`](catalogue/exporter_dictionnaire.py) | Exporte le dictionnaire de données depuis le catalogue vers `docs/dictionnaire_donnees.md` |
| | [`connexion.py`](catalogue/connexion.py) | Adresse d'OpenMetadata et jeton d'accès, lus dans `.env` |
| `qualite/` | [`score.py`](qualite/score.py) | Calcule le score pondéré et la décision go / no go |
| | [`nommer_cas_de_test.py`](qualite/nommer_cas_de_test.py) | Donne aux cas de test publiés dans OpenMetadata le nom et la justification de leur règle (R1 à R8 ; Q1 à Q8, E1, E2 pour la phase 1 ; V1 à V8, S1 pour la phase 2) |
| `restitution/` | [`rapport_projet.py`](restitution/rapport_projet.py) | Produit le rapport de projet PDF (phases 0, 1 et 2 ; la partie III est dans `rapport_phase2.py`) |
| | [`latex.py`](restitution/latex.py) | Mise en page LaTeX du rapport (XeLaTeX) : chapitres, tableaux, figures, renvois, sommaire ; schéma de la chaîne en TikZ |
| | [`mise_en_page.py`](restitution/mise_en_page.py) | Ancienne mise en page HTML (Paged.js), gardée pour mémoire |
| | [`rapport.py`](restitution/rapport.py) | Produit le rapport qualité HTML pour le COMEX |
| | [`support.js`](restitution/support.js) | Produit la présentation `.pptx` (Node.js, dépendances dans `package.json`) |
| `captures/` | [`capturer.py`](captures/capturer.py) | Prend les 23 captures du catalogue avec Playwright (12 pour la phase 0, 6 pour la phase 1, 5 pour la phase 2) |

Le notebook [`notebooks/controle_qualite_gx.ipynb`](../notebooks/controle_qualite_gx.ipynb) appelle `qualite/score.py` et écrit `livrables/score_qualite.json`, dont dépendent tous les livrables.

## Phase 1 : `phase1/`

| Fichier | Rôle |
|---|---|
| [`generer_cartes.py`](phase1/generer_cartes.py) | Historique fictif de 3 000 cartes (chauffe, 24 mois étiquetés, 6 mois de pilote), moteur de règles actuel, défauts P01 à P08 |
| [`porte_qualite.py`](phase1/porte_qualite.py) | Porte qualité Great Expectations avant tout entraînement, publiée dans OpenMetadata |
| [`variables.py`](phase1/variables.py) | Les 21 variables, calculées avec le seul passé de la carte, sur la vue pseudonymisée |
| [`modele.py`](phase1/modele.py) | Découpage dans le temps, trois candidats, seuil qui minimise pertes et coût des alertes, indicateurs |
| [`controles_ia.py`](phase1/controles_ia.py) | Équité, tests d'attaque, raisons de chaque alerte, dérive (PSI) |
| [`pilote.py`](phase1/pilote.py) | La phase 1 de bout en bout et la décision du comité IA ; écrit `livrables/phase1/resultats_pilote.json` |
| [`publier_om.py`](phase1/publier_om.py) | Inscrit le modèle au registre OpenMetadata : variables reliées aux colonnes, lineage, tags d'usage |
| [`figures.py`](phase1/figures.py) | Les cinq figures de la phase 1 |
| [`commun.py`](phase1/commun.py) | Chemins, connexion à la base, lecture de la configuration |

## Phase 2 : `phase2/`

| Fichier | Rôle |
|---|---|
| [`conditions_phase1.py`](phase2/conditions_phase1.py) | Lève la condition C1 : modèle cartes v1.1 (cumul sur 7 jours, fraudes fractionnées à l'entraînement) ; écrit `livrables/phase2/conditions_phase1.json` |
| [`generer_canaux.py`](phase2/generer_canaux.py) | Virements instantanés, paiements mobiles et journal de la banque mobile des mêmes 3 000 clients, comptes mules, moteur de règles qui alerte après l'exécution, défauts Q01 à Q05 |
| [`porte_qualite_canaux.py`](phase2/porte_qualite_canaux.py) | Porte qualité V1 à V8 et règle de rapprochement S1, publiées dans OpenMetadata |
| [`variables_canaux.py`](phase2/variables_canaux.py) | Les 21 variables, dont 8 qui croisent les silos, calculées sans information du futur |
| [`deploiement.py`](phase2/deploiement.py) | La phase 2 de bout en bout : candidats, règle de sobriété, apport des silos, rejeu tous canaux, latence, équité, attaques, dérive, journal, décision ; écrit `livrables/phase2/resultats_deploiement.json` |
| [`publier_om.py`](phase2/publier_om.py) | Inscrit le modèle des nouveaux canaux au registre OpenMetadata et passe le modèle cartes en v1.1 |
| [`figures_canaux.py`](phase2/figures_canaux.py) | Les quatre figures de la phase 2 |
