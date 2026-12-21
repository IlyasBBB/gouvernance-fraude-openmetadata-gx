"""Produit livrables/rapport_projet.pdf : le rapport complet du projet, phases 0, 1 et 2.

Partie I, phase 0 (prérequis data, les cinq étapes de l'énoncé) ; partie II, phase 1 (pilote de scoring des cartes) ;
partie III, phase 2 (déploiement aux virements instantanés et à la banque mobile, chapitres dans rapport_phase2.py).
Le texte est écrit ici. Les chiffres viennent de livrables/score_qualite.json (phase 0), de
livrables/phase1/resultats_pilote.json (phase 1), de config/ et du manifeste des défauts.
Mise en page : src/restitution/latex.py (XeLaTeX). L'ancienne version HTML (mise_en_page.py, Paged.js) reste disponible par main().
Usage : python src/restitution/rapport_projet.py
"""
import csv
import json
from collections import Counter
from html import escape
from pathlib import Path

import yaml
from pypdf import PdfReader, PdfWriter

import tempfile

from mise_en_page import Document, code, html_complet, imprimer, imprimer_simple
from rapport import LIBELLES_DEFAUTS, LIBELLES_REGLES, nombre, pct
import rapport_phase2 as p2

RACINE = Path(__file__).resolve().parents[2]
SORTIE = RACINE / "livrables" / "rapport_projet.pdf"
CAPT = RACINE / "livrables" / "captures"
FIG = RACINE / "livrables" / "phase1" / "figures"
DEPOT_GITHUB = "github.com/IlyasBBB/gouvernance-fraude-openmetadata-gx"
AUTEUR = "Ilyas Ben Alla"

# ---------------------------------------------------------------- données
lire_yaml = lambda *p: yaml.safe_load(open(RACINE.joinpath(*p), encoding="utf-8"))
S = json.load(open(RACINE / "livrables" / "score_qualite.json", encoding="utf-8"))
R = json.load(open(RACINE / "livrables" / "phase1" / "resultats_pilote.json", encoding="utf-8"))
REGLES = lire_yaml("config", "qualite", "regles.yaml")
SCORE_CFG = lire_yaml("config", "qualite", "score.yaml")
GLOSSAIRE = lire_yaml("config", "catalogue", "glossaire.yaml")["termes"]
ROLES = lire_yaml("config", "catalogue", "roles.yaml")
CLASSIF = lire_yaml("config", "catalogue", "classification.yaml")
CRIT = lire_yaml("config", "phase1", "criteres_go.yaml")
REGLES1 = lire_yaml("config", "phase1", "regles_qualite_cartes.yaml")
VAR = lire_yaml("config", "phase1", "variables.yaml")["variables"]
with open(RACINE / "data" / "raw" / "manifeste_defauts.csv", encoding="utf-8") as f:
    DEFAUTS = Counter(l["code_defaut"] for l in csv.DictReader(f))

AV, AP, IMP = S["avant"], S["apres"], S["impact"]
SEUIL = SCORE_CFG["decision"]["go"]["score_global_min"]
NOMS_TERMES = {t["nom"]: t.get("nom_affiche", t["nom"]) for t in GLOSSAIRE}
# taille du catalogue, lue dans le dictionnaire exporté d'OpenMetadata (« 44 tables et vues, 462 colonnes. »)
import re as _re
N_TABLES, N_COLONNES = map(int, _re.search(r"(\d+) tables et vues, (\d+) colonnes",
                                           (RACINE / "docs" / "dictionnaire_donnees.md").read_text(encoding="utf-8")).groups())
PM, PR = R["pilote"]["modele"], R["pilote"]["regles"]
LOG = R["pilote"]["autres_candidats"]["logistique"]
V, E, BC, PORTE, RC = R["comparaison_validation"], R["echelle_banque"], R["business_case"], R["porte_qualite"], R["regle_de_choix"]


def pc(x, d=1):
    return f"{nombre(x, d)}&nbsp;%"


def n(x):
    return nombre(x)


def mad(x, d=2):
    return f"{nombre(x, d)}&nbsp;MAD"


def mmad(x):
    return f"{nombre(int(x / 1e5 + 0.5) / 10, 1)}&nbsp;M&nbsp;MAD"   # arrondi au plus proche : 25,25 donne 25,3


def moins(texte):
    return texte.replace("-", "−")


# ---------------------------------------------------------------- schéma de la chaîne (SVG)

# Schéma de la chaîne : x, y, titre, ligne 1, ligne 2, ajouté en phase 1 ?
BOITES = [  # x, y, titre, ligne 1, ligne 2, phase 1 ?
    (10, 20, "Génération", "generer.py, generer_cartes.py", "graines fixes", False),
    (190, 20, "Zone de dépôt", "PostgreSQL, schéma depot", "copie exacte, en texte", False),
    (370, 20, "Remédiation", "sql/03 et sql/11", "corrige, écarte, dédoublonne", False),
    (550, 0, "Données corrigées", "operations, referentiel", "fraude (étiquettes)", False),
    (550, 62, "Quarantaine", "qualite", "motif de chaque ligne", False),
    (10, 140, "Catalogue", "OpenMetadata 2.1.2", "ingestion, lineage, profil", False),
    (190, 140, "Gouvernance as code", "config/*.yaml", "descriptions, glossaire, tags", False),
    (370, 140, "Vue prestataire", "sql/04_prestataire.sql", "pseudonymisée (HMAC)", False),
    (550, 140, "Contrôles qualité", "Great Expectations 1.25", "phase 0 et porte phase 1", False),
    (370, 240, "Vue d'entraînement", "ia.v_entrainement_cartes", "pseudonymisée, sans identité", True),
    (550, 240, "Modèle de scoring", "scikit-learn", "pilote en parallèle des règles", True),
    (190, 240, "Registre IA", "OpenMetadata (ML Model)", "variables, lineage, tags", True),
    (10, 240, "Restitution", "rapport PDF, HTML, pptx", "score et décisions", False),
]
FLECHES = [(160, 48, 190, 48), (340, 48, 370, 48), (520, 40, 550, 28), (520, 56, 550, 90), (85, 76, 85, 140),
      (265, 168, 160, 168), (445, 76, 445, 140), (625, 118, 625, 140), (625, 76, 600, 240), (520, 268, 550, 268),
      (550, 280, 340, 280), (190, 268, 160, 268), (625, 196, 160, 252)]


def schema_chaine():
    b, fl = BOITES, FLECHES
    s = ['<svg viewBox="0 0 720 300" role="img" aria-label="Chaîne de traitement du projet">',
         '<defs><marker id="fl" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
         '<path d="M0,0 L10,5 L0,10 z" fill="#555"/></marker></defs>']
    for x1, y1, x2, y2 in fl:
        s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="fl" marker-end="url(#fl)"/>')
    for x, y, t, l1, l2, p1 in b:
        s.append(f'<rect x="{x}" y="{y}" width="150" height="56" rx="2" class="boite{" p1" if p1 else ""}"/>'
                 f'<text x="{x + 9}" y="{y + 19}" class="t1">{escape(t)}</text>'
                 f'<text x="{x + 9}" y="{y + 34}" class="t2">{escape(l1)}</text>'
                 f'<text x="{x + 9}" y="{y + 48}" class="t2">{escape(l2)}</text>')
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- pages liminaires

def couverture():
    return f"""
<section class="couverture">
  <div class="ecole">ÉCOLE CENTRALE CASABLANCA</div>
  <div class="option">Option S2D, sciences des données · Stratégie et gouvernance de la data et de l'IA</div>
  <div class="type">Rapport de projet</div>
  <h1>Gouvernance des données et de l'IA pour la détection de la fraude aux paiements</h1>
  <div class="sous-titre">Des prérequis data au déploiement sur tous les canaux : catalogue OpenMetadata, contrôles
  Great Expectations, classification et pseudonymisation, score qualité, modèles gouvernés, levée des silos et décisions
  du comité IA</div>
  <div class="trait"></div>
  <div class="bas">
    <div><b>Auteur</b>{AUTEUR}</div>
    <div><b>Date</b>21 décembre 2026</div>
    <div><b>Dépôt</b>{DEPOT_GITHUB}</div>
    <div><b>Outils</b>OpenMetadata 2.1.2 · Great Expectations 1.25.0 · scikit-learn 1.6.1 · PostgreSQL 16 · Docker</div>
    <div><b>Données</b>fictives, générées par les scripts du dépôt (graines fixes)</div>
  </div>
</section>"""


def resume(D):
    p0 = [
        ["Score qualité pondéré (8 règles socle)", f"≥ {SEUIL:.0f}&nbsp;%", pct(AV["score_global"]), pct(AP["score_global"])],
        ["Complétude des 20 champs clés", "≥ 98&nbsp;%", pct(AV["completude_champs_cles"]), pct(AP["completude_champs_cles"])],
        ["Lignes en doublon technique", "0", n(AV["doublons_techniques"]), n(AP["doublons_techniques"])],
        ["Historique de fraudes étiquetées", "24 mois", f"{AV['mois_historique_fraude']} mois", f"{AP['mois_historique_fraude']} mois"],
        ["<b>Décision</b>", "", "<b>GO sous conditions</b>", "<b>GO</b>"],
    ]
    p1 = [
        ["Part de la fraude bloquée (montant)", "≥ 50&nbsp;%", pc(PR["part_fraude_bloquee_montant"]), f"<b>{pc(PM['part_fraude_bloquee_montant'])}</b>"],
        ["Alertes en 6 mois", "en baisse", n(PR["alertes"]), f"<b>{n(PM['alertes'])}</b>"],
        ["Précision des alertes", "", pc(PR["precision_alertes"]), pc(PM["precision_alertes"])],
        ["Cartes bloquées à tort", "", n(PR["cartes_bloquees_a_tort"]), n(PM["cartes_bloquees_a_tort"])],
        ["<b>Décision du comité IA</b>", "", "", f"<b>{R['decision']['decision'].capitalize()}</b>"],
    ]
    return f"""
<section>
{D.non_numerote("Résumé", "resume")}
<p>Une banque de détail marocaine veut remplacer son moteur de règles antifraude par un modèle d'apprentissage. Le cours
chiffre l'enjeu à 150&nbsp;M&nbsp;MAD de pertes par an, avec un moteur qui ne bloque que 40&nbsp;% de la fraude, et découpe le
projet en trois phases, chacune fermée par un go/no go mesuré (p. 31). Je les ai réalisées toutes les trois, sur des
données fictives générées par les scripts du dépôt.</p>
<p><b>Phase 0, prérequis data.</b> C'est l'énoncé du mini-projet : installer OpenMetadata, documenter, classer, contrôler et
restituer. Sur les données telles qu'elles arrivent, le score qualité est de {pct(AV['score_global'])}, juste sous le seuil de
{SEUIL:.0f}&nbsp;%, et 200 lignes sont en doublon. Après correction et mise en quarantaine, les quatre critères de passage sont
remplis : la décision est GO.</p>
{D.tableau(["Critère de passage en phase 1 (p. 31 et 33)", "Seuil", "Données reçues", "Après correction"], p0,
           "Phase 0 : critères de passage.", [46, 14, 20, 20], gauche=2)}
<p><b>Phase 1, pilote de scoring sur les cartes.</b> Un modèle de gradient boosting, entraîné sur 18 mois d'historique
pseudonymisé, tourne pendant 6 mois en parallèle du moteur de règles. Il bloquerait {pc(PM['part_fraude_bloquee_montant'])} de la
fraude en montant contre {pc(PR['part_fraude_bloquee_montant'])} pour les règles, avec {n(PM['alertes'])} alertes au lieu de
{n(PR['alertes'])}. Les deux critères du cours sont atteints, ainsi que les garde-fous d'équité, de dérive et de qualité. Le
comité IA rend un GO sous conditions : un fraudeur qui découpe ses achats sous 1&nbsp;000&nbsp;MAD fait retomber la détection à
{pc(R['robustesse'][1]['bloquee_montant'])}, et un réentraînement est exigé avant la production.</p>
{D.tableau(["Pilote (01/05 au 31/10/2026)", "Critère du cours", "Règles actuelles", "Modèle retenu"], p1,
           "Phase 1 : le modèle et les règles sur les mêmes opérations.", [46, 16, 19, 19], gauche=1)}
<p><b>Phase 2, déploiement aux virements instantanés et à la banque mobile.</b> Le modèle cartes passe en production en
version 1.1, après la levée des quatre conditions. Un second modèle score les virements et les paiements mobiles avant leur
exécution, en une dizaine de millisecondes, avec huit variables qui croisent les silos (journal de la banque mobile, carte du même client,
comptes mules). Sur les six derniers mois rejoués, la fraude bloquée tous canaux passe de {pc(p2.TC['part_bloquee_regles'])} à
{pc(p2.TC['part_bloquee_deploiement'])}, pour un critère du cours de 60&nbsp;%. Sans les variables croisées, le modèle des nouveaux
canaux perdrait 10,6 points et ses pertes tripleraient. Le comité IA rend un GO sous conditions : les clients de l'Oriental sont
retenus à tort {nombre(p2.R2['equite_ratio_max'], 2)} fois plus que la moyenne, sur un petit effectif.</p>
{D.tableau(["Six derniers mois, tous canaux", "Critère du cours", "Règles actuelles", "Déploiement"],
           [["Part de la fraude bloquée (montant)", "≥ 60&nbsp;%", pc(p2.TC['part_bloquee_regles']), f"<b>{pc(p2.TC['part_bloquee_deploiement'])}</b>"],
            ["Pertes sur six mois", "", mad(p2.TC['pertes_regles_mad'], 0), mad(p2.TC['pertes_deploiement_mad'], 0)],
            ["Alertes", "", n(p2.TC['alertes_regles']), n(p2.TC['alertes_deploiement'])],
            ["<b>Décision du comité IA</b>", "", "", f"<b>{p2.R2['decision']['decision'].capitalize()}</b>"]],
           "Phase 2 : cartes v1.1, virements et paiements mobiles, sur les mêmes opérations.", [46, 16, 19, 19], gauche=1)}
<p>Ramené à la banque du cours, le déploiement ferait passer les pertes de 150 à {mmad(p2.EB['pertes_annuelles_mad'])} par an
({mmad(p2.EB['prudent']['pertes_annuelles_mad'])} dans un scénario prudent), sous la cible de 120&nbsp;M&nbsp;MAD du mois 18. Ces
chiffres valident la démarche, pas la performance qu'aurait le système sur les opérations d'une vraie banque.</p>
</section>"""


