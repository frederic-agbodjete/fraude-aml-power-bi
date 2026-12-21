/* 04 - Score de risque (0-100) des transactions signalées
   Points des règles déclenchées + jusqu'à 30 points selon le montant + 10 points si le solde est inférieur à 10 000 ₹ */
USE FraudeAML;
GO
SET NOCOUNT ON;
DROP TABLE IF EXISTS aml.alerte;
WITH s AS (
    SELECT t.id_transaction, COUNT(*) AS nb_regles,
           SUM(r.points) + 30.0 * MAX(t.montant) / 100000 + MAX(IIF(t.solde < 10000, 10, 0)) AS brut
    FROM aml.declenchement d JOIN aml.regle r ON r.id_regle = d.id_regle JOIN aml.transactions t ON t.id_transaction = d.id_transaction
    GROUP BY t.id_transaction),
p AS (   -- règle principale : la mieux notée, puis la première par ordre alphabétique
    SELECT d.id_transaction, r.scenario, ROW_NUMBER() OVER (PARTITION BY d.id_transaction ORDER BY r.points DESC, r.id_regle) AS rang
    FROM aml.declenchement d JOIN aml.regle r ON r.id_regle = d.id_regle)
SELECT s.id_transaction, s.nb_regles, CAST(ROUND(IIF(s.brut > 100, 100, s.brut), 0) AS int) AS score, p.scenario AS scenario_principal
INTO aml.alerte FROM s JOIN p ON p.id_transaction = s.id_transaction AND p.rang = 1;
ALTER TABLE aml.alerte ADD niveau AS CASE WHEN score >= 70 THEN N'Élevé' WHEN score >= 50 THEN N'Moyen' ELSE N'Faible' END PERSISTED;
CREATE UNIQUE CLUSTERED INDEX ux_alerte ON aml.alerte (id_transaction);
GO
