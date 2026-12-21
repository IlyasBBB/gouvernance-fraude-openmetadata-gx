"""Variables du modèle des virements instantanés et des paiements mobiles (phase 2).

Toutes calculées sur les vues pseudonymisées du schéma ia, avec le seul passé du client au moment de l'opération.
Trois familles lèvent les silos du cours (p. 28), parce qu'elles croisent les canaux pour un même client :
- événements de la banque mobile juste avant l'opération (nouvel appareil, ajout de bénéficiaire, plafond...) ;
- fraude carte récente du même client (pont carte -> client) ;
- bénéficiaire déjà reconnu comme compte mule dans la fraude d'un autre client.
Une fraude n'est utilisée que si elle était confirmée avant l'opération (pas d'information du futur).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "phase1"))
from commun import lire  # noqa: E402

PLAFOND_MIN = 60 * 24 * 365.0


def charger():
    ops = lire("SELECT * FROM ia.v_entrainement_canaux")
    evts = lire("SELECT horodatage_evenement, client_pseudo, type_evenement, appareil_pseudo, resultat FROM ia.v_evenements_mobile")
    cartes = lire("SELECT c.horodatage_operation, c.alerte_generee, c.fraude, c.date_confirmation, p.client_pseudo "
                  "FROM ia.v_entrainement_cartes c JOIN ia.v_pont_cartes_clients p USING (carte_pseudo)")
    for d, cols in ((ops, ["horodatage_operation", "date_confirmation"]), (evts, ["horodatage_evenement"]),
                    (cartes, ["horodatage_operation", "date_confirmation"])):
        for c in cols:
            d[c] = pd.to_datetime(d[c])
    ops["montant"] = ops["montant"].astype(float)
    return ops, evts, cartes


def _dernier_avant(ops, evenements, colonne_temps, nom):
    """Minutes écoulées depuis le dernier événement du client avant l'opération (plafonnées à un an)."""
    e = evenements[["client_pseudo", colonne_temps]].dropna().sort_values(colonne_temps).rename(columns={colonne_temps: "_t"})
    e["_t"] = e["_t"].astype("datetime64[us]")
    o = ops[["horodatage_operation", "client_pseudo"]].reset_index().sort_values("horodatage_operation")
    o["horodatage_operation"] = o["horodatage_operation"].astype("datetime64[us]")
    m = pd.merge_asof(o, e, left_on="horodatage_operation", right_on="_t", by="client_pseudo", direction="backward",
                      allow_exact_matches=False)
    minutes = ((m["horodatage_operation"] - m["_t"]).dt.total_seconds() / 60).fillna(PLAFOND_MIN).clip(upper=PLAFOND_MIN)
    return pd.Series(minutes.to_numpy(), index=m["index"]).sort_index().rename(nom)


def calculer(ops, evts, cartes):
    df = ops.sort_values(["client_pseudo", "horodatage_operation", "id_operation"]).reset_index(drop=True)
    g = df.groupby("client_pseudo", sort=False)
    df["est_virement"] = (df["type_operation"] == "VIREMENT_INSTANTANE").astype(int)
    df["canal_web"] = (df["canal_initiation"] == "WEB").astype(int)
    df["log_montant"] = np.log1p(df["montant"])
    med = df.groupby(["client_pseudo", "type_operation"], sort=False)["montant"].transform(lambda s: s.expanding().median().shift(1))
    df["ratio_montant_habituel"] = (df["montant"] / med).fillna(1.0).clip(upper=500)
    t = df["horodatage_operation"]
    df["heure"] = t.dt.hour
    df["nuit"] = (df["heure"] < 5).astype(int)

    # vitesse sur le canal
    indexe = df.set_index("horodatage_operation")
    for fenetre, nom in (("1h", "1h"), ("24h", "24h")):
        r = indexe.groupby("client_pseudo", sort=False)["montant"].rolling(fenetre)
        df[f"nb_operations_{nom}"] = r.count().to_numpy() - 1
        df[f"montant_{nom}"] = r.sum().to_numpy() - df["montant"].to_numpy()

    # nouveauté
    premier = lambda col: (df.groupby(["client_pseudo", col], dropna=True).cumcount().eq(0) & df[col].notna()).astype(int)
    df["nouveau_beneficiaire"] = premier("beneficiaire_pseudo") * df["est_virement"]
    df["nouvel_appareil"] = premier("appareil_pseudo")
    df["nouveau_reseau_ip"] = premier("reseau_ip")

    # silos 1 : événements de la banque mobile juste avant l'opération
    for typ, nom in (("NOUVEL_APPAREIL", "nouvel_appareil_enrole"), ("AJOUT_BENEFICIAIRE", "ajout_beneficiaire"),
                     ("CHANGEMENT_PLAFOND", "changement_plafond"), ("CHANGEMENT_TELEPHONE", "changement_telephone"),
                     ("ECHEC_CONNEXION", "echec_connexion")):
        minutes = _dernier_avant(df, evts[evts["type_evenement"] == typ], "horodatage_evenement", nom)
        df[f"log_min_depuis_{nom}"] = np.log1p(minutes.to_numpy())

    # silos 2 : la carte du même client, côté cartes
    fraudes_carte = cartes[cartes["fraude"]].copy()
    df["log_min_depuis_fraude_carte_confirmee"] = np.log1p(_dernier_avant(df, fraudes_carte, "date_confirmation", "f").to_numpy())
    df["log_min_depuis_alerte_carte"] = np.log1p(_dernier_avant(df, cartes[cartes["alerte_generee"]], "horodatage_operation", "a").to_numpy())

    # silos 3 : bénéficiaire déjà reconnu comme mule (fraude confirmée sur un autre client avant l'opération)
    mules = (df[df["fraude"] & df["beneficiaire_pseudo"].notna()].groupby("beneficiaire_pseudo")["date_confirmation"].min()
             .rename("_premiere_confirmation"))
    df = df.join(mules, on="beneficiaire_pseudo")
    df["beneficiaire_mule_connu"] = (df["_premiere_confirmation"].astype("datetime64[us]")
                                     < df["horodatage_operation"].astype("datetime64[us]")).astype(int)
    df["fraude"] = df["fraude"].astype(int)
    return df.drop(columns="_premiere_confirmation").sort_values(["horodatage_operation", "id_operation"]).reset_index(drop=True)


VARIABLES_CROISEES = ["log_min_depuis_nouvel_appareil_enrole", "log_min_depuis_ajout_beneficiaire", "log_min_depuis_changement_plafond",
                      "log_min_depuis_changement_telephone", "log_min_depuis_echec_connexion",
                      "log_min_depuis_fraude_carte_confirmee", "log_min_depuis_alerte_carte", "beneficiaire_mule_connu"]
VARIABLES_CANAL = ["est_virement", "canal_web", "log_montant", "ratio_montant_habituel", "heure", "nuit", "nb_operations_1h",
                   "nb_operations_24h", "montant_1h", "montant_24h", "nouveau_beneficiaire", "nouvel_appareil", "nouveau_reseau_ip"]
VARIABLES = VARIABLES_CANAL + VARIABLES_CROISEES
