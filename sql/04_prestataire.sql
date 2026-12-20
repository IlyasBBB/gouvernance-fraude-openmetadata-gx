-- Vue pseudonymisée pour le prestataire (règle : docs/regle_pseudonymisation.md)
-- Lancement : psql -v cle="$PSEUDO_HMAC_KEY" -f /sql/04_prestataire.sql
-- La clé est rangée dans une table que seul le propriétaire de la base peut lire.
-- La vue s'exécute avec les droits de son propriétaire : le prestataire lit la vue, jamais la clé.

CREATE SCHEMA IF NOT EXISTS securite;
REVOKE ALL ON SCHEMA securite FROM PUBLIC;
DROP TABLE IF EXISTS securite.cle_pseudonymisation CASCADE;
CREATE TABLE securite.cle_pseudonymisation (cle TEXT NOT NULL);
INSERT INTO securite.cle_pseudonymisation VALUES (:'cle');

CREATE OR REPLACE FUNCTION securite.pseudo(valeur TEXT) RETURNS TEXT LANGUAGE sql STABLE AS $$
  SELECT CASE WHEN valeur IS NULL THEN NULL
    ELSE substr(encode(hmac(valeur, (SELECT cle FROM securite.cle_pseudonymisation), 'sha256'), 'hex'), 1, 16) END
$$;

CREATE OR REPLACE VIEW prestataire.v_transactions_pseudonymisees AS
SELECT
  t.id_transaction,
  t.horodatage_transaction,
  t.montant,
  t.devise,
  t.canal,
  t.type_operation,
  t.statut_transaction,
  securite.pseudo(t.id_client) AS client_pseudo,
  securite.pseudo(t.cin) AS cin_pseudo,
  (floor(extract(year FROM age(t.horodatage_transaction, t.date_naissance)) / 10) * 10)::int || '-'
    || ((floor(extract(year FROM age(t.horodatage_transaction, t.date_naissance)) / 10) * 10)::int + 9) AS tranche_age,
  substr(t.iban, 5, 3) AS code_banque,
  securite.pseudo(t.iban) AS compte_pseudo,
  regexp_replace(t.adresse_ip, '\.[0-9]+$', '.0') AS reseau_ip,
  securite.pseudo(t.id_appareil) AS appareil_pseudo,
  t.id_commercant,
  t.mcc,
  t.ville_transaction,
  t.pays_transaction,
  t.score_moteur_regles,
  t.alerte_generee
FROM operations.transactions t;

-- Rôle du prestataire : lecture de la vue seulement
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'prestataire_fraude') THEN
    CREATE ROLE prestataire_fraude NOLOGIN;
  END IF;
END $$;
GRANT USAGE ON SCHEMA prestataire TO prestataire_fraude;
GRANT SELECT ON prestataire.v_transactions_pseudonymisees TO prestataire_fraude;
