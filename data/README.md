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
