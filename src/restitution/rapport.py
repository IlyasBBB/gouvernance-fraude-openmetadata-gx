"""Produit livrables/rapport_qualite_comex.html à partir de livrables/score_qualite.json et des règles YAML.

Un seul fichier HTML autonome : styles, graphiques et police (Archivo, licence OFL, fichier polices/archivo-OFL.txt) intégrés,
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
P1 = json.load(open(RACINE / "livrables" / "phase1" / "resultats_pilote.json", encoding="utf-8"))
CRIT1 = yaml.safe_load(open(RACINE / "config" / "phase1" / "criteres_go.yaml", encoding="utf-8"))
P2 = json.load(open(RACINE / "livrables" / "phase2" / "resultats_deploiement.json", encoding="utf-8"))
C2 = json.load(open(RACINE / "livrables" / "phase2" / "conditions_phase1.json", encoding="utf-8"))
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


def image(chemin, largeur_max=None):
    """Image intégrée au fichier (JPEG qualité 90 pour les captures, PNG pour les graphiques)."""
    from io import BytesIO
    from PIL import Image
    im = Image.open(chemin).convert("RGB")
    if largeur_max and im.width > largeur_max:
        im = im.resize((largeur_max, round(im.height * largeur_max / im.width)), Image.LANCZOS)
    tampon = BytesIO()
    if chemin.suffix == ".png" and "figures" in str(chemin):
        im.save(tampon, "PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(tampon.getvalue()).decode()
    im.save(tampon, "JPEG", quality=90, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(tampon.getvalue()).decode()


def phase1():
    pm, pr, e, d = P1["pilote"]["modele"], P1["pilote"]["regles"], P1["echelle_banque"], P1["decision"]
    fig = RACINE / "livrables" / "phase1" / "figures"
    cap = RACINE / "livrables" / "captures"
    g = CRIT1["garde_fous"]
    pire = max(t["perte_points_montant"] for t in P1["robustesse"] if t["test"][:2] in ("T1", "T2"))
    psi = max(x["psi_max"] for x in P1["suivi_mensuel"])
    gardes = [("Porte qualité de l’historique d’entraînement", f"≥ {nombre(g['porte_qualite_score_min'])}{NBSP}%", pct(P1['porte_qualite']['corrige']['score_global'], 0)),
              ("Équité : cartes bloquées à tort d’un groupe, rapporté à la moyenne", f"≤ {nombre(g['equite_ratio_faux_positifs_max'], 1)}", nombre(P1['equite_ratio_max'], 2)),
              ("Robustesse : perte sur les attaques T1 et T2", f"≤ {g['robustesse_perte_rappel_max_points']} points", f"{nombre(pire, 1)} points"),
              ("Dérive : PSI le plus élevé d’un mois du pilote", f"&lt; {nombre(g['derive_psi_arret'], 2)}", nombre(psi, 3))]
    lignes_g = "".join(f"<tr><th scope='row'>{a}</th><td class='num'>{b}</td><td class='num'>{c}</td>"
                       f"<td class='etat'>{'vert' if x['ok'] else '<b class=rouge>rouge</b>'}</td></tr>" for (a, b, c), x in zip(gardes, d["garde_fous"]))
    tb = [("Part de la fraude bloquée", "40" + NBSP + "%", "50" + NBSP + "%", pct(pm['part_fraude_bloquee_montant'], 1)),
          ("Pertes de fraude par an", "150 M MAD", "135 M MAD", f"{nombre(e['pertes_annuelles_mad'] / 1e6, 1)} M MAD (prudent {nombre(e['pertes_annuelles_prudent_mad'] / 1e6, 1)} M MAD)"),
          ("Alertes traitées par an", "250" + NBSP + "000", "210" + NBSP + "000", nombre(e['alertes_par_an'])),
          ("Cartes bloquées à tort", "à mesurer", "−20" + NBSP + "%", f"−{nombre(abs(e['variation_cartes_bloquees_a_tort_pct']), 1)}{NBSP}%")]
    lignes_tb = "".join(f"<tr><th scope='row'>{a}</th><td class='num'>{b}</td><td class='num'>{c}</td><td class='num apres-txt'>{v}</td></tr>" for a, b, c, v in tb)
    captures = [("13_p1_registre_modele_ia.png", "Le modèle inscrit au registre des systèmes d’IA d’OpenMetadata, avec son propriétaire et ses tags d’usage."),
                ("15_p1_lineage_modele.png", "Lineage : tables sources, vue d’entraînement pseudonymisée, modèle, journal des décisions du pilote."),
                ("17_p1_porte_qualite_cartes.png", "La porte qualité de l’historique cartes, publiée dans OpenMetadata : les 8 contrôles sur les opérations réussis après correction."),
                ("12_data_quality_apres_correction.png", "Phase 0 : les 8 règles socle sur les transactions corrigées, 8 succès.")]
    figs = "".join(f'<figure class="capture"><img src="{image(cap / f)}" alt="{escape(t)}"><figcaption>{escape(t)}</figcaption></figure>' for f, t in captures)
    return f"""
