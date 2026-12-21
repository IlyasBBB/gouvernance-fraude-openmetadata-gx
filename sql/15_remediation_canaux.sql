-- Phase 2 : remédiation des nouvelles sources, même logique que sql/03 et sql/11.
-- depot -> referentiel.comptes_canaux, operations.operations_canaux, operations.evenements_mobile,
--          fraude.fraudes_canaux, qualite.quarantaine_canaux. Rejouable.

DROP TABLE IF EXISTS qualite.quarantaine_canaux, operations.operations_canaux, operations.evenements_mobile,
  referentiel.comptes_canaux, fraude.fraudes_canaux CASCADE;

-- 1. Référentiel des comptes : source unique de l'IBAN du client
CREATE TABLE referentiel.comptes_canaux AS
SELECT id_client, iban, banque_mobile = 'O' AS banque_mobile FROM depot.comptes_clients_bruts;
ALTER TABLE referentiel.comptes_canaux ADD PRIMARY KEY (id_client);
CREATE UNIQUE INDEX ON referentiel.comptes_canaux (iban);

-- 2. Normalisation
CREATE TEMP TABLE norm AS
SELECT b.*,
  row_number() OVER (ORDER BY b.ctid) AS num_ligne,
  CASE
    WHEN montant ~ '^[0-9]+\.[0-9]{2}$' THEN montant::numeric
    WHEN montant ~ '^[0-9]{1,3}( [0-9]{3})*,[0-9]{2}$' THEN replace(replace(montant, ' ', ''), ',', '.')::numeric
  END AS montant_n,
  CASE WHEN horodatage_operation ~ '^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$' THEN horodatage_operation::timestamp END AS horodatage_n,
  -- client absent : repris du référentiel par l'IBAN émetteur (comme le numéro de carte en phase 1)
  coalesce(nullif(b.id_client, ''), c.id_client) AS id_client_n,
  (nullif(b.id_client, '') IS NULL AND c.id_client IS NOT NULL) AS client_corrige
FROM depot.operations_canaux_brutes b
LEFT JOIN referentiel.comptes_canaux c ON c.iban = b.iban_emetteur;

CREATE TEMP TABLE motifs AS
SELECT num_ligne,
  CASE
    WHEN horodatage_n IS NULL THEN 'HORODATAGE_ABSENT'
    WHEN montant_n IS NULL OR montant_n <= 0 THEN 'MONTANT_ILLISIBLE'
    WHEN id_client_n IS NULL THEN 'CLIENT_INCONNU'
    WHEN type_operation = 'VIREMENT_INSTANTANE' AND NOT qualite.iban_valide(iban_beneficiaire) THEN 'IBAN_BENEFICIAIRE_INVALIDE'
  END AS motif
FROM norm;

CREATE TEMP TABLE rang AS
SELECT num_ligne, row_number() OVER (PARTITION BY id_operation ORDER BY num_ligne) AS rang_id FROM norm;

CREATE TABLE qualite.quarantaine_canaux (
  num_ligne BIGINT, id_operation TEXT, motif TEXT, action TEXT, ligne_source JSONB, date_traitement TIMESTAMPTZ
);
INSERT INTO qualite.quarantaine_canaux
SELECT n.num_ligne, n.id_operation, 'DOUBLON_TECHNIQUE', 'SUPPRIMEE',
  to_jsonb(n) - 'num_ligne' - 'montant_n' - 'horodatage_n' - 'id_client_n' - 'client_corrige', now()
FROM norm n JOIN rang r USING (num_ligne) WHERE r.rang_id > 1;
INSERT INTO qualite.quarantaine_canaux
SELECT n.num_ligne, n.id_operation, m.motif, 'QUARANTAINE',
  to_jsonb(n) - 'num_ligne' - 'montant_n' - 'horodatage_n' - 'id_client_n' - 'client_corrige', now()
FROM norm n JOIN motifs m USING (num_ligne) JOIN rang r USING (num_ligne)
WHERE m.motif IS NOT NULL AND r.rang_id = 1;

-- 3. Opérations propres
CREATE TABLE operations.operations_canaux AS
SELECT n.id_operation, n.horodatage_n AS horodatage_operation, n.type_operation, n.id_client_n AS id_client,
  n.iban_emetteur, nullif(n.iban_beneficiaire, '') AS iban_beneficiaire, nullif(n.id_commercant, '') AS id_commercant,
  n.montant_n::numeric(14, 2) AS montant, n.devise, n.canal_initiation, nullif(n.id_appareil, '') AS id_appareil,
  nullif(n.adresse_ip, '') AS adresse_ip, n.score_moteur_regles::int AS score_moteur_regles,
  nullif(n.regle_principale, '') AS regle_principale, n.alerte_generee = 'O' AS alerte_generee,
  nullif(n.moment_alerte, '') AS moment_alerte, n.statut_operation, n.date_chargement::date AS date_chargement
FROM norm n JOIN rang r USING (num_ligne) JOIN motifs m USING (num_ligne)
WHERE r.rang_id = 1 AND m.motif IS NULL;
ALTER TABLE operations.operations_canaux ADD PRIMARY KEY (id_operation);
CREATE INDEX ON operations.operations_canaux (id_client, horodatage_operation);

-- 4. Événements de sécurité de la banque mobile
CREATE TABLE operations.evenements_mobile AS
SELECT id_evenement, horodatage_evenement::timestamp AS horodatage_evenement, id_client, type_evenement,
  nullif(id_appareil, '') AS id_appareil, nullif(adresse_ip, '') AS adresse_ip, resultat
FROM depot.evenements_mobile_bruts;
ALTER TABLE operations.evenements_mobile ADD PRIMARY KEY (id_evenement);
CREATE INDEX ON operations.evenements_mobile (id_client, horodatage_evenement);

-- 5. Étiquettes rattachées à une opération connue
CREATE TABLE fraude.fraudes_canaux AS
SELECT f.id_operation, f.date_confirmation::date AS date_confirmation, f.type_fraude,
  f.montant_perdu::numeric(14, 2) AS montant_perdu, f.source_detection
FROM depot.fraudes_canaux_brutes f JOIN operations.operations_canaux o USING (id_operation)
WHERE f.date_confirmation::date >= o.horodatage_operation::date;
ALTER TABLE fraude.fraudes_canaux ADD PRIMARY KEY (id_operation);

-- 6. Compte rendu
SELECT 'lignes en entrée' AS indicateur, count(*)::text AS valeur FROM depot.operations_canaux_brutes
UNION ALL SELECT 'opérations propres', count(*)::text FROM operations.operations_canaux
UNION ALL SELECT 'clients repris du référentiel par l''IBAN', count(*)::text FROM norm WHERE client_corrige
UNION ALL SELECT 'événements mobiles', count(*)::text FROM operations.evenements_mobile
UNION ALL SELECT 'fraudes étiquetées retenues', count(*)::text FROM fraude.fraudes_canaux
UNION ALL SELECT 'écartées : ' || motif, count(*)::text FROM qualite.quarantaine_canaux GROUP BY motif;
