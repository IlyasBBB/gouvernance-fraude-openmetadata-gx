"""Phase 2 : génère les virements instantanés et la banque mobile des mêmes clients que le pilote cartes.

Périmètre fixé par le cours (p. 29 et 31) : « Phase 2 : virements instantanés et banque mobile ». Mêmes 3 000 clients
que src/phase1/generer_cartes.py (même graine), mêmes périodes (chauffe, 24 mois d'historique, 6 derniers mois).

Ce que le jeu doit permettre de montrer (cours p. 28) :
- la détection trop tardive : sur un virement instantané, le moteur de règles actuel lève son alerte APRÈS le départ
  des fonds ; seul un score calculé avant l'exécution peut bloquer ;
- les données en silos : une partie des prises de contrôle de compte suit une fraude carte du même client, et les
  comptes mules reçoivent l'argent de plusieurs victimes ; ces signaux ne se voient qu'en croisant les canaux.

Sorties dans data/raw/phase2/ :
- comptes_clients.csv : IBAN du compte courant de chaque client (donnée bancaire) ;
- operations_canaux.csv : virements instantanés et paiements mobiles, avec le score et la décision des règles ;
- evenements_mobile.csv : événements de sécurité de la banque mobile (nouvel appareil, ajout de bénéficiaire...) ;
- fraudes_canaux.csv : fraudes confirmées par l'équipe fraude ;
- manifeste_defauts_phase2.csv : défauts de qualité injectés.
Toutes les données sont fictives. La graine est fixe.
"""
import csv
import math
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "phase1"))
sys.path.insert(0, str(RACINE / "src" / "generation"))
import generer_cartes as gc  # noqa: E402
from generer import CODES_BANQUES, iban_maroc  # noqa: E402

GRAINE = 2028
SORTIE = RACINE / "data" / "raw" / "phase2"
DEBUT_CHAUFFE, DEBUT, FIN = gc.DEBUT_CHAUFFE, gc.DEBUT, gc.FIN
DATE_CHARGEMENT = "2026-12-20"
NB_MULES = 220
TAUX_NON_DECLAREE = 0.05
SEUIL_ALERTE = 70

COLONNES_OPS = ["id_operation", "horodatage_operation", "type_operation", "id_client", "iban_emetteur", "iban_beneficiaire",
                "id_commercant", "montant", "devise", "canal_initiation", "id_appareil", "adresse_ip",
                "score_moteur_regles", "regle_principale", "alerte_generee", "moment_alerte", "statut_operation", "date_chargement"]
COLONNES_EVT = ["id_evenement", "horodatage_evenement", "id_client", "type_evenement", "id_appareil", "adresse_ip", "resultat"]
COLONNES_FRAUDES = ["id_operation", "date_confirmation", "type_fraude", "montant_perdu", "source_detection"]


def iban_aleatoire(rng, banque=None):
    return iban_maroc(banque or rng.choice(CODES_BANQUES), f"{rng.randint(780, 813):03d}", f"{rng.randint(0, 10**16 - 1):016d}")


def profils(rng, clients):
    for cl in clients:
        cl["_iban"] = iban_aleatoire(rng, rng.choice(CODES_BANQUES[:4]))
        cl["_mobile"] = rng.random() < 0.78
        cl["_tx_mois"] = rng.lognormvariate(math.log(1.1), 0.6)
        cl["_tx_mu"] = rng.gauss(math.log(1400), 0.95) + (0.3 if 30 <= cl["_age"] <= 60 else 0)
        cl["_qr_mois"] = rng.lognormvariate(math.log(0.9), 0.7) if cl["_mobile"] else 0
        cl["_benefs"] = [iban_aleatoire(rng) for _ in range(rng.randint(1, 4))]
        cl["_tel"] = [cl["_appareils"][0]]   # même téléphone que pour les achats en ligne par carte


def jour_aleatoire(rng, debut, fin):
    return debut + timedelta(seconds=rng.randint(0, int((fin - debut).total_seconds())))


def heure_jour(rng, ts):
    h = rng.choices(range(24), gc.POIDS_HEURES_JOUR)[0]
    return ts.replace(hour=h, minute=rng.randint(0, 59), second=rng.randint(0, 59))


# ---------- activité légitime ----------

