"""Produit livrables/rapport_projet.pdf, le rapport complet du projet (A4, captures comprises).

Le texte est écrit ici ; les chiffres et les tableaux viennent de livrables/score_qualite.json,
de config/ (règles, glossaire, rôles, classification) et du manifeste des défauts, comme le rapport HTML.
Mise en page en HTML, impression en PDF par Chromium (Playwright), puis deux passes pour numéroter le sommaire.
"""
import csv
import json
import re
import tempfile
from collections import Counter
from html import escape
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter

from rapport import LIBELLES_DEFAUTS, LIBELLES_REGLES, nombre, pct, police

RACINE = Path(__file__).resolve().parents[2]
SORTIE = RACINE / "livrables" / "rapport_projet.pdf"
CAPTURES = RACINE / "livrables" / "captures"
DEPOT_GITHUB = "github.com/IlyasBBB/gouvernance-fraude-openmetadata-gx"

S = json.load(open(RACINE / "livrables" / "score_qualite.json", encoding="utf-8"))
REGLES = yaml.safe_load(open(RACINE / "config" / "qualite" / "regles.yaml", encoding="utf-8"))
SCORE_CFG = yaml.safe_load(open(RACINE / "config" / "qualite" / "score.yaml", encoding="utf-8"))
GLOSSAIRE = yaml.safe_load(open(RACINE / "config" / "catalogue" / "glossaire.yaml", encoding="utf-8"))["termes"]
ROLES = yaml.safe_load(open(RACINE / "config" / "catalogue" / "roles.yaml", encoding="utf-8"))
CLASSIF = yaml.safe_load(open(RACINE / "config" / "catalogue" / "classification.yaml", encoding="utf-8"))
with open(RACINE / "data" / "raw" / "manifeste_defauts.csv", encoding="utf-8") as f:
    DEFAUTS = Counter(ligne["code_defaut"] for ligne in csv.DictReader(f))

AV, AP, IMP = S["avant"], S["apres"], S["impact"]
NOMS_TERMES = {t["nom"]: t.get("nom_affiche", t["nom"]) for t in GLOSSAIRE}
SEUIL = SCORE_CFG["decision"]["go"]["score_global_min"]


# ---------------------------------------------------------------- briques de mise en page

class Compteur:
    def __init__(self):
        self.figure = 0
        self.tableau = 0


N = Compteur()
SECTIONS = []  # (numéro, titre) pour le sommaire


def section(num, titre):
    SECTIONS.append((num, titre))
    return f'<h1 id="s{num}"><span class="num">{num}</span>{escape(titre)}</h1>'


def tableau(entetes, lignes, legende, largeurs=None, classe="", gauche=None):
    """gauche : nombre de colonnes alignées à gauche, les suivantes (chiffres) à droite."""
    N.tableau += 1
    col = "".join(f'<col style="width:{w}%">' for w in largeurs) if largeurs else ""
    al = lambda i: ' class="d"' if gauche is not None and i >= gauche else ""
    tete = "".join(f"<th{al(i)}>{h}</th>" for i, h in enumerate(entetes))
    corps = "".join("<tr>" + "".join(f"<td{al(i)}>{c}</td>" for i, c in enumerate(ligne)) + "</tr>" for ligne in lignes)
    if len(lignes) <= 12 or "garder" in classe:
        classe += " garder"
    return (f'<table class="{classe}"><caption>Tableau {N.tableau}. {legende}</caption><colgroup>{col}</colgroup>'
            f"<thead><tr>{tete}</tr></thead><tbody>{corps}</tbody></table>")


def figure(fichier, legende, classe=""):
    N.figure += 1
    src = (CAPTURES / fichier).resolve().as_uri()
    return (f'<figure class="{classe}"><img src="{src}" alt="{escape(legende)}">'
            f"<figcaption>Figure {N.figure}. {legende}</figcaption></figure>")


def code(x):
    return f"<code>{escape(x)}</code>"


def mad(x):
    return f"{nombre(x, 2)}&nbsp;MAD"


# ---------------------------------------------------------------- schéma de la chaîne (SVG)

def schema_chaine():
    boites = [
        (20, 30, 150, "Génération", "generer.py, graine 2026", "CSV, xlsx, manifeste"),
        (200, 30, 150, "Zone de dépôt", "PostgreSQL, schéma depot", "copie exacte, en texte"),
        (380, 30, 150, "Remédiation", "sql/03_remediation.sql", "corrige, écarte, dédoublonne"),
        (560, 0, 150, "Données corrigées", "operations, referentiel", "9 640 lignes"),
        (560, 62, 150, "Quarantaine", "qualite.quarantaine", "360 + 180 doublons"),
        (380, 150, 150, "Vue prestataire", "sql/04_prestataire.sql", "pseudonymisée, HMAC"),
        (20, 150, 150, "Catalogue", "OpenMetadata 2.1.2", "ingestion, lineage, profil"),
        (200, 150, 150, "Gouvernance as code", "config/catalogue/*.yaml", "descriptions, glossaire, tags"),
        (560, 150, 150, "Contrôles qualité", "Great Expectations 1.25", "8 règles socle + 9"),
        (560, 240, 150, "Score et décision", "score_qualite.json", "97,83 % puis 100 %"),
        (380, 240, 150, "Restitution", "rapport HTML, PDF, pptx", "pour le COMEX"),
        (20, 240, 150, "Résultats publiés", "OpenMetadata", "16 cas de test R1 à R8"),
    ]
    s = ['<svg viewBox="0 0 730 300" class="schema" role="img" aria-label="Chaîne de traitement du projet">',
         '<defs><marker id="fl" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
         '<path d="M0,0 L10,5 L0,10 z" fill="#5A5F66"/></marker></defs>']
    fleches = [(170, 58, 200, 58), (350, 58, 380, 58), (530, 50, 560, 28), (530, 66, 560, 90),
               (635, 56, 635, 62), (455, 86, 455, 150), (95, 86, 95, 150), (200, 178, 170, 178),
               (635, 118, 635, 150), (635, 206, 635, 240), (560, 268, 530, 268), (560, 196, 170, 262)]
    for x1, y1, x2, y2 in fleches:
        s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" class="fl" marker-end="url(#fl)"/>')
    for x, y, w, titre, l1, l2 in boites:
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="56" rx="3" class="boite"/>'
                 f'<text x="{x + 10}" y="{y + 19}" class="t1">{escape(titre)}</text>'
                 f'<text x="{x + 10}" y="{y + 34}" class="t2">{escape(l1)}</text>'
                 f'<text x="{x + 10}" y="{y + 48}" class="t2">{escape(l2)}</text>')
    s.append("</svg>")
    N.figure += 1
    return (f'<figure class="schema-fig">{"".join(s)}<figcaption>Figure {N.figure}. Chaîne de traitement : '
            "des fichiers reçus jusqu'à la décision présentée au COMEX.</figcaption></figure>")


# ---------------------------------------------------------------- contenu

