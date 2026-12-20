// Support de restitution COMEX (15 minutes) : livrables/restitution_comex.pptx
// Mise en page de note au COMEX : papier crème, filets fins, un seul accent (pétrole) pour les données corrigées.
// Les chiffres viennent de livrables/score_qualite.json, comme le rapport HTML.
// Usage : npm install && node src/restitution/support.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const RACINE = path.resolve(__dirname, "..", "..");
const S = JSON.parse(fs.readFileSync(path.join(RACINE, "livrables", "score_qualite.json"), "utf8"));
const CAPT = (n) => path.join(RACINE, "livrables", "captures", n);
const NB = " ";
const nombre = (x, d = 0) => x.toFixed(d).replace(".", ",").replace(/\B(?=(\d{3})+(?!\d))/g, NB);
const pct = (x, d = 2) => `${nombre(x, d)}${NB}%`;

const C = { papier: "F6F2E9", papier2: "EDE7DA", encre: "1C1F24", encre2: "4B4F57", filet: "C9BFAC",
  petrole: "1F4E5F", brique: "8E2F22", nuit: "1B2430", surNuit: "D9D3C6" };
const TITRE = "Cambria", CORPS = "Calibri";
const av = S.avant, ap = S.apres, imp = S.impact;
const avant = Object.fromEntries(av.regles.map((r) => [r.id, r]));

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13,33 x 7,5 pouces
pres.author = "Ilyas Ben Alla";
pres.company = "École Centrale Casablanca";
pres.title = "Note au COMEX : données de transactions, phase 0";
pres.subject = "Restitution de la phase 0, cas fraude";
pres.theme = { headFontFace: TITRE, bodyFontFace: CORPS };

const piedOpts = { x: 0.6, y: 6.95, h: 0.3, fontFace: CORPS, fontSize: 11, isTextBox: true, margin: 0 };
pres.defineSlideMaster({ title: "NUIT", background: { color: C.nuit } });
pres.defineSlideMaster({ title: "PAPIER", background: { color: C.papier },
  objects: [{ line: { x: 0.6, y: 6.85, w: 12.13, h: 0, line: { color: C.filet, width: 0.75 } } }],
  slideNumber: { x: 12.13, y: 6.95, w: 0.6, h: 0.3, fontFace: CORPS, fontSize: 11, color: C.encre2, align: "right" } });

const t = (s, txt, o) => s.addText(txt, { fontFace: CORPS, color: C.encre, fontSize: 16, isTextBox: true, margin: 0, valign: "top", ...o });
const page = (titre, source, notes) => {
  const s = pres.addSlide({ masterName: "PAPIER" });
  t(s, titre, { x: 0.6, y: 0.5, w: 12.1, h: 1.0, fontFace: TITRE, fontSize: 32, bold: true });
  t(s, source, { ...piedOpts, w: 11, color: C.encre2 });
  s.addNotes(notes);
  return s;
};
const filet = (s, x, y, w, epais = 1.5, couleur = C.encre) => s.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color: couleur, width: epais } });
const tableau = (s, lignes, colW, y, o = {}) => s.addTable(
  lignes.map((l, i) => l.map((c) => (typeof c === "string" ? { text: c } : c)).map((c) => ({ ...c, options: {
    bold: i === 0, fill: { color: i === 0 ? C.papier2 : C.papier }, color: C.encre, ...(c.options || {}) } }))),
  { x: 0.6, y, w: 12.13, colW, fontFace: CORPS, fontSize: 14, border: { type: "solid", pt: 0.5, color: C.filet }, valign: "middle", ...o });
const chiffre = (s, x, y, w, valeur, sous, libelle, couleur = C.petrole) => {
  t(s, valeur, { x, y, w, h: 0.75, fontFace: TITRE, fontSize: 40, bold: true, color: couleur });
  if (sous) t(s, sous, { x, y: y + 0.8, w, h: 0.35, fontSize: 13, color: C.encre2 });
  t(s, libelle, { x, y: y + (sous ? 1.2 : 0.8), w, h: 0.7, fontSize: 13 });
};

