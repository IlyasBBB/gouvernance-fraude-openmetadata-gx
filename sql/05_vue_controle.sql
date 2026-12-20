-- Vue de contrôle : les transactions corrigées présentées avec les mêmes colonnes texte que la zone de dépôt,
-- pour que la même suite de règles tourne avant et après correction.
CREATE OR REPLACE VIEW operations.v_transactions_controle AS
SELECT
  id_transaction,
  to_char(horodatage_transaction, 'YYYY-MM-DD HH24:MI:SS') AS horodatage_transaction,
  to_char(montant, 'FM999999990.00') AS montant,
  devise, canal, type_operation, statut_transaction, id_client, nom_client, prenom_client, cin,
  to_char(date_naissance, 'YYYY-MM-DD') AS date_naissance,
  telephone, email, iban, id_commercant, mcc, ville_transaction, pays_transaction, id_appareil, adresse_ip,
  score_moteur_regles::text AS score_moteur_regles,
  CASE WHEN alerte_generee THEN 'O' ELSE 'N' END AS alerte_generee,
  to_char(date_chargement, 'YYYY-MM-DD') AS date_chargement,
  montant AS montant_num,
  horodatage_transaction AS horodatage_parse
FROM operations.transactions;

-- Historique des contrôles qualité (une ligne par règle et par exécution)
CREATE TABLE IF NOT EXISTS qualite.resultats_controles (
  id_execution TEXT,
  date_execution TIMESTAMPTZ,
  perimetre TEXT,
  id_regle TEXT,
  dimension TEXT,
  criticite TEXT,
  lignes_controlees INT,
  lignes_non_conformes INT,
  taux_conformite NUMERIC(6, 2)
);
