# Phase 1 : pilote de scoring des cartes, documents de gouvernance

La phase 0 a levé les prérequis data (score qualité, glossaire, classement, pseudonymisation). La phase 1 de la feuille de route suit : un pilote de 6 mois sur les cartes des particuliers, où un modèle de scoring tourne en parallèle du moteur de règles. Le go/no go se mesure sur deux critères, 50 % de fraude bloquée et des alertes en baisse.

La vie d'un système d'IA se découpe en six étapes, avec un livrable chacune. Les documents de ce dossier suivent ce découpage.

| Étape | Question posée | Document | Ce qui le produit |
|---|---|---|---|
| 1. Cadrer | Le besoin justifie-t-il une IA ? | [fiche_cas_usage.md](fiche_cas_usage.md), [business_case.md](business_case.md) | `config/phase1/criteres_go.yaml` |
| 2. Évaluer le risque | Quel niveau AI Act ? Quel impact sur les personnes ? | [analyse_impact.md](analyse_impact.md) | `config/catalogue/classification.yaml` (tags Usage_IA) |
| 3. Préparer les données | Données légales, représentatives, de qualité ? | [fiche_donnees.md](fiche_donnees.md) | `src/phase1/porte_qualite.py`, `sql/10` à `13`, `src/phase1/variables.py` |
| 4. Valider | Le modèle est-il fiable et robuste ? | [fiche_modele.md](fiche_modele.md) | `src/phase1/modele.py`, `src/phase1/controles_ia.py` |
| 5. Déployer | Qui supervise ? L'utilisateur est-il informé ? | [comite_ia.md](comite_ia.md) | `src/phase1/pilote.py`, table `ia.scores_pilote` |
| 6. Suivre et retirer | Le modèle dérive-t-il ? Quand l'arrêter ? | [suivi_et_incidents.md](suivi_et_incidents.md) | `src/phase1/controles_ia.py`, `livrables/phase1/figures/p1_suivi_mensuel.png` |

Les chiffres du modèle et du pilote viennent de `livrables/phase1/resultats_pilote.json`, produit par `python src/phase1/pilote.py`. Les comptages de la remédiation (lignes en quarantaine, étiquettes écartées) sont lus dans la base, table `qualite.quarantaine_cartes`.

Les données sont fictives et générées par `src/phase1/generer_cartes.py` (graine fixe). Les résultats prouvent que la méthode fonctionne. Ils ne prédisent pas ce que donnerait le modèle sur les vraies opérations d'une banque.
