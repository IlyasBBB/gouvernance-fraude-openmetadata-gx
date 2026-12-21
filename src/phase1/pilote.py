"""Phase 1 de bout en bout : porte qualité, entraînement, pilote en parallèle des règles, go/no go.

Suit le cycle de vie d'un système d'IA du cours (p. 105) :
  3. préparer les données  -> porte qualité GX + variables sur la vue pseudonymisée
  4. valider               -> règles vs logistique vs boosting, seuil, équité, robustesse
  5. déployer              -> pilote de 6 mois en parallèle des règles, décision du comité IA
  6. suivre                -> dérive et performance mois par mois

Usage : python src/phase1/pilote.py [--sans-om] [--sans-porte | --porte-existante]
Sorties : livrables/phase1/resultats_pilote.json, livrables/phase1/modele_scoring_cartes.joblib,
          table ia.scores_pilote (journal des décisions du pilote).
"""
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controles_ia  # noqa: E402
import modele  # noqa: E402
import variables  # noqa: E402
from commun import SORTIE, config, moteur  # noqa: E402

VERSION = "scoring-cartes-1.0"


def kpi_echelle_banque(r_regles, r_modele, hyp, part_prudente):
    """Ramène les résultats du pilote à l'échelle de la banque du cours (p. 28 et 31).

    Point de départ du cours : 40 % de la fraude bloquée et 150 M MAD de pertes, donc 250 M MAD de fraude tentée
    par an. On applique à ces 250 M MAD la part bloquée mesurée par le modèle (scénario central) et celle de son
    plus mauvais mois de pilote (scénario prudent). Alertes et cartes bloquées à tort : variation mesurée sur le
    pilote, appliquée aux volumes du cours.
    """
    tentee = hyp["pertes_fraude_annuelles_mad"] / (1 - hyp["part_fraude_bloquee_aujourdhui"] / 100)
    alertes = hyp["alertes_traitees_par_an"] * r_modele["alertes"] / r_regles["alertes"]
    cartes = 100 * (r_modele["cartes_bloquees_a_tort"] - r_regles["cartes_bloquees_a_tort"]) / r_regles["cartes_bloquees_a_tort"]
    return {"fraude_tentee_mad": round(tentee),
            "pertes_annuelles_mad": round(tentee * (1 - r_modele["part_fraude_bloquee_montant"] / 100)),
            "pertes_annuelles_prudent_mad": round(tentee * (1 - part_prudente / 100)),
            "part_bloquee_prudente": part_prudente,
            "alertes_par_an": round(alertes),
            "variation_alertes_pct": round(100 * (r_modele["alertes"] / r_regles["alertes"] - 1), 1),
            "variation_cartes_bloquees_a_tort_pct": round(cartes, 1)}


def business_case(echelle, hyp):
    """Gabarit p. 30 : gains avec le calcul, coûts, gain net année 1 (scénarios central et prudent)."""
    sortie = {}
    for nom, pertes in (("central", echelle["pertes_annuelles_mad"]), ("prudent", echelle["pertes_annuelles_prudent_mad"])):
        fraude_evitee = hyp["pertes_fraude_annuelles_mad"] - pertes
        alertes_en_moins = (hyp["alertes_traitees_par_an"] - echelle["alertes_par_an"]) * hyp["cout_traitement_alerte_mad"]
        sortie[nom] = {"fraude_evitee_mad": round(fraude_evitee), "alertes_en_moins_mad": round(alertes_en_moins),
                       "cout_projet_mad": -hyp["cout_projet_mad"],
                       "gain_net_annee1_avant_run_mad": round(fraude_evitee + alertes_en_moins - hyp["cout_projet_mad"]),
                       "cout_run_annuel_mad": -hyp["cout_run_annuel_mad"]}
    sortie["cours_p30"] = {"fraude_evitee_mad": 30000000, "alertes_en_moins_mad": 9000000, "cout_projet_mad": -18000000,
                           "gain_net_annee1_avant_run_mad": 21000000}
    return sortie