def tables_des_matieres(D_final):
    return f"""
<section>
<h1 class="chap sans-num" id="sommaire"><span class="titre">Sommaire</span></h1>
{D_final.sommaire()}
</section>
<section>
<h1 class="chap sans-num" id="listes"><span class="titre">Liste des figures et des tableaux</span></h1>
<h2>Figures</h2>
{D_final.liste(D_final.figures, "Figure")}
<h2>Tableaux</h2>
{D_final.liste(D_final.tableaux, "Tableau")}
</section>"""


# ---------------------------------------------------------------- chapitres communs

def introduction(D):
    diff = [
        ["Sources et interlocuteurs difficiles à identifier", "Cartographier les sources, nommer les Data Owners", "Chaque source a un responsable"],
        ["Valeurs manquantes, formats incohérents", "Mesurer la qualité des champs critiques", "Complétude ≥ 98&nbsp;% sur les 20 champs clés"],
        ["Délai d'obtention du dictionnaire de données", "Publier le dictionnaire dans le catalogue", "Accessible en libre-service"],
        ["Documentation incomplète et pas à jour", "Publier le dictionnaire dans le catalogue", "Accessible en libre-service"],
        ["Documentation technique, sans définition métier", "Écrire le glossaire métier", "« Fraude avérée », « alerte », « faux positif » validés"],
        ["Données à anonymiser pour le prestataire", "Pseudonymiser les données du prestataire", "Règles validées, autorisation CNDP obtenue"],
        ["(sans difficulté associée)", "Étiqueter les fraudes confirmées", "24 mois d'historique étiqueté"],
    ]
    feuille = [
        ["Phase 0", "mois 1 à 3", "Prérequis data : sources, qualité, glossaire, étiquetage", "Qualité ≥ 98&nbsp;% et historique étiqueté", "Partie I"],
        ["Phase 1", "mois 4 à 9", "Pilote sur les cartes : modèle de scoring en parallèle des règles, puis en production", "50&nbsp;% de fraude bloquée, alertes en baisse", "Partie II"],
        ["Phase 2", "mois 10 à 18", "Déploiement : extension aux virements instantanés et à la banque mobile", "60&nbsp;% de fraude bloquée", "Partie III"],
    ]
    return f"""
<section>
{D.chapitre("Introduction", "ch_intro")}
{D.section("Le cas d'usage")}
<p>Le cas vient du cours. Une banque de détail de 6 millions de clients traite leurs paiements sur trois canaux : carte,
virement instantané et mobile. Son moteur de règles lève une alerte dès que le score de risque d'une opération atteint 70,
et un analyste traite chaque alerte à la main. Plus de 9 alertes sur 10 sont des faux positifs, et le moteur ne bloque
qu'environ 40&nbsp;% du montant fraudé, soit 150&nbsp;M&nbsp;MAD de pertes par an (hypothèses illustratives du cours, p. 28). La
banque veut passer à un modèle d'apprentissage.</p>
<p>Le retour d'expérience présenté en cours (p. 32) montre que ce genre de projet échoue rarement sur le modèle. Il bute sur
les données : on ne sait pas qui en est responsable, le dictionnaire met des semaines à arriver, les définitions métier
manquent et personne ne sait ce qu'on a le droit d'envoyer à un prestataire.</p>
{D.section("La feuille de route et le périmètre du projet")}
<p>Le cours propose une feuille de route en trois phases, chacune fermée par un go/no go mesuré (p. 31). L'énoncé du
mini-projet correspond à la phase 0. Je l'ai menée jusqu'à sa décision, puis j'ai joué les phases 1 et 2, en suivant pour
chacune ce que le cours prescrit avant d'y ajouter mes propres choix.</p>
{D.tableau(["Phase", "Durée", "Contenu (cours p. 31)", "Go/no go", "Ce rapport"], feuille,
           "La feuille de route du cours et sa place dans ce rapport.", [11, 13, 38, 24, 14])}
{D.section("Le fil conducteur de la phase 0")}
<p>Le cours associe chaque difficulté du retour d'expérience à un prérequis et à un critère qui dit quand il est rempli
(p. 33). Chaque livrable de la phase 0 sert à lever une ligne de ce tableau ; le chapitre {D.ref('ch_trac')} reprend chacune
avec sa preuve.</p>
{D.tableau(["Difficulté du retour d'expérience (p. 32)", "Prérequis (p. 33)", "Critère « fait »"], diff,
           "Les six difficultés et les prérequis qui les lèvent.", [38, 32, 30])}
{D.section("Le fil conducteur de la phase 1")}
<p>Pour la phase 1, le cours donne le cycle de vie d'un système d'IA en six étapes, avec une question et un livrable pour
chacune (p. 105). La partie II suit cet ordre, et chaque livrable existe dans le dossier {code("docs/phase1/")} du dépôt.</p>
{D.section("Le fil conducteur de la phase 2")}
<p>La phase 2 reprend le même cycle de vie pour les nouveaux canaux, après avoir levé les conditions laissées par la phase 1.
Elle vise les deux limites du dispositif actuel que la phase 1 n'avait pas traitées (p. 28) : la détection trop tardive et les
données en silos. Ses livrables sont dans {code("docs/phase2/")}.</p>
{D.section("Organisation du rapport")}
<p>Le chapitre 2 présente la démarche et l'architecture communes aux trois phases. La partie I (chapitres 3 à 8) traite la
phase 0, étape par étape, dans l'ordre de l'énoncé. La partie II (chapitres 9 à 14) traite la phase 1, étape par étape, dans
l'ordre du cycle de vie, et la partie III (chapitres 15 à 19) la phase 2. Le chapitre {D.ref('ch_trac')} rassemble la traçabilité entre le cours et le dépôt, et le dernier
chapitre les limites et la suite. Le projet est individuel : j'occupe tous les rôles de gouvernance, et les équipes du
cours servent à rattacher chaque table et le modèle à une fonction.</p>
</section>"""


def demarche(D):
    outils = [
        ["OpenMetadata 2.1.2", "Catalogue, glossaire, classification, lineage, profilage, résultats de qualité, registre du modèle", "Docker Compose officiel"],
        ["PostgreSQL 16", "Base <code>banque_fraude</code> : zones de dépôt, données corrigées, quarantaine, vues pseudonymisées, journal du pilote", "Conteneur <code>fraude-db</code>"],
        ["Great Expectations 1.25.0", "Règles de qualité, exécution, Data Docs, publication dans OpenMetadata", "Notebooks Jupyter"],
        ["scikit-learn 1.6.1", "Régression logistique et gradient boosting du pilote", "Environnement virtuel"],
        ["Python 3.12", "Génération des données, scripts de catalogue, score, contrôles d'IA, rapports", "Versions figées"],
        ["Playwright", "Captures automatiques du catalogue", "Chromium sans interface"],
        ["XeLaTeX", "Mise en page de ce rapport (sommaire, renvois, listes des figures et des tableaux)", "MiKTeX ou TeX Live"],
    ]
    schemas = [
        ["depot", "Copie exacte des fichiers reçus, toutes les colonnes en texte", "phases 0 et 1"],
        ["referentiel", "Clients, comptes et porteurs de carte, valeur de référence par client", "phases 0 et 1"],
        ["operations", "Transactions et opérations cartes corrigées, vues de contrôle", "phases 0 et 1"],
        ["fraude", "Alertes, fraudes avérées, étiquettes du pilote", "phases 0 et 1"],
        ["qualite", "Quarantaines motivées et historique des contrôles", "phases 0 et 1"],
        ["prestataire", "Vue pseudonymisée, seule source visible par le prestataire", "phase 0"],
        ["ia", "Vue d'entraînement pseudonymisée, attributs d'équité, journal du pilote", "phase 1"],
        ["securite", "Clé de pseudonymisation, volontairement absente du catalogue", "hors catalogue"],
    ]
    return f"""
<section>
{D.chapitre("Démarche et architecture", "ch_demarche")}
{D.section("Trois choix de conception")}
<p><b>Des défauts connus d'avance.</b> Les deux générateurs injectent des défauts de qualité et les listent un par un dans un
manifeste : 2&nbsp;240 défauts de 16 types en phase 0, 3&nbsp;848 de 8 types en phase 1. On ne se contente donc pas de dire qu'une
règle « trouve des erreurs » : on mesure quelle part de chaque type de défaut elle détecte.</p>
<p><b>La gouvernance écrite dans des fichiers.</b> Descriptions, rôles, glossaire, tags, lineage, règles qualité et critères
de go sont décrits en YAML dans {code("config/")}, versionnés sous Git et poussés dans OpenMetadata par script. Si le
catalogue est réinstallé, la documentation revient en une commande, à l'identique.</p>
<p><b>Des zones de données séparées.</b> Les fichiers reçus ne sont jamais modifiés. La correction produit de nouvelles
tables, ce qu'on ne peut pas corriger part en quarantaine avec son motif, et le prestataire comme le modèle ne voient que
des vues pseudonymisées.</p>
{D.section("La chaîne de traitement")}
{D.figure_svg(schema_chaine(), "Chaîne de traitement du projet ; les blocs grisés sont ajoutés par la phase 1.", "fig_chaine")}
{D.section("Outils et organisation de la base")}
{D.tableau(["Outil", "Rôle dans le projet", "Installation"], outils, "Outils et versions.", [24, 54, 22])}
{D.tableau(["Schéma", "Contenu", "Utilisé en"], schemas, "Organisation de la base <code>banque_fraude</code>.", [16, 64, 20])}
</section>"""