def activite_legitime(rng, cl, commercants_qr):
    ops, evts = [], []
    mois = (FIN - DEBUT_CHAUFFE).days / 30.4
    canal = "MOBILE" if cl["_mobile"] else "WEB"
    # changements de téléphone (environ un tous les 2 ans)
    t = DEBUT_CHAUFFE
    while True:
        t = t + timedelta(days=rng.expovariate(1 / 700))
        if t > FIN:
            break
        if cl["_mobile"]:
            dev = gc.appareil(rng)
            cl.setdefault("_changements", []).append((t, dev))
            evts.append({"_ts": t, "client": cl, "type_evenement": "NOUVEL_APPAREIL", "id_appareil": dev, "adresse_ip": cl["_ip"], "resultat": "OK"})
    def appareil_a(ts):
        dev = cl["_tel"][0]
        for t2, d in cl.get("_changements", []):
            if t2 <= ts:
                dev = d
        return dev if cl["_mobile"] else ""
    for _ in range(int(rng.gauss(cl["_tx_mois"] * mois, math.sqrt(cl["_tx_mois"] * mois)))):
        ts = heure_jour(rng, jour_aleatoire(rng, DEBUT_CHAUFFE, FIN))
        if rng.random() < 0.15:  # nouveau bénéficiaire, ajouté peu avant ou quelques jours avant
            benef = iban_aleatoire(rng)
            cl["_benefs"].append(benef)
            evts.append({"_ts": ts - timedelta(minutes=rng.randint(2, 60 * 24 * 5)), "client": cl, "type_evenement": "AJOUT_BENEFICIAIRE",
                         "id_appareil": appareil_a(ts), "adresse_ip": cl["_ip"], "resultat": "OK"})
        else:
            benef = rng.choice(cl["_benefs"][:4])
        montant = rng.lognormvariate(cl["_tx_mu"], 1.0)
        if rng.random() < 0.03:
            montant *= rng.uniform(4, 25)        # dépôt de garantie, voiture, travaux, achat immobilier
        ops.append({"_ts": ts, "client": cl, "type_operation": "VIREMENT_INSTANTANE", "iban_beneficiaire": benef, "id_commercant": "",
                    "montant": round(max(montant, 50), 2), "canal_initiation": canal, "id_appareil": appareil_a(ts),
                    "adresse_ip": cl["_ip"] if rng.random() < 0.55 else gc.ip_maroc(rng), "_fraude": None})   # réseau mobile changeant
    for _ in range(int(rng.gauss(cl["_qr_mois"] * mois, math.sqrt(max(cl["_qr_mois"] * mois, 1))))):
        ts = heure_jour(rng, jour_aleatoire(rng, DEBUT_CHAUFFE, FIN))
        for k in range(rng.choices([1, 2, 3], [80, 15, 5])[0]):
            ops.append({"_ts": ts + timedelta(minutes=12 * k), "client": cl, "type_operation": "PAIEMENT_MOBILE", "iban_beneficiaire": "",
                        "id_commercant": rng.choice(commercants_qr), "montant": round(max(rng.lognormvariate(math.log(140), 0.8), 5), 2),
                        "canal_initiation": "MOBILE", "id_appareil": appareil_a(ts),
                        "adresse_ip": cl["_ip"] if rng.random() < 0.55 else gc.ip_maroc(rng), "_fraude": None})
    for _ in range(rng.randint(0, 3)):  # erreurs de mot de passe, changements de plafond légitimes
        ts = heure_jour(rng, jour_aleatoire(rng, DEBUT_CHAUFFE, FIN))
        evts.append({"_ts": ts, "client": cl, "type_evenement": rng.choice(["ECHEC_CONNEXION", "ECHEC_CONNEXION", "CHANGEMENT_PLAFOND"]),
                     "id_appareil": appareil_a(ts), "adresse_ip": cl["_ip"], "resultat": "ECHEC" if rng.random() < 0.7 else "OK"})
    cl["_appareil_a"] = appareil_a
    return ops, evts


# ---------- fraude ----------

