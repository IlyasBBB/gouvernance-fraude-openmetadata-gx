"""Génère le jeu de données fictif du cas fraude (banque de détail marocaine).

Sorties dans data/raw/ :
- transactions.csv : extraction « à plat » du système monétique, avec défauts injectés
- alertes.csv : sorties du moteur de règles (environ 9 alertes sur 10 en faux positif)
- fraudes_averees.csv : fraudes confirmées par l'équipe fraude, 24 mois d'historique
- manifeste_defauts.csv : vérité terrain, un défaut injecté par ligne du manifeste
- jeu_fraude_fictif.xlsx : les trois fichiers + un onglet dictionnaire

Toutes les données sont fictives. La graine est fixe : deux exécutions donnent les mêmes fichiers.
"""
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

GRAINE = 2026
NB_CLIENTS = 1200
NB_TRANSACTIONS = 10_000
DEBUT = datetime(2025, 1, 1)
FIN = datetime(2026, 12, 19, 23, 59, 59)
DATE_CHARGEMENT = "2026-12-20"
TAUX_FRAUDE = 0.012
SEUIL_ALERTE = 70

RACINE = Path(__file__).resolve().parents[2]
SORTIE = RACINE / "data" / "raw"

COLONNES = [
    "id_transaction", "horodatage_transaction", "montant", "devise", "canal",
    "type_operation", "statut_transaction", "id_client", "nom_client", "prenom_client",
    "cin", "date_naissance", "telephone", "email", "iban", "id_commercant", "mcc",
    "ville_transaction", "pays_transaction", "id_appareil", "adresse_ip",
    "score_moteur_regles", "alerte_generee", "date_chargement",
]
# Les 20 champs clés du critère « complétude ≥ 98 % » (cours p. 33)
CHAMPS_CLES = [c for c in COLONNES if c not in ("telephone", "email", "id_appareil", "adresse_ip")]

NOMS = ["Benjelloun", "El Amrani", "Alaoui", "Bennani", "Tazi", "Chraibi", "El Idrissi", "Berrada",
        "Lahlou", "Fassi Fihri", "Ouazzani", "Kettani", "Bouzid", "Ait Ouahmane", "Ziani", "Naciri",
        "Sqalli", "Lamrani", "El Mansouri", "Hajji", "Bakkali", "Cherkaoui", "Raji", "Belkadi",
        "Amzil", "Tahiri", "Mouline", "Squalli", "Benkirane", "El Ouardi"]
PRENOMS = ["Salma", "Youssef", "Imane", "Mehdi", "Khadija", "Omar", "Nadia", "Hamza", "Sara", "Anas",
           "Meryem", "Ayoub", "Fatima Zahra", "Rachid", "Houda", "Karim", "Zineb", "Amine", "Leila",
           "Othmane", "Hind", "Reda", "Asmae", "Soufiane", "Ghita", "Ilyas", "Nour", "Adil", "Samira", "Hicham"]
VILLES = ["Casablanca", "Rabat", "Marrakech", "Fès", "Tanger", "Agadir", "Meknès", "Oujda",
          "Kénitra", "Tétouan", "El Jadida", "Safi"]
POIDS_VILLES = [30, 12, 10, 9, 9, 7, 5, 4, 4, 4, 3, 3]
# Code ville sur 3 chiffres dans le RIB (valeurs fictives)
CODES_VILLES = {v: f"{780 + i * 3:03d}" for i, v in enumerate(VILLES)}
CODES_BANQUES = ["007", "011", "013", "021", "022", "145", "190", "225", "230", "350"]
PAYS_ETRANGERS = ["FR", "ES", "AE", "TR", "NG", "US", "GB", "CN"]
MCC = {"5411": "Supermarché", "5812": "Restaurant", "5541": "Station-service", "5311": "Grand magasin",
       "5732": "Électronique", "4111": "Transport", "5912": "Pharmacie", "4814": "Télécom",
       "5944": "Bijouterie", "7995": "Jeux d'argent", "6011": "Retrait DAB", "4829": "Transfert d'argent"}
