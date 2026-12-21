/* 06 - Contrôles qualité : chaque ligne doit afficher OK */
USE FraudeAML;
GO
SET NOCOUNT ON;
WITH c(controle, obtenu, attendu) AS (
 SELECT 'Transactions chargees', COUNT(*), 200000 FROM bi.Transactions UNION ALL
 SELECT 'Identifiants de transaction uniques', COUNT(DISTINCT id_transaction), 200000 FROM bi.Transactions UNION ALL
 SELECT 'Clients distincts', COUNT(DISTINCT id_client), 200000 FROM bi.Transactions UNION ALL
 SELECT 'Fraudes conservees', SUM(est_fraude), (SELECT SUM(est_fraude) FROM brut.kaggle) FROM bi.Transactions UNION ALL
 SELECT 'Dates hors janvier 2025', COUNT(*), 0 FROM bi.Transactions WHERE date_transaction NOT BETWEEN '2025-01-01' AND '2025-01-31' UNION ALL
 SELECT 'Libelles non traduits', COUNT(*), 0 FROM bi.Transactions WHERE canal NOT IN (N'Ordinateur', 'DAB', 'TPE', 'Mobile') UNION ALL
 SELECT 'Alertes sans regle', COUNT(*), 0 FROM aml.alerte a WHERE NOT EXISTS (SELECT 1 FROM aml.declenchement d WHERE d.id_transaction = a.id_transaction) UNION ALL
 SELECT 'Transactions signalees = alertes', SUM(est_signalee), (SELECT COUNT(DISTINCT id_transaction) FROM bi.Declenchements) FROM bi.Transactions)
SELECT controle, obtenu, attendu, IIF(obtenu = attendu, 'OK', 'ECART') AS resultat FROM c;

SELECT r.id_regle, COUNT(*) AS alertes, SUM(d.est_fraude) AS fraudes, CAST(100.0 * SUM(d.est_fraude) / COUNT(*) AS decimal(5,2)) AS pct_fraude
FROM bi.Declenchements d JOIN bi.Regles r ON r.id_regle = d.id_regle GROUP BY r.id_regle ORDER BY 1;
SELECT CASE niveau WHEN N'Élevé' THEN 'Eleve' ELSE niveau END AS niveau, COUNT(*) AS alertes FROM aml.alerte GROUP BY niveau;
GO
