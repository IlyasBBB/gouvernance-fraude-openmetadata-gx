"""Partie III du rapport de projet : phase 2, déploiement aux virements instantanés et à la banque mobile.

Chapitres appelés par src/restitution/rapport_projet.py. Les chiffres viennent de livrables/phase2/conditions_phase1.json
et de livrables/phase2/resultats_deploiement.json ; les comptages de la remédiation sont lus dans le manifeste et la base.
"""
import csv
import json
from collections import Counter
from html import escape
from pathlib import Path

import yaml

from mise_en_page import code
from rapport import nombre

RACINE = Path(__file__).resolve().parents[2]
CAPT = RACINE / "livrables" / "captures"
FIG2 = RACINE / "livrables" / "phase2" / "figures"
R2 = json.load(open(RACINE / "livrables" / "phase2" / "resultats_deploiement.json", encoding="utf-8"))
C2 = json.load(open(RACINE / "livrables" / "phase2" / "conditions_phase1.json", encoding="utf-8"))
CRIT2 = yaml.safe_load(open(RACINE / "config" / "phase2" / "criteres_go.yaml", encoding="utf-8"))
REGLES2 = yaml.safe_load(open(RACINE / "config" / "phase2" / "regles_qualite_canaux.yaml", encoding="utf-8"))
with open(RACINE / "data" / "raw" / "phase2" / "manifeste_defauts_phase2.csv", encoding="utf-8") as f:
    DEFAUTS2 = Counter(l["code_defaut"] for l in csv.DictReader(f))

PC, PR_, SS = R2["pilote_canaux"]["modele"], R2["pilote_canaux"]["regles"], R2["pilote_canaux"]["sans_silos"]
PT = {t["canal"]: t for t in R2["pilote_canaux"]["par_type"]}
TC, EB, V2, RC2 = R2["tous_canaux"], R2["echelle_banque"], R2["comparaison_validation"], R2["regle_de_choix"]


def pc(x, d=1):
    return f"{nombre(x, d)}&nbsp;%"


def n(x):
    return nombre(x)


def mad(x, d=2):
    return f"{nombre(x, d)}&nbsp;MAD"


def mmad(x):
    return f"{nombre(int(x / 1e5 + 0.5) / 10, 1)}&nbsp;M&nbsp;MAD"   # arrondi au plus proche : 25,25 donne 25,3


