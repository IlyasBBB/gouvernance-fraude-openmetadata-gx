"""Produit livrables/rapport_qualite_comex.html à partir de livrables/score_qualite.json et des règles YAML.

Un seul fichier HTML autonome : styles, graphiques et polices (EB Garamond, Public Sans, licence OFL) intégrés,
aucune ressource externe. Les chiffres viennent tous du JSON écrit par le notebook : ils sont identiques partout.
Mise en page de note au COMEX : papier crème, filets fins, un seul accent (pétrole) pour les données corrigées.
"""
import base64
import json
from html import escape
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[2]
SCORE = json.load(open(RACINE / "livrables" / "score_qualite.json", encoding="utf-8"))
REGLES = yaml.safe_load(open(RACINE / "config" / "qualite" / "regles.yaml", encoding="utf-8"))
SEUIL = yaml.safe_load(open(RACINE / "config" / "qualite" / "score.yaml", encoding="utf-8"))["decision"]["go"]["score_global_min"]
POLICES = Path(__file__).resolve().parent / "polices"
NBSP = " "  # espace fine insécable pour les milliers

LIBELLES_REGLES = {
    "R1": "Montant renseigné", "R2": "Date renseignée", "R3": "Date au format AAAA-MM-JJ HH:MM:SS",
    "R4": "CIN bien formé", "R5": "IBAN marocain bien formé", "R6": "Identifiant unique",
    "R7": "Même opération jamais chargée deux fois", "R8": "Montant strictement positif",
}
LIBELLES_DEFAUTS = {
    "D01": "Doublon exact (ligne chargée deux fois)", "D02": "Doublon métier (nouvel identifiant)",
    "D03": "Montant vide", "D04": "Montant négatif ou nul", "D05": "Montant écrit à la française",
    "D06": "Date au mauvais format", "D07": "Date vide", "D08": "Date hors période",
    "D09": "CIN vide", "D10": "CIN mal formé", "D11": "IBAN mal formé", "D12": "IBAN à clé fausse",
    "D13": "Canal hors référentiel", "D14": "Devise incohérente", "D15": "Nom vide ou mal saisi",
    "D16": "E-mail invalide",
}


def nombre(x, dec=0):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",").replace(" ", NBSP)


def pct(x, dec=2):
    return f"{nombre(x, dec)}{NBSP}%"


def police(fichier):
    return base64.b64encode((POLICES / fichier).read_bytes()).decode()


def graphique_regles():
    """Haltères : conformité de chaque règle à la réception (cercle vide) et après correction (point plein)."""
    avant = {r["id"]: r for r in SCORE["avant"]["regles"]}
    apres = {r["id"]: r for r in SCORE["apres"]["regles"]}
    ids = sorted(avant)
    mini, maxi = 93.0, 100.0
    largeur, gauche, droite, haut, pas = 880, 300, 24, 40, 44
    hauteur = haut + pas * len(ids) + 34
    x = lambda v: gauche + (v - mini) / (maxi - mini) * (largeur - gauche - droite)
    s = [f'<svg viewBox="0 0 {largeur} {hauteur}" role="img" aria-labelledby="g1" class="graphique">',
         '<title id="g1">Conformité de chaque règle socle à la réception et après correction</title>']
    for v in range(93, 101):
        s.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{haut - 12}" y2="{hauteur - 34}" class="grille"/>')
        s.append(f'<text x="{x(v):.1f}" y="{hauteur - 12}" class="axe" text-anchor="middle">{v}{NBSP}%</text>')
    s.append(f'<line x1="{x(SEUIL):.1f}" x2="{x(SEUIL):.1f}" y1="{haut - 22}" y2="{hauteur - 34}" class="seuil"/>')
    s.append(f'<text x="{x(SEUIL) - 6:.1f}" y="{haut - 26}" class="etiquette-seuil" text-anchor="end">seuil {nombre(SEUIL)}{NBSP}%</text>')
    for i, rid in enumerate(ids):
        y = haut + pas * i + 14
        a, b = avant[rid]["taux_conformite"], apres[rid]["taux_conformite"]
        bulle = f"{rid} : {pct(a)} à la réception, {pct(b)} après correction ({nombre(avant[rid]['lignes_non_conformes'])} lignes en défaut)"
        s.append(f'<g class="ligne"><title>{escape(bulle)}</title>'
                 f'<rect x="0" y="{y - pas / 2}" width="{largeur}" height="{pas}" class="zone"/>'
                 f'<text x="0" y="{y + 5}" class="libelle"><tspan class="id">{rid}</tspan> {escape(LIBELLES_REGLES[rid])}</text>'
                 f'<line x1="{x(a):.1f}" x2="{x(b):.1f}" y1="{y}" y2="{y}" class="trait"/>'
                 f'<circle cx="{x(a):.1f}" cy="{y}" r="6.5" class="avant"/>'
                 f'<circle cx="{x(b):.1f}" cy="{y}" r="6.5" class="apres"/>'
                 f'<text x="{x(a) - 13:.1f}" y="{y + 5}" class="valeur" text-anchor="end">{pct(a, 1)}</text></g>')
    s.append("</svg>")
    return "\n".join(s)


