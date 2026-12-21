# Phase 2 : déploiement aux virements instantanés et à la banque mobile

La phase 1 a mis un modèle de scoring en pilote sur les cartes. La phase 2 de la feuille de route du cours (p. 31, mois 10 à 18) l'étend aux virements instantanés et à la banque mobile, avec un go/no go à 60 % de fraude bloquée, tous canaux confondus. Elle traite les deux limites du dispositif actuel que la phase 1 avait laissées ouvertes (p. 28) : la détection trop tardive et les données en silos.

Les documents suivent les six étapes du cycle de vie d'un système d'IA (p. 105), comme en phase 1.

| Étape (cours p. 105) | Document | Ce qui le produit |
|---|---|---|
| 0. Lever les conditions de la phase 1 | [levee_conditions.md](levee_conditions.md), [dossier_cndp.md](dossier_cndp.md), [notice_analystes.md](notice_analystes.md) | `src/phase2/conditions_phase1.py` |
| 1. Cadrer | [fiche_cas_usage.md](fiche_cas_usage.md) | `config/phase2/criteres_go.yaml` |
| 2. Évaluer le risque | [analyse_impact.md](analyse_impact.md) | `config/catalogue/classification.yaml` |
| 3. Préparer les données | porte qualité et vue 360, décrites dans [fiche_modele_canaux.md](fiche_modele_canaux.md) sections 2 et 3 | `src/phase2/generer_canaux.py`, `sql/14` à `16`, `src/phase2/porte_qualite_canaux.py`, `src/phase2/variables_canaux.py` |
| 4. Valider | [fiche_modele_canaux.md](fiche_modele_canaux.md) | `src/phase2/deploiement.py` |
| 5. Déployer | [comite_ia.md](comite_ia.md) | `src/phase2/deploiement.py`, table `ia.scores_deploiement` |
| 6. Suivre | [comite_ia.md](comite_ia.md), section 6 | suivi mensuel dans `livrables/phase2/resultats_deploiement.json` |

Pour tout rejouer : `python src/phase2/conditions_phase1.py`, `python src/phase2/generer_canaux.py`, les scripts SQL 14 à 16, puis `python src/phase2/deploiement.py` (porte qualité publiée dans OpenMetadata, modèle, contrôles, journal), `python src/phase2/publier_om.py` et `python src/phase2/figures_canaux.py`. Le notebook `notebooks/phase2_deploiement.ipynb` montre les étapes une à une.

Les données sont fictives (graine fixe) et les mêmes 3 000 clients que la phase 1. Les résultats montrent que la méthode tient de bout en bout ; ils ne prédisent pas ce que donnerait le modèle sur les vraies opérations d'une banque.
