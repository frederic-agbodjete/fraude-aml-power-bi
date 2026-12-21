/* 02 - Nettoyage : identifiants courts, libellés français, tranches d'âge */
USE FraudeAML;
GO
SET NOCOUNT ON;
DROP TABLE IF EXISTS aml.transactions;
SELECT ISNULL(CAST(CONCAT('TXN-', FORMAT(ROW_NUMBER() OVER (ORDER BY date_transaction, heure_transaction, id_transaction_source), '000000')) AS varchar(10)), '') AS id_transaction,
       CAST(CONCAT('CUST-', FORMAT(ROW_NUMBER() OVER (ORDER BY id_client_source), '000000')) AS varchar(11)) AS id_client,
       IIF(genre = 'Male', N'Homme', N'Femme') AS genre, age,
       CASE WHEN age < 25 THEN N'18-24 ans' WHEN age < 35 THEN N'25-34 ans' WHEN age < 45 THEN N'35-44 ans'
            WHEN age < 55 THEN N'45-54 ans' WHEN age < 65 THEN N'55-64 ans' ELSE N'65-70 ans' END AS tranche_age,
       etat, ville,
       CASE type_compte WHEN 'Savings' THEN N'Épargne' WHEN 'Checking' THEN N'Courant' ELSE N'Entreprise' END AS type_compte,
       date_transaction, DATEPART(HOUR, heure_transaction) AS heure, montant, solde,
       CASE type_transaction WHEN 'Transfer' THEN N'Virement' WHEN 'Bill Payment' THEN N'Paiement de facture' WHEN 'Withdrawal' THEN N'Retrait'
            WHEN 'Credit' THEN N'Crédit' ELSE N'Débit' END AS type_transaction,
       CASE appareil WHEN 'Desktop' THEN N'Ordinateur' WHEN 'ATM' THEN N'DAB' WHEN 'POS' THEN N'TPE' ELSE appareil END AS canal,
       libelle, est_fraude, empreinte_contact
INTO aml.transactions FROM brut.kaggle;
ALTER TABLE aml.transactions ADD CONSTRAINT pk_transactions PRIMARY KEY (id_transaction);
CREATE INDEX ix_contact ON aml.transactions (empreinte_contact);
GO