# ---------------------------------------------------------------- partie I : phase 0

def donnees0(D):
    vises = {}
    for r in REGLES["socle"] + REGLES["complementaires"]:
        for d in r.get("defauts_vises", []):
            vises.setdefault(d, []).append(r["id"])
    socle = S["matrice_detection_socle"]
    lignes = [[d, LIBELLES_DEFAUTS[d], ", ".join(vises.get(d, [])), n(DEFAUTS[d]), f"{socle[d]}&nbsp;%"] for d in sorted(DEFAUTS)]
    lignes.append(["", "<b>Total</b>", "", f"<b>{n(sum(DEFAUTS.values()))}</b>", ""])
    h = S["historique_fraudes"]
    return f"""
<section>
{D.chapitre("Le jeu de données de la phase 0", "ch_donnees0")}
{D.section("Trois fichiers, comme à la sortie des systèmes de la banque")}
<p>Le script {code("src/generation/generer.py")} produit trois fichiers CSV et un classeur Excel qui les regroupe avec leur
dictionnaire. Le fichier des transactions compte {n(S['lignes_brutes'])} lignes : 10&nbsp;000 opérations, plus 100 lignes
chargées deux fois et 80 opérations rechargées sous un nouvel identifiant. Le système d'alerte fournit 522 alertes, et
l'équipe fraude {h['fraudes']} fraudes avérées, du {h['debut'][8:]}/{h['debut'][5:7]}/{h['debut'][:4]} au
{h['fin'][8:]}/{h['fin'][5:7]}/{h['fin'][:4]}, soit {h['mois']} mois d'historique.</p>
<p>Le jeu est marocain pour que la classification ait un sens : CIN au format national, IBAN marocains valides au contrôle
modulo 97, montants en dirhams, villes du Maroc. Le générateur a une graine fixe : chacun obtient les mêmes fichiers.</p>
{D.section("Les défauts injectés")}
<p>Chaque défaut reproduit une erreur réelle d'extraction ou de saisie : montant écrit à la française, date dans un autre
format, CIN en minuscules, IBAN à clé fausse. Le manifeste {code("data/raw/manifeste_defauts.csv")} donne pour chacun la
transaction, la colonne, la valeur injectée et la valeur attendue. La dernière colonne indique la part détectée par les
seules 8 règles socle ; avec les règles complémentaires, tous les types sont détectés à 100&nbsp;%.</p>
{D.tableau(["Code", "Défaut", "Règles qui le visent", "Lignes", "Détecté par le socle"], lignes,
           "Les 16 types de défauts du manifeste.", [9, 41, 20, 12, 18], gauche=3, classe="garder")}
</section>"""


def installer(D):
    return f"""
<section>
{D.chapitre("Étape 1 : installer", "ch_installer")}
{D.section("Plateforme")}
<p>OpenMetadata tourne avec le fichier Docker Compose officiel de la version 2.1.2 : serveur, moteur d'ingestion, base
PostgreSQL interne et Elasticsearch. La base des transactions est un conteneur PostgreSQL&nbsp;16 séparé ({code("fraude-db")}),
branché sur le même réseau Docker pour que le moteur d'ingestion puisse l'atteindre. Le premier démarrage télécharge
plusieurs gigaoctets d'images ; il a été lancé en premier, en arrière-plan, parce qu'il était sur le chemin critique.</p>
{D.section("Chargement")}
<p>Les CSV sont chargés tels quels dans le schéma {code("depot")}, toutes les colonnes en texte. C'est volontaire : une date
mal écrite ou un montant « 1 250,50 » doit arriver en base pour être mesuré, pas faire échouer le chargement. Les volumes
chargés sont identiques à ceux des fichiers ({n(S['lignes_brutes'])}, 522 et 111 lignes). Une vue
{code("depot.v_transactions_typees")} ajoute un montant et une date convertis, sans rien modifier.</p>
{D.section("Ingestion dans OpenMetadata")}
<p>Le service {code("banque_fraude_pg")} est ingéré par trois workflows ({code("config/ingestion/")}) : métadonnées, lineage et
profilage. Le lineage des vues est déduit de leur code SQL. Les traitements qui ne sont pas des vues, comme les scripts de
remédiation, sont déclarés dans {code("config/catalogue/lineage.yaml")} et envoyés par l'API : 10 liens en phase 0, 6 de plus
en phase 1.</p>
{D.figure(CAPT / "01_service_postgres_ingere.png", "Le service PostgreSQL ingéré : base <code>banque_fraude</code>, ses schémas, son propriétaire et son domaine.", 92)}
{D.figure(CAPT / "08_lineage_depot_vers_prestataire.png", "Lineage de la vue du prestataire : zone de dépôt, référentiel, transactions corrigées, vue pseudonymisée.", 92)}
{D.figure(CAPT / "10_profilage_completude.png", "Profilage de la table brute : la complétude est mesurée colonne par colonne.", 92)}
</section>"""


def documenter(D):
    roles = [[e["nom_affiche"], escape(e["description"])] for e in ROLES["equipes"]]
    gl = [[t["id"], f"<b>{escape(t.get('nom_affiche', t['nom']))}</b>", "0" if int(t["id"][3:]) <= 18 else "1",
           str(len(t.get("colonnes", []))), escape(", ".join(NOMS_TERMES.get(x, x) for x in t.get("lies", [])))] for t in GLOSSAIRE]
    return f"""
<section>
{D.chapitre("Étape 2 : documenter", "ch_documenter")}
{D.section("Descriptions des tables et des colonnes")}
<p>À la fin de la phase 0, les 13 tables et vues du catalogue et leurs 168 colonnes avaient une description, écrite dans
{code("config/catalogue/descriptions.yaml")} et poussée par {code("src/catalogue/pousser_catalogue.py")}. La phase 1 en ajoute 14,
la phase 2 encore 17, avec les mêmes règles : le catalogue compte aujourd'hui {N_TABLES} tables et vues, et {N_COLONNES} colonnes, toutes décrites. Une colonne qui
porte le même nom dans plusieurs tables reçoit la même description. Le dictionnaire de données
({code("docs/dictionnaire_donnees.md")}) est exporté du catalogue lui-même : il décrit ce qu'OpenMetadata contient vraiment.</p>
{D.figure(CAPT / "02_table_transactions_description.png", "La table <code>operations.transactions</code> : description, propriétaire, domaine et colonnes documentées.", 92)}
{D.section("Responsables")}
<p>Chaque table a un propriétaire nommé (Ilyas Ben Alla) et appartient au domaine « Monétique et fraude ». Les équipes
reprennent l'organisation du cours (p. 50 à 54) : cinq en phase 0, auxquelles la phase 1 ajoute le comité IA et l'équipe IA
(p. 104).</p>
{D.tableau(["Équipe", "Rôle"], roles, "Les équipes déclarées dans OpenMetadata.", [28, 72])}
{D.figure(CAPT / "03_data_owner_et_roles.png", "Les équipes de gouvernance dans OpenMetadata.", 92)}
{D.section("Glossaire métier")}
<p>Le glossaire « Monétique et fraude » est unique pour toute l'organisation, comme le demande le cours (p. 66). Il comptait
18 termes à la fin de la phase 0 ; la phase 1 en ajoute 8 (carte bancaire, mode de saisie, score de fraude, mode parallèle,
porte qualité, carte bloquée à tort, dérive, attribut d'équité), la phase 2 en ajoute 7 (virement instantané, compte mule,
événement de sécurité mobile, prise de contrôle de compte, détection tardive, vue 360 du client, scoring en temps réel). Chaque terme suit la structure du cours : nom, définition,
synonymes, termes liés, propriétaire et statut. Les trois termes que le plan des prérequis demande de valider, fraude avérée,
alerte et faux positif, en font partie. Les {N_COLONNES} colonnes du catalogue sont toutes rattachées à au moins un terme. Les
définitions complètes sont en annexe&nbsp;A.</p>
{D.tableau(["Id", "Terme", "Phase", "Colonnes", "Termes liés"], gl, f"Les {len(GLOSSAIRE)} termes du glossaire.", [9, 27, 8, 11, 45], classe="petit")}
{D.figure(CAPT / "04_glossaire_termes.png", "Le glossaire dans OpenMetadata, tous les termes approuvés.", 92)}
{D.figure(CAPT / "05_glossaire_terme_fraude_averee.png", "La fiche du terme « Fraude avérée », avec ses termes liés et les colonnes rattachées.", 92)}
</section>"""


def classer(D):
    tags = [[code(c), ", ".join(t)] for c, t in CLASSIF["colonnes"].items()
            if not c.endswith("_pseudo") and c not in ("tranche_age", "reseau_ip", "numero_carte", "ville_residence", "region")]
    comparaison = [
        ["nom_client, prenom_client", "PII.Sensitive", "rien"], ["cin", "PII.Sensitive", "rien"], ["iban", "PII.Sensitive", "rien"],
        ["date_naissance, telephone", "PII.Sensitive", "PII.NonSensitive"], ["email, adresse_ip", "PII.Sensitive", "PII.Sensitive"],
        ["id_client, id_appareil", "PII.NonSensitive", "rien"], ["pays_transaction", "aucun", "PII.Sensitive (faux positif)"],
        ["horodatage_transaction, date_chargement", "aucun", "PII.NonSensitive (faux positifs)"],
    ]
    pseudo = [
        ["nom_client, prenom_client, telephone, email", "Suppression", "absentes"],
        ["cin", "Pseudonyme HMAC-SHA256 avec clé secrète", "cin_pseudo"],
        ["id_client, id_appareil", "Pseudonyme HMAC-SHA256", "client_pseudo, appareil_pseudo"],
        ["date_naissance", "Généralisation en tranche de 10 ans", "tranche_age"],
        ["iban", "Code banque conservé, compte pseudonymisé", "code_banque, compte_pseudo"],
        ["adresse_ip", "Troncature au réseau /24", "reseau_ip"],
        ["montant, date, canal, commerçant, MCC, ville, pays, score, alerte", "Conservées", "mêmes noms"],
    ]
    return f"""
<section>
{D.chapitre("Étape 3 : classer et protéger", "ch_classer")}
{D.section("Trois classifications")}
<p>La classification <b>PII</b> est fournie par OpenMetadata. J'en ai ajouté deux, décrites dans
{code("config/catalogue/classification.yaml")}. <b>Loi_09_08</b> distingue les données personnelles, le CIN (dont le traitement
demande une autorisation préalable de la CNDP, article 12&nbsp;e) et les données bancaires. <b>Confidentialite</b> donne quatre
niveaux internes (public, interne, confidentiel, secret), en application de l'article 5 de la loi 05-20 ; ce sont des niveaux
proposés par la banque, pas les intitulés officiels de la DGSSI. La phase 1 ajoute une quatrième classification,
<b>Usage_IA</b>, présentée au chapitre {D.ref('ch_risque')}.</p>
{D.tableau(["Colonne", "Tags appliqués"], tags, "Les dix colonnes personnelles de la phase 0 et leurs tags.", [28, 72])}
{D.figure(CAPT / "06_tags_donnees_personnelles.png", "La colonne <code>cin</code> de <code>referentiel.clients</code> avec ses tags Secret, IdentifiantNational et Sensitive.", 92)}
{D.figure(CAPT / "07_classification_confidentialite.png", "La classification interne Confidentialite et ses quatre niveaux.", 92)}
{D.section("Ce que l'outil détecte seul")}
<p>OpenMetadata 2.1 sait proposer une classification automatique. Je l'ai lancée sur une copie non taguée de la table des
transactions, avec un seuil de confiance de 80, puis comparée au classement manuel. Sur les 10 colonnes personnelles, l'outil
en trouve 4, dont 2 au bon niveau. Il ne reconnaît ni le CIN ni l'IBAN, les deux identifiants les plus sensibles du fichier,
et il signale trois faux positifs. La classification manuelle reste la référence ; la détection automatique sert d'alerte
quand un système source ajoute une colonne, sous validation du Data Steward.</p>
{D.tableau(["Colonne", "Classement manuel", "Détection automatique"], comparaison,
           "Classement manuel et détection automatique (détail dans <code>docs/comparaison_classification.md</code>).", [40, 26, 34])}
{D.section("Règle de pseudonymisation")}
<p>Le prestataire n'a besoin ni du nom ni du CIN pour apprendre à reconnaître une fraude. Il a besoin de suivre un même
client dans le temps, de connaître sa tranche d'âge, la banque du compte et le réseau d'origine de la connexion. La règle
({code("docs/regle_pseudonymisation.md")}) traite chaque colonne avec l'une des méthodes du cours (p. 77). Elle est appliquée
dans la base par la vue {code("prestataire.v_transactions_pseudonymisees")} : le prestataire s'y connecte et ne reçoit pas de
copie, ce qui respecte l'hébergement au Maroc exigé par l'article 11 de la loi 05-20.</p>
{D.tableau(["Colonne source", "Méthode", "Colonne dans la vue"], pseudo, "La règle de pseudonymisation, colonne par colonne.", [40, 36, 24])}
<p>Les pseudonymes sont calculés par HMAC-SHA256 avec une clé secrète. Sans clé, un simple hachage serait cassable : il
suffirait de calculer le hachage de tous les CIN possibles. La clé est lue dans le fichier {code(".env")}, jamais versionné, et
rangée dans un schéma {code("securite")} que le catalogue n'expose pas. La même clé sert en phase 1 pour pseudonymiser les
numéros de carte.</p>
<p>Six tests automatiques ({code("tests/test_pseudonymisation.py")}) vérifient la règle : aucun CIN, nom, IBAN complet,
téléphone ou e-mail ne se retrouve dans la vue, chaque client garde le même pseudonyme, et le k-anonymat est mesuré sur le
couple ville et tranche d'âge. Il vaut 2 : 8 combinaisons sur 72 regroupent moins de 5 clients, une limite assumée.</p>
{D.figure(CAPT / "09_vue_prestataire_pseudonymisee.png", "La vue du prestataire dans OpenMetadata : colonnes pseudonymisées, niveau de confidentialité interne.", 92)}
</section>"""


