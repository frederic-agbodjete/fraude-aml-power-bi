"""Rapport PBIR FraudeAML : 3 pages reliées (navigation + filtres synchronisés)."""
import json
import os
import uuid

SCH = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
V_VC, V_PAGE, V_REPORT = "2.4.0", "2.0.0", "3.0.0"
W, H, X0, XF = 1280, 720, 164, 1270
M = "_Mesures"
TXT, MUTED, LINE = "#1E293B", "#64748B", "#E2E8F0"
ROUGE, ORANGE, BLEU, VERT = "#DC2626", "#F59E0B", "#3B82F6", "#16A34A"
CANAUX = {"Mobile": "#6D28D9", "Ordinateur": "#0891B2", "TPE": "#F97316", "DAB": "#3B82F6"}


def L(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    else:
        s = f"{v}D" if isinstance(v, (int, float)) else "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def C(h):
    return {"solid": {"color": L(h)}}


def P(sel=None, **kw):
    e = {"properties": {k: v if isinstance(v, dict) else L(v) for k, v in kw.items()}}
    if sel:
        e["selector"] = sel
    return e


def mes(n):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": M}}, "Property": n}}


def col(t, n):
    return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": n}}


def proj(f, nom=None):
    k = "Measure" if "Measure" in f else "Column"
    p = {"field": f, "queryRef": f[k]["Expression"]["SourceRef"]["Entity"] + "." + f[k]["Property"], "nativeQueryRef": f[k]["Property"]}
    if nom:
        p["displayName"] = nom
    return p


def par_mesure(m):
    return {"solid": {"color": {"expr": mes(m)}}}


CHAQUE = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


def valeur(champ, v):
    return {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": champ, "Right": {"Literal": {"Value": f"'{v}'"}}}}}]}


def couleurs(champ, d):
    return [P(valeur(champ, v), fill=C(c)) for v, c in d.items()]


def filtre(table, champ, valeurs):
    def lit(v):
        return {"Literal": {"Value": f"{v}L" if isinstance(v, int) else f"'{v}'"}}
    return {"name": uuid.uuid5(uuid.NAMESPACE_URL, f"aml/f/{table}/{champ}").hex[:20], "field": col(table, champ), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "t", "Entity": table, "Type": 0}], "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": champ}}],
                "Values": [[lit(v)] for v in valeurs]}}}]}}


NU = {"background": [P(show=False)], "border": [P(show=False)], "title": [P(show=False)], "visualHeader": [P(show=False)],
      "padding": [P(top=0, bottom=0, left=0, right=0)]}
SANS_AXE = {"valueAxis": [P(show=False, gridlineShow=False)], "categoryAxis": [P(showAxisTitle=False)]}
ETIQ = {"labels": [P(show=True, fontSize=9, color=C(TXT))]}