def matrice():
    socle, tout = SCORE["matrice_detection_socle"], SCORE["matrice_detection_avec_complementaires"]
    lignes = []
    for code in sorted(socle):
        cellule = lambda v: f'<td class="num"><span class="jauge" style="--v:{v}%"></span>{v}{NBSP}%</td>'
        lignes.append(f"<tr><th scope='row'>{code}</th><td>{LIBELLES_DEFAUTS[code]}</td>{cellule(socle[code])}{cellule(tout[code])}</tr>")
    return "\n".join(lignes)


def table_regles():
    avant = {r["id"]: r for r in SCORE["avant"]["regles"]}
    return "\n".join(
        f"<tr><th scope='row'>{r['id']}</th><td>{escape(r['justification'])}</td><td>{escape(r['dimension'])}</td>"
        f"<td>{escape(r['criticite'])}</td><td class='num'>{nombre(avant[r['id']]['lignes_non_conformes'])}</td></tr>"
        for r in REGLES["socle"])


def main():
    av, ap, imp = SCORE["avant"], SCORE["apres"], SCORE["impact"]
    part_fraudes = 100 * imp["fraudes_sur_ligne_defectueuse"] / imp["fraudes_total"]
    dims = "".join(f"<tr><th scope='row'>{escape(d)}</th><td class='num'>{pct(av['scores_par_dimension'][d])}</td>"
                   f"<td class='num apres-txt'>{pct(ap['scores_par_dimension'][d])}</td></tr>" for d in av["scores_par_dimension"])
    html = f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="author" content="Ilyas Ben Alla">
<title>Qualité des données fraude</title>
<style>
@font-face {{ font-family: "EB Garamond"; font-weight: 400 800; font-display: swap;
  src: url(data:font/woff2;base64,{police("eb-garamond-latin.woff2")}) format("woff2"); }}
@font-face {{ font-family: "Public Sans"; font-weight: 100 900; font-display: swap;
  src: url(data:font/woff2;base64,{police("public-sans-latin.woff2")}) format("woff2"); }}
:root {{
  color-scheme: light;
  --papier: #F6F2E9; --papier-2: #EDE7DA; --encre: #1C1F24; --encre-2: #4B4F57; --encre-3: #6B6E74;
  --filet: #C9BFAC; --petrole: #1F4E5F; --brique: #8E2F22; --vert: #2F6B3F; --ambre: #8A5A00;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    color-scheme: dark;
    --papier: #191C21; --papier-2: #22262C; --encre: #ECE6D9; --encre-2: #BDB6A8; --encre-3: #9A948A;
    --filet: #3E434B; --petrole: #7FB3C6; --brique: #E08A78; --vert: #8FC79C; --ambre: #E0B45C;
  }}
}}
:root[data-theme="dark"] {{
  color-scheme: dark;
  --papier: #191C21; --papier-2: #22262C; --encre: #ECE6D9; --encre-2: #BDB6A8; --encre-3: #9A948A;
  --filet: #3E434B; --petrole: #7FB3C6; --brique: #E08A78; --vert: #8FC79C; --ambre: #E0B45C;
}}
* {{ box-sizing: border-box; }}
html {{ background: var(--papier); }}
body {{ margin: 0; background: var(--papier); color: var(--encre);
  font: 17px/1.6 "Public Sans", "Segoe UI", system-ui, sans-serif; font-variant-numeric: tabular-nums; }}
::selection {{ background: var(--petrole); color: var(--papier); }}
main {{ max-width: 1000px; margin: 0 auto; padding: 32px 24px 80px; }}
.entete {{ display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; padding-bottom: 14px;
  border-bottom: 2px solid var(--encre); font-size: .88rem; color: var(--encre-2); }}
