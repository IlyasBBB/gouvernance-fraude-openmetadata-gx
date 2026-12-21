"""Phase 1 : génère l'historique des opérations cartes des particuliers (banque fictive).

Périmètre fixé par la fiche cas d'usage du cours (p. 29) : cartes des particuliers, hors entreprises.
Période : 24 mois d'historique étiqueté (critère de sortie de la phase 0, p. 31 et 33)
suivis des 6 mois du pilote (p. 31 : « modèle de scoring en parallèle des règles »).

Sorties dans data/raw/phase1/ :
- clients_cartes.csv : référentiel des porteurs de carte (données personnelles)
- operations_cartes.csv : extraction du système monétique, avec le score du moteur de règles actuel
- fraudes_cartes.csv : fraudes confirmées par l'équipe fraude (étiquettes)
- manifeste_defauts_phase1.csv : défauts de qualité injectés (vérité terrain pour la porte qualité)

Ce qui rend le jeu crédible (et pas trivial) :
- chaque client a ses habitudes (montant, heures, commerces, appareil, voyages) ;
- une partie des opérations légitimes ressemble à de la fraude (voyage, gros achat, nouveau téléphone, travail de nuit) ;
- les fraudeurs s'adaptent aux règles figées (cours p. 28 : « les fraudeurs les contournent en quelques
  semaines ») : moins d'étranger et de nuit, montants juste sous le seuil, fractionnement en petits achats.

Toutes les données sont fictives. La graine est fixe : deux exécutions donnent les mêmes fichiers.
"""
import csv
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

GRAINE = 2027
NB_CLIENTS = 3000
DEBUT_CHAUFFE = datetime(2023, 11, 1)   # 6 mois d'opérations qui servent seulement à connaître les habitudes
DEBUT = datetime(2024, 5, 1)
DEBUT_PILOTE = datetime(2026, 5, 1)
FIN = datetime(2026, 10, 31, 23, 59, 59)
DATE_CHARGEMENT = "2026-12-20"
OPERATIONS_PAR_MOIS = 2.5          # moyenne par client, très variable d'un client à l'autre
NB_EPISODES_FRAUDE = 450           # une carte compromise = un épisode de 1 à 6 opérations
SEUIL_ALERTE = 70                  # moteur de règles actuel (inchangé depuis la phase 0)
TAUX_FRAUDE_NON_DECLAREE = 0.08    # petites fraudes que le client ne remarque pas (cours p. 28 : fraudes non étiquetées)

RACINE = Path(__file__).resolve().parents[2]
SORTIE = RACINE / "data" / "raw" / "phase1"

COLONNES_OPERATIONS = [
    "id_operation", "horodatage_operation", "montant", "devise", "numero_carte", "id_client",
    "type_operation", "mode_saisie", "id_commercant", "mcc", "ville_operation", "pays_operation",
    "id_appareil", "adresse_ip", "score_moteur_regles", "regle_principale", "alerte_generee",
    "statut_operation", "date_chargement",
]
COLONNES_CLIENTS = [
    "id_client", "nom_client", "prenom_client", "cin", "date_naissance", "ville_residence",
    "region", "numero_carte", "date_emission_carte",
]
COLONNES_FRAUDES = [
    "id_operation", "date_confirmation", "type_fraude", "montant_perdu", "source_detection",
]

NOMS = ["Benjelloun", "El Amrani", "Alaoui", "Bennani", "Tazi", "Chraibi", "El Idrissi", "Berrada",
        "Lahlou", "Fassi Fihri", "Ouazzani", "Kettani", "Bouzid", "Ait Ouahmane", "Ziani", "Naciri",
        "Sqalli", "Lamrani", "El Mansouri", "Hajji", "Bakkali", "Cherkaoui", "Raji", "Belkadi",
        "Amzil", "Tahiri", "Mouline", "Benkirane", "El Ouardi", "Zerouali", "Haddaoui", "Skalli"]