// 1. Couverture
{
  const s = pres.addSlide({ masterName: "NUIT" });
  t(s, "Les données de transactions sont prêtes pour le pilote cartes", { x: 0.6, y: 1.6, w: 11, h: 2.2, fontFace: TITRE, fontSize: 48, bold: true, color: C.papier });
  t(s, "Note au Comité exécutif sur la phase 0 du projet de détection de la fraude aux paiements : catalogue OpenMetadata, contrôles Great Expectations, pseudonymisation.", { x: 0.6, y: 3.9, w: 10, h: 1, fontSize: 18, color: C.surNuit });
  t(s, "Ilyas Ben Alla · École Centrale Casablanca, option S2D · 21/12/2026", { x: 0.6, y: 5.2, w: 10, h: 0.4, fontSize: 14, color: C.surNuit });
  t(s, "Données fictives générées pour l’exercice : 10 180 transactions", { ...piedOpts, w: 10, color: C.surNuit });
  s.addNotes("Bonjour. Nous présentons la phase 0 du projet de détection de fraude : rendre les données fiables et protégées avant tout modèle. Nous commençons par la demande, puis nous montrons comment on y arrive.");
}

// 2. La demande
{
  const s = page("Nous demandons un GO pour la phase 1 : les quatre critères de passage sont remplis", "Critères de la feuille de route, phase 0 (cours p. 31 et 33)",
    "Sur les données telles qu’elles arrivent, le score est de 97,83 % : juste sous le seuil, avec 200 lignes en doublon. Après correction, les quatre critères sont remplis. Nous demandons un GO, avec une condition : la monétique corrige à la source les 360 lignes qu’on a dû écarter.");
  filet(s, 0.6, 1.9, 12.13);
  const c = [[pct(ap.score_global, 0), `${pct(av.score_global)} sur les données reçues`, "Score qualité pondéré des 8 règles. Seuil : 98 %."],
    [pct(ap.completude_champs_cles, 0), `${pct(av.completude_champs_cles)} sur les données reçues`, "Complétude des 20 champs clés. Seuil : 98 %."],
    [`${ap.doublons_techniques}`, `${av.doublons_techniques} lignes en doublon à la réception`, "Doublon technique. Seuil : aucun."],
    [`${S.historique_fraudes.mois} mois`, `${S.historique_fraudes.fraudes} fraudes avérées étiquetées`, "Historique de fraudes. Seuil : 24 mois."]];
  c.forEach(([v, a, l], i) => chiffre(s, 0.6 + i * 3.08, 2.15, 2.8, v, a, l));
  t(s, `Condition attachée : faire corriger à la source les ${imp.lignes_inexploitables} opérations mises en quarantaine avant la fin du pilote.`, { x: 0.6, y: 5.2, w: 11.5, h: 0.8, fontSize: 18, color: C.encre2 });
}

// 3. Difficultés
{
  const s = page("Chaque difficulté a sa réponse et sa preuve", "Difficultés : retour d’expérience du cours, p. 32",
    "Le point de départ, ce sont les six difficultés du retour d’expérience du cours. Pour chacune, la colonne de droite dit où regarder pour vérifier que c’est réglé.");
  tableau(s, [["Difficulté du retour d’expérience", "Ce qui la lève", "Preuve"],
    ["Sources et responsables difficiles à identifier", "Catalogue, lineage, un Data Owner par table", "13 tables, 10 liens de lineage"],
    ["Valeurs manquantes, formats incohérents", "8 règles Great Expectations", "Notebook exécuté, 16 tests publiés"],
    ["Dictionnaire de données long à obtenir", "Dictionnaire exporté du catalogue", "168 colonnes en libre-service"],
    ["Documentation incomplète et pas à jour", "Descriptions versionnées sous Git", "Réappliquées en une commande"],
    ["Documentation technique, sans définition métier", "Glossaire métier", "18 termes, 168 colonnes sur 168"],
    ["Données à anonymiser pour le prestataire", "Vue pseudonymisée", "6 tests automatiques"]], [4.6, 4.1, 3.43], 1.7, { rowH: 0.62 });
}

// 4. Chaîne
{
  const s = page("Tout se rejoue à partir de fichiers versionnés", "Boucle qualité du cours : définir, mesurer, détecter, corriger, piloter (p. 71)",
    "La documentation n’est pas saisie à la main dans l’outil : elle vit dans des fichiers versionnés, poussés par script. Elle a un historique et un auteur.");
  tableau(s, [["Étape", "Ce qui se passe", "Où c’est écrit"],
    ["Recevoir", "3 fichiers chargés tels quels dans PostgreSQL", "sql/02_depot.sql"],
    ["Documenter", "Descriptions, rôles, glossaire, tags poussés dans OpenMetadata", "config/catalogue/*.yaml"],
    ["Contrôler", "8 règles socle et 9 complémentaires", "config/qualite/regles.yaml"],
    ["Corriger", "Formats unifiés, doublons retirés, quarantaine motivée", "sql/03_remediation.sql"],
    ["Piloter", "Résultats publiés dans OpenMetadata, score calculé", "notebooks/controle_qualite_gx.ipynb"]], [2.4, 5.6, 4.13], 1.7, { rowH: 0.62 });
  t(s, "Si OpenMetadata est réinstallé demain, la documentation revient en quelques minutes avec la même version.", { x: 0.6, y: 5.75, w: 11.5, h: 0.6, fontSize: 17, color: C.encre2 });
}