class Page:
    def __init__(self, nom, court, titre, accent, fonce, fond):
        self.nom, self.court, self.titre, self.accent, self.fonce, self.fond = nom, court, titre, accent, fonce, fond
        self.v = []

    def add(self, typ, x, y, w, h, roles=None, titre=None, objets=None, cadre=None, tri=None, filtres=None, sync=None):
        z = (len(self.v) + 1) * 100
        vis = {"visualType": typ}
        if roles:
            vis["query"] = {"queryState": {r: {"projections": [proj(*(f if isinstance(f, tuple) else (f,))) for f in fs]}
                                           for r, fs in roles.items()}}
            if tri:
                vis["query"]["sortDefinition"] = {"sort": [{"field": tri[0], "direction": tri[1]}], "isDefaultSort": False}
        if objets:
            vis["objects"] = objets
        cont = dict(cadre or {})
        if titre:
            cont["title"] = [P(show=True, text=titre)]
        if cont:
            vis["visualContainerObjects"] = cont
        if sync:
            vis["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
        vis["drillFilterOtherVisuals"] = True
        d = {"$schema": f"{SCH}visualContainer/{V_VC}/schema.json", "name": uuid.uuid5(uuid.NAMESPACE_URL, f"aml/{self.nom}/{z}").hex[:20],
             "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}, "visual": vis}
        if filtres:
            d["filterConfig"] = {"filters": filtres}
        self.v.append(d)

    def bloc(self, x, y, w, h, couleur, rayon=0, bord=None):
        self.add("textbox", x, y, w, h, objets={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": " "}]}]}}]}, cadre={
            **NU, "background": [P(show=True, color=C(couleur), transparency=0)],
            "border": [P(show=True, color=C(bord or couleur), radius=rayon)]})

    def texte(self, x, y, w, h, lignes, align="left"):
        self.add("textbox", x, y, w, h, objets={"general": [{"properties": {"paragraphs": [
            {"textRuns": [{"value": t, "textStyle": {"fontFamily": "Segoe UI Semibold" if gras else "Segoe UI", "fontSize": f"{pt}pt", "color": c}}],
             "horizontalTextAlignment": align} for t, pt, c, gras in lignes]}}]}, cadre=NU)

    def squelette(self, pages, n):
        self.bloc(0, 0, W, 46, self.accent)
        self.bloc(0, 46, 154, H - 46, self.fonce)
        self.texte(12, 6, 860, 36, [(f"DASHBOARD {n}   |   {self.titre}", 15, "#FFFFFF", True)])
        self.texte(880, 12, 386, 28, [("Fraud, AML & Customer Intelligence", 10, "#FFFFFF", False)], "right")
        for i, p in enumerate(pages):
            on, d = p is self, {"id": "default"}
            self.add("actionButton", 8, 60 + i * 42, 138, 36, objets={
                "icon": [P(show=False)], "outline": [P(show=False)],
                "text": [P(show=True), P(d, text=p.court, fontColor=C(self.fonce if on else "#FFFFFF"), fontSize=10,
                                         fontFamily="Segoe UI Semibold", horizontalAlignment="center")],
                "fill": [P(show=True), P(d, fillColor=C("#FFFFFF" if on else self.fonce), transparency=0)]}, cadre={
                **NU, "visualLink": [P(show=True, type="PageNavigation", navigationSection=p.nom)]})
        self.texte(12, 198, 134, 24, [("FILTRES", 8, "#FFFFFF", True)])
        for i, (f, t) in enumerate([(col("Etats", "etat"), "État"), (col("Transactions", "type_compte"), "Type de compte"),
                                    (col("Transactions", "type_transaction"), "Type d'opération")]):
            self.add("slicer", 8, 222 + i * 70, 138, 64, roles={"Values": [(f, t)]}, sync=f["Column"]["Property"], objets={
                "data": [P(mode="Dropdown")], "header": [P(show=True, text=t, fontColor=C(TXT), textSize=9)],
                "items": [P(fontColor=C(TXT), background=C("#FFFFFF"), textSize=9)]},
                cadre={"padding": [P(top=2, bottom=2, left=6, right=6)], "visualHeader": [P(show=False)]})
        self.texte(12, 560, 134, 152, [("Source : base publique Kaggle", 9, "#FFFFFF", True),
                                       ("Bank Transaction Fraud Detection (S. Maru), janvier 2025, en roupies (₹). "
                                        "Alertes et scores : règles SQL du projet.", 8, "#FFFFFF", False)])

    def kpis(self, x, y, w, h, liste, gap=8):
        n, dy = len(liste), 0
        larg = (w - (n - 1) * gap) / n
        dy = max(0, (h - 84) / 3)
        for i, (m, lib, note) in enumerate(liste):
            a = round(x + i * (larg + gap))
            self.bloc(a, y, round(larg), h, "#FFFFFF", 8, LINE)
            self.texte(a + 2, y + 5 + dy, round(larg) - 4, 22, [(lib, 9, MUTED, True)], "center")
            self.add("card", a + 4, y + 25 + dy, round(larg) - 8, 34, roles={"Values": [mes(m)]}, cadre=NU, objets={
                "labels": [P(color=C(self.accent), fontSize=19, fontFamily="Segoe UI Semibold", labelDisplayUnits=1)],
                "categoryLabels": [P(show=False)]})
            self.add("card", a + 4, y + 59 + dy * 1.6, round(larg) - 8, 20, roles={"Values": [mes(note)]}, cadre=NU, objets={
                "labels": [P(color=C(MUTED), fontSize=8, fontFamily="Segoe UI")], "categoryLabels": [P(show=False)]})

    def pastilles(self, x, y, w, h, liste, gap=8):
        n = len(liste)
        larg = (w - (n - 1) * gap) / n
        for i, (m, lib, c) in enumerate(liste):
            a = round(x + i * (larg + gap))
            self.bloc(a, y, round(larg), h, "#FFFFFF", 8, LINE)
            self.bloc(a + 12, y + 14, 6, h - 28, c, 3)
            self.texte(a + 28, y + h / 2 - 13, larg * .6 - 20, 26, [(lib, 10, TXT, True)])
            self.add("card", round(a + larg * .6), y + 8, round(larg * .38), h - 16, roles={"Values": [mes(m)]}, cadre=NU, objets={
                "labels": [P(color=C(c), fontSize=20, fontFamily="Segoe UI Semibold", labelDisplayUnits=1)],
                "categoryLabels": [P(show=False)]})


def anneau(pos="Right"):
    return {"legend": [P(show=True, position=pos, showTitle=False, fontSize=9)],
            "labels": [P(show=True, labelStyle="Percent of total", fontSize=9)], "slices": [P(innerRadiusRatio=62)]}


def carte(page, x, y, w, h, table, lieu, taille, couleur, titre, zoom, noms=True):
    """Carte en bulles : longitude en X, latitude en Y (aucun fond de carte en ligne requis)."""
    (x0, x1), (y0, y1) = zoom

    def axe(a, b):
        return P(show=False, showAxisTitle=False, gridlineShow=False, start=a, end=b)
    page.add("scatterChart", x, y, w, h, roles={
        "Category": [(col(table, lieu), "État")], "X": [(mes("Longitude"), "Longitude")],
        "Y": [(mes("Latitude"), "Latitude")], "Size": [taille]}, titre=titre, objets={
        "categoryAxis": [axe(x0, x1)], "valueAxis": [axe(y0, y1)], "legend": [P(show=False)],
        "categoryLabels": [P(show=noms, fontSize=8, color=C(MUTED))],
        "bubbles": [P(bubbleSize={"expr": {"Literal": {"Value": "-24L"}}})],
        "dataPoint": [P(CHAQUE, fill=par_mesure(couleur))]})


def construire_pages():
    p1 = Page("p1_overview", "Overview", "Overview & Risk Monitoring", "#5B21B6", "#4C1D95", "#F5F3FF")
    p2 = Page("p2_alertes", "Alerts & AML", "Alerts & AML Monitoring", "#1D4ED8", "#0B3B66", "#EFF6FF")
    p3 = Page("p3_clients", "Customers", "Customer & Transaction Intelligence", "#0F766E", "#115E59", "#F0FDFA")
    pages = [p1, p2, p3]
    for i, p in enumerate(pages, 1):
        p.squelette(pages, i)
    lg = XF - X0

    def tx(n):
        return col("Transactions", n)
    jour, canal, tcpt, typ = col("Calendrier", "Date"), tx("canal"), tx("type_compte"), tx("type_transaction")
    niv, genre, regle = tx("niveau_risque"), tx("genre"), col("Regles", "scenario")
    signalees = [filtre("Transactions", "est_signalee", [1])]
    sans_total = {"total": [P(totals=False)]}
    entier = {"labels": [P(show=True, fontSize=9, color=C(TXT), labelDisplayUnits=1)]}
    NIVEAUX = {"Élevé": ROUGE, "Moyen": ORANGE, "Faible": BLEU}
    LIGNE = {"valueAxis": [P(show=True, showAxisTitle=False, gridlineShow=True, labelDisplayUnits=1, start=0)], "categoryAxis": [P(showAxisTitle=False)]}

    # ---------------------------------------------------------------- 1. Overview & Risk Monitoring
    p1.kpis(X0, 54, lg, 84, [
        ("Transactions totales", "Transactions", "Note période"), ("Fraudes", "Transactions frauduleuses", "Note fraudes"),
        ("Taux de fraude", "Taux de fraude", "Note taux"), ("Solde moyen", "Solde moyen des comptes", "Note solde")])
    p1.add("donutChart", X0, 146, 350, 190, roles={"Category": [genre], "Y": [(mes("Fraudes"), "Fraudes")]},
           titre="Fraudes par genre", objets={**anneau(), "dataPoint": couleurs(genre, {"Homme": "#6D28D9", "Femme": "#EF4444"})})
    p1.add("barChart", X0, 344, 350, 296, roles={"Category": [col("Etats", "etat")], "Y": [(mes("Montant top 10 États"), "Montant")]},
           titre="Montant des transactions : 10 premiers États", tri=(mes("Montant top 10 États"), "Descending"),
           objets={**SANS_AXE, "labels": [P(show=True, fontSize=9, color=C(TXT), labelDisplayUnits=1000000, labelPrecision=1)], "dataPoint": [P(fill=C("#6D28D9"))]})
    p1.add("barChart", 522, 146, 372, 240, roles={"Category": [tcpt], "Series": [canal], "Y": [(mes("Fraudes"), "Fraudes")]},
           titre="Fraudes par type de compte et canal", tri=(mes("Fraudes"), "Descending"),
           objets={**SANS_AXE, "legend": [P(show=True, position="Top", showTitle=False, fontSize=9)],
                   "labels": [P(show=True, fontSize=8, color=C("#FFFFFF"), labelDisplayUnits=1)], "dataPoint": couleurs(canal, CANAUX)})
    p1.add("barChart", 522, 394, 372, 246, roles={"Category": [canal], "Y": [(mes("Fraudes"), "Fraudes")],
                                                  "Tooltips": [(mes("Taux de fraude"), "Taux de fraude")]},
           titre="Fraudes par canal", tri=(mes("Fraudes"), "Descending"),
           objets={**SANS_AXE, **entier, "dataPoint": couleurs(canal, CANAUX)})
    carte(p1, 902, 146, 368, 494, "Etats", "etat", (mes("Fraudes"), "Fraudes"), "Couleur taux de fraude",
          "Fraudes par État (rouge foncé : taux ≥ 5,3 %)", ((66, 98), (6, 37)))
    p1.pastilles(X0, 648, lg, 62, [
        ("Alertes risque élevé", "Alertes à risque élevé", ROUGE), ("Alertes risque moyen", "Alertes à risque moyen", ORANGE),
        ("Alertes risque faible", "Alertes à risque faible", BLEU)])

    # ---------------------------------------------------------------- 2. Alerts & AML Monitoring
    p2.kpis(X0, 54, 640, 122, [
        ("Alertes totales", "Alertes", "Note alertes"), ("Alertes risque élevé", "Risque élevé", "Note élevé"),
        ("Montant signalé (M ₹)", "Montant signalé", "Note montant signalé"), ("Taux de faux positifs", "Faux positifs", "Note faux positifs")])
    p2.add("lineChart", 812, 54, 458, 158, roles={"Category": [jour], "Y": [(mes("Alertes par jour"), "Alertes")]},
           titre="Alertes par jour (31 janvier exclu : 1 seule transaction)", tri=(jour, "Ascending"),
           objets={**LIGNE, "dataPoint": [P({"metadata": "_Mesures.Alertes par jour"}, fill=C("#1D4ED8"))], "lineStyles": [P(strokeWidth=2)]})
    p2.bloc(X0, 184, 640, 28, "#DBEAFE", 6)
    p2.add("card", X0 + 6, 186, 628, 24, roles={"Values": [mes("Constat")]}, cadre=NU, objets={
        "labels": [P(color=C("#0B3B66"), fontSize=10, fontFamily="Segoe UI Semibold")], "categoryLabels": [P(show=False)]})
    p2.add("tableEx", X0, 220, 496, 218, roles={"Values": [
        (regle, "Scénario"), (mes("Déclenchements"), "Alertes"), (mes("Fraudes par règle"), "Fraudes"),
        (mes("% fraude de la règle"), "% fraude"), (mes("Faux positifs de la règle"), "% faux positifs")]},
        titre="Scénarios AML et efficacité réelle", tri=(mes("Déclenchements"), "Descending"), objets=sans_total)
    p2.add("donutChart", 668, 220, 254, 218, roles={"Category": [niv], "Y": [(mes("Alertes totales"), "Alertes")]},
           titre="Alertes par niveau de risque", filtres=signalees, objets={**anneau("Bottom"), "dataPoint": couleurs(niv, NIVEAUX)})
    p2.add("barChart", 930, 220, 340, 218, roles={"Category": [typ], "Y": [(mes("Alertes totales"), "Alertes")]},
           titre="Alertes par type d'opération", tri=(mes("Alertes totales"), "Descending"),
           objets={**SANS_AXE, **entier, "dataPoint": [P(fill=C("#1D4ED8"))]})
    p2.add("columnChart", X0, 446, 420, 264, roles={"Category": [tcpt], "Series": [niv], "Y": [(mes("Alertes totales"), "Alertes")]},
           titre="Alertes par type de compte et niveau", filtres=signalees,
           objets={**SANS_AXE, "legend": [P(show=True, position="Top", showTitle=False, fontSize=9)],
                   "labels": [P(show=True, fontSize=8, color=C("#FFFFFF"), labelDisplayUnits=1)], "dataPoint": couleurs(niv, NIVEAUX)})
    p2.add("tableEx", 592, 446, 678, 264, roles={"Values": [
        (tx("id_transaction"), "Transaction"), (tx("date_transaction"), "Date"), (tx("montant"), "Montant"),
        (tx("scenario_principal"), "Scénario principal"), (tx("score"), "Score"), (tx("resultat"), "Étiquette Kaggle")]},
        titre="Alertes à risque élevé les plus récentes", tri=(tx("date_transaction"), "Descending"),
        filtres=[filtre("Transactions", "niveau_risque", ["Élevé"])],
        objets={**sans_total, "values": [P({**CHAQUE, "metadata": "Transactions.score"}, fontColor=par_mesure("Couleur score"))]})

    # ---------------------------------------------------------------- 3. Customer & Transaction Intelligence
    p3.kpis(X0, 54, lg, 84, [
        ("Clients", "Clients", "Note clients"), ("Clients signalés", "Clients signalés", "Note signalés"),
        ("Clients à haut risque", "Clients à haut risque", "Note haut risque"), ("Âge moyen", "Âge moyen", "Note âge"),
        ("Montant moyen", "Montant moyen", "Note montant moyen"), ("Part de fraude couverte", "Fraude couverte", "Note couverture")], 6)
    p3.add("columnChart", X0, 146, 330, 250, roles={"Category": [tx("tranche_age")], "Y": [(mes("Clients"), "Clients")],
                                                   "Tooltips": [(mes("Taux de fraude"), "Taux de fraude")]},
           titre="Clients par tranche d'âge", tri=(tx("tranche_age"), "Ascending"),
           objets={**SANS_AXE, **entier, "dataPoint": [P(fill=C("#0F766E"))]})
    p3.add("donutChart", 502, 146, 234, 250, roles={"Category": [canal], "Y": [(mes("Montant total"), "Montant")]}, titre="Montant par canal",
           objets={**anneau("Bottom"), "dataPoint": couleurs(canal, CANAUX)})
    p3.add("donutChart", 744, 146, 184, 250, roles={"Category": [niv], "Y": [(mes("Clients signalés"), "Clients")]}, filtres=signalees,
           titre="Clients signalés par risque", objets={**anneau("Bottom"), "dataPoint": couleurs(niv, NIVEAUX)})
    carte(p3, 936, 146, 334, 346, "Etats", "etat", (mes("Alertes totales"), "Alertes"), "Couleur taux d'alerte",
          "Alertes par État (foncé : taux d'alerte ≥ 3,2 %)", ((66, 98), (6, 37)), noms=False)
    p3.add("lineChart", 936, 500, 334, 210, roles={"Category": [jour], "Y": [(mes("Transactions par jour"), "Transactions")]},
           titre="Transactions par jour (hors 31 janvier)", tri=(jour, "Ascending"),
           objets={**LIGNE, "dataPoint": [P({"metadata": "_Mesures.Transactions par jour"}, fill=C("#0F766E"))], "lineStyles": [P(strokeWidth=2)]})
    p3.add("columnChart", X0, 404, 310, 306, roles={"Category": [tx("heure")], "Y": [(mes("Alertes totales"), "Alertes")]},
           titre="Alertes par heure de la journée", tri=(tx("heure"), "Ascending"),
           objets={**LIGNE, "dataPoint": [P(fill=C("#14B8A6"))]})
    p3.add("tableEx", 482, 404, 446, 306, roles={"Values": [
        (tx("id_client"), "Client"), (tcpt, "Compte"), (tx("montant"), "Montant"), (tx("solde"), "Solde"), (tx("score"), "Score")]},
        titre="Clients au score le plus élevé", tri=(tx("score"), "Descending"), filtres=[filtre("Transactions", "niveau_risque", ["Élevé"])],
        objets={**sans_total, "values": [P({**CHAQUE, "metadata": "Transactions.score"}, fontColor=par_mesure("Couleur score"))]})
    return pages


def S(c):
    return {"solid": {"color": c}}


THEME = {
    "name": "Fraude AML", "dataColors": ["#6D28D9", "#0891B2", "#F97316", "#3B82F6", "#14B8A6", "#EF4444", "#F59E0B", "#94A3B8"],
    "background": "#FFFFFF", "foreground": TXT, "tableAccent": "#1D4ED8",
    "textClasses": {"title": {"fontSize": 10, "fontFace": "Segoe UI Semibold", "color": TXT},
                    "label": {"fontSize": 9, "fontFace": "Segoe UI", "color": "#475569"},
                    "callout": {"fontSize": 20, "fontFace": "Segoe UI Semibold", "color": TXT}},
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": S("#FFFFFF"), "transparency": 0}],
            "border": [{"show": True, "color": S(LINE), "radius": 8}],
            "title": [{"show": True, "fontColor": S(TXT), "fontSize": 10, "fontFamily": "Segoe UI Semibold"}],
            "padding": [{"top": 6, "bottom": 6, "left": 8, "right": 8}],
            "categoryAxis": [{"labelColor": S("#475569"), "fontSize": 9, "gridlineShow": False}],
            "valueAxis": [{"labelColor": S("#475569"), "fontSize": 9, "gridlineColor": S("#EEF2F7")}]}},
        "tableEx": {"*": {
            "grid": [{"gridHorizontal": True, "gridHorizontalColor": S(LINE), "gridVertical": False, "rowPadding": 3}],
            "columnHeaders": [{"fontColor": S(TXT), "backColor": S("#E8EEF7"), "fontFamily": "Segoe UI Semibold", "fontSize": 9}],
            "values": [{"fontSize": 9, "fontColorPrimary": S(TXT), "backColorPrimary": S("#FFFFFF"), "fontColorSecondary": S(TXT),
                        "backColorSecondary": S("#F8FAFC")}]}}}}