h1, h2 {{ font-family: "EB Garamond", Georgia, serif; font-weight: 600; margin: 0; text-wrap: balance; }}
h1 {{ font-size: clamp(2.3rem, 5vw, 3.6rem); line-height: 1.05; letter-spacing: -.01em; margin: 56px 0 20px; max-width: 18ch; }}
h2 {{ font-size: 1.85rem; line-height: 1.15; margin: 72px 0 8px; }}
.chapeau {{ font-size: 1.15rem; color: var(--encre-2); max-width: 62ch; margin: 0; }}
.sous-titre {{ color: var(--encre-2); max-width: 66ch; margin: 0 0 24px; }}
p {{ max-width: 68ch; }}
.chiffres {{ display: grid; grid-template-columns: repeat(4, 1fr); border-top: 2px solid var(--encre); margin-top: 40px; }}
.chiffre {{ padding: 20px 20px 4px 0; }}
.chiffre + .chiffre {{ border-left: 1px solid var(--filet); padding-left: 20px; }}
.valeur {{ font-family: "EB Garamond", Georgia, serif; font-weight: 600; font-size: 3.1rem; line-height: 1; color: var(--petrole); }}
.avant-txt {{ font-size: .92rem; color: var(--encre-2); margin: 8px 0 4px; }}
.libelle {{ font-size: .92rem; margin: 0; }}
.decision {{ margin-top: 32px; padding: 20px 0; border-top: 1px solid var(--filet); border-bottom: 1px solid var(--filet);
  display: grid; grid-template-columns: 150px 1fr; gap: 8px 24px; align-items: baseline; }}
.decision .mot {{ font-family: "EB Garamond", Georgia, serif; font-size: 2rem; font-weight: 700; color: var(--vert); }}
.decision .mot.cond {{ color: var(--ambre); font-size: 1.25rem; }}
.decision p {{ margin: 0; }}
.impact {{ display: grid; grid-template-columns: 1.2fr 1fr; gap: 40px; border-top: 2px solid var(--encre); padding-top: 24px; margin-top: 24px; }}
.impact .fort {{ font-family: "EB Garamond", Georgia, serif; font-weight: 600; font-size: clamp(4rem, 11vw, 6.5rem); line-height: .95; color: var(--brique); }}
.impact ul {{ list-style: none; margin: 0; padding: 0; }}
.impact li {{ padding: 12px 0; border-bottom: 1px solid var(--filet); }}
.impact li:first-child {{ padding-top: 0; }}
.impact li b {{ font-family: "EB Garamond", Georgia, serif; font-size: 1.6rem; font-weight: 600; display: block; line-height: 1.1; }}
.tableau {{ overflow-x: auto; }}
table {{ width: 100%; border-collapse: collapse; font-size: .93rem; margin-top: 16px; }}
th, td {{ text-align: left; padding: 9px 12px 9px 0; border-bottom: 1px solid var(--filet); vertical-align: top; }}
thead th {{ font-weight: 600; font-size: .82rem; color: var(--encre-2); border-bottom: 2px solid var(--encre); }}
tbody th {{ font-weight: 600; white-space: nowrap; }}
td.num, th.num {{ text-align: right; white-space: nowrap; padding-right: 0; }}
.apres-txt {{ color: var(--petrole); font-weight: 600; }}
.jauge {{ display: inline-block; width: 64px; height: 6px; margin-right: 10px; vertical-align: middle;
  background: linear-gradient(to right, var(--petrole) var(--v), var(--papier-2) var(--v)); }}