PRENOMS = ["Salma", "Youssef", "Imane", "Mehdi", "Khadija", "Omar", "Nadia", "Hamza", "Sara", "Anas",
           "Meryem", "Ayoub", "Fatima Zahra", "Rachid", "Houda", "Karim", "Zineb", "Amine", "Leila",
           "Othmane", "Hind", "Reda", "Asmae", "Soufiane", "Ghita", "Nour", "Adil", "Samira", "Hicham"]
# ville -> région administrative
VILLES = {"Casablanca": "Casablanca-Settat", "Rabat": "Rabat-Salé-Kénitra", "Marrakech": "Marrakech-Safi",
          "Fès": "Fès-Meknès", "Tanger": "Tanger-Tétouan-Al Hoceïma", "Agadir": "Souss-Massa",
          "Meknès": "Fès-Meknès", "Oujda": "Oriental", "Kénitra": "Rabat-Salé-Kénitra",
          "Tétouan": "Tanger-Tétouan-Al Hoceïma", "El Jadida": "Casablanca-Settat", "Safi": "Marrakech-Safi",
          "Laâyoune": "Laâyoune-Sakia El Hamra", "Béni Mellal": "Béni Mellal-Khénifra"}
POIDS_VILLES = [30, 12, 10, 9, 9, 7, 5, 4, 4, 4, 3, 3, 2, 2]
PAYS_ETRANGERS = ["FR", "ES", "AE", "TR", "US", "GB", "SA", "IT"]
PAYS_FRAUDE = ["NG", "RO", "BR", "UA", "CN", "US", "FR", "TR"]
# mcc : (libellé, facteur de montant)
MCC = {"5411": ("Supermarché", 1.0), "5812": ("Restaurant", 0.8), "5541": ("Station-service", 1.0),
       "5311": ("Grand magasin", 1.6), "5732": ("Électronique", 3.0), "4111": ("Transport", 0.5),
       "5912": ("Pharmacie", 0.6), "4814": ("Télécom", 0.7), "5944": ("Bijouterie", 4.0),
       "7995": ("Jeux d'argent", 1.5), "5999": ("Commerce en ligne", 1.2), "7011": ("Hôtel", 3.0),
       "6011": ("Retrait DAB", 1.0)}
MCC_COURANTS = ["5411", "5812", "5541", "5311", "4111", "5912", "4814", "5999"]
POIDS_HEURES_JOUR = [1, 1, 1, 1, 1, 2, 4, 6, 8, 9, 9, 9, 10, 9, 8, 8, 8, 9, 10, 10, 8, 6, 4, 2]
POIDS_HEURES_NUIT = [6, 6, 5, 4, 3, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 4, 5, 6, 7, 8, 8, 8, 7, 6]
TYPES_FRAUDE = ["CARTE_VOLEE", "CONTREFACON_CARTE", "FRAUDE_ECOMMERCE", "FRACTIONNEMENT_ECOMMERCE"]


# ---------- identifiants fictifs ----------

def cle_luhn(chiffres: str) -> str:
    total = 0
    for i, c in enumerate(reversed(chiffres)):
        n = int(c)
        if i % 2 == 0:
            n *= 2
            n -= 9 if n > 9 else 0
        total += n
    return str((10 - total % 10) % 10)


def numero_carte(rng: random.Random) -> str:
    """Numéro de carte fictif de 16 chiffres, clé de Luhn valide, BIN fictif 4 9 9 9 ..."""
    corps = "499901" + f"{rng.randint(0, 10**9 - 1):09d}"
    return corps + cle_luhn(corps)


def cin_maroc(rng: random.Random) -> str:
    lettres = "".join(rng.choice("ABCDEFGHIJKLMNPRSTUWXYZ") for _ in range(rng.choice([1, 2])))
    return lettres + f"{rng.randint(10_000, 999_999)}"


def appareil(rng):
    return f"DEV-{rng.getrandbits(32):08x}"


def ip_maroc(rng):
    return f"196.{rng.choice([200, 206, 217])}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"


def ip_etrangere(rng):
    return f"{rng.choice([41, 45, 78, 91, 103, 185, 193])}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"


