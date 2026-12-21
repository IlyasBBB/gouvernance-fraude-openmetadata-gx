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
MODELE = "registre_ia_banque.scoring_fraude_cartes"
LARGEUR, HAUTEUR, MENU = 1440, 860, 232   # fenêtre du navigateur et largeur du menu latéral (pixels CSS)

# numéro, nom du fichier, chemin de la page, texte à attendre sur la page, [réglage de cadrage]
CAPTURES = [
    (1, "service_postgres_ingere", f"/database/{BASE}", "prestataire"),
    (2, "table_transactions_description", f"/table/{TX}/schema", "Transactions prêtes"),
    (3, "data_owner_et_roles", "/settings/members/teams", "Équipe fraude"),
    (4, "glossaire_termes", "/glossary/Monetique_et_fraude", "Fraude avérée"),
    (5, "glossaire_terme_fraude_averee", "/glossary/Monetique_et_fraude.Fraude_averee", "enquête"),
    (6, "tags_donnees_personnelles", f"/table/{BASE}.referentiel.clients/schema", "IdentifiantNational"),
    (7, "classification_confidentialite", "/tags/Confidentialite", "Secret"),
    (8, "lineage_depot_vers_prestataire", f"/table/{PRESTA}/lineage", "v_transactions_pseudonymisees"),
    (9, "vue_prestataire_pseudonymisee", f"/table/{PRESTA}/schema", "cin_pseudo"),
    (10, "profilage_completude", f"/table/{BASE}.depot.transactions_brutes/profiler/column-profile", "montant"),
    (11, "data_quality_resultats_gx", f"/table/{BRUT}/profiler/data-quality", "R1 · Montant"),
    (12, "data_quality_apres_correction", f"/table/{CTRL}/profiler/data-quality", "R1 · Montant"),
    # phase 1 : pilote de scoring des cartes
    (13, "p1_registre_modele_ia", f"/mlmodel/{MODELE}", "Scoring fraude cartes"),
    (14, "p1_variables_du_modele", f"/mlmodel/{MODELE}", "ratio_montant_habituel", "variables"),
    (15, "p1_lineage_modele", f"/mlmodel/{MODELE}/lineage", "scores_pilote", "lineage"),
    (16, "p1_vue_entrainement_pseudonymisee", f"/table/{BASE}.ia.v_entrainement_cartes/schema", "VariableModele"),
    (17, "p1_porte_qualite_cartes", f"/table/{BASE}.operations.v_operations_cartes_controle/profiler/data-quality", "Q1 · Montant"),
    (18, "p1_glossaire_mode_parallele", "/glossary/Monetique_et_fraude.Mode_parallele", "parallèle"),
    # phase 2 : virements instantanés et banque mobile
    (19, "p2_registre_modele_canaux", "/mlmodel/registre_ia_banque.scoring_fraude_canaux", "Scoring fraude virements et mobile"),
    (20, "p2_lineage_modele_canaux", "/mlmodel/registre_ia_banque.scoring_fraude_canaux/lineage", "scores_deploiement", "lineage"),
    (21, "p2_porte_qualite_canaux", f"/table/{BASE}.operations.v_operations_canaux_controle/profiler/data-quality", "V1 · Montant"),
    (22, "p2_tags_iban_beneficiaire", f"/table/{BASE}.operations.operations_canaux/schema", "adresse_ip", "filtre_iban"),
    (23, "p2_glossaire_compte_mule", "/glossary/Monetique_et_fraude.Compte_mule", "mule"),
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
        # densité de pixels x2 : captures nettes une fois réduites à la largeur d'une page A4
        page = navigateur.new_page(viewport={"width": LARGEUR, "height": HAUTEUR}, device_scale_factor=2, locale="fr-FR")
        connecter(page)
        for num, nom, chemin, attendu, *reglage in CAPTURES:
            if choix and num not in choix:
                continue
            page.goto(OM + quote(chemin, safe="/:?=&-"))
            try:
                page.get_by_text(attendu, exact=False).first.wait_for(timeout=30000)
            except Exception:
                print(f"  {num:02d} : texte « {attendu} » non trouvé, capture prise quand même")
            page.wait_for_timeout(3000)  # l'interface interroge le serveur en continu : pas d'état « réseau inactif »
            if reglage == ["variables"]:   # la liste des variables est sous la description du modèle
                page.evaluate("""() => { const t = [...document.querySelectorAll('*')].find(e => e.childElementCount === 0
                                 && /fonctionnalités utilisées/i.test(e.textContent)); if (t) t.scrollIntoView(); }""")
                bascule = page.locator("div.m-t-sm div.layout-space", has_text="Sources").nth(1)
                bascule.locator("div.layout-space-item").first.click()   # colonnes sources de ratio_montant_habituel
                page.wait_for_timeout(1200)
                page.evaluate("""() => { const t = [...document.querySelectorAll('*')].find(e => e.childElementCount === 0
                                 && e.textContent.trim() === 'ratio_montant_habituel'); if (t) t.scrollIntoView(); }""")
                page.wait_for_timeout(500)
            if reglage == ["filtre_iban"]:   # n'affiche que les colonnes IBAN et leurs tags
                page.get_by_placeholder("Trouver dans la table").first.fill("iban")
                page.wait_for_timeout(2500)
                page.evaluate("() => window.scrollBy(0, 650)")
                page.wait_for_timeout(500)
            if reglage == ["lineage"]:     # masque la mini-carte et agrandit le graphe
                page.add_style_tag(content=".react-flow__minimap { display: none !important; }")
                for _ in range(1):
                    page.click("[data-testid=zoom-in]")
                    page.wait_for_timeout(400)
            fichier = SORTIE / f"{num:02d}_{nom}.png"
            # cadre sans le menu latéral d'OpenMetadata : la place va au contenu
            page.screenshot(path=str(fichier), clip={"x": MENU, "y": 0, "width": LARGEUR - MENU, "height": HAUTEUR})
            print(f"{fichier.name}")
        navigateur.close()


if __name__ == "__main__":
    main({int(a) for a in sys.argv[1:]})
