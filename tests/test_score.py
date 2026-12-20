"""Score calculé à la main sur un petit cas."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "qualite"))
import score  # noqa: E402

CAS = [
    # critique (poids 3) : 90 % conforme ; majeure (poids 2) : 100 % ; mineure (poids 1) : 50 %
    {"id": "A", "dimension": "Complétude", "criticite": "critique", "lignes_controlees": 100, "lignes_non_conformes": 10},
    {"id": "B", "dimension": "Validité", "criticite": "majeure", "lignes_controlees": 100, "lignes_non_conformes": 0},
    {"id": "C", "dimension": "Validité", "criticite": "mineure", "lignes_controlees": 100, "lignes_non_conformes": 50},
]


def test_score_a_la_main():
    # (3 x 0,9 + 2 x 1 + 1 x 0,5) / 6 = 5,2 / 6 = 86,67 %
    r = score.calculer(CAS, completude_champs_cles=99, doublons_techniques=0, mois_historique=24)
    assert r["score_global"] == 86.67
    # Validité : (2 x 1 + 1 x 0,5) / 3 = 83,33 %
    assert r["scores_par_dimension"] == {"Complétude": 90.0, "Validité": 83.33}
    assert r["decision"] == "NO GO"


def test_go_si_tout_est_au_dessus_des_seuils():
    propre = [dict(c, lignes_non_conformes=0) for c in CAS]
    assert score.calculer(propre, 99.5, 0, 24)["decision"] == "GO"


def test_go_sous_conditions_entre_95_et_98():
    cas = [dict(CAS[0], lignes_non_conformes=3)]  # 97 %
    r = score.calculer(cas, 99, 0, 24)
    assert r["decision"] == "GO SOUS CONDITIONS" and len(r["raisons"]) == 1


def test_doublon_technique_empeche_le_go():
    propre = [dict(c, lignes_non_conformes=0) for c in CAS]
    assert score.calculer(propre, 99, 1, 24)["decision"] == "GO SOUS CONDITIONS"