def controler(D):
    socle = [[f"<b>{r['id']}</b>", LIBELLES_REGLES[r["id"]], r["dimension"], r["criticite"],
              code(r.get("colonne") or " + ".join(r.get("colonnes", []))), escape(r["justification"])] for r in REGLES["socle"]]
    cres = {r["id"]: r for r in S["regles_complementaires"]}
    compl = [[f"<b>{r['id']}</b>", r["dimension"], code(r.get("colonne", "iban")), escape(r["justification"]),
              n(cres[r["id"]]["lignes_non_conformes"])] for r in REGLES["complementaires"]]
    av = {r["id"]: r for r in AV["regles"]}
    ap = {r["id"]: r for r in AP["regles"]}
    res = [[f"<b>{i}</b>", LIBELLES_REGLES[i], n(av[i]["lignes_non_conformes"]), pct(av[i]["taux_conformite"]),
            n(ap[i]["lignes_non_conformes"]), pct(ap[i]["taux_conformite"])] for i in sorted(av)]
    sm, tm = S["matrice_detection_socle"], S["matrice_detection_avec_complementaires"]
    matrice = [[d, LIBELLES_DEFAUTS[d], f"{sm[d]}&nbsp;%", f"{tm[d]}&nbsp;%"] for d in sorted(sm)]
    motifs = [["Montant absent", "120"], ["Doublon technique (copie retirée)", "100"], ["Montant négatif ou nul", "90"],
              ["Doublon métier (copie retirée)", "80"], ["Date absente", "67"], ["Date hors période", "29"],
              ["Canal impossible à rattacher", "29"], ["Devise incertaine", "25"], ["<b>Total</b>", "<b>540</b>"]]
    exact = [["D05 montant écrit à la française", "146 sur 146"], ["D06 date au mauvais format", "296 sur 587 à la seconde près, les autres au jour près"],
             ["D09 à D12, D15, D16 (CIN, IBAN, nom, e-mail)", "100&nbsp;% des lignes non écartées"], ["D13 canal hors référentiel", "152 sur 165"]]
    return f"""
<section>
{D.chapitre("Étape 4 : contrôler la qualité", "ch_controler")}
{D.section("Les 8 règles socle")}
<p>L'énoncé demande au moins 8 expectations couvrant la complétude, le format, les doublons et les montants positifs. Chaque
règle est décrite dans {code("config/qualite/regles.yaml")} avec sa dimension (vocabulaire du cours), sa criticité, qui fixe son
poids dans le score, et une justification métier. Le notebook lit ce fichier : modifier une règle ne demande pas de toucher au
code.</p>
{D.tableau(["Id", "Règle", "Dimension", "Criticité", "Colonne", "Pourquoi"], socle, "Les 8 règles socle.", [6, 17, 12, 10, 17, 38], classe="petit")}
<p>La règle R7 mérite une explication. R6 vérifie que l'identifiant est unique, mais une opération rechargée sous un nouvel
identifiant lui échappe. R7 compare donc le quadruplet IBAN, date, montant et commerçant : deux lignes identiques sur ces
quatre champs décrivent la même opération.</p>
{D.section("Les 9 règles complémentaires")}
<p>Le manifeste montre que le socle laisse passer huit types de défauts : CIN vide, IBAN à clé fausse, canal ou devise hors
référentiel, date hors période, e-mail invalide, nom mal saisi, montant écrit à la française. Neuf règles complémentaires les
couvrent. Elles sont mesurées mais n'entrent pas dans le score présenté au COMEX, qui reste celui des 8 règles demandées.</p>
{D.tableau(["Id", "Dimension", "Colonne", "Pourquoi", "Lignes en défaut"], compl, "Les règles complémentaires et leur résultat sur les données reçues.", [6, 13, 15, 52, 14], gauche=4, classe="petit")}
{D.section("Exécution")}
<p>Le notebook {code("notebooks/controle_qualite_gx.ipynb")} crée trois suites de règles et les exécute par des checkpoints Great
Expectations : le socle sur les données reçues, les règles complémentaires sur les données reçues, puis le socle sur les
données corrigées. Chaque checkpoint met à jour les Data Docs et publie le résultat dans OpenMetadata. Les résultats sont
aussi gardés dans la table {code("qualite.resultats_controles")}, pour suivre le score d'un chargement à l'autre.</p>
{D.tableau(["Id", "Règle", "Défauts à la réception", "Conformité", "Défauts après correction", "Conformité"], res,
           "Résultat des 8 règles socle avant et après correction.", [6, 32, 16, 14, 18, 14], gauche=2)}
{D.section("Ce que chaque règle détecte vraiment")}
<p>Grâce au manifeste, on mesure pour chaque type de défaut la part des lignes concernées que les règles signalent. Le socle
seul détecte entièrement 8 types sur 16. Avec les règles complémentaires, les 16 types sont détectés à 100&nbsp;%.</p>
{D.tableau(["Code", "Défaut", "Socle seul", "Socle et complémentaires"], matrice, "Taux de détection par type de défaut.", [10, 50, 18, 22], gauche=2, classe="petit")}
{D.section("Correction et quarantaine")}
<p>Le script {code("sql/03_remediation.sql")} reconstruit les tables corrigées à partir de la zone de dépôt, à chaque
exécution. Il normalise les formats de date et de montant, reprend le CIN, l'IBAN, le nom et l'e-mail de chaque client dans un
référentiel (la valeur valide la plus fréquente sur toutes ses opérations), supprime les doublons et écarte ce qui ne peut pas
être corrigé sans revenir au système source. Chaque ligne écartée garde son motif.</p>
{D.tableau(["Motif", "Lignes"], motifs, "Lignes écartées par motif : 360 en quarantaine et 180 copies de doublons supprimées.", [80, 20], gauche=1)}
<p>Le manifeste permet aussi de vérifier les corrections elles-mêmes, en comparant la valeur corrigée à la valeur attendue.
Pour 291 dates, l'heure ou les secondes avaient disparu dans le fichier source : on les rétablit au jour près seulement.</p>
{D.tableau(["Défaut", "Valeurs corrigées exactes"], exact, "Exactitude des corrections comparées au manifeste.", [50, 50])}
{D.section("Seconde mesure")}
<p>Les 8 règles sont rejouées sur la vue {code("operations.v_transactions_controle")}, qui présente les transactions corrigées
sous la même forme que les données reçues. Les 8 passent à 100&nbsp;% sur les {n(S['lignes_corrigees'])} lignes conservées.</p>
{D.figure(CAPT / "11_data_quality_resultats_gx.png", "Résultats publiés dans OpenMetadata sur les données reçues : 8 cas de test, 8 échecs.", 92)}
{D.figure(CAPT / "12_data_quality_apres_correction.png", "Les mêmes règles sur les données corrigées : 8 cas de test, 8 succès.", 92)}
</section>"""


def restituer(D):
    poids = SCORE_CFG["poids"]
    somme = sum(poids[r["criticite"]] for r in AV["regles"])
    av = {r["id"]: r for r in AV["regles"]}
    dims = [[d, pct(AV["scores_par_dimension"][d]), pct(AP["scores_par_dimension"][d])] for d in AV["scores_par_dimension"]]
    impacts = [
        ["Fraudes avérées sur une ligne défectueuse", f"{IMP['fraudes_sur_ligne_defectueuse']:.0f}&nbsp;/&nbsp;{IMP['fraudes_total']:.0f}", mad(IMP["pertes_fraudes_sur_ligne_defectueuse_mad"])],
        ["Doublons supprimés (montant compté deux fois)", n(IMP["doublons"]), mad(IMP["montant_doublons_mad"])],
        ["Lignes inexploitables en quarantaine", n(IMP["lignes_inexploitables"]), ""],
        ["dont fraudes avérées", f"{IMP['fraudes_en_quarantaine']:.0f}", mad(IMP["pertes_fraudes_en_quarantaine_mad"])],
    ]
    return f"""
<section>
{D.chapitre("Étape 5 : restituer et décider", "ch_restituer")}
{D.section("Le score qualité")}
<p>Le score global est la moyenne des taux de conformité des 8 règles socle, pondérée par leur criticité : une règle critique
pèse {poids['critique']}, une règle majeure {poids['majeure']}. Avec six règles critiques et deux majeures, la somme des poids vaut
{somme}. Sur les données reçues, le score est de {pct(AV['score_global'])}. La règle qui coûte le plus est R3 (format de date,
{pct(av['R3']['taux_conformite'])}), suivie de R7 (doublons, {pct(av['R7']['taux_conformite'])}). Le calcul est fait par
{code("src/qualite/score.py")}, couvert par quatre tests unitaires.</p>
{D.tableau(["Dimension", "Données reçues", "Après correction"], dims, "Score par dimension de qualité.", [50, 25, 25], gauche=1)}
{D.section("La décision de passage en phase 1")}
<p>Les seuils viennent du cours et sont écrits dans {code("config/qualite/score.yaml")}. GO si le score atteint
{SEUIL:.0f}&nbsp;%, si la complétude des 20 champs clés atteint 98&nbsp;%, s'il n'y a aucun doublon technique et si l'historique de
fraudes couvre au moins 24 mois. GO sous conditions si le score est entre 95 et {SEUIL:.0f}&nbsp;%, avec un plan de correction daté.
NO GO en dessous.</p>
<p>Sur les données reçues, la décision est donc GO sous conditions ({pct(AV['score_global'])} et 200 lignes en doublon). Les
200 lignes et les 180 doublons supprimés ne se contredisent pas : 100 opérations ont été chargées deux fois sous le même
identifiant, et R6 signale les deux copies ; 80 autres ont été rechargées sous un nouvel identifiant, repérées par R7. Après
correction, tous les critères sont remplis et la décision est GO : la partie II peut commencer.</p>
{D.section("Ce que coûtent les défauts")}
<p>Un score ne suffit pas à un comité exécutif : il faut dire ce que les défauts coûtent. Le notebook rapproche les fraudes
avérées des lignes défectueuses et calcule les montants en jeu.</p>
{D.tableau(["Indicateur", "Nombre", "Montant"], impacts, "Impact des défauts en dirhams.", [52, 18, 30], gauche=1)}
<p>Le premier chiffre compte le plus pour la suite : un quart des fraudes avérées tombent sur une ligne défectueuse. Un modèle
entraîné sur les données brutes apprendrait mal précisément les cas qu'il doit reconnaître. C'est la raison d'être de la porte
qualité de la phase 1.</p>
{D.section("Ce qui est restitué, et où")}
<p>Les résultats des contrôles sont publiés dans OpenMetadata sous forme de 16 cas de test (8 règles sur deux périmètres),
nommés d'après leur règle par {code("src/qualite/nommer_cas_de_test.py")}. Tous les chiffres sont écrits par le notebook dans
{code("livrables/score_qualite.json")} ; le rapport HTML destiné au COMEX, la présentation et ce rapport sont produits à partir
de ce fichier, ce qui garantit les mêmes valeurs partout.</p>
</section>"""


