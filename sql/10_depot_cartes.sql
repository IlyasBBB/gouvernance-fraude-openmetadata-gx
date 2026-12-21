-- Phase 1 : zone de dépôt de l'historique cartes (tout en TEXT, rien n'est corrigé au chargement)
-- Fichiers produits par src/phase1/generer_cartes.py dans data/raw/phase1/

DROP TABLE IF EXISTS depot.operations_cartes_brutes CASCADE;
CREATE TABLE depot.operations_cartes_brutes (
  id_operation TEXT, horodatage_operation TEXT, montant TEXT, devise TEXT, numero_carte TEXT, id_client TEXT,
  type_operation TEXT, mode_saisie TEXT, id_commercant TEXT, mcc TEXT, ville_operation TEXT, pays_operation TEXT,
  id_appareil TEXT, adresse_ip TEXT, score_moteur_regles TEXT, regle_principale TEXT, alerte_generee TEXT,
  statut_operation TEXT, date_chargement TEXT
);
DROP TABLE IF EXISTS depot.porteurs_cartes_bruts CASCADE;
CREATE TABLE depot.porteurs_cartes_bruts (
  id_client TEXT, nom_client TEXT, prenom_client TEXT, cin TEXT, date_naissance TEXT, ville_residence TEXT,
  region TEXT, numero_carte TEXT, date_emission_carte TEXT
);
DROP TABLE IF EXISTS depot.fraudes_cartes_brutes CASCADE;
CREATE TABLE depot.fraudes_cartes_brutes (
  id_operation TEXT, date_confirmation TEXT, type_fraude TEXT, montant_perdu TEXT, source_detection TEXT
);

\copy depot.operations_cartes_brutes FROM '/data/phase1/operations_cartes.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy depot.porteurs_cartes_bruts FROM '/data/phase1/clients_cartes.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy depot.fraudes_cartes_brutes FROM '/data/phase1/fraudes_cartes.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