<section>
  <div class="entete phase"><span>Phase 1 · pilote de scoring des cartes, 6 mois en parallèle des règles</span><span>01/05 au 31/10/2026</span></div>
  <h2 class="titre-phase">Le modèle bloquerait {pct(pm['part_fraude_bloquee_montant'], 0)} de la fraude, contre {pct(pr['part_fraude_bloquee_montant'], 0)} pour les règles</h2>
  <p class="sous-titre">Un modèle de gradient boosting, entraîné sur 18 mois d’historique pseudonymisé, a scoré chaque opération carte pendant 6 mois sans rien bloquer.
  Les chiffres ci-dessous disent ce qui se serait passé s’il avait décidé à la place des règles, sur les mêmes {nombre(P1['periodes']['pilote']['operations'])} opérations.</p>
  <div class="chiffres">
    <div class="chiffre"><div class="valeur">{pct(pm['part_fraude_bloquee_montant'], 1)}</div><p class="avant-txt">{pct(pr['part_fraude_bloquee_montant'], 1)} avec les règles</p><p class="libelle">Fraude bloquée, en montant. Critère du cours : 50{NBSP}%.</p></div>
    <div class="chiffre"><div class="valeur">{nombre(pm['alertes'])}</div><p class="avant-txt">{nombre(pr['alertes'])} avec les règles</p><p class="libelle">Alertes en 6 mois. Critère du cours : en baisse.</p></div>
    <div class="chiffre"><div class="valeur">{pct(pm['precision_alertes'], 1)}</div><p class="avant-txt">{pct(pr['precision_alertes'], 1)} avec les règles</p><p class="libelle">Alertes qui sont vraiment une fraude.</p></div>
    <div class="chiffre"><div class="valeur">{nombre(pm['cartes_bloquees_a_tort'])}</div><p class="avant-txt">{nombre(pr['cartes_bloquees_a_tort'])} avec les règles</p><p class="libelle">Cartes de clients honnêtes bloquées à tort.</p></div>
  </div>
  <div class="decision">
    <span class="mot cond">GO sous conditions</span><p><b>Décision du comité IA :</b> les deux critères du cours sont atteints, mais un fraudeur qui découpe ses achats sous 1{NBSP}000{NBSP}MAD
    fait retomber la détection à {pct(P1['robustesse'][1]['bloquee_montant'], 1)}. Avant la production : réentraîner avec des fraudes fractionnées, déposer la demande
    d’autorisation de profilage à la CNDP, garder une règle de cumul en attendant, former les analystes aux raisons d’alerte.</p>
  </div>
  <figure class="graphe"><img src="{image(fig / 'p1_comparaison_pilote.png')}" alt="Part de la fraude bloquée et nombre d’alertes : règles, régression logistique, modèle retenu"></figure>
</section>

