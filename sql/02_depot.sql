-- Zone de dépôt : tout en TEXT, rien n'est corrigé au chargement
DROP TABLE IF EXISTS depot.transactions_brutes CASCADE;
CREATE TABLE depot.transactions_brutes (
  id_transaction TEXT, horodatage_transaction TEXT, montant TEXT, devise TEXT, canal TEXT,
  type_operation TEXT, statut_transaction TEXT, id_client TEXT, nom_client TEXT, prenom_client TEXT,
  cin TEXT, date_naissance TEXT, telephone TEXT, email TEXT, iban TEXT, id_commercant TEXT, mcc TEXT,
  ville_transaction TEXT, pays_transaction TEXT, id_appareil TEXT, adresse_ip TEXT,
  score_moteur_regles TEXT, alerte_generee TEXT, date_chargement TEXT
);
DROP TABLE IF EXISTS depot.alertes_brutes CASCADE;
CREATE TABLE depot.alertes_brutes (
  id_alerte TEXT, id_transaction TEXT, regle_declenchee TEXT, score TEXT,
  horodatage_alerte TEXT, statut_investigation TEXT, conclusion TEXT
);
DROP TABLE IF EXISTS depot.fraudes_averees_brutes CASCADE;
CREATE TABLE depot.fraudes_averees_brutes (
  id_transaction TEXT, date_confirmation TEXT, type_fraude TEXT, montant_perdu TEXT, source_detection TEXT
);

\copy depot.transactions_brutes FROM '/data/transactions.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy depot.alertes_brutes FROM '/data/alertes.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')
\copy depot.fraudes_averees_brutes FROM '/data/fraudes_averees.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

-- Vue typée : conversions sûres, NULL si la valeur est illisible (sert aux règles numériques)
CREATE OR REPLACE VIEW depot.v_transactions_typees AS
SELECT t.*,
  CASE WHEN montant ~ '^-?[0-9]+(\.[0-9]+)?$' THEN montant::numeric END AS montant_num,
  CASE WHEN horodatage_transaction ~ '^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$'
       THEN horodatage_transaction::timestamp END AS horodatage_parse
FROM depot.transactions_brutes t;
