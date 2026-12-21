/* 03 - Détection : 6 scénarios fraude / AML.
   La base ne contient qu'une transaction par client : aucune règle ne peut s'appuyer sur un historique.
   Les règles ne lisent jamais est_fraude ; cette colonne sert ensuite à mesurer leur efficacité réelle. */
USE FraudeAML;
GO
SET NOCOUNT ON;
DROP TABLE IF EXISTS aml.declenchement, aml.regle;
CREATE TABLE aml.regle (id_regle char(2) PRIMARY KEY, scenario nvarchar(50), definition nvarchar(200), points int);
INSERT aml.regle VALUES
 ('S1', N'Montant sans rapport avec le solde', N'Montant au moins 15 fois supérieur au solde du compte', 40),
 ('S2', N'Compte vidé',                        N'Montant compris entre 99 % et 100 % du solde', 35),
 ('S3', N'Juste sous le seuil',                N'Retrait ou crédit entre 49 000 et 49 999 ₹, sous le seuil de contrôle de 50 000 ₹', 30),
 ('S4', N'Achat de crypto-actifs',             N'Libellé bitcoin ou crypto-monnaie, montant d''au moins 50 000 ₹', 35),
 ('S5', N'Gros montant de nuit',               N'Au moins 95 000 ₹ entre minuit et 5 h', 25),
 ('S6', N'Coordonnées partagées',              N'Même téléphone et même e-mail pour plusieurs clients', 40);

SELECT t.id_transaction, x.id_regle
INTO aml.declenchement
FROM aml.transactions t
LEFT JOIN (SELECT empreinte_contact FROM aml.transactions GROUP BY empreinte_contact HAVING COUNT(DISTINCT id_client) > 1) p
       ON p.empreinte_contact = t.empreinte_contact
CROSS APPLY (VALUES
    ('S1', IIF(t.montant >= 15 * t.solde, 1, 0)),
    ('S2', IIF(t.montant BETWEEN 0.99 * t.solde AND t.solde, 1, 0)),
    ('S3', IIF(t.type_transaction IN (N'Retrait', N'Crédit') AND t.montant >= 49000 AND t.montant < 50000, 1, 0)),
    ('S4', IIF((t.libelle LIKE '%bitcoin%' OR t.libelle LIKE '%crypto%') AND t.montant >= 50000, 1, 0)),
    ('S5', IIF(t.heure < 5 AND t.montant >= 95000, 1, 0)),
    ('S6', IIF(p.empreinte_contact IS NOT NULL, 1, 0))
) x(id_regle, vrai)
WHERE x.vrai = 1;
CREATE UNIQUE CLUSTERED INDEX ux_declenchement ON aml.declenchement (id_transaction, id_regle);
GO