# ---------- clients et commerçants ----------

def generer_clients(rng):
    clients, cins, cartes = [], set(), set()
    villes = list(VILLES)
    for i in range(1, NB_CLIENTS + 1):
        cin = cin_maroc(rng)
        while cin in cins:
            cin = cin_maroc(rng)
        cins.add(cin)
        carte = numero_carte(rng)
        while carte in cartes:
            carte = numero_carte(rng)
        cartes.add(carte)
        ville = rng.choices(villes, POIDS_VILLES)[0]
        naissance = datetime(1948, 1, 1) + timedelta(days=rng.randint(0, 365 * 56))
        age = (DEBUT - naissance).days / 365.25
        clients.append({
            "id_client": f"CLI{i:07d}",
            "nom_client": rng.choice(NOMS),
            "prenom_client": rng.choice(PRENOMS),
            "cin": cin,
            "date_naissance": naissance.strftime("%Y-%m-%d"),
            "ville_residence": ville,
            "region": VILLES[ville],
            "numero_carte": carte,
            "date_emission_carte": (DEBUT_CHAUFFE - timedelta(days=rng.randint(30, 2500))).strftime("%Y-%m-%d"),
            # habitudes (non exportées)
            "_age": age,
            "_activite": rng.lognormvariate(math.log(OPERATIONS_PAR_MOIS) - 0.32, 0.8),
            "_mu": rng.gauss(5.3, 0.45) + (0.25 if 30 <= age <= 55 else 0.0),
            "_nuit": rng.random() < 0.12,
            "_part_web": min(0.7, max(0.0, rng.gauss(0.33 - 0.004 * (age - 40), 0.14))),
            "_voyageur": rng.random() < 0.15,
            "_appareils": [appareil(rng)],
            "_ip": ip_maroc(rng),
            "_mcc_favoris": rng.sample(MCC_COURANTS, 4),
        })
    return clients


def generer_commercants(rng):
    """Commerçants par code MCC et par lieu ; ceux du web ont un pays (Maroc ou étranger)."""
    commercants, k = {}, 0
    for mcc in MCC:
        for ville in list(VILLES) + PAYS_ETRANGERS + PAYS_FRAUDE:
            n = 6 if ville in VILLES else 2
            for _ in range(n):
                k += 1
                commercants.setdefault((mcc, ville), []).append(f"MER{k:06d}")
    return commercants


def instant(rng, jour, poids):
    h = rng.choices(range(24), poids)[0]
    return jour.replace(hour=h, minute=rng.randint(0, 59), second=rng.randint(0, 59))


# ---------- opérations légitimes ----------