def couverture():
    return f"""
<section class="couverture">
  <p class="ecole">École Centrale Casablanca · Option S2D, sciences des données</p>
  <p class="cours">Stratégie et gouvernance de la data et de l'IA · Mini-projet</p>
  <div class="titre-bloc">
    <h1 class="titre">Gouvernance des données du cas fraude aux paiements</h1>
    <p class="sous-titre">Rapport de projet : catalogue OpenMetadata, contrôles Great Expectations, classification et
    pseudonymisation des données personnelles, score qualité et décision go / no go</p>
  </div>
  <table class="fiche">
    <tr><th>Auteur</th><td>Ilyas Ben Alla</td></tr>
    <tr><th>Date</th><td>21/12/2026</td></tr>
    <tr><th>Dépôt</th><td>{DEPOT_GITHUB}</td></tr>
    <tr><th>Outils</th><td>OpenMetadata 2.1.2, Great Expectations 1.25.0, PostgreSQL 16, Python 3.12, Docker</td></tr>
    <tr><th>Données</th><td>Fictives, générées par un script du dépôt (graine fixe)</td></tr>
  </table>
</section>"""


def sommaire():
    entrees = [("", "Synthèse", "syn")] + [(n, t, n) for n, t in SECTIONS] + [("", "Annexes", "ann")]
    lignes = "".join(f'<li><span class="n">{n}</span><span class="t">{escape(t)}</span>'
                     f'<span class="p">{{{{page_s{c}}}}}</span></li>' for n, t, c in entrees)
    return f'<section class="sommaire"><h1 class="sans-num">Sommaire</h1><ol>{lignes}</ol></section>'


def synthese():
    critere = [
        ["Score qualité pondéré des 8 règles socle", f"{SEUIL:.0f}&nbsp;%", pct(AV["score_global"]), pct(AP["score_global"])],
        ["Complétude des 20 champs clés", "98&nbsp;%", pct(AV["completude_champs_cles"]), pct(AP["completude_champs_cles"])],
        ["Lignes en doublon technique", "0", nombre(AV["doublons_techniques"]), nombre(AP["doublons_techniques"])],
        ["Historique de fraudes étiquetées", "24 mois", f"{AV['mois_historique_fraude']} mois", f"{AP['mois_historique_fraude']} mois"],
        ["<b>Décision</b>", "", "<b>GO sous conditions</b>", "<b>GO</b>"],
    ]
    return f"""
<section>
<h1 class="sans-num">Synthèse</h1>
<p class="chapeau">Une banque de détail marocaine veut remplacer son moteur de règles antifraude par un modèle d'apprentissage
confié à un prestataire. Le cours chiffre l'enjeu à 150&nbsp;M&nbsp;MAD de pertes par an, avec un moteur qui ne bloque
que 40&nbsp;% de la fraude (hypothèses illustratives du cours). Avant tout modèle, la feuille de route prévoit une
phase&nbsp;0 : savoir d'où viennent les données, ce qu'elles veulent dire, lesquelles sont personnelles et si l'on peut s'y fier.
J'ai joué cette phase&nbsp;0 de bout en bout sur un jeu de transactions fictif.</p>

<p>Sur les données telles qu'elles arrivent, le score qualité est de {pct(AV['score_global'])}, juste sous le seuil de
{SEUIL:.0f}&nbsp;% fixé par le cours, et 200 lignes sont en doublon. Après correction et mise en quarantaine, les quatre
critères de passage en phase&nbsp;1 sont remplis. La recommandation est un GO pour un pilote cartes de 6 mois, à condition
que les {IMP['lignes_inexploitables']:.0f} lignes écartées soient corrigées à la source avant la fin du pilote.</p>

{tableau(["Critère de passage (cours p. 31 et 33)", "Seuil", "Données reçues", "Après correction"], critere,
         "Critères de passage de la phase 0 à la phase 1.", [46, 14, 20, 20], gauche=2)}

<p>Les défauts ont un coût mesurable. {IMP['fraudes_sur_ligne_defectueuse']:.0f} des {IMP['fraudes_total']:.0f} fraudes
avérées ({pct(100 * IMP['fraudes_sur_ligne_defectueuse'] / IMP['fraudes_total'], 0)}) tombent sur une ligne défectueuse,
pour {mad(IMP['pertes_fraudes_sur_ligne_defectueuse_mad'])} de pertes : ce sont justement les exemples dont un modèle a
besoin. Les {IMP['doublons']:.0f} doublons font compter {mad(IMP['montant_doublons_mad'])} deux fois.</p>

<h2>Ce que le projet a produit, étape par étape</h2>
{tableau(["Étape de l'énoncé", "Réalisation", "Preuve"], [
    ["1. Installer", "OpenMetadata 2.1.2 sous Docker, base PostgreSQL des transactions, service ingéré avec lineage et profilage",
     "Figures 2, 3 et 4"],
    ["2. Documenter", "13 tables et 168 colonnes décrites, un propriétaire par table, 5 équipes, glossaire de 18 termes approuvés couvrant 168 colonnes sur 168",
     "Figures 5 à 8, dictionnaire de données"],
    ["3. Classer", "10 colonnes personnelles taguées selon les lois 09-08 et 05-20, règle de pseudonymisation écrite, appliquée par une vue SQL et testée",
     "Figures 9 à 11, 6 tests automatiques"],
    ["4. Contrôler", "8 règles Great Expectations socle et 9 complémentaires, remédiation, quarantaine, seconde mesure",
     "Notebook exécuté, figures 12 et 13"],
    ["5. Restituer", "Résultats publiés dans OpenMetadata, score pondéré traduit en dirhams et en décision, rapport HTML pour le COMEX, ce rapport",
     "score_qualite.json, rapport HTML"],
], "Correspondance avec les cinq étapes de l'énoncé.", [16, 58, 26])}
</section>"""


def contexte():
    diff = [
        ["Sources et interlocuteurs difficiles à identifier", "Cartographier les sources, nommer les Data Owners", "Chaque source a un responsable"],
        ["Valeurs manquantes, formats incohérents", "Mesurer la qualité des champs critiques", "Complétude ≥ 98&nbsp;% sur les 20 champs clés"],
        ["Délai d'obtention du dictionnaire de données", "Publier le dictionnaire dans le catalogue", "Accessible en libre-service"],
        ["Documentation incomplète et pas à jour", "Publier le dictionnaire dans le catalogue", "Accessible en libre-service"],
        ["Documentation technique, sans définition métier", "Écrire le glossaire métier", "« Fraude avérée », « alerte », « faux positif » validés"],
        ["Données à anonymiser pour le prestataire", "Pseudonymiser les données du prestataire", "Règles validées, autorisation CNDP obtenue"],
        ["(sans difficulté associée)", "Étiqueter les fraudes confirmées", "24 mois d'historique étiqueté"],
    ]
    return f"""
<section>
{section(1, "Contexte et objectifs")}
<h2>Le cas d'usage</h2>
<p>Le cas vient du cours. Une banque de détail traite les paiements de ses clients particuliers sur trois canaux : carte,
virement instantané et mobile. Son moteur de règles lève une alerte dès que le score de risque d'une opération atteint
70 ; un analyste traite ensuite chaque alerte à la main. Plus de 9 alertes sur 10 sont des faux positifs, et le moteur ne
bloque qu'environ 40&nbsp;% du montant fraudé. La banque veut passer à un modèle d'apprentissage, construit par un
prestataire externe, avec un premier pilote sur le canal carte.</p>
<p>Le retour d'expérience présenté en cours (p. 32) montre que ce genre de projet échoue rarement sur le modèle. Il bute sur
les données : on ne sait pas qui en est responsable, le dictionnaire met des semaines à arriver, les définitions métier
manquent et personne ne sait ce qu'on a le droit d'envoyer au prestataire.</p>

<h2>Ce que la phase 0 doit prouver</h2>
<p>Le cours associe chaque difficulté à un prérequis et à un critère qui dit quand il est rempli (p. 33). Le passage en
phase&nbsp;1 se décide sur un score qualité d'au moins {SEUIL:.0f}&nbsp;% (p. 31). Ce tableau est le fil conducteur du projet :
chaque livrable sert à lever une de ces lignes, et la section 9 reprend chacune avec sa preuve.</p>
{tableau(["Difficulté du retour d'expérience (p. 32)", "Prérequis (p. 33)", "Critère « fait »"], diff,
         "Les six difficultés et les prérequis qui les lèvent.", [38, 32, 30])}

<h2>Périmètre</h2>
<p>Le projet couvre la phase&nbsp;0 seulement : aucun modèle de détection n'est entraîné. Les données sont fictives, comme
l'autorise la consigne relayée à la classe, et générées par un script du dépôt avec une graine fixe. Le projet est
individuel : j'occupe tous les rôles de gouvernance (Data Owner, Data Steward, Data Custodian), et les équipes du cours
servent à rattacher chaque table à une fonction.</p>
</section>"""


