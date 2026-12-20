-- Remédiation : depot -> referentiel, operations, fraude, qualite.quarantaine
-- Rejouable : chaque exécution reconstruit les tables cibles à partir de la zone de dépôt.

DROP TABLE IF EXISTS qualite.quarantaine, operations.transactions, referentiel.clients,
  referentiel.comptes, fraude.alertes, fraude.fraudes_averees CASCADE;

-- Contrôle de la clé IBAN : déplacer « MA » + clé à la fin, M=22 A=10, reste mod 97 = 1
CREATE OR REPLACE FUNCTION qualite.iban_valide(i TEXT) RETURNS BOOLEAN LANGUAGE sql IMMUTABLE AS $$
  SELECT i ~ '^MA[0-9]{26}$' AND (substr(i, 5) || '2210' || substr(i, 3, 2))::numeric % 97 = 1
$$;

-- 1. Normalisation ligne à ligne (aucune donnée n'est encore écartée)
CREATE TEMP TABLE norm AS
SELECT b.*,
  row_number() OVER (ORDER BY b.ctid) AS num_ligne,
  CASE
    WHEN montant ~ '^-?[0-9]+\.[0-9]{2}$' THEN montant::numeric
    WHEN montant ~ '^[0-9]{1,3}( [0-9]{3})*,[0-9]{2}$' THEN replace(replace(montant, ' ', ''), ',', '.')::numeric
  END AS montant_n,
  CASE
    WHEN horodatage_transaction ~ '^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$'
      THEN to_timestamp(horodatage_transaction, 'YYYY-MM-DD HH24:MI:SS')::timestamp
    WHEN horodatage_transaction ~ '^\d{2}/\d{2}/\d{4} \d{2}:\d{2}$'
      THEN to_timestamp(horodatage_transaction, 'DD/MM/YYYY HH24:MI')::timestamp
    WHEN horodatage_transaction ~ '^\d{2}-\d{2}-\d{4} \d{2}:\d{2}:\d{2}$'
      THEN to_timestamp(horodatage_transaction, 'MM-DD-YYYY HH24:MI:SS')::timestamp
    WHEN horodatage_transaction ~ '^\d{8}$'
      THEN to_timestamp(horodatage_transaction, 'YYYYMMDD')::timestamp
    WHEN horodatage_transaction ~ '^\d{10}$'
      THEN to_timestamp(horodatage_transaction::bigint) AT TIME ZONE 'UTC'
  END AS horodatage_n,
  CASE
    WHEN type_operation IN ('ACHAT', 'RETRAIT') THEN 'CARTE'
    WHEN type_operation = 'PAIEMENT_MOBILE' THEN 'MOBILE'
    WHEN upper(trim(canal)) IN ('VIREMENT_INSTANTANE', 'VIR') THEN 'VIREMENT_INSTANTANE'
    WHEN upper(trim(canal)) = 'MOBILE' THEN 'MOBILE'
  END AS canal_n,
  CASE WHEN upper(trim(devise)) IN ('MAD', 'DH') THEN 'MAD' END AS devise_n,
  upper(regexp_replace(cin, '\s', '', 'g')) AS cin_n,
  CASE WHEN regexp_replace(iban, '\s', '', 'g') ~ '^[0-9]{26}$' THEN 'MA' || regexp_replace(iban, '\s', '', 'g')
       ELSE regexp_replace(iban, '\s', '', 'g') END AS iban_n
FROM depot.transactions_brutes b;

-- 2. Référentiel client : valeur de référence = valeur valide la plus fréquente sur toutes les opérations du client
CREATE TABLE referentiel.clients AS
SELECT id_client,
  mode() WITHIN GROUP (ORDER BY trim(nom_client)) FILTER (WHERE trim(nom_client) <> '') AS nom_client,
  mode() WITHIN GROUP (ORDER BY prenom_client) FILTER (WHERE prenom_client <> '') AS prenom_client,
  mode() WITHIN GROUP (ORDER BY cin_n) FILTER (WHERE cin_n ~ '^[A-Z]{1,2}[0-9]{5,6}$') AS cin,
  mode() WITHIN GROUP (ORDER BY date_naissance)::date AS date_naissance,
  mode() WITHIN GROUP (ORDER BY telephone) AS telephone,
  mode() WITHIN GROUP (ORDER BY email) FILTER (WHERE email ~ '^[^@\s]+@[^@\s]+\.[a-z]{2,}$') AS email
FROM norm GROUP BY id_client;
ALTER TABLE referentiel.clients ADD PRIMARY KEY (id_client);

CREATE TABLE referentiel.comptes AS
SELECT id_client, mode() WITHIN GROUP (ORDER BY iban_n) FILTER (WHERE qualite.iban_valide(iban_n)) AS iban
FROM norm GROUP BY id_client;
ALTER TABLE referentiel.comptes ADD PRIMARY KEY (id_client);

-- 3. Motif de quarantaine : ce qu'on ne peut pas corriger sans revenir à la source
CREATE TEMP TABLE motifs AS
SELECT num_ligne,
  CASE
    WHEN montant IS NULL OR trim(montant) = '' THEN 'MONTANT_ABSENT'
    WHEN montant_n IS NULL THEN 'MONTANT_ILLISIBLE'
    WHEN montant_n <= 0 THEN 'MONTANT_NEGATIF_OU_NUL'
    WHEN horodatage_transaction IS NULL OR trim(horodatage_transaction) = '' THEN 'DATE_ABSENTE'
    WHEN horodatage_n IS NULL THEN 'DATE_ILLISIBLE'
    WHEN horodatage_n < '2025-01-01' OR horodatage_n > '2026-12-20' THEN 'DATE_HORS_PERIODE'
    WHEN devise_n IS NULL THEN 'DEVISE_INCERTAINE'
    WHEN canal_n IS NULL THEN 'CANAL_INCOHERENT'
  END AS motif
FROM norm;

-- 4. Doublons : même identifiant (technique), ou même opération sous un autre identifiant (métier)
CREATE TEMP TABLE rang AS
SELECT n.num_ligne,
  row_number() OVER (PARTITION BY n.id_transaction ORDER BY n.num_ligne) AS rang_id,
  row_number() OVER (PARTITION BY c.iban, n.horodatage_n, n.montant_n, n.id_commercant
                     ORDER BY n.id_transaction, n.num_ligne) AS rang_metier
FROM norm n JOIN referentiel.comptes c USING (id_client)
JOIN motifs m USING (num_ligne) WHERE m.motif IS NULL;

CREATE TABLE qualite.quarantaine (
  num_ligne BIGINT,            -- position dans le fichier reçu
  id_transaction TEXT,
  motif TEXT,
  action TEXT,                 -- QUARANTAINE (à corriger à la source) ou SUPPRIMEE (doublon)
  ligne_source JSONB,          -- la ligne telle que reçue
  date_traitement TIMESTAMPTZ
);

INSERT INTO qualite.quarantaine
SELECT n.num_ligne, n.id_transaction, m.motif, 'QUARANTAINE',
  to_jsonb(n) - 'num_ligne' - 'montant_n' - 'horodatage_n' - 'canal_n' - 'devise_n' - 'cin_n' - 'iban_n', now()
FROM norm n JOIN motifs m USING (num_ligne) WHERE m.motif IS NOT NULL;

INSERT INTO qualite.quarantaine
SELECT n.num_ligne, n.id_transaction,
  CASE WHEN r.rang_id > 1 THEN 'DOUBLON_TECHNIQUE' ELSE 'DOUBLON_METIER' END, 'SUPPRIMEE',
  to_jsonb(n) - 'num_ligne' - 'montant_n' - 'horodatage_n' - 'canal_n' - 'devise_n' - 'cin_n' - 'iban_n', now()
FROM norm n JOIN rang r USING (num_ligne) WHERE r.rang_id > 1 OR r.rang_metier > 1;

-- 5. Table propre et typée ; les identifiants personnels viennent du référentiel
CREATE TABLE operations.transactions AS
SELECT n.id_transaction,
  n.horodatage_n AS horodatage_transaction,
  n.montant_n::numeric(14, 2) AS montant,
  n.devise_n AS devise,
  n.canal_n AS canal,
  n.type_operation, n.statut_transaction, n.id_client,
  cl.nom_client, cl.prenom_client, cl.cin, cl.date_naissance, cl.telephone, cl.email,
  co.iban,
  n.id_commercant, n.mcc, n.ville_transaction, n.pays_transaction, n.id_appareil, n.adresse_ip,
  n.score_moteur_regles::int AS score_moteur_regles,
  n.alerte_generee = 'O' AS alerte_generee,
  n.date_chargement::date AS date_chargement
FROM norm n
JOIN rang r USING (num_ligne)
JOIN referentiel.clients cl USING (id_client)
JOIN referentiel.comptes co USING (id_client)
WHERE r.rang_id = 1 AND r.rang_metier = 1;
ALTER TABLE operations.transactions ADD PRIMARY KEY (id_transaction);

-- 6. Données du système d'alerte et de l'équipe fraude, typées
CREATE TABLE fraude.alertes AS
SELECT id_alerte, id_transaction, regle_declenchee, score::int AS score,
  horodatage_alerte::timestamp AS horodatage_alerte, statut_investigation, conclusion
FROM depot.alertes_brutes;
CREATE TABLE fraude.fraudes_averees AS
SELECT id_transaction, date_confirmation::date AS date_confirmation, type_fraude,
  montant_perdu::numeric(14, 2) AS montant_perdu, source_detection
FROM depot.fraudes_averees_brutes;

-- 7. Compte rendu
SELECT 'lignes en entrée' AS indicateur, count(*)::text AS valeur FROM depot.transactions_brutes
UNION ALL SELECT 'lignes propres (operations.transactions)', count(*)::text FROM operations.transactions
UNION ALL SELECT 'écartées : ' || motif, count(*)::text FROM qualite.quarantaine GROUP BY motif;
