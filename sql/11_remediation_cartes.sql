-- Phase 1 : remédiation de l'historique cartes, même logique que sql/03_remediation.sql
-- depot -> referentiel.porteurs_cartes, operations.operations_cartes, fraude.fraudes_cartes, qualite.quarantaine_cartes
-- Rejouable : chaque exécution reconstruit les tables cibles.

DROP TABLE IF EXISTS qualite.quarantaine_cartes, operations.operations_cartes, referentiel.porteurs_cartes,
  fraude.fraudes_cartes CASCADE;

-- Clé de Luhn d'un numéro de carte
CREATE OR REPLACE FUNCTION qualite.luhn_valide(n TEXT) RETURNS BOOLEAN LANGUAGE sql IMMUTABLE AS $$
  SELECT n ~ '^[0-9]{16}$' AND (
    SELECT sum(CASE WHEN i % 2 = 1 THEN (CASE WHEN d * 2 > 9 THEN d * 2 - 9 ELSE d * 2 END) ELSE d END) % 10 = 0
    FROM (SELECT substr(reverse(n), i, 1)::int AS d, i - 1 AS i FROM generate_series(1, 16) i) x)
$$;

-- 1. Référentiel des porteurs (source unique pour la carte et l'identité)
CREATE TABLE referentiel.porteurs_cartes AS
SELECT id_client, nom_client, prenom_client, cin, date_naissance::date AS date_naissance, ville_residence, region,
  numero_carte, date_emission_carte::date AS date_emission_carte
FROM depot.porteurs_cartes_bruts;
ALTER TABLE referentiel.porteurs_cartes ADD PRIMARY KEY (id_client);

-- 2. Normalisation ligne à ligne
CREATE TEMP TABLE norm AS
SELECT b.*,
  row_number() OVER (ORDER BY b.ctid) AS num_ligne,
  CASE
    WHEN montant ~ '^[0-9]+\.[0-9]{2}$' THEN montant::numeric
    WHEN montant ~ '^[0-9]{1,3}( [0-9]{3})*,[0-9]{2}$' THEN replace(replace(montant, ' ', ''), ',', '.')::numeric
  END AS montant_n,
  CASE WHEN horodatage_operation ~ '^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$' THEN horodatage_operation::timestamp END AS horodatage_n,
  upper(trim(pays_operation)) AS pays_n
FROM depot.operations_cartes_brutes b;

-- 3. Motifs de quarantaine : ce qu'on ne peut pas corriger sans revenir à la source
CREATE TEMP TABLE motifs AS
SELECT n.num_ligne,
  CASE
    WHEN n.horodatage_n IS NULL THEN 'HORODATAGE_ABSENT'
    WHEN n.montant_n IS NULL OR n.montant_n <= 0 THEN 'MONTANT_ILLISIBLE'
    WHEN n.mcc IS NULL OR n.mcc = '' THEN 'MCC_ABSENT'
  END AS motif,
  -- carte illisible : corrigée depuis le référentiel des porteurs (même client), pas écartée
  NOT qualite.luhn_valide(n.numero_carte) AS carte_corrigee
FROM norm n;

CREATE TEMP TABLE rang AS
SELECT num_ligne, row_number() OVER (PARTITION BY id_operation ORDER BY num_ligne) AS rang_id FROM norm;

CREATE TABLE qualite.quarantaine_cartes (
  num_ligne BIGINT, id_operation TEXT, motif TEXT, action TEXT, ligne_source JSONB, date_traitement TIMESTAMPTZ
);
INSERT INTO qualite.quarantaine_cartes
SELECT n.num_ligne, n.id_operation, 'DOUBLON_TECHNIQUE', 'SUPPRIMEE',
  to_jsonb(n) - 'num_ligne' - 'montant_n' - 'horodatage_n' - 'pays_n', now()
FROM norm n JOIN rang r USING (num_ligne) WHERE r.rang_id > 1;
INSERT INTO qualite.quarantaine_cartes
SELECT n.num_ligne, n.id_operation, m.motif, 'QUARANTAINE',
  to_jsonb(n) - 'num_ligne' - 'montant_n' - 'horodatage_n' - 'pays_n', now()
FROM norm n JOIN motifs m USING (num_ligne) JOIN rang r USING (num_ligne)
WHERE m.motif IS NOT NULL AND r.rang_id = 1;

-- 4. Table propre et typée
CREATE TABLE operations.operations_cartes AS
SELECT n.id_operation,
  n.horodatage_n AS horodatage_operation,
  n.montant_n::numeric(14, 2) AS montant,
  n.devise,
  p.numero_carte,                        -- toujours celle du référentiel (corrige les numéros tronqués)
  n.id_client, n.type_operation, n.mode_saisie, n.id_commercant, n.mcc,
  nullif(n.ville_operation, '') AS ville_operation,
  n.pays_n AS pays_operation,
  nullif(n.id_appareil, '') AS id_appareil,
  nullif(n.adresse_ip, '') AS adresse_ip,
  n.score_moteur_regles::int AS score_moteur_regles,
  nullif(n.regle_principale, '') AS regle_principale,
  n.alerte_generee = 'O' AS alerte_generee,
  n.statut_operation,
  n.date_chargement::date AS date_chargement
FROM norm n
JOIN rang r USING (num_ligne)
JOIN motifs m USING (num_ligne)
JOIN referentiel.porteurs_cartes p USING (id_client)
WHERE r.rang_id = 1 AND m.motif IS NULL;
ALTER TABLE operations.operations_cartes ADD PRIMARY KEY (id_operation);
CREATE INDEX ON operations.operations_cartes (id_client, horodatage_operation);

-- 5. Étiquettes : seules les fraudes rattachées à une opération connue et confirmées après elle
CREATE TABLE fraude.fraudes_cartes AS
SELECT f.id_operation, f.date_confirmation::date AS date_confirmation, f.type_fraude,
  f.montant_perdu::numeric(14, 2) AS montant_perdu, f.source_detection
FROM depot.fraudes_cartes_brutes f
JOIN operations.operations_cartes o USING (id_operation)
WHERE f.date_confirmation::date >= o.horodatage_operation::date;
ALTER TABLE fraude.fraudes_cartes ADD PRIMARY KEY (id_operation);

INSERT INTO qualite.quarantaine_cartes
SELECT NULL, f.id_operation,
  CASE
    WHEN o.id_operation IS NOT NULL THEN 'ETIQUETTE_AVANT_OPERATION'
    WHEN EXISTS (SELECT 1 FROM depot.operations_cartes_brutes b WHERE b.id_operation = f.id_operation)
      THEN 'ETIQUETTE_OPERATION_EN_QUARANTAINE'
    ELSE 'ETIQUETTE_SANS_OPERATION'
  END,
  'QUARANTAINE', to_jsonb(f), now()
FROM depot.fraudes_cartes_brutes f
LEFT JOIN operations.operations_cartes o USING (id_operation)
WHERE o.id_operation IS NULL OR f.date_confirmation::date < o.horodatage_operation::date;

-- 6. Compte rendu
SELECT 'lignes en entrée' AS indicateur, count(*)::text AS valeur FROM depot.operations_cartes_brutes
UNION ALL SELECT 'opérations propres', count(*)::text FROM operations.operations_cartes
UNION ALL SELECT 'fraudes étiquetées retenues', count(*)::text FROM fraude.fraudes_cartes
UNION ALL SELECT 'numéros de carte corrigés depuis le référentiel', count(*)::text FROM motifs WHERE carte_corrigee
UNION ALL SELECT 'écartées : ' || motif, count(*)::text FROM qualite.quarantaine_cartes GROUP BY motif;
