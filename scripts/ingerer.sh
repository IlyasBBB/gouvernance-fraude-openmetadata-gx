#!/usr/bin/env bash
# Lance un workflow d'ingestion OpenMetadata dans le conteneur openmetadata_ingestion.
# Usage : bash scripts/ingerer.sh metadonnees|lineage|profiler
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; source .env; set +a
modele="config/ingestion/postgres_$1.yaml"
rendu=".workflow_rendu.yaml"   # contient des secrets : ignoré par git, supprimé après usage
python -c "import os,sys; print(os.path.expandvars(open(sys.argv[1],encoding='utf-8').read()))" "$modele" > "$rendu"
MSYS_NO_PATHCONV=1 docker cp "$rendu" openmetadata_ingestion:/tmp/workflow.yaml
rm -f "$rendu"
mode=ingest; [ "$1" = profiler ] && mode=profile; [[ "$1" == *classif* ]] && mode=classify
MSYS_NO_PATHCONV=1 docker exec openmetadata_ingestion metadata "$mode" -c /tmp/workflow.yaml
MSYS_NO_PATHCONV=1 docker exec -u root openmetadata_ingestion rm -f /tmp/workflow.yaml