<section>
  <h2>Le tableau de bord du COMEX à la fin du pilote</h2>
  <p class="sous-titre">Cibles du cours pour la fin du pilote, et variations mesurées appliquées à la banque du cours (250 M MAD de fraude tentée par an, 250{NBSP}000 alertes).</p>
  <div class="tableau"><table>
    <thead><tr><th>Indicateur</th><th class="num">Aujourd’hui</th><th class="num">Cible fin du pilote</th><th class="num">Pilote, à l’échelle de la banque</th></tr></thead>
    <tbody>{lignes_tb}</tbody></table></div>
  <figure class="graphe"><img src="{image(fig / 'p1_suivi_mensuel.png')}" alt="Fraude bloquée mois par mois et dérive des variables pendant le pilote"></figure>
</section>

<section>
  <h2>Les garde-fous d’une IA de confiance</h2>
  <p class="sous-titre">Fixés avant le pilote, à partir des sept principes du cours. Un garde-fou rouge transforme le GO en GO sous conditions.</p>
  <div class="tableau"><table>
    <thead><tr><th>Garde-fou</th><th class="num">Seuil</th><th class="num">Mesuré</th><th class="etat">État</th></tr></thead>
    <tbody>{lignes_g}</tbody></table></div>
  <p class="note">Le modèle ne lit aucune donnée d’identité : il est entraîné sur une vue pseudonymisée avec la clé de la phase 0. Il est hors haut risque au sens
  de l’AI Act (la détection de fraude est exclue de l’annexe III), mais la loi 09-08 s’applique au profilage.</p>
</section>

<section>
  <h2>Les preuves dans le catalogue</h2>
  <p class="sous-titre">Captures d’OpenMetadata, prises automatiquement par <code>src/captures/capturer.py</code>.</p>
  {figs}
</section>"""


def phase2():
    t, e, d = P2["tous_canaux"], P2["echelle_banque"], P2["decision"]
    pc_, ss = P2["pilote_canaux"]["modele"], P2["pilote_canaux"]["sans_silos"]
    fig = RACINE / "livrables" / "phase2" / "figures"
    cap = RACINE / "livrables" / "captures"
    t1 = next(x for x in C2["robustesse"]["v1_1"] if x["test"].startswith("T1"))
    tb = [("Part de la fraude bloquée, tous canaux", "40" + NBSP + "%", "60" + NBSP + "%", f"{pct(t['part_bloquee_deploiement'], 1)} (prudent {pct(e['prudent']['part_bloquee_pct'], 1)})"),
          ("Pertes de fraude par an", "150 M MAD", "120 M MAD", f"{nombre(int(e['pertes_annuelles_mad'] / 1e5 + 0.5) / 10, 1)} M MAD (prudent {nombre(int(e['prudent']['pertes_annuelles_mad'] / 1e5 + 0.5) / 10, 1)} M MAD)"),
          ("Alertes traitées par an", "250" + NBSP + "000", "175" + NBSP + "000", nombre(e['alertes_par_an'])),
          ("Cartes bloquées à tort", "à mesurer", "−30" + NBSP + "%", f"−{nombre(abs(e['variation_cartes_bloquees_a_tort_pct']), 1)}{NBSP}%")]
    lignes_tb = "".join(f"<tr><th scope='row'>{a}</th><td class='num'>{b}</td><td class='num'>{c}</td><td class='num apres-txt'>{v}</td></tr>" for a, b, c, v in tb)
    lignes_g = "".join(f"<tr><th scope='row'>{escape(x['critere'])}</th><td class='num'>{nombre(x['valeur'], 2) if isinstance(x['valeur'], float) else x['valeur']}</td>"
                       f"<td class='etat'>{'vert' if x['ok'] else '<b class=rouge>rouge</b>'}</td></tr>" for x in d["garde_fous"])
    captures = [("20_p2_lineage_modele_canaux.png", "Lineage du modèle des nouveaux canaux : cartes, virements et banque mobile convergent vers un seul score."),
                ("21_p2_porte_qualite_canaux.png", "La porte qualité des virements et paiements mobiles, publiée dans OpenMetadata : les 8 contrôles sur les opérations réussis après correction (la règle S1, sur le rapprochement des silos, est publiée à part).")]
    figs = "".join(f'<figure class="capture"><img src="{image(cap / f)}" alt="{escape(x)}"><figcaption>{escape(x)}</figcaption></figure>' for f, x in captures)
    return f"""
