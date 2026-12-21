# Business case du pilote cartes

Version 1.0 du 21/12/2026. Gabarit du cours en six points (p. 30). Les montants à l'échelle de la banque reprennent les hypothèses illustratives du cours (p. 28 et 30). Seules les variations viennent de nos mesures.

## 1. Problème métier chiffré

150 M MAD de pertes de fraude par an, 40 % de la fraude bloquée, 250 000 alertes traitées à la main à 120 MAD l'alerte (p. 28 et 30). Si 40 % sont bloqués et que 150 M MAD passent, la fraude tentée est de 150 / 0,60 = 250 M MAD par an.

## 2. Gains, avec le calcul

Mesures du pilote (6 mois, 46 583 opérations, 283 fraudes confirmées pour 314 226 MAD) :

| | Règles actuelles | Modèle retenu | Variation |
|---|---|---|---|
| Fraude bloquée (montant) | 28,9 % | 69,8 % | +40,9 points |
| Alertes | 1 528 | 360 | −76,4 % |
| Cartes bloquées à tort | 970 | 186 | −80,8 % |

Passage à l'échelle de la banque. On applique la part bloquée mesurée aux 250 M MAD de fraude tentée, et la baisse d'alertes mesurée aux 250 000 alertes du cours. Le scénario prudent prend le plus mauvais mois du pilote (mai 2026, 57,8 % bloqués).

| Ligne | Calcul | Central | Prudent | Exemple du cours (p. 30) |
|---|---|---|---|---|
| Pertes restantes | 250 M × (1 − part bloquée) | 75,5 M MAD | 105,5 M MAD | 120 M MAD |
| Fraude évitée | 150 M − pertes restantes | +74,5 M MAD | +44,5 M MAD | +30 M MAD |
| Alertes en moins | (250 000 − 58 901) × 120 MAD | +22,9 M MAD | +22,9 M MAD | +9 M MAD |
| Coût du projet | hypothèse du cours | −18 M MAD | −18 M MAD | −18 M MAD |
| Gain net année 1, avant run | | +79,4 M MAD | +49,4 M MAD | +21 M MAD |
| Coût de run | hypothèse du cours | −6 M MAD par an | −6 M MAD par an | −6 M MAD par an |

Nos gains dépassent ceux du cours. Il faut le lire avec prudence. Les fraudes simulées restent plus régulières que les vraies, et l'attaque T1 de la fiche modèle fait retomber la part bloquée à 43,9 %. Le scénario prudent est celui à présenter au COMEX.

## 3. Coûts de build et de run

Hypothèses du cours : 18 M MAD de build (scoring temps réel, équipe data, intégration au SI monétique, prérequis de gouvernance) et 6 M MAD par an de run. Le pilote lui-même n'a utilisé que des outils open source (PostgreSQL, scikit-learn, Great Expectations, OpenMetadata). La licence est nulle, mais l'hébergement, la maintenance et les compétences ne le sont pas (p. 27 et 60).

## 4. Risques et parades

| Risque | Parade |
|---|---|
| Cartes bloquées à tort, clients mécontents (p. 30) | Mesuré : −80,8 % par rapport aux règles. Un analyste valide chaque blocage et peut l'annuler (contrôle humain, p. 103). |
| Conformité : profilage soumis à la loi 09-08 et à l'autorisation CNDP (p. 30) | Analyse d'impact faite ([analyse_impact.md](analyse_impact.md)). Demande d'autorisation CNDP à déposer avant la production. Entraînement sur données pseudonymisées. |
| Données : sources, qualité, documentation (p. 30) | Porte qualité GX avant tout entraînement (100 % sur l'historique corrigé). Tables, variables et modèle documentés dans OpenMetadata. |
| Fraudeurs qui s'adaptent au modèle | Tests d'attaque (fiche modèle), suivi mensuel, réentraînement planifié. |
| Réutilisation du score pour le crédit | Finalité unique écrite dans la vue et taguée dans le catalogue (`Usage_IA.FinaliteFraudeUniquement`). |

## 5. KPI de succès et seuil de go/no go

Critères du cours (p. 31) : 50 % de fraude bloquée et des alertes en baisse. Les deux sont atteints (69,8 % ; 360 alertes contre 1 528). Le tableau de bord complet et la décision sont dans [comite_ia.md](comite_ia.md).

## 6. Délai avant le premier gain

Les gains commencent à la mise en production, après le pilote (mois 10 de la feuille de route). Au scénario prudent, le gain mensuel net du run est de (44,5 + 22,9 − 6) / 12 = 5,1 M MAD, soit environ 3,5 mois pour couvrir les 18 M MAD de build.
