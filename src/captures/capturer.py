"""Prend les captures du catalogue OpenMetadata pour les livrables (livrables/captures/NN_sujet.png).

Usage : python src/captures/capturer.py [numéro ...]   (sans argument : toutes les captures)
"""
import sys
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src" / "catalogue"))
from connexion import EMAIL, mot_de_passe  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]
SORTIE = RACINE / "livrables" / "captures"
OM = "http://localhost:8585"
BASE = "banque_fraude_pg.banque_fraude"
TX = f"{BASE}.operations.transactions"
BRUT = f"{BASE}.depot.v_transactions_typees"
CTRL = f"{BASE}.operations.v_transactions_controle"
PRESTA = f"{BASE}.prestataire.v_transactions_pseudonymisees"

# numéro, nom du fichier, chemin de la page, texte à attendre sur la page
CAPTURES = [
    (1, "service_postgres_ingere", f"/database/{BASE}", "prestataire"),
    (2, "table_transactions_description", f"/table/{TX}/schema", "Transactions prêtes"),
    (3, "data_owner_et_roles", f"/table/{TX}", "Ilyas Ben Alla"),
    (4, "glossaire_termes", "/glossary/Monetique_et_fraude", "Fraude avérée"),
    (5, "glossaire_terme_fraude_averee", "/glossary/Monetique_et_fraude.Fraude_averee", "enquête"),
    (6, "tags_donnees_personnelles", "/tags/Loi_09_08", "IdentifiantNational"),
    (7, "classification_confidentialite", "/tags/Confidentialite", "Secret"),
    (8, "lineage_depot_vers_prestataire", f"/table/{PRESTA}/lineage", "v_transactions_pseudonymisees"),
    (9, "vue_prestataire_pseudonymisee", f"/table/{PRESTA}/schema", "cin_pseudo"),
    (10, "profilage_completude", f"/table/{BASE}.depot.transactions_brutes/profiler/column-profile", "montant"),
    (11, "data_quality_resultats_gx", f"/table/{BRUT}/profiler/data-quality", "expect_column_values"),
    (12, "data_quality_apres_correction", f"/table/{CTRL}/profiler/data-quality", "expect_column_values"),
]


def connecter(page):
    page.goto(f"{OM}/signin")
    page.fill("input[name=email]", EMAIL)
    page.fill("input[name=password]", mot_de_passe())
    page.click("[data-testid=login]")
    page.wait_for_url(lambda url: "signin" not in url, timeout=60000)


def main(choix):
    SORTIE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        page = navigateur.new_page(viewport={"width": 1600, "height": 900}, locale="fr-FR")
        connecter(page)
        for num, nom, chemin, attendu in CAPTURES:
            if choix and num not in choix:
                continue
            page.goto(OM + quote(chemin, safe="/:?=&-"))
            try:
                page.get_by_text(attendu, exact=False).first.wait_for(timeout=30000)
            except Exception:
                print(f"  {num:02d} : texte « {attendu} » non trouvé, capture prise quand même")
            page.wait_for_timeout(3000)  # l'interface interroge le serveur en continu : pas d'état « réseau inactif »
            fichier = SORTIE / f"{num:02d}_{nom}.png"
            page.screenshot(path=str(fichier))
            print(f"{fichier.name}")
        navigateur.close()


if __name__ == "__main__":
    main({int(a) for a in sys.argv[1:]})
