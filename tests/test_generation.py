"""Tests du générateur : identifiants valides sur les lignes saines, taux de défauts, historique."""
import csv
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
RAW = RACINE / "data" / "raw"
sys.path.insert(0, str(RACINE / "src" / "generation"))
import generer  # noqa: E402


@pytest.fixture(scope="module")
def donnees():
    subprocess.run([sys.executable, str(RACINE / "src" / "generation" / "generer.py")], check=True, capture_output=True)
    lire = lambda nom: list(csv.DictReader(open(RAW / nom, encoding="utf-8")))
    return {n: lire(f"{n}.csv") for n in ("transactions", "alertes", "fraudes_averees", "manifeste_defauts")}


def cellules_defectueuses(manifeste):
    return {(m["id_transaction"], m["colonne"]) for m in manifeste}


def test_iban_cle_connue():
    # exemple calculé à la main : le contrôle mod 97 d'un IBAN généré vaut 1
    iban = generer.iban_maroc("007", "780", "0000000000001234")
    assert len(iban) == 28 and generer.iban_valide(iban)
    assert not generer.iban_valide(generer._iban_cle_fausse(iban))


def test_iban_sains_valides(donnees):
    defauts = cellules_defectueuses(donnees["manifeste_defauts"])
    sains = [t["iban"] for t in donnees["transactions"] if (t["id_transaction"], "iban") not in defauts]
    assert sains and all(generer.iban_valide(i) for i in sains)


def test_cin_sains_bon_format(donnees):
    defauts = cellules_defectueuses(donnees["manifeste_defauts"])
    motif = re.compile(r"^[A-Z]{1,2}[0-9]{5,6}$")
    sains = [t["cin"] for t in donnees["transactions"] if (t["id_transaction"], "cin") not in defauts]
    assert all(motif.match(c) for c in sains)


def test_taux_defauts_proches_des_cibles(donnees):
    compte = Counter(m["code_defaut"] for m in donnees["manifeste_defauts"])
    for code, _, taux, _ in generer.DEFAUTS:
        assert abs(compte[code] / generer.NB_TRANSACTIONS - taux) < 0.002, code
    assert compte["D01"] == 100 and compte["D02"] == 80


def test_defauts_bien_presents_dans_le_fichier(donnees):
    lignes = {}
    for t in donnees["transactions"]:
        lignes.setdefault(t["id_transaction"], t)
    for m in donnees["manifeste_defauts"]:
        if m["colonne"] != "toutes":
            assert lignes[m["id_transaction"]][m["colonne"]] == m["valeur_injectee"]


def test_vingt_champs_cles():
    assert len(generer.CHAMPS_CLES) == 20


def test_historique_24_mois(donnees):
    dates = sorted(f["date_confirmation"] for f in donnees["fraudes_averees"])
    assert dates[0] <= "2025-01-31" and dates[-1] >= "2026-12-01"
    mois = {d[:7] for d in dates}
    assert len(mois) >= 22  # quelques mois peuvent être vides avec ~110 fraudes


def test_neuf_alertes_sur_dix_faux_positifs(donnees):
    c = Counter(a["conclusion"] for a in donnees["alertes"])
    assert 0.85 <= c["FAUX_POSITIF"] / sum(c.values()) <= 0.95


def test_reproductible(donnees):
    avant = (RAW / "transactions.csv").read_bytes()
    subprocess.run([sys.executable, str(RACINE / "src" / "generation" / "generer.py")], check=True, capture_output=True)
    assert (RAW / "transactions.csv").read_bytes() == avant
