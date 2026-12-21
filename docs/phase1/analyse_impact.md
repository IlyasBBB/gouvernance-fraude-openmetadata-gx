# Classification du risque et analyse d'impact du modèle de scoring

Version 1.0 du 21/12/2026. Étape 2 du cycle de vie d'un système d'IA (cours p. 105) : « Quel niveau AI Act ? Quel impact sur les personnes ? ». Rédaction : Ilyas Ben Alla, à valider par le DPO, le RSSI et le juridique, experts associés du comité IA (p. 104).

## 1. Niveau de risque AI Act

Le système classe chaque opération carte en « à bloquer » ou « à accepter » pour détecter la fraude financière.

| Question | Réponse | Source |
|---|---|---|
| Pratique interdite (notation sociale, manipulation) ? | Non | p. 106 et 111 (art. 5) |
| Haut risque de l'annexe III ? | Non. L'annexe III exclut explicitement la détection de fraude financière. | p. 111, corrigé du quiz, ligne 3 |
| Obligation de transparence (chatbot, contenu généré) ? | Non, aucune interaction directe avec le client | p. 106 |
| Niveau retenu | Hors haut risque | |

Le cours signale un piège (p. 111) : détection de fraude et scoring de crédit utilisent souvent les mêmes données et les mêmes algorithmes. C'est la finalité qui fixe le niveau. Réutiliser ce modèle, ses variables ou son score pour accorder un crédit ferait basculer le système en haut risque (annexe III, accès à un service financier essentiel). D'où trois verrous :

- la vue d'entraînement `ia.v_entrainement_cartes` porte la finalité dans le script qui la crée (`sql/12_vue_entrainement.sql`) et dans sa description du catalogue ;
- les tables du schéma `ia` et l'entité ML Model portent le tag `Usage_IA.FinaliteFraudeUniquement` dans OpenMetadata ;
- le rôle PostgreSQL `equipe_ia` ne lit que les deux vues pseudonymisées et écrit seulement dans le journal du pilote.

L'AI Act ne s'applique pas directement à une banque marocaine qui ne sert pas le marché de l'UE. Le cours conseille pourtant de concevoir dès aujourd'hui selon ses exigences (p. 109). La section 4 fait donc cet exercice de façon volontaire.

## 2. Droit marocain applicable (p. 109)

| Texte | Ce qu'il impose ici | Ce que nous faisons |
|---|---|---|
| Loi 09-08, données personnelles | Le scoring est un profilage des clients. Il faut une finalité déterminée, la proportionnalité des données et une déclaration ou une autorisation de la CNDP. Le cours le rappelle pour ce cas précis (p. 30) : « un profilage soumis à la loi 09-08 et à l'autorisation de la CNDP ». | Demande d'autorisation CNDP à déposer avant la mise en production : c'est une condition du go (voir comité IA). Finalité unique : la fraude carte. |
| Loi 09-08, art. 12 e (CIN) | Autorisation préalable pour tout traitement comportant le numéro de CIN | Le modèle ne lit ni le CIN ni sa version pseudonymisée. Le périmètre de la demande s'en trouve réduit. |
| Loi 09-08, transferts | Hébergement cloud ou prestataire étranger = transfert | Entraînement et scoring dans la base de la banque, au Maroc. Aucun transfert. |
| Loi 05-20, cybersécurité (p. 76) | Classification des actifs (art. 5), hébergement national des données sensibles (art. 11) | Tables classées Secret, Confidentiel ou Interne dans le catalogue. Le modèle n'est lu que sous forme pseudonymisée. |
| Bank Al-Maghrib | Gestion des risques, contrôle interne | Journal de chaque décision du pilote (`ia.scores_pilote`), validation indépendante, suivi mensuel. |

## 3. Impact sur les personnes

| Qui | Impact possible | Gravité | Mesure |
|---|---|---|---|
| Client honnête dont l'opération est refusée | Gêne, paiement impossible au moment voulu, perte de confiance | Moyenne. Le refus est temporaire et la carte est débloquée après appel. | Cartes bloquées à tort : 186 au pilote contre 970 avec les règles. Un analyste valide chaque blocage. Les trois raisons de l'alerte s'affichent pour l'expliquer au client. |
| Client victime d'une fraude non détectée | Perte d'argent, démarches | Moyenne à forte | 69,8 % de la fraude bloquée contre 28,9 % avec les règles. Le reste est remboursé selon la procédure actuelle. |
| Un groupe de clients traité moins bien | Discrimination indirecte (âge, région) | Forte si elle existe | Écarts mesurés : aucun groupe au-delà de 1,22 fois le taux moyen de cartes bloquées à tort (seuil fixé à 1,5). Ni l'âge ni la région ne sont des variables du modèle. |
| Tous les clients | Exposition de leurs données | Forte en cas de fuite | Pseudonymisation HMAC de la carte et de l'appareil, IP réduite au réseau, aucune identité dans la vue d'entraînement. |
| Analystes fraude | Moins d'alertes, mais un outil qu'ils doivent comprendre | Faible | 360 alertes en 6 mois contre 1 528. Les raisons de chaque alerte sont écrites en clair. |

## 4. Exigences du haut risque, appliquées volontairement (p. 107)

| Exigence (AI Act) | Où elle est traitée |
|---|---|
| 1. Gestion des risques (art. 9) | Ce document. Garde-fous chiffrés dans `config/phase1/criteres_go.yaml`. |
| 2. Qualité et gouvernance des données (art. 10) | Porte qualité GX, fiche des données, catalogue OpenMetadata |
| 3. Documentation technique (art. 11) | Fiche modèle, entité ML Model dans OpenMetadata, code versionné |
| 4. Journalisation (art. 12) | Table `ia.scores_pilote` : score, décision, raisons, version du modèle, date |
| 5. Transparence et notice (art. 13) | Raisons de chaque alerte. Notice pour les analystes dans la fiche modèle. |
| 6. Contrôle humain (art. 14) | L'analyste valide ou annule chaque blocage. Retour aux règles possible à tout moment. |
| 7. Exactitude, robustesse, cybersécurité (art. 15) | Tests d'attaque T1 à T4 (fiche modèle). Rôles PostgreSQL séparés. Clé de pseudonymisation hors du catalogue. |

## 5. Conclusion

Système hors haut risque, mais soumis à la loi 09-08 au titre du profilage. Les risques pour les personnes sont mesurés et plus faibles qu'avec les règles actuelles. Une seule condition juridique bloque la mise en production : déposer la demande d'autorisation auprès de la CNDP.