// 5. Catalogue
{
  const s = page("On sait d’où vient chaque donnée et qui en répond", "OpenMetadata 2.1.2, service banque_fraude_pg",
    "Le lineage montre le chemin d’une transaction, du fichier reçu jusqu’à la vue du prestataire. Chaque table a un propriétaire ; dans ce projet, tous les rôles sont tenus par Ilyas Ben Alla.");
  s.addImage({ path: CAPT("08_lineage_depot_vers_prestataire.png"), x: 0.6, y: 1.65, w: 7.9, h: 4.44,
    altText: "Lineage dans OpenMetadata, du fichier reçu jusqu’à la vue pseudonymisée du prestataire" });
  filet(s, 8.9, 1.7, 3.83);
  chiffre(s, 8.9, 1.85, 3.83, "168 / 168", null, "colonnes décrites, une phrase métier et une précision technique");
  filet(s, 8.9, 3.6, 3.83);
  chiffre(s, 8.9, 3.75, 3.83, "13", null, "tables et vues, chacune avec un Data Owner et le domaine Monétique et fraude");
}

// 6. Glossaire
{
  const s = page("Monétique, fraude et data parlent maintenant le même vocabulaire", "Structure de terme du cours, p. 66",
    "Fraude avérée, alerte et faux positif sont les trois termes que le plan des prérequis demande de valider ; ils le sont. Les 168 colonnes du catalogue sont rattachées à au moins un terme.");
  t(s, "« Fraude avérée : opération que l’équipe fraude a confirmée comme frauduleuse après enquête. Une alerte ne devient une fraude avérée qu’une fois l’enquête close. »", { x: 0.6, y: 1.7, w: 5.2, h: 2.4, fontFace: TITRE, fontSize: 20, italic: true });
  filet(s, 0.6, 4.3, 5.2);
  chiffre(s, 0.6, 4.45, 5.2, "168 / 168", null, "colonnes rattachées à l’un des 18 termes approuvés");
  s.addImage({ path: CAPT("05_glossaire_terme_fraude_averee.png"), x: 6.2, y: 1.7, w: 6.53, h: 3.67,
    altText: "Fiche du terme Fraude avérée dans le glossaire OpenMetadata" });
}

// 7. Pseudonymisation
{
  const s = page("Le prestataire ne reçoit aucun identifiant en clair", "Loi 09-08, art. 12 e : le CIN exige une autorisation préalable de la CNDP",
    "Toutes les données personnelles de la loi 09-08 sont taguées. La vue du prestataire remplace les identifiants par des pseudonymes calculés avec une clé que seule la banque détient. Six tests automatiques le vérifient. Limite : certaines combinaisons ville et tranche d’âge ne regroupent que deux clients.");
  const ap2 = (x) => ({ text: x, options: { color: C.petrole, bold: true } });
  tableau(s, [["Colonne", "Dans nos tables", "Dans la vue du prestataire"],
    ["CIN", "BK482913", ap2("pseudonyme stable, clé gardée par la banque")],
    ["Nom, prénom, téléphone, e-mail", "Benjelloun Salma…", ap2("supprimés")],
    ["Date de naissance", "1988-06-02", ap2("tranche 30-39 ans")],
    ["IBAN", "MA64 007 780…", ap2("code banque 007 et pseudonyme du compte")],
    ["Adresse IP", "196.200.14.87", ap2("réseau 196.200.14.0")]], [3.4, 3.2, 5.53], 1.7, { rowH: 0.58 });
  t(s, "La détection automatique d’OpenMetadata ne trouve que 4 colonnes personnelles sur 10 et rate le CIN et l’IBAN : la classification manuelle reste la référence.", { x: 0.6, y: 5.45, w: 11.5, h: 0.9, fontSize: 17, color: C.encre2 });
}