# ---------------------------------------------------------------- partie II : phase 1

def cadrer(D):
    par_annee, val = {}, {}
    for t in R["usure_regles_par_trimestre"]:
        q, a = t["trimestre"].split()
        par_annee.setdefault(a, {})[q] = pc(t["bloquee_regles_montant"]) + (" (oct.)" if t["trimestre"] == "T4 2026" else "")
        val.setdefault(a, []).append(t["bloquee_regles_montant"])
    trimestres = [[a] + [v.get(q, "") for q in ("T1", "T2", "T3", "T4")] for a, v in par_annee.items()]
    bornes = ", ".join(f"de {min(v):.0f} à {max(v):.0f}&nbsp;% en {a}" for a, v in val.items())
    fiche = [
        ["Problème", "150 M MAD de pertes par an ; 40&nbsp;% de la fraude bloquée ; 250&nbsp;000 alertes traitées à la main"],
        ["Objectif de la phase 1", "Faire mieux que les règles sur les cartes, avec moins d'alertes"],
        ["Périmètre", "Cartes des particuliers (magasin, retrait, paiement en ligne), hors entreprises"],
        ["Durée", "Pilote de 6 mois, du 01/05/2026 au 31/10/2026, en parallèle des règles"],
        ["Sponsor, Data Owner", "Directeur des risques ; Directeur de la monétique, aussi propriétaire du modèle (p. 104)"],
        ["Données", "Opérations cartes, référentiel des porteurs, appareils et réseaux, 24 mois de fraudes confirmées"],
        ["KPI de succès", "Part de la fraude bloquée, volume d'alertes, cartes bloquées à tort"],
    ]
    lbc = [
        ["Fraude évitée", "150 M − 250 M × (1 − part bloquée)", mmad(BC["central"]["fraude_evitee_mad"]), mmad(BC["prudent"]["fraude_evitee_mad"]), "30,0&nbsp;M&nbsp;MAD"],
        ["Alertes en moins", f"(250 000 − {n(E['alertes_par_an'])}) × 120 MAD", mmad(BC["central"]["alertes_en_moins_mad"]), mmad(BC["prudent"]["alertes_en_moins_mad"]), "9,0&nbsp;M&nbsp;MAD"],
        ["Coût du projet", "hypothèse du cours", "−18,0&nbsp;M&nbsp;MAD", "−18,0&nbsp;M&nbsp;MAD", "−18,0&nbsp;M&nbsp;MAD"],
        ["<b>Gain net année 1, avant run</b>", "", f"<b>{mmad(BC['central']['gain_net_annee1_avant_run_mad'])}</b>",
         f"<b>{mmad(BC['prudent']['gain_net_annee1_avant_run_mad'])}</b>", "<b>21,0&nbsp;M&nbsp;MAD</b>"],
    ]
    return f"""
<section>
{D.chapitre("Cadrer le pilote", "ch_cadrer")}
<p>Première étape du cycle de vie (p. 105) : le besoin justifie-t-il une IA ? Le livrable attendu est une fiche cas d'usage ;
le cours y ajoute un business case (p. 30). Les deux sont dans {code("docs/phase1/")}.</p>
{D.section("La fiche cas d'usage")}
{D.tableau(["Rubrique (p. 29)", "Contenu"], fiche, "Fiche cas d'usage de la phase 1.", [26, 74])}
{D.section("Le besoin justifie-t-il une IA ?")}
<p>Le cours dit des règles actuelles qu'elles sont figées et que « les fraudeurs les contournent en quelques semaines »
(p. 28). Notre historique le montre : d'un trimestre à l'autre, la part de fraude bloquée par les règles varie, mais elle
recule nettement, {bornes}.</p>
{D.tableau(["Année", "T1", "T2", "T3", "T4"], trimestres, "Part de la fraude (en montant) bloquée par les règles, par trimestre ; le pilote commence au T2 2026.", [20, 20, 20, 20, 20], gauche=1)}
<p>Un modèle apporte ce qu'une règle commune ne peut pas faire : comparer chaque opération aux habitudes de sa carte. Et la
phase 0 a levé le dernier frein cité par le cours, « les fraudes confirmées ne sont pas étiquetées : impossible d'entraîner un
modèle ».</p>
{D.section("Le business case")}
<p>Gabarit du cours en six points (p. 30). Pour passer du pilote à la banque, je pars du point de départ du cours : 40&nbsp;%
bloqués et 150&nbsp;M&nbsp;MAD de pertes, donc 250&nbsp;M&nbsp;MAD de fraude tentée par an. J'y applique la part bloquée mesurée
(scénario central) ou celle du plus mauvais mois du pilote, {pc(E['part_bloquee_prudente'])} (scénario prudent).</p>
{D.tableau(["Ligne", "Calcul", "Central", "Prudent", "Exemple du cours"], lbc, "Business case à l'échelle de la banque du cours.", [22, 30, 16, 16, 16], gauche=2)}
<p>Nos gains dépassent l'exemple du cours. Je retiens le scénario prudent pour le COMEX : les fraudes simulées sont plus
régulières que les vraies, et un test d'attaque (chapitre {D.ref('ch_valider')}) montre que la détection peut chuter.</p>
</section>"""


def risque(D):
    cl = [
        ["Pratique interdite (art. 5)", "Non", "p. 106 et 111"],
        ["Haut risque (annexe III)", "Non : l'annexe III exclut la détection de fraude financière", "p. 111"],
        ["Transparence (chatbot, contenu généré)", "Non : aucune interaction directe avec le client", "p. 106"],
        ["Loi 09-08", "Oui : profilage des clients, autorisation CNDP à demander", "p. 30 et 109"],
        ["Loi 05-20", "Oui : classification des actifs, hébergement au Maroc", "p. 76 et 109"],
    ]
    exig = [["Gestion des risques (art. 9)", "analyse d'impact, garde-fous chiffrés"],
            ["Qualité et gouvernance des données (art. 10)", "porte qualité, catalogue OpenMetadata"],
            ["Documentation technique (art. 11)", "fiche modèle, entité ML Model"],
            ["Journalisation (art. 12)", f"table {code('ia.scores_pilote')}"],
            ["Transparence et notice (art. 13)", "raisons de chaque alerte, notice de l'analyste"],
            ["Contrôle humain (art. 14)", "l'analyste valide ou annule chaque blocage"],
            ["Exactitude, robustesse, cybersécurité (art. 15)", "tests d'attaque T1 à T4, rôles PostgreSQL séparés"]]
    return f"""
<section>
{D.chapitre("Évaluer le risque", "ch_risque")}
<p>Deuxième étape (p. 105) : quel niveau AI Act, quel impact sur les personnes ? « La finalité du système fixe le niveau, pas sa
technique » (p. 111). L'analyse complète est dans {code("docs/phase1/analyse_impact.md")}.</p>
{D.section("Classification du système")}
{D.tableau(["Question", "Réponse", "Cours"], cl, "Classification du modèle de scoring.", [32, 52, 16])}
<p>Le modèle classe des opérations carte pour détecter la fraude : il est hors haut risque au sens de l'AI Act. La loi 09-08
s'applique pourtant, parce que c'est un profilage des clients.</p>
{D.section("Le piège du crédit")}
<p>Le cours prévient que détection de fraude et scoring de crédit « utilisent souvent les mêmes données et les mêmes
algorithmes ». Réutiliser ce score pour accorder un crédit ferait basculer le système en haut risque. J'ai donc posé trois
verrous : la finalité est écrite dans la vue d'entraînement, toutes les tables du schéma {code("ia")} et le modèle portent le
tag {code("Usage_IA.FinaliteFraudeUniquement")} dans OpenMetadata, et le rôle {code("equipe_ia")} ne lit que deux vues
pseudonymisées. La classification Usage_IA porte aussi les tags {code("VariableModele")} (colonne lue par le modèle) et
{code("AttributEquite")} (colonne réservée à la mesure de l'équité).</p>
{D.section("Les exigences du haut risque, appliquées quand même")}
<p>Le cours conseille de « concevoir dès aujourd'hui selon les exigences de l'AI Act » (p. 109). J'ai repris les sept exigences
du haut risque (p. 107) comme une liste de contrôle volontaire.</p>
{D.tableau(["Exigence", "Où elle est traitée"], exig, "Auto-évaluation sur les exigences du haut risque.", [45, 55])}
</section>"""