def decider(r_modele, r_regles, garde, porte, ratio_equite, robustesse, choix, suivi):
    crit = config("criteres_go.yaml")
    go = crit["go_obligatoire"]
    g = crit["garde_fous"]
    cours = [
        {"critere": "Part de la fraude bloquée ≥ 50 % (p. 31)", "valeur": r_modele["part_fraude_bloquee_montant"],
         "ok": r_modele["part_fraude_bloquee_montant"] >= go["part_fraude_bloquee_min"]},
        {"critere": "Alertes en baisse par rapport aux règles (p. 31)",
         "valeur": f"{r_modele['alertes']} contre {r_regles['alertes']}", "ok": r_modele["alertes"] < r_regles["alertes"]},
    ]
    pire_attaque = max(t["perte_points_montant"] for t in robustesse if t["test"][:2] in ("T1", "T2"))
    psi_max = max(m["psi_max"] for m in suivi)
    garde_fous = [
        {"critere": f"Porte qualité ≥ {g['porte_qualite_score_min']} % sur les données d'entraînement (p. 105)",
         "valeur": porte, "ok": porte is None or porte >= g["porte_qualite_score_min"]},
        {"critere": f"Équité : aucun groupe au-delà de {g['equite_ratio_faux_positifs_max']} fois le taux moyen de cartes bloquées à tort (p. 103)",
         "valeur": ratio_equite, "ok": ratio_equite <= g["equite_ratio_faux_positifs_max"]},
        {"critere": f"Robustesse : attaques T1 et T2 font perdre au plus {g['robustesse_perte_rappel_max_points']} points (p. 103)",
         "valeur": pire_attaque, "ok": pire_attaque <= g["robustesse_perte_rappel_max_points"]},
        {"critere": f"Dérive : PSI < {g['derive_psi_arret']} sur chaque mois du pilote (p. 105)",
         "valeur": psi_max, "ok": psi_max < g["derive_psi_arret"]},
    ]
    if not all(c["ok"] for c in cours):
        decision = "NO GO"
    elif all(c["ok"] for c in garde_fous):
        decision = "GO"
    else:
        decision = "GO SOUS CONDITIONS"
    return {"decision": decision, "criteres_cours": cours, "garde_fous": garde_fous}


