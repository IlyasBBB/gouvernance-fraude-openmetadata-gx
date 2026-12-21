-- Phase 1 : vue d'entraînement du modèle de scoring, pseudonymisée (cours p. 103, principe « vie privée » :
-- minimiser et pseudonymiser). Réutilise la fonction securite.pseudo de sql/04_prestataire.sql.
-- Finalité unique : détection de la fraude carte. Toute autre réutilisation (crédit, marketing) est interdite
-- (cours p. 111 : mêmes données que le scoring de crédit, autre finalité).

CREATE SCHEMA IF NOT EXISTS ia;

DROP VIEW IF EXISTS ia.v_entrainement_cartes CASCADE;
CREATE VIEW ia.v_entrainement_cartes AS
SELECT
  o.id_operation,
  o.horodatage_operation,
  o.montant,
  securite.pseudo(o.numero_carte) AS carte_pseudo,
  o.type_operation,
  o.mode_saisie,
  o.id_commercant,
  o.mcc,
  o.ville_operation,
  o.pays_operation,
  securite.pseudo(o.id_appareil) AS appareil_pseudo,
  regexp_replace(o.adresse_ip, '\.[0-9]+$', '.0') AS reseau_ip,
  o.score_moteur_regles,
  o.alerte_generee,
  -- étiquette : fraude confirmée par l'équipe fraude
  (f.id_operation IS NOT NULL) AS fraude,
  f.date_confirmation,
  f.type_fraude
FROM operations.operations_cartes o
LEFT JOIN fraude.fraudes_cartes f USING (id_operation);

-- Attributs servant UNIQUEMENT à mesurer l'équité (cours p. 103, principe 5). Jamais lus par le modèle.
DROP VIEW IF EXISTS ia.v_groupes_equite CASCADE;
CREATE VIEW ia.v_groupes_equite AS
SELECT
  securite.pseudo(p.numero_carte) AS carte_pseudo,
  CASE
    WHEN age(DATE '2026-05-01', p.date_naissance) < INTERVAL '30 years' THEN '18-29'
    WHEN age(DATE '2026-05-01', p.date_naissance) < INTERVAL '45 years' THEN '30-44'
    WHEN age(DATE '2026-05-01', p.date_naissance) < INTERVAL '60 years' THEN '45-59'
    ELSE '60+'
  END AS tranche_age,
  p.region
FROM referentiel.porteurs_cartes p;

-- Scores du modèle et décisions (alimenté par src/phase1/pilote.py) : journal exigé par le cours (p. 104, « toujours »)
CREATE TABLE IF NOT EXISTS ia.scores_pilote (
  id_operation TEXT PRIMARY KEY,
  version_modele TEXT,
  score_modele NUMERIC(6, 4),
  decision_modele TEXT,          -- ALERTE ou ACCEPTEE
  decision_regles TEXT,
  raisons TEXT,                  -- les trois variables qui ont le plus poussé le score
  date_scoring TIMESTAMPTZ
);

-- Rôle de l'équipe IA : lecture des vues pseudonymisées seulement
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'equipe_ia') THEN
    CREATE ROLE equipe_ia NOLOGIN;
  END IF;
END $$;
GRANT USAGE ON SCHEMA ia TO equipe_ia;
GRANT SELECT ON ia.v_entrainement_cartes, ia.v_groupes_equite TO equipe_ia;
GRANT SELECT, INSERT, UPDATE ON ia.scores_pilote TO equipe_ia;