def episode(rng, cl, ts0, mules, commercants_qr, type_f):
    a = gc.avancement(ts0)
    ops, evts = [], []
    mule = rng.choice(mules[: 40 + int(180 * a)])       # de nouvelles mules apparaissent avec le temps
    sous_seuil = rng.random() < 0.25 + 0.5 * a           # les fraudeurs restent sous le seuil de 20 000 MAD des règles
    if type_f == "PRISE_CONTROLE_COMPTE":
        dev, ip = gc.appareil(rng), (gc.ip_etrangere(rng) if rng.random() < 0.3 - 0.2 * a else gc.ip_maroc(rng))
        t = ts0
        for _ in range(rng.randint(0, 3)):
            evts.append({"_ts": t, "client": cl, "type_evenement": "ECHEC_CONNEXION", "id_appareil": dev, "adresse_ip": ip, "resultat": "ECHEC"})
            t += timedelta(minutes=rng.randint(1, 10))
        discret = rng.random() < 0.3 + 0.4 * a           # le fraudeur laisse passer du temps entre l'enrôlement et le virement
        for typ in ["NOUVEL_APPAREIL"] + (["CHANGEMENT_TELEPHONE"] if rng.random() < 0.3 else []) + ["AJOUT_BENEFICIAIRE"] + \
                (["CHANGEMENT_PLAFOND"] if rng.random() < 0.4 else []):
            evts.append({"_ts": t, "client": cl, "type_evenement": typ, "id_appareil": dev, "adresse_ip": ip, "resultat": "OK"})
            t += timedelta(minutes=rng.randint(1, 30))
        t += timedelta(hours=rng.randint(24, 96)) if discret else timedelta(minutes=rng.randint(5, 180))
        for _ in range(rng.randint(1, 3)):
            m = rng.lognormvariate(cl["_tx_mu"] + rng.uniform(0.8, 2.6), 0.4)        # le fraudeur vide le compte à la mesure du client
            m = min(m, 19900) if sous_seuil else max(m, rng.uniform(8000, 25000))
            ops.append({"_ts": t, "client": cl, "type_operation": "VIREMENT_INSTANTANE", "iban_beneficiaire": mule, "id_commercant": "",
                        "montant": round(m, 2), "canal_initiation": "MOBILE", "id_appareil": dev, "adresse_ip": ip, "_fraude": type_f})
            t += timedelta(minutes=rng.randint(3, 240))
    elif type_f == "MANIPULATION":                       # faux conseiller : le client fait lui-même le virement
        dev = cl["_appareil_a"](ts0)
        t = heure_jour(rng, ts0)
        avance = rng.randint(2, 40) if rng.random() < 0.6 else rng.randint(60 * 24, 60 * 24 * 6)   # bénéficiaire préparé à l'avance
        evts.append({"_ts": t - timedelta(minutes=avance), "client": cl, "type_evenement": "AJOUT_BENEFICIAIRE",
                     "id_appareil": dev, "adresse_ip": cl["_ip"], "resultat": "OK"})
        m = rng.lognormvariate(cl["_tx_mu"] + rng.uniform(0.3, 2.2), 0.5)
        if not sous_seuil:
            m = max(m, rng.uniform(15000, 45000))
        ops.append({"_ts": t, "client": cl, "type_operation": "VIREMENT_INSTANTANE", "iban_beneficiaire": mule, "id_commercant": "",
                    "montant": round(min(m, 19900) if sous_seuil else m, 2), "canal_initiation": "MOBILE" if cl["_mobile"] else "WEB",
                    "id_appareil": dev, "adresse_ip": cl["_ip"], "_fraude": type_f})
    else:                                                # VOL_TELEPHONE : téléphone déverrouillé, paiements en rafale
        dev = cl["_appareil_a"](ts0)
        t = ts0
        for _ in range(rng.randint(2, 7)):
            ops.append({"_ts": t, "client": cl, "type_operation": "PAIEMENT_MOBILE", "iban_beneficiaire": "",
                        "id_commercant": rng.choice(commercants_qr), "montant": round(rng.uniform(100, 1500), 2),
                        "canal_initiation": "MOBILE", "id_appareil": dev, "adresse_ip": gc.ip_maroc(rng), "_fraude": type_f})
            t += timedelta(minutes=rng.randint(10, 180))
    return ops, evts


def victimes_carte():
    """Clients victimes d'une fraude carte (phase 1), avec la date de l'opération : pour les fraudes multicanal."""
    fr = {l["id_operation"] for l in csv.DictReader(open(RACINE / "data" / "raw" / "phase1" / "fraudes_cartes.csv", encoding="utf-8"))}
    sortie = []
    with open(RACINE / "data" / "raw" / "phase1" / "operations_cartes.csv", encoding="utf-8") as f:
        for l in csv.DictReader(f):
            if l["id_operation"] in fr and l["horodatage_operation"]:
                sortie.append((l["id_client"], datetime.fromisoformat(l["horodatage_operation"])))
    return sortie