def conditions(D):
    v10, v11 = C2["pilote"]["v1_0"], C2["pilote"]["v1_1"]
    t1 = {k: next(t for t in C2["robustesse"][k] if t["test"].startswith("T1")) for k in ("v1_0", "v1_1")}
    lc = [["Fraude bloquée au pilote (montant)", pc(v10["part_fraude_bloquee_montant"]), pc(v11["part_fraude_bloquee_montant"])],
          ["Alertes en 6 mois", n(v10["alertes"]), n(v11["alertes"])],
          ["Précision des alertes", pc(v10["precision_alertes"]), pc(v11["precision_alertes"])],
          ["Cartes bloquées à tort", n(v10["cartes_bloquees_a_tort"]), n(v11["cartes_bloquees_a_tort"])],
          ["Test T1, achats découpés sous 1&nbsp;000&nbsp;MAD", f"−{nombre(t1['v1_0']['perte_points_montant'], 1)} points",
           f"<b>−{nombre(t1['v1_1']['perte_points_montant'], 1)} points</b>"],
          ["Équité, pire groupe rapporté à la moyenne", nombre(C2["equite_ratio_max"]["v1_0"], 2), nombre(C2["equite_ratio_max"]["v1_1"], 2)]]
    cond = [["C1", "Réentraîner avec des fraudes fractionnées, cumul sur 7 jours", f"T1 : −{nombre(t1['v1_1']['perte_points_montant'], 1)} points, sous les 15 du garde-fou", "levée"],
            ["C2", "Demande d'autorisation de profilage à la CNDP", f"dossier rédigé ({code('docs/phase2/dossier_cndp.md')}), dépôt hors de portée du projet", "dossier prêt, dépôt en attente"],
            ["C3", "Règle de cumul simple en attendant C1", "inutile une fois C1 levée, retirée", "levée"],
            ["C4", "Former les analystes aux raisons d'alerte", f"notice rédigée ({code('docs/phase2/notice_analystes.md')})", "levée"]]
    return f"""
<section>
{D.chapitre("Lever les conditions de la phase 1", "ch_conditions")}
<p>Le cours prévoit pour la phase 1 un modèle « en parallèle des règles, puis en production » (p. 31). Le comité IA avait
rendu un GO sous conditions ; la production, qui ouvre la phase 2, attend que chaque condition soit levée. La plus lourde, C1,
demande un réentraînement : un fraudeur qui découpait ses achats sous 1&nbsp;000&nbsp;MAD faisait perdre 25,9 points au modèle.</p>
<p>La version 1.1 ajoute trois variables de cumul sur 7 jours (nombre d'opérations, montant, cumul rapporté aux habitudes de la
carte). Elle est entraînée avec {n(C2['copies_fractionnees_ajoutees'])} copies fractionnées des fraudes de l'historique : chaque
fraude copiée est découpée en petits montants, comme le ferait le fraudeur du test T1. Le seuil est recalculé sur la validation,
avec la même règle qu'en phase 1 ({code('src/phase2/conditions_phase1.py')}).</p>
{D.tableau(["Pilote de 6 mois", "v1.0", "v1.1"], lc, "Le modèle cartes avant et après la levée de la condition C1.", [56, 22, 22], gauche=1)}
<p>La v1.1 bloque un peu moins de fraude en montant ({pc(v11['part_fraude_bloquee_montant'])} contre
{pc(v10['part_fraude_bloquee_montant'])}), mais avec moins d'alertes, moins de cartes bloquées à tort, et surtout sans la faille
du fractionnement. Le comité IA l'accepte en production ({code('docs/phase2/levee_conditions.md')}).</p>
{D.tableau(["N°", "Condition", "Preuve", "État"], cond, "Les quatre conditions de la phase 1.", [7, 38, 43, 12])}
</section>"""


def cadrer2(D):
    risques = [["Client honnête dont le virement est retenu", f"{n(PC['clients_retenus_a_tort'])} clients en 6 mois sur 3&nbsp;000 ; le virement part dès que le client confirme"],
               ["Client victime d'un virement qu'on ne peut pas rappeler", f"{pc(PC['part_fraude_bloquee_montant'])} du montant fraudé retenu avant le départ des fonds, contre 0&nbsp;% aujourd'hui"],
               ["Client manipulé par un faux conseiller", "il confirme lui-même ; l'analyste doit poser des questions ouvertes (condition C8)"],
               ["Groupe de clients traité moins bien", f"Oriental à {nombre(R2['equite_ratio_max'], 2)} fois la moyenne : condition C5"],
               ["Titulaire d'un compte marqué « mule »", "marquage seulement après une fraude confirmée par l'équipe fraude, jamais communiqué"]]
    droit = [["Loi 09-08, interconnexion", "cartes, virements et banque mobile rapprochés pour un même client", "rapprochement par pseudonyme HMAC ; déclaré dans le dossier CNDP"],
             ["Loi 09-08, données bancaires", "IBAN émetteur et IBAN bénéficiaire, souvent d'un tiers", "classés Secret ; le modèle ne voit que le pseudonyme du bénéficiaire"],
             ["AI Act (p. 111)", "retenir un virement, est-ce refuser un service essentiel ?", "non : mise en attente, refus définitif humain ; hors haut risque"],
             ["Loi 05-20 (p. 76)", "quatre nouvelles tables sensibles", "classification appliquée dans OpenMetadata"]]
    return f"""
<section>
{D.chapitre("Cadrer le déploiement et en évaluer le risque", "ch_cadrer2")}
<p>Étapes 1 et 2 du cycle de vie (p. 105). Livrables : {code('docs/phase2/fiche_cas_usage.md')} et
{code('docs/phase2/analyse_impact.md')}.</p>
{D.section("Le besoin")}
<p>Après la phase 1, deux des cinq limites du dispositif actuel restent ouvertes (p. 28). La détection est trop tardive : sur un
virement instantané, l'alerte du moteur de règles arrive après le départ des fonds. Sur les six derniers mois de notre historique,
le moteur a levé {n(TC['alertes_regles'] - R2['pilote_cartes_v1_1']['regles']['alertes'])} alertes sur les virements, toutes après
l'exécution, et n'a empêché aucune perte sur les nouveaux canaux. Les données sont en silos : la banque mobile sait qu'un nouveau
téléphone vient d'être enrôlé et qu'un bénéficiaire vient d'être ajouté, le système de paiement sait qu'un virement part vers ce
bénéficiaire, mais personne ne rapproche les deux.</p>
<p>D'où deux exigences de conception : une décision prise pendant l'autorisation, avant l'exécution, donc un score calculé en
temps réel (budget fixé à {CRIT2['temps_reel']['budget_latence_p99_ms']}&nbsp;ms au 99e centile) ; et des variables qui croisent les
canaux pour un même client.</p>
<p>Le critère de go du cours est de 60&nbsp;% de fraude bloquée, tous canaux confondus (p. 31). Le tableau de bord du mois 18 fixe
aussi 120&nbsp;M&nbsp;MAD de pertes par an, 175&nbsp;000 alertes et une baisse de 30&nbsp;% des cartes bloquées à tort.</p>
{D.section("Le risque")}
<p>La finalité ne change pas : le système reste hors haut risque. La phase 2 ajoute trois questions juridiques.</p>
{D.tableau(["Texte", "Question nouvelle", "Réponse du projet"], droit, "Ce que la phase 2 change au risque juridique.", [20, 38, 42])}
{D.tableau(["Qui", "Mesure"], risques, "Impact sur les personnes, six derniers mois rejoués.", [36, 64])}
</section>"""


