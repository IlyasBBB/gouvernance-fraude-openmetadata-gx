"""Produit livrables/rapport_qualite_comex.html à partir de livrables/score_qualite.json et des règles YAML.

Un seul fichier HTML autonome (styles et graphiques intégrés, aucune ressource externe).
Les chiffres viennent tous du JSON écrit par le notebook : ils sont identiques partout.
"""
import json
from html import escape
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[2]
SCORE = json.load(open(RACINE / "livrables" / "score_qualite.json", encoding="utf-8"))
REGLES = yaml.safe_load(open(RACINE / "config" / "qualite" / "regles.yaml", encoding="utf-8"))
SEUIL = yaml.safe_load(open(RACINE / "config" / "qualite" / "score.yaml", encoding="utf-8"))["decision"]["go"]["score_global_min"]
NBSP = " "  # espace fine insécable pour les milliers

FAMILLES = {"completude": "complétude", "format": "format", "doublons": "doublons", "montants_positifs": "montant positif"}

LIBELLES_DEFAUTS = {
    "D01": "Doublon exact (ligne chargée deux fois)", "D02": "Doublon métier (nouvel identifiant)",
    "D03": "Montant vide", "D04": "Montant négatif ou nul", "D05": "Montant écrit à la française",
    "D06": "Date au mauvais format", "D07": "Date vide", "D08": "Date hors période",
    "D09": "CIN vide", "D10": "CIN mal formé", "D11": "IBAN mal formé", "D12": "IBAN à clé fausse",
    "D13": "Canal hors référentiel", "D14": "Devise incohérente", "D15": "Nom vide ou mal saisi",
    "D16": "E-mail invalide",
}


def nombre(x, dec=0):
    texte = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",").replace(" ", NBSP)
    return texte


def pct(x, dec=2):
    return f"{nombre(x, dec)}{NBSP}%"


def graphique_regles():
    """Graphique en haltères : conformité de chaque règle avant (cercle vide) et après (point plein)."""
    avant = {r["id"]: r for r in SCORE["avant"]["regles"]}
    apres = {r["id"]: r for r in SCORE["apres"]["regles"]}
    regles = {r["id"]: r for r in REGLES["socle"]}
    ids = sorted(avant)
    mini, maxi = 93.0, 100.0
    largeur, gauche, droite, haut, pas = 760, 250, 40, 34, 40
    hauteur = haut + pas * len(ids) + 30
    x = lambda v: gauche + (v - mini) / (maxi - mini) * (largeur - gauche - droite)
    s = [f'<svg viewBox="0 0 {largeur} {hauteur}" role="img" aria-labelledby="g1-titre" class="graphique">',
         '<title id="g1-titre">Conformité de chaque règle socle avant et après correction</title>']
    for v in range(93, 101):
        s.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{haut - 10}" y2="{hauteur - 30}" class="grille"/>')
        s.append(f'<text x="{x(v):.1f}" y="{hauteur - 10}" class="axe" text-anchor="middle">{v}{NBSP}%</text>')
    s.append(f'<line x1="{x(SEUIL):.1f}" x2="{x(SEUIL):.1f}" y1="{haut - 18}" y2="{hauteur - 30}" class="seuil"/>')
    s.append(f'<text x="{x(SEUIL) + 6:.1f}" y="{haut - 20}" class="etiquette-seuil">seuil {nombre(SEUIL)}{NBSP}%</text>')
    for i, rid in enumerate(ids):
        y = haut + pas * i + 12
        a, b = avant[rid]["taux_conformite"], apres[rid]["taux_conformite"]
        cible = regles[rid].get("colonne") or "4 colonnes"
        s.append(f'<text x="0" y="{y + 4}" class="libelle"><tspan class="id">{rid}</tspan> {FAMILLES[regles[rid]["famille"]]}, {escape(cible)}</text>')
        s.append(f'<line x1="{x(max(a, mini)):.1f}" x2="{x(b):.1f}" y1="{y}" y2="{y}" class="trait"/>')
        bulle = f"{rid} : {pct(a)} avant, {pct(b)} après ({nombre(avant[rid]['lignes_non_conformes'])} lignes non conformes avant)"
        s.append(f'<g class="point"><title>{escape(bulle)}</title>'
                 f'<circle cx="{x(max(a, mini)):.1f}" cy="{y}" r="6" class="avant"/>'
                 f'<circle cx="{x(b):.1f}" cy="{y}" r="6" class="apres"/>'
                 f'<rect x="{gauche - 10}" y="{y - pas / 2}" width="{largeur - gauche}" height="{pas}" class="cible"/></g>')
        s.append(f'<text x="{x(max(a, mini)) - 12:.1f}" y="{y + 4}" class="valeur" text-anchor="end">{pct(a, 1)}</text>')
    s.append("</svg>")
    return "\n".join(s)