def preparer(D):
    p = R["periodes"]
    per = [["Chauffe", "nov. 2023 à avr. 2024", "environ 45&nbsp;900", "0", "connaître les habitudes"],
           ["Entraînement", "mai 2024 à oct. 2025", n(p["entrainement"]["operations"]), n(p["entrainement"]["fraudes"]), "apprendre"],
           ["Validation", "nov. 2025 à avr. 2026", n(p["validation"]["operations"]), n(p["validation"]["fraudes"]), "choisir modèle et seuil"],
           ["Pilote", "mai à oct. 2026", n(p["pilote"]["operations"]), n(p["pilote"]["fraudes"]), "mesurer, en parallèle"]]
    regles = REGLES1["operations"] + REGLES1["etiquettes"]
    br = {x["id"]: x["taux_conformite"] for x in PORTE["brut"]["regles"]}
    co = {x["id"]: x["taux_conformite"] for x in PORTE["corrige"]["regles"]}
    lq = [[x["id"], x["dimension"], x["criticite"], code(x["colonne"]), pc(br[x["id"]], 2), pc(co[x["id"]], 2)] for x in regles]
    fam = {}
    for k, v in VAR.items():
        fam.setdefault(v["famille"], []).append(v["libelle"])
    lv = [[f, "<br>".join(escape(x) for x in libs)] for f, libs in fam.items()]
    ages = [[a["tranche_age"], n(a["operations"]), n(a["fraudes"]), pc(a["taux_pct"], 2)] for a in R["representativite_age_entrainement"]]
    return f"""
<section>
{D.chapitre("Préparer les données", "ch_preparer")}
<p>Troisième étape (p. 105) : les données sont-elles légales, représentatives et de qualité ? Le cours rattache cette étape à
la gouvernance des données : « Un modèle n'est jamais plus fiable que les données qui l'ont entraîné. » La fiche des données
est dans {code("docs/phase1/fiche_donnees.md")}.</p>
{D.section("L'historique des cartes")}
<p>Le générateur {code("src/phase1/generer_cartes.py")} produit l'historique de 3&nbsp;000 cartes. Chaque client a ses habitudes,
une partie des opérations honnêtes ressemble à de la fraude (voyage, gros achat, nouveau téléphone, travail de nuit), et les
fraudeurs s'adaptent aux règles avec le temps : moins d'étranger, montants sous les seuils, achats fractionnés et espacés.
Environ 8&nbsp;% des fraudes ne sont jamais déclarées et restent comptées comme légitimes.</p>
{D.tableau(["Période", "Dates", "Opérations", "Fraudes", "Usage"], per, "Découpage dans le temps, jamais aléatoire.", [16, 24, 16, 12, 32], gauche=2)}
<p>Une fraude est confirmée de 1 à 40 jours après l'opération. À la fin de l'entraînement, seules
{n(R['fraudes_connues_a_l_entrainement'])} des {n(p['entrainement']['fraudes'])} fraudes de la période étaient connues : le modèle a
appris sans les autres, comme il l'aurait fait en vrai.</p>
{D.section("La porte qualité")}
<p>Avant tout entraînement, l'historique passe par dix contrôles Great Expectations, publiés dans OpenMetadata, avec le score
pondéré et le seuil de 98&nbsp;% de la phase 0 (chapitre {D.ref('ch_restituer')}). Pas d'entraînement si la porte est fermée.</p>
{D.tableau(["Règle", "Dimension", "Criticité", "Colonne", "Avant correction", "Après"], lq,
           "Porte qualité de l'historique cartes (<code>config/phase1/regles_qualite_cartes.yaml</code>).", [9, 17, 13, 27, 18, 16], gauche=4, classe="petit")}
<p>Avant correction, le score atteint {pc(PORTE['brut']['score_global'], 2)}, mais les doublons bloquent le GO : 2&nbsp;248 lignes
partagent un identifiant, soit 1&nbsp;124 copies. Après la remédiation ({code("sql/11_remediation_cartes.sql")}), le score est de
{pc(PORTE['corrige']['score_global'], 0)} et la porte s'ouvre. Mesurée contre le manifeste, la porte détecte 100&nbsp;% de chacun
des huit défauts injectés.</p>
{D.figure(CAPT / "17_p1_porte_qualite_cartes.png", "Les contrôles de la porte qualité publiés dans OpenMetadata, sur les données corrigées.", 92)}
{D.section("Minimiser et pseudonymiser")}
<p>Le modèle ne lit qu'une vue, {code("ia.v_entrainement_cartes")} : ni nom, ni CIN, ni date de naissance ; le numéro de carte et
l'appareil remplacés par un pseudonyme HMAC avec la clé de la phase 0 ; l'adresse IP réduite à son réseau. La tranche d'âge et
la région sont dans une vue à part et ne servent qu'à mesurer l'équité.</p>
{D.figure(CAPT / "16_p1_vue_entrainement_pseudonymisee.png", "La vue d'entraînement dans le catalogue : colonnes pseudonymisées et tag VariableModele.", 92)}
{D.section("Les variables")}
<p>21 variables, calculées avec le seul passé de la carte au moment de l'opération, ce que le système monétique connaît en
temps réel. Le score du moteur de règles est exclu : le modèle doit être jugé seul.</p>
{D.tableau(["Famille", "Variables"], lv, "Les variables du modèle (<code>config/phase1/variables.yaml</code>).", [18, 82])}
{D.figure(CAPT / "14_p1_variables_du_modele.png", "Une variable du modèle dans OpenMetadata, reliée à ses trois colonnes sources.", 80)}
{D.section("Représentativité")}
{D.tableau(["Tranche d'âge", "Opérations", "Fraudes", "Taux"], ages, "Taux de fraude par tranche d'âge sur la période d'entraînement.", [31, 23, 23, 23], gauche=1)}
<p>Toutes les tranches sont représentées. Les plus jeunes ont moins de fraudes, parce qu'ils font moins d'opérations et de plus
petits montants. Le modèle ne lit pas l'âge ; l'effet de ces écarts sur les décisions est mesuré au chapitre suivant.</p>
</section>"""


def valider(D):
    cles = [("Fraude bloquée (montant)", "part_fraude_bloquee_montant", pc), ("Fraude bloquée (nombre)", "part_fraude_bloquee_nombre", pc),
            ("Alertes", "alertes", n), ("Précision des alertes", "precision_alertes", pc)]
    lv = [[lib] + [f(V[c]["validation"][k]) for c in ("regles", "logistique", "boosting")] for lib, k, f in cles]
    lv.append(["AUC ROC", "", nombre(V["logistique"]["auc_roc"], 3), nombre(V["boosting"]["auc_roc"], 3)])
    types = {"FRACTIONNEMENT_ECOMMERCE": "Fractionnement en ligne", "FRAUDE_ECOMMERCE": "Fraude en ligne",
             "CARTE_VOLEE": "Carte volée", "CONTREFACON_CARTE": "Contrefaçon (piste)"}
    lt = [[types[t["type_fraude"]], n(t["fraudes"]), n(t["bloquees_regles"]), n(t["bloquees_modele"])]
          for t in sorted(R["pilote_par_type_de_fraude"], key=lambda t: -t["fraudes"])]
    ex = [[code(e["id_operation"]), nombre(e["score_modele"], 2), mad(e["montant"]), escape(e["raisons"])] for e in R["exemples_alertes"][:3]]
    rob = [[escape(t["test"]), pc(t["bloquee_montant"]), "" if t["test"].startswith("T0") else f"−{nombre(t['perte_points_montant'], 1)} pts"]
           for t in R["robustesse"]]
    return f"""
<section>
{D.chapitre("Valider le modèle", "ch_valider")}
<p>Quatrième étape (p. 105) : le modèle est-il fiable et robuste ? Livrables : la fiche modèle et les tests d'attaque
({code("docs/phase1/fiche_modele.md")}).</p>
{D.section("Trois candidats et une règle de choix")}
<p>Trois candidats sont jugés sur la même période de validation : le moteur de règles actuel, une régression logistique et un
gradient boosting. Pour chaque modèle, le seuil d'alerte minimise le coût total, pertes plus 120&nbsp;MAD par alerte (p. 30),
sans dépasser un budget de {n(R['budget_alertes_validation'])} alertes, soit la baisse de 16&nbsp;% visée par le tableau de bord
du cours.</p>
{D.tableau(["Validation (nov. 2025 à avr. 2026)", "Règles", "Logistique", "Boosting"], lv, "Les trois candidats sur la période de validation.", [40, 20, 20, 20], gauche=1)}
<p>La règle de sobriété (p. 103, « choisir le plus petit modèle suffisant ») est fixée avant le pilote : je garde la régression
logistique si elle passe 50&nbsp;% en validation et que le boosting gagne moins de 3 points. La logistique passe
({pc(RC['logistique_validation'])}), mais le boosting gagne {nombre(RC['ecart_points'], 1)} points : il est retenu. Le pilote
confirme ce choix après coup, la logistique y tombant à {pc(LOG['part_fraude_bloquee_montant'])}. Entraîner les deux modèles prend
moins d'une minute sur un ordinateur portable, sans carte graphique, et le
modèle retenu pèse {n(R['sobriete']['taille_modele_ko'])}&nbsp;Ko.</p>
{D.section("Le pilote en parallèle des règles")}
<p>Pendant le pilote, seules les règles décident. Les chiffres du modèle disent ce qui se serait passé s'il avait décidé à leur
place, sur les mêmes opérations.</p>
{D.figure(FIG / "p1_comparaison_pilote.png", "Pilote de 6 mois : part de la fraude bloquée et nombre d'alertes, sur les mêmes opérations.", 100, "fig_pilote")}
{D.tableau(["Type de fraude", "Fraudes", "Bloquées par les règles", "Bloquées par le modèle"], lt, "Opérations frauduleuses bloquées au pilote, par type.", [40, 20, 20, 20], gauche=1)}
<p>Le modèle bloque 88 des 159 opérations de fractionnement, contre 4 pour les règles. Son point faible est la carte volée
utilisée avec son code pour des montants proches des habitudes du client : 9 opérations bloquées sur 48.</p>
{D.section("Transparence")}
{D.figure(FIG / "p1_importance_variables.png", "Importance des variables : perte de précision moyenne quand on brouille la variable, sur la validation.", 92)}
<p>Pour chaque alerte, l'analyste voit les trois variables qui ont le plus poussé le score, obtenues en remettant chaque
variable à sa valeur habituelle. Trois alertes du pilote, toutes des fraudes confirmées :</p>
{D.tableau(["Opération", "Score", "Montant", "Raisons affichées à l'analyste"], ex, "Raisons d'alerte enregistrées dans <code>ia.scores_pilote</code>.", [20, 9, 16, 55], classe="petit")}
{D.section("Équité")}
{D.figure(FIG / "p1_equite.png", "Cartes bloquées à tort par tranche d'âge et par région, règles et modèle.", 100)}
<p>Ni l'âge ni la région ne sont des variables. L'écart le plus fort est Fès-Meknès, à {nombre(R['equite_ratio_max'], 2)} fois le
taux moyen, sous le garde-fou de 1,5. En points, le modèle resserre les écarts entre groupes ; en proportion, le pire groupe
est un peu plus loin de la moyenne qu'avec les règles (1,09), parce que cette moyenne est cinq fois plus basse. Avec les
règles, de 30 à 40&nbsp;% des cartes de chaque groupe subissaient un refus injustifié en 6 mois ; avec le modèle, de 5 à 8&nbsp;%.</p>
{D.section("Robustesse")}
<p>Je modifie les fraudes du pilote comme le ferait un fraudeur qui connaît le modèle, sans changer ni le modèle ni le seuil.</p>
{D.tableau(["Test d'attaque", "Fraude bloquée", "Perte"], rob, "Tests d'attaque (<code>src/phase1/controles_ia.py</code>).", [64, 18, 18], gauche=1)}
<p>T2 et T4 restent au-dessus de 50&nbsp;%. T1 fait perdre {nombre(R['robustesse'][1]['perte_points_montant'], 1)} points, plus que
les 15 points du garde-fou. T3 est un pire cas : un fraudeur qui copie exactement les habitudes de sa victime échappe à tout
système fondé sur le comportement ; seule une authentification forte le contre.</p>
</section>"""