def operations_legitimes(rng, cl, commercants):
    """Opérations du client depuis le début de la chauffe : des « sorties » (courses, plein, restaurant) de 1 à 4 opérations rapprochées."""
    ops = []
    nb_jours = (FIN - DEBUT_CHAUFFE).days + 1
    attendu = cl["_activite"] * nb_jours / 30.4 / 1.4          # 1,4 opération par sortie en moyenne
    n = max(1, int(rng.gauss(attendu, math.sqrt(attendu))))
    voyages = []
    if cl["_voyageur"]:
        for _ in range(rng.choice([1, 2, 3])):
            d = DEBUT_CHAUFFE + timedelta(days=rng.randint(0, nb_jours - 10))
            voyages.append((d, d + timedelta(days=rng.randint(3, 10)), rng.choice(PAYS_ETRANGERS)))
    poids = POIDS_HEURES_NUIT if cl["_nuit"] else POIDS_HEURES_JOUR

    def une_operation(ts, pays, ville, web):
        if web:
            mode, type_op = "ECOMMERCE", "ACHAT"
            mcc = rng.choice(["5999", "5999", "4814", "5732", "5311", "7011", "4111", "7995"])
            pays_op = "MA" if rng.random() < 0.8 else rng.choice(PAYS_ETRANGERS)
            if rng.random() < 0.05:            # nouveau téléphone, nouvel ordinateur, ordinateur du bureau
                cl["_appareils"].append(appareil(rng))
            dev = cl["_appareils"][-1] if rng.random() < 0.85 else rng.choice(cl["_appareils"])
            ip = cl["_ip"] if pays == "MA" and rng.random() < 0.85 else (ip_maroc(rng) if pays == "MA" else ip_etrangere(rng))
            pays = pays_op if pays == "MA" else pays
            ville = ville if pays == "MA" else ""
        else:
            dev, ip = "", ""
            if rng.random() < 0.18:
                mcc, type_op = "6011", "RETRAIT"
            else:
                mcc = rng.choice(cl["_mcc_favoris"]) if rng.random() < 0.7 else rng.choice(list(MCC)[:-1])
                type_op = "ACHAT"
            mode = rng.choices(["PUCE", "SANS_CONTACT", "PISTE"], [60, 36, 4] if pays == "MA" else [60, 25, 15])[0]
        montant = rng.lognormvariate(cl["_mu"] + math.log(MCC[mcc][1]), 0.85)
        if rng.random() < 0.015:               # gros achat ponctuel (électroménager, voyage, bijou)
            montant *= rng.uniform(5, 20)
        if type_op == "RETRAIT":
            montant = max(100, round(montant * 1.5 / 100) * 100)
        if mode == "SANS_CONTACT":
            montant = min(montant, rng.uniform(120, 600))
        lieu = ville if ville in VILLES else (pays if pays != "MA" else cl["ville_residence"])
        return {
            "_ts": ts, "montant": round(max(montant, 5.0), 2), "client": cl, "type_operation": type_op,
            "mode_saisie": mode, "id_commercant": rng.choice(commercants[(mcc, lieu)]), "mcc": mcc,
            "ville_operation": ville if pays == "MA" else "", "pays_operation": pays,
            "id_appareil": dev, "adresse_ip": ip, "_fraude": None,
        }

    for _ in range(n):
        jour = DEBUT_CHAUFFE + timedelta(days=rng.randint(0, nb_jours - 1))
        ts = instant(rng, jour, poids)
        pays, ville = "MA", cl["ville_residence"] if rng.random() < 0.85 else rng.choice(list(VILLES))
        for d1, d2, p in voyages:
            if d1 <= ts <= d2:
                pays, ville = p, p
        web = rng.random() < cl["_part_web"]
        nb = rng.choices([1, 2, 3, 4], [70, 18, 8, 4])[0]
        for _ in range(nb):
            ops.append(une_operation(ts, pays, ville, web))
            ts += timedelta(minutes=rng.randint(3, 75))
            web = web if rng.random() < 0.8 else not web
    return ops


# ---------- fraudes : les fraudeurs s'adaptent aux règles ----------

def avancement(ts):
    """0 au début de l'historique, 1 à la fin du pilote."""
    return (ts - DEBUT).total_seconds() / (FIN - DEBUT).total_seconds()


