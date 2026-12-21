"""Phase 2 de bout en bout : déploiement aux virements instantanés et à la banque mobile, go/no go à 60 %.

Cycle de vie du cours (p. 105) appliqué aux nouveaux canaux :
  3. préparer : porte qualité des sources (porte_qualite_canaux.py), variables croisées sur les vues pseudonymisées ;
  4. valider  : règles vs régression logistique vs gradient boosting, règle de sobriété, équité, robustesse ;
  5. déployer : 6 mois rejoués sur les trois canaux (cartes v1.1 + nouveaux canaux), score avant l'exécution,
               latence mesurée, tableau de bord du mois 18, décision du comité IA ;
  6. suivre   : dérive mois par mois.
Mesure en plus ce que rapporte la levée des silos : même modèle, sans les variables croisées.

Usage : python src/phase2/deploiement.py [--sans-om] [--porte-existante]
Sorties : livrables/phase2/resultats_deploiement.json, livrables/phase2/modele_scoring_canaux.joblib, table ia.scores_deploiement.
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[1]
sys.path.insert(0, str(RACINE / "src" / "phase1"))
sys.path.insert(0, str(ICI))
import controles_ia  # noqa: E402
import modele  # noqa: E402
import variables  # noqa: E402
import variables_canaux as vc  # noqa: E402
from commun import config, lire, moteur  # noqa: E402

SORTIE = RACINE / "livrables" / "phase2"
CRIT = yaml.safe_load(open(RACINE / "config" / "phase2" / "criteres_go.yaml", encoding="utf-8"))
VERSION = "scoring-canaux-1.0"
LIBELLES = {
    "est_virement": "Virement instantané (et non paiement mobile)", "canal_web": "Initié depuis le site web",
    "log_montant": "Montant de l'opération (log)", "ratio_montant_habituel": "Montant rapporté à la médiane passée du client",
    "heure": "Heure de l'opération", "nuit": "Opération entre minuit et 5 h", "nb_operations_1h": "Opérations du client dans l'heure",
    "nb_operations_24h": "Opérations du client dans les 24 h", "montant_1h": "Montant envoyé dans l'heure",
    "montant_24h": "Montant envoyé dans les 24 h", "nouveau_beneficiaire": "Bénéficiaire jamais payé par ce client",
    "nouvel_appareil": "Appareil jamais utilisé par ce client", "nouveau_reseau_ip": "Réseau internet jamais vu pour ce client",
    "log_min_depuis_nouvel_appareil_enrole": "Temps depuis l'enrôlement d'un nouvel appareil (banque mobile)",
    "log_min_depuis_ajout_beneficiaire": "Temps depuis l'ajout d'un bénéficiaire (banque mobile)",
    "log_min_depuis_changement_plafond": "Temps depuis un changement de plafond (banque mobile)",
    "log_min_depuis_changement_telephone": "Temps depuis un changement de numéro de téléphone (banque mobile)",
    "log_min_depuis_echec_connexion": "Temps depuis un échec de connexion (banque mobile)",
    "log_min_depuis_fraude_carte_confirmee": "Temps depuis une fraude confirmée sur la carte du client",
    "log_min_depuis_alerte_carte": "Temps depuis une alerte sur la carte du client",
    "beneficiaire_mule_connu": "Bénéficiaire déjà reconnu comme compte mule",
}


def indicateurs(df, decision, cout):
    """Comme en phase 1 ; « clients_retenus_a_tort » remplace « cartes_bloquees_a_tort »."""
    ind = modele.indicateurs(df.rename(columns={"client_pseudo": "carte_pseudo"}), decision, cout)
    ind["clients_retenus_a_tort"] = ind.pop("cartes_bloquees_a_tort")
    return ind


def regles_canaux(df):
    """Le moteur actuel ne bloque vraiment que les paiements mobiles : sur un virement instantané, l'alerte
    arrive après l'exécution (moment_alerte = APRES_EXECUTION), les fonds sont partis (p. 28)."""
    return (df["statut_operation"] == "REFUSE").to_numpy()