def demarche():
    outils = [
        ["OpenMetadata 2.1.2", "Catalogue, glossaire, classification, lineage, profilage, résultats de qualité", "Docker Compose officiel"],
        ["PostgreSQL 16", "Base <code>banque_fraude</code> : zone de dépôt, données corrigées, quarantaine, vue prestataire", "Conteneur <code>fraude-db</code>, port 5433"],
        ["Great Expectations 1.25.0", "Règles de qualité, exécution, Data Docs, publication dans OpenMetadata", "Notebook Jupyter"],
        ["Python 3.12", "Génération des données, scripts de catalogue, score, rapports, captures", "Environnement virtuel, versions figées"],
        ["Playwright", "Captures du catalogue et impression de ce rapport en PDF", "Chromium sans interface"],
    ]
    schemas = [
        ["depot", "Copie exacte des fichiers reçus, toutes les colonnes en texte", "4"],
        ["referentiel", "Clients et comptes dédoublonnés, valeur de référence par client", "2"],
        ["operations", "Transactions corrigées et typées, vue de contrôle", "2"],
        ["fraude", "Alertes du moteur de règles et fraudes avérées", "2"],
        ["qualite", "Quarantaine motivée et historique des contrôles", "2"],
        ["prestataire", "Vue pseudonymisée, seule source visible par le prestataire", "1"],
        ["securite", "Clé de pseudonymisation, volontairement absente du catalogue", "hors catalogue"],
    ]
    return f"""
<section>
{section(2, "Démarche et architecture")}
<h2>Trois choix de conception</h2>
<p><b>Des défauts connus d'avance.</b> Le générateur injecte 2&nbsp;240 défauts de 16 types et les liste un par un dans un
manifeste. On ne se contente donc pas de dire qu'une règle « trouve des erreurs » : on mesure quelle part de chaque type
de défaut elle détecte, et si les corrections retrouvent la bonne valeur.</p>
<p><b>La gouvernance écrite dans des fichiers.</b> Descriptions, rôles, glossaire, tags, lineage et règles qualité sont
décrits en YAML dans <code>config/</code>, versionnés sous Git et poussés dans OpenMetadata par script. Si le catalogue est
réinstallé, la documentation revient en une commande, à l'identique.</p>
<p><b>Des zones de données séparées.</b> Les fichiers reçus ne sont jamais modifiés. La correction produit de nouvelles
tables, ce qu'on ne peut pas corriger part en quarantaine avec son motif, et le prestataire ne voit qu'une vue
pseudonymisée.</p>
{schema_chaine()}
{tableau(["Outil", "Rôle dans le projet", "Installation"], outils, "Outils et versions.", [24, 52, 24])}
{tableau(["Schéma", "Contenu", "Tables et vues"], schemas, "Organisation de la base <code>banque_fraude</code>.", [16, 64, 20])}
</section>"""


def donnees():
    defauts_par_regle = {}
    for r in REGLES["socle"] + REGLES["complementaires"]:
        for d in r.get("defauts_vises", []):
            defauts_par_regle.setdefault(d, []).append(r["id"])
    socle = S["matrice_detection_socle"]
    lignes = [[d, LIBELLES_DEFAUTS[d], ", ".join(defauts_par_regle.get(d, [])), nombre(DEFAUTS[d]), f"{socle[d]}&nbsp;%"]
              for d in sorted(DEFAUTS)]
    lignes.append(["", "<b>Total</b>", "", f"<b>{nombre(sum(DEFAUTS.values()))}</b>", ""])
    h = S["historique_fraudes"]
    return f"""
<section>
{section(3, "Le jeu de données")}
<h2>Trois fichiers, comme à la sortie des systèmes de la banque</h2>
<p>Le script <code>src/generation/generer.py</code> produit trois fichiers CSV et un classeur Excel qui les regroupe avec
leur dictionnaire. Le fichier des transactions compte {nombre(S['lignes_brutes'])} lignes : 10&nbsp;000 opérations, plus
100 lignes chargées deux fois et 80 opérations rechargées sous un nouvel identifiant. Le système d'alerte fournit 522
alertes, et l'équipe fraude {h['fraudes']} fraudes avérées, du {h['debut'][8:]}/{h['debut'][5:7]}/{h['debut'][:4]} au
{h['fin'][8:]}/{h['fin'][5:7]}/{h['fin'][:4]}, soit {h['mois']} mois d'historique. Les opérations concernent 1&nbsp;199
clients.</p>
<p>Le jeu est marocain pour que la classification ait un sens : CIN au format national, IBAN marocains valides au
contrôle modulo 97, montants en dirhams, villes du Maroc. Un générateur à graine fixe (2026) garantit que chacun obtient
exactement les mêmes fichiers.</p>

<h2>Les défauts injectés</h2>
<p>Chaque défaut reproduit une erreur réelle d'extraction ou de saisie : montant écrit à la française, date dans un autre
format, CIN en minuscules, IBAN à clé fausse. Le manifeste <code>data/raw/manifeste_defauts.csv</code> donne pour chacun
l'identifiant de la transaction, la colonne, la valeur injectée et la valeur attendue. La dernière colonne du tableau
indique la part détectée par les seules 8 règles socle ; avec les règles complémentaires, tous les types sont détectés
à 100&nbsp;%.</p>
{tableau(["Code", "Défaut", "Règles qui le visent", "Lignes", "Détecté par le socle"], lignes,
         "Les 16 types de défauts du manifeste.", [9, 41, 20, 12, 18], "garder", gauche=3)}
</section>"""


