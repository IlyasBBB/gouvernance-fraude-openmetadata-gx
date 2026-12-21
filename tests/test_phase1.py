"""Tests de la phase 1 : identifiants, moteur de règles, variables sans fuite du futur, seuil, contrôles IA,
décision du comité, et vue d'entraînement sans donnée identifiante (base fraude-db démarrée)."""
import os
import random
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src" / "phase1"))
import controles_ia  # noqa: E402
import generer_cartes as g  # noqa: E402
import modele  # noqa: E402
import pilote  # noqa: E402
import variables  # noqa: E402


def luhn_ok(n):
    total = 0
    for i, c in enumerate(reversed(n)):
        d = int(c)
        if i % 2 == 1:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def test_numeros_de_carte_valides():
    rng = random.Random(1)
    numeros = [g.numero_carte(rng) for _ in range(500)]
    assert all(len(n) == 16 and luhn_ok(n) for n in numeros)
    faux = numeros[0][:-1] + str((int(numeros[0][-1]) + 1) % 10)
    assert not luhn_ok(faux)


def test_moteur_de_regles():
    base = {"montant": 300.0, "pays_operation": "MA", "_ts": datetime(2026, 5, 1, 14), "mcc": "5411",
            "mode_saisie": "PUCE", "type_operation": "ACHAT", "id_appareil": ""}
    assert g.moteur_regles(base, set())[0] < g.SEUIL_ALERTE
    gros = dict(base, montant=12_000.0)
    assert g.moteur_regles(gros, set())[0] >= g.SEUIL_ALERTE
    etranger_nuit = dict(base, pays_operation="NG", _ts=datetime(2026, 5, 1, 2))
    assert g.moteur_regles(etranger_nuit, set()) == (80, "R_PAYS_ETRANGER")


def _toy():
    t0 = datetime(2026, 1, 1, 10)
    lignes = []
    for k, (minutes, montant, appareil) in enumerate([(0, 100, "A"), (60 * 24, 120, "A"), (60 * 48, 110, "A"),
                                                       (60 * 48 + 10, 2000, "B"), (60 * 48 + 20, 2100, "B")]):
        lignes.append({"id_operation": f"X{k}", "horodatage_operation": t0 + timedelta(minutes=minutes), "montant": float(montant),
                       "carte_pseudo": "c1", "type_operation": "ACHAT", "mode_saisie": "ECOMMERCE", "mcc": "5999",
                       "ville_operation": None, "pays_operation": "MA", "appareil_pseudo": appareil, "reseau_ip": "196.200.1.0",
                       "score_moteur_regles": 0, "alerte_generee": False, "fraude": k >= 3,
                       "date_confirmation": pd.NaT, "type_fraude": None})
    df = pd.DataFrame(lignes)
    df["horodatage_operation"] = pd.to_datetime(df["horodatage_operation"])
    return variables.calculer(df).set_index("id_operation")


def test_variables_utilisent_seulement_le_passe():
    x = _toy()
    assert x.loc["X0", "nb_operations_1h"] == 0 and x.loc["X0", "nb_operations_24h"] == 0
    assert x.loc["X3", "nb_operations_1h"] == 1          # X2, 10 minutes avant
    assert x.loc["X4", "nb_operations_1h"] == 2          # X2 et X3 dans l'heure précédente
    assert x.loc["X2", "nb_operations_24h"] == 0         # X1 est exactement 24 h avant : hors fenêtre
    assert x.loc["X3", "nouvel_appareil"] == 1 and x.loc["X4", "nouvel_appareil"] == 0
    # médiane passée de X3 = médiane(100, 120, 110) = 110
    assert x.loc["X3", "ratio_montant_habituel"] == pytest.approx(2000 / 110)
    assert x.loc["X0", "ratio_montant_habituel"] == 1.0


def test_etiquettes_du_futur_ignorees():
    df = pd.DataFrame({"fraude": [1, 1, 0], "date_confirmation": pd.to_datetime(["2025-10-01", "2025-11-15", None])})
    assert modele.etiquette_connue(df, pd.Timestamp("2025-11-01")).tolist() == [1, 0, 0]


def test_seuil_respecte_le_budget_d_alertes():
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"fraude": rng.random(5000) < 0.02, "montant": rng.uniform(10, 2000, 5000),
                       "carte_pseudo": rng.integers(0, 800, 5000)})
    df["fraude"] = df["fraude"].astype(int)
    score = df["fraude"] * 0.5 + rng.random(5000) * 0.6
    seuil, ind = modele.choisir_seuil(df, score.to_numpy(), alertes_max=150, cout_alerte=120)
    assert ind["alertes"] <= 150
    assert ind["part_fraude_bloquee_montant"] > 0


def test_psi_nul_si_meme_distribution():
    x = np.random.default_rng(1).normal(size=5000)
    assert controles_ia.psi(x, x) < 1e-6
    assert controles_ia.psi(x, x + 2) > 0.25


def _resultat(part, alertes_m, alertes_r, ratio=1.1, perte=5.0, psi=0.05):
    r_m = {"part_fraude_bloquee_montant": part, "alertes": alertes_m}
    r_r = {"alertes": alertes_r}
    rob = [{"test": "T1 x", "perte_points_montant": perte}, {"test": "T2 x", "perte_points_montant": 1.0}]
    return pilote.decider(r_m, r_r, None, 100.0, ratio, rob, "boosting", [{"psi_max": psi}])["decision"]


def test_decision_du_comite():
    assert _resultat(60, 100, 200) == "GO"
    assert _resultat(45, 100, 200) == "NO GO"                # critère de passage : 50 %
    assert _resultat(60, 300, 200) == "NO GO"                # alertes en hausse
    assert _resultat(60, 100, 200, perte=30) == "GO SOUS CONDITIONS"
    assert _resultat(60, 100, 200, ratio=2.0) == "GO SOUS CONDITIONS"


docker = pytest.mark.skipif(shutil.which("docker") is None, reason="docker absent")


def sql(requete):
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    r = subprocess.run(["docker", "exec", "fraude-db", "psql", "-U", "fraude", "-d", "banque_fraude", "-tAc", requete],
                       capture_output=True, text=True, encoding="utf-8", env=env, check=True)
    return r.stdout.strip()


@docker
def test_vue_entrainement_sans_identite():
    cols = sql("""SELECT string_agg(column_name, ',') FROM information_schema.columns
                  WHERE table_schema = 'ia' AND table_name = 'v_entrainement_cartes'""").split(",")
    for interdite in ("numero_carte", "id_client", "nom_client", "prenom_client", "cin", "date_naissance",
                      "ville_residence", "region", "tranche_age", "adresse_ip", "id_appareil"):
        assert interdite not in cols
    n = sql("""SELECT count(*) FROM ia.v_entrainement_cartes v JOIN operations.operations_cartes o USING (id_operation)
               WHERE strpos(v::text, o.numero_carte) > 0 OR strpos(v::text, o.id_client) > 0""")
    assert n == "0"


def test_variables_du_modele_hors_attributs_d_equite():
    for interdite in ("tranche_age", "region", "score_moteur_regles", "alerte_generee"):
        assert interdite not in variables.VARIABLES


@docker
def test_journal_du_pilote_rempli():
    n, sans_raison = sql("""SELECT count(*), count(*) FILTER (WHERE decision_modele = 'ALERTE' AND raisons IS NULL)
                            FROM ia.scores_pilote""").split("|")
    assert int(n) > 0 and sans_raison == "0"
