"""Tests de la phase 2 : mêmes clients que la phase 1, IBAN valides, détection tardive des règles sur les virements,
variables croisées sans information du futur, vues sans donnée identifiante, cohérence de la décision
(base fraude-db démarrée pour les tests marqués « base »)."""
import json
import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src" / "phase1"))
sys.path.insert(0, str(RACINE / "src" / "phase2"))
sys.path.insert(0, str(RACINE / "src" / "generation"))
import variables_canaux as vc  # noqa: E402
from commun import lire  # noqa: E402
from generer import iban_maroc  # noqa: E402

BRUT = RACINE / "data" / "raw"


def iban_valide(iban):
    if len(iban) != 28 or not iban.startswith("MA"):
        return False
    n = int("".join(str(int(c, 36)) for c in iban[4:] + iban[:4]))
    return n % 97 == 1


def test_iban_generes_valides():
    assert iban_valide(iban_maroc("007", "780", "0123456789012345"))
    comptes = pd.read_csv(BRUT / "phase2" / "comptes_clients.csv", dtype=str)
    assert comptes["iban"].map(iban_valide).all()
    assert comptes["iban"].is_unique


def test_memes_clients_que_la_phase1():
    comptes = pd.read_csv(BRUT / "phase2" / "comptes_clients.csv", dtype=str)
    porteurs = pd.read_csv(BRUT / "phase1" / "clients_cartes.csv", dtype=str)
    assert set(comptes["id_client"]) == set(porteurs["id_client"])


def test_regles_ne_bloquent_jamais_un_virement_instantane():
    ops = pd.read_csv(BRUT / "phase2" / "operations_canaux.csv", dtype=str, usecols=["type_operation", "alerte_generee", "moment_alerte", "statut_operation"])
    vir = ops[ops["type_operation"] == "VIREMENT_INSTANTANE"]
    assert (vir["statut_operation"] == "EXECUTE").all()
    assert (vir.loc[vir["alerte_generee"] == "O", "moment_alerte"] == "APRES_EXECUTION").all()


def _mini():
    t = pd.Timestamp
    ops = pd.DataFrame({
        "id_operation": ["a", "b", "c", "d"], "client_pseudo": ["X", "X", "Y", "Z"],
        "horodatage_operation": [t("2025-01-01 10:00"), t("2025-01-05 10:00"), t("2025-01-03 10:00"), t("2025-01-20 10:00")],
        "type_operation": ["VIREMENT_INSTANTANE"] * 4, "canal_initiation": ["MOBILE"] * 4, "montant": [500.0, 9000.0, 7000.0, 8000.0],
        "beneficiaire_pseudo": ["B1", "M", "M", "M"], "appareil_pseudo": ["d1", "d2", "d3", "d4"], "reseau_ip": ["r"] * 4,
        "fraude": [False, False, True, True], "date_confirmation": [pd.NaT, pd.NaT, t("2025-01-10"), t("2025-01-25")]})
    evts = pd.DataFrame({"horodatage_evenement": [t("2025-01-05 09:30"), t("2025-01-05 11:00")], "client_pseudo": ["X", "X"],
                         "type_evenement": ["AJOUT_BENEFICIAIRE", "NOUVEL_APPAREIL"], "appareil_pseudo": ["d2", "d9"], "resultat": ["OK", "OK"]})
    cartes = pd.DataFrame({"horodatage_operation": [t("2025-01-04")], "alerte_generee": [True], "fraude": [True],
                           "date_confirmation": [t("2025-01-08")], "client_pseudo": ["X"]})
    return vc.calculer(ops, evts, cartes).set_index("id_operation")


def test_variables_croisees_sans_information_du_futur():
    df = _mini()
    # bénéficiaire ajouté 30 minutes avant l'opération b
    assert abs(df.loc["b", "log_min_depuis_ajout_beneficiaire"] - __import__("numpy").log1p(30)) < 1e-6
    # l'appareil enrôlé APRÈS l'opération b ne doit pas être vu
    assert df.loc["b", "log_min_depuis_nouvel_appareil_enrole"] == __import__("numpy").log1p(vc.PLAFOND_MIN)
    # fraude carte confirmée le 08/01 : inconnue le 05/01
    assert df.loc["b", "log_min_depuis_fraude_carte_confirmee"] == __import__("numpy").log1p(vc.PLAFOND_MIN)


def test_compte_mule_connu_seulement_apres_confirmation():
    df = _mini()
    assert df.loc["b", "beneficiaire_mule_connu"] == 0   # le 05/01, la fraude vers M n'est confirmée que le 10/01
    assert df.loc["c", "beneficiaire_mule_connu"] == 0   # c est la fraude elle-même
    assert df.loc["d", "beneficiaire_mule_connu"] == 1   # le 20/01, M est connu comme mule


def test_vues_ia_sans_donnee_identifiante():
    interdites = {"id_client", "nom_client", "prenom_client", "cin", "iban", "iban_emetteur", "iban_beneficiaire", "id_appareil",
                  "adresse_ip", "telephone", "email", "numero_carte", "date_naissance"}
    for vue in ("v_entrainement_canaux", "v_evenements_mobile", "v_pont_cartes_clients"):
        cols = set(lire(f"SELECT column_name FROM information_schema.columns WHERE table_schema = 'ia' AND table_name = '{vue}'")["column_name"])
        assert cols and not (cols & interdites), vue


def test_silos_rapproches():
    r = lire("SELECT count(*) FILTER (WHERE NOT client_rapproche) AS orphelins, count(*) AS n FROM qualite.v_rapprochement_canaux").iloc[0]
    assert r.n > 0 and r.orphelins == 0


def test_decision_coherente():
    r = json.load(open(RACINE / "livrables" / "phase2" / "resultats_deploiement.json", encoding="utf-8"))
    t = r["tous_canaux"]
    assert abs(t["part_bloquee_deploiement"] - round(100 * (1 - t["pertes_deploiement_mad"] / t["fraude_mad"]), 1)) <= 0.1
    criteres, gardes = r["decision"]["criteres_passage"], r["decision"]["garde_fous"]
    attendu = "NO GO" if not all(c["ok"] for c in criteres) else ("GO" if all(c["ok"] for c in gardes) else "GO SOUS CONDITIONS")
    assert r["decision"]["decision"] == attendu
    assert r["latence"]["p99_ms"] <= 100