def episode_fraude(rng, cl, commercants, ts0):
    a = avancement(ts0)
    poids_types = [32, 24 - 16 * a, 36, 6 + 40 * a]   # la contrefaçon piste recule, le fractionnement monte
    type_f = rng.choices(TYPES_FRAUDE, poids_types)[0]
    sous_seuil = rng.random() < 0.30 + 0.45 * a      # montant juste sous le seuil de la règle (5 000 MAD)
    etranger = rng.random() < 0.55 - 0.35 * a
    nuit = rng.random() < 0.35 - 0.20 * a
    patient = rng.random() < 0.15 + 0.35 * a          # le fraudeur espace ses opérations pour échapper aux règles de vitesse
    ops, ts = [], ts0

    def pas(mini, maxi):
        if patient:
            return timedelta(minutes=rng.randint(6 * 60, 3 * 24 * 60))
        return timedelta(minutes=rng.randint(mini, maxi))

    if nuit:
        ts = ts.replace(hour=rng.choice([0, 1, 2, 3, 4]))

    def ajouter(montant, mode, type_op, mcc, pays, ville, dev="", ip=""):
        lieu = pays if pays != "MA" else (ville or cl["ville_residence"])
        ops.append({
            "_ts": ts, "montant": round(montant, 2), "client": cl, "type_operation": type_op,
            "mode_saisie": mode, "id_commercant": rng.choice(commercants[(mcc, lieu)]), "mcc": mcc,
            "ville_operation": ville if pays == "MA" else "", "pays_operation": pays,
            "id_appareil": dev, "adresse_ip": ip, "_fraude": type_f,
        })

    if type_f == "CARTE_VOLEE":
        ville = cl["ville_residence"] if rng.random() < 0.7 else rng.choice(list(VILLES))
        code_vu = rng.random() < 0.4                # code confidentiel vu par-dessus l'épaule
        for _ in range(rng.randint(1, 3)):
            mcc = rng.choice(["5411", "5541", "5812", "5912", "5311"])
            if code_vu:                               # paiement à la puce, montant proche des habitudes du client
                ajouter(rng.lognormvariate(cl["_mu"] + 0.6, 0.6), "PUCE", "ACHAT", mcc, "MA", ville)
            else:                                     # paiements sans contact sous le plafond
                ajouter(rng.uniform(80, 590), "SANS_CONTACT", "ACHAT", mcc, "MA", ville)
            ts += pas(10, 180)
        if code_vu and rng.random() < 0.6:        # puis retrait
            ajouter(rng.choice([2000, 3000, 4000, 4900] if sous_seuil else [3000, 5000, 6000]), "PUCE", "RETRAIT", "6011", "MA", ville)
    elif type_f == "CONTREFACON_CARTE":
        pays = rng.choice(PAYS_FRAUDE) if etranger else "MA"
        ville = "" if pays != "MA" else rng.choice(list(VILLES))
        for _ in range(rng.randint(1, 4)):
            mcc = rng.choice(["5944", "5732", "5311", "6011"])
            m = rng.uniform(1500, 4990) if sous_seuil else rng.uniform(2000, 8000)
            ajouter(m if mcc != "6011" else round(m / 100) * 100, "PISTE", "RETRAIT" if mcc == "6011" else "ACHAT", mcc, pays, ville)
            ts += pas(10, 240)
    elif type_f == "FRAUDE_ECOMMERCE":
        dev = appareil(rng)
        pays = rng.choice(PAYS_FRAUDE) if etranger else "MA"
        ip = ip_etrangere(rng) if etranger or rng.random() < 0.5 else ip_maroc(rng)
        imitation = rng.random() < 0.35 + 0.25 * a   # le fraudeur imite les habitudes du client
        if not imitation:
            ajouter(rng.uniform(5, 40), "ECOMMERCE", "ACHAT", "5999", pays, "", dev, ip)     # achat test
            ts += pas(2, 30)
        for _ in range(rng.randint(1, 3)):
            if imitation:
                m = rng.lognormvariate(cl["_mu"] + 0.9, 0.6)
            else:
                m = rng.uniform(400, 4990) if sous_seuil else rng.uniform(1000, 7000)
            ajouter(m, "ECOMMERCE", "ACHAT", rng.choice(["5732", "4814", "7995", "5999", "7011", "5311"]), pays, "", dev, ip)
            ts += pas(10, 600)
    else:                                         # FRACTIONNEMENT : beaucoup de petits achats rapprochés
        dev = appareil(rng)
        ip = ip_maroc(rng) if rng.random() < 0.6 else ip_etrangere(rng)
        for _ in range(rng.randint(2, 6)):
            ajouter(rng.uniform(250, 1400), "ECOMMERCE", "ACHAT", rng.choice(["5999", "4814", "5732", "7995"]), "MA", "", dev, ip)
            ts += pas(5, 240)
    return ops


# ---------- moteur de règles actuel (règles figées, cours p. 28) ----------