def etape1():
    return f"""
<section>
{section(4, "Étape 1 : installer")}
<h2>Plateforme</h2>
<p>OpenMetadata tourne avec le fichier Docker Compose officiel de la version 2.1.2 : serveur, moteur d'ingestion,
base PostgreSQL interne et Elasticsearch. La base des transactions est un conteneur PostgreSQL&nbsp;16 séparé
(<code>fraude-db</code>), branché sur le même réseau Docker pour que le moteur d'ingestion puisse l'atteindre. Le premier
démarrage télécharge plusieurs gigaoctets d'images ; il a été lancé en premier, en arrière-plan, parce qu'il était sur le
chemin critique.</p>

<h2>Chargement</h2>
<p>Les CSV sont chargés tels quels dans le schéma <code>depot</code>, toutes les colonnes en texte. C'est volontaire : une
date mal écrite ou un montant « 1 250,50 » doit arriver en base pour être mesuré, pas faire échouer le chargement. Les
volumes chargés sont identiques à ceux des fichiers ({nombre(S['lignes_brutes'])}, 522 et 111 lignes). Une vue
<code>depot.v_transactions_typees</code> ajoute un montant et une date convertis, sans rien modifier.</p>

<h2>Ingestion dans OpenMetadata</h2>
<p>Le service <code>banque_fraude_pg</code> est ingéré par trois workflows (<code>config/ingestion/</code>) : métadonnées,
lineage et profilage. Le lineage des vues est déduit de leur code SQL. Les traitements qui ne sont pas des vues, comme le
script de remédiation, sont déclarés dans <code>config/catalogue/lineage.yaml</code> et envoyés par l'API : 10 liens au
total. On suit ainsi une transaction du fichier reçu jusqu'à la vue du prestataire.</p>
{figure("01_service_postgres_ingere.png", "Le service PostgreSQL ingéré : base <code>banque_fraude</code>, ses schémas, son propriétaire et son domaine.")}
{figure("08_lineage_depot_vers_prestataire.png", "Lineage de la vue du prestataire : zone de dépôt, référentiel, transactions corrigées, vue pseudonymisée.")}
{figure("10_profilage_completude.png", "Profilage de la table brute : la complétude du montant est mesurée colonne par colonne.")}
</section>"""


def etape2():
    roles = [[e["nom_affiche"], escape(e["description"])] for e in ROLES["equipes"]]
    gl = [[t["id"], f"<b>{escape(t.get('nom_affiche', t['nom']))}</b>", str(len(t.get("colonnes", []))),
           escape(", ".join(NOMS_TERMES.get(x, x) for x in t.get("lies", [])))] for t in GLOSSAIRE]
    return f"""
<section>
{section(5, "Étape 2 : documenter")}
<h2>Descriptions des tables et des colonnes</h2>
<p>Les 13 tables et vues du catalogue et leurs 168 colonnes ont une description, écrite dans
<code>config/catalogue/descriptions.yaml</code> et poussée par <code>src/catalogue/pousser_catalogue.py</code>. Une colonne qui
porte le même nom dans plusieurs tables reçoit la même description, ce qui évite les définitions divergentes. Le
dictionnaire de données (<code>docs/dictionnaire_donnees.md</code>) est exporté du catalogue lui-même : il décrit ce
qu'OpenMetadata contient vraiment, pas ce qu'on croit y avoir mis.</p>
{figure("02_table_transactions_description.png", "La table <code>operations.transactions</code> : description, propriétaire, domaine et colonnes documentées.")}

<h2>Responsables</h2>
<p>Chaque table a un propriétaire nommé (Ilyas Ben Alla) et appartient au domaine « Monétique et fraude ». Les cinq
équipes reprennent l'organisation du cours (p. 50 à 54) et indiquent quelle fonction répond de chaque schéma.</p>
{tableau(["Équipe", "Rôle"], roles, "Les équipes déclarées dans OpenMetadata.", [28, 72])}
{figure("03_data_owner_et_roles.png", "Les cinq équipes de gouvernance et leur rôle dans OpenMetadata.")}

<h2>Glossaire métier</h2>
<p>Le glossaire « Monétique et fraude » compte 18 termes, tous approuvés. Chaque terme suit la structure présentée en
cours (p. 66) : nom, définition, synonymes ou abréviation, termes liés, propriétaire et statut. Les trois termes que le
plan des prérequis demande de valider, fraude avérée, alerte et faux positif, en font partie. Les termes sont rattachés
aux colonnes qu'ils définissent : les 168 colonnes du catalogue sont reliées à au moins un terme. Les définitions
complètes sont en annexe&nbsp;A.</p>
{tableau(["Id", "Terme", "Colonnes", "Termes liés"], gl, "Les 18 termes du glossaire.", [9, 33, 12, 46])}
{figure("04_glossaire_termes.png", "Le glossaire dans OpenMetadata : 18 termes approuvés.")}
{figure("05_glossaire_terme_fraude_averee.png", "La fiche du terme « Fraude avérée », avec ses termes liés et les colonnes rattachées.")}
</section>"""


def etape3():
    tags = [[code(c), ", ".join(t)] for c, t in CLASSIF["colonnes"].items() if not c.endswith(("_pseudo",)) and c not in ("tranche_age", "reseau_ip")]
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
        ["iban", "Code banque conservé, numéro de compte pseudonymisé", "code_banque, compte_pseudo"],
        ["adresse_ip", "Troncature au réseau /24", "reseau_ip"],
        ["montant, date, canal, commerçant, MCC, ville, pays, score, alerte", "Conservées", "mêmes noms"],
    ]
    return f"""
<section>
{section(6, "Étape 3 : classer et protéger")}
<h2>Trois classifications</h2>
<p>La classification <b>PII</b> est fournie par OpenMetadata. J'en ai ajouté deux, décrites dans
<code>config/catalogue/classification.yaml</code>. <b>Loi_09_08</b> distingue les données personnelles, le CIN (dont le
traitement demande une autorisation préalable de la CNDP, article 12&nbsp;e) et les données bancaires. <b>Confidentialite</b>
donne quatre niveaux internes (public, interne, confidentiel, secret), en application de l'article 5 de la loi 05-20 ; ce
sont des niveaux proposés par la banque, pas les intitulés officiels de la DGSSI. Chaque table reçoit aussi un niveau : la
vue du prestataire est « interne », les tables qui contiennent le CIN ou l'IBAN sont « secret ».</p>
{tableau(["Colonne", "Tags appliqués"], tags, "Les dix colonnes personnelles et leurs tags (appliqués dans toutes les tables où elles existent).", [28, 72])}
{figure("06_tags_donnees_personnelles.png", "La colonne <code>cin</code> de <code>referentiel.clients</code> avec ses tags Secret, IdentifiantNational et Sensitive.")}
{figure("07_classification_confidentialite.png", "La classification interne Confidentialite et ses quatre niveaux.")}

<h2>Ce que l'outil détecte seul</h2>
<p>OpenMetadata 2.1 sait proposer une classification automatique. Je l'ai lancée sur une copie non taguée de la table des
transactions, avec un seuil de confiance de 80, puis comparée au classement manuel. Sur les 10 colonnes personnelles,
l'outil en trouve 4, dont 2 au bon niveau. Il ne reconnaît ni le CIN ni l'IBAN, les deux identifiants les plus sensibles
du fichier, et il signale trois faux positifs. La classification manuelle reste donc la référence ; la détection
automatique sert d'alerte quand un système source ajoute une colonne, sous validation du Data Steward.</p>
{tableau(["Colonne", "Classement manuel", "Détection automatique"], comparaison,
         "Classement manuel et détection automatique (détail dans <code>docs/comparaison_classification.md</code>).", [40, 26, 34])}

<h2>Règle de pseudonymisation</h2>
<p>Le prestataire n'a besoin ni du nom ni du CIN pour apprendre à reconnaître une fraude. Il a besoin de suivre un même
client dans le temps, de connaître sa tranche d'âge, la banque du compte et le réseau d'origine de la connexion. La règle
(<code>docs/regle_pseudonymisation.md</code>) traite chaque colonne avec l'une des méthodes du cours (p. 77). Elle est
appliquée dans la base par la vue <code>prestataire.v_transactions_pseudonymisees</code> : le prestataire s'y connecte et ne
reçoit pas de copie, ce qui respecte l'hébergement au Maroc exigé par l'article 11 de la loi 05-20.</p>
{tableau(["Colonne source", "Méthode", "Colonne dans la vue"], pseudo, "La règle de pseudonymisation, colonne par colonne.", [40, 36, 24])}
<p>Les pseudonymes sont calculés par HMAC-SHA256 avec une clé secrète. Sans clé, un simple hachage serait cassable : il
suffirait de calculer le hachage de tous les CIN possibles. La clé est lue dans le fichier <code>.env</code>, jamais versionné,
et rangée dans un schéma <code>securite</code> que le catalogue n'expose pas. Les pseudonymes sont stables : un même CIN
donne toujours le même <code>cin_pseudo</code>.</p>
<p>Six tests automatiques (<code>tests/test_pseudonymisation.py</code>) vérifient la règle : aucun CIN, nom, IBAN complet,
téléphone ou e-mail de la source ne se retrouve dans la vue, chaque client garde le même pseudonyme sur toutes ses
opérations, et le k-anonymat est mesuré sur le couple ville et tranche d'âge. Il vaut 2 : 8 combinaisons sur 72
regroupent moins de 5 clients. C'est une limite assumée, traitée en section 10.</p>
{figure("09_vue_prestataire_pseudonymisee.png", "La vue du prestataire dans OpenMetadata : colonnes pseudonymisées, niveau de confidentialité interne.")}
</section>"""


