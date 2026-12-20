# Gouvernance du cas fraude avec OpenMetadata et Great Expectations

Mini-projet du cours « Stratégie et gouvernance de la data et de l'IA », École Centrale Casablanca, option S2D. Auteur : Ilyas Ben Alla.

Une banque de détail perd 150 M MAD par an à cause de la fraude aux paiements, et son moteur de règles en bloque 40 % (hypothèses du cours). Avant de lancer un modèle de détection, il faut savoir d'où viennent les données, ce qu'elles veulent dire, lesquelles sont personnelles et si on peut s'y fier. Ce dépôt traite cette phase de prérequis sur un jeu de transactions fictif : catalogue et glossaire dans OpenMetadata, contrôles qualité avec Great Expectations, pseudonymisation des données envoyées au prestataire.

Les données sont fictives. Elles sont produites par `src/generation/generer.py` (graine fixe) : 10 180 transactions dont 180 doublons, 522 alertes, 111 fraudes avérées sur 24 mois, et 2 240 défauts injectés volontairement, chacun noté dans `data/raw/manifeste_defauts.csv`.

Les instructions de lancement, la matrice de traçabilité et les résultats seront ajoutés à ce fichier au fil des étapes.
