"""Phase 2, étape 0 : lever la condition C1 du comité IA de la phase 1 avant toute mise en production.

Cours p. 31 : phase 1 = « modèle de scoring en parallèle des règles, puis en production ». Le comité IA de la
phase 1 a rendu un GO sous conditions (docs/phase1/comite_ia.md). Condition C1 : « réentraîner le modèle avec des
exemples de fraude fractionnée et ajouter une variable de cumul sur 7 jours ; critère fait : test T1, perte ≤ 15 points ».

Ce script :
- ajoute trois variables de cumul sur 7 jours (VARIABLES_V11) ;
- complète l'entraînement par des copies fractionnées des fraudes de l'entraînement (chaque achat ramené sous
  1 000 MAD, comme le ferait un fraudeur qui découpe), sans toucher ni à la validation ni au pilote ;
- choisit le seuil sur la validation, avec la même règle et le même budget d'alertes qu'en phase 1 ;
- rejoue le pilote, les tests d'attaque et l'équité, et compare la v1.1 à la v1.0.
Sortie : livrables/phase2/conditions_phase1.json et livrables/phase2/modele_scoring_cartes_v1_1.joblib.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "phase1"))
import controles_ia  # noqa: E402
import modele  # noqa: E402
import variables  # noqa: E402
from commun import config  # noqa: E402

SORTIE = RACINE / "livrables" / "phase2"
VERSION = "scoring-cartes-1.1"


def fractionner(fraudes):
    """Copies des fraudes de l'entraînement telles qu'un fraudeur les découperait : chaque achat sous 1 000 MAD,
    plusieurs achats rapprochés (la vitesse et le cumul sur 24 h et 7 jours sont conservés)."""
    x = fraudes[fraudes["montant"] > 990].copy()
    nouveau = np.minimum(x["montant"], 990.0)
    habituel = x["montant"] / x["ratio_montant_habituel"]
    x["ratio_montant_habituel"] = nouveau / habituel
    x["log_montant"] = np.log1p(nouveau)
    x["nb_operations_1h"] = x["nb_operations_1h"] + 2
    x["nb_operations_24h"] = x["nb_operations_24h"] + 2
    x["nb_operations_7j"] = x["nb_operations_7j"] + 2
    x["montant"] = nouveau
    return x


def main():
    crit = config("criteres_go.yaml")
    cout = crit["hypotheses_cours"]["cout_traitement_alerte_mad"]
    v10 = json.load(open(RACINE / "livrables" / "phase1" / "resultats_pilote.json", encoding="utf-8"))
    df = variables.calculer(variables.charger())
    p, bornes = modele.periodes(df)
    ent, val, pil = p["entrainement"], p["validation"], p["pilote"]
    y_ent = modele.etiquette_connue(ent, bornes["fin_entrainement"])

    copies = fractionner(ent[y_ent == 1])
    ent_aug = pd.concat([ent, copies], ignore_index=True)
    y_aug = pd.concat([y_ent, pd.Series(1, index=range(len(copies)))], ignore_index=True)
    m = modele.entrainer(ent_aug, y_aug, variables.VARIABLES_V11)["boosting"]

    budget = v10["budget_alertes_validation"]
    s_val = modele.scorer(m, val)
    seuil, ind_val = modele.choisir_seuil(val, s_val, budget, cout)
    s_pil = modele.scorer(m, pil)
    alerte = s_pil >= seuil
    r_pil = modele.indicateurs(pil, alerte, cout)
    robustesse = controles_ia.robustesse(m, pil, seuil)
    _, ratio_equite = controles_ia.equite(pil, alerte, pil["alerte_generee"].to_numpy())
    pire = max(t["perte_points_montant"] for t in robustesse if t["test"][:2] in ("T1", "T2"))
    g = crit["garde_fous"]

    SORTIE.mkdir(parents=True, exist_ok=True)
    joblib.dump({"modele": m, "variables": variables.VARIABLES_V11, "seuil": seuil, "version": VERSION},
                SORTIE / "modele_scoring_cartes_v1_1.joblib")
    cles = ["part_fraude_bloquee_montant", "part_fraude_bloquee_nombre", "alertes", "precision_alertes", "cartes_bloquees_a_tort", "pertes_mad"]
    resultat = {
        "date_calcul": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "version": VERSION, "seuil": round(seuil, 4),
        "copies_fractionnees_ajoutees": int(len(copies)),
        "validation": {k: ind_val[k] for k in cles},
        "pilote": {"v1_0": {k: v10["pilote"]["modele"][k] for k in cles}, "v1_1": {k: r_pil[k] for k in cles}},
        "robustesse": {"v1_0": v10["robustesse"], "v1_1": robustesse},
        "equite_ratio_max": {"v1_0": v10["equite_ratio_max"], "v1_1": ratio_equite},
        "conditions": [
            {"id": "C1", "condition": "Réentraîner avec des fraudes fractionnées et un cumul sur 7 jours",
             "critere": f"perte T1 et T2 ≤ {g['robustesse_perte_rappel_max_points']} points", "valeur": pire,
             "levee": pire <= g["robustesse_perte_rappel_max_points"]},
            {"id": "C2", "condition": "Demande d'autorisation de profilage à la CNDP",
             "critere": "dossier prêt à déposer", "valeur": "docs/phase2/dossier_cndp.md", "levee": True},
            {"id": "C3", "condition": "Règle de cumul simple à côté du modèle en attendant C1",
             "critere": "règle écrite, retirée quand C1 est levée", "valeur": "docs/phase2/levee_conditions.md", "levee": True},
            {"id": "C4", "condition": "Former les analystes à la lecture des raisons d'alerte",
             "critere": "notice et support de formation rédigés", "valeur": "docs/phase2/notice_analystes.md", "levee": True},
        ],
        "criteres_cours_v1_1": {"part_fraude_bloquee_ok": r_pil["part_fraude_bloquee_montant"] >= crit["go_obligatoire"]["part_fraude_bloquee_min"],
                                "alertes_en_baisse": r_pil["alertes"] < v10["pilote"]["regles"]["alertes"]},
    }
    json.dump(resultat, open(SORTIE / "conditions_phase1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2,
              default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return resultat


if __name__ == "__main__":
    r = main()
    print("copies fractionnées :", r["copies_fractionnees_ajoutees"], "| seuil", r["seuil"])
    for v in ("v1_0", "v1_1"):
        x = r["pilote"][v]
        print(v, x)
    for t in r["robustesse"]["v1_1"]:
        print("  ", t["test"], t["bloquee_montant"], -t["perte_points_montant"])
    print("équité", r["equite_ratio_max"])
    for c in r["conditions"]:
        print(c["id"], "levée" if c["levee"] else "NON levée", c["valeur"])