CANAUX = {"CARTE": ["ACHAT", "RETRAIT"], "VIREMENT_INSTANTANE": ["VIREMENT"], "MOBILE": ["PAIEMENT_MOBILE", "VIREMENT"]}
TYPES_FRAUDE = ["CARTE_VOLEE", "CONTREFACON_CARTE", "PRISE_CONTROLE_COMPTE", "PHISHING", "USURPATION_IDENTITE"]


# ---------- identifiants marocains valides ----------

def cle_rib(rib22: str) -> str:
    """Clé RIB sur 2 chiffres : 97 - (RIB sans clé × 100 mod 97)."""
    return f"{97 - (int(rib22) * 100) % 97:02d}"


def iban_maroc(code_banque: str, code_ville: str, compte: str) -> str:
    """IBAN marocain : MA + 2 chiffres de contrôle + RIB de 24 chiffres (longueur 28)."""
    rib22 = code_banque + code_ville + compte
    rib = rib22 + cle_rib(rib22)
    controle = 98 - int(rib + "2210" + "00") % 97  # M=22, A=10
    return f"MA{controle:02d}{rib}"


def iban_valide(iban: str) -> bool:
    if len(iban) != 28 or not iban.startswith("MA") or not iban[2:].isdigit():
        return False
    return int(iban[4:] + "2210" + iban[2:4]) % 97 == 1


def cin_maroc(rng: random.Random) -> str:
    lettres = "".join(rng.choice("ABCDEFGHIJKLMNPRSTUWXYZ") for _ in range(rng.choice([1, 2])))
    return lettres + str(rng.randint(10_000, 999_999)).zfill(rng.choice([5, 6]))[-6:]


# ---------- génération saine ----------

def generer_clients(rng):
    clients, cins = [], set()
    for i in range(1, NB_CLIENTS + 1):
        nom, prenom = rng.choice(NOMS), rng.choice(PRENOMS)
        cin = cin_maroc(rng)
        while cin in cins:
            cin = cin_maroc(rng)
        cins.add(cin)
        ville = rng.choices(VILLES, POIDS_VILLES)[0]
        naissance = datetime(1950, 1, 1) + timedelta(days=rng.randint(0, 365 * 55))
        compte = f"{rng.randint(0, 10**16 - 1):016d}"
        email_nom = f"{prenom[0]}.{nom}".lower().replace(" ", "")
        clients.append({
            "id_client": f"CLI{i:07d}",
            "nom_client": nom,
            "prenom_client": prenom,
            "cin": cin,
            "date_naissance": naissance.strftime("%Y-%m-%d"),
            "telephone": f"+2126{rng.randint(10_000_000, 99_999_999)}",
            "email": f"{email_nom}{rng.randint(1, 99)}@exemple.ma",
            "iban": iban_maroc(rng.choice(CODES_BANQUES), CODES_VILLES[ville], compte),
            "ville": ville,
            "appareil": f"DEV-{rng.getrandbits(32):08x}",
            "ip": f"196.{rng.choice([200, 206, 217])}.{rng.randint(0, 255)}.{rng.randint(1, 254)}",
        })
    return clients


def horodatage_aleatoire(rng, nuit=False):
    jour = DEBUT + timedelta(days=rng.randint(0, (FIN - DEBUT).days))
    heure = rng.choice([0, 1, 2, 3, 4]) if nuit else rng.choices(range(24), [1, 1, 1, 1, 1, 2, 4, 6, 8, 9, 9, 9, 10, 9, 8, 8, 8, 9, 10, 10, 8, 6, 4, 2])[0]
    return jour.replace(hour=heure, minute=rng.randint(0, 59), second=rng.randint(0, 59))