def ecrire_json(chemin, data):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def construire_rapport(racine, modele):
    pages, d, th = construire_pages(), os.path.join(racine, "definition"), "FraudeAML.json"
    ecrire_json(os.path.join(racine, "definition.pbir"), {
        "$schema": SCH.replace("definition/", "definitionProperties/2.0.0/schema.json"), "version": "4.0",
        "datasetReference": {"byPath": {"path": modele}}})
    ecrire_json(os.path.join(d, "version.json"), {"$schema": f"{SCH}versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    ecrire_json(os.path.join(racine, "StaticResources", "RegisteredResources", th), THEME)
    ecrire_json(os.path.join(d, "report.json"), {
        "$schema": f"{SCH}report/{V_REPORT}/schema.json",
        "themeCollection": {"customTheme": {"name": th, "type": "RegisteredResources",
                                            "reportVersionAtImport": {"visual": V_VC, "page": V_PAGE, "report": V_REPORT}}},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources",
                              "items": [{"name": th, "path": th, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True, "useEnhancedTooltips": True}})
    ecrire_json(os.path.join(d, "pages", "pages.json"), {
        "$schema": f"{SCH}pagesMetadata/1.0.0/schema.json", "pageOrder": [p.nom for p in pages], "activePageName": pages[0].nom})
    for p in pages:
        ecrire_json(os.path.join(d, "pages", p.nom, "page.json"), {
            "$schema": f"{SCH}page/{V_PAGE}/schema.json", "name": p.nom, "displayName": p.titre, "displayOption": "FitToPage",
            "height": H, "width": W, "objects": {"background": [P(color=C(p.fond), transparency=0)]}})
        for v in p.v:
            ecrire_json(os.path.join(d, "pages", p.nom, "visuals", v["name"], "visual.json"), v)
    # attribut utilisé par construire_pbip.py pour compter les visuels
    for p in pages:
        p.visuals = p.v
    return pages