def equite_clients(pil, alerte):
    groupes = lire("SELECT client_pseudo, tranche_age, region FROM ia.v_groupes_equite_clients")
    d = pil[["client_pseudo", "fraude"]].assign(alerte=alerte).merge(groupes, on="client_pseudo", how="left")
    legit = d[d["fraude"] == 0]
    sortie, ratios = {}, []
    for axe in ("tranche_age", "region"):
        actifs = legit.groupby(axe)["client_pseudo"].nunique()
        a_tort = legit[legit["alerte"]].groupby(axe)["client_pseudo"].nunique().reindex(actifs.index, fill_value=0)
        moyenne = a_tort.sum() / actifs.sum()
        lignes = []
        for gr in actifs.index:
            taux = a_tort[gr] / actifs[gr]
            ratio = taux / moyenne if moyenne else 0
            lignes.append({"groupe": gr, "clients_actifs": int(actifs[gr]), "retenus_a_tort": int(a_tort[gr]),
                           "taux_pct": round(100 * taux, 2), "ratio_a_la_moyenne": round(ratio, 2)})
            if actifs[gr] >= 100:
                ratios.append(ratio)
        sortie[axe] = lignes
    return sortie, round(max(ratios), 2)


def robustesse(m, pil, seuil):
    fr = pil["fraude"] == 1

    def bloque(d):
        s = modele.scorer(m, d)
        mt = d["montant"].to_numpy()
        f = d["fraude"].to_numpy() == 1
        return round(100 * mt[f & (s >= seuil)].sum() / mt[f].sum(), 1)

    base = bloque(pil)
    attente = np.log1p(4 * 24 * 60.0)
    tests = {
        "T5 compte mule jamais vu": lambda x: x.assign(beneficiaire_mule_connu=0),
        "T6 fraudeur qui attend 4 jours après l'enrôlement": lambda x: x.assign(
            log_min_depuis_nouvel_appareil_enrole=np.maximum(x["log_min_depuis_nouvel_appareil_enrole"], attente),
            log_min_depuis_ajout_beneficiaire=np.maximum(x["log_min_depuis_ajout_beneficiaire"], attente),
            log_min_depuis_echec_connexion=np.maximum(x["log_min_depuis_echec_connexion"], attente)),
        "T7 aucun signal venant de la carte": lambda x: x.assign(
            log_min_depuis_fraude_carte_confirmee=np.log1p(vc.PLAFOND_MIN), log_min_depuis_alerte_carte=np.log1p(vc.PLAFOND_MIN)),
        "T8 imitation des habitudes (pire cas)": lambda x: x.assign(ratio_montant_habituel=1.0, nouveau_beneficiaire=0,
                                                                     nouvel_appareil=0, nouveau_reseau_ip=0, beneficiaire_mule_connu=0),
    }
    sortie = [{"test": "T0 référence", "bloquee_montant": base, "perte_points_montant": 0.0}]
    for nom, f in tests.items():
        d = pil.copy()
        d.loc[fr] = f(d.loc[fr].copy())
        v = bloque(d)
        sortie.append({"test": nom, "bloquee_montant": v, "perte_points_montant": round(base - v, 1)})
    return sortie


def latence(m, pil, n=1500):
    """Temps de calcul du score d'une opération seule, comme dans le flux de paiement (variables déjà en mémoire)."""
    cols = list(m.feature_names_in_)
    echantillon = pil.sample(n, random_state=2028)[cols]
    mesures = []
    for i in range(n):
        ligne = echantillon.iloc[[i]]
        t0 = time.perf_counter()
        m.predict_proba(ligne)
        mesures.append(1000 * (time.perf_counter() - t0))
    mesures = np.array(mesures)
    return {"operations_mesurees": n, "p50_ms": round(float(np.percentile(mesures, 50)), 2),
            "p99_ms": round(float(np.percentile(mesures, 99)), 2), "max_ms": round(float(mesures.max()), 2)}


def cartes_v11():
    """Le modèle cartes v1.1 (mis en production en début de phase 2) rejoué sur les mêmes périodes."""
    paquet = joblib.load(SORTIE / "modele_scoring_cartes_v1_1.joblib")
    df = variables.calculer(variables.charger())
    p, _ = modele.periodes(df)
    sortie = {}
    for nom in ("validation", "pilote"):
        d = p[nom]
        sortie[nom] = (d, modele.scorer(paquet["modele"], d) >= paquet["seuil"])
    return sortie