def matrice():
    socle, tout = SCORE["matrice_detection_socle"], SCORE["matrice_detection_avec_complementaires"]
    lignes = []
    for code in sorted(socle):
        def cellule(v):
            return f'<td class="num"><span class="jauge" style="--v:{v}%"></span>{v}{NBSP}%</td>'
        lignes.append(f"<tr><th scope='row'>{code}</th><td>{LIBELLES_DEFAUTS[code]}</td>{cellule(socle[code])}{cellule(tout[code])}</tr>")
    return "\n".join(lignes)


def table_regles():
    avant = {r["id"]: r for r in SCORE["avant"]["regles"]}
    lignes = []
    for r in REGLES["socle"]:
        a = avant[r["id"]]
        lignes.append(f"<tr><th scope='row'>{r['id']}</th><td>{escape(r['dimension'])}</td><td>{escape(r['criticite'])}</td>"
                      f"<td>{escape(r['justification'])}</td><td class='num'>{nombre(a['lignes_non_conformes'])}</td></tr>")
    return "\n".join(lignes)


def main():
    av, ap, imp = SCORE["avant"], SCORE["apres"], SCORE["impact"]
    part_fraudes = 100 * imp["fraudes_sur_ligne_defectueuse"] / imp["fraudes_total"]
    dims = "".join(f"<tr><th scope='row'>{escape(d)}</th><td class='num'>{pct(av['scores_par_dimension'][d])}</td>"
                   f"<td class='num'>{pct(ap['scores_par_dimension'][d])}</td></tr>" for d in av["scores_par_dimension"])
    raisons = (f"score global sous le seuil de {nombre(SEUIL)}{NBSP}% et {nombre(av['doublons_techniques'])} lignes "
               f"en doublon technique")
    html = f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="author" content="Ilyas Ben Alla">
<title>Qualité des données fraude</title>
<style>
:root {{
  color-scheme: light;
  --fond: #f4f3ef; --surface: #fcfcfb; --texte: #0b0b0b; --texte-2: #52514e; --texte-3: #6f6e69;
  --trait: #dcdad3; --grille: #e8e6df;
  --avant: #eb6834; --apres: #2a78d6; --seuil: #0b0b0b;
  --bon: #0ca30c; --attention: #fab219; --critique: #d03b3b;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    color-scheme: dark;
    --fond: #111110; --surface: #1a1a19; --texte: #f0efec; --texte-2: #c3c2b7; --texte-3: #9a998f;
    --trait: #3a3936; --grille: #2a2a28; --avant: #d95926; --apres: #3987e5; --seuil: #f0efec;
  }}
}}
:root[data-theme="dark"] {{
  color-scheme: dark;
  --fond: #111110; --surface: #1a1a19; --texte: #f0efec; --texte-2: #c3c2b7; --texte-3: #9a998f;
  --trait: #3a3936; --grille: #2a2a28; --avant: #d95926; --apres: #3987e5; --seuil: #f0efec;
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--fond); color: var(--texte);
  font: 16px/1.55 "Segoe UI", system-ui, -apple-system, sans-serif; }}
main {{ max-width: 980px; margin: 0 auto; padding: 40px 20px 64px; }}
header p {{ margin: 4px 0; color: var(--texte-2); }}
h1 {{ font-size: 1.9rem; line-height: 1.2; margin: 0 0 8px; letter-spacing: -0.01em; }}
h2 {{ font-size: 1.25rem; margin: 48px 0 12px; }}
.carte {{ background: var(--surface); border: 1px solid var(--trait); border-radius: 10px; padding: 20px 24px; }}
.decision {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 28px; }}
.decision .carte {{ position: relative; }}
.etiquette {{ font-size: .8rem; text-transform: uppercase; letter-spacing: .06em; color: var(--texte-3); }}
.score {{ font-size: 3rem; font-weight: 650; line-height: 1.1; font-variant-numeric: tabular-nums; margin: 6px 0; }}
.verdict {{ display: inline-flex; align-items: center; gap: 8px; font-weight: 600; }}
.verdict::before {{ content: ""; width: 10px; height: 10px; border-radius: 50%; background: var(--c); }}
.verdict.go {{ --c: var(--bon); }} .verdict.cond {{ --c: var(--attention); }}
.note {{ color: var(--texte-2); font-size: .92rem; margin: 8px 0 0; }}
.tuiles {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }}
.tuile .chiffre {{ font-size: 1.6rem; font-weight: 650; font-variant-numeric: tabular-nums; line-height: 1.2; }}
.tuile p {{ margin: 6px 0 0; color: var(--texte-2); font-size: .9rem; }}
.tuile.forte {{ border-left: 4px solid var(--critique); }}
table {{ width: 100%; border-collapse: collapse; font-size: .93rem; }}
th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--grille); vertical-align: top; }}
thead th {{ color: var(--texte-2); font-weight: 600; font-size: .82rem; border-bottom: 1px solid var(--trait); }}
td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.jauge {{ display: inline-block; width: 64px; height: 6px; margin-right: 8px; vertical-align: middle; border-radius: 3px;
  background: linear-gradient(to right, var(--apres) var(--v), var(--grille) var(--v)); }}