def etape4():
    socle = [[f"<b>{r['id']}</b>", LIBELLES_REGLES[r["id"]], r["dimension"], r["criticite"],
              code(r.get("colonne") or " + ".join(r.get("colonnes", []))), escape(r["justification"])] for r in REGLES["socle"]]
    compl_res = {r["id"]: r for r in S["regles_complementaires"]}
    compl = [[f"<b>{r['id']}</b>", r["dimension"], code(r.get("colonne", "iban")), escape(r["justification"]),
              nombre(compl_res[r["id"]]["lignes_non_conformes"])] for r in REGLES["complementaires"]]
    av = {r["id"]: r for r in AV["regles"]}
    ap = {r["id"]: r for r in AP["regles"]}
    res = [[f"<b>{i}</b>", LIBELLES_REGLES[i], nombre(av[i]["lignes_non_conformes"]), pct(av[i]["taux_conformite"]),
            nombre(ap[i]["lignes_non_conformes"]), pct(ap[i]["taux_conformite"])] for i in sorted(av)]
    socle_m, tout_m = S["matrice_detection_socle"], S["matrice_detection_avec_complementaires"]
    matrice = [[d, LIBELLES_DEFAUTS[d], f"{socle_m[d]}&nbsp;%", f"{tout_m[d]}&nbsp;%"] for d in sorted(socle_m)]
    motifs = [["Montant absent", "120"], ["Doublon technique (copie retirée)", "100"], ["Montant négatif ou nul", "90"],
              ["Doublon métier (copie retirée)", "80"], ["Date absente", "67"], ["Date hors période", "29"],
              ["Canal impossible à rattacher", "29"], ["Devise incertaine", "25"], ["<b>Total</b>", "<b>540</b>"]]
    exactitude = [["D05 montant écrit à la française", "146 sur 146"], ["D06 date au mauvais format", "296 sur 587 à la seconde près, les autres au jour près"],
                  ["D09 à D12, D15, D16 (CIN, IBAN, nom, e-mail)", "100&nbsp;% des lignes non écartées"], ["D13 canal hors référentiel", "152 sur 165"]]
    return f"""
<section>
{section(7, "Étape 4 : contrôler la qualité")}
<h2>Les 8 règles socle</h2>
<p>L'énoncé demande au moins 8 expectations couvrant la complétude, le format, les doublons et les montants positifs.
Chaque règle est décrite dans <code>config/qualite/regles.yaml</code> avec sa dimension (vocabulaire du cours), sa criticité,
qui fixe son poids dans le score, et une justification métier. Le notebook lit ce fichier : modifier une règle ne demande
pas de toucher au code.</p>
{tableau(["Id", "Règle", "Dimension", "Criticité", "Colonne", "Pourquoi"], socle, "Les 8 règles socle.", [6, 17, 12, 10, 17, 38], "petit")}
<p>La règle R7 mérite une explication. R6 vérifie que l'identifiant est unique, mais une opération rechargée sous un
nouvel identifiant lui échappe. R7 compare donc le quadruplet IBAN, date, montant et commerçant : deux lignes identiques
sur ces quatre champs décrivent la même opération.</p>

<h2>Les 9 règles complémentaires</h2>
<p>Le manifeste montre que le socle laisse passer huit types de défauts : CIN vide, IBAN à clé fausse, canal ou devise hors
référentiel, date hors période, e-mail invalide, nom mal saisi, montant écrit à la française. Neuf règles
complémentaires les couvrent. Elles sont mesurées mais n'entrent pas dans le score présenté au COMEX, qui reste celui
des 8 règles demandées.</p>
{tableau(["Id", "Dimension", "Colonne", "Pourquoi", "Lignes en défaut"], compl, "Les règles complémentaires et leur résultat sur les données reçues.", [6, 13, 15, 52, 14], "petit", gauche=4)}

<h2>Exécution</h2>
<p>Le notebook <code>notebooks/controle_qualite_gx.ipynb</code> crée trois suites de règles et les exécute par des checkpoints
Great Expectations : le socle sur les données reçues, les règles complémentaires sur les données reçues, puis le socle
sur les données corrigées. Chaque checkpoint met à jour les Data Docs et publie le résultat dans OpenMetadata. Les
résultats sont aussi gardés dans la table <code>qualite.resultats_controles</code>, pour suivre le score d'un chargement à
l'autre.</p>
{tableau(["Id", "Règle", "Défauts à la réception", "Conformité", "Défauts après correction", "Conformité"], res,
         "Résultat des 8 règles socle avant et après correction.", [6, 32, 16, 14, 18, 14], gauche=2)}

<h2>Ce que chaque règle détecte vraiment</h2>
<p>Grâce au manifeste, on mesure pour chaque type de défaut la part des lignes concernées que les règles signalent. Le
socle seul détecte entièrement 8 types sur 16. Les autres ne sont vus que par hasard, quand une ligne porte aussi un
autre défaut. Avec les règles complémentaires, les 16 types sont détectés à 100&nbsp;%.</p>
{tableau(["Code", "Défaut", "Socle seul", "Socle et complémentaires"], matrice, "Taux de détection par type de défaut.", [10, 50, 18, 22], "petit", gauche=2)}

<h2>Correction et quarantaine</h2>
<p>Le script <code>sql/03_remediation.sql</code> reconstruit les tables corrigées à partir de la zone de dépôt, à chaque
exécution. Il normalise les formats de date et de montant, reprend le CIN, l'IBAN, le nom et l'e-mail de chaque client
dans un référentiel (la valeur valide la plus fréquente sur toutes ses opérations), supprime les doublons et écarte ce qui
ne peut pas être corrigé sans revenir au système source. Chaque ligne écartée garde son motif.</p>
{tableau(["Motif", "Lignes"], motifs, "Lignes écartées par motif : 360 en quarantaine et 180 copies de doublons supprimées.", [80, 20], gauche=1)}
<p>Le manifeste permet aussi de vérifier les corrections elles-mêmes, en comparant la valeur corrigée à la valeur attendue.
Pour 291 dates, l'heure ou les secondes avaient disparu dans le fichier source : on les rétablit au jour près
seulement.</p>
{tableau(["Défaut", "Valeurs corrigées exactes"], exactitude, "Exactitude des corrections comparées au manifeste.", [50, 50])}

<h2>Seconde mesure</h2>
<p>Les 8 règles sont rejouées sur la vue <code>operations.v_transactions_controle</code>, qui présente les transactions
corrigées sous la même forme que les données reçues. Les 8 passent à 100&nbsp;% sur les {nombre(S['lignes_corrigees'])} lignes
conservées.</p>
{figure("11_data_quality_resultats_gx.png", "Résultats publiés dans OpenMetadata sur les données reçues : 8 cas de test, 8 échecs.")}
{figure("12_data_quality_apres_correction.png", "Les mêmes règles sur les données corrigées : 8 cas de test, 8 succès.")}
</section>"""