def deployer(D):
    d, g = R["decision"], CRIT["garde_fous"]
    tb = [["Part de la fraude bloquée", "40&nbsp;%", "50&nbsp;%", pc(PM["part_fraude_bloquee_montant"]), "oui"],
          ["Pertes de fraude par an", "150&nbsp;M&nbsp;MAD", "135&nbsp;M&nbsp;MAD", f"{mmad(E['pertes_annuelles_mad'])} (prudent {mmad(E['pertes_annuelles_prudent_mad'])})", "oui"],
          ["Alertes traitées par an", "250&nbsp;000", "210&nbsp;000", n(E["alertes_par_an"]), "oui"],
          ["Cartes bloquées à tort", "à mesurer", "−20&nbsp;%", moins(f"{nombre(E['variation_cartes_bloquees_a_tort_pct'], 1)}&nbsp;%"), "oui"]]
    pire = max(t["perte_points_montant"] for t in R["robustesse"] if t["test"][:2] in ("T1", "T2"))
    psi = max(x["psi_max"] for x in R["suivi_mensuel"])
    vals = [("Porte qualité de l'historique d'entraînement (p. 105)", f"≥ {g['porte_qualite_score_min']:.0f}&nbsp;%", pc(PORTE["corrige"]["score_global"], 0)),
            ("Équité : cartes bloquées à tort d'un groupe, rapporté à la moyenne (p. 103)", f"≤ {nombre(g['equite_ratio_faux_positifs_max'], 1)}", nombre(R["equite_ratio_max"], 2)),
            ("Robustesse : perte sur les attaques T1 et T2 (p. 103)", f"≤ {g['robustesse_perte_rappel_max_points']} points", f"{nombre(pire, 1)} points"),
            ("Dérive : PSI le plus élevé d'un mois du pilote (p. 105)", f"&lt; {nombre(g['derive_psi_arret'], 2)}", nombre(psi, 3))]
    gf = [[a, b, c, "vert" if x["ok"] else "<b>rouge</b>"] for (a, b, c), x in zip(vals, d["garde_fous"])]
    principes = [
        ["1. Contrôle humain", "chaque blocage revu par un analyste, qui peut l'annuler ; les règles restent en place"],
        ["2. Robustesse et sécurité", "tests d'attaque T1 à T4, garde-fou rouge sur T1 ; rôles PostgreSQL séparés"],
        ["3. Vie privée et données", "entraînement sur une vue pseudonymisée, sans nom, CIN ni date de naissance"],
        ["4. Transparence", "trois raisons en clair par alerte, importance des variables, notice de l'analyste"],
        ["5. Équité", "cartes bloquées à tort par âge et par région, garde-fou à 1,5 fois la moyenne"],
        ["6. Impact social et environnemental", f"plus petit modèle suffisant ; moins d'une minute d'entraînement sans carte graphique ; 4 fois moins d'alertes, travail des analystes réaffecté aux enquêtes"],
        ["7. Responsabilité", "propriétaire nommé, journal de chaque décision, journal d'incidents"],
    ]
    nist = [["Gouverner", "comité IA et équipe IA, registre des systèmes, critères écrits avant le pilote"],
            ["Cartographier", "fiche cas d'usage, classification AI Act, analyse d'impact"],
            ["Mesurer", "porte qualité, comparaison des candidats, équité, tests d'attaque"],
            ["Gérer", "conditions C1 à C4, suivi mensuel, journal d'incidents, règle de retrait"]]
    cond = [["C1", "Réentraîner avec des fraudes fractionnées, ajouter un cumul sur 7 jours", "Équipe IA", "Test T1 : perte ≤ 15 points"],
            ["C2", "Déposer la demande d'autorisation de profilage auprès de la CNDP", "DPO", "Accusé de réception"],
            ["C3", "Garder une règle de cumul simple à côté du modèle en attendant C1", "Direction de la monétique", "Règle active"],
            ["C4", "Former les analystes à la lecture des raisons d'alerte", "Équipe fraude", "Tous formés"]]
    return f"""
<section>
{D.chapitre("Déployer : la décision du comité IA", "ch_deployer")}
<p>Cinquième étape (p. 105) : qui supervise, l'utilisateur est-il informé ? Le cours confie la décision à un comité IA (p. 104) :
sponsor au COMEX, responsable IA, propriétaire du modèle, experts associés. Le compte rendu est dans
{code("docs/phase1/comite_ia.md")}.</p>
{D.section("Le tableau de bord du COMEX")}
{D.tableau(["KPI", "Aujourd'hui (cours)", "Cible fin du pilote", "Pilote, à l'échelle de la banque", "Atteint"], tb,
           "Tableau de bord du cours (p. 31) à la fin du pilote.", [24, 15, 15, 36, 10], gauche=1)}
{D.section("Les garde-fous d'une IA de confiance")}
{D.tableau(["Garde-fou (choix du projet)", "Seuil", "Mesuré", "État"], gf, "Garde-fous fixés avant le pilote.", [52, 16, 20, 12])}
{D.tableau(["Principe (p. 103)", "Preuve dans le projet"], principes, "Une preuve pour chacun des sept principes d'une IA de confiance.", [28, 72])}
{D.tableau(["Fonction du NIST AI RMF (p. 104)", "Où c'est fait"], nist, "Correspondance avec le NIST AI RMF. La norme ISO/IEC 42001 reprend les mêmes briques ; aucune certification n'est visée pour un seul modèle.", [28, 72])}
{D.section("La décision")}
<p>Décision : <b>GO sous conditions</b>. Les critères du cours sont atteints avec de la marge. Le modèle n'est pas mis en
production sans réserve, parce qu'un fraudeur qui fractionne ses achats le fait passer sous le seuil.</p>
{D.tableau(["N°", "Condition", "Responsable", "Critère « fait »"], cond, "Conditions à lever avant la production.", [7, 51, 20, 22])}
{D.section("Supervision et traçabilité")}
<p>Chaque blocage est revu par un analyste, qui peut l'annuler. Chaque décision du pilote est tracée dans
{code("ia.scores_pilote")} ({n(R['journal_pilote_lignes'])} lignes), avec le score, les deux décisions, les raisons et la version du
modèle. Le modèle est inscrit au registre des systèmes d'IA dans OpenMetadata, avec son propriétaire, ses tags et son
lineage, qui relie chaque variable aux colonnes de la vue d'entraînement.</p>
{D.figure(CAPT / "13_p1_registre_modele_ia.png", "Le modèle inscrit au registre des systèmes d'IA dans OpenMetadata.", 92)}
{D.figure(CAPT / "15_p1_lineage_modele.png", "Lineage : tables sources, vue d'entraînement pseudonymisée, modèle, journal des décisions.", 92)}
</section>"""


def suivre(D):
    lm = [[x["mois"], n(x["fraudes"]), pc(x["bloquee_modele_montant"]), pc(x["bloquee_regles_montant"]),
           n(x["alertes_modele"]), n(x["alertes_regles"]), nombre(x["psi_max"], 3)] for x in R["suivi_mensuel"]]
    inc = [["I-01", "Attaque T1 : −25,9 points", "Majeure", "Conditions C1 et C3", "Ouvert"],
           ["I-02", "PSI 0,111 en octobre sur « type de commerce jamais vu »", "Mineure", "Effet de calendrier (8,6 → 1,8&nbsp;%)", "Clos"],
           ["I-03", "Six étiquettes perdues, opération en quarantaine", "Mineure", "Correction à la source demandée", "Ouvert"],
           ["I-04", "Carte volée avec code : 9 sur 48 bloquées", "Moyenne", "Variable de distance à étudier", "Ouvert"],
           ["I-05", "Montant des fraudes éloigné de l'entraînement (PSI 0,145 à 1,92)", "Moyenne", "Pas d'arrêt ; intégré au réentraînement C1", "Ouvert"]]
    return f"""
<section>
{D.chapitre("Suivre et savoir s'arrêter", "ch_suivre")}
<p>Sixième étape (p. 105) : le modèle dérive-t-il, quand l'arrêter ? Livrables : le tableau de suivi et le journal d'incidents
({code("docs/phase1/suivi_et_incidents.md")}).</p>
{D.section("Le tableau de suivi")}
{D.figure(FIG / "p1_suivi_mensuel.png", "Fraude bloquée et dérive des variables, mois par mois du pilote.", 100)}
{D.tableau(["Mois", "Fraudes", "Bloquée, modèle", "Bloquée, règles", "Alertes modèle", "Alertes règles", "PSI max"], lm,
           "Suivi mensuel du pilote.", [13, 11, 16, 16, 15, 15, 14], gauche=1)}
<p>Le modèle reste au-dessus de 50&nbsp;% chaque mois. Les règles varient de 3 à 40&nbsp;% : elles ne bloquent que quelques grosses
fraudes, et un mois sans grosse contrefaçon les fait chuter. Le PSI compare chaque variable à sa distribution d'entraînement ;
au-dessus de 0,10 il déclenche une analyse, au-dessus de 0,25 un réentraînement ou le retour aux règles.</p>
<p>Le PSI du montant des fraudes, lui, dépasse 0,25 presque chaque mois (de 0,145 à 1,92). Il porte sur 32 à 64 fraudes par mois,
trop peu pour une mesure stable, et les fraudeurs ont vraiment changé de montants. La performance tient, donc il ne déclenche pas
d'arrêt ; il est inscrit au journal (I-05) et renforce la condition C1.</p>
{D.section("Journal d'incidents et règle de retrait")}
{D.tableau(["N°", "Constat", "Gravité", "Décision", "Statut"], inc, "Journal d'incidents du pilote.", [8, 38, 12, 30, 12])}
<p>Règle de retrait : si deux réentraînements successifs ne ramènent pas la fraude bloquée au-dessus de 50&nbsp;%, ou si la
finalité change, le comité IA retire le modèle. Le moteur de règles reste installé et peut reprendre la main sans délai.</p>
</section>"""


# ---------------------------------------------------------------- chapitres de fin

def tracabilite(D):
    p0 = [
        ["Sources et interlocuteurs difficiles à identifier", "Service ingéré, lineage, propriétaire et domaine pour chaque table", f"Chapitre {D.ref('ch_installer')}", "Oui"],
        ["Valeurs manquantes, formats incohérents", "8 + 9 règles, remédiation, quarantaine, seconde mesure", f"Chapitre {D.ref('ch_controler')}", "Oui : complétude 100&nbsp;%"],
        ["Délai d'obtention du dictionnaire", "Toutes les colonnes décrites dans le catalogue, export automatique", f"Chapitre {D.ref('ch_documenter')}", "Oui"],
        ["Documentation incomplète et pas à jour", "Documentation en YAML sous Git, réappliquée par script", f"Chapitre {D.ref('ch_documenter')}", "Oui"],
        ["Documentation sans définition métier", "Glossaire unique, rattaché à toutes les colonnes", f"Chapitre {D.ref('ch_documenter')}", "Oui"],
        ["Données à anonymiser pour le prestataire", "Tags 09-08 et 05-20, vue pseudonymisée, 6 tests", f"Chapitre {D.ref('ch_classer')}", "En partie : validations DPO, RSSI, CNDP à obtenir"],
        ["Fraudes étiquetées sur 24 mois", "Fraudes avérées rapprochées des transactions", f"Chapitre {D.ref('ch_donnees0')}", "Oui : 24 mois"],
    ]
    p1 = [
        ["p. 29", "Fiche cas d'usage, pilote cartes de 6 mois", f"Chapitre {D.ref('ch_cadrer')}"],
        ["p. 30", "Business case en six points, 120 MAD par alerte", f"Chapitre {D.ref('ch_cadrer')}"],
        ["p. 31", "Go si 50 % bloqués et alertes en baisse ; tableau de bord", f"Chapitres {D.ref('ch_valider')} et {D.ref('ch_deployer')}"],
        ["p. 28", "Règles figées contournées ; fraudes non étiquetées", f"Chapitres {D.ref('ch_cadrer')} et {D.ref('ch_preparer')}"],
        ["p. 103", "Sept principes d'une IA de confiance", f"Chapitre {D.ref('ch_deployer')}"],
        ["p. 104", "Comité IA, registre, contrôles, NIST AI RMF, ISO/IEC 42001", f"Chapitre {D.ref('ch_deployer')}"],
        ["p. 105", "Six étapes, six livrables", f"Chapitres {D.ref('ch_cadrer')} à {D.ref('ch_suivre')}"],
        ["p. 106 à 111", "AI Act, exigences du haut risque, droit marocain, piège du crédit", f"Chapitre {D.ref('ch_risque')}"],
        ["p. 66", "Un glossaire unique pour toute l'organisation", f"Chapitre {D.ref('ch_documenter')}"],
    ]
    return f"""
<section>
{D.chapitre("Matrice de traçabilité", "ch_trac")}
{D.section("Phase 0 : des difficultés du cours aux preuves")}
<p>Chaque difficulté du retour d'expérience (p. 32), ce que le projet a fait pour la lever, où le voir et le résultat obtenu par
rapport au critère « fait » de la p. 33.</p>
{D.tableau(["Difficulté", "Ce que fait le projet", "Où", "Critère atteint"], p0, "Phase 0 : traçabilité.", [28, 36, 14, 22], classe="petit")}
{D.section("Phase 1 : des exigences du cours aux preuves")}
{D.tableau(["Cours", "Exigence", "Où"], p1, "Phase 1 : traçabilité.", [14, 56, 30])}
{D.section("Phase 2 : des exigences du cours aux preuves")}
{D.tableau(["Cours", "Exigence", "Où"], [
    ["p. 31", "Production du modèle cartes après le pilote", f"Chapitre {D.ref('ch_conditions')}"],
    ["p. 29 et 31", "Extension aux virements instantanés et à la banque mobile ; go si 60&nbsp;% bloqués", f"Chapitres {D.ref('ch_cadrer2')} et {D.ref('ch_deployer2')}"],
    ["p. 28", "Détection trop tardive ; données en silos", f"Chapitres {D.ref('ch_cadrer2')}, {D.ref('ch_preparer2')} et {D.ref('ch_valider2')}"],
    ["p. 29", "Temps réel", f"Chapitre {D.ref('ch_valider2')}"],
    ["p. 31", "Tableau de bord du mois 18", f"Chapitre {D.ref('ch_deployer2')}"],
    ["p. 32 et 33", "Prérequis data pour toute nouvelle source", f"Chapitre {D.ref('ch_preparer2')}"],
    ["p. 103 à 105", "Principes, comité IA, cycle de vie", f"Chapitres {D.ref('ch_cadrer2')} à {D.ref('ch_deployer2')}"],
    ["p. 109 à 111", "Loi 09-08 (interconnexion, données bancaires), AI Act", f"Chapitre {D.ref('ch_cadrer2')}"]],
    "Phase 2 : traçabilité.", [14, 56, 30])}
<p>Les numéros de page du cours sont ceux imprimés sur les diapositives quand ils existent (p. 28 à 33, p. 103 à 111), sinon
le rang de la diapositive dans le PDF du cours (p. 66, p. 76, p. 77).</p>
</section>"""