// 8. Détection (graphique natif)
{
  const s = page("Les règles attrapent les 16 types de défauts injectés dans le jeu de données", "2 240 défauts injectés et listés ligne par ligne dans data/raw/manifeste_defauts.csv",
    "Le jeu de données contient des défauts connus, chacun noté dans un manifeste : on mesure ce que chaque règle détecte vraiment. Les 8 règles socle couvrent 8 défauts sur 16 ; les 9 règles complémentaires couvrent le reste.");
  const codes = Object.keys(S.matrice_detection_socle);
  s.addChart(pres.charts.BAR, [
    { name: "8 règles socle", labels: codes, values: codes.map((c) => S.matrice_detection_socle[c]) },
    { name: "avec 9 règles complémentaires", labels: codes, values: codes.map((c) => S.matrice_detection_avec_complementaires[c]) },
  ], { x: 0.6, y: 1.6, w: 12.13, h: 5.0, barDir: "col", barGapWidthPct: 50, chartColors: [C.filet, C.petrole],
    valAxisMaxVal: 100, valAxisMinVal: 0, valAxisLabelFormatCode: "0\"%\"", valGridLine: { color: "E2DACB", size: 0.5 }, catGridLine: { style: "none" },
    catAxisLabelFontSize: 12, valAxisLabelFontSize: 12, catAxisLabelColor: C.encre2, valAxisLabelColor: C.encre2,
    catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", showLegend: true, legendPos: "t", legendFontSize: 13, legendFontFace: "+mn-lt", legendColor: C.encre2,
    plotArea: { fill: { color: C.papier } } });
}

// 9. Règles
{
  const s = page("Les formats de date et les doublons coûtaient le plus de points", `Score pondéré : critique ×3, majeure ×2. Reçu ${pct(av.score_global)}, corrigé ${pct(ap.score_global, 0)}`,
    "Deux règles pèsent : les dates, avec 600 lignes au mauvais format, et les doublons métier. Après correction, toutes sont à 100 %. Réserve : sur 587 dates mal formées, 291 n’ont été rétablies qu’au jour près.");
  const lib = { R1: "Montant renseigné", R2: "Date renseignée", R3: "Date au format AAAA-MM-JJ HH:MM:SS", R4: "CIN bien formé",
    R5: "IBAN marocain bien formé", R6: "Identifiant unique", R7: "Même opération jamais chargée deux fois", R8: "Montant strictement positif" };
  const lignes = Object.keys(lib).map((id) => {
    const v = avant[id].taux_conformite;
    return [id, lib[id], avant[id].criticite, { text: pct(v), options: { align: "right", color: v < 97 ? C.brique : C.encre, bold: v < 97 } },
      { text: "100 %", options: { align: "right", color: C.petrole, bold: true } }];
  });
  tableau(s, [["Règle", "Ce qu’elle vérifie", "Criticité", { text: "Reçu", options: { align: "right" } }, { text: "Corrigé", options: { align: "right" } }], ...lignes],
    [1.1, 5.9, 1.8, 1.65, 1.68], 1.65, { rowH: 0.52 });
}

// 10. Impact
{
  const s = page("Un quart des fraudes avérées tombe sur une ligne défectueuse", "Montants du jeu fictif. Valeur = usage × confiance (cours p. 16)",
    "Sur 111 fraudes avérées, 28 sont sur une ligne qui a un défaut : ce sont les exemples dont un modèle a besoin. Les doublons font compter près de 120 000 dirhams deux fois. Parmi les lignes écartées, quatre fraudes avérées sont à faire corriger en premier.");
  filet(s, 0.6, 1.75, 6.6);
  t(s, `${imp.fraudes_sur_ligne_defectueuse} / ${imp.fraudes_total}`, { x: 0.6, y: 1.95, w: 6.6, h: 1.8, fontFace: TITRE, fontSize: 96, bold: true, color: C.brique });
  t(s, `fraudes avérées, soit ${nombre(imp.pertes_fraudes_sur_ligne_defectueuse_mad, 2)} MAD de pertes, sur des lignes qu’un modèle entraîné sur les données brutes apprendrait mal`, { x: 0.6, y: 3.9, w: 6.2, h: 1.4, fontSize: 18 });
  [[`${nombre(imp.montant_doublons_mad, 2)} MAD`, `comptés deux fois à cause de ${imp.doublons} lignes en doublon`],
   [`${imp.lignes_inexploitables}`, "opérations inexploitables, en quarantaine avec leur motif"],
   [`${imp.fraudes_en_quarantaine}`, `fraudes avérées parmi elles, ${nombre(imp.pertes_fraudes_en_quarantaine_mad, 2)} MAD, à récupérer en priorité`]]
    .forEach(([v, l], i) => { filet(s, 7.7, 1.75 + i * 1.6, 5.03, 1); chiffre(s, 7.7, 1.85 + i * 1.6, 5.03, v, null, l, C.encre); });
}

