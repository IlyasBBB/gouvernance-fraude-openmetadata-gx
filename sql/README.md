# Scripts SQL

Exécutés dans l'ordre sur la base `banque_fraude` (conteneur `fraude-db`) par `scripts/tout_lancer.sh`. Chaque script est rejouable.

| Script | Rôle |
|---|---|
| [`01_schemas.sql`](01_schemas.sql) | Crée les schémas : `depot` (fichiers reçus), `referentiel`, `operations` (données corrigées), `fraude`, `qualite`, `prestataire` |
| [`02_depot.sql`](02_depot.sql) | Charge les CSV tels quels dans `depot`, toutes les colonnes en texte, et crée la vue `depot.v_transactions_typees` (montant et date convertis) |
| [`03_remediation.sql`](03_remediation.sql) | Corrige les formats, construit le référentiel clients et comptes, supprime les doublons, met en quarantaine ce qui ne peut pas être corrigé, avec son motif |
| [`04_prestataire.sql`](04_prestataire.sql) | Applique la règle de pseudonymisation : vue `prestataire.v_transactions_pseudonymisees` (HMAC-SHA256 avec clé secrète, rangée dans un schéma `securite` hors catalogue) |
| [`05_vue_controle.sql`](05_vue_controle.sql) | Vue `operations.v_transactions_controle` : les données corrigées sous la même forme que les données reçues, pour rejouer les mêmes règles |
| [`10_depot_cartes.sql`](10_depot_cartes.sql) | Phase 1 : charge l'historique cartes tel quel dans `depot` |
| [`11_remediation_cartes.sql`](11_remediation_cartes.sql) | Phase 1 : contrôle de Luhn, dédoublonnage, numéros de carte repris du référentiel, quarantaine, étiquettes cohérentes |
| [`12_vue_entrainement.sql`](12_vue_entrainement.sql) | Phase 1 : schéma `ia`, vue d'entraînement pseudonymisée, vue des attributs d'équité, journal du pilote, rôle `equipe_ia` |
| [`13_vues_controle_cartes.sql`](13_vues_controle_cartes.sql) | Phase 1 : vues sur lesquelles tourne la porte qualité, avant et après correction |
| [`14_depot_canaux.sql`](14_depot_canaux.sql) | Phase 2 : charge tels quels les virements, paiements mobiles, événements de la banque mobile, comptes et fraudes |
| [`15_remediation_canaux.sql`](15_remediation_canaux.sql) | Phase 2 : référentiel des comptes, dédoublonnage, client repris par l'IBAN émetteur, quarantaine (horodatage absent, IBAN bénéficiaire faux), étiquettes |
| [`16_vues_canaux.sql`](16_vues_canaux.sql) | Phase 2 : pont carte vers client, vues pseudonymisées des nouveaux canaux, attributs d'équité par client, journal `ia.scores_deploiement`, vues de contrôle et de rapprochement |