def preparer2(D):
    q = R2["porte_qualite"]
    lr = [[r["id"], r["dimension"], r["criticite"], escape(r["justification"])] for r in REGLES2["operations"] + REGLES2["rapprochement"]]
    libelles = {"Q01": "Doublon technique", "Q02": "IBAN bénéficiaire tronqué", "Q03": "Montant au format français",
                "Q04": "Horodatage absent", "Q05": "Identifiant client absent"}
    ld = [[c, libelles[c], n(DEFAUTS2[c]), pc(q["brut"]["detection_defauts"][c], 0)] for c in sorted(DEFAUTS2)]
    croisees = [["Banque mobile", "temps écoulé depuis l'enrôlement d'un appareil, l'ajout d'un bénéficiaire, un changement de plafond ou de numéro, un échec de connexion"],
                ["Cartes", "temps écoulé depuis une fraude confirmée ou une alerte sur la carte du même client"],
                ["Autres clients", "bénéficiaire déjà reconnu comme compte mule dans une fraude confirmée avant l'opération"]]
    return f"""
<section>
{D.chapitre("Gouverner les nouvelles sources et lever les silos", "ch_preparer2")}
<p>Étape 3 du cycle de vie (p. 105) : des données légales, représentatives, de qualité. Les deux nouvelles sources passent par
la même chaîne que les phases 0 et 1 : dépôt brut, remédiation, quarantaine, porte qualité, vues pseudonymisées.</p>
{D.section("Les sources et leurs défauts")}
<p>Le générateur {code('src/phase2/generer_canaux.py')} produit, pour les mêmes 3&nbsp;000 clients que la phase 1, leurs virements
instantanés et paiements mobiles (263&nbsp;788 lignes reçues), le journal de sécurité de la banque mobile (30&nbsp;700 événements),
l'IBAN de chaque compte et 696 fraudes confirmées. Trois types de fraude : la prise de contrôle de compte, la manipulation par un
faux conseiller, le vol de téléphone. Les fraudeurs réutilisent 220 comptes mules ; une partie des prises de contrôle suit une
fraude carte du même client. Cinq défauts sont injectés et consignés dans un manifeste.</p>
{D.tableau(["Code", "Défaut injecté", "Lignes", "Détecté par la porte"], ld, "Défauts injectés dans les nouvelles sources.", [10, 50, 18, 22], gauche=2)}
<p>{code('sql/15_remediation_canaux.sql')} supprime 1&nbsp;001 doublons, met en quarantaine 433 lignes sans horodatage et 283 virements
dont l'IBAN bénéficiaire est faux, et reprend du référentiel des comptes, par l'IBAN émetteur, le client des lignes où il
manquait. Il reste 262&nbsp;071 opérations ; 691 fraudes sont retenues comme étiquettes.</p>
{D.section("La porte qualité")}
{D.tableau(["Règle", "Dimension", "Criticité", "Justification"], lr, "Règles de la porte qualité des nouveaux canaux.", [8, 14, 12, 66], classe="petit")}
<p>Sur les données reçues, le score est de {pc(q['brut']['score_global'])} mais la décision reste GO sous conditions à cause des
doublons, comme en phase 0. Après correction : {pc(q['corrige']['score_global'], 0)}, GO. La règle S1 est nouvelle : elle mesure la
levée des silos, en vérifiant que chaque opération retrouve son client parmi les porteurs de carte. Toutes le retrouvent.</p>
{D.figure(CAPT / "21_p2_porte_qualite_canaux.png", "Porte qualité des nouveaux canaux publiée dans OpenMetadata, après correction.", 88)}
{D.section("Classer et documenter")}
<p>Dix-sept tables et vues nouvelles sont décrites, classées et rattachées à leur propriétaire. Les deux IBAN sont classés
Secret et donnée bancaire au sens de la loi 09-08. Sept termes rejoignent le glossaire (GL-27 à GL-33 : virement instantané,
compte mule, événement de sécurité mobile, prise de contrôle de compte, détection tardive, vue 360 du client, scoring en temps
réel), qui en compte 33 et couvre toutes les colonnes du catalogue.</p>
{D.figure(CAPT / "22_p2_tags_iban_beneficiaire.png", "Les colonnes IBAN des nouveaux canaux, classées Secret et donnée bancaire.", 88)}
{D.section("La vue 360 du client, sans lever le pseudonyme")}
<p>Les trois canaux sont rapprochés par la clé HMAC de la phase 0. La vue {code('ia.v_pont_cartes_clients')} relie chaque carte
pseudonymisée à son client pseudonymisé ; ni le nom, ni le CIN, ni l'IBAN en clair n'entrent dans le rapprochement. Le modèle
reçoit huit variables croisées, calculées avec le seul passé du client au moment de l'opération : un compte mule, par exemple,
n'est connu qu'à partir de la date de confirmation de la première fraude vers lui. Deux tests automatiques le vérifient.</p>
{D.tableau(["Silo", "Variables croisées"], croisees, "Les variables qui croisent les silos.", [20, 80])}
</section>"""


