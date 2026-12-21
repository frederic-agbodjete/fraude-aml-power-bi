"""Contrôle indépendant : refait détection, scores et indicateurs avec pandas à partir du fichier Kaggle brut,
compare transaction par transaction avec l'export SQL, puis écrit docs/kpi_reference.json (lu par verifier_dax.ps1)."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
D = os.path.join(R, "donnees")
k = pd.read_csv(os.path.join(D, "kaggle", "Bank_Transaction_Fraud_Detection.csv"))
t = pd.read_csv(os.path.join(D, "transactions.csv"), sep=";")
dc = pd.read_csv(os.path.join(D, "declenchements.csv"), sep=";")
rg = pd.read_csv(os.path.join(D, "regles.csv"), sep=";").set_index("id_regle")
ecarts = 0


def verifier(nom, ok, detail=""):
    global ecarts
    ecarts += not ok
    print(("OK    " if ok else "ÉCART ") + nom, detail)


# ---- les identifiants courts sont attribués par ordre date, heure, identifiant source : on refait cet ordre
k["jour"] = pd.to_datetime(k["Transaction_Date"], format="%d-%m-%Y").dt.strftime("%Y-%m-%d")
k = k.sort_values(["jour", "Transaction_Time", "Transaction_ID"]).reset_index(drop=True)
k["id"] = [f"TXN-{i:06d}" for i in range(1, len(k) + 1)]
t = t.sort_values("id_transaction").reset_index(drop=True)
A, B, H = k["Transaction_Amount"], k["Account_Balance"], k["Transaction_Time"].str[:2].astype(int)
verifier("lignes, montants, soldes, dates et étiquettes identiques au fichier Kaggle",
         len(t) == len(k) and (t["id_transaction"] == k["id"]).all() and np.allclose(t["montant"], A) and np.allclose(t["solde"], B)
         and (t["date_transaction"] == k["jour"]).all() and (t["est_fraude"] == k["Is_Fraud"]).all() and (t["etat"] == k["State"]).all())

# ---- détection refaite sur le fichier brut
lib = k["Transaction_Description"].str.lower()
contact = k["Customer_Contact"].astype(str) + "|" + k["Customer_Email"]
regles = {
    "S1": (A / B) >= 15, "S2": (A <= B) & (A >= 0.99 * B),
    "S3": k["Transaction_Type"].isin(["Withdrawal", "Credit"]) & A.between(49000, 49999.999),
    "S4": lib.str.contains("bitcoin|crypto") & (A >= 50000), "S5": (H <= 4) & (A >= 95000), "S6": contact.duplicated(keep=False)}
points = pd.Series(0.0, index=k.index)
for r, m in regles.items():
    points += m * rg.loc[r, "points"]
    sql = set(dc.loc[dc["id_regle"] == r, "id_transaction"])
    verifier(f"{r} : mêmes transactions", sql == set(k.loc[m, "id"]), f"{m.sum()} alertes, {k.loc[m, 'Is_Fraud'].mean():.2%} de fraude")
signalee = points > 0
score = np.where(signalee, np.floor(np.minimum(100, points + 30 * A / 100000 + 10 * (B < 10000)) + 0.5), 0)
verifier("scores identiques", (score == t["score"]).all(), f"max {score.max():.0f}")
niveau = np.where(~signalee, "Aucune alerte", np.where(score >= 70, "Élevé", np.where(score >= 50, "Moyen", "Faible")))
verifier("niveaux identiques", (niveau == t["niveau_risque"]).all())

# ---- indicateurs de référence, calculés sur le fichier brut
k["canal"] = k["Device_Type"].map({"Desktop": "Ordinateur", "ATM": "DAB", "POS": "TPE", "Mobile": "Mobile"})
k["compte"] = k["Account_Type"].map({"Savings": "Épargne", "Checking": "Courant", "Business": "Entreprise"})
k["op"] = k["Transaction_Type"].map({"Transfer": "Virement", "Bill Payment": "Paiement de facture", "Withdrawal": "Retrait", "Credit": "Crédit", "Debit": "Débit"})
k["genre"] = k["Gender"].map({"Male": "Homme", "Female": "Femme"})
k["age"] = pd.cut(k["Age"], [0, 24, 34, 44, 54, 64, 200], labels=["18-24 ans", "25-34 ans", "35-44 ans", "45-54 ans", "55-64 ans", "65-70 ans"]).astype(str)
k["sig"], k["niv"], k["heure"], k["un"] = signalee.astype(int), niveau, H, 1
F = k["Is_Fraud"]
n_al, n_vp = int(signalee.sum()), int(F[signalee].sum())
mesures = {
    "Transactions totales": len(k), "Fraudes": int(F.sum()), "Taux de fraude": F.mean(), "Montant total": A.sum(), "Montant fraudé": A[F == 1].sum(),
    "Montant moyen": A.mean(), "Solde moyen": B.mean(), "Alertes totales": n_al, "Montant signalé (M ₹)": A[signalee].sum() / 1e6,
    "Alertes risque élevé": int((niveau == "Élevé").sum()), "Alertes risque moyen": int((niveau == "Moyen").sum()),
    "Alertes risque faible": int((niveau == "Faible").sum()), "Taux de fraude des alertes": n_vp / n_al, "Taux de faux positifs": 1 - n_vp / n_al,
    "Part de fraude couverte": n_vp / F.sum(), "Taux d'alerte": n_al / len(k), "Clients": k["Customer_ID"].nunique(),
    "Clients signalés": n_al, "Clients à haut risque": int((niveau == "Élevé").sum()), "Âge moyen": k["Age"].mean()}


def groupe(colonne, mesure, cle, valeur, agg="sum", top=None):
    s = k.groupby(cle)[valeur].agg(agg)
    if top:
        s = s.nlargest(top)
    return {"colonne": colonne, "mesure": mesure, "valeurs": {str(a): float(b) for a, b in s.items()}}


groupes = [
    groupe("Transactions[genre]", "Fraudes", "genre", "Is_Fraud"), groupe("Transactions[type_compte]", "Fraudes", "compte", "Is_Fraud"),
    groupe("Transactions[canal]", "Fraudes", "canal", "Is_Fraud"), groupe("Transactions[canal]", "Taux de fraude", "canal", "Is_Fraud", "mean"),
    groupe("Transactions[canal]", "Montant total", "canal", "Transaction_Amount"), groupe("Etats[etat]", "Fraudes", "State", "Is_Fraud"),
    groupe("Etats[etat]", "Montant top 10 États", "State", "Transaction_Amount", top=10), groupe("Etats[etat]", "Alertes totales", "State", "sig"),
    groupe("Calendrier[Date]", "Alertes totales", "jour", "sig"), groupe("Calendrier[Date]", "Transactions totales", "jour", "un"),
    groupe("Transactions[type_transaction]", "Alertes totales", "op", "sig"), groupe("Transactions[type_compte]", "Alertes totales", "compte", "sig"),
    groupe("Transactions[heure]", "Alertes totales", "heure", "sig"), groupe("Transactions[tranche_age]", "Clients", "age", "un"),
    {"colonne": "Regles[scenario]", "mesure": "Déclenchements", "valeurs": {rg.loc[r, "scenario"]: int(m.sum()) for r, m in regles.items()}},
    {"colonne": "Regles[scenario]", "mesure": "% fraude de la règle", "valeurs": {rg.loc[r, "scenario"]: float(F[m].mean()) for r, m in regles.items()}}]

# ---- les règles font-elles mieux que le hasard ? tirages de n_al transactions au hasard
tirages = np.random.default_rng(1).hypergeometric(int(F.sum()), int(len(k) - F.sum()), n_al, 100_000)
p_valeur = float((tirages >= n_vp).mean())
print(f"\nFraude dans les alertes : {n_vp / n_al:.2%} contre {F.mean():.2%} au total. "
      f"Un tirage au hasard fait au moins aussi bien dans {p_valeur:.0%} des cas.")
os.makedirs(os.path.join(R, "docs"), exist_ok=True)
with open(os.path.join(R, "docs", "kpi_reference.json"), "w", encoding="utf-8") as f:
    json.dump({"mesures": {a: float(b) for a, b in mesures.items()}, "groupes": groupes, "p_valeur_hasard": p_valeur}, f, ensure_ascii=False, indent=1)
for a, b in mesures.items():
    print(f"  {a:28s} {b:,.4f}")
print(f"\n{ecarts} écart(s)")
sys.exit(1 if ecarts else 0)