def main(publier_om=True, porte="calcul"):
    cout = config("criteres_go.yaml")["hypotheses_cours"]["cout_traitement_alerte_mad"]
    hyp = config("criteres_go.yaml")["hypotheses_cours"]
    g = CRIT["garde_fous"]
    SORTIE.mkdir(parents=True, exist_ok=True)
    if isinstance(porte, dict):              # porte déjà calculée (notebook)
        pass
    elif porte == "existante":
        porte = json.load(open(SORTIE / "resultats_deploiement.json", encoding="utf-8"))["porte_qualite"]
    else:
        import porte_qualite_canaux
        porte = porte_qualite_canaux.controler(publier=publier_om)
    if porte["corrige"]["score_global"] < g["porte_qualite_score_min"]:
        raise SystemExit("Porte qualité fermée : pas d'entraînement.")

    ops, evts, cartes = vc.charger()
    df = vc.calculer(ops, evts, cartes)
    p, bornes = modele.periodes(df)
    ent, val, pil = p["entrainement"], p["validation"], p["pilote"]
    y_ent = modele.etiquette_connue(ent, bornes["fin_entrainement"])
    y_val = modele.etiquette_connue(val, bornes["debut_pilote"])

    # Budget d'alertes : tous canaux, la baisse visée au mois 18 (250 000 -> 175 000, soit -30 %) appliquée aux
    # alertes des règles sur la validation, moins les alertes du modèle cartes v1.1
    cv = cartes_v11()
    d_cv, a_cv = cv["validation"]
    alertes_regles_val = int(d_cv["alerte_generee"].sum() + val["alerte_generee"].sum())
    o = CRIT["objectifs_tableau_de_bord"]["alertes_par_an"]
    budget = int(alertes_regles_val * o["mois_18"] / o["aujourdhui"]) - int(a_cv.sum())

    debut = time.perf_counter()
    candidats = modele.entrainer(ent, y_ent, vc.VARIABLES)
    duree = round(time.perf_counter() - debut, 1)
    comp = {"regles": {"validation": indicateurs(val, regles_canaux(val), cout)}}
    seuils = {}

    def evaluer(nom, m, b):
        s = modele.scorer(m, val)
        seuil, ind = modele.choisir_seuil(val.rename(columns={"client_pseudo": "carte_pseudo"}), s, b, cout)
        seuils[nom] = seuil
        comp[nom] = {"validation": {**{k: v for k, v in ind.items() if k != "cartes_bloquees_a_tort"},
                                    "clients_retenus_a_tort": ind["cartes_bloquees_a_tort"]},
                     "seuil": round(seuil, 4), **modele.qualite_classement(y_val, s)}

    for nom, m in candidats.items():
        evaluer(nom, m, budget)
    lv = comp["logistique"]["validation"]["part_fraude_bloquee_montant"]
    bv = comp["boosting"]["validation"]["part_fraude_bloquee_montant"]
    la, ba = comp["logistique"]["validation"]["alertes"], comp["boosting"]["validation"]["alertes"]
    # Règle de sobriété de la phase 1, complétée : le modèle simple doit aussi tenir le volume d'alertes (au plus
    # 20 % de plus que le boosting). Sans cette condition, la règle aurait gardé un modèle qui triple les alertes.
    choix = "logistique" if (lv >= CRIT["go_obligatoire"]["part_fraude_bloquee_min"] and bv - lv < g["sobriete_gain_min_points"]
                             and la <= g["sobriete_alertes_max_ratio"] * ba) else "boosting"
    m, seuil = candidats[choix], seuils[choix]
    # Ce que rapporte la levée des silos : même famille de modèle, sans les variables croisées, jugée à nombre
    # d'alertes égal en validation
    silo = modele.entrainer(ent, y_ent, vc.VARIABLES_CANAL)[choix]
    evaluer("sans_silos", silo, comp[choix]["validation"]["alertes"])

    # Pilote de 6 mois sur les nouveaux canaux, et tous canaux avec les cartes v1.1
    s_pil = modele.scorer(m, pil)
    alerte = s_pil >= seuil
    r_mod, r_reg = indicateurs(pil, alerte, cout), indicateurs(pil, regles_canaux(pil), cout)
    r_silo = indicateurs(pil, modele.scorer(silo, pil) >= seuils["sans_silos"], cout)
    par_type = []
    for typ in ("VIREMENT_INSTANTANE", "PAIEMENT_MOBILE"):
        masque = (pil["type_operation"] == typ).to_numpy()
        d = pil[masque]
        par_type.append({"canal": typ, "modele": indicateurs(d, alerte[masque], cout), "regles": indicateurs(d, regles_canaux(d), cout)})
    d_cp, a_cp = cv["pilote"]
    cartes_mod = modele.indicateurs(d_cp, a_cp, cout)
    cartes_reg = modele.indicateurs(d_cp, d_cp["alerte_generee"].to_numpy(), cout)
    fraude_tot = cartes_mod["fraude_mad"] + r_mod["fraude_mad"]
    bloque_mod = cartes_mod["fraude_mad"] - cartes_mod["pertes_mad"] + r_mod["fraude_mad"] - r_mod["pertes_mad"]
    bloque_reg = cartes_reg["fraude_mad"] - cartes_reg["pertes_mad"] + r_reg["fraude_mad"] - r_reg["pertes_mad"]
    alertes_mod = cartes_mod["alertes"] + r_mod["alertes"]
    alertes_reg = int(d_cp["alerte_generee"].sum() + pil["alerte_generee"].sum())
    tous = {"fraude_mad": round(fraude_tot, 2),
            "part_bloquee_deploiement": round(100 * bloque_mod / fraude_tot, 1), "part_bloquee_regles": round(100 * bloque_reg / fraude_tot, 1),
            "pertes_deploiement_mad": round(fraude_tot - bloque_mod, 2), "pertes_regles_mad": round(fraude_tot - bloque_reg, 2),
            "alertes_deploiement": alertes_mod, "alertes_regles": alertes_reg,
            "cartes_bloquees_a_tort": {"deploiement": cartes_mod["cartes_bloquees_a_tort"], "regles": cartes_reg["cartes_bloquees_a_tort"]},
            "clients_retenus_a_tort_canaux": r_mod["clients_retenus_a_tort"]}
    tentee = hyp["pertes_fraude_annuelles_mad"] / (1 - hyp["part_fraude_bloquee_aujourdhui"] / 100)
    cartes_var = 100 * (cartes_mod["cartes_bloquees_a_tort"] / cartes_reg["cartes_bloquees_a_tort"] - 1)
    echelle = {"pertes_annuelles_mad": round(tentee * (1 - tous["part_bloquee_deploiement"] / 100)),
               "alertes_par_an": round(hyp["alertes_traitees_par_an"] * alertes_mod / alertes_reg),
               "variation_cartes_bloquees_a_tort_pct": round(cartes_var, 1)}
    # Scénario prudent : le mélange de canaux de notre simulation (82 % du montant fraudé sur les virements) n'est
    # pas celui de la banque, que le cours ne donne pas. On prend moitié cartes, moitié nouveaux canaux, et pour
    # chacun son plus mauvais mois des six mois rejoués.
    def pire_mois(d, bloque):
        mois = d["horodatage_operation"].dt.strftime("%Y-%m")
        f = (d["fraude"] == 1).to_numpy()
        mt = d["montant"].to_numpy()
        return min(100 * mt[f & bloque & (mois == x).to_numpy()].sum() / mt[f & (mois == x).to_numpy()].sum() for x in sorted(set(mois)))
    pm_cartes, pm_canaux = pire_mois(d_cp, np.asarray(a_cp)), pire_mois(pil, alerte)
    part_prudente = (pm_cartes + pm_canaux) / 2
    echelle["prudent"] = {"pire_mois_cartes_pct": round(pm_cartes, 1), "pire_mois_canaux_pct": round(pm_canaux, 1),
                          "part_bloquee_pct": round(part_prudente, 1), "pertes_annuelles_mad": round(tentee * (1 - part_prudente / 100))}

    eq, ratio_eq = equite_clients(pil, alerte)
    rob = robustesse(m, pil, seuil)
    lat = latence(m, pil)
    renomme = {"client_pseudo": "carte_pseudo"}
    suivi = controles_ia.suivi_mensuel(m, ent.rename(columns=renomme), pil.rename(columns=renomme), seuil, cout)
    # Sur les nouveaux canaux, une alerte des règles n'est pas un blocage : on garde les deux mesures, séparées
    mois_pil = pil["horodatage_operation"].dt.strftime("%Y-%m")
    for ligne in suivi:
        d = pil[mois_pil == ligne["mois"]]
        f = d["fraude"] == 1
        ligne["alertee_regles_apres_execution_montant"] = ligne.pop("bloquee_regles_montant")
        ligne["bloquee_regles_montant"] = round(100 * d.loc[f & regles_canaux(d), "montant"].sum() / d.loc[f, "montant"].sum(), 1)
        for cle in ("part_nouveau_mcc_pct", "part_nouveau_mcc_entrainement_pct", "psi_montant_des_fraudes"):
            ligne.pop(cle, None)    # propres aux cartes, ou trop peu de fraudes par mois pour être lus
    from sklearn.inspection import permutation_importance
    r_imp = permutation_importance(m, val[vc.VARIABLES], val["fraude"], scoring="average_precision", n_repeats=3, random_state=2028)
    importance = sorted([{"variable": v, "libelle": LIBELLES[v], "importance": round(float(i), 4)}
                         for v, i in zip(vc.VARIABLES, r_imp.importances_mean)], key=lambda x: -x["importance"])

    pire = max(t["perte_points_montant"] for t in rob if t["test"][:2] in ("T5", "T6"))
    psi_max = max(x["psi_max"] for x in suivi)
    criteres = [{"critere": "60 % de la fraude bloquée, tous canaux (p. 31)", "valeur": tous["part_bloquee_deploiement"],
                 "ok": tous["part_bloquee_deploiement"] >= CRIT["go_obligatoire"]["part_fraude_bloquee_min"]}]
    gardes = [
        {"critere": "Porte qualité des nouveaux canaux", "valeur": porte["corrige"]["score_global"], "ok": porte["corrige"]["score_global"] >= g["porte_qualite_score_min"]},
        {"critere": "Équité : clients retenus à tort, rapport à la moyenne", "valeur": ratio_eq, "ok": ratio_eq <= g["equite_ratio_faux_positifs_max"]},
        {"critere": "Robustesse : perte sur les tests T5 et T6", "valeur": pire, "ok": pire <= g["robustesse_perte_max_points"]},
        {"critere": "Dérive : PSI le plus élevé d'un mois", "valeur": psi_max, "ok": psi_max < g["derive_psi_arret"]},
        {"critere": "Temps réel : latence p99 du score", "valeur": lat["p99_ms"], "ok": lat["p99_ms"] <= CRIT["temps_reel"]["budget_latence_p99_ms"]},
    ]
    decision = "NO GO" if not all(c["ok"] for c in criteres) else ("GO" if all(c["ok"] for c in gardes) else "GO SOUS CONDITIONS")

    # Journal (p. 104, « toujours ») : opérations alertées par le modèle ou par les règles, avec raisons
    alertes_pil = pil[alerte]
    reference = ent.loc[ent["fraude"] == 0, vc.VARIABLES].median()
    # occlusion en log-odds : un score saturé à 1 garde des raisons lisibles
    logit = lambda p: np.log(np.clip(p, 1e-9, 1 - 1e-9) / (1 - np.clip(p, 1e-9, 1 - 1e-9)))
    base = logit(modele.scorer(m, alertes_pil))
    baisses = np.zeros((len(alertes_pil), len(vc.VARIABLES)))
    for j, v in enumerate(vc.VARIABLES):
        d = alertes_pil.copy()
        d[v] = reference[v]
        baisses[:, j] = base - logit(modele.scorer(m, d))
    raisons = [" ; ".join(LIBELLES[vc.VARIABLES[j]] for j in np.argsort(-baisses[i])[:3] if baisses[i, j] > 0.05)
               for i in range(len(alertes_pil))]
    journal = pd.DataFrame({"id_operation": pil["id_operation"], "canal": pil["type_operation"], "version_modele": VERSION,
                            "score_modele": np.round(s_pil, 4), "decision_modele": np.where(alerte, "RETENUE", "EXECUTEE"),
                            "decision_regles": np.where(regles_canaux(pil), "REFUSEE", np.where(pil["alerte_generee"], "ALERTE_APRES_EXECUTION", "EXECUTEE")),
                            "latence_ms": None, "raisons": None, "date_scoring": datetime.now(timezone.utc)})
    journal.loc[alerte, "raisons"] = raisons
    journal = journal[(journal["decision_modele"] != "EXECUTEE") | (journal["decision_regles"] != "EXECUTEE")]
    with moteur().begin() as c:
        c.exec_driver_sql("TRUNCATE ia.scores_deploiement")
    journal.to_sql("scores_deploiement", moteur(), schema="ia", if_exists="append", index=False)
    joblib.dump({"modele": m, "variables": vc.VARIABLES, "seuil": seuil, "version": VERSION}, SORTIE / "modele_scoring_canaux.joblib")

    exemples = journal[journal["decision_modele"] == "RETENUE"].merge(pil[["id_operation", "montant", "fraude"]], on="id_operation")
    resultats = {
        "date_calcul": datetime.now(timezone.utc).isoformat(timespec="seconds"), "version_modele": VERSION,
        "periodes": {k: {"operations": len(v), "fraudes": int(v["fraude"].sum()), "fraude_mad": round(float(v.loc[v["fraude"] == 1, "montant"].sum()), 2)}
                     for k, v in p.items()},
        "porte_qualite": porte, "budget_alertes_validation": budget, "duree_entrainement_s": duree,
        "comparaison_validation": comp, "modele_retenu": choix, "seuil": round(seuil, 4),
        "regle_de_choix": {"logistique_validation": lv, "boosting_validation": bv, "ecart_points": round(bv - lv, 1),
                           "alertes_logistique": la, "alertes_boosting": ba, "ratio_alertes": round(la / ba, 2), "choix": choix},
        "pilote_canaux": {"modele": r_mod, "regles": r_reg, "sans_silos": r_silo, "par_type": par_type},
        "pilote_cartes_v1_1": {"modele": cartes_mod, "regles": cartes_reg},
        "tous_canaux": tous, "echelle_banque": echelle,
        "par_type_de_fraude": pil[pil["fraude"] == 1].assign(retenue=alerte[pil["fraude"].to_numpy() == 1])
            .groupby("type_fraude").agg(fraudes=("retenue", "size"), retenues=("retenue", "sum"), montant=("montant", "sum")).reset_index().to_dict("records"),
        "equite": eq, "equite_ratio_max": ratio_eq, "robustesse": rob, "latence": lat, "importance_variables": importance,
        "suivi_mensuel": suivi, "journal_lignes": int(len(journal)),
        "exemples_alertes": exemples.sort_values("score_modele", ascending=False).head(6)[["id_operation", "canal", "score_modele", "montant", "fraude", "raisons"]].to_dict("records"),
        "decision": {"decision": decision, "criteres_cours": criteres, "garde_fous": gardes},
    }
    json.dump(resultats, open(SORTIE / "resultats_deploiement.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2,
              default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return resultats


if __name__ == "__main__":
    import contextlib
    import io
    porte = "existante" if "--porte-existante" in sys.argv else "calcul"
    with contextlib.redirect_stderr(io.StringIO()):
        r = main(publier_om="--sans-om" not in sys.argv, porte=porte)
    print("budget", r["budget_alertes_validation"], "| retenu", r["modele_retenu"], r["regle_de_choix"])
    for k in ("modele", "regles", "sans_silos"):
        x = r["pilote_canaux"][k]
        print(f"{k:11s} bloquée {x['part_fraude_bloquee_montant']} % | alertes {x['alertes']} | précision {x['precision_alertes']} % | retenus à tort {x['clients_retenus_a_tort']}")
    for t in r["pilote_canaux"]["par_type"]:
        print("  ", t["canal"], "modèle", t["modele"]["part_fraude_bloquee_montant"], "règles", t["regles"]["part_fraude_bloquee_montant"])
    print("tous canaux", r["tous_canaux"])
    print("échelle", r["echelle_banque"])
    print("latence", r["latence"], "| équité", r["equite_ratio_max"])
    for t in r["robustesse"]:
        print("  ", t)
    print("décision", r["decision"]["decision"])
    for c in r["decision"]["criteres_cours"] + r["decision"]["garde_fous"]:
        print("  ", "OK" if c["ok"] else "KO", c["critere"], c["valeur"])