def valider2(D):
    cles = [("Fraude retenue avant exécution (montant)", "part_fraude_bloquee_montant", pc), ("Fraude retenue (nombre)", "part_fraude_bloquee_nombre", pc),
            ("Alertes", "alertes", n), ("Précision des alertes", "precision_alertes", pc), ("Clients retenus à tort", "clients_retenus_a_tort", n)]
    lv = [[lib] + [f(V2[c]["validation"][k]) for c in ("logistique", "boosting", "sans_silos")] for lib, k, f in cles]
    lv.append(["AUC ROC"] + [nombre(V2[c]["auc_roc"], 3) for c in ("logistique", "boosting", "sans_silos")])
    types = {"PRISE_CONTROLE_COMPTE": "Prise de contrôle de compte", "MANIPULATION": "Manipulation (faux conseiller)", "VOL_TELEPHONE": "Vol de téléphone"}
    lt = [[types[t["type_fraude"]], n(t["fraudes"]), n(t["retenues"]), mad(t["montant"])] for t in R2["par_type_de_fraude"]]
    rob = [[escape(t["test"]), pc(t["bloquee_montant"]), "" if t["test"].startswith("T0") else f"{nombre(t['perte_points_montant'], 1)} pts"]
           for t in R2["robustesse"]]
    reg = R2["equite"]["region"]
    eq = [[escape(x["groupe"]), n(x["clients_actifs"]), n(x["retenus_a_tort"]), pc(x["taux_pct"]), nombre(x["ratio_a_la_moyenne"], 2)]
          for x in sorted(reg, key=lambda x: -x["ratio_a_la_moyenne"])[:4]]
    ex = [[code(e["id_operation"]), nombre(e["score_modele"], 2), mad(e["montant"]), escape(e["raisons"])] for e in R2["exemples_alertes"][:3]]
    lat = R2["latence"]
    return f"""
<section>
{D.chapitre("Valider le modèle des nouveaux canaux", "ch_valider2")}
<p>Étape 4 du cycle de vie (p. 105). Livrable : {code('docs/phase2/fiche_modele_canaux.md')}. Mêmes périodes qu'en phase 1 :
18 mois d'entraînement, 6 de validation, puis les 6 derniers mois rejoués sur les trois canaux.</p>
{D.section("Trois candidats et une règle de sobriété complétée")}
<p>Pour chaque candidat, le seuil minimise le coût total (pertes plus 120&nbsp;MAD par alerte, p. 30) sous un budget de
{n(R2['budget_alertes_validation'])} alertes, qui applique aux nouveaux canaux la baisse visée au mois 18. La troisième colonne est le
même boosting sans les huit variables croisées, jugé au même nombre d'alertes.</p>
{D.tableau(["Validation", "Logistique", "Boosting", "Boosting sans silos"], lv, "Les candidats sur la période de validation des nouveaux canaux.", [40, 20, 20, 20], gauche=1)}
<p>La règle de sobriété de la phase 1 gardait la régression logistique si le boosting gagnait moins de 3 points. Ici, l'écart
n'est que de {nombre(RC2['ecart_points'], 1)} points : la règle aurait gardé la logistique, qui émet pourtant
{n(RC2['alertes_logistique'])} alertes contre {n(RC2['alertes_boosting'])} et retient à tort quatre fois plus de clients. Je l'ai
complétée avant de rejouer les six derniers mois : le modèle simple doit aussi rester sous
{nombre(CRIT2['garde_fous']['sobriete_alertes_max_ratio'], 1)} fois les alertes du boosting. Ce n'est pas le cas, le boosting est
retenu. Le principe de sobriété (p. 103) vise l'impact global du système, et une alerte inutile, c'est un client dérangé et un
analyste occupé.</p>
{D.section("Ce que rapporte la levée des silos")}
{D.figure(FIG2 / "p2_silos.png", "Six derniers mois : le même modèle avec et sans les variables croisées, à nombre d'alertes presque égal.", 100, "fig_silos")}
<p>Sans les variables croisées, le modèle retient {pc(SS['part_fraude_bloquee_montant'])} de la fraude au lieu de
{pc(PC['part_fraude_bloquee_montant'])}, et les pertes triplent ({mad(SS['pertes_mad'])} contre {mad(PC['pertes_mad'])}). Les deux
variables les plus utiles viennent du journal de la banque mobile : le temps depuis l'ajout d'un bénéficiaire et le temps depuis
l'enrôlement d'un appareil.</p>
{D.figure(FIG2 / "p2_importance.png", "Importance des variables du modèle des nouveaux canaux, sur la validation.", 96)}
<p>Les deux variables venues des cartes n'apportent rien de mesurable : dans nos données, une fraude carte n'annonce pas une
prise de contrôle du compte. La loi 09-08 demande de ne traiter que les données nécessaires ; le comité IA en tire une
condition (C7).</p>
{D.section("Par type de fraude, et ce que voit l'analyste")}
{D.tableau(["Type de fraude", "Fraudes", "Retenues", "Montant"], lt, "Fraudes des nouveaux canaux sur les six derniers mois, par type.", [40, 16, 16, 28], gauche=1)}
<p>Le vol de téléphone reste le point faible : le voleur paie de petites sommes chez des commerçants, depuis l'appareil habituel
du client. Pour chaque opération retenue, l'analyste voit les trois variables qui ont le plus poussé le score :</p>
{D.tableau(["Opération", "Score", "Montant", "Raisons affichées"], ex, "Raisons enregistrées dans <code>ia.scores_deploiement</code>.", [20, 9, 16, 55], classe="petit")}
{D.section("Équité, robustesse, temps réel")}
{D.tableau(["Région (4 plus forts écarts)", "Clients actifs", "Retenus à tort", "Taux", "Rapport à la moyenne"], eq,
           "Clients retenus à tort par région, six derniers mois (moyenne : 5,1&nbsp;%).", [34, 16, 16, 14, 20], gauche=1)}
<p>L'Oriental dépasse le garde-fou de 1,5, sur 11 clients : l'intervalle de confiance à 95&nbsp;% de son taux va de 5,3 à
16,1&nbsp;%. Tanger-Tétouan-Al Hoceïma, plus peuplée, est à 1,63. Aucune variable ne désigne la région ; la cause est indirecte et
reste à trouver. Par tranche d'âge, les rapports vont de 0,80 à 1,17.</p>
{D.tableau(["Test d'attaque", "Fraude retenue", "Perte"], rob, "Tests d'attaque sur les nouveaux canaux.", [64, 18, 18], gauche=1)}
<p>T5 et T6 sont les contournements réalistes : une mule neuve, un fraudeur qui attend quatre jours après l'enrôlement de son
téléphone. Le modèle perd {nombre(R2['robustesse'][1]['perte_points_montant'], 1)} points, sous le garde-fou de 15. T8, un fraudeur
qui copie toutes les habitudes de sa victime, reste hors de portée d'un modèle comportemental.</p>
<p>Temps réel : {n(lat['operations_mesurees'])} opérations scorées une par une répondent en {nombre(lat['p50_ms'], 2)}&nbsp;ms au 50e
centile et {nombre(lat['p99_ms'], 2)}&nbsp;ms au 99e, dix fois sous le budget.</p>
</section>"""