def etape5():
    av = {r["id"]: r for r in AV["regles"]}
    poids = SCORE_CFG["poids"]
    somme_poids = sum(poids[r["criticite"]] for r in AV["regles"])
    dims = [[d, pct(AV["scores_par_dimension"][d]), pct(AP["scores_par_dimension"][d])] for d in AV["scores_par_dimension"]]
    impacts = [
        ["Fraudes avérées sur une ligne défectueuse", f"{IMP['fraudes_sur_ligne_defectueuse']:.0f}&nbsp;/&nbsp;{IMP['fraudes_total']:.0f}", mad(IMP["pertes_fraudes_sur_ligne_defectueuse_mad"])],
        ["Doublons supprimés (montant compté deux fois)", nombre(IMP["doublons"]), mad(IMP["montant_doublons_mad"])],
        ["Lignes inexploitables en quarantaine", nombre(IMP["lignes_inexploitables"]), ""],
        ["dont fraudes avérées", f"{IMP['fraudes_en_quarantaine']:.0f}", mad(IMP["pertes_fraudes_en_quarantaine_mad"])],
    ]
    return f"""
<section>
{section(8, "Étape 5 : restituer")}
<h2>Le score qualité</h2>
<p>Le score global est la moyenne des taux de conformité des 8 règles socle, pondérée par leur criticité : une règle
critique pèse {poids['critique']}, une règle majeure {poids['majeure']}. Avec six règles critiques et deux majeures, la somme
des poids vaut {somme_poids}. Sur les données reçues, le score est de {pct(AV['score_global'])}. La règle qui coûte le plus
est R3 (format de date, {pct(av['R3']['taux_conformite'])}), suivie de R7 (doublons, {pct(av['R7']['taux_conformite'])}).
Le calcul est fait par <code>src/qualite/score.py</code>, testé par quatre tests unitaires.</p>
{tableau(["Dimension", "Données reçues", "Après correction"], dims, "Score par dimension de qualité.", [50, 25, 25], gauche=1)}

<h2>La décision</h2>
<p>Les seuils viennent du cours et sont écrits dans <code>config/qualite/score.yaml</code>. GO si le score atteint
{SEUIL:.0f}&nbsp;%, si la complétude des 20 champs clés atteint 98&nbsp;%, s'il n'y a aucun doublon technique et si l'historique
de fraudes couvre au moins 24 mois. GO sous conditions si le score est entre 95 et {SEUIL:.0f}&nbsp;%, avec un plan de correction
daté. NO GO en dessous. Sur les données reçues, la décision est donc GO sous conditions ({pct(AV['score_global'])} et
200 lignes en doublon) ; après correction, tous les critères sont remplis et la décision est GO.</p>

<h2>Ce que coûtent les défauts</h2>
<p>Un score ne suffit pas à un comité exécutif : il faut dire ce que les défauts coûtent. Le notebook rapproche les
fraudes avérées des lignes défectueuses et calcule les montants en jeu.</p>
{tableau(["Indicateur", "Nombre", "Montant"], impacts, "Impact des défauts en dirhams.", [52, 18, 30], gauche=1)}
<p>Le premier chiffre est le plus important pour la suite du projet : un quart des fraudes avérées tombent sur une ligne
défectueuse. Un modèle entraîné sur les données brutes apprendrait mal précisément les cas qu'il doit reconnaître.</p>

<h2>Ce qui est restitué, et où</h2>
<p>Les résultats des contrôles sont publiés dans OpenMetadata sous forme de 16 cas de test (8 règles sur deux
périmètres), nommés d'après leur règle. Le script <code>src/qualite/nommer_cas_de_test.py</code> leur donne le nom et la
justification de la règle, que l'action de publication de Great Expectations ne transmet pas. Tous les chiffres
sont écrits par le notebook dans <code>livrables/score_qualite.json</code> ; le rapport HTML destiné au COMEX, la
présentation de synthèse et ce rapport sont produits à partir de ce seul fichier, ce qui garantit les mêmes valeurs
partout.</p>
</section>"""


def tracabilite():
    lignes = [
        ["Sources et interlocuteurs difficiles à identifier", "Service ingéré, lineage de 10 traitements, propriétaire et domaine pour 13 tables sur 13", "Figures 2, 3 et 6", "Oui"],
        ["Valeurs manquantes, formats incohérents", "8 + 9 règles, remédiation, quarantaine, seconde mesure", "Tableaux 12 à 17, figures 12 et 13", "Oui : complétude 100&nbsp;%"],
        ["Délai d'obtention du dictionnaire", "Toutes les colonnes décrites dans le catalogue, export automatique", "Figure 5, dictionnaire de données", "Oui : 168 sur 168"],
        ["Documentation incomplète et pas à jour", "Documentation en YAML sous Git, réappliquée par script", "<code>config/catalogue/</code>", "Oui"],
        ["Documentation sans définition métier", "18 termes approuvés, rattachés aux colonnes", "Tableau 8, figures 7 et 8", "Oui : 168 colonnes sur 168"],
        ["Données à anonymiser pour le prestataire", "Tags 09-08 et 05-20, vue pseudonymisée, 6 tests", "Tableaux 9 à 11, figures 9 à 11", "En partie : validation DPO, RSSI et CNDP à obtenir"],
        ["Fraudes étiquetées sur 24 mois", "Fraudes avérées rapprochées des transactions", "<code>fraude.fraudes_averees</code>", "Oui : 24 mois, 111 fraudes"],
    ]
    return f"""
<section>
{section(9, "Matrice de traçabilité")}
<p>Ce tableau reprend chaque difficulté du retour d'expérience (cours p. 32) avec ce que le projet a fait pour la lever,
la preuve et le résultat obtenu par rapport au critère « fait » de la p. 33.</p>
{tableau(["Difficulté", "Ce que fait le projet", "Preuve dans ce rapport", "Critère atteint"], lignes,
         "Des difficultés du cours aux preuves.", [26, 32, 22, 20], "petit")}
</section>"""


