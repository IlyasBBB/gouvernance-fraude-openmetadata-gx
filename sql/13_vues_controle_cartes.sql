-- Phase 1 : vues sur lesquelles tourne la porte qualité (même suite de règles avant et après correction)

-- Avant correction : la zone de dépôt telle que reçue, plus des conversions sûres (NULL si illisible)
CREATE OR REPLACE VIEW depot.v_operations_cartes_typees AS
SELECT b.*,
  CASE WHEN montant ~ '^[0-9]+(\.[0-9]+)?$' THEN montant::numeric END AS montant_num,
  qualite.luhn_valide(numero_carte) AS carte_valide
FROM depot.operations_cartes_brutes b;

-- Après correction : la table propre, présentée avec les mêmes colonnes texte
CREATE OR REPLACE VIEW operations.v_operations_cartes_controle AS
SELECT
  id_operation,
  to_char(horodatage_operation, 'YYYY-MM-DD HH24:MI:SS') AS horodatage_operation,
  to_char(montant, 'FM999999990.00') AS montant,
  devise, numero_carte, id_client, type_operation, mode_saisie, id_commercant, mcc,
  ville_operation, pays_operation, id_appareil, adresse_ip,
  score_moteur_regles::text AS score_moteur_regles,
  CASE WHEN alerte_generee THEN 'O' ELSE 'N' END AS alerte_generee,
  statut_operation,
  to_char(date_chargement, 'YYYY-MM-DD') AS date_chargement,
  montant AS montant_num,
  qualite.luhn_valide(numero_carte) AS carte_valide
FROM operations.operations_cartes;

-- Étiquettes : chaque fraude doit viser une opération connue et être confirmée après elle
CREATE OR REPLACE VIEW depot.v_etiquettes_cartes_brutes AS
WITH ops AS (
  SELECT id_operation,
    min(CASE WHEN horodatage_operation ~ '^\d{4}-\d{2}-\d{2}' THEN left(horodatage_operation, 10)::date END) AS jour
  FROM depot.operations_cartes_brutes GROUP BY id_operation)
SELECT f.id_operation,
  (o.id_operation IS NOT NULL) AS operation_connue,
  coalesce(f.date_confirmation::date >= o.jour, true) AS confirmation_apres
FROM depot.fraudes_cartes_brutes f
LEFT JOIN ops o USING (id_operation);

CREATE OR REPLACE VIEW fraude.v_etiquettes_cartes_controle AS
SELECT f.id_operation,
  (o.id_operation IS NOT NULL) AS operation_connue,
  coalesce(f.date_confirmation >= o.horodatage_operation::date, false) AS confirmation_apres
FROM fraude.fraudes_cartes f
LEFT JOIN operations.operations_cartes o USING (id_operation);