def deployer2(D):
    d, g = R2["decision"], CRIT2["garde_fous"]
    o = CRIT2["objectifs_tableau_de_bord"]
    pr = EB["prudent"]
    tb = [["Part de la fraude bloquée, tous canaux", "40&nbsp;%", "60&nbsp;%", f"{pc(TC['part_bloquee_deploiement'])} (prudent {pc(pr['part_bloquee_pct'])})", "oui"],
          ["Pertes de fraude par an", "150&nbsp;M&nbsp;MAD", "120&nbsp;M&nbsp;MAD", f"{mmad(EB['pertes_annuelles_mad'])} (prudent {mmad(pr['pertes_annuelles_mad'])})", "oui"],
          ["Alertes traitées par an", "250&nbsp;000", "175&nbsp;000", n(EB["alertes_par_an"]), "oui"],
          ["Cartes bloquées à tort", "à mesurer", "−30&nbsp;%", f"−{nombre(-EB['variation_cartes_bloquees_a_tort_pct'], 1)}&nbsp;%", "oui"]]
    gf = [[escape(x["critere"]), nombre(x["valeur"], 2) if isinstance(x["valeur"], float) else str(x["valeur"]), "vert" if x["ok"] else "<b>rouge</b>"]
          for x in d["garde_fous"]]
    cond = [["C5", "Expliquer l'écart de l'Oriental et de Tanger, le corriger s'il vient d'une variable", "Équipe IA", "Rapport ≤ 1,5 sur 3 mois"],
            ["C6", "Déclarer à la CNDP l'interconnexion des fichiers cartes, virements, mobile", "DPO", "Accusé de réception"],
            ["C7", "Retirer les deux variables des cartes si elles n'apportent toujours rien", "Équipe IA", "Retirées ou gain mesuré"],
            ["C8", "Former les analystes au rappel des clients manipulés", "Équipe fraude", "Tous formés"]]
    lm = [[x["mois"], n(x["fraudes"]), pc(x["bloquee_modele_montant"]), pc(x["alertee_regles_apres_execution_montant"]),
           n(x["alertes_modele"]), nombre(x["psi_max"], 3)] for x in R2["suivi_mensuel"]]
    return f"""
<section>
{D.chapitre("Déployer : le tableau de bord du mois 18 et la décision", "ch_deployer2")}
<p>Étapes 5 et 6 du cycle de vie (p. 105). Compte rendu du comité IA : {code('docs/phase2/comite_ia.md')}. Les six derniers mois
sont rejoués opération par opération sur les trois canaux : les cartes avec la v1.1, les virements et paiements mobiles avec le
nouveau modèle.</p>
{D.figure(FIG2 / "p2_tous_canaux.png", "Fraude bloquée avant la perte, par canal et tous canaux, six derniers mois rejoués.", 100, "fig_tous_canaux")}
<p>Les règles actuelles ne bloquent que {pc(TC['part_bloquee_regles'])} de la fraude tous canaux : leurs alertes sur les virements
repèrent de 18 à 64&nbsp;% du montant fraudé selon les mois, mais toujours après le départ des fonds. Le déploiement en bloque
{pc(TC['part_bloquee_deploiement'])}, avec {n(TC['alertes_deploiement'])} alertes au lieu de {n(TC['alertes_regles'])}. Les pertes
passent de {mad(TC['pertes_regles_mad'])} à {mad(TC['pertes_deploiement_mad'])} sur six mois.</p>
{D.section("Le tableau de bord du COMEX")}
{D.tableau(["KPI", "Aujourd'hui (cours)", "Cible mois 18", "Rejeu, à l'échelle de la banque", "Atteint"], tb,
           "Tableau de bord du cours (p. 31) au mois 18.", [26, 15, 14, 35, 10], gauche=1)}
<p>Le scénario prudent corrige le mélange de canaux de la simulation, où les virements portent 82&nbsp;% du montant fraudé : il
prend moitié cartes, moitié nouveaux canaux, chacun à son plus mauvais mois ({pc(pr['pire_mois_cartes_pct'])} et
{pc(pr['pire_mois_canaux_pct'])}). Même ainsi, la cible des 120&nbsp;M&nbsp;MAD est tenue.</p>
{D.section("Garde-fous et décision")}
{D.tableau(["Garde-fou", "Mesuré", "État"], gf, "Garde-fous de la phase 2, écrits avant le rejeu.", [64, 20, 16])}
<p>Décision : <b>{d['decision'].capitalize()}</b>. Le critère du cours est atteint sur les six mois, et encore dans le scénario prudent ; la latence, la dérive, la qualité
et la robustesse sont dans leurs bornes. Le comité ne donne pas un GO sans réserve à cause de l'écart d'équité régional.</p>
{D.tableau(["N°", "Condition", "Responsable", "Critère « fait »"], cond, "Conditions du comité IA de la phase 2.", [7, 51, 20, 22])}
{D.section("Suivre")}
{D.tableau(["Mois", "Fraudes", "Retenue, modèle", "Repérée par les règles, trop tard", "Alertes modèle", "PSI max"], lm,
           "Suivi mensuel des nouveaux canaux.", [12, 11, 17, 26, 16, 18], gauche=1)}
<p>Chaque opération retenue par le modèle ou alertée par les règles est tracée dans {code('ia.scores_deploiement')}
({n(R2['journal_lignes'])} lignes). Le modèle est inscrit au registre d'OpenMetadata, avec ses 21 variables reliées aux colonnes
qui les calculent et un lineage qui part des tables sources des trois canaux.</p>
{D.figure(CAPT / "19_p2_registre_modele_canaux.png", "Le modèle des nouveaux canaux inscrit au registre des systèmes d'IA.", 76)}
{D.figure(CAPT / "20_p2_lineage_modele_canaux.png", "Lineage du modèle : cartes, virements et banque mobile convergent vers un seul score.", 76)}
<p>Seuils d'arrêt : PSI au-delà de 0,25, fraude retenue sous 60&nbsp;% deux mois de suite, latence au 99e centile au-delà de
100&nbsp;ms. Le moteur de règles reste installé et peut reprendre la main.</p>
</section>"""
