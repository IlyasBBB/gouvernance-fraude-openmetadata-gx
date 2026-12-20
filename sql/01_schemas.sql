-- Schémas qui figurent les systèmes sources et les zones de traitement
CREATE SCHEMA IF NOT EXISTS depot;        -- copie exacte des fichiers reçus
CREATE SCHEMA IF NOT EXISTS referentiel;  -- clients et comptes dédoublonnés
CREATE SCHEMA IF NOT EXISTS operations;   -- transactions corrigées et typées
CREATE SCHEMA IF NOT EXISTS fraude;       -- alertes et fraudes avérées
CREATE SCHEMA IF NOT EXISTS qualite;      -- quarantaine et historique des contrôles
CREATE SCHEMA IF NOT EXISTS prestataire;  -- ce que voit le prestataire externe
CREATE EXTENSION IF NOT EXISTS pgcrypto;
