"""Variables du modèle de scoring, calculées sur la vue pseudonymisée ia.v_entrainement_cartes.

Règle de construction : chaque variable n'utilise que le passé de la carte au moment de l'opération
(ce que le système monétique connaît en temps réel). Aucune variable d'identité : ni nom, ni CIN, ni âge,
ni ville de résidence (cours p. 103, principe « vie privée et données » : minimiser et pseudonymiser).
Le catalogue des variables, avec leur justification, est dans config/phase1/variables.yaml.
"""
import numpy as np
import pandas as pd

from commun import lire

MCC_RISQUE = {"5944", "7995", "5732", "7011"}


def charger():
    df = lire("SELECT id_operation, horodatage_operation, montant, carte_pseudo, type_operation, mode_saisie, "
              "mcc, ville_operation, pays_operation, appareil_pseudo, reseau_ip, score_moteur_regles, "
              "alerte_generee, fraude, date_confirmation, type_fraude FROM ia.v_entrainement_cartes")
    df["horodatage_operation"] = pd.to_datetime(df["horodatage_operation"])
    df["date_confirmation"] = pd.to_datetime(df["date_confirmation"])
    df["montant"] = df["montant"].astype(float)
    return df.sort_values(["carte_pseudo", "horodatage_operation", "id_operation"]).reset_index(drop=True)


def _deja_vu(df, colonne):
    """1 si la valeur n'a jamais été vue sur cette carte avant l'opération (valeur vide = 0)."""
    premier = df.groupby(["carte_pseudo", colonne], dropna=True).cumcount().eq(0)
    return (premier & df[colonne].notna()).astype(int)


def calculer(df):
    df = df.copy()
    g = df.groupby("carte_pseudo", sort=False)
    t = df["horodatage_operation"]

    # Habitudes de montant : médiane des opérations précédentes de la carte
    df["nb_operations_passees"] = g.cumcount()
    mediane_passee = g["montant"].transform(lambda s: s.expanding().median().shift(1))
    df["ratio_montant_habituel"] = (df["montant"] / mediane_passee).fillna(1.0).clip(upper=200)
    df["log_montant"] = np.log1p(df["montant"])

    # Vitesse : opérations et montant de la même carte dans l'heure et les 24 h précédentes
    indexe = df.set_index("horodatage_operation")
    for fenetre, nom in (("1h", "1h"), ("24h", "24h"), ("7D", "7j")):
        r = indexe.groupby("carte_pseudo", sort=False)["montant"].rolling(fenetre)
        df[f"nb_operations_{nom}"] = r.count().to_numpy() - 1
        if nom in ("24h", "7j"):
            df[f"montant_{nom}"] = r.sum().to_numpy() - df["montant"].to_numpy()
    # Cumul sur 7 jours, opération comprise, rapporté au montant habituel de la carte (version 1.1, condition C1 :
    # un fraudeur qui découpe ses achats garde un cumul élevé même si chaque achat est petit)
    df["cumul_7j_habituel"] = ((df["montant_7j"] + df["montant"]) / mediane_passee).fillna(1.0).clip(upper=500)
    precedente = g["horodatage_operation"].shift(1)
    df["minutes_depuis_precedente"] = ((t - precedente).dt.total_seconds() / 60).fillna(60 * 24 * 90).clip(upper=60 * 24 * 90)
    df["log_minutes_depuis_precedente"] = np.log1p(df["minutes_depuis_precedente"])

    # Nouveauté pour la carte
    df["nouvel_appareil"] = _deja_vu(df, "appareil_pseudo")
    df["nouveau_reseau_ip"] = _deja_vu(df, "reseau_ip")
    df["nouveau_pays"] = _deja_vu(df, "pays_operation")
    df["nouveau_mcc"] = _deja_vu(df, "mcc")
    df["hors_ville_habituelle"] = _hors_ville_habituelle(df)

    # Contexte de l'opération
    df["etranger"] = (df["pays_operation"] != "MA").astype(int)
    df["heure"] = t.dt.hour
    df["nuit"] = (df["heure"] < 5).astype(int)
    df["retrait"] = (df["type_operation"] == "RETRAIT").astype(int)
    df["mcc_risque"] = df["mcc"].isin(MCC_RISQUE).astype(int)
    for mode in ("PUCE", "SANS_CONTACT", "PISTE", "ECOMMERCE"):
        df[f"mode_{mode.lower()}"] = (df["mode_saisie"] == mode).astype(int)
    df["historique_court"] = (df["nb_operations_passees"] < 5).astype(int)
    df["fraude"] = df["fraude"].astype(int)
    return df.sort_values(["horodatage_operation", "id_operation"]).reset_index(drop=True)


def _hors_ville_habituelle(df):
    """1 si l'opération en magasin a lieu hors de la ville la plus fréquente des opérations passées de la carte."""
    sortie = np.zeros(len(df), dtype=int)
    for _, idx in df.groupby("carte_pseudo", sort=False).indices.items():
        compte = {}
        for i in idx:
            v = df.at[i, "ville_operation"]
            if v and isinstance(v, str):
                if compte:
                    habituelle = max(compte, key=compte.get)
                    sortie[i] = int(v != habituelle)
                compte[v] = compte.get(v, 0) + 1
    return sortie


VARIABLES = [
    "log_montant", "ratio_montant_habituel", "nb_operations_1h", "nb_operations_24h", "montant_24h",
    "log_minutes_depuis_precedente", "nouvel_appareil", "nouveau_reseau_ip", "nouveau_pays", "nouveau_mcc",
    "hors_ville_habituelle", "etranger", "heure", "nuit", "retrait", "mcc_risque", "mode_puce",
    "mode_sans_contact", "mode_piste", "mode_ecommerce", "historique_court",
]

# Version 1.1 du modèle (phase 2, condition C1 du comité IA) : variables de cumul sur 7 jours en plus
VARIABLES_V11 = VARIABLES + ["nb_operations_7j", "montant_7j", "cumul_7j_habituel"]
