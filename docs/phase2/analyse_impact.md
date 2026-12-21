# Classification du risque et analyse d'impact, phase 2

Version 1.0 du 21/12/2026. Étape 2 du cycle de vie (cours p. 105) appliquée au modèle des virements instantanés et de la banque mobile. Rédaction : Ilyas Ben Alla, à valider par le DPO, le RSSI et le juridique (p. 104). Ce document complète celui de la phase 1 ([../phase1/analyse_impact.md](../phase1/analyse_impact.md)) : on n'y reprend que ce qui change.

## 1. Niveau de risque AI Act

La finalité ne change pas : détecter la fraude financière. Le système reste donc hors haut risque (p. 111, l'annexe III exclut la détection de fraude). Deux points méritent pourtant un examen nouveau.

| Question | Réponse |
|---|---|
| Retenir un virement avant son exécution, est-ce refuser l'accès à un service financier essentiel ? | Non. Le virement n'est pas refusé : il est mis en attente le temps que le client confirme. Le compte reste ouvert et les autres opérations passent. Un refus définitif reste une décision humaine. |
| La vue 360 du client crée-t-elle un profil réutilisable pour le crédit ? | Elle le pourrait, d'où les verrous : finalité écrite dans `sql/16_vues_canaux.sql`, tag `Usage_IA.FinaliteFraudeUniquement` sur les vues, le pont et le modèle dans OpenMetadata, rôle `equipe_ia` limité aux vues pseudonymisées. Réutiliser ce croisement pour le crédit ferait basculer le système en haut risque (p. 111). |

Niveau retenu : hors haut risque. Comme en phase 1, les exigences du haut risque sont appliquées de façon volontaire (section 4), ainsi que le cours le conseille aux banques marocaines (p. 109).

## 2. Droit marocain : ce que la phase 2 ajoute

| Texte | Point nouveau | Ce que nous faisons |
|---|---|---|
| Loi 09-08, interconnexion de fichiers | Les opérations de carte, de virement et de banque mobile d'un même client sont rapprochées. C'est une interconnexion, à déclarer dans la demande d'autorisation CNDP. | Rapprochement par un pseudonyme HMAC, jamais par le nom, le CIN ou l'IBAN en clair. Déclaré dans le [dossier CNDP](dossier_cndp.md). |
| Loi 09-08, données bancaires | L'IBAN émetteur et l'IBAN bénéficiaire entrent dans le traitement. Le bénéficiaire est souvent un tiers, qui n'est pas client de la banque. | Les deux IBAN sont classés Secret (`Loi_09_08.DonneeBancaire`). Le modèle ne voit que le pseudonyme du bénéficiaire. |
| Loi 09-08, proportionnalité | Le journal de la banque mobile contient l'appareil et l'adresse IP. | Appareil pseudonymisé, IP réduite au réseau (dernier octet à 0), comme en phase 1. |
| Loi 05-20 (p. 76) | Quatre tables nouvelles classées Secret | Classification dans `config/catalogue/classification.yaml`, appliquée dans OpenMetadata. |

## 3. Impact sur les personnes

Les chiffres portent sur les six derniers mois rejoués (`livrables/phase2/resultats_deploiement.json`).

| Qui | Impact possible | Gravité | Mesure |
|---|---|---|---|
| Client honnête dont le virement est retenu | Retard de quelques minutes, appel de la banque, gêne s'il paie un tiers pressé | Moyenne | 152 clients retenus à tort en six mois sur 3 000 (5,1 %). Le virement part dès que le client confirme. |
| Client victime | Perte d'un virement qu'on ne peut pas rappeler | Forte | 94,8 % du montant fraudé sur les nouveaux canaux retenu avant le départ des fonds, contre 0 % avec les règles. |
| Client manipulé par un faux conseiller | Il confirme lui-même le virement frauduleux | Forte | 37 manipulations sur 43 retenues. L'analyste qui appelle doit poser des questions ouvertes, pas demander « confirmez-vous ? » ([notice_analystes.md](notice_analystes.md)). |
| Un groupe de clients traité moins bien | Discrimination indirecte par la région | Forte si elle existe | Écart mesuré : clients de l'Oriental retenus à tort 1,85 fois plus que la moyenne (11 clients sur 117), Tanger-Tétouan-Al Hoceïma 1,63 fois (30 sur 361). Au-delà du seuil de 1,5 : condition du comité IA. |
| Le titulaire du compte bénéficiaire | Son compte est marqué « mule » à tort | Moyenne | Le marquage vient seulement d'une fraude confirmée par l'équipe fraude. Il n'est jamais communiqué hors de la banque. |

## 4. Exigences du haut risque, appliquées volontairement (p. 107)

| Exigence | Où elle est traitée |
|---|---|
| Gestion des risques (art. 9) | Ce document et `config/phase2/criteres_go.yaml` |
| Qualité des données (art. 10) | Porte qualité V1 à V8 et S1, publiée dans OpenMetadata |
| Documentation technique (art. 11) | [fiche_modele_canaux.md](fiche_modele_canaux.md), entité `registre_ia_banque.scoring_fraude_canaux` |
| Journalisation (art. 12) | `ia.scores_deploiement` : score, décision du modèle et des règles, raisons, version, date |
| Transparence (art. 13) | Trois raisons en clair par alerte ; notice des analystes |
| Contrôle humain (art. 14) | L'analyste libère ou bloque chaque virement retenu ; retour aux règles possible à tout moment |
| Robustesse (art. 15) | Tests T5 à T8 ; latence mesurée ; rôles PostgreSQL séparés |

## 5. Conclusion

Le système reste hors haut risque. La phase 2 ajoute une interconnexion de fichiers à déclarer à la CNDP et un écart d'équité régional à expliquer avant d'étendre le service à toute la banque. Ces deux points sont repris comme conditions par le comité IA.
