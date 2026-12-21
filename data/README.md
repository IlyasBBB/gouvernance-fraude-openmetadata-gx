# Données

Toutes les données sont **fictives**. Elles sont produites par [`src/generation/generer.py`](../src/generation/generer.py) avec une graine fixe : chaque exécution redonne exactement les mêmes fichiers.

| Fichier | Lignes | Contenu |
|---|---|---|
| [`raw/transactions.csv`](raw/transactions.csv) | 10 180 | Opérations sur 24 mois (carte, virement instantané, mobile) : 10 000 opérations, 100 lignes chargées deux fois, 80 opérations rechargées sous un nouvel identifiant. 24 colonnes, dont nom, CIN, IBAN, téléphone, e-mail, adresse IP |
| [`raw/alertes.csv`](raw/alertes.csv) | 522 | Alertes du moteur de règles et conclusion de l'enquête (fraude ou faux positif) |
| [`raw/fraudes_averees.csv`](raw/fraudes_averees.csv) | 111 | Fraudes confirmées par l'équipe fraude, avec le montant perdu |
| [`raw/manifeste_defauts.csv`](raw/manifeste_defauts.csv) | 2 240 | Liste des défauts injectés : transaction, code du défaut (D01 à D16), colonne, valeur injectée, valeur attendue |
| [`raw/jeu_fraude_fictif.xlsx`](raw/jeu_fraude_fictif.xlsx) | | Les mêmes données dans un classeur, avec un onglet dictionnaire |

Le jeu est marocain : CIN au format national, IBAN marocains valides au contrôle modulo 97, montants en dirhams. Le manifeste permet de mesurer ce que chaque règle de qualité détecte vraiment.

## Phase 1 : historique des cartes des particuliers

Produit par [`src/phase1/generer_cartes.py`](../src/phase1/generer_cartes.py), graine fixe, en 15 secondes environ. Six mois de chauffe (novembre 2023 à avril 2024), 24 mois d'historique étiqueté (mai 2024 à avril 2026) et 6 mois de pilote (mai à octobre 2026).

| Fichier | Lignes | Contenu |
|---|---|---|
| `raw/phase1/operations_cartes.csv` | 278 041 | Opérations cartes avec le score et la décision du moteur de règles actuel. **Absent du dépôt (41 Mo)** : lancer `python src/phase1/generer_cartes.py` pour le recréer à l'identique. |
| [`raw/phase1/clients_cartes.csv`](raw/phase1/clients_cartes.csv) | 3 000 | Porteurs de carte : identité, CIN, date de naissance, ville et région, numéro de carte (clé de Luhn valide) |
| [`raw/phase1/fraudes_cartes.csv`](raw/phase1/fraudes_cartes.csv) | 1 208 | Fraudes confirmées : type, date de confirmation, montant perdu, qui l'a détectée |
| [`raw/phase1/manifeste_defauts_phase1.csv`](raw/phase1/manifeste_defauts_phase1.csv) | 3 848 | Défauts injectés P01 à P08 (doublons, MCC ou horodatage absents, formats, clé de Luhn fausse, étiquettes incohérentes) |

Les fraudeurs simulés s'adaptent aux règles figées (cours p. 28) : avec le temps, ils passent moins par l'étranger et la nuit, restent sous les seuils de montant, fractionnent leurs achats et espacent leurs opérations. Environ 8 % des fraudes ne sont jamais déclarées et restent comptées comme légitimes.
