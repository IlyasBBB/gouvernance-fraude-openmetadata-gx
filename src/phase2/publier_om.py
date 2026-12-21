"""Publie les modèles de la phase 2 dans le registre IA d'OpenMetadata (cours p. 104 et 105).

- modèle « scoring_fraude_canaux » (virements instantanés et paiements mobiles), variables reliées aux colonnes
  des vues pseudonymisées qui les calculent ;
- modèle cartes : description mise à jour avec la version 1.1 en production (conditions de la phase 1 levées) ;
- lineage : vues ia -> modèle -> ia.scores_deploiement ; pont cartes -> modèle (levée des silos) ;
- tags Usage_IA sur les colonnes lues et sur les attributs d'équité.

À lancer après src/catalogue/pousser_catalogue.py et src/phase2/deploiement.py.
"""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "catalogue"))
sys.path.insert(0, str(RACINE / "src" / "phase1"))
sys.path.insert(0, str(RACINE / "src" / "phase2"))
from pousser_catalogue import Api, label  # noqa: E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("publier_om_phase1", RACINE / "src" / "phase1" / "publier_om.py")
_p1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_p1)
SERVICE_ML, ajouter_tags, fr = _p1.SERVICE_ML, _p1.ajouter_tags, _p1.fr
import deploiement  # noqa: E402

MODELE = "scoring_fraude_canaux"
SOURCES = {
    "est_virement": ("ia.v_entrainement_canaux", ["type_operation"]),
    "canal_web": ("ia.v_entrainement_canaux", ["canal_initiation"]),
    "log_montant": ("ia.v_entrainement_canaux", ["montant"]),
    "ratio_montant_habituel": ("ia.v_entrainement_canaux", ["montant", "client_pseudo", "horodatage_operation"]),
    "heure": ("ia.v_entrainement_canaux", ["horodatage_operation"]),
    "nuit": ("ia.v_entrainement_canaux", ["horodatage_operation"]),
    "nb_operations_1h": ("ia.v_entrainement_canaux", ["client_pseudo", "horodatage_operation"]),
    "nb_operations_24h": ("ia.v_entrainement_canaux", ["client_pseudo", "horodatage_operation"]),
    "montant_1h": ("ia.v_entrainement_canaux", ["client_pseudo", "montant", "horodatage_operation"]),
    "montant_24h": ("ia.v_entrainement_canaux", ["client_pseudo", "montant", "horodatage_operation"]),
    "nouveau_beneficiaire": ("ia.v_entrainement_canaux", ["beneficiaire_pseudo"]),
    "nouvel_appareil": ("ia.v_entrainement_canaux", ["appareil_pseudo"]),
    "nouveau_reseau_ip": ("ia.v_entrainement_canaux", ["reseau_ip"]),
    "log_min_depuis_nouvel_appareil_enrole": ("ia.v_evenements_mobile", ["type_evenement", "horodatage_evenement", "client_pseudo"]),
    "log_min_depuis_ajout_beneficiaire": ("ia.v_evenements_mobile", ["type_evenement", "horodatage_evenement", "client_pseudo"]),
    "log_min_depuis_changement_plafond": ("ia.v_evenements_mobile", ["type_evenement", "horodatage_evenement", "client_pseudo"]),
    "log_min_depuis_changement_telephone": ("ia.v_evenements_mobile", ["type_evenement", "horodatage_evenement", "client_pseudo"]),
    "log_min_depuis_echec_connexion": ("ia.v_evenements_mobile", ["type_evenement", "horodatage_evenement", "client_pseudo"]),
    "log_min_depuis_fraude_carte_confirmee": ("ia.v_entrainement_cartes", ["fraude", "date_confirmation", "carte_pseudo"]),
    "log_min_depuis_alerte_carte": ("ia.v_entrainement_cartes", ["alerte_generee", "horodatage_operation", "carte_pseudo"]),
    "beneficiaire_mule_connu": ("ia.v_entrainement_canaux", ["beneficiaire_pseudo", "fraude", "date_confirmation"]),
}
TYPES = {"timestamp": "timestamp", "numeric": "number", "varchar": "string", "text": "string", "boolean": "boolean", "int": "integer"}


