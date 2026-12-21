"""Exporte le dictionnaire de données depuis OpenMetadata vers docs/dictionnaire_donnees.md.

Le fichier est produit à partir du catalogue, jamais écrit à la main : il reste aligné sur ce qu'affiche OpenMetadata.
"""
import os
import sys
from datetime import date
from pathlib import Path

import requests

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "catalogue"))
from connexion import entetes  # noqa: E402
OM = os.environ.get("OM_HOST", "http://localhost:8585") + "/api/v1"
ORDRE = ["depot", "referentiel", "operations", "fraude", "qualite", "prestataire", "ia"]


def main():
    h = entetes()
    tables = requests.get(f"{OM}/tables", headers=h, params={"limit": 100, "fields": "columns,owners,tags"}).json()["data"]
    tables.sort(key=lambda t: (ORDRE.index(t["databaseSchema"]["name"]), t["name"]))
    # couverture du glossaire : colonnes de toutes les tables rattachées à au moins un terme
    colonnes = [c for t in tables for c in t["columns"]]
    nb_colonnes = len(colonnes)
    nb_couvertes = sum(any(x["source"] == "Glossary" for x in c.get("tags", [])) for c in colonnes)
    print(f"couverture du glossaire : {nb_couvertes}/{nb_colonnes}")

    sortie = [
        "# Dictionnaire de données",
        "",
        f"Export du catalogue OpenMetadata (service `banque_fraude_pg`) du {date.today():%d/%m/%Y}, "
        "produit par `src/catalogue/exporter_dictionnaire.py`. Pour le modifier, changer "
        "`config/catalogue/*.yaml`, pousser avec `src/catalogue/pousser_catalogue.py`, puis relancer l'export.",
        "",
        f"{len(tables)} tables et vues, {nb_colonnes} colonnes. Couverture du glossaire : {nb_couvertes} colonnes sur "
        f"{nb_colonnes} rattachées à au moins un terme, soit {f'{100 * nb_couvertes / nb_colonnes:.1f}'.replace('.', ',')} %.",
        "",
    ]
    for t in tables:
        tags = lambda objet, source: ", ".join((x.get("displayName") or x["tagFQN"].split(".", 1)[-1]) if source == "Glossary" else x["tagFQN"]
                                               for x in objet.get("tags", []) if x["source"] == source)
        owner = ", ".join(o.get("displayName", o["name"]) for o in t.get("owners", []))
        sortie += [f"## {t['databaseSchema']['name']}.{t['name']}", "",
                   " ".join(t.get("description", "").split()), "",
                   f"Type : {t['tableType']}. Propriétaire : {owner}. Classification : {tags(t, 'Classification') or 'aucune'}.", "",
                   "| Colonne | Type | Description | Tags | Terme du glossaire |",
                   "|---|---|---|---|---|"]
        for c in t["columns"]:
            desc = " ".join(c.get("description", "").split()).replace("|", "/")
            sortie.append(f"| {c['name']} | {c['dataType']} | {desc} | {tags(c, 'Classification')} | {tags(c, 'Glossary')} |")
        sortie.append("")
    (RACINE / "docs" / "dictionnaire_donnees.md").write_text("\n".join(sortie), encoding="utf-8")
    print(f"{len(tables)} tables exportées")


if __name__ == "__main__":
    main()
