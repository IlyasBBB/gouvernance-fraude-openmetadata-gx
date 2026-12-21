"""Donne à chaque cas de test publié par Great Expectations dans OpenMetadata le nom et la justification de sa règle.

L'action de publication nomme un cas d'après l'expectation (« expect_column_values_to_match_regex ») : on ne sait
pas lequel est R3, R4 ou R5. Ce script relie chaque cas à sa règle : config/qualite/regles.yaml pour la phase 0
(vues des transactions), config/phase1/regles_qualite_cartes.yaml pour la porte qualité de la phase 1 (vues cartes),
config/phase2/regles_qualite_canaux.yaml pour celle de la phase 2 (virements instantanés et paiements mobiles).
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
    # phase 1 : porte qualité de l'historique cartes
    "Q1": "Montant renseigné", "Q2": "Horodatage renseigné", "Q3": "Code MCC renseigné",
    "Q4": "Horodatage au format AAAA-MM-JJ HH:MM:SS", "Q5": "Montant au format 1234.56", "Q6": "Clé de Luhn de la carte juste",
    "Q7": "Code pays en deux majuscules", "Q8": "Identifiant d'opération unique",
    "E1": "Fraude rattachée à une opération connue", "E2": "Fraude confirmée après l'opération",
    # phase 2 : porte qualité des virements instantanés et paiements mobiles
    "V1": "Montant renseigné", "V2": "Horodatage renseigné", "V3": "Client renseigné", "V4": "Montant au format 1234.56",
    "V5": "IBAN bénéficiaire valide", "V6": "Identifiant d'opération unique", "V7": "Horodatage au format AAAA-MM-JJ HH:MM:SS",
    "V8": "Type d'opération connu", "S1": "Client retrouvé parmi les porteurs de carte",
}
# table contrôlée -> (règles, périmètre affiché)
PHASE0 = {"v_transactions_typees": "données reçues", "v_transactions_controle": "données corrigées"}
PHASE1 = {"v_operations_cartes_typees": "phase 1, données reçues", "v_operations_cartes_controle": "phase 1, données corrigées",
          "v_etiquettes_cartes_brutes": "phase 1, étiquettes reçues", "v_etiquettes_cartes_controle": "phase 1, étiquettes corrigées"}
PHASE2 = {"v_operations_canaux_typees": "phase 2, données reçues", "v_operations_canaux_controle": "phase 2, données corrigées",
          "v_rapprochement_canaux": "phase 2, rapprochement des silos"}


def serpent(nom):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", nom).lower()


def main():
    socle = yaml.safe_load(open(RACINE / "config" / "qualite" / "regles.yaml", encoding="utf-8"))["socle"]
    p1 = yaml.safe_load(open(RACINE / "config" / "phase1" / "regles_qualite_cartes.yaml", encoding="utf-8"))
    cles = {"phase0": {(r.get("colonne"), serpent(r["expectation"])): r for r in socle},
            "phase1": {(r.get("colonne"), serpent(r["expectation"])): r for r in p1["operations"] + p1["etiquettes"]}}
    p2 = yaml.safe_load(open(RACINE / "config" / "phase2" / "regles_qualite_canaux.yaml", encoding="utf-8"))
    cles["phase2"] = {(r.get("colonne"), serpent(r["expectation"])): r for r in p2["operations"] + p2["rapprochement"]}
    h = entetes()
    cas = requests.get(f"{OM}/dataQuality/testCases", headers=h, params={"limit": 1000}).json()["data"]
    n = 0
    for c in cas:
        morceaux = c["fullyQualifiedName"].split(".")
        type_ = morceaux[-1]
        colonne = morceaux[-2] if len(morceaux) == 6 else None
        table = morceaux[3]
        if table in PHASE0:
            r, perimetre = cles["phase0"].get((colonne, type_)), PHASE0[table]
        elif table in PHASE1:
            r, perimetre = cles["phase1"].get((colonne, type_)), PHASE1[table]
        elif table in PHASE2:
            r, perimetre = cles["phase2"].get((colonne, type_)), PHASE2[table]
        else:
            continue
        if not r:
            continue
        details = f"Famille : {r['famille'].replace('_', ' ')}, d" if "famille" in r else "D"
        ops = [{"op": "add", "path": "/displayName", "value": f"{r['id']} · {LIBELLES[r['id']]} ({perimetre})"},
               {"op": "add", "path": "/description",
                "value": f"{r['justification']} {details}imension : {r['dimension']}, criticité : {r['criticite']}."}]
        requests.patch(f"{OM}/dataQuality/testCases/{c['id']}", headers={**h, "Content-Type": "application/json-patch+json"},
                       data=json.dumps(ops)).raise_for_status()
        n += 1
    print(f"{n} cas de test nommés")


if __name__ == "__main__":
    main()
