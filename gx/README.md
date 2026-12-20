# Contexte Great Expectations

Dossier de configuration de Great Expectations 1.25, créé et mis à jour par le notebook [`notebooks/controle_qualite_gx.ipynb`](../notebooks/controle_qualite_gx.ipynb). Les règles elles-mêmes sont décrites dans [`config/qualite/regles.yaml`](../config/qualite/regles.yaml) ; ce dossier en est la traduction dans le format de Great Expectations.

| Dossier | Contenu |
|---|---|
| `expectations/` | Les trois suites : `socle_brut` (8 règles sur les données reçues), `complementaires_brut` (9 règles), `socle_corrige` (8 règles sur les données corrigées) |
| `validation_definitions/` | Association de chaque suite à la vue qu'elle contrôle |
| `checkpoints/` | Exécution de chaque suite et actions associées : mise à jour des Data Docs, publication des résultats dans OpenMetadata |
| `openmetadata/` | Connexion utilisée par l'action de publication vers OpenMetadata (le jeton est lu dans `.env`) |

Les Data Docs produits sont copiés dans [`livrables/gx_data_docs/`](../livrables/gx_data_docs/index.html).