# ---------- moteur de règles actuel ----------

def regles(op, connus):
    r = []
    m = op["montant"]
    if op["type_operation"] == "VIREMENT_INSTANTANE":
        if m >= 50000:
            r.append(("R_MONTANT_TRES_ELEVE", 70))
        elif m >= 20000:
            r.append(("R_MONTANT_ELEVE", 45))
        if op["iban_beneficiaire"] not in connus["benef"]:
            r.append(("R_NOUVEAU_BENEFICIAIRE", 30))
    else:
        if m >= 3000:
            r.append(("R_MONTANT_ELEVE", 45))
        if connus["qr_1h"] >= 2:
            r.append(("R_RAFALE", 40))
    if op["id_appareil"] and op["id_appareil"] not in connus["app"]:
        r.append(("R_NOUVEL_APPAREIL", 30))
    if op["_ts"].hour < 5:
        r.append(("R_NUIT", 25))
    score = min(100, sum(p for _, p in r))
    return score, (max(r, key=lambda x: x[1])[0] if r else "")


DEFAUTS = [
    ("Q01", "id_operation", 0.004, "Doublon technique (ligne rechargée deux fois)"),
    ("Q02", "iban_beneficiaire", 0.002, "IBAN bénéficiaire tronqué"),
    ("Q03", "montant", 0.002, "Montant au format français"),
    ("Q04", "horodatage_operation", 0.0015, "Horodatage absent"),
    ("Q05", "id_client", 0.0015, "Identifiant client absent"),
]


