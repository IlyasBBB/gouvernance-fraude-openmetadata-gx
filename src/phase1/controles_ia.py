"""Contrôles d'une IA de confiance appliqués au modèle de scoring (cours p. 103 à 105).

- équité (principe 5) : écarts de cartes bloquées à tort entre groupes d'âge et régions ;
- robustesse (principe 2) : le fraudeur s'adapte, que reste-t-il de la détection ?
- transparence et contrôle humain (principes 4 et 1) : les raisons de chaque alerte, lisibles par l'analyste ;
- suivi (p. 105 étape 6) : dérive des variables (PSI) et performance mois par mois.
"""
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from commun import config, lire
from modele import scorer
from variables import VARIABLES


# ---------- équité ----------

def equite(pilote, alerte, alerte_regles):
    groupes = lire("SELECT carte_pseudo, tranche_age, region FROM ia.v_groupes_equite")
    d = pilote[["carte_pseudo", "fraude"]].assign(alerte_modele=alerte, alerte_regles=alerte_regles)
    d = d.merge(groupes, on="carte_pseudo", how="left")
    legit = d[d["fraude"] == 0]
    sortie = {}
    for axe in ("tranche_age", "region"):
        lignes = []
        cartes = legit.groupby(axe)["carte_pseudo"].nunique()
        for qui in ("modele", "regles"):
            a_tort = legit[legit[f"alerte_{qui}"]].groupby(axe)["carte_pseudo"].nunique().reindex(cartes.index, fill_value=0)
            taux = 100 * a_tort / cartes
            moyenne = 100 * a_tort.sum() / cartes.sum()
            for g in cartes.index:
                lignes.append({"groupe": g, "systeme": qui, "cartes_actives": int(cartes[g]),
                               "cartes_bloquees_a_tort": int(a_tort[g]), "taux_pct": round(float(taux[g]), 2),
                               "ratio_a_la_moyenne": round(float(taux[g] / moyenne), 2) if moyenne else None})
        sortie[axe] = lignes
    ratio_max = max(l["ratio_a_la_moyenne"] for axe in sortie.values() for l in axe
                    if l["systeme"] == "modele" and l["cartes_actives"] >= 100)
    return sortie, ratio_max


# ---------- robustesse ----------

def _bloque(df, score, seuil):
    f = df["fraude"].to_numpy() == 1
    a = score >= seuil
    m = df["montant"].to_numpy()
    return round(100 * m[f & a].sum() / m[f].sum(), 1), round(100 * (f & a).sum() / f.sum(), 1)


def robustesse(modele, pilote, seuil):
    """Tests d'attaque : on modifie les opérations frauduleuses du pilote comme le ferait un fraudeur averti."""
    base_mad, base_nb = _bloque(pilote, scorer(modele, pilote), seuil)
    fraude = pilote["fraude"] == 1

    def attaque(transformer):
        d = pilote.copy()
        d.loc[fraude] = transformer(d.loc[fraude].copy())
        return _bloque(d, scorer(modele, d), seuil)

    def sous_seuils(x):
        nouveau = x["montant"].clip(upper=990.0)            # chaque achat découpé sous 1 000 MAD
        if "cumul_7j_habituel" in x:                         # variables de la v1.1
            habituel = x["montant"] / x["ratio_montant_habituel"]
            x["cumul_7j_habituel"] = ((x["montant_7j"] + nouveau) / habituel).clip(upper=500)
        x["ratio_montant_habituel"] *= nouveau / x["montant"]
        x["log_montant"] = np.log1p(nouveau)
        return x

    def patient(x):                                        # une opération par jour au plus
        x["nb_operations_1h"] = 0
        x["nb_operations_24h"] = 0
        x["montant_24h"] = 0.0
        x["log_minutes_depuis_precedente"] = np.log1p(24 * 60.0)
        return x

    def imitation(x):                                      # copie parfaite des habitudes (pire cas)
        x["ratio_montant_habituel"] = 1.0
        for c in ("nouveau_mcc", "hors_ville_habituelle", "nouveau_pays", "nouvel_appareil", "nouveau_reseau_ip", "etranger"):
            x[c] = 0
        return x

    tests = {
        "T1 montants découpés sous 1 000 MAD": sous_seuils,
        "T2 fraudeur patient (une opération par jour)": patient,
        "T3 imitation complète des habitudes (pire cas)": imitation,
    }
    resultats = [{"test": "T0 référence (pilote tel quel)", "bloquee_montant": base_mad, "bloquee_nombre": base_nb,
                  "perte_points_montant": 0.0}]
    for nom, t in tests.items():
        mad, nb = attaque(t)
        resultats.append({"test": nom, "bloquee_montant": mad, "bloquee_nombre": nb,
                          "perte_points_montant": round(base_mad - mad, 1)})
    # T4 : panne de la source « appareil » (toutes les opérations, pas seulement la fraude)
    d = pilote.copy()
    d["nouvel_appareil"] = 0
    d["nouveau_reseau_ip"] = 0
    s = scorer(modele, d)
    mad, nb = _bloque(d, s, seuil)
    resultats.append({"test": "T4 panne de la donnée appareil et réseau", "bloquee_montant": mad, "bloquee_nombre": nb,
                      "perte_points_montant": round(base_mad - mad, 1), "alertes": int((s >= seuil).sum())})
    return resultats


