-- Phase 2 : vues pseudonymisées des nouveaux canaux et pont entre les silos (cours p. 28 : « cartes, virements et
-- banque mobile ne sont pas croisés pour un même client »). Même clé HMAC que la phase 0 (securite.pseudo).
-- Finalité unique : détection de la fraude. Aucune donnée d'identité.

-- Pont entre les canaux : une carte pseudonymisée -> son client pseudonymisé
DROP VIEW IF EXISTS ia.v_pont_cartes_clients CASCADE;
CREATE VIEW ia.v_pont_cartes_clients AS
SELECT securite.pseudo(numero_carte) AS carte_pseudo, securite.pseudo(id_client) AS client_pseudo
FROM referentiel.porteurs_cartes;

-- Virements instantanés et paiements mobiles, lus par le modèle
DROP VIEW IF EXISTS ia.v_entrainement_canaux CASCADE;
CREATE VIEW ia.v_entrainement_canaux AS
SELECT
  o.id_operation, o.horodatage_operation, o.type_operation, o.montant, o.canal_initiation,
  securite.pseudo(o.id_client) AS client_pseudo,
  securite.pseudo(o.iban_beneficiaire) AS beneficiaire_pseudo,
  substr(o.iban_beneficiaire, 5, 3) AS banque_beneficiaire,
  o.id_commercant,
  securite.pseudo(o.id_appareil) AS appareil_pseudo,
  regexp_replace(o.adresse_ip, '\.[0-9]+$', '.0') AS reseau_ip,
  o.score_moteur_regles, o.alerte_generee, o.moment_alerte, o.statut_operation,
  (f.id_operation IS NOT NULL) AS fraude, f.date_confirmation, f.type_fraude
FROM operations.operations_canaux o
LEFT JOIN fraude.fraudes_canaux f USING (id_operation);

-- Événements de sécurité de la banque mobile, pseudonymisés
DROP VIEW IF EXISTS ia.v_evenements_mobile CASCADE;
CREATE VIEW ia.v_evenements_mobile AS
SELECT id_evenement, horodatage_evenement, securite.pseudo(id_client) AS client_pseudo, type_evenement,
  securite.pseudo(id_appareil) AS appareil_pseudo, regexp_replace(adresse_ip, '\.[0-9]+$', '.0') AS reseau_ip, resultat
FROM operations.evenements_mobile;

-- Attributs d'équité par client (mesure seulement, jamais lus par le modèle)
DROP VIEW IF EXISTS ia.v_groupes_equite_clients CASCADE;
CREATE VIEW ia.v_groupes_equite_clients AS
SELECT securite.pseudo(p.id_client) AS client_pseudo, g.tranche_age, g.region
FROM referentiel.porteurs_cartes p
JOIN ia.v_groupes_equite g ON g.carte_pseudo = securite.pseudo(p.numero_carte);

-- Journal des décisions de la phase 2 (tous canaux)
CREATE TABLE IF NOT EXISTS ia.scores_deploiement (
  id_operation TEXT PRIMARY KEY, canal TEXT, version_modele TEXT, score_modele NUMERIC(6, 4),
  decision_modele TEXT, decision_regles TEXT, latence_ms NUMERIC(8, 3), raisons TEXT, date_scoring TIMESTAMPTZ
);

-- Vues de contrôle pour la porte qualité (mêmes colonnes avant et après correction)
CREATE OR REPLACE VIEW depot.v_operations_canaux_typees AS
SELECT b.*, CASE WHEN montant ~ '^[0-9]+(\.[0-9]+)?$' THEN montant::numeric END AS montant_num,
  (type_operation <> 'VIREMENT_INSTANTANE' OR qualite.iban_valide(iban_beneficiaire)) AS iban_beneficiaire_valide
FROM depot.operations_canaux_brutes b;

CREATE OR REPLACE VIEW operations.v_operations_canaux_controle AS
SELECT id_operation, to_char(horodatage_operation, 'YYYY-MM-DD HH24:MI:SS') AS horodatage_operation, type_operation,
  id_client, iban_emetteur, iban_beneficiaire, id_commercant, to_char(montant, 'FM999999990.00') AS montant, devise,
  canal_initiation, id_appareil, adresse_ip, score_moteur_regles::text AS score_moteur_regles,
  montant AS montant_num,
  (type_operation <> 'VIREMENT_INSTANTANE' OR qualite.iban_valide(iban_beneficiaire)) AS iban_beneficiaire_valide
FROM operations.operations_canaux;

-- Rapprochement des silos, mesuré comme une règle qualité : chaque opération des nouveaux canaux doit retrouver
-- son client dans le référentiel des porteurs de carte
CREATE OR REPLACE VIEW qualite.v_rapprochement_canaux AS
SELECT o.id_operation, (p.id_client IS NOT NULL) AS client_rapproche
FROM operations.operations_canaux o LEFT JOIN referentiel.porteurs_cartes p USING (id_client);

GRANT USAGE ON SCHEMA ia TO equipe_ia;
GRANT SELECT ON ia.v_pont_cartes_clients, ia.v_entrainement_canaux, ia.v_evenements_mobile, ia.v_groupes_equite_clients TO equipe_ia;
GRANT SELECT, INSERT, UPDATE ON ia.scores_deploiement TO equipe_ia;