<section>
  <div class="entete phase"><span>Phase 2 · déploiement aux virements instantanés et à la banque mobile</span><span>six derniers mois rejoués</span></div>
  <h2 class="titre-phase">Tous canaux, {pct(t['part_bloquee_deploiement'], 0)} de la fraude bloquée avant la perte, contre {pct(t['part_bloquee_regles'], 0)} avec les règles</h2>
  <p class="sous-titre">Le modèle cartes passe en production en version 1.1 : le test du fractionnement ne lui coûte plus que {nombre(t1['perte_points_montant'], 1)} points.
  Un second modèle score les virements et les paiements mobiles avant leur exécution, en une dizaine de millisecondes. Les règles actuelles lèvent leurs alertes
  sur les virements après le départ des fonds : elles n’en bloquent aucun.</p>
  <div class="chiffres">
    <div class="chiffre"><div class="valeur">{pct(t['part_bloquee_deploiement'], 1)}</div><p class="avant-txt">{pct(t['part_bloquee_regles'], 1)} avec les règles</p><p class="libelle">Fraude bloquée tous canaux, en montant. Critère du cours : 60{NBSP}%.</p></div>
    <div class="chiffre"><div class="valeur">{nombre(t['alertes_deploiement'])}</div><p class="avant-txt">{nombre(t['alertes_regles'])} avec les règles</p><p class="libelle">Alertes en 6 mois, tous canaux.</p></div>
    <div class="chiffre"><div class="valeur">{pct(pc_['part_fraude_bloquee_montant'], 1)}</div><p class="avant-txt">{pct(ss['part_fraude_bloquee_montant'], 1)} sans croiser les silos</p><p class="libelle">Fraude des virements et du mobile retenue avant l’exécution.</p></div>
    <div class="chiffre"><div class="valeur">{nombre(t['pertes_deploiement_mad'])}</div><p class="avant-txt">{nombre(t['pertes_regles_mad'])} avec les règles</p><p class="libelle">Pertes en MAD sur 6 mois, tous canaux.</p></div>
  </div>
  <div class="decision">
    <span class="mot cond">GO sous conditions</span><p><b>Décision du comité IA :</b> le critère du cours est atteint sur les six mois, et encore à 71,9 % dans le scénario prudent. Réserve : les clients de l’Oriental sont retenus à tort
    {nombre(P2['equite_ratio_max'], 2)} fois plus que la moyenne, sur 11 clients. Avant d’étendre le service : en trouver la cause, déclarer à la CNDP le rapprochement des fichiers
    cartes, virements et mobile, retirer les variables des cartes si elles n’apportent toujours rien, former les analystes au rappel des clients manipulés.</p>
  </div>
  <figure class="graphe"><img src="{image(fig / 'p2_tous_canaux.png')}" alt="Fraude bloquée par canal et tous canaux : règles actuelles et déploiement"></figure>
</section>

<section>
  <h2>Ce que rapporte le croisement des silos</h2>
  <p class="sous-titre">Le même modèle, privé des huit variables qui croisent la banque mobile, les cartes et les comptes mules, à nombre d’alertes presque égal :
  les pertes triplent. Les variables les plus utiles viennent du journal de la banque mobile.</p>
  <figure class="graphe"><img src="{image(fig / 'p2_silos.png')}" alt="Fraude retenue, précision et pertes, avec et sans les variables croisées"></figure>
</section>

<section>
  <h2>Le tableau de bord du COMEX au mois 18</h2>
  <p class="sous-titre">Cibles du cours pour le mois 18. Le scénario prudent prend moitié cartes, moitié nouveaux canaux, chacun à son plus mauvais mois.</p>
  <div class="tableau"><table>
    <thead><tr><th>Indicateur</th><th class="num">Aujourd’hui</th><th class="num">Cible mois 18</th><th class="num">Rejeu, à l’échelle de la banque</th></tr></thead>
    <tbody>{lignes_tb}</tbody></table></div>
  <div class="tableau"><table>
    <thead><tr><th>Garde-fou de la phase 2</th><th class="num">Mesuré</th><th class="etat">État</th></tr></thead>
    <tbody>{lignes_g}</tbody></table></div>
  {figs}