def generer_transactions(rng, clients):
    transactions, fraudes = [], []
    commercants = [f"MER{i:06d}" for i in range(1, 801)]
    for i in range(1, NB_TRANSACTIONS + 1):
        cl = rng.choice(clients)
        fraude = rng.random() < TAUX_FRAUDE
        canal = rng.choices(list(CANAUX), [65, 15, 20])[0]
        type_op = rng.choice(CANAUX[canal])
        mcc = "6011" if type_op == "RETRAIT" else ("4829" if type_op == "VIREMENT" else rng.choice(list(MCC)[:10]))
        montant = round(rng.lognormvariate(5.6, 1.0), 2)
        pays, ville, appareil, ip = "MA", cl["ville"], cl["appareil"], cl["ip"]
        ts = horodatage_aleatoire(rng)
        score = rng.randint(0, 60)
        if fraude:
            # motifs plausibles : nuit, gros montant, étranger, nouvel appareil
            ts = horodatage_aleatoire(rng, nuit=rng.random() < 0.6)
            montant = round(rng.uniform(3_000, 45_000), 2)
            if rng.random() < 0.5:
                pays, ville = rng.choice(PAYS_ETRANGERS), ""
            if rng.random() < 0.7:
                appareil = f"DEV-{rng.getrandbits(32):08x}"
                ip = f"{rng.randint(11, 223)}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
            if mcc not in ("6011", "4829"):
                mcc = rng.choice(["5732", "5944", "7995"])
            # le moteur de règles actuel ne bloque qu'environ 40 % de la fraude (cours p. 28)
            score = rng.randint(70, 100) if rng.random() < 0.40 else rng.randint(20, 69)
        elif rng.random() < 0.045:
            score = rng.randint(70, 95)  # faux positifs du moteur
        if pays != "MA" and not ville:
            ville = {"FR": "Paris", "ES": "Madrid", "AE": "Dubaï", "TR": "Istanbul", "NG": "Lagos",
                     "US": "New York", "GB": "Londres", "CN": "Shenzhen"}[pays]
        alerte = score >= SEUIL_ALERTE
        statut = "REFUSEE" if alerte and rng.random() < 0.5 else rng.choices(["ACCEPTEE", "ANNULEE"], [97, 3])[0]
        tx = {
            "id_transaction": f"TX{ts.year}{i:07d}",
            "horodatage_transaction": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "montant": f"{montant:.2f}",
            "devise": "MAD",
            "canal": canal,
            "type_operation": type_op,
            "statut_transaction": statut,
            "id_client": cl["id_client"],
            "nom_client": cl["nom_client"],
            "prenom_client": cl["prenom_client"],
            "cin": cl["cin"],
            "date_naissance": cl["date_naissance"],
            "telephone": cl["telephone"],
            "email": cl["email"],
            "iban": cl["iban"],
            "id_commercant": rng.choice(commercants),
            "mcc": mcc,
            "ville_transaction": ville,
            "pays_transaction": pays,
            "id_appareil": appareil,
            "adresse_ip": ip,
            "score_moteur_regles": str(score),
            "alerte_generee": "O" if alerte else "N",
            "date_chargement": DATE_CHARGEMENT,
        }
        transactions.append(tx)
        if fraude:
            fraudes.append((tx, ts, montant, alerte))
    return transactions, fraudes


def generer_alertes_et_fraudes(rng, transactions, fraudes):
    ids_fraude = {tx["id_transaction"] for tx, *_ in fraudes}
    alertes = []
    for tx in transactions:
        if tx["alerte_generee"] != "O":
            continue
        ts = datetime.strptime(tx["horodatage_transaction"], "%Y-%m-%d %H:%M:%S") + timedelta(seconds=rng.randint(1, 30))
        if tx["id_transaction"] in ids_fraude:
            conclusion = "FRAUDE_AVEREE"
        elif ts > FIN - timedelta(days=10):
            conclusion = "EN_COURS"
        else:
            conclusion = "FAUX_POSITIF"
        alertes.append({
            "id_alerte": f"AL{len(alertes) + 1:06d}",
            "id_transaction": tx["id_transaction"],
            "regle_declenchee": rng.choice(["R_MONTANT_ELEVE", "R_PAYS_RISQUE", "R_HORAIRE_NUIT", "R_NOUVEL_APPAREIL", "R_RAFALE"]),
            "score": tx["score_moteur_regles"],
            "horodatage_alerte": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "statut_investigation": "OUVERTE" if conclusion == "EN_COURS" else "CLOTUREE",
            "conclusion": conclusion,
        })
    fraudes_averees = []
    for tx, ts, montant, alerte in fraudes:
        confirmation = ts + timedelta(days=rng.randint(1, 20))
        fraudes_averees.append({
            "id_transaction": tx["id_transaction"],
            "date_confirmation": min(confirmation, FIN).strftime("%Y-%m-%d"),
            "type_fraude": rng.choice(TYPES_FRAUDE),
            "montant_perdu": "0.00" if tx["statut_transaction"] == "REFUSEE" else f"{montant:.2f}",
            "source_detection": "MOTEUR_REGLES" if alerte else rng.choice(["CLIENT", "CLIENT", "BANQUE_CORRESPONDANTE"]),
        })
    return alertes, fraudes_averees


