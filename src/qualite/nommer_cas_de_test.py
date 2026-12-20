"""Donne à chaque cas de test publié par Great Expectations dans OpenMetadata le nom et la justification de sa règle.

L'action de publication nomme un cas d'après l'expectation (« expect_column_values_to_match_regex ») : on ne sait
pas lequel est R3, R4 ou R5. Ce script relie chaque cas à sa règle de config/qualite/regles.yaml.
"""
import json
import re
import sys
from pathlib import Path

import requests
import yaml

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "catalogue"))
from connexion import OM, entetes  # noqa: E402

LIBELLES = {
    "R1": "Montant renseigné", "R2": "Date renseignée", "R3": "Date au format AAAA-MM-JJ HH:MM:SS",
    "R4": "CIN bien formé", "R5": "IBAN marocain bien formé", "R6": "Identifiant unique",
    "R7": "Même opération jamais chargée deux fois", "R8": "Montant strictement positif",
}


def serpent(nom):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", nom).lower()


def main():
    regles = yaml.safe_load(open(RACINE / "config" / "qualite" / "regles.yaml", encoding="utf-8"))["socle"]
    cle = {(r.get("colonne"), serpent(r["expectation"])): r for r in regles}
    h = entetes()
    cas = requests.get(f"{OM}/dataQuality/testCases", headers=h, params={"limit": 100}).json()["data"]
    n = 0
    for c in cas:
        morceaux = c["fullyQualifiedName"].split(".")
        type_ = morceaux[-1]
        colonne = morceaux[-2] if len(morceaux) == 6 else None
        r = cle.get((colonne, type_))
        if not r:
            continue
        perimetre = "données reçues" if ".depot." in c["fullyQualifiedName"] else "données corrigées"
        ops = [{"op": "add", "path": "/displayName", "value": f"{r['id']} · {LIBELLES[r['id']]} ({perimetre})"},
               {"op": "add", "path": "/description",
                "value": f"{r['justification']} Famille : {r['famille'].replace('_', ' ')}, dimension : {r['dimension']}, criticité : {r['criticite']}."}]
        requests.patch(f"{OM}/dataQuality/testCases/{c['id']}", headers={**h, "Content-Type": "application/json-patch+json"},
                       data=json.dumps(ops)).raise_for_status()
        n += 1
    print(f"{n} cas de test nommés")


if __name__ == "__main__":
    main()