.graphique {{ width: 100%; height: auto; display: block; margin-top: 12px; }}
.graphique .grille {{ stroke: var(--filet); stroke-width: 1; }}
.graphique .seuil {{ stroke: var(--encre); stroke-width: 1.5; stroke-dasharray: 5 4; }}
.graphique .etiquette-seuil, .graphique .axe {{ fill: var(--encre-3); font-size: 13px; font-family: "Public Sans", sans-serif; }}
.graphique .libelle {{ fill: var(--encre); font-size: 14px; font-family: "Public Sans", sans-serif; }}
.graphique .libelle .id {{ font-weight: 700; }}
.graphique .valeur {{ fill: var(--encre-2); font-size: 13px; font-family: "Public Sans", sans-serif; }}
.graphique .trait {{ stroke: var(--filet); stroke-width: 2; }}
.graphique .avant {{ fill: var(--papier); stroke: var(--encre-2); stroke-width: 2; }}
.graphique .apres {{ fill: var(--petrole); stroke: var(--papier); stroke-width: 2; }}
.graphique .zone {{ fill: transparent; }}
.graphique .ligne:hover .zone {{ fill: var(--papier-2); }}
.cle {{ display: flex; gap: 24px; font-size: .88rem; color: var(--encre-2); margin-top: 12px; }}
.cle span::before {{ content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; vertical-align: -1px; }}
.cle .k-avant::before {{ border: 2px solid var(--encre-2); width: 6px; height: 6px; }}
.cle .k-apres::before {{ background: var(--petrole); }}
ol.suite {{ margin: 16px 0 0; padding: 0; list-style: none; counter-reset: a; }}
ol.suite li {{ counter-increment: a; display: grid; grid-template-columns: 2rem 1fr 13rem; gap: 12px; padding: 12px 0; border-bottom: 1px solid var(--filet); }}
ol.suite li::before {{ content: counter(a); font-family: "EB Garamond", Georgia, serif; font-weight: 600; font-size: 1.2rem; }}
ol.suite .qui {{ color: var(--encre-2); font-size: .9rem; }}
.note {{ font-size: .88rem; color: var(--encre-2); }}
footer {{ margin-top: 72px; padding-top: 14px; border-top: 2px solid var(--encre); color: var(--encre-2); font-size: .85rem; }}
footer p {{ max-width: none; }}
a {{ color: var(--petrole); text-underline-offset: 3px; }}
a:focus-visible {{ outline: 2px solid var(--petrole); outline-offset: 2px; }}
@media (max-width: 720px) {{
  .chiffres {{ grid-template-columns: 1fr 1fr; }}
  .chiffre:nth-child(3) {{ border-left: 0; padding-left: 0; }}
  .chiffre:nth-child(n+3) {{ border-top: 1px solid var(--filet); }}
  .impact {{ grid-template-columns: 1fr; }}
  .decision {{ grid-template-columns: 1fr; }}
  ol.suite li {{ grid-template-columns: 2rem 1fr; }}
  ol.suite .qui {{ grid-column: 2; }}
  .tableau table, .large {{ min-width: 640px; }}
}}
@media print {{ body {{ background: #fff; }} h2 {{ break-after: avoid; }} }}
</style>
</head>
<body>
<main>
<header>
  <div class="entete"><span>Note au Comité exécutif · phase 0, prérequis data</span><span>21/12/2026 · Ilyas Ben Alla, Data Steward fraude</span></div>
  <h1>Les données de transactions passent le seuil de 98 % après correction</h1>
  <p class="chapeau">Contrôle qualité des {nombre(SCORE['lignes_brutes'])} transactions reçues pour le projet de détection de la fraude aux paiements.
  Données fictives générées pour l’exercice.</p>
</header>

<section aria-label="Critères de passage">
  <div class="chiffres">
    <div class="chiffre"><div class="valeur">{pct(ap['score_global'], 0)}</div><p class="avant-txt">{pct(av['score_global'])} à la réception</p><p class="libelle">Score qualité pondéré des 8 règles. Seuil {nombre(SEUIL)}{NBSP}%.</p></div>
    <div class="chiffre"><div class="valeur">{pct(ap['completude_champs_cles'], 0)}</div><p class="avant-txt">{pct(av['completude_champs_cles'])} à la réception</p><p class="libelle">Complétude des 20 champs clés. Seuil 98{NBSP}%.</p></div>
    <div class="chiffre"><div class="valeur">{ap['doublons_techniques']}</div><p class="avant-txt">{av['doublons_techniques']} lignes à la réception</p><p class="libelle">Lignes en doublon technique. Seuil : aucune.</p></div>
    <div class="chiffre"><div class="valeur">{SCORE['historique_fraudes']['mois']} mois</div><p class="avant-txt">{SCORE['historique_fraudes']['fraudes']} fraudes avérées</p><p class="libelle">Historique étiqueté. Seuil : 24 mois.</p></div>
  </div>
  <div class="decision">
    <span class="mot">GO</span><p><b>Demande au COMEX :</b> lancer le pilote cartes de 6 mois sur <code>operations.transactions</code>,
    à condition que les {nombre(imp['lignes_inexploitables'])} opérations mises en quarantaine soient corrigées à la source avant la fin du pilote.</p>
    <span class="mot cond">Sous conditions</span><p>C’était la décision sur les données reçues : score sous le seuil et {av['doublons_techniques']} lignes en doublon.</p>
  </div>
</section>

<section>
  <h2>Ce que coûtent les défauts</h2>
  <div class="impact">
    <div>
      <div class="fort">{imp['fraudes_sur_ligne_defectueuse']:.0f}{NBSP}/{NBSP}{imp['fraudes_total']:.0f}</div>
      <p>fraudes avérées ({pct(part_fraudes, 0)}) tombent sur une ligne défectueuse, soit {nombre(imp['pertes_fraudes_sur_ligne_defectueuse_mad'], 2)} MAD de pertes.
      Ce sont les exemples dont un modèle a le plus besoin, et il les apprendrait mal sur les données brutes.</p>
    </div>
    <ul>
      <li><b>{nombre(imp['montant_doublons_mad'], 2)} MAD</b>comptés deux fois à cause de {imp['doublons']:.0f} lignes en doublon (100 opérations rechargées sous le même identifiant, que R6 signale en double, d’où {av['doublons_techniques']} lignes, et 80 sous un nouvel identifiant, repérées par R7)</li>
      <li><b>{imp['lignes_inexploitables']:.0f} opérations</b>inexploitables, en quarantaine avec leur motif</li>
      <li><b>{imp['fraudes_en_quarantaine']:.0f} fraudes avérées</b>parmi elles ({nombre(imp['pertes_fraudes_en_quarantaine_mad'], 2)} MAD), à récupérer en priorité</li>
    </ul>
  </div>
</section>

<section>
  <h2>Les dates et les doublons coûtaient le plus de points</h2>
  <p class="sous-titre">Chaque règle pèse selon sa criticité : critique 3, majeure 2. L’axe commence à 93{NBSP}% pour que les écarts restent visibles.</p>
  <div class="cle"><span class="k-avant">données reçues</span><span class="k-apres">données corrigées</span></div>
  <div class="tableau"><div class="large">{graphique_regles()}</div></div>
  <div class="tableau">
  <table>
    <thead><tr><th>Dimension</th><th class="num">Reçu</th><th class="num">Corrigé</th></tr></thead>
    <tbody>{dims}</tbody>
  </table>
  </div>
</section>

<section>
  <h2>Les 8 règles, et pourquoi chacune compte</h2>
  <div class="tableau">
  <table>
    <thead><tr><th>Règle</th><th>Pourquoi elle compte</th><th>Dimension</th><th>Criticité</th><th class="num">Lignes en défaut à la réception</th></tr></thead>
    <tbody>{table_regles()}</tbody>
  </table>
  </div>
</section>

<section>
  <h2>Ce que les règles détectent vraiment</h2>
  <p class="sous-titre">Le jeu de données contient {len(SCORE['matrice_detection_socle'])} types de défauts injectés volontairement et listés ligne par ligne.
  On mesure donc la part de chacun que les règles attrapent. Les 8 règles socle couvrent les quatre familles demandées ; 9 règles complémentaires couvrent le reste.</p>
  <div class="tableau">
  <table>
    <thead><tr><th>Code</th><th>Défaut</th><th class="num">8 règles socle</th><th class="num">Avec complémentaires</th></tr></thead>
    <tbody>{matrice()}</tbody>
  </table>
  </div>
</section>

<section>
  <h2>Ce qui reste à faire</h2>
  <ol class="suite">
    <li><span>Renvoyer les {nombre(imp['lignes_inexploitables'])} lignes en quarantaine au système monétique, les {imp['fraudes_en_quarantaine']:.0f} fraudes avérées d’abord.</span><span class="qui">Data Owner monétique</span></li>
    <li><span>Imposer le format de date ISO dans l’extraction : sur 587 dates mal formées, 291 n’ont été rétablies qu’au jour près.</span><span class="qui">System Owner (DSI)</span></li>
    <li><span>Ajouter les 9 règles complémentaires au contrôle quotidien publié dans OpenMetadata.</span><span class="qui">Data Steward fraude</span></li>
    <li><span>Regrouper les villes rares par région dans la vue du prestataire : le k-anonymat (ville, tranche d’âge) est de 2.</span><span class="qui">DPO et RSSI</span></li>
    <li><span>Obtenir l’autorisation de la CNDP pour le CIN (loi 09-08, art. 12 e) avant tout envoi au prestataire.</span><span class="qui">DPO</span></li>
  </ol>
  <p class="note">Dans ce projet, tous ces rôles sont tenus par Ilyas Ben Alla.</p>
</section>

<footer>
  <p>Sources : <code>notebooks/controle_qualite_gx.ipynb</code> (Great Expectations 1.25), résultats publiés dans OpenMetadata 2.1
  sur <code>depot.v_transactions_typees</code> et <code>operations.v_transactions_controle</code>.
  Détail des contrôles : <a href="gx_data_docs/index.html">Data Docs Great Expectations</a>. Calcul du {escape(SCORE['date_calcul'][:10])}.
  Les montants sont ceux du jeu fictif ; les hypothèses économiques du cours (150 M MAD de pertes annuelles) n’entrent pas dans ce calcul.</p>
</footer>
</main>
</body>
</html>
"""
    (RACINE / "livrables" / "rapport_qualite_comex.html").write_text(html, encoding="utf-8")
    print("livrables/rapport_qualite_comex.html écrit")


if __name__ == "__main__":
    main()