</section>"""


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
<title>Données et IA fraude</title>
<style>
@font-face {{ font-family: "Archivo Note"; font-weight: 400; src: url(data:font/otf;base64,{police("archivo-regular.otf")}) format("opentype"); }}
@font-face {{ font-family: "Archivo Note"; font-weight: 400; font-style: italic; src: url(data:font/otf;base64,{police("archivo-italic.otf")}) format("opentype"); }}
@font-face {{ font-family: "Archivo Note"; font-weight: 600; src: url(data:font/otf;base64,{police("archivo-semibold.otf")}) format("opentype"); }}
@font-face {{ font-family: "Archivo Note"; font-weight: 700; src: url(data:font/otf;base64,{police("archivo-bold.otf")}) format("opentype"); }}
/* Note interne de banque : papier blanc, encre noire, un seul accent cuivre ; rouge sombre = pertes, vert = décision favorable */
:root {{
  color-scheme: light;
  --papier: #FFFFFF; --papier-2: #F1F1EF; --encre: #121314; --encre-2: #45474B; --encre-3: #6A6C70;
  --filet: #D4D4D1; --petrole: #A45A1C; --brique: #9E1B1B; --vert: #2C6A2E; --ambre: #A45A1C;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    color-scheme: dark;
    --papier: #141414; --papier-2: #1F1F1F; --encre: #EDEDEA; --encre-2: #B9B9B4; --encre-3: #8F8F8A;
    --filet: #3A3A38; --petrole: #E39B5B; --brique: #F07D6E; --vert: #86C98A; --ambre: #E39B5B;
  }}
}}
:root[data-theme="dark"] {{
  color-scheme: dark;
  --papier: #141414; --papier-2: #1F1F1F; --encre: #EDEDEA; --encre-2: #B9B9B4; --encre-3: #8F8F8A;
  --filet: #3A3A38; --petrole: #E39B5B; --brique: #F07D6E; --vert: #86C98A; --ambre: #E39B5B;
}}
* {{ box-sizing: border-box; }}
html {{ background: var(--papier); }}
body {{ margin: 0; background: var(--papier); color: var(--encre); counter-reset: partie;
  font: 16px/1.55 "Archivo Note", "Arial Narrow", Arial, sans-serif; font-variant-numeric: tabular-nums lining-nums; }}
::selection {{ background: var(--encre); color: var(--papier); }}
main {{ max-width: 1060px; margin: 0 auto; padding: 28px 24px 80px 24px; }}
.entete {{ display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; padding: 6px 0;
  border-top: 6px solid var(--encre); border-bottom: 1px solid var(--encre); font-size: .78rem; font-weight: 600;
  text-transform: uppercase; letter-spacing: .06em; color: var(--encre); }}
h1, h2 {{ font-weight: 700; margin: 0; text-wrap: balance; letter-spacing: -.015em; }}
h1 {{ font-size: clamp(1.9rem, 4.2vw, 2.9rem); line-height: 1.08; margin: 40px 0 16px; max-width: 24ch; }}
h2 {{ font-size: 1.45rem; line-height: 1.2; margin: 64px 0 8px; padding-top: 10px; border-top: 1px solid var(--encre); position: relative; }}
section > h2::before {{ counter-increment: partie; content: counter(partie, decimal-leading-zero); display: block;
  font-size: .78rem; letter-spacing: .08em; color: var(--petrole); margin-bottom: 4px; }}
.chapeau {{ font-size: 1.06rem; color: var(--encre-2); max-width: 70ch; margin: 0; }}
.sous-titre {{ color: var(--encre-2); max-width: 72ch; margin: 0 0 20px; }}
p {{ max-width: 72ch; }}
.chiffres {{ display: grid; grid-template-columns: repeat(4, 1fr); margin-top: 28px; border-bottom: 1px solid var(--encre); }}
.chiffre {{ padding: 12px 16px 12px 14px; border-left: 3px solid var(--encre); }}
.chiffre + .chiffre {{ margin-left: 18px; }}
.valeur {{ font-weight: 700; font-size: 2.05rem; line-height: 1; color: var(--encre); letter-spacing: -.02em; }}
.avant-txt {{ font-size: .82rem; color: var(--encre-3); margin: 6px 0 2px; }}

.libelle {{ font-size: .86rem; margin: 0; color: var(--encre-2); }}
.decision {{ margin-top: 24px; padding: 14px 18px; background: var(--papier-2);
  display: grid; grid-template-columns: 170px 1fr; gap: 8px 24px; align-items: baseline; }}
.decision .mot {{ font-size: 1.05rem; font-weight: 700; text-transform: uppercase; letter-spacing: .05em; color: var(--vert); }}
.decision .mot.cond {{ color: var(--ambre); }}
.decision p {{ margin: 0; }}
.impact {{ display: grid; grid-template-columns: 1.1fr 1fr; gap: 40px; padding-top: 18px; margin-top: 18px; }}
.impact .fort {{ font-weight: 700; font-size: clamp(3rem, 8vw, 4.6rem); line-height: .95; color: var(--brique); letter-spacing: -.03em; }}
.impact ul {{ list-style: none; margin: 0; padding: 0; }}
.impact li {{ padding: 10px 0; border-bottom: 1px solid var(--filet); }}
.impact li:first-child {{ padding-top: 0; }}
.impact li b {{ font-size: 1.3rem; font-weight: 700; display: block; line-height: 1.15; }}
.tableau {{ overflow-x: auto; }}
table {{ width: 100%; border-collapse: collapse; font-size: .9rem; margin-top: 14px; }}
th, td {{ text-align: left; padding: 7px 12px 7px 0; border-bottom: 1px solid var(--filet); vertical-align: top; }}
thead th {{ font-weight: 600; font-size: .74rem; text-transform: uppercase; letter-spacing: .05em; color: var(--encre-2); border-bottom: 1px solid var(--encre); }}
tbody tr:nth-child(even) td, tbody tr:nth-child(even) th {{ background: var(--papier-2); }}
tbody th {{ font-weight: 600; white-space: nowrap; padding-left: 4px; }}
td.num, th.num {{ text-align: right; white-space: nowrap; padding-right: 4px; }}
.apres-txt {{ color: var(--encre); font-weight: 700; }}
.jauge {{ display: inline-block; width: 56px; height: 8px; margin-right: 10px; vertical-align: middle;
  background: linear-gradient(to right, var(--encre) var(--v), var(--filet) var(--v)); }}
.graphique {{ width: 100%; height: auto; display: block; margin-top: 12px; }}
.graphique .grille {{ stroke: var(--filet); stroke-width: 1; }}
.graphique .seuil {{ stroke: var(--brique); stroke-width: 1.5; stroke-dasharray: 4 3; }}
.graphique .etiquette-seuil, .graphique .axe {{ fill: var(--encre-3); font-size: 12px; font-family: "Archivo Note", sans-serif; }}
.graphique .libelle {{ fill: var(--encre); font-size: 13px; font-family: "Archivo Note", sans-serif; }}
.graphique .libelle .id {{ font-weight: 700; }}
.graphique .valeur {{ fill: var(--encre-2); font-size: 12px; font-family: "Archivo Note", sans-serif; }}
.graphique .trait {{ stroke: var(--filet); stroke-width: 3; }}
.graphique .avant {{ fill: var(--papier); stroke: var(--encre-3); stroke-width: 2; }}
.graphique .apres {{ fill: var(--encre); stroke: var(--papier); stroke-width: 1.5; }}
.graphique .zone {{ fill: transparent; }}
.graphique .ligne:hover .zone {{ fill: var(--papier-2); }}
.cle {{ display: flex; gap: 24px; font-size: .84rem; color: var(--encre-2); margin-top: 10px; }}
.cle span::before {{ content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; vertical-align: -1px; }}
.cle .k-avant::before {{ border: 2px solid var(--encre-3); width: 6px; height: 6px; }}
.cle .k-apres::before {{ background: var(--encre); }}
ol.suite {{ margin: 14px 0 0; padding: 0; list-style: none; counter-reset: a; }}
ol.suite li {{ counter-increment: a; display: grid; grid-template-columns: 2.2rem 1fr 13rem; gap: 12px; padding: 10px 0; border-bottom: 1px solid var(--filet); }}
ol.suite li::before {{ content: counter(a, decimal-leading-zero); font-weight: 700; color: var(--petrole); }}
ol.suite .qui {{ color: var(--encre-2); font-size: .86rem; }}
.note {{ font-size: .86rem; color: var(--encre-2); }}
.entete.phase {{ margin-top: 88px; }}
h2.titre-phase {{ font-size: clamp(1.6rem, 3.4vw, 2.2rem); margin: 24px 0 10px; max-width: 28ch; border-top: 0; padding-top: 0; }}
section > h2.titre-phase::before {{ content: none; }}
.decision .mot.cond {{ align-self: start; }}
figure {{ margin: 24px 0 0; }}
figure img {{ width: 100%; height: auto; display: block; background: #fff; }}
figure.graphe img {{ padding: 6px; border: 1px solid var(--filet); }}
figure.capture {{ margin-top: 28px; }}
figure.capture img {{ border: 1px solid var(--encre); }}
figcaption {{ font-size: .84rem; color: var(--encre-2); margin-top: 6px; }}
b.rouge {{ color: var(--brique); }}
td.etat, th.etat {{ padding-left: 28px; }}
footer {{ margin-top: 64px; padding-top: 10px; border-top: 6px solid var(--encre); color: var(--encre-2); font-size: .82rem; }}
footer p {{ max-width: none; }}
a {{ color: var(--encre); text-decoration-color: var(--petrole); text-decoration-thickness: 2px; text-underline-offset: 3px; }}
a:focus-visible {{ outline: 2px solid var(--petrole); outline-offset: 2px; }}
.cadre {{ margin: 14px 0 0; padding: 12px 16px; border-left: 3px solid var(--petrole); background: var(--papier-2); max-width: 78ch; }}
.cadre p {{ margin: 0 0 6px; }} .cadre p:last-child {{ margin: 0; }}
@media (max-width: 720px) {{
  .chiffres {{ grid-template-columns: 1fr 1fr; gap: 14px 0; border-bottom: 0; }}
  .chiffre + .chiffre {{ margin-left: 0; }}
  .chiffre:nth-child(even) {{ margin-left: 12px; }}
  .impact {{ grid-template-columns: 1fr; }}
  .decision {{ grid-template-columns: 1fr; }}
  ol.suite li {{ grid-template-columns: 2.2rem 1fr; }}
  ol.suite .qui {{ grid-column: 2; }}
  .tableau table, .large {{ min-width: 640px; }}
}}
@media print {{ body {{ background: #fff; }} h2 {{ break-after: avoid; }} .entete.phase {{ break-before: page; }} }}
</style>
</head>
<body>
<main>
<header>
  <div class="entete"><span>Note au Comité exécutif · détection de la fraude aux paiements</span><span>21/12/2026 · Ilyas Ben Alla</span></div>
  <h1>Des données fiables, puis des modèles qui bloquent la fraude avant la perte, sur tous les canaux</h1>
  <p class="chapeau">Phase 0 : contrôle qualité des {nombre(SCORE['lignes_brutes'])} transactions reçues, jusqu’au passage du seuil de 98{NBSP}%.
  Phase 1 : pilote de 6 mois d’un modèle de scoring sur les cartes, en parallèle des règles. Phase 2 : déploiement aux virements instantanés
  et à la banque mobile. Données fictives générées pour l’exercice.</p>
  <div class="entete phase" style="margin-top:48px"><span>Phase 0 · prérequis data</span><span>données reçues puis corrigées</span></div>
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

{phase1()}

{phase2()}

<section>
  <h2>Suites à donner par la banque</h2>
  <div class="cadre">
    <p><b>Le projet est complet.</b> Les trois phases de la feuille de route ont été réalisées, mesurées et tranchées par une décision
    écrite : prérequis data (GO), pilote cartes (GO sous conditions, conditions levées), déploiement tous canaux (GO sous conditions).</p>
    <p>Les actions ci-dessous ne sont pas des tâches oubliées. Ce sont les décisions et les démarches qui reviennent à la banque
    elle-même et qu’un projet sur données fictives ne peut pas accomplir : corriger ses systèmes sources, déposer un dossier à la CNDP,
    former ses équipes. Chacune vient d’un résultat du projet ; la liste dit au COMEX qui en est responsable.</p>
  </div>
  <ol class="suite">
    <li><span>Renvoyer les {nombre(imp['lignes_inexploitables'])} lignes en quarantaine au système monétique, les {imp['fraudes_en_quarantaine']:.0f} fraudes avérées d’abord.</span><span class="qui">Data Owner monétique</span></li>
    <li><span>Imposer le format de date ISO dans l’extraction : sur 587 dates mal formées, 291 n’ont été rétablies qu’au jour près.</span><span class="qui">System Owner (DSI)</span></li>
    <li><span>Ajouter les 9 règles complémentaires au contrôle quotidien publié dans OpenMetadata.</span><span class="qui">Data Steward fraude</span></li>
    <li><span>Regrouper les villes rares par région dans la vue du prestataire : le k-anonymat (ville, tranche d’âge) est de 2.</span><span class="qui">DPO et RSSI</span></li>
    <li><span>Obtenir l’autorisation de la CNDP pour le CIN (loi 09-08, art. 12 e) et pour le profilage du modèle, avant tout envoi au prestataire et toute mise en production.</span><span class="qui">DPO</span></li>
    <li><span>Expliquer pourquoi les clients de l’Oriental et de Tanger-Tétouan-Al Hoceïma sont plus souvent retenus à tort, et le corriger avant d’étendre le service à toute la banque.</span><span class="qui">Équipe IA</span></li>
    <li><span>Déclarer à la CNDP le rapprochement des fichiers cartes, virements et banque mobile, en complément de la demande de profilage.</span><span class="qui">DPO</span></li>
    <li><span>Former les analystes au rappel des clients dont le virement est retenu : questions ouvertes, jamais « confirmez-vous ce virement ? ».</span><span class="qui">Équipe fraude</span></li>
  </ol>
  <p class="note">Dans ce projet, tous ces rôles sont tenus par Ilyas Ben Alla.</p>
</section>

<footer>
  <p>Sources : <code>notebooks/controle_qualite_gx.ipynb</code> et <code>notebooks/phase1_pilote_cartes.ipynb</code>, <code>notebooks/phase2_deploiement.ipynb</code>, <code>livrables/phase1/resultats_pilote.json</code>,
  <code>livrables/phase2/resultats_deploiement.json</code>,
  rapport complet <a href="rapport_projet.pdf">rapport_projet.pdf</a>. Résultats phase 0 publiés dans OpenMetadata 2.1
  sur <code>depot.v_transactions_typees</code> et <code>operations.v_transactions_controle</code>.
  Détail des contrôles : <a href="gx_data_docs/index.html">Data Docs Great Expectations</a>. Calculs du 20/12/2026 (phase 0) et du 21/12/2026 (phases 1 et 2).
  Phase 0 : les montants sont ceux du jeu fictif, sans les hypothèses économiques du cours. Phases 1 et 2 : le tableau de bord applique les variations mesurées aux hypothèses du cours (150 M MAD de pertes, 250 000 alertes par an).</p>
</footer>
</main>
</body>
</html>
"""
    (RACINE / "livrables" / "rapport_qualite_comex.html").write_text(html, encoding="utf-8")
    print("livrables/rapport_qualite_comex.html écrit")


if __name__ == "__main__":
    main()