def generer():
    rng = random.Random(GRAINE)
    clients = gc.generer_clients(random.Random(gc.GRAINE))     # exactement les clients du pilote cartes
    profils(rng, clients)
    par_id = {c["id_client"]: c for c in clients}
    commercants_qr = [f"QR{i:05d}" for i in range(1, 401)]
    mules = [iban_aleatoire(rng) for _ in range(NB_MULES)]
    ops, evts = [], []
    for cl in clients:
        o, e = activite_legitime(rng, cl, commercants_qr)
        ops += o
        evts += e
    duree = (FIN - DEBUT).total_seconds()
    cartes = victimes_carte()
    for _ in range(420):
        type_f = rng.choices(["PRISE_CONTROLE_COMPTE", "MANIPULATION", "VOL_TELEPHONE"], [35, 45, 20])[0]
        if type_f == "PRISE_CONTROLE_COMPTE" and rng.random() < 0.35 and cartes:
            id_client, t_carte = rng.choice(cartes)          # même hameçonnage que la fraude carte
            cl, ts0 = par_id[id_client], t_carte + timedelta(hours=rng.randint(6, 24 * 10))
        else:
            cl, ts0 = rng.choice(clients), DEBUT + timedelta(seconds=duree * rng.random() ** 0.9)
        if type_f == "VOL_TELEPHONE" and not cl["_mobile"]:
            continue
        if ts0 > FIN or ts0 < DEBUT:
            continue
        o, e = episode(rng, cl, ts0, mules, commercants_qr, type_f)
        ops += [x for x in o if x["_ts"] <= FIN]
        evts += [x for x in e if x["_ts"] <= FIN]

    ops.sort(key=lambda x: x["_ts"])
    connus = {}
    lignes, fraudes, non_declarees = [], [], 0
    for k, op in enumerate(ops, 1):
        cl = op["client"]
        c = connus.setdefault(cl["id_client"], {"benef": set(cl["_benefs"][:4]), "app": {cl["_tel"][0]}, "qr": []})
        c["qr"] = [t for t in c["qr"] if (op["_ts"] - t).total_seconds() < 3600]
        c["qr_1h"] = len(c["qr"])
        score, regle = regles(op, c)
        alerte = score >= SEUIL_ALERTE
        instant = op["type_operation"] == "VIREMENT_INSTANTANE"
        # détection tardive (p. 28) : sur un virement instantané, l'alerte des règles arrive après l'exécution
        statut = "EXECUTE" if (instant or not alerte) else "REFUSE"
        if op["iban_beneficiaire"]:
            c["benef"].add(op["iban_beneficiaire"])
        if op["id_appareil"]:
            c["app"].add(op["id_appareil"])
        if op["type_operation"] == "PAIEMENT_MOBILE":
            c["qr"].append(op["_ts"])
        id_op = f"OV{op['_ts']:%Y%m}{k:07d}"
        lignes.append({"id_operation": id_op, "horodatage_operation": op["_ts"].strftime("%Y-%m-%d %H:%M:%S"),
                       "type_operation": op["type_operation"], "id_client": cl["id_client"], "iban_emetteur": cl["_iban"],
                       "iban_beneficiaire": op["iban_beneficiaire"], "id_commercant": op["id_commercant"],
                       "montant": f"{op['montant']:.2f}", "devise": "MAD", "canal_initiation": op["canal_initiation"],
                       "id_appareil": op["id_appareil"], "adresse_ip": op["adresse_ip"], "score_moteur_regles": str(score),
                       "regle_principale": regle if alerte else "", "alerte_generee": "O" if alerte else "N",
                       "moment_alerte": ("APRES_EXECUTION" if instant else "AVANT_EXECUTION") if alerte else "",
                       "statut_operation": statut, "date_chargement": DATE_CHARGEMENT})
        if op["_fraude"]:
            if rng.random() < TAUX_NON_DECLAREE:
                non_declarees += 1
                continue
            bloque = statut == "REFUSE"
            fraudes.append({"id_operation": id_op, "date_confirmation": (op["_ts"] + timedelta(days=rng.randint(1, 30))).strftime("%Y-%m-%d"),
                            "type_fraude": op["_fraude"], "montant_perdu": "0.00" if bloque else f"{op['montant']:.2f}",
                            "source_detection": "MOTEUR_REGLES" if alerte else rng.choice(["CLIENT", "CLIENT", "BANQUE_BENEFICIAIRE"])})

    evts.sort(key=lambda x: x["_ts"])
    lignes_evt = [{"id_evenement": f"EV{k:08d}", "horodatage_evenement": e["_ts"].strftime("%Y-%m-%d %H:%M:%S"),
                   "id_client": e["client"]["id_client"], "type_evenement": e["type_evenement"], "id_appareil": e["id_appareil"],
                   "adresse_ip": e["adresse_ip"], "resultat": e["resultat"]} for k, e in enumerate(evts, 1)]

    manifeste, brutes = [], []
    for l in lignes:
        brutes.append(l)
        for code, col, taux, desc in DEFAUTS:
            if rng.random() >= taux:
                continue
            if code == "Q01":
                brutes.append(dict(l))
            elif code == "Q02" and l["iban_beneficiaire"]:
                l["iban_beneficiaire"] = l["iban_beneficiaire"][:-3]
            elif code == "Q03":
                ent, dec = l["montant"].split(".")
                l["montant"] = f"{int(ent):,}".replace(",", " ") + "," + dec
            elif code == "Q04":
                l["horodatage_operation"] = ""
            elif code == "Q05":
                l["id_client"] = ""
            else:
                continue
            manifeste.append({"code_defaut": code, "id_operation": l["id_operation"], "colonne": col, "description": desc})

    SORTIE.mkdir(parents=True, exist_ok=True)
    gc.ecrire_csv(SORTIE / "comptes_clients.csv", [{"id_client": c["id_client"], "iban": c["_iban"], "banque_mobile": "O" if c["_mobile"] else "N"} for c in clients],
                  ["id_client", "iban", "banque_mobile"])
    gc.ecrire_csv(SORTIE / "operations_canaux.csv", brutes, COLONNES_OPS)
    gc.ecrire_csv(SORTIE / "evenements_mobile.csv", lignes_evt, COLONNES_EVT)
    gc.ecrire_csv(SORTIE / "fraudes_canaux.csv", fraudes, COLONNES_FRAUDES)
    gc.ecrire_csv(SORTIE / "manifeste_defauts_phase2.csv", manifeste, ["code_defaut", "id_operation", "colonne", "description"])
    print(f"{len(clients)} clients, {len(lignes)} opérations ({len(brutes)} lignes brutes), {len(lignes_evt)} événements mobiles, "
          f"{len(fraudes)} fraudes étiquetées, {non_declarees} non déclarées, {len(manifeste)} défauts")


if __name__ == "__main__":
    generer()