def main():
    api = Api()
    res = json.load(open(RACINE / "livrables" / "phase2" / "resultats_deploiement.json", encoding="utf-8"))
    cond = json.load(open(RACINE / "livrables" / "phase2" / "conditions_phase1.json", encoding="utf-8"))
    user = api.get("users/name/ilyas.benalla")
    owner = [{"id": user["id"], "type": "user"}]
    domaine = api.get("domains/name/Monetique_et_fraude")

    # 1. Tags d'usage IA
    par_table = {}
    for t, cols in SOURCES.values():
        par_table.setdefault(t, set()).update(cols)
    tables = {}
    for t, cols in par_table.items():
        tables[t] = ajouter_tags(api, t, ["Usage_IA.FinaliteFraudeUniquement"], {c: ["Usage_IA.VariableModele"] for c in cols})
    ajouter_tags(api, "ia.v_groupes_equite_clients", ["Usage_IA.FinaliteFraudeUniquement"],
                 {"tranche_age": ["Usage_IA.AttributEquite"], "region": ["Usage_IA.AttributEquite"]})
    pont = ajouter_tags(api, "ia.v_pont_cartes_clients", ["Usage_IA.FinaliteFraudeUniquement"])
    sortie = ajouter_tags(api, "ia.scores_deploiement", ["Usage_IA.FinaliteFraudeUniquement"])

    # 2. Modèle des nouveaux canaux
    p, tous, dec = res["pilote_canaux"], res["tous_canaux"], res["decision"]
    algo = "régression logistique" if res["modele_retenu"] == "logistique" else "gradient boosting"
    description = (
        "Modèle de scoring de la fraude sur les virements instantanés et les paiements mobiles (phase 2, "
        f"déploiement). Algorithme retenu : {algo} (règle de sobriété), seuil {fr(res['seuil'], 4)}. Le score est "
        f"calculé avant l'exécution du virement (latence p99 : {fr(res['latence']['p99_ms'])} ms).\n\n"
        f"Six derniers mois rejoués : {fr(p['modele']['part_fraude_bloquee_montant'])} % de la fraude des nouveaux "
        f"canaux retenue avant l'exécution, contre {fr(p['regles']['part_fraude_bloquee_montant'])} % pour les règles, "
        f"dont l'alerte arrive après le départ des fonds. Tous canaux avec les cartes v1.1 : "
        f"{fr(tous['part_bloquee_deploiement'])} % de la fraude bloquée (objectif du cours : 60 %). "
        f"Décision du comité IA : {dec['decision']}.\n\n"
        "Huit variables croisent les silos : événements de la banque mobile, fraude ou alerte sur la carte du "
        "même client, bénéficiaire déjà reconnu comme compte mule.\n\n"
        "Classification AI Act : hors haut risque (détection de fraude financière). Loi 09-08 : profilage, "
        "autorisation CNDP requise (docs/phase2/dossier_cndp.md). Finalité unique : fraude.\n\n"
        "Documentation : docs/phase2/fiche_modele_canaux.md, docs/phase2/analyse_impact.md, docs/phase2/comite_ia.md.")
    features = []
    for nom, (t, cols) in SOURCES.items():
        types = {c["name"]: c["dataType"].lower() for c in tables[t]["columns"]}
        features.append({
            "name": nom, "dataType": "categorical" if nom in ("est_virement", "canal_web", "nuit", "nouveau_beneficiaire", "nouvel_appareil",
                                                              "nouveau_reseau_ip", "beneficiaire_mule_connu") else "numerical",
            "description": deploiement.LIBELLES[nom] + ".",
            "featureSources": [{"name": c, "dataType": TYPES.get(types.get(c, "text"), "string"),
                                "dataSource": {"id": tables[t]["id"], "type": "table", "name": tables[t]["name"],
                                               "fullyQualifiedName": tables[t]["fullyQualifiedName"]}} for c in cols]})
    comp = res["comparaison_validation"][res["modele_retenu"]]
    modele = api.put("mlmodels", {
        "name": MODELE, "displayName": "Scoring fraude virements et mobile", "service": SERVICE_ML,
        "algorithm": "LogisticRegression (scikit-learn)" if res["modele_retenu"] == "logistique" else "HistGradientBoostingClassifier (scikit-learn)",
        "description": description, "target": "fraude", "mlFeatures": features,
        "mlHyperParameters": [
            {"name": "seuil_alerte", "value": str(res["seuil"]), "description": "Coût minimal (pertes + 120 MAD par alerte) sous budget d'alertes, sur la validation"},
            {"name": "C", "value": "0.5"}, {"name": "class_weight", "value": "balanced"},
            {"name": "auc_validation", "value": str(comp["auc_roc"])},
            {"name": "latence_p99_ms", "value": str(res["latence"]["p99_ms"])},
            {"name": "version", "value": res["version_modele"]}],
        "mlStore": {"storage": "livrables/phase2/modele_scoring_canaux.joblib"},
        "owners": owner, "domains": [domaine["fullyQualifiedName"]],
        "tags": [label("Usage_IA.FinaliteFraudeUniquement"), label("Confidentialite.Interne")]})

    # 3. Modèle cartes : passage en production de la v1.1
    cartes = api.get(f"mlmodels/name/{SERVICE_ML}.scoring_fraude_cartes", fields="mlHyperParameters")
    v11 = cond["pilote"]["v1_1"]
    t1 = next(t["perte_points_montant"] for t in cond["robustesse"]["v1_1"] if t["test"].startswith("T1"))
    ajout = (f"\n\nMise à jour phase 2 : version 1.1 en production (docs/phase2/levee_conditions.md). Trois variables de "
             f"cumul sur 7 jours ajoutées, entraînement avec des copies fractionnées des fraudes. Seuil {fr(cond['seuil'], 4)}, "
             f"{fr(v11['part_fraude_bloquee_montant'])} % de la fraude bloquée sur le pilote, {v11['alertes']} alertes ; le test des "
             f"montants découpés ne coûte plus que {fr(t1)} points.")
    desc = cartes.get("description", "").split("\n\nMise à jour phase 2")[0] + ajout
    params = [h for h in cartes.get("mlHyperParameters", []) if h["name"] not in ("version", "seuil_alerte")]
    params += [{"name": "version", "value": "scoring-cartes-1.1"}, {"name": "seuil_alerte", "value": str(cond["seuil"])}]
    api.patch(f"mlmodels/{cartes['id']}", [{"op": "add", "path": "/description", "value": desc},
                                           {"op": "add", "path": "/mlHyperParameters", "value": params},
                                           {"op": "add", "path": "/mlStore", "value": {"storage": "livrables/phase2/modele_scoring_cartes_v1_1.joblib"}}])

    # 4. Lineage
    for t in ("ia.v_entrainement_canaux", "ia.v_evenements_mobile", "ia.v_entrainement_cartes"):
        api.put("lineage", {"edge": {"fromEntity": {"id": tables[t]["id"], "type": "table"}, "toEntity": {"id": modele["id"], "type": "mlmodel"},
                                     "lineageDetails": {"description": "src/phase2/variables_canaux.py : variables du modèle des nouveaux canaux"}}})
    api.put("lineage", {"edge": {"fromEntity": {"id": pont["id"], "type": "table"}, "toEntity": {"id": modele["id"], "type": "mlmodel"},
                                 "lineageDetails": {"description": "src/phase2/variables_canaux.py : rattachement carte -> client (levée des silos)"}}})
    api.put("lineage", {"edge": {"fromEntity": {"id": modele["id"], "type": "mlmodel"}, "toEntity": {"id": sortie["id"], "type": "table"},
                                 "lineageDetails": {"description": "src/phase2/deploiement.py : scores et décisions avant exécution"}}})
    print(f"modèle {MODELE} publié ({len(features)} variables), cartes passé en v1.1, lineage 4 sources -> modèle -> journal")


if __name__ == "__main__":
    main()
