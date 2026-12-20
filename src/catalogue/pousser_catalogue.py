"""Applique la documentation versionnée (config/catalogue/*.yaml) dans OpenMetadata, par l'API REST.

Rejouable : les créations utilisent PUT (créer ou mettre à jour), les modifications de tables un JSON Patch.
Usage : python src/catalogue/pousser_catalogue.py
"""
import json
import os
import sys
from pathlib import Path

import requests
import yaml

RACINE = Path(__file__).resolve().parents[2]
CONF = RACINE / "config" / "catalogue"
OM = os.environ.get("OM_HOST", "http://localhost:8585") + "/api/v1"
sys.path.insert(0, str(RACINE / "src" / "generation"))
from generer import CHAMPS_CLES  # noqa: E402

sys.path.insert(0, str(RACINE / "src" / "catalogue"))
from connexion import entetes  # noqa: E402


def lire(nom):
    return yaml.safe_load(open(CONF / nom, encoding="utf-8"))


class Api:
    def __init__(self):
        self.h = entetes()

    def get(self, chemin, **params):
        r = requests.get(f"{OM}/{chemin}", headers=self.h, params=params)
        r.raise_for_status()
        return r.json() if r.text else {}

    def put(self, chemin, corps):
        r = requests.put(f"{OM}/{chemin}", headers=self.h, json=corps)
        if not r.ok:
            raise RuntimeError(f"PUT {chemin} : {r.status_code} {r.text[:300]}")
        return r.json() if r.text else {}

    def patch(self, chemin, operations):
        if not operations:
            return
        r = requests.patch(f"{OM}/{chemin}", headers={**self.h, "Content-Type": "application/json-patch+json"},
                           data=json.dumps(operations))
        if not r.ok:
            raise RuntimeError(f"PATCH {chemin} : {r.status_code} {r.text[:300]}")


def label(fqn, source="Classification"):
    return {"tagFQN": fqn, "source": source, "labelType": "Manual", "state": "Confirmed"}