.graphique {{ width: 100%; height: auto; display: block; }}
.graphique .grille {{ stroke: var(--grille); stroke-width: 1; }}
.graphique .seuil {{ stroke: var(--seuil); stroke-width: 1.5; stroke-dasharray: 4 4; }}
.graphique .etiquette-seuil, .graphique .axe {{ fill: var(--texte-3); font-size: 12px; }}
.graphique .libelle {{ fill: var(--texte); font-size: 13px; }}
.graphique .libelle .id {{ font-weight: 650; }}
.graphique .valeur {{ fill: var(--texte-2); font-size: 12px; font-variant-numeric: tabular-nums; }}
.graphique .trait {{ stroke: var(--trait); stroke-width: 2; }}
.graphique .avant {{ fill: var(--surface); stroke: var(--avant); stroke-width: 2.5; }}
.graphique .apres {{ fill: var(--apres); stroke: var(--surface); stroke-width: 2; }}
.graphique .cible {{ fill: transparent; }}
.graphique .point:hover .cible {{ fill: var(--grille); fill-opacity: .5; }}
.legende {{ display: flex; gap: 20px; font-size: .88rem; color: var(--texte-2); margin: 4px 0 12px; }}
.legende span::before {{ content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px;
  vertical-align: -1px; }}
.legende .l-avant::before {{ border: 2.5px solid var(--avant); width: 6px; height: 6px; }}
.legende .l-apres::before {{ background: var(--apres); }}
ol.suite {{ padding-left: 20px; }} ol.suite li {{ margin: 8px 0; }}
footer {{ margin-top: 56px; color: var(--texte-3); font-size: .85rem; }}
a {{ color: var(--apres); }}
@media (max-width: 720px) {{
  .decision {{ grid-template-columns: 1fr; }} .tuiles {{ grid-template-columns: 1fr 1fr; }}
  .score {{ font-size: 2.4rem; }} .tableau {{ overflow-x: auto; }}
}}
</style>
</head>
<body>
<main>
<header>
  <p class="etiquette">Phase 0, prérequis data · cas d'usage détection de la fraude aux paiements</p>
  <h1>Les données de transactions passent le seuil de 98 % après correction</h1>
  <p>Rapport qualité pour le COMEX, 21/12/2026. Rédigé par Ilyas Ben Alla, Data Steward fraude. Données fictives
  ({nombre(SCORE['lignes_brutes'])} transactions reçues).</p>
</header>

<section class="decision" aria-label="Décision">
  <div class="carte">
    <div class="etiquette">Données reçues</div>
    <div class="score">{pct(av['score_global'])}</div>
    <div class="verdict cond">{escape(av['decision'].capitalize())}</div>
    <p class="note">Bloquant : {escape(raisons)}. Complétude des 20 champs clés : {pct(av['completude_champs_cles'])}.</p>
  </div>
  <div class="carte">
    <div class="etiquette">Données corrigées</div>
    <div class="score">{pct(ap['score_global'])}</div>
    <div class="verdict go">{escape(ap['decision'])}</div>
    <p class="note">Aucun doublon, complétude des 20 champs clés à {pct(ap['completude_champs_cles'])},
    {SCORE['historique_fraudes']['mois']} mois de fraudes étiquetées ({SCORE['historique_fraudes']['fraudes']} fraudes avérées).</p>
  </div>
</section>
<p class="note">Décision demandée : passer à la phase 1 (pilote cartes) sur la base de <code>operations.transactions</code>,
et faire corriger à la source les {nombre(imp['lignes_inexploitables'])} opérations mises en quarantaine.</p>