def limites():
    return f"""
<section>
{section(10, "Limites et suites")}
<h2>Limites connues</h2>
<ul>
<li>Le k-anonymat de la vue du prestataire vaut 2 sur le couple ville et tranche d'âge : 8 combinaisons sur 72
regroupent moins de 5 clients. Avant d'ouvrir la vue, il faudrait regrouper les villes rares par région.</li>
<li>La règle de pseudonymisation est appliquée et testée, mais pas validée : il manque l'avis du DPO et du RSSI, et
l'autorisation de la CNDP pour le traitement du CIN.</li>
<li>Sur 587 dates mal formées, 291 ne sont rétablies qu'au jour près, parce que l'heure ou les secondes avaient disparu
dans le fichier source.</li>
<li>La détection automatique d'OpenMetadata ne reconnaît ni le CIN ni l'IBAN : elle ne peut pas remplacer la
classification manuelle.</li>
<li>L'interface d'OpenMetadata affiche « Rédigé par admin » sur les descriptions, car elle garde le premier auteur ; les
modifications suivantes ont été faites avec le compte Ilyas Ben Alla.</li>
<li>Les données sont fictives. Les défauts sont réalistes, mais leur fréquence est fixée par le générateur.</li>
</ul>

<h2>Suites proposées pour la phase 1</h2>
<ul>
<li>Faire corriger à la source les 360 lignes en quarantaine, en commençant par les 4 fraudes avérées
({mad(IMP['pertes_fraudes_en_quarantaine_mad'])}).</li>
<li>Déposer la demande d'autorisation auprès de la CNDP et faire valider la règle de pseudonymisation par le DPO et le
RSSI avant tout accès du prestataire.</li>
<li>Rejouer les contrôles à chaque chargement, par un ordonnanceur, et alerter le Data Steward quand le score passe sous
{SEUIL:.0f}&nbsp;%.</li>
<li>Ajouter les règles complémentaires au score une fois validées par le Data Owner, en particulier C4 (clé IBAN) et C1
(CIN vide).</li>
<li>Restreindre l'accès aux tables classées « secret » par des politiques d'accès dans OpenMetadata et dans la base.</li>
</ul>
</section>"""


def annexes():
    gl = "".join(f"<dt>{escape(t.get('nom_affiche', t['nom']))} <span class='id'>{t['id']}</span></dt>"
                 f"<dd>{escape(' '.join(t['definition'].split()))}</dd>" for t in GLOSSAIRE)
    structure = """config/catalogue/    descriptions, rôles, glossaire, classification, lineage (YAML)
config/qualite/      règles qualité et paramètres du score (YAML)
config/ingestion/    workflows d'ingestion OpenMetadata
data/raw/            fichiers générés, manifeste des défauts, classeur Excel
docker/              Docker Compose d'OpenMetadata 2.1.2 et de la base du projet
docs/                règle de pseudonymisation, dictionnaire, comparaison de classification
gx/                  configuration Great Expectations (suites, checkpoints, connexion OpenMetadata)
livrables/           captures, rapports HTML et PDF, présentation, Data Docs, score
notebooks/           notebook de contrôle qualité
scripts/             lancement complet, initialisation et ingestion OpenMetadata
sql/                 schémas, chargement, remédiation, vue prestataire, vue de contrôle
src/                 génération, catalogue, qualité, restitution, captures
tests/               générateur, pseudonymisation, score"""
    return f"""
<section>
<h1 class="sans-num" id="annexes">Annexes</h1>
<h2>A. Définitions du glossaire</h2>
<dl class="glossaire">{gl}</dl>
<h2>B. Reproduire le projet</h2>
<p>Il faut Docker (6&nbsp;Go de mémoire et 4 processeurs au moins), Python 3.12, Node.js et, sous Windows, Git Bash.</p>
<pre>cp .env.example .env        # renseigner POSTGRES_PASSWORD et PSEUDO_HMAC_KEY
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m playwright install chromium
bash scripts/tout_lancer.sh</pre>
<p>Le script démarre OpenMetadata et la base, génère et charge les données, corrige, pseudonymise, ingère et documente
le catalogue, exécute le notebook, puis produit les rapports, la présentation et les captures. Il se termine par les 19
tests automatiques.</p>
<h2>C. Organisation du dépôt</h2>
<pre>{escape(structure)}</pre>
</section>"""


# ---------------------------------------------------------------- styles et impression

