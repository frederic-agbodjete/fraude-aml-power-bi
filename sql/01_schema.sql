/* 01 - Base, schémas et table brute (SQL Server 2022 Express)
   Table sans clé primaire : le chargement évite ainsi un tri coûteux ; l'unicité est contrôlée en 02 et 06.
   Ni nom, ni téléphone, ni e-mail : seule une empreinte SHA-256 du couple téléphone + e-mail est chargée. */
IF DB_ID('FraudeAML') IS NULL CREATE DATABASE FraudeAML;
GO
ALTER DATABASE FraudeAML SET RECOVERY SIMPLE;
GO
USE FraudeAML;
GO
IF SCHEMA_ID('brut') IS NULL EXEC('CREATE SCHEMA brut');   -- données telles que reçues
GO
IF SCHEMA_ID('aml') IS NULL EXEC('CREATE SCHEMA aml');     -- règles et scores
GO
IF SCHEMA_ID('bi') IS NULL EXEC('CREATE SCHEMA bi');       -- vues lues par Power BI
GO
DROP TABLE IF EXISTS brut.kaggle;
CREATE TABLE brut.kaggle (
    id_client_source varchar(36) NOT NULL, genre varchar(10) NOT NULL, age int NOT NULL, etat varchar(60) NOT NULL, ville varchar(60) NOT NULL,
    type_compte varchar(20) NOT NULL, id_transaction_source varchar(36) NOT NULL, date_transaction date NOT NULL,
    heure_transaction time(0) NOT NULL, montant decimal(18,2) NOT NULL CHECK (montant > 0), type_transaction varchar(20) NOT NULL,
    categorie_marchand varchar(30) NOT NULL, solde decimal(18,2) NOT NULL CHECK (solde > 0), appareil varchar(10) NOT NULL,
    libelle varchar(80) NOT NULL, est_fraude tinyint NOT NULL, empreinte_contact char(64) NOT NULL);
GO