def main(publier_om=True, avec_porte=True):
    crit = config("criteres_go.yaml")
    hyp = crit["hypotheses_cours"]
    cout = hyp["cout_traitement_alerte_mad"]
    SORTIE.mkdir(parents=True, exist_ok=True)

    # 3. Préparer les données : la porte qualité d'abord, pas d'entraînement si elle est fermée
    porte = None
    if isinstance(avec_porte, dict):
        porte = avec_porte
    elif avec_porte == "existante":
        porte = json.load(open(SORTIE / "resultats_pilote.json", encoding="utf-8"))["porte_qualite"]
    elif avec_porte:
        import porte_qualite
        porte = porte_qualite.controler(publier=publier_om)
        if porte["corrige"]["score_global"] < crit["garde_fous"]["porte_qualite_score_min"]:
            raise SystemExit(f"Porte qualité fermée : {porte['corrige']['score_global']} %. Pas d'entraînement.")
    df = variables.calculer(variables.charger())
    p, bornes = modele.periodes(df)
    ent, val, pil = p["entrainement"], p["validation"], p["pilote"]
    y_ent = modele.etiquette_connue(ent, bornes["fin_entrainement"])

    # 4. Valider : trois candidats, seuil choisi sur la validation avec un budget d'alertes en baisse
    debut = time.perf_counter()
    candidats = modele.entrainer(ent, y_ent)
    duree_entrainement = round(time.perf_counter() - debut, 1)
    regles_val = modele.indicateurs(val, val["alerte_generee"].to_numpy(), cout)
    budget = int(regles_val["alertes"] * crit["objectifs_tableau_de_bord"]["alertes_par_an"]["fin_pilote"]
                 / crit["objectifs_tableau_de_bord"]["alertes_par_an"]["aujourdhui"])
    y_val = modele.etiquette_connue(val, bornes["debut_pilote"])
    comparaison = {"regles": {"validation": regles_val, "seuil": "score moteur >= 70"}}
    for nom, m in candidats.items():
        s = modele.scorer(m, val)
        seuil, ind = modele.choisir_seuil(val, s, budget, cout)
        comparaison[nom] = {"validation": ind, "seuil": round(seuil, 4), **modele.qualite_classement(y_val, s)}

    # Sobriété (p. 103) : on garde la logistique si elle passe le critère du cours et que le boosting
    # ne gagne pas au moins N points ; sinon le boosting, justifié par l'écart mesuré.
    g = crit["garde_fous"]
    log_v = comparaison["logistique"]["validation"]["part_fraude_bloquee_montant"]
    bst_v = comparaison["boosting"]["validation"]["part_fraude_bloquee_montant"]
    if log_v >= crit["go_obligatoire"]["part_fraude_bloquee_min"] and bst_v - log_v < g["sobriete_gain_min_points"]:
        choix = "logistique"
    else:
        choix = "boosting"
    m, seuil = candidats[choix], comparaison[choix]["seuil"]
    justification_choix = (f"validation : logistique {log_v} %, boosting {bst_v} % de fraude bloquée (montant) ; "
                           f"modèle retenu : {choix}")
    regle_choix = {"regle": f"logistique si elle passe {crit['go_obligatoire']['part_fraude_bloquee_min']} % en validation "
                            f"et si le boosting gagne moins de {g['sobriete_gain_min_points']} points",
                   "logistique_validation": log_v, "boosting_validation": bst_v,
                   "ecart_points": round(bst_v - log_v, 1), "choix": choix}

    # 5. Déployer : le pilote, 6 mois en parallèle des règles
    s_pil = modele.scorer(m, pil)
    alerte = s_pil >= seuil
    r_modele = modele.indicateurs(pil, alerte, cout)
    r_regles = modele.indicateurs(pil, pil["alerte_generee"].to_numpy(), cout)
    autres = {n: modele.indicateurs(pil, modele.scorer(c, pil) >= comparaison[n]["seuil"], cout)
              for n, c in candidats.items() if n != choix}
    suivi = controles_ia.suivi_mensuel(m, ent, pil, seuil, cout)
    echelle = kpi_echelle_banque(r_regles, r_modele, hyp, min(x["bloquee_modele_montant"] for x in suivi))
    par_type = (pil[pil["fraude"] == 1].assign(modele=alerte[pil["fraude"].to_numpy() == 1])
                .groupby("type_fraude").agg(fraudes=("modele", "size"), bloquees_modele=("modele", "sum"),
                                            bloquees_regles=("alerte_generee", "sum")).reset_index())

    # Contrôles d'une IA de confiance
    equite, ratio_equite = controles_ia.equite(pil, alerte, pil["alerte_generee"].to_numpy())
    robustesse = controles_ia.robustesse(m, pil, seuil)
    importance = controles_ia.importance_globale(m, val)
    reference = ent.loc[ent["fraude"] == 0, variables.VARIABLES].median()
    alertes_pil = pil[alerte]
    raisons = controles_ia.raisons(m, alertes_pil, reference)
    decision = decider(r_modele, r_regles, None, porte["corrige"]["score_global"] if porte else None,
                       ratio_equite, robustesse, choix, suivi)

    # Journal des décisions du pilote (p. 104, « toujours : journal ») : une ligne par opération alertée
    # par le modèle ou par les règles, avec les raisons lisibles par l'analyste
    journal = pd.DataFrame({
        "id_operation": pil["id_operation"], "version_modele": VERSION, "score_modele": np.round(s_pil, 4),
        "decision_modele": np.where(alerte, "ALERTE", "ACCEPTEE"),
        "decision_regles": np.where(pil["alerte_generee"], "ALERTE", "ACCEPTEE"), "raisons": None,
        "date_scoring": datetime.now(timezone.utc)})
    journal.loc[alerte, "raisons"] = raisons
    journal = journal[(journal["decision_modele"] == "ALERTE") | (journal["decision_regles"] == "ALERTE")]
    with moteur().begin() as c:
        c.exec_driver_sql("TRUNCATE ia.scores_pilote")
    journal.to_sql("scores_pilote", moteur(), schema="ia", if_exists="append", index=False)

    # Usure des règles : part de la fraude bloquée (montant) par trimestre, sur tout l'historique et le pilote
    tout = pd.concat([ent, val, pil])
    fr = tout[tout["fraude"] == 1]
    usure = [{"trimestre": f"T{q.quarter} {q.year}", "fraudes": int(len(g_)),
              "bloquee_regles_montant": round(100 * g_.loc[g_["alerte_generee"], "montant"].sum() / g_["montant"].sum(), 1)}
             for q, g_ in fr.groupby(fr["horodatage_operation"].dt.to_period("Q"))]
    groupes = controles_ia.lire("SELECT carte_pseudo, tranche_age FROM ia.v_groupes_equite")
    rep_age = ent.merge(groupes, on="carte_pseudo").groupby("tranche_age")["fraude"].agg(["size", "sum"])
    representativite = [{"tranche_age": a, "operations": int(r["size"]), "fraudes": int(r["sum"]),
                         "taux_pct": round(100 * r["sum"] / r["size"], 2)} for a, r in rep_age.iterrows()]
    joblib.dump({"modele": m, "variables": variables.VARIABLES, "seuil": seuil, "version": VERSION},
                SORTIE / "modele_scoring_cartes.joblib")
    exemples = journal[journal["decision_modele"] == "ALERTE"].merge(
        pil[["id_operation", "montant", "mode_saisie", "fraude"]], on="id_operation").sort_values("score_modele", ascending=False)
    resultats = {
        "date_calcul": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "version_modele": VERSION,
        "periodes": {k: {"debut": str(v["horodatage_operation"].min()), "fin": str(v["horodatage_operation"].max()),
                         "operations": len(v), "fraudes": int(v["fraude"].sum())} for k, v in p.items()},
        "fraudes_connues_a_l_entrainement": int(y_ent.sum()),
        "porte_qualite": porte,
        "budget_alertes_validation": budget,
        "comparaison_validation": comparaison,
        "modele_retenu": choix, "justification_choix": justification_choix, "seuil": seuil,
        "pilote": {"regles": r_regles, "modele": r_modele, "autres_candidats": autres},
        "pilote_par_type_de_fraude": par_type.to_dict("records"),
        "echelle_banque": echelle,
        "business_case": business_case(echelle, hyp),
        "equite": equite, "equite_ratio_max": ratio_equite,
        "robustesse": robustesse,
        "importance_variables": importance.to_dict("records"),
        "exemples_alertes": exemples.head(8)[["id_operation", "score_modele", "montant", "mode_saisie", "fraude", "raisons"]]
                            .to_dict("records"),
        "suivi_mensuel": suivi,
        "regle_de_choix": regle_choix,
        "usure_regles_par_trimestre": usure,
        "representativite_age_entrainement": representativite,
        "journal_pilote_lignes": int(len(journal)),
        "sobriete": {"duree_entrainement_deux_modeles_s": duree_entrainement,
                     "taille_modele_ko": round(os.path.getsize(SORTIE / "modele_scoring_cartes.joblib") / 1024),
                     "materiel": "processeur d'un ordinateur portable, sans carte graphique"},
        "decision": decision,
    }
    json.dump(resultats, open(SORTIE / "resultats_pilote.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return resultats


if __name__ == "__main__":
    porte = "existante" if "--porte-existante" in sys.argv else "--sans-porte" not in sys.argv
    r = main(publier_om="--sans-om" not in sys.argv, avec_porte=porte)
    print("modèle retenu :", r["modele_retenu"], "| seuil", r["seuil"])
    for k in ("regles", "modele"):
        x = r["pilote"][k]
        print(f"{k:8s} bloquée {x['part_fraude_bloquee_montant']} % (montant), {x['part_fraude_bloquee_nombre']} % (nombre), "
              f"{x['alertes']} alertes, précision {x['precision_alertes']} %, cartes à tort {x['cartes_bloquees_a_tort']}")
    print("échelle banque :", r["echelle_banque"])
    print("business case :", r["business_case"])
    print("équité ratio max :", r["equite_ratio_max"])
    for t in r["robustesse"]:
        print("  ", t)
    print("décision :", r["decision"]["decision"])
    for c in r["decision"]["criteres_cours"] + r["decision"]["garde_fous"]:
        print("  ", "OK " if c["ok"] else "KO ", c["critere"], "->", c["valeur"])
