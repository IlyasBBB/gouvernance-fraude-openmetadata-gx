"""Prépare une installation neuve d'OpenMetadata pour les scripts du projet.

- récupère le jeton du bot d'ingestion et l'écrit dans .env (OM_JWT_TOKEN) ;
- crée le compte d'Ilyas Ben Alla (administrateur) avec le mot de passe OM_USER_PASSWORD de .env,
  généré s'il est absent. Les scripts de catalogue et de captures se connectent avec ce compte.
Utilise une seule fois le compte administrateur par défaut de l'installation locale.
"""
import base64
import secrets
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parents[1]
ENV = RACINE / ".env"
OM = "http://localhost:8585/api/v1"
UTILISATEUR = {"name": "ilyas.benalla", "email": "ilyas.benalla@outlook.fr", "displayName": "Ilyas Ben Alla"}


def lire_env():
    return dict(l.strip().split("=", 1) for l in ENV.read_text(encoding="utf-8").splitlines() if "=" in l and not l.startswith("#"))


def ecrire_env(cle, valeur):
    lignes = ENV.read_text(encoding="utf-8").splitlines()
    lignes = [l for l in lignes if not l.startswith(f"{cle}=")] + [f"{cle}={valeur}"]
    ENV.write_text("\n".join(lignes) + "\n", encoding="utf-8")


def main():
    jeton = requests.post(f"{OM}/users/login", json={"email": "admin@open-metadata.org",
                                                      "password": base64.b64encode(b"admin").decode()}).json()["accessToken"]
    h = {"Authorization": f"Bearer {jeton}"}

    bot = requests.get(f"{OM}/bots/name/ingestion-bot", headers=h).json()["botUser"]["id"]
    ecrire_env("OM_JWT_TOKEN", requests.get(f"{OM}/users/token/{bot}", headers=h).json()["JWTToken"])

    mdp = lire_env().get("OM_USER_PASSWORD") or f"Gv{secrets.token_hex(6)}!Fr"
    ecrire_env("OM_USER_PASSWORD", mdp)
    r = requests.get(f"{OM}/users/name/{UTILISATEUR['name']}", headers=h)
    if r.status_code == 404:
        requests.post(f"{OM}/users", headers=h, json={**UTILISATEUR, "isAdmin": True}).raise_for_status()
    else:
        requests.patch(f"{OM}/users/{r.json()['id']}", headers={**h, "Content-Type": "application/json-patch+json"},
                       json=[{"op": "replace", "path": "/isAdmin", "value": True}]).raise_for_status()
    requests.put(f"{OM}/users/changePassword", headers=h, json={
        "username": UTILISATEUR["name"], "newPassword": mdp, "confirmPassword": mdp, "requestType": "USER"}).raise_for_status()
    test = requests.post(f"{OM}/users/login", json={"email": UTILISATEUR["email"], "password": base64.b64encode(mdp.encode()).decode()})
    test.raise_for_status()
    print("jeton du bot et compte Ilyas Ben Alla prêts")


if __name__ == "__main__":
    main()