# ---------- injection des défauts (architecture §6) ----------

def _date_mauvais_format(rng, valeur):
    d = datetime.strptime(valeur, "%Y-%m-%d %H:%M:%S")
    return rng.choice([d.strftime("%d/%m/%Y %H:%M"), d.strftime("%m-%d-%Y %H:%M:%S"),
                       d.strftime("%Y%m%d"), str(int(d.replace(tzinfo=timezone.utc).timestamp()))])


def _montant_fr(valeur):
    entier, dec = valeur.split(".")
    groupes = f"{int(entier):,}".replace(",", " ")
    return f"{groupes},{dec}"


def _iban_mal_forme(rng, v):
    return rng.choice([v[2:], " ".join(v[i:i + 4] for i in range(0, 28, 4)), v[:-1], v + "7"])


def _iban_cle_fausse(v):
    cle = int(v[2:4])
    return f"MA{(cle + 1) % 100:02d}{v[4:]}" if cle < 97 else f"MA{cle - 1:02d}{v[4:]}"


def _cin_mal_forme(rng, v):
    return rng.choice([v.lower(), v[:1] + " " + v[1:], v + "00", " " + v])


DEFAUTS = [
    # code, colonne, taux, transformation (rng, valeur) -> nouvelle valeur
    ("D03", "montant", 0.012, lambda r, v: ""),
    ("D04", "montant", 0.009, lambda r, v: r.choice(["0.00", f"-{v}"])),
    ("D05", "montant", 0.015, lambda r, v: _montant_fr(v)),
    ("D06", "horodatage_transaction", 0.06, _date_mauvais_format),
    ("D07", "horodatage_transaction", 0.007, lambda r, v: ""),
    ("D08", "horodatage_transaction", 0.003, lambda r, v: r.choice(["2031-06-15 10:20:00", "1900-01-01 00:00:00"])),
    ("D09", "cin", 0.015, lambda r, v: ""),
    ("D10", "cin", 0.015, _cin_mal_forme),
    ("D11", "iban", 0.012, _iban_mal_forme),
    ("D12", "iban", 0.008, lambda r, v: _iban_cle_fausse(v)),
    ("D13", "canal", 0.02, lambda r, v: r.choice(["cb", "Carte", "VIR", "mobile"])),
    ("D14", "devise", 0.01, lambda r, v: r.choice(["Dh", "mad", "€", "DH"])),
    ("D15", "nom_client", 0.01, lambda r, v: r.choice(["", "  ", f"  {v} "])),
    ("D16", "email", 0.01, lambda r, v: r.choice([v.replace("@", ""), v.replace(".ma", ""), v.split("@")[0] + "@"])),
]


def injecter_defauts(rng, transactions):
    manifeste = []
    n = len(transactions)
    colonnes_touchees = {}  # (index, colonne) déjà modifiée : un seul défaut par cellule
    for code, col, taux, transfo in DEFAUTS:
        cibles = [i for i in range(n) if (i, col) not in colonnes_touchees]
        for i in rng.sample(cibles, round(n * taux)):
            avant = transactions[i][col]
            transactions[i][col] = transfo(rng, avant)
            colonnes_touchees[(i, col)] = code
            manifeste.append({"id_transaction": transactions[i]["id_transaction"], "code_defaut": code,
                              "colonne": col, "valeur_injectee": transactions[i][col], "valeur_attendue": avant})

    # Doublons ajoutés en fin de fichier, à partir de lignes sans autre défaut
    saines = [i for i in range(n) if not any((i, c) in colonnes_touchees for c in COLONNES)]
    sources = rng.sample(saines, round(n * 0.010) + round(n * 0.008))
    nb_d01 = round(n * 0.010)
    doublons = []
    for k, i in enumerate(sources):
        copie = dict(transactions[i])
        if k < nb_d01:
            code, col, attendu = "D01", "toutes", "ligne en double à supprimer"
        else:
            # même opération rechargée sous un nouvel identifiant
            copie["id_transaction"] = f"TX{copie['id_transaction'][2:6]}{9_000_000 + k:07d}"
            code, col, attendu = "D02", "id_transaction", transactions[i]["id_transaction"]
        doublons.append(copie)
        manifeste.append({"id_transaction": copie["id_transaction"], "code_defaut": code, "colonne": col,
                          "valeur_injectee": copie["id_transaction"], "valeur_attendue": attendu})
    # Les doublons sont mélangés dans les 2 000 dernières lignes, comme un rechargement partiel
    for d in doublons:
        transactions.insert(rng.randint(n - 2000, len(transactions)), d)
    return manifeste