def styles():
    return f"""
@font-face {{ font-family: "EB Garamond"; src: url(data:font/woff2;base64,{police('eb-garamond-latin.woff2')}) format("woff2"); font-weight: 400 800; }}
@font-face {{ font-family: "Public Sans"; src: url(data:font/woff2;base64,{police('public-sans-latin.woff2')}) format("woff2"); font-weight: 100 900; }}
:root {{ --encre: #1C1F24; --encre2: #4A4F57; --filet: #C9BFAC; --petrole: #1F4E5F; --brique: #8E2F22; --fond: #F6F2E9; }}
@page {{ size: A4; margin: 20mm 19mm 20mm 19mm; }}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ margin: 0; font-family: "Public Sans", Calibri, sans-serif; font-size: 9.6pt; line-height: 1.5; color: var(--encre); }}
section {{ break-before: page; }}
section.couverture {{ break-before: auto; }}
h1 {{ font-family: "EB Garamond", Cambria, serif; font-weight: 600; font-size: 23pt; line-height: 1.15; margin: 0 0 6mm;
     padding-bottom: 3mm; border-bottom: 1.2pt solid var(--encre); color: var(--encre); }}
h1 .num {{ color: var(--petrole); margin-right: 4mm; }}
h2 {{ font-family: "EB Garamond", Cambria, serif; font-weight: 600; font-size: 14.5pt; margin: 6mm 0 2mm; color: var(--petrole);
     break-after: avoid; }}
p {{ margin: 0 0 2.6mm; orphans: 3; widows: 3; }}
p.chapeau {{ font-size: 10.6pt; line-height: 1.55; }}
ul {{ margin: 0 0 3mm; padding-left: 5mm; }} li {{ margin-bottom: 1.6mm; }}
code {{ font-family: Consolas, "Cascadia Mono", monospace; font-size: 8.4pt; color: #24323A; background: #EFEAE0; padding: 0 2px; border-radius: 2px; }}
pre {{ font-family: Consolas, "Cascadia Mono", monospace; font-size: 8pt; background: #F3EFE6; border-left: 2pt solid var(--petrole);
      padding: 3mm 4mm; white-space: pre-wrap; break-inside: avoid; }}
table {{ width: 100%; border-collapse: collapse; margin: 3mm 0 5mm; font-size: 8.4pt; line-height: 1.38; table-layout: fixed; }}
caption {{ caption-side: top; text-align: left; font-size: 8.4pt; color: var(--encre2); font-style: italic; padding-bottom: 1.5mm; }}
thead th {{ text-align: left; font-weight: 600; border-top: 1pt solid var(--encre); border-bottom: 0.6pt solid var(--encre); padding: 1.6mm 2mm; vertical-align: bottom; }}
td {{ padding: 1.5mm 2mm; border-bottom: 0.4pt solid var(--filet); vertical-align: top; overflow-wrap: anywhere; }}
tr {{ break-inside: avoid; }}
tbody tr:last-child td {{ border-bottom: 1pt solid var(--encre); }}
table.petit {{ font-size: 7.8pt; }}
td.d, th.d {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.garder {{ break-inside: avoid; }}
figure {{ margin: 4mm 0 6mm; break-inside: avoid; }}
figure img {{ width: 100%; border: 0.5pt solid var(--filet); display: block; }}
figcaption {{ font-size: 8.2pt; color: var(--encre2); font-style: italic; margin-top: 1.6mm; }}
svg.schema {{ width: 100%; height: auto; }}
svg .boite {{ fill: #FBF8F2; stroke: var(--petrole); stroke-width: 1; }}
svg .t1 {{ font-family: "Public Sans", sans-serif; font-size: 10.5px; font-weight: 600; fill: var(--encre); }}
svg .t2 {{ font-family: "Public Sans", sans-serif; font-size: 8.6px; fill: var(--encre2); }}
svg .fl {{ stroke: #5A5F66; stroke-width: 1; }}
.couverture {{ height: 257mm; display: flex; flex-direction: column; padding-top: 8mm; }}
.couverture .ecole {{ font-size: 10pt; letter-spacing: 0.02em; color: var(--encre2); margin: 0; text-align: left; }}
.couverture .cours {{ font-size: 10pt; color: var(--encre2); margin: 1mm 0 0; text-align: left; }}
.couverture .titre-bloc {{ margin-top: 62mm; border-top: 2pt solid var(--encre); padding-top: 8mm; }}
.couverture h1.titre {{ font-size: 36pt; line-height: 1.08; border: 0; padding: 0; margin: 0 0 6mm; }}
.couverture .sous-titre {{ font-size: 12.5pt; line-height: 1.45; color: var(--encre2); text-align: left; max-width: 150mm; }}
.couverture .fiche {{ margin-top: auto; width: 125mm; font-size: 9pt; }}
.couverture .fiche th {{ text-align: left; font-weight: 600; width: 22mm; padding: 1.4mm 0; border-bottom: 0.4pt solid var(--filet); vertical-align: top; }}
.couverture .fiche td {{ padding: 1.4mm 0; }}
.couverture .fiche tr:last-child td, .couverture .fiche tr:last-child th {{ border-bottom: 1pt solid var(--encre); }}
.sommaire ol {{ list-style: none; padding: 0; margin: 4mm 0; font-size: 11.5pt; }}
.sommaire li {{ display: flex; align-items: baseline; padding: 2.6mm 0; border-bottom: 0.4pt solid var(--filet); margin: 0; }}
.sommaire .n {{ width: 10mm; color: var(--petrole); font-family: "EB Garamond", serif; font-weight: 600; font-size: 13pt; }}
.sommaire .t {{ flex: 1; }}
.sommaire .p {{ font-variant-numeric: tabular-nums; color: var(--encre2); }}
dl.glossaire {{ margin: 0; font-size: 8.8pt; }}
dl.glossaire dt {{ font-weight: 600; margin-top: 2.4mm; break-after: avoid; }}
dl.glossaire dt .id {{ font-weight: 400; color: var(--encre2); font-size: 8pt; margin-left: 1.5mm; }}
dl.glossaire dd {{ margin: 0.6mm 0 0 0; text-align: justify; }}
"""


def document(corps):
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="author" content="Ilyas Ben Alla">'
            f"<title>Gouvernance des données du cas fraude</title><style>{styles()}</style></head><body>{corps}</body></html>")


PIED = ('<div style="width:100%;font-family:Calibri,Arial,sans-serif;font-size:7.5pt;color:#6B6F75;padding:0 19mm;'
        'display:flex;justify-content:space-between;"><span>Gouvernance des données du cas fraude · Ilyas Ben Alla</span>'
        '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')


def imprimer(navigateur, html, chemin, pied):
    with tempfile.TemporaryDirectory() as tmp:
        fichier = Path(tmp) / "rapport.html"
        fichier.write_text(html, encoding="utf-8")
        page = navigateur.new_page()
        page.goto(fichier.as_uri(), wait_until="load")
        page.wait_for_timeout(300)
        options = {"path": str(chemin), "format": "A4", "print_background": True, "prefer_css_page_size": True}
        if pied:
            options.update(display_header_footer=True, header_template="<span></span>", footer_template=PIED)
        page.pdf(**options)
        page.close()


def trouver_pages(chemin_pdf):
    """Page (numérotation du corps) où commence chaque section, en cherchant son titre après le sommaire."""
    textes = [re.sub(r"\s+", " ", p.extract_text() or "") for p in PdfReader(str(chemin_pdf)).pages]
    pages, debut = {"syn": 2}, 2
    for n, titre in SECTIONS + [("", "Annexes A. Définitions")]:
        motif = re.compile(rf"{n}\s*{re.escape(titre[:18])}")
        for i in range(debut, len(textes)):
            if motif.search(textes[i]):
                pages[n or "ann"], debut = i + 1, i + 1
                break
    return pages


def main():
    corps = "".join(["{{SOMMAIRE}}", synthese(), contexte(), demarche(), donnees(), etape1(), etape2(),
                     etape3(), etape4(), etape5(), tracabilite(), limites(), annexes()])
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        navigateur = p.chromium.launch()
        brouillon = Path(tmp) / "corps.pdf"
        html = document(corps.replace("{{SOMMAIRE}}", sommaire()))
        imprimer(navigateur, re.sub(r"\{\{page_s\w+\}\}", "00", html), brouillon, True)
        pages = trouver_pages(brouillon)
        manquantes = [n for n in [n for n, _ in SECTIONS] + ["ann"] if n not in pages]
        if manquantes:
            raise SystemExit(f"sections introuvables dans le PDF : {manquantes}")
        html_final = html
        for n, page in pages.items():
            html_final = html_final.replace(f"{{{{page_s{n}}}}}", str(page))
        corps_pdf = Path(tmp) / "corps_final.pdf"
        imprimer(navigateur, html_final, corps_pdf, True)
        couverture_pdf = Path(tmp) / "couverture.pdf"
        imprimer(navigateur, document(couverture()), couverture_pdf, False)
        navigateur.close()

        sortie = PdfWriter()
        for source in (couverture_pdf, corps_pdf):
            for page in PdfReader(str(source)).pages:
                sortie.add_page(page)
        sortie.add_metadata({"/Title": "Gouvernance des données du cas fraude aux paiements", "/Author": "Ilyas Ben Alla",
                             "/Subject": "Rapport de projet, gouvernance des données et qualité (OpenMetadata, Great Expectations)",
                             "/Creator": "Ilyas Ben Alla", "/Producer": "Ilyas Ben Alla"})
        with open(SORTIE, "wb") as f:
            sortie.write(f)
    print(f"{SORTIE.relative_to(RACINE)} écrit : {len(PdfReader(str(SORTIE)).pages)} pages, sommaire {pages}")


if __name__ == "__main__":
    main()