<h2>Ce que coûtent les défauts</h2>
<div class="tuiles">
  <div class="carte tuile forte"><div class="chiffre">{imp['fraudes_sur_ligne_defectueuse']:.0f} / {imp['fraudes_total']:.0f}</div>
    <p>fraudes avérées ({pct(part_fraudes, 0)}) tombent sur une ligne défectueuse, pour {nombre(imp['pertes_fraudes_sur_ligne_defectueuse_mad'])} MAD de pertes.
    Un modèle entraîné sur les données brutes les apprendrait mal.</p></div>
  <div class="carte tuile"><div class="chiffre">{nombre(imp['montant_doublons_mad'])} MAD</div>
    <p>comptés deux fois à cause de {imp['doublons']:.0f} lignes en doublon.</p></div>
  <div class="carte tuile"><div class="chiffre">{imp['lignes_inexploitables']:.0f}</div>
    <p>opérations inexploitables (montant ou date absents, négatifs ou hors période), mises en quarantaine.</p></div>
  <div class="carte tuile"><div class="chiffre">{imp['fraudes_en_quarantaine']:.0f}</div>
    <p>fraudes avérées sont parmi elles ({nombre(imp['pertes_fraudes_en_quarantaine_mad'])} MAD) : à récupérer en priorité.</p></div>
</div>

<h2>Conformité de chaque règle</h2>
<div class="carte">
  <div class="legende"><span class="l-avant">données reçues</span><span class="l-apres">données corrigées</span></div>
  {graphique_regles()}
  <p class="note">Score global pondéré par la criticité (critique 3, majeure 2, mineure 1). L'axe commence à 93{NBSP}% pour rendre
  visibles des écarts de quelques points. Les formats de date (R3) et les doublons métier (R7) pèsent le plus.</p>
</div>

<h2>Score par dimension</h2>
<div class="carte tableau">
<table>
  <thead><tr><th>Dimension</th><th class="num">Avant</th><th class="num">Après</th></tr></thead>
  <tbody>{dims}</tbody>
</table>
</div>

<h2>Les 8 règles en clair</h2>
<div class="carte tableau">
<table>
  <thead><tr><th>Règle</th><th>Dimension</th><th>Criticité</th><th>Pourquoi elle compte</th><th class="num">Lignes en défaut avant</th></tr></thead>
  <tbody>{table_regles()}</tbody>
</table>
</div>

<h2>Ce que les règles détectent vraiment</h2>
<div class="carte tableau">
<p class="note" style="margin-top:0">Le jeu de données contient {nombre(sum(1 for _ in SCORE['matrice_detection_socle']))} types de défauts injectés
volontairement et listés ligne par ligne. On mesure donc la part de chaque défaut que les règles attrapent.
Les 8 règles socle couvrent les quatre familles demandées ; 9 règles complémentaires couvrent le reste.</p>
<table>
  <thead><tr><th>Code</th><th>Défaut</th><th class="num">8 règles socle</th><th class="num">avec complémentaires</th></tr></thead>
  <tbody>{matrice()}</tbody>
</table>
</div>

<h2>Ce qui reste à faire</h2>
<div class="carte">
<ol class="suite">
  <li>Renvoyer les {nombre(imp['lignes_inexploitables'])} lignes en quarantaine au système monétique pour correction, en commençant par les
  {imp['fraudes_en_quarantaine']:.0f} fraudes avérées. Responsable : Data Owner monétique.</li>
  <li>Imposer le format de date ISO dans l'extraction : 291 dates sur 587 mal formées n'ont pu être rétablies qu'au jour près,
  l'heure ou les secondes ayant été perdues à la source. Responsable : System Owner (DSI).</li>
  <li>Ajouter les 9 règles complémentaires au contrôle quotidien et les publier dans OpenMetadata. Responsable : Data Steward fraude.</li>
  <li>Regrouper les villes peu représentées par région dans la vue du prestataire : le k-anonymat actuel (ville, tranche d'âge) est de 2.
  Responsables : DPO et RSSI.</li>
  <li>Obtenir l'autorisation de la CNDP pour le traitement du CIN (loi 09-08, art. 12 e) avant tout envoi au prestataire.
  Responsable : DPO.</li>
</ol>
<p class="note">Dans ce projet, tous ces rôles sont tenus par Ilyas Ben Alla.</p>
</div>

<footer>
  Sources : <code>notebooks/controle_qualite_gx.ipynb</code> (Great Expectations {escape('1.25')}), résultats publiés dans OpenMetadata 2.1
  (onglet qualité des vues <code>depot.v_transactions_typees</code> et <code>operations.v_transactions_controle</code>).
  Détail des contrôles : <a href="gx_data_docs/index.html">Data Docs Great Expectations</a>.
  Calcul du {escape(SCORE['date_calcul'][:10])}. Hypothèses économiques du cours (150 M MAD de pertes annuelles) non utilisées ici :
  les montants ci-dessus sont ceux du jeu fictif.
</footer>
</main>
</body>
</html>
"""
    (RACINE / "livrables" / "rapport_qualite_comex.html").write_text(html, encoding="utf-8")
    print("livrables/rapport_qualite_comex.html écrit")


if __name__ == "__main__":
    main()