# ---------- transparence ----------

def libelles():
    lib = {k: v["libelle"] for k, v in config("variables.yaml")["variables"].items()}
    from commun import RACINE
    import yaml
    chemin = RACINE / "config" / "phase2" / "variables_v11.yaml"
    if chemin.exists():
        lib.update({k: v["libelle"] for k, v in yaml.safe_load(open(chemin, encoding="utf-8"))["variables"].items()})
    return lib


def colonnes(modele):
    return list(getattr(modele, "feature_names_in_", VARIABLES))


def importance_globale(modele, validation):
    cols = colonnes(modele)
    r = permutation_importance(modele, validation[cols], validation["fraude"], scoring="average_precision",
                               n_repeats=3, random_state=2027, n_jobs=1)
    lib = libelles()
    t = pd.DataFrame({"variable": cols, "libelle": [lib[v] for v in cols],
                      "importance": r.importances_mean}).sort_values("importance", ascending=False)
    t["importance"] = t["importance"].round(4)
    return t


def raisons(modele, alertes, reference):
    """Pour chaque alerte : les 3 variables dont la remise à une valeur « normale » fait le plus baisser le score.

    Valeur normale = médiane des opérations légitimes de l'entraînement. Méthode par occultation, simple à
    expliquer à un analyste : « sans ce nouvel appareil, le score serait passé de 0,91 à 0,22 ».
    """
    lib = libelles()
    base = scorer(modele, alertes)
    cols = colonnes(modele)
    baisses = np.zeros((len(alertes), len(cols)))
    for j, v in enumerate(cols):
        d = alertes.copy()
        d[v] = reference[v]
        baisses[:, j] = base - scorer(modele, d)
    sortie = []
    for i in range(len(alertes)):
        top = np.argsort(-baisses[i])[:3]
        sortie.append(" ; ".join(f"{lib[cols[j]]} (−{baisses[i, j]:.2f})".replace(".", ",") for j in top if baisses[i, j] > 0.01))
    return sortie


# ---------- suivi : dérive et performance mensuelle ----------

def psi(reference, courant, bins=10):
    reference, courant = np.asarray(reference, float), np.asarray(courant, float)
    if len(np.unique(reference)) <= 2:
        bords = np.array([-np.inf, 0.5, np.inf])
    else:
        bords = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1)))
        bords[0], bords[-1] = -np.inf, np.inf
    r = np.histogram(reference, bords)[0] / len(reference)
    c = np.histogram(courant, bords)[0] / max(len(courant), 1)
    r, c = np.clip(r, 1e-4, None), np.clip(c, 1e-4, None)
    return float(np.sum((c - r) * np.log(c / r)))


def suivi_mensuel(modele, entrainement, pilote, seuil, cout_alerte):
    from modele import indicateurs
    lignes = []
    score = scorer(modele, pilote)
    mcc = "nouveau_mcc" in entrainement      # variable propre aux cartes
    reference_mcc = round(100 * float(entrainement["nouveau_mcc"].mean()), 1) if mcc else None
    for mois, idx in pilote.groupby(pilote["horodatage_operation"].dt.to_period("M")).groups.items():
        d = pilote.loc[idx]
        s = score[pilote.index.get_indexer(idx)]
        psis = {v: psi(entrainement[v], d[v]) for v in colonnes(modele)}
        pire = max(psis, key=psis.get)
        im = indicateurs(d, s >= seuil, cout_alerte)
        ir = indicateurs(d, d["alerte_generee"].to_numpy(), cout_alerte)
        # dérive des fraudes elles-mêmes : comment les fraudeurs ont changé
        psi_fraude = psi(entrainement.loc[entrainement["fraude"] == 1, "log_montant"], d.loc[d["fraude"] == 1, "log_montant"])
        lignes.append({"mois": str(mois), "operations": len(d), "fraudes": im["fraudes"],
                       "bloquee_modele_montant": im["part_fraude_bloquee_montant"],
                       "bloquee_regles_montant": ir["part_fraude_bloquee_montant"],
                       "alertes_modele": im["alertes"], "alertes_regles": ir["alertes"],
                       "psi_max": round(psis[pire], 3), "variable_psi_max": pire,
                       "part_nouveau_mcc_pct": round(100 * float(d["nouveau_mcc"].mean()), 1) if mcc else None,
                       "psi_montant_des_fraudes": round(psi_fraude, 3), "part_nouveau_mcc_entrainement_pct": reference_mcc})
    return lignes