// 11. Suite
{
  const s = page("Cinq actions avant la fin du pilote", "Rôles du cours, p. 50 à 54. Dans ce projet, tous sont tenus par Ilyas Ben Alla",
    "Les deux premières actions traitent la cause : la qualité doit être corrigée dans le système source. Les deux dernières sont les limites assumées sur la protection des données.");
  tableau(s, [["Action", "Responsable"],
    [`Renvoyer les ${imp.lignes_inexploitables} lignes en quarantaine au système monétique, les ${imp.fraudes_en_quarantaine} fraudes avérées d’abord`, "Data Owner monétique"],
    ["Imposer le format de date ISO dans l’extraction : 291 dates n’ont été rétablies qu’au jour près", "System Owner (DSI)"],
    ["Ajouter les 9 règles complémentaires au contrôle quotidien publié dans OpenMetadata", "Data Steward fraude"],
    ["Regrouper les villes rares par région dans la vue prestataire : k-anonymat actuel de 2", "DPO et RSSI"],
    ["Obtenir l’autorisation de la CNDP pour le CIN avant tout envoi au prestataire", "DPO"]], [8.6, 3.53], 1.65, { rowH: 0.7 });
}

// 12. Décision
{
  const s = pres.addSlide({ masterName: "NUIT" });
  t(s, "GO pour un pilote cartes de 6 mois sur les transactions corrigées", { x: 0.6, y: 1.8, w: 11.5, h: 2, fontFace: TITRE, fontSize: 44, bold: true, color: C.papier });
  t(s, `Score qualité ${pct(ap.score_global, 0)} contre 98 % exigés, 24 mois de fraudes étiquetées, aucun doublon. Condition : les ${imp.lignes_inexploitables} lignes en quarantaine corrigées à la source avant la fin du pilote.`, { x: 0.6, y: 4.0, w: 11, h: 1.2, fontSize: 20, color: C.surNuit });
  t(s, "Décision demandée au Comité exécutif", { ...piedOpts, w: 10, color: C.surNuit });
  s.addNotes("Nous demandons donc un GO pour le pilote cartes, avec cette condition. Les réponses préparées aux questions de chacun sont en annexe.");
}

// 13. Annexe
{
  const s = page("Annexe : la question probable de chaque membre du COMEX", "Cartes de rôle du COMEX, cours p. 39", "Réponses préparées pour la séance de questions.");
  tableau(s, [["Rôle", "Question", "Réponse courte"],
    ["Directeur général", "Pourquoi ce cas d’usage ?", "150 M MAD de pertes par an, 40 % de fraude bloquée (hypothèses du cours) : rien ne s’améliore sans données fiables"],
    ["Directeur financier", "Combien ça coûte ?", "Aucune licence (outils open source) ; le coût, c’est l’hébergement et le temps du Data Steward"],
    ["Risques et conformité", "Quel risque légal ?", "CIN soumis à autorisation CNDP ; le prestataire ne voit que des pseudonymes, hébergés au Maroc"],
    ["DSI", "Est-ce maintenable ?", "Tout est décrit dans des fichiers sous Git et se réapplique en une commande"],
    ["Directeur métier", "Qu’est-ce que ça change ?", "Un vocabulaire commun de 18 termes et une qualité mesurée à chaque chargement"]], [2.7, 2.7, 6.73], 1.65, { rowH: 0.75 });
}

// Écriture sans les entrées de dossier de l'archive, qui gênent l'ouverture depuis un service en ligne
const JSZip = require("jszip");
(async () => {
  const brut = await JSZip.loadAsync(await pres.write({ outputType: "nodebuffer" }));
  const propre = new JSZip();
  for (const [nom, f] of Object.entries(brut.files)) if (!f.dir) propre.file(nom, await f.async("nodebuffer"), { createFolders: false });
  const sortie = path.join(RACINE, "livrables", "restitution_comex.pptx");
  fs.writeFileSync(sortie, await propre.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log("écrit :", sortie);
})();