# ---------- écriture ----------

def ecrire_csv(chemin, lignes, colonnes):
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=colonnes)
        w.writeheader()
        w.writerows(lignes)


DICTIONNAIRE = [
    ("transactions", "id_transaction", "Identifiant unique de l'opération dans le système monétique", "TX + année + 7 chiffres"),
    ("transactions", "horodatage_transaction", "Date et heure de l'opération", "AAAA-MM-JJ HH:MM:SS, heure de Casablanca"),
    ("transactions", "montant", "Montant de l'opération", "Décimal à point, > 0"),
    ("transactions", "devise", "Devise du montant", "Code ISO 4217, MAD attendu"),
    ("transactions", "canal", "Canal de paiement", "CARTE, VIREMENT_INSTANTANE, MOBILE"),
    ("transactions", "type_operation", "Nature de l'opération", "ACHAT, RETRAIT, VIREMENT, PAIEMENT_MOBILE"),
    ("transactions", "statut_transaction", "Issue de l'opération", "ACCEPTEE, REFUSEE, ANNULEE"),
    ("transactions", "id_client", "Identifiant interne du client", "CLI + 7 chiffres"),
    ("transactions", "nom_client", "Nom de famille du client (donnée personnelle)", "Texte"),
    ("transactions", "prenom_client", "Prénom du client (donnée personnelle)", "Texte"),
    ("transactions", "cin", "Numéro de carte d'identité nationale (loi 09-08 art. 12)", "1 ou 2 lettres + 5 ou 6 chiffres"),
    ("transactions", "date_naissance", "Date de naissance du client (donnée personnelle)", "AAAA-MM-JJ"),
    ("transactions", "telephone", "Téléphone mobile du client (donnée personnelle)", "+212 + 9 chiffres"),
    ("transactions", "email", "Adresse e-mail du client (donnée personnelle)", "Format e-mail"),
    ("transactions", "iban", "IBAN du compte débité (donnée bancaire)", "MA + 26 chiffres, contrôle mod 97"),
    ("transactions", "id_commercant", "Identifiant du commerçant ou du bénéficiaire", "MER + 6 chiffres"),
    ("transactions", "mcc", "Code catégorie du commerçant (Merchant Category Code)", "4 chiffres"),
    ("transactions", "ville_transaction", "Ville où l'opération a eu lieu", "Texte"),
    ("transactions", "pays_transaction", "Pays de l'opération", "Code ISO 3166 sur 2 lettres"),
    ("transactions", "id_appareil", "Empreinte de l'appareil utilisé", "DEV- + 8 caractères hexadécimaux"),
    ("transactions", "adresse_ip", "Adresse IP de connexion (donnée personnelle)", "IPv4"),
    ("transactions", "score_moteur_regles", "Score de risque calculé par le moteur de règles actuel", "Entier de 0 à 100, alerte à partir de 70"),
    ("transactions", "alerte_generee", "Le moteur a-t-il levé une alerte", "O / N"),
    ("transactions", "date_chargement", "Date d'extraction du fichier", "AAAA-MM-JJ"),
    ("alertes", "id_alerte", "Identifiant de l'alerte", "AL + 6 chiffres"),
    ("alertes", "id_transaction", "Transaction ayant déclenché l'alerte", "Référence transactions.id_transaction"),
    ("alertes", "regle_declenchee", "Règle du moteur qui a déclenché l'alerte", "Code de règle"),
    ("alertes", "score", "Score de risque au moment de l'alerte", "Entier de 70 à 100"),
    ("alertes", "horodatage_alerte", "Date et heure de l'alerte", "AAAA-MM-JJ HH:MM:SS"),
    ("alertes", "statut_investigation", "État du traitement par l'analyste", "OUVERTE, CLOTUREE"),
    ("alertes", "conclusion", "Résultat de l'investigation", "FRAUDE_AVEREE, FAUX_POSITIF, EN_COURS"),
    ("fraudes_averees", "id_transaction", "Transaction reconnue frauduleuse", "Référence transactions.id_transaction"),
    ("fraudes_averees", "date_confirmation", "Date de confirmation de la fraude", "AAAA-MM-JJ"),
    ("fraudes_averees", "type_fraude", "Typologie de la fraude", "CARTE_VOLEE, CONTREFACON_CARTE, PRISE_CONTROLE_COMPTE, PHISHING, USURPATION_IDENTITE"),
    ("fraudes_averees", "montant_perdu", "Perte subie par la banque (0 si opération refusée)", "Décimal à point, MAD"),
    ("fraudes_averees", "source_detection", "Qui a détecté la fraude", "MOTEUR_REGLES, CLIENT, BANQUE_CORRESPONDANTE"),
]


