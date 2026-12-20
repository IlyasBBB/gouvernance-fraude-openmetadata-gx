"""Connexion à OpenMetadata avec le compte d'Ilyas Ben Alla (mot de passe dans .env, jamais versionné)."""
import base64
import os
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parents[2]
OM = os.environ.get("OM_HOST", "http://localhost:8585") + "/api/v1"
EMAIL = "ilyas.benalla@outlook.fr"


def mot_de_passe():
    env = dict(l.strip().split("=", 1) for l in open(RACINE / ".env", encoding="utf-8") if "=" in l and not l.startswith("#"))
    return env["OM_USER_PASSWORD"]


def entetes():
    r = requests.post(f"{OM}/users/login", json={"email": EMAIL, "password": base64.b64encode(mot_de_passe().encode()).decode()})
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['accessToken']}"}
