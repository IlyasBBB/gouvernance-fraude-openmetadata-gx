#!/usr/bin/env bash
# Rejoue toute la chaîne, des données aux livrables. Prérequis : Docker, Python 3.12, Node.js, un fichier .env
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

echo "3. Catalogue OpenMetadata"
"$PY" scripts/initialiser_om.py
bash scripts/ingerer.sh metadonnees
bash scripts/ingerer.sh lineage
bash scripts/ingerer.sh profiler
"$PY" src/catalogue/pousser_catalogue.py
"$PY" src/catalogue/exporter_dictionnaire.py

echo "4. Contrôles qualité, score et publication"
(cd notebooks && "../$PY" -m jupyter nbconvert --to notebook --execute --inplace controle_qualite_gx.ipynb)
"$PY" src/qualite/nommer_cas_de_test.py

echo "5. Livrables"
"$PY" src/restitution/rapport.py
"$PY" src/restitution/rapport_projet.py
(cd src/restitution && npm install --silent) && node src/restitution/support.js
"$PY" src/captures/capturer.py
"$PY" -m pytest -q tests
echo "Terminé."