def conclusion(D):
    return f"""
<section>
{D.chapitre("Limites et perspectives", "ch_fin")}
{D.section("Ce que le projet montre")}
<p>Les trois phases forment une seule chaîne. La phase 0 rend les données dignes de confiance et le dit avec un chiffre ; la
phase 1 s'appuie sur ce socle et ajoute ce que le cours demande pour une IA : un cadrage, une évaluation du risque, une validation
honnête, une décision collégiale et un suivi. La phase 2 applique la même méthode à deux nouvelles sources, lève les silos sans
lever le pseudonyme et montre ce que ce croisement rapporte. Les trois décisions, GO puis deux GO sous conditions, sont calculées
par script à partir de critères écrits avant les mesures. Quand une règle écrite d'avance s'est révélée insuffisante, comme la
règle de sobriété en phase 2, elle a été complétée avant le rejeu et la correction est documentée.</p>
{D.section("Limites")}
<ul>
<li>Les données sont simulées. Les défauts et les fraudes sont réalistes, mais leur fréquence et leurs scénarios sont fixés par
les générateurs ; les chiffres prouvent la méthode, pas la performance sur une vraie banque.</li>
<li>Le k-anonymat de la vue du prestataire vaut 2 sur le couple ville et tranche d'âge : il faudrait regrouper les villes rares
par région avant d'ouvrir la vue.</li>
<li>Les six derniers mois sont rejoués sur des données passées : la réaction des fraudeurs au nouveau système n'est pas
mesurée, et le rappel des clients par les analystes n'est pas simulé. La latence est mesurée sur un portable, pas dans le flux
de paiement réel.</li>
<li>La simulation laisse aux fraudes des nouveaux canaux des traces nettes dans le journal mobile ; sur des données réelles, les
taux seraient plus bas. Le scénario prudent du chapitre {D.ref('ch_deployer2')} en tient compte en partie.</li>
<li>Deux conditions restent ouvertes après la phase 2 : l'écart d'équité régional (C5) et le dépôt à la CNDP (C2, C6), dont les dossiers sont prêts ; l'avis du DPO et du
RSSI sur la pseudonymisation manque aussi.</li>
<li>Dans la simulation, le moteur de règles actuel ne lève jamais d'alerte sur les paiements mobiles : une part de l'écart entre 5,1 et 89,9&nbsp;% vient du jeu de données.</li>
<li>Tous les rôles de gouvernance, comité IA compris, sont tenus par une seule personne. Dans une banque, la validation
indépendante serait faite par une autre équipe.</li>
<li>L'interface d'OpenMetadata affiche « Rédigé par admin » sur certaines descriptions, car elle garde le premier auteur.</li>
</ul>
{D.section("Après le mois 18")}
<p>La feuille de route du cours s'arrête au mois 18. La suite relève de l'exploitation : lever les conditions C5 à C8, réentraîner
les deux modèles à intervalle régulier avec les décisions des analystes, corriger à la source les lignes mises en quarantaine et
rejouer les contrôles à chaque chargement. Une extension au crédit, qui réutiliserait les mêmes données, ferait basculer le
système en haut risque au sens de l'AI Act (p. 111) : elle demanderait un nouveau cycle complet, pas une mise à jour.</p>
</section>"""


def annexes(D):
    gl = "".join(f"<dt>{escape(t.get('nom_affiche', t['nom']))} <span class='id'>{t['id']}</span></dt>"
                 f"<dd>{escape(' '.join(t['definition'].split()))}</dd>" for t in GLOSSAIRE)
    structure = """config/      catalogue, qualité, phase 1, ingestion (YAML)
data/raw/    fichiers générés, manifestes des défauts
docker/      OpenMetadata 2.1.2 et base du projet
docs/        pseudonymisation, dictionnaire ; phase1/, phase2/ : cycle de vie
gx/          configuration Great Expectations
livrables/   rapports, présentation, captures, résultats
notebooks/   contrôles qualité (phase 0), pilote (phase 1), déploiement (phase 2)
scripts/     lancement complet, ingestion OpenMetadata
sql/         01 à 05 (phase 0), 10 à 13 (phase 1), 14 à 16 (phase 2)
src/         génération, catalogue, qualité, phase1, phase2, restitution
tests/       37 tests automatiques"""
    return f"""
<section>
{D.non_numerote("Annexes", "annexes")}
<h2>A. Définitions du glossaire</h2>
<dl class="glossaire">{gl}</dl>
<h2>B. Reproduire le projet</h2>
<p>Il faut Docker (6&nbsp;Go de mémoire et 4 processeurs au moins), Python 3.12, Node.js, une distribution LaTeX avec XeLaTeX (MiKTeX ou TeX Live) et, sous Windows, Git Bash.</p>
<pre>cp .env.example .env        # renseigner POSTGRES_PASSWORD et PSEUDO_HMAC_KEY
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m playwright install chromium
bash scripts/tout_lancer.sh</pre>
<p>Le script démarre OpenMetadata et la base, génère et charge les données des trois phases, corrige, pseudonymise, ingère et
documente le catalogue, exécute les trois notebooks, publie les modèles, puis produit les rapports, la présentation et les
captures. Il se termine par les 37 tests automatiques.</p>
<h2>C. Organisation du dépôt</h2>
<pre>{escape(structure)}</pre>
</section>"""


# ---------------------------------------------------------------- assemblage

def corps(D, toc_html=""):
    parties = [
        resume(D), toc_html, introduction(D), demarche(D),
        D.partie("I", "Phase 0 : les prérequis data",
                 "<p>Les cinq étapes de l'énoncé du mini-projet : installer, documenter, classer, contrôler, restituer. "
                 "Elles lèvent les six difficultés du retour d'expérience du cours et se terminent sur la décision de passer, ou non, "
                 "à la phase 1.</p>"),
        donnees0(D), installer(D), documenter(D), classer(D), controler(D), restituer(D),
        D.partie("II", "Phase 1 : le pilote de scoring des cartes",
                 "<p>Un modèle de scoring en parallèle du moteur de règles pendant 6 mois, conduit selon le cycle de vie d'un système "
                 "d'IA du cours : cadrer, évaluer le risque, préparer les données, valider, déployer, suivre.</p>"),
        cadrer(D), risque(D), preparer(D), valider(D), deployer(D), suivre(D),
        D.partie("III", "Phase 2 : le déploiement aux virements instantanés et à la banque mobile",
                 "<p>Le modèle cartes passe en production, puis le scoring s'étend aux virements instantanés et aux paiements "
                 "mobiles, avec une décision prise avant l'exécution et des variables qui croisent les silos. Même cycle de vie, "
                 "go/no go à 60&nbsp;% de fraude bloquée tous canaux.</p>"),
        p2.conditions(D), p2.cadrer2(D), p2.preparer2(D), p2.valider2(D), p2.deployer2(D),
        tracabilite(D), conclusion(D), annexes(D),
    ]
    return "".join(parties)


def main():
    # 1re passe : numéros des chapitres, figures et tableaux pour les renvois croisés et les tables des matières
    D1 = Document()
    corps(D1)
    D2 = Document(refs=D1.refs)
    corps(D2)  # numérotation identique, renvois résolus
    D3 = Document(refs=D1.refs)
    titre = "Gouvernance des données et de l'IA pour la détection de la fraude aux paiements"
    court = "Gouvernance des données et de l'IA · cas fraude"
    with tempfile.TemporaryDirectory() as tmp:
        corps_pdf, couv_pdf = Path(tmp) / "corps.pdf", Path(tmp) / "couverture.pdf"
        pages = imprimer(html_complet(corps(D3, tables_des_matieres(D2)), titre, court, AUTEUR), corps_pdf)
        imprimer_simple(html_complet(couverture(), titre, court, AUTEUR).replace("@page {", "@page x {", 1), couv_pdf)
        sortie = PdfWriter()
        for source in (couv_pdf, corps_pdf):
            for p in PdfReader(str(source)).pages:
                sortie.add_page(p)
        sortie.add_metadata({"/Title": "Gouvernance des données et de l'IA pour la détection de la fraude aux paiements",
                         "/Author": AUTEUR, "/Creator": AUTEUR, "/Producer": AUTEUR,
                         "/Subject": "Rapport de projet : phase 0 (prérequis data), phase 1 (pilote de scoring des cartes), phase 2 (déploiement tous canaux)"})
        with open(SORTIE, "wb") as f:
            sortie.write(f)
    print(f"{SORTIE.relative_to(RACINE)} écrit : {len(PdfReader(str(SORTIE)).pages)} pages ({pages} pages Paged.js), "
          f"{len(D3.figures)} figures, {len(D3.tableaux)} tableaux")


def main_latex():
    """Version LaTeX (XeLaTeX) du même rapport : c'est elle qui produit livrables/rapport_projet.pdf."""
    global schema_chaine
    import latex
    schema_chaine = lambda: latex.schema_tikz(BOITES, FLECHES)
    D = latex.Document()
    toc = D.L.brut("\n\\clearpage\\tableofcontents\n\\clearpage\\listoffigures\n\\clearpage\\listoftables\n\\clearpage\\pagenumbering{arabic}\n")
    corps_tex = D.L.convertir(corps(D, toc))
    titre = "Gouvernance des données et de l'IA pour la détection de la fraude aux paiements"
    preambule = (latex.PREAMBULE.replace("AUTEUR", AUTEUR).replace("TITRECOURT", "Gouvernance des données et de l'IA · cas fraude")
                 .replace("TITRE", titre))
    garde = latex.page_de_garde(AUTEUR, "21 décembre 2026", DEPOT_GITHUB,
                                "OpenMetadata 2.1.2 · Great Expectations 1.25.0 · scikit-learn 1.6.1 · PostgreSQL 16 · Docker",
                                "fictives, générées par les scripts du dépôt (graines fixes)")
    source = preambule + "\n\\begin{document}\n" + garde + "\n\\pagenumbering{roman}\n" + corps_tex + "\n\\end{document}\n"
    dossier = RACINE / "build" / "latex"
    if dossier.exists():
        import shutil
        shutil.rmtree(dossier)
    manquants = latex.compiler(source, D.images, SORTIE, dossier)
    print(f"{SORTIE.relative_to(RACINE)} écrit (LaTeX) : {len(PdfReader(str(SORTIE)).pages)} pages, {len(D.images)} images"
          + (f" ; {len(manquants)} caractères manquants : {manquants[:3]}" if manquants else ""))


if __name__ == "__main__":
    main_latex()