def moteur_regles(op, appareils_connus):
    regles = []
    m = op["montant"]
    if m >= 10_000:
        regles.append(("R_MONTANT_TRES_ELEVE", 70))
    elif m >= 5_000:
        regles.append(("R_MONTANT_ELEVE", 45))
    elif m >= 2_000:
        regles.append(("R_MONTANT_MOYEN", 20))
    if op["pays_operation"] != "MA":
        regles.append(("R_PAYS_ETRANGER", 50))
    if op["_ts"].hour < 5:
        regles.append(("R_HORAIRE_NUIT", 30))
    if op["mcc"] in ("5944", "7995", "5732", "7011"):
        regles.append(("R_MCC_RISQUE", 20))
    if op["mode_saisie"] == "PISTE":
        regles.append(("R_PISTE_MAGNETIQUE", 25))
    if op["type_operation"] == "RETRAIT" and m >= 3_000:
        regles.append(("R_RETRAIT_ELEVE", 30))
    if op["mode_saisie"] == "ECOMMERCE" and op["id_appareil"] and op["id_appareil"] not in appareils_connus:
        regles.append(("R_NOUVEL_APPAREIL", 30))
    score = min(100, sum(p for _, p in regles))
    principale = max(regles, key=lambda r: r[1])[0] if regles else ""
    return score, principale


# ---------- défauts de qualité (vérité terrain de la porte qualité) ----------

DEFAUTS = [
    # code, colonne, taux, description
    ("P01", "id_operation", 0.004, "Doublon technique (ligne rechargée deux fois)"),
    ("P02", "mcc", 0.003, "Code MCC absent"),
    ("P03", "montant", 0.002, "Montant au format français (1 234,56)"),
    ("P04", "pays_operation", 0.002, "Code pays en minuscules"),
    ("P05", "numero_carte", 0.0015, "Numéro de carte tronqué (clé de Luhn fausse)"),
    ("P06", "horodatage_operation", 0.0015, "Horodatage absent"),
]


def injecter_defauts(rng, lignes):
    manifeste, sortie = [], []
    for ligne in lignes:
        sortie.append(ligne)
        for code, col, taux, desc in DEFAUTS:
            if rng.random() >= taux:
                continue
            if code == "P01":
                sortie.append(dict(ligne))
            elif code == "P02":
                ligne["mcc"] = ""
            elif code == "P03":
                ent, dec = ligne["montant"].split(".")
                ligne["montant"] = f"{int(ent):,}".replace(",", " ") + "," + dec
            elif code == "P04":
                ligne["pays_operation"] = ligne["pays_operation"].lower()
            elif code == "P05":
                ligne["numero_carte"] = ligne["numero_carte"][:-1] + str((int(ligne["numero_carte"][-1]) + 1) % 10)
            elif code == "P06":
                ligne["horodatage_operation"] = ""
            manifeste.append({"code_defaut": code, "id_operation": ligne["id_operation"], "colonne": col, "description": desc})
    return sortie, manifeste


def ecrire_csv(chemin, lignes, colonnes):
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=colonnes, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(lignes)