def ecrire_xlsx(chemin, feuilles):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    wb.remove(wb.active)
    for nom, colonnes, lignes in feuilles:
        ws = wb.create_sheet(nom)
        ws.append(colonnes)
        for c in ws[1]:
            c.font = Font(bold=True)
        for ligne in lignes:
            ws.append([ligne[c] for c in colonnes] if isinstance(ligne, dict) else list(ligne))
        ws.freeze_panes = "A2"
    wb.properties.creator = "Ilyas Ben Alla"
    wb.properties.lastModifiedBy = "Ilyas Ben Alla"
    wb.properties.title = "Jeu de données fictif - cas fraude"
    wb.properties.created = wb.properties.modified = datetime(2026, 12, 20)  # fichier stable d'une exécution à l'autre
    wb.save(chemin)


def main():
    rng = random.Random(GRAINE)
    SORTIE.mkdir(parents=True, exist_ok=True)
    clients = generer_clients(rng)
    transactions, fraudes = generer_transactions(rng, clients)
    alertes, fraudes_averees = generer_alertes_et_fraudes(rng, transactions, fraudes)
    manifeste = injecter_defauts(rng, transactions)

    col_alertes = list(alertes[0])
    col_fraudes = list(fraudes_averees[0])
    col_manif = ["id_transaction", "code_defaut", "colonne", "valeur_injectee", "valeur_attendue"]
    ecrire_csv(SORTIE / "transactions.csv", transactions, COLONNES)
    ecrire_csv(SORTIE / "alertes.csv", alertes, col_alertes)
    ecrire_csv(SORTIE / "fraudes_averees.csv", fraudes_averees, col_fraudes)
    ecrire_csv(SORTIE / "manifeste_defauts.csv", manifeste, col_manif)
    dico = [(t, c, d, f, "oui" if t == "transactions" and c in CHAMPS_CLES else "") for t, c, d, f in DICTIONNAIRE]
    ecrire_xlsx(SORTIE / "jeu_fraude_fictif.xlsx", [
        ("transactions", COLONNES, transactions),
        ("alertes", col_alertes, alertes),
        ("fraudes_averees", col_fraudes, fraudes_averees),
        ("dictionnaire", ["table", "colonne", "definition", "format", "champ_cle"], dico),
    ])

    fp = sum(a["conclusion"] == "FAUX_POSITIF" for a in alertes)
    print(f"transactions : {len(transactions)} lignes (dont {len(transactions) - NB_TRANSACTIONS} doublons)")
    print(f"alertes : {len(alertes)} dont {fp} faux positifs ({fp / len(alertes):.0%})")
    print(f"fraudes avérées : {len(fraudes_averees)}, du {min(f['date_confirmation'] for f in fraudes_averees)} "
          f"au {max(f['date_confirmation'] for f in fraudes_averees)}")
    print(f"défauts injectés : {len(manifeste)}")
    par_code = {}
    for m in manifeste:
        par_code[m["code_defaut"]] = par_code.get(m["code_defaut"], 0) + 1
    for code in sorted(par_code):
        print(f"  {code} : {par_code[code]}")


if __name__ == "__main__":
    main()
