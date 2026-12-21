/* 05 - Vues lues par Power BI (aucune donnée personnelle) */
USE FraudeAML;
GO
CREATE OR ALTER VIEW bi.Regles AS SELECT id_regle, scenario, definition, points FROM aml.regle;
GO
CREATE OR ALTER VIEW bi.Transactions AS
SELECT t.id_transaction, t.id_client, t.genre, t.age, t.tranche_age, t.etat, t.type_compte, t.date_transaction, t.heure,
       t.montant, t.solde, t.type_transaction, t.canal, t.est_fraude, CAST(IIF(a.id_transaction IS NULL, 0, 1) AS int) AS est_signalee,
       COALESCE(a.score, 0) AS score, COALESCE(a.niveau, N'Aucune alerte') AS niveau_risque, COALESCE(a.scenario_principal, N'Aucun') AS scenario_principal
FROM aml.transactions t LEFT JOIN aml.alerte a ON a.id_transaction = t.id_transaction;
GO
CREATE OR ALTER VIEW bi.Declenchements AS
SELECT d.id_transaction, d.id_regle, t.est_fraude FROM aml.declenchement d JOIN aml.transactions t ON t.id_transaction = d.id_transaction;
GO
