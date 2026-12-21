"""Porte qualité des sources de la phase 2 (virements instantanés, paiements mobiles), avant tout entraînement.

Même méthode que les phases 0 et 1 : règles Great Expectations publiées dans OpenMetadata, score pondéré et
seuil de 98 % (config/qualite/score.yaml). Une règle de plus, S1, mesure le rapprochement des silos : chaque
opération doit retrouver son client parmi les porteurs de carte.
"""
import sys
from pathlib import Path

import pandas as pd
import yaml

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "phase1"))
import porte_qualite as pq  # noqa: E402
from commun import lire  # noqa: E402

CONFIG = yaml.safe_load(open(RACINE / "config" / "phase2" / "regles_qualite_canaux.yaml", encoding="utf-8"))
PERIMETRES = {"brut": ("depot", "v_operations_canaux_typees"), "corrige": ("operations", "v_operations_canaux_controle")}


def mois_historique():
    r = lire("SELECT count(DISTINCT date_trunc('month', o.horodatage_operation)) AS mois FROM fraude.fraudes_canaux f "
             "JOIN operations.operations_canaux o USING (id_operation) WHERE o.horodatage_operation < '2026-05-01'").iloc[0]
    return int(r.mois)


def controler(publier=True):
    ctl = pq.Controleur(publier=publier)
    manifeste = pd.read_csv(RACINE / "data" / "raw" / "phase2" / "manifeste_defauts_phase2.csv", dtype=str)
    mois = mois_historique()
    sortie = {}
    for perimetre, (schema, vue) in PERIMETRES.items():
        res = ctl.executer(f"phase2_operations_{perimetre}", schema, vue, CONFIG["operations"])
        lignes = pq._tableau(res, CONFIG["operations"])
        if perimetre == "corrige":
            res_s = ctl.executer("phase2_rapprochement_corrige", "qualite", "v_rapprochement_canaux", CONFIG["rapprochement"])
            lignes += pq._tableau(res_s, CONFIG["rapprochement"])
        doublons = next(l["lignes_non_conformes"] for l in lignes if l["id"] == "V6")
        comp = pq.completude(schema, vue, CONFIG["champs_cles"])
        r = pq.score.calculer([{k: v for k, v in l.items() if k != "ids_signales"} for l in lignes], comp, doublons, mois)
        if perimetre == "brut":
            signales = set().union(*(l["ids_signales"] for l in lignes))
            r["detection_defauts"] = {code: round(100 * len(set(g["id_operation"]) & signales) / len(set(g["id_operation"])), 1)
                                      for code, g in manifeste.groupby("code_defaut")}
        sortie[perimetre] = r
    return sortie


if __name__ == "__main__":
    import contextlib
    import io
    with contextlib.redirect_stderr(io.StringIO()):
        res = controler(publier="--sans-om" not in sys.argv)
    for p, r in res.items():
        print(p, r["score_global"], r["decision"], r["raisons"], r.get("detection_defauts", ""))
