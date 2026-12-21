-- Phase 2 : zone de dépôt des nouvelles sources (virements instantanés, paiements mobiles, banque mobile)
-- Tout en TEXT, rien n'est corrigé au chargement. Fichiers produits par src/phase2/generer_canaux.py.

DROP TABLE IF EXISTS depot.operations_canaux_brutes CASCADE;
CREATE TABLE depot.operations_canaux_brutes (
  id_operation TEXT, horodatage_operation TEXT, type_operation TEXT, id_client TEXT, iban_emetteur TEXT,
  iban_beneficiaire TEXT, id_commercant TEXT, montant TEXT, devise TEXT, canal_initiation TEXT, id_appareil TEXT,
  adresse_ip TEXT, score_moteur_regles TEXT, regle_principale TEXT, alerte_generee TEXT, moment_alerte TEXT,
  statut_operation TEXT, date_chargement TEXT
);
DROP TABLE IF EXISTS depot.evenements_mobile_bruts CASCADE;
CREATE TABLE depot.evenements_mobile_bruts (
  id_evenement TEXT, horodatage_evenement TEXT, id_client TEXT, type_evenement TEXT, id_appareil TEXT,
  adresse_ip TEXT, resultat TEXT
);
DROP TABLE IF EXISTS depot.comptes_clients_bruts CASCADE;
CREATE TABLE depot.comptes_clients_bruts (id_client TEXT, iban TEXT, banque_mobile TEXT);
DROP TABLE IF EXISTS depot.fraudes_canaux_brutes CASCADE;
CREATE TABLE depot.fraudes_canaux_brutes (
  id_operation TEXT, date_confirmation TEXT, type_fraude TEXT, montant_perdu TEXT, source_detection TEXT
);

\copy depot.operations_canaux_brutes FROM '/data/phase2/operations_canaux.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy depot.evenements_mobile_bruts FROM '/data/phase2/evenements_mobile.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy depot.comptes_clients_bruts FROM '/data/phase2/comptes_clients.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy depot.fraudes_canaux_brutes FROM '/data/phase2/fraudes_canaux.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
