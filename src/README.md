# Code source

| Dossier | Fichier | Rôle |
|---|---|---|
| `generation/` | [`generer.py`](generation/generer.py) | Génère les transactions, alertes et fraudes avérées (graine fixe 2026), injecte les 16 types de défauts et écrit le manifeste |
| `catalogue/` | [`pousser_catalogue.py`](catalogue/pousser_catalogue.py) | Envoie `config/catalogue/*.yaml` dans OpenMetadata par son API : descriptions, rôles, glossaire, tags, lineage |
| | [`exporter_dictionnaire.py`](catalogue/exporter_dictionnaire.py) | Exporte le dictionnaire de données depuis le catalogue vers `docs/dictionnaire_donnees.md` |
| | [`connexion.py`](catalogue/connexion.py) | Adresse d'OpenMetadata et jeton d'accès, lus dans `.env` |
| `qualite/` | [`score.py`](qualite/score.py) | Calcule le score pondéré et la décision go / no go |
| | [`nommer_cas_de_test.py`](qualite/nommer_cas_de_test.py) | Donne aux cas de test publiés dans OpenMetadata le nom et la justification de leur règle (R1 à R8) |
| `restitution/` | [`rapport_projet.py`](restitution/rapport_projet.py) | Produit le rapport de projet PDF |
| | [`rapport.py`](restitution/rapport.py) | Produit le rapport qualité HTML pour le COMEX |
| | [`support.js`](restitution/support.js) | Produit la présentation `.pptx` (Node.js, dépendances dans `package.json`) |
| `captures/` | [`capturer.py`](captures/capturer.py) | Prend les 12 captures du catalogue avec Playwright |

Le notebook [`notebooks/controle_qualite_gx.ipynb`](../notebooks/controle_qualite_gx.ipynb) appelle `qualite/score.py` et écrit `livrables/score_qualite.json`, dont dépendent tous les livrables.
