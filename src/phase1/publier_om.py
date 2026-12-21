"""Publie le modèle de scoring des cartes dans OpenMetadata (cours p. 104 : « registre des systèmes, chaque IA
en service est inventoriée » ; p. 105 : lineage, classification, propriétaires).

- un service de modèles « registre_ia_banque » et l'entité ML Model « scoring_fraude_cartes » ;
- chaque variable du modèle reliée aux colonnes de ia.v_entrainement_cartes qui la calculent ;
- lineage : ia.v_entrainement_cartes -> modèle -> ia.scores_pilote ;
- tags Usage_IA sur les colonnes lues par le modèle, sur les attributs d'équité et sur les tables du schéma ia.

À lancer après src/catalogue/pousser_catalogue.py (qui pose les descriptions et les tags de base) et après
src/phase1/pilote.py (qui produit livrables/phase1/resultats_pilote.json).
"""
import json
import sys
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "catalogue"))
from pousser_catalogue import Api, label  # noqa: E402

SERVICE_DB = "banque_fraude_pg.banque_fraude"
SERVICE_ML = "registre_ia_banque"
MODELE = "scoring_fraude_cartes"


def fr(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def jour(iso):
    a, m, j = iso[:10].split("-")
    return f"{j}/{m}/{a}"


def ajouter_tags(api, fqn, tags_table=(), tags_colonnes=None):
    tbl = api.get(f"tables/name/{SERVICE_DB}.{fqn}", fields="columns,tags")
    ops = []
    existants = [t["tagFQN"] for t in tbl.get("tags", [])]
    nouveaux = [label(t) for t in tags_table if t not in existants]
    if nouveaux:
        ops.append({"op": "add", "path": "/tags", "value": tbl.get("tags", []) + nouveaux})
    for i, col in enumerate(tbl["columns"]):
        ajout = [t for t in (tags_colonnes or {}).get(col["name"], []) if t not in [x["tagFQN"] for x in col.get("tags", [])]]
        if ajout:
            ops.append({"op": "add", "path": f"/columns/{i}/tags", "value": col.get("tags", []) + [label(t) for t in ajout]})
    api.patch(f"tables/{tbl['id']}", ops)
    return tbl


def main():
    api = Api()
    res = json.load(open(RACINE / "livrables" / "phase1" / "resultats_pilote.json", encoding="utf-8"))
    var = yaml.safe_load(open(RACINE / "config" / "phase1" / "variables.yaml", encoding="utf-8"))["variables"]
    user = api.get("users/name/ilyas.benalla")
    owner = [{"id": user["id"], "type": "user"}]
    domaine = api.get("domains/name/Monetique_et_fraude")

    # 1. Tags d'usage IA (classification Usage_IA créée par pousser_catalogue.py)
    sources = sorted({c for v in var.values() for c in v["sources"]})
    entree = ajouter_tags(api, "ia.v_entrainement_cartes", ["Usage_IA.FinaliteFraudeUniquement"],
                          {c: ["Usage_IA.VariableModele"] for c in sources})
    ajouter_tags(api, "ia.v_groupes_equite", ["Usage_IA.FinaliteFraudeUniquement"],
                 {"tranche_age": ["Usage_IA.AttributEquite"], "region": ["Usage_IA.AttributEquite"]})
    sortie = ajouter_tags(api, "ia.scores_pilote", ["Usage_IA.FinaliteFraudeUniquement"])
    types = {c["name"]: c["dataType"].lower() for c in entree["columns"]}

    # 2. Service et modèle
    api.put("services/mlmodelServices", {
        "name": SERVICE_ML, "displayName": "Registre IA de la banque", "serviceType": "Sklearn",
        "connection": {"config": {"type": "Sklearn"}}, "owners": owner,
        "description": "Registre des systèmes d'IA en service ou en pilote (cours p. 104). Un modèle n'y entre "
                       "qu'avec un propriétaire, une classification du risque et une fiche modèle."})
    pilote, dec = res["pilote"], res["decision"]
    algo = "gradient boosting" if res["modele_retenu"] == "boosting" else "régression logistique"
    alertes_regles = f"{pilote['regles']['alertes']:,}".replace(",", " ")
    description = (
        f"Modèle de scoring de la fraude sur les cartes des particuliers (phase 1, pilote de 6 mois en parallèle "
        f"des règles). Algorithme retenu : {algo}, seuil {fr(res['seuil'], 4)}.\n\n"
        f"Pilote du {jour(res['periodes']['pilote']['debut'])} au {jour(res['periodes']['pilote']['fin'])} : "
        f"{fr(pilote['modele']['part_fraude_bloquee_montant'])} % de la fraude bloquée en montant contre "
        f"{fr(pilote['regles']['part_fraude_bloquee_montant'])} % pour le moteur de règles ; {pilote['modele']['alertes']} "
        f"alertes contre {alertes_regles}. Décision du comité IA : {dec['decision']}.\n\n"
        "Classification AI Act : hors haut risque (annexe III, détection de fraude financière). Loi 09-08 : "
        "profilage, autorisation CNDP requise. Finalité unique : fraude carte ; réutilisation pour le crédit interdite.\n\n"
        "Documentation : docs/phase1/fiche_modele.md, docs/phase1/analyse_impact.md, docs/phase1/comite_ia.md.")
    features = []
    for nom, v in var.items():
        features.append({
            "name": nom, "dataType": "categorical" if nom.startswith(("mode_", "nouve", "nuit", "etranger", "retrait", "mcc_", "hors_", "historique")) else "numerical",
            "description": f"{v['libelle']} (famille : {v['famille']}).",
            "featureSources": [{"name": c, "dataType": {"timestamp": "timestamp", "numeric": "number", "varchar": "string",
                                                        "text": "string", "boolean": "boolean", "int": "integer"}.get(types.get(c, "string"), "string"),
                                "dataSource": {"id": entree["id"], "type": "table", "name": entree["name"],
                                               "fullyQualifiedName": entree["fullyQualifiedName"]}} for c in v["sources"]]})
    params = res["comparaison_validation"]
    modele = api.put("mlmodels", {
        "name": MODELE, "displayName": "Scoring fraude cartes", "service": SERVICE_ML,
        "algorithm": "HistGradientBoostingClassifier (scikit-learn)" if res["modele_retenu"] == "boosting" else "LogisticRegression (scikit-learn)",
        "description": description, "target": "fraude", "mlFeatures": features,
        "mlHyperParameters": [
            {"name": "seuil_alerte", "value": str(res["seuil"]), "description": "Choisi sur la validation : coût minimal (pertes + 120 MAD par alerte) sous budget d'alertes"},
            {"name": "max_iter", "value": "300"}, {"name": "learning_rate", "value": "0.05"},
            {"name": "max_leaf_nodes", "value": "31"}, {"name": "min_samples_leaf", "value": "40"},
            {"name": "auc_validation", "value": str(params[res["modele_retenu"]]["auc_roc"])},
            {"name": "version", "value": res["version_modele"]}],
        "mlStore": {"storage": "livrables/phase1/modele_scoring_cartes.joblib"},
        "owners": owner, "domains": [domaine["fullyQualifiedName"]],
        "tags": [label("Usage_IA.FinaliteFraudeUniquement"), label("Confidentialite.Interne")]})

    # 3. Lineage : données d'entraînement -> modèle -> journal du pilote
    for a, b, texte in ((entree["id"], "table", "src/phase1/pilote.py : variables calculées sur la vue pseudonymisée"),):
        api.put("lineage", {"edge": {"fromEntity": {"id": a, "type": b}, "toEntity": {"id": modele["id"], "type": "mlmodel"},
                                     "lineageDetails": {"description": texte}}})
    api.put("lineage", {"edge": {"fromEntity": {"id": modele["id"], "type": "mlmodel"},
                                 "toEntity": {"id": sortie["id"], "type": "table"},
                                 "lineageDetails": {"description": "src/phase1/pilote.py : scores et décisions du pilote"}}})
    print(f"modèle {MODELE} publié ({len(features)} variables), lineage vue -> modèle -> journal")


if __name__ == "__main__":
    main()
