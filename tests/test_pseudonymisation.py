"""Contrôles de la vue prestataire.v_transactions_pseudonymisees (base fraude-db démarrée)."""
import os
import shutil
import subprocess

import pytest

pytestmark = pytest.mark.skipif(shutil.which("docker") is None, reason="docker absent")


def sql(requete):
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    r = subprocess.run(["docker", "exec", "fraude-db", "psql", "-U", "fraude", "-d", "banque_fraude", "-tAc", requete],
                       capture_output=True, text=True, encoding="utf-8", env=env, check=True)
    return r.stdout.strip()


def test_aucune_valeur_en_clair():
    # chaque valeur identifiante de la source est cherchée dans toute la ligne de la vue, convertie en texte
    for col in ("cin", "nom_client", "iban", "telephone", "email", "id_client"):
        n = sql(f"""SELECT count(*) FROM prestataire.v_transactions_pseudonymisees v
                    JOIN operations.transactions t USING (id_transaction)
                    WHERE t.{col} IS NOT NULL AND strpos(v::text, t.{col}) > 0""")
        assert n == "0", f"{col} retrouvé en clair dans {n} lignes"


def test_colonnes_interdites_absentes():
    cols = sql("""SELECT string_agg(column_name, ',') FROM information_schema.columns
                  WHERE table_schema = 'prestataire' AND table_name = 'v_transactions_pseudonymisees'""").split(",")
    for interdite in ("nom_client", "prenom_client", "cin", "iban", "telephone", "email", "date_naissance", "adresse_ip"):
        assert interdite not in cols


def test_meme_client_meme_pseudonyme():
    n = sql("""SELECT count(*) FROM (SELECT t.id_client FROM prestataire.v_transactions_pseudonymisees v
               JOIN operations.transactions t USING (id_transaction)
               GROUP BY t.id_client HAVING count(DISTINCT v.client_pseudo) > 1
                                     OR count(DISTINCT v.cin_pseudo) > 1) x""")
    assert n == "0"


def test_pas_de_collision():
    assert sql("""SELECT count(DISTINCT client_pseudo) = (SELECT count(DISTINCT id_client) FROM operations.transactions)
                  FROM prestataire.v_transactions_pseudonymisees""") == "t"


def test_k_anonymat_ville_tranche_age():
    # k = nombre minimal de clients distincts partageant la même combinaison (ville, tranche d'âge)
    k = int(sql("""SELECT min(n) FROM (SELECT count(DISTINCT client_pseudo) n FROM prestataire.v_transactions_pseudonymisees
                   WHERE pays_transaction = 'MA' GROUP BY ville_transaction, tranche_age) x"""))
    print(f"k-anonymat (ville, tranche d'âge) = {k}")
    assert k >= 2


def test_cle_illisible_par_le_prestataire():
    assert sql("""SELECT has_table_privilege('prestataire_fraude', 'securite.cle_pseudonymisation', 'SELECT')""") == "f"
