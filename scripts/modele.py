"""Modèle sémantique FraudeAML : Transactions et Declenchements (faits), Etats, Regles et Calendrier (dimensions)."""
import os

from tmdl import T1, Table, csv_table, q, tag

DATE, INR, PCT, ENT = "dd/mm/yyyy", "#,0 ₹", "0.00 %", "#,0"
CACHE = {"hidden": True}
ORDRE = """    Ordre = Table.AddColumn(Types, "ordre_risque", each if [niveau_risque] = "Élevé" then 1 else if [niveau_risque] = "Moyen" then 2 else if [niveau_risque] = "Faible" then 3 else 4, Int64.Type)
"""


def construire_modele(racine, dossier):
    d = os.path.join(racine, "definition")
    os.makedirs(os.path.join(d, "tables"), exist_ok=True)
    tx = csv_table("Transactions", "transactions.csv", [
        ("id_transaction", "string", {"key": True}), ("id_client", "string"), ("genre", "string"), ("age", "int64", {"fmt": "0"}),
        ("tranche_age", "string"), ("etat", "string", CACHE), ("type_compte", "string"), ("date_transaction", "dateTime", {"fmt": DATE}),
        ("heure", "int64", {"fmt": "0"}), ("montant", "double", {"fmt": INR}), ("solde", "double", {"fmt": INR}),
        ("type_transaction", "string"), ("canal", "string"), ("est_fraude", "int64", {"fmt": "0"}), ("est_signalee", "int64", {"fmt": "0"}),
        ("score", "int64", {"fmt": "0"}), ("niveau_risque", "string", {"sort_by": "ordre_risque"}), ("scenario_principal", "string")])
    # l'ordre des niveaux est calculé dans Power Query pour éviter une dépendance circulaire
    tx.partition = (tx.partition[0], tx.partition[1].replace("in\n    Types", ORDRE + "in\n    Ordre").replace('"en-US")\n', '"en-US"),\n'))
    tx.col("ordre_risque", "int64", fmt="0", hidden=True)
    tx.col("resultat", "string", expr='IF(Transactions[est_fraude] = 1, "Fraude", "Légitime")')
    dc = csv_table("Declenchements", "declenchements.csv", [
        ("id_transaction", "string", CACHE), ("id_regle", "string", CACHE), ("est_fraude", "int64", {"fmt": "0"})])
    rg = csv_table("Regles", "regles.csv", [
        ("id_regle", "string", {"key": True}), ("scenario", "string"), ("definition", "string"), ("points", "int64", {"fmt": "0"})])
    et = csv_table("Etats", "etats.csv", [
        ("etat", "string", {"key": True}), ("latitude", "double", {"fmt": "0.0", "category": "Latitude"}),
        ("longitude", "double", {"fmt": "0.0", "category": "Longitude"})])
    ca = Table("Calendrier", data_category="Time")
    ca.col("Date", "dateTime", fmt=DATE, key=True, source="[Date]")
    ca.partition = ("calculated", "CALENDAR(DATE(2025, 1, 1), DATE(2025, 1, 31))")

    m = Table("_Mesures")
    m.col("Info", "string", hidden=True, source="[Info]")
    m.partition = ("calculated", 'ROW("Info", "Table des mesures")')
    F = "1. Fraude"
    m.measure("Transactions totales", "COUNTROWS(Transactions)", ENT, F)
    m.measure("Fraudes", "SUM(Transactions[est_fraude])", ENT, F)
    m.measure("Taux de fraude", "DIVIDE([Fraudes], [Transactions totales])", PCT, F)
    m.measure("Montant total", "SUM(Transactions[montant])", INR, F)
    m.measure("Montant fraudé", "CALCULATE([Montant total], KEEPFILTERS(Transactions[est_fraude] = 1))", INR, F)
    m.measure("Montant moyen", "AVERAGE(Transactions[montant])", INR, F)
    m.measure("Solde moyen", "AVERAGE(Transactions[solde])", INR, F)
    m.measure("Montant top 10 États", "IF(RANKX(ALLSELECTED(Etats[etat]), [Montant total]) <= 10, [Montant total])", INR, F)
    F = "2. Alertes et LCB-FT"
    m.measure("Alertes totales", "SUM(Transactions[est_signalee])", ENT, F)
    for n in ("Élevé", "Moyen", "Faible"):
        m.measure(f"Alertes risque {n.lower()}", f'CALCULATE([Alertes totales], KEEPFILTERS(Transactions[niveau_risque] = "{n}"))', ENT, F)
    m.measure("Montant signalé (M ₹)", "DIVIDE(CALCULATE([Montant total], KEEPFILTERS(Transactions[est_signalee] = 1)), 1000000)", "#,0.0", F)
    m.measure("Fraudes signalées", "CALCULATE([Fraudes], KEEPFILTERS(Transactions[est_signalee] = 1))", ENT, F)
    m.measure("Taux de fraude des alertes", "DIVIDE([Fraudes signalées], [Alertes totales])", PCT, F)
    m.measure("Taux de faux positifs", "DIVIDE([Alertes totales] - [Fraudes signalées], [Alertes totales])", "0.0 %", F)
    m.measure("Part de fraude couverte", "DIVIDE([Fraudes signalées], [Fraudes])", "0.0 %", F)
    m.measure("Taux d'alerte", "DIVIDE([Alertes totales], [Transactions totales])", PCT, F)
    F = "3. Règles"
    m.measure("Déclenchements", "COUNTROWS(Declenchements)", ENT, F)
    m.measure("Fraudes par règle", "SUM(Declenchements[est_fraude])", ENT, F)
    m.measure("% fraude de la règle", "DIVIDE([Fraudes par règle], [Déclenchements])", PCT, F)
    m.measure("Faux positifs de la règle", "DIVIDE([Déclenchements] - [Fraudes par règle], [Déclenchements])", "0.0 %", F)
    F = "4. Clients"
    m.measure("Clients", "DISTINCTCOUNT(Transactions[id_client])", ENT, F)
    m.measure("Clients signalés", "CALCULATE([Clients], KEEPFILTERS(Transactions[est_signalee] = 1))", ENT, F)
    m.measure("Clients à haut risque", 'CALCULATE([Clients], KEEPFILTERS(Transactions[niveau_risque] = "Élevé"))', ENT, F)
    m.measure("Âge moyen", "AVERAGE(Transactions[age])", "0.0", F)
    for c in ("Latitude", "Longitude"):
        m.measure(c, f"AVERAGE(Etats[{c.lower()}])", "0.0", F)
    # la base s'arrête le 31 janvier après une seule transaction : ce jour est exclu des courbes
    for x in ("Transactions", "Alertes"):
        m.measure(f"{x} par jour", f"IF(MAX(Calendrier[Date]) < DATE(2025, 1, 31), [{x} totales])", ENT, F)
    F = "5. Textes et couleurs"

    def note(nom, dax):
        m.measure(f"Note {nom}", dax, folder=F)

    def pct(x):
        return f'FORMAT({x}, "0.00 %", "fr-FR")'
    note("période", '"janvier 2025"')
    note("fraudes", 'FORMAT(DIVIDE([Montant fraudé], 1000000), "#,0", "fr-FR") & " M ₹ en jeu"')
    note("taux", '"fraudes / transactions"')
    note("solde", '"au moment de l\'opération"')
    note("alertes", pct("[Taux d'alerte]") + ' & " des transactions"')
    note("élevé", 'FORMAT(DIVIDE([Alertes risque élevé], [Alertes totales]), "0.0 %", "fr-FR") & " des alertes"')
    note("montant signalé", '"millions de roupies"')
    note("faux positifs", '"alertes sans fraude"')
    note("clients", '"une transaction chacun"')
    note("signalés", 'FORMAT(DIVIDE([Clients signalés], [Clients]), "0.0 %", "fr-FR") & " des clients"')
    note("haut risque", '"score de 70 ou plus"')
    note("couverture", '"des fraudes sont signalées"')
    note("âge", '"de " & MIN(Transactions[age]) & " à " & MAX(Transactions[age]) & " ans"')
    note("montant moyen", '"par transaction"')
    m.measure("Constat", f'''"Fraude parmi les alertes : " & {pct("[Taux de fraude des alertes]")} & ", contre " & {pct("[Taux de fraude]")} & " sur l'ensemble des transactions."''', folder=F)
    m.measure("Couleur taux de fraude", 'VAR t = [Taux de fraude]\nRETURN\n    SWITCH(TRUE(), t >= 0.053, "#B91C1C", t >= 0.05, "#EF4444", "#FCA5A5")', folder=F)
    m.measure("Couleur taux d'alerte", 'VAR t = [Taux d\'alerte]\nRETURN\n    SWITCH(TRUE(), t >= 0.032, "#B45309", t >= 0.029, "#F59E0B", "#5EEAD4")', folder=F)
    m.measure("Couleur score", 'VAR s = MAX(Transactions[score])\nRETURN\n    SWITCH(TRUE(), s >= 70, "#DC2626", s >= 50, "#D97706", "#475569")', folder=F)

    tables = [m, tx, dc, rg, et, ca]
    for t in tables:
        with open(os.path.join(d, "tables", t.name + ".tmdl"), "w", encoding="utf-8") as f:
            f.write(t.tmdl())
    rels = [("Transactions", "etat", "Etats", "etat"), ("Transactions", "date_transaction", "Calendrier", "Date"),
            ("Declenchements", "id_transaction", "Transactions", "id_transaction"), ("Declenchements", "id_regle", "Regles", "id_regle")]
    with open(os.path.join(d, "relationships.tmdl"), "w", encoding="utf-8") as f:
        for a, b, c, e in rels:
            f.write(f"relationship {tag('rel', a, b, c)}\n{T1}fromColumn: {q(a)}.{q(b)}\n{T1}toColumn: {q(c)}.{q(e)}\n\n")
    with open(os.path.join(d, "expressions.tmdl"), "w", encoding="utf-8") as f:
        f.write(f'expression DossierDonnees = "{dossier}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
                f"{T1}lineageTag: {tag('expr')}\n\n{T1}annotation PBI_ResultType = Text\n\n")
    with open(os.path.join(d, "database.tmdl"), "w", encoding="utf-8") as f:
        f.write("database\n\tcompatibilityLevel: 1600\n\n")
    with open(os.path.join(d, "model.tmdl"), "w", encoding="utf-8") as f:
        f.write("model Model\n\tculture: fr-FR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: fr-FR\n\tdataAccessOptions\n"
                "\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n"
                + "".join(f"ref table {q(t.name)}\n" for t in tables) + "\n")
    return tables
