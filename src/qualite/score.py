"""Score qualité COMEX : agrège les résultats des règles socle en un score pondéré et une décision.

Entrée : liste de résultats {id, dimension, criticite, lignes_controlees, lignes_non_conformes}
Sortie : dict JSON-sérialisable (score global, scores par dimension, décision et ses raisons).
"""
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[2]


def charger_config():
    return yaml.safe_load(open(RACINE / "config" / "qualite" / "score.yaml", encoding="utf-8"))


def taux_conformite(r):
    if r["lignes_controlees"] == 0:
        return 1.0
    return 1 - r["lignes_non_conformes"] / r["lignes_controlees"]


def score_pondere(resultats, poids):
    total = sum(poids[r["criticite"]] for r in resultats)
    return 100 * sum(poids[r["criticite"]] * taux_conformite(r) for r in resultats) / total


def decider(score_global, completude_champs_cles, doublons_techniques, mois_historique, regles):
    go = regles["go"]
    raisons = []
    if score_global < go["score_global_min"]:
        raisons.append(f"score global {score_global:.2f} % < {go['score_global_min']} %")
    if completude_champs_cles < go["completude_champs_cles_min"]:
        raisons.append(f"complétude des 20 champs clés {completude_champs_cles:.2f} % < {go['completude_champs_cles_min']} %")
    if doublons_techniques > go["doublons_techniques_max"]:
        raisons.append(f"{doublons_techniques} doublons techniques")
    if mois_historique < go["mois_historique_fraude_min"]:
        raisons.append(f"{mois_historique} mois d'historique étiqueté < {go['mois_historique_fraude_min']}")
    if not raisons:
        return "GO", raisons
    if score_global >= regles["go_sous_conditions"]["score_global_min"]:
        return "GO SOUS CONDITIONS", raisons
    return "NO GO", raisons


def calculer(resultats, completude_champs_cles, doublons_techniques, mois_historique, config=None):
    config = config or charger_config()
    poids = config["poids"]
    dimensions = sorted({r["dimension"] for r in resultats})
    global_ = score_pondere(resultats, poids)
    decision, raisons = decider(global_, completude_champs_cles, doublons_techniques, mois_historique, config["decision"])
    return {
        "score_global": round(global_, 2),
        "scores_par_dimension": {d: round(score_pondere([r for r in resultats if r["dimension"] == d], poids), 2)
                                 for d in dimensions},
        "completude_champs_cles": round(completude_champs_cles, 2),
        "doublons_techniques": doublons_techniques,
        "mois_historique_fraude": mois_historique,
        "decision": decision,
        "raisons": raisons,
        "regles": [{**r, "taux_conformite": round(100 * taux_conformite(r), 2)} for r in resultats],
    }