def main():
    api = Api()
    desc, roles, glos, classif = lire("descriptions.yaml"), lire("roles.yaml"), lire("glossaire.yaml"), lire("classification.yaml")
    service, base = desc["service"], desc["base"]

    # 1. Utilisateur, équipes, domaine
    u = roles["utilisateur"]
    try:
        user = api.get(f"users/name/{u['nom']}")
    except requests.HTTPError:
        user = requests.post(f"{OM}/users", headers=api.h, json={
            "name": u["nom"], "email": u["email"], "displayName": u["nom_affiche"],
            "description": "Tient les rôles : " + ", ".join(u["roles_tenus"]) + "."}).json()
    owner = [{"id": user["id"], "type": "user"}]
    for e in roles["equipes"]:
        api.put("teams", {"name": e["nom"], "displayName": e["nom_affiche"], "description": e["description"],
                          "teamType": "Group", "users": [user["id"]]})
    d = roles["domaine"]
    domaine = api.put("domains", {"name": d["nom"], "displayName": d["nom_affiche"], "description": d["description"],
                                  "domainType": "Aggregate", "owners": owner})
    print(f"utilisateur {u['nom_affiche']}, {len(roles['equipes'])} équipes, domaine {d['nom_affiche']}")

    # 2. Classifications et tags
    for cl, contenu in classif["classifications"].items():
        api.put("classifications", {"name": cl, "description": contenu["description"], "owners": owner})
        for tag, texte in contenu["tags"].items():
            api.put("tags", {"classification": cl, "name": tag, "description": texte})

    # 3. Glossaire et termes (les termes liés sont ajoutés dans un second passage)
    g = glos["glossaire"]
    api.put("glossaries", {"name": g["nom"], "displayName": g["nom_affiche"], "description": g["description"],
                           "owners": owner, "domains": [domaine["fullyQualifiedName"]]})
    colonnes_terme = {}
    for t in glos["termes"]:
        api.put("glossaryTerms", {
            "glossary": g["nom"], "name": t["nom"], "displayName": t["nom_affiche"],
            "description": f"{t['definition'].strip()}\n\nIdentifiant : {t['id']}. Domaine : {g['domaine']}. "
                           f"Business Data Owner : {g['business_data_owner']}. Abréviation : {t.get('abreviation', 'aucune')}. "
                           f"Mise à jour le {g['date_maj']} par {g['maj_par']}.",
            "synonyms": t.get("synonymes", []), "owners": owner})
        for c in t.get("colonnes", []):
            colonnes_terme.setdefault(c, []).append(f"{g['nom']}.{t['nom']}")
    # Les liens entre termes vont dans les deux sens : chaque terme reçoit la liste complète, sinon le
    # dernier PUT effacerait les liens posés par les précédents.
    lies = {t["nom"]: set(t.get("lies", [])) for t in glos["termes"]}
    for nom, autres in list(lies.items()):
        for autre in autres:
            lies[autre].add(nom)
    for t in glos["termes"]:
        t["lies"] = sorted(lies[t["nom"]])
        if t["lies"]:
            api.put("glossaryTerms", {"glossary": g["nom"], "name": t["nom"], "displayName": t["nom_affiche"],
                                      "description": api.get(f"glossaryTerms/name/{g['nom']}.{t['nom']}")["description"],
                                      "synonyms": t.get("synonymes", []), "owners": owner,
                                      "relatedTerms": [f"{g['nom']}.{x}" for x in t["lies"]]})
    for t in glos["termes"]:
        terme = api.get(f"glossaryTerms/name/{g['nom']}.{t['nom']}")
        if terme.get("entityStatus") != t["statut"]:
            api.patch(f"glossaryTerms/{terme['id']}", [{"op": "replace", "path": "/entityStatus", "value": t["statut"]}])
    print(f"glossaire : {len(glos['termes'])} termes")

    # 4. Service et base : owner, domaine
    for prefixe, nom, texte in (("services/databaseServices", service, desc["description_service"]),
                                ("databases", f"{service}.{base}", desc["description_base"])):
        e = api.get(f"{prefixe}/name/{nom}")
        api.patch(f"{prefixe}/{e['id']}", [
            {"op": "add", "path": "/description", "value": " ".join(texte.split())},
            {"op": "add", "path": "/owners", "value": owner},
            {"op": "add", "path": "/domains", "value": [{"id": domaine["id"], "type": "domain"}]}])

    # 5. Schémas : description, owner, domaine
    for schema, texte in desc["schemas"].items():
        s = api.get(f"databaseSchemas/name/{service}.{base}.{schema}", fields="owners,domains")
        api.patch(f"databaseSchemas/{s['id']}", [
            {"op": "add", "path": "/description", "value": texte},
            {"op": "add", "path": "/owners", "value": owner},
            {"op": "add", "path": "/domains", "value": [{"id": domaine["id"], "type": "domain"}]}])

    # 6. Tables et colonnes : descriptions, owner, domaine, tags, termes du glossaire
    sans_desc = []
    for cle, texte in desc["tables"].items():
        fqn = f"{service}.{base}.{cle}"
        try:
            tbl = api.get(f"tables/name/{fqn}", fields="columns,tags,owners,domains")
        except requests.HTTPError:
            print(f"  absente du catalogue : {cle}")
            continue
        ops = [{"op": "add", "path": "/description", "value": " ".join(texte.split())},
               {"op": "add", "path": "/owners", "value": owner},
               {"op": "add", "path": "/domains", "value": [{"id": domaine["id"], "type": "domain"}]}]
        niveau = classif["tables"].get(cle)
        ops.append({"op": "add", "path": "/tags", "value": [label(niveau)] if niveau else []})
        for i, col in enumerate(tbl["columns"]):
            nom = col["name"]
            texte_col = desc["colonnes"].get(nom)
            if texte_col:
                ops.append({"op": "add", "path": f"/columns/{i}/description", "value": texte_col})
            else:
                sans_desc.append(f"{cle}.{nom}")
            tags = [label(t) for t in classif["colonnes"].get(nom, [])]
            if cle in classif["champs_critiques_tables"] and nom in CHAMPS_CLES:
                tags.append(label("Qualite.ChampCritique"))
            tags += [label(t, "Glossary") for t in colonnes_terme.get(nom, [])]
            ops.append({"op": "add", "path": f"/columns/{i}/tags", "value": tags})
        api.patch(f"tables/{tbl['id']}", ops)
    print(f"{len(desc['tables'])} tables traitées ; colonnes sans description : {sans_desc or 'aucune'}")

    # 7. Lineage des traitements SQL et du notebook
    liens = lire("lineage.yaml")["liens"]
    for source, cible, traitement in liens:
        ids = [api.get(f"tables/name/{service}.{base}.{t}")["id"] for t in (source, cible)]
        api.put("lineage", {"edge": {"fromEntity": {"id": ids[0], "type": "table"},
                                     "toEntity": {"id": ids[1], "type": "table"},
                                     "lineageDetails": {"description": traitement}}})
    print(f"{len(liens)} liens de lineage")


if __name__ == "__main__":
    main()