def generer():
    rng = random.Random(GRAINE)
    clients = generer_clients(rng)
    commercants = generer_commercants(rng)
    ops = []
    for cl in clients:
        ops.extend(operations_legitimes(rng, cl, commercants))
    duree = (FIN - DEBUT).total_seconds()
    for _ in range(NB_EPISODES_FRAUDE):
        # la fraude augmente un peu avec le temps (u^0.92 pousse les dates vers la fin)
        ts0 = DEBUT + timedelta(seconds=duree * rng.random() ** 0.92)
        cl = rng.choice(clients)
        ops.extend(o for o in episode_fraude(rng, cl, commercants, ts0) if o["_ts"] <= FIN)
    ops.sort(key=lambda o: o["_ts"])

    appareils_connus = {}
    lignes, fraudes, non_declarees = [], [], 0
    for k, op in enumerate(ops, 1):
        cl = op["client"]
        connus = appareils_connus.setdefault(cl["id_client"], set())
        score, regle = moteur_regles(op, connus)
        if op["id_appareil"]:
            connus.add(op["id_appareil"])
        alerte = score >= SEUIL_ALERTE
        id_op = f"OC{op['_ts']:%Y%m}{k:07d}"
        lignes.append({
            "id_operation": id_op,
            "horodatage_operation": op["_ts"].strftime("%Y-%m-%d %H:%M:%S"),
            "montant": f"{op['montant']:.2f}", "devise": "MAD",
            "numero_carte": cl["numero_carte"], "id_client": cl["id_client"],
            "type_operation": op["type_operation"], "mode_saisie": op["mode_saisie"],
            "id_commercant": op["id_commercant"], "mcc": op["mcc"],
            "ville_operation": op["ville_operation"], "pays_operation": op["pays_operation"],
            "id_appareil": op["id_appareil"], "adresse_ip": op["adresse_ip"],
            "score_moteur_regles": str(score), "regle_principale": regle if alerte else "",
            "alerte_generee": "O" if alerte else "N",
            # alerte = opération refusée en temps réel (blocage préventif avant débit, cours p. 32)
            "statut_operation": "REFUSEE" if alerte else rng.choices(["ACCEPTEE", "ANNULEE"], [98, 2])[0],
            "date_chargement": DATE_CHARGEMENT,
        })
        if op["_fraude"] and rng.random() < TAUX_FRAUDE_NON_DECLAREE:
            non_declarees += 1                       # le client n'a rien vu : l'opération reste « légitime »
        elif op["_fraude"]:
            delai = rng.randint(1, 40)
            fraudes.append({
                "id_operation": id_op,
                "date_confirmation": (op["_ts"] + timedelta(days=delai)).strftime("%Y-%m-%d"),
                "type_fraude": op["_fraude"],
                "montant_perdu": "0.00" if alerte else f"{op['montant']:.2f}",
                "source_detection": "MOTEUR_REGLES" if alerte else rng.choice(["CLIENT", "CLIENT", "BANQUE_CORRESPONDANTE"]),
            })

    lignes_brutes, manifeste = injecter_defauts(rng, lignes)
    # deux défauts d'étiquetage : fraude datée avant l'opération, fraude sur une opération inconnue
    for f in rng.sample(fraudes, 4):
        f["date_confirmation"] = "2024-01-15"
        manifeste.append({"code_defaut": "P07", "id_operation": f["id_operation"], "colonne": "date_confirmation",
                          "description": "Confirmation datée avant l'opération"})
    for i in range(3):
        fantome = f"OC202605{9_900_000 + i:07d}"
        fraudes.append({"id_operation": fantome, "date_confirmation": "2026-06-10", "type_fraude": "CARTE_VOLEE",
                        "montant_perdu": "1500.00", "source_detection": "CLIENT"})
        manifeste.append({"code_defaut": "P08", "id_operation": fantome, "colonne": "id_operation",
                          "description": "Fraude rattachée à une opération inexistante"})

    SORTIE.mkdir(parents=True, exist_ok=True)
    ecrire_csv(SORTIE / "clients_cartes.csv", clients, COLONNES_CLIENTS)
    ecrire_csv(SORTIE / "operations_cartes.csv", lignes_brutes, COLONNES_OPERATIONS)
    ecrire_csv(SORTIE / "fraudes_cartes.csv", fraudes, COLONNES_FRAUDES)
    ecrire_csv(SORTIE / "manifeste_defauts_phase1.csv", manifeste, ["code_defaut", "id_operation", "colonne", "description"])
    print(f"fraudes simulées jamais déclarées (absentes des étiquettes) : {non_declarees}")
    return clients, lignes, lignes_brutes, fraudes, manifeste


if __name__ == "__main__":
    clients, lignes, brutes, fraudes, manifeste = generer()
    nb_fraudes = sum(1 for f in fraudes if not f["id_operation"].startswith("OC202605990"))
    print(f"{len(clients)} clients, {len(lignes)} opérations ({len(brutes)} lignes brutes), "
          f"{nb_fraudes} fraudes étiquetées, {len(manifeste)} défauts injectés")
