#!/usr/bin/env bash
# Rejoue toute la chaîne, des données aux livrables. Prérequis : Docker, Python 3.12, Node.js, XeLaTeX (MiKTeX ou TeX Live), un fichier .env
# (copie de .env.example avec POSTGRES_PASSWORD et PSEUDO_HMAC_KEY remplis).
# Usage (Git Bash ou Linux) : bash scripts/tout_lancer.sh
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
PY=.venv/Scripts/python; [ -x "$PY" ] || PY=.venv/bin/python
set -a; source .env; set +a

echo "1. OpenMetadata et base du projet"
docker compose -f docker/docker-compose-postgres.yml -p openmetadata up -d
docker compose --env-file .env -f docker/docker-compose.projet.yml up -d --wait
until curl -sf http://localhost:8585/api/v1/system/version >/dev/null; do sleep 10; done

echo "2. Données fictives et chargement"
"$PY" src/generation/generer.py
docker exec fraude-db psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /sql/01_schemas.sql -f /sql/02_depot.sql -f /sql/03_remediation.sql
docker exec fraude-db psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v cle="$PSEUDO_HMAC_KEY" -f /sql/04_prestataire.sql
docker exec fraude-db psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /sql/05_vue_controle.sql
# phase 1 : historique des cartes
"$PY" src/phase1/generer_cartes.py
docker exec fraude-db psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /sql/10_depot_cartes.sql -f /sql/11_remediation_cartes.sql -f /sql/12_vue_entrainement.sql -f /sql/13_vues_controle_cartes.sql
# phase 2 : virements instantanés et banque mobile (mêmes clients que la phase 1)
"$PY" src/phase2/generer_canaux.py
docker exec fraude-db psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /sql/14_depot_canaux.sql -f /sql/15_remediation_canaux.sql -f /sql/16_vues_canaux.sql

echo "3. Catalogue OpenMetadata"
"$PY" scripts/initialiser_om.py
bash scripts/ingerer.sh metadonnees
bash scripts/ingerer.sh lineage
bash scripts/ingerer.sh profiler
"$PY" src/catalogue/pousser_catalogue.py
"$PY" src/catalogue/exporter_dictionnaire.py

echo "4. Contrôles qualité, score et publication"
(cd notebooks && "../$PY" -m jupyter nbconvert --to notebook --execute --inplace controle_qualite_gx.ipynb)

echo "5. Phase 1 : porte qualité, pilote du modèle de scoring, publication du modèle"
(cd notebooks && "../$PY" -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 phase1_pilote_cartes.ipynb)
"$PY" src/phase1/publier_om.py

echo "6. Phase 2 : conditions de la phase 1, déploiement aux virements et au mobile, publication"
"$PY" src/phase2/conditions_phase1.py
(cd notebooks && "../$PY" -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1800 phase2_deploiement.ipynb)
"$PY" src/phase2/publier_om.py
"$PY" src/qualite/nommer_cas_de_test.py

echo "7. Livrables"
"$PY" src/captures/capturer.py
"$PY" src/restitution/rapport.py
(cd src/restitution && npm install --silent)   # pptxgenjs (présentation)
"$PY" src/restitution/rapport_projet.py
node src/restitution/support.js
"$PY" -m pytest -q tests
echo "Terminé."
