"""Charge la base Kaggle dans SQL Server, exécute sql/*.sql et exporte les vues bi.* pour Power BI.

Prérequis : télécharger et décompresser
https://www.kaggle.com/datasets/marusagar/bank-transaction-fraud-detection dans donnees/kaggle/
Usage : python scripts/executer_sql.py [serveur]     (défaut : .\\SQLEXPRESS, authentification Windows)
Outils requis : pandas, sqlcmd et bcp.
"""
import glob
import hashlib
import os
import subprocess
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SERVEUR = sys.argv[1] if len(sys.argv) > 1 else r".\SQLEXPRESS"
D = os.path.join(RACINE, "donnees")

# état : latitude, longitude (positions approximatives du centre de l'État, ajoutées pour la carte)
ETATS = {
    "Andaman and Nicobar Islands": (11.7, 92.7), "Andhra Pradesh": (15.9, 79.7), "Arunachal Pradesh": (28.2, 94.7), "Assam": (26.2, 92.9),
    "Bihar": (25.1, 85.3), "Chandigarh": (30.7, 76.8), "Chhattisgarh": (21.3, 81.9), "Dadra and Nagar Haveli and Daman and Diu": (20.4, 72.8),
    "Delhi": (28.7, 77.1), "Goa": (15.3, 74.1), "Gujarat": (22.3, 71.2), "Haryana": (29.1, 76.1), "Himachal Pradesh": (31.1, 77.2),
    "Jharkhand": (23.6, 85.3), "Karnataka": (15.3, 75.7), "Kerala": (10.9, 76.3), "Lakshadweep": (10.6, 72.6), "Madhya Pradesh": (23.0, 78.7),
    "Maharashtra": (19.8, 75.7), "Manipur": (24.7, 93.9), "Meghalaya": (25.5, 91.4), "Mizoram": (23.2, 92.9), "Nagaland": (26.2, 94.6),
    "Odisha": (20.9, 85.1), "Puducherry": (11.9, 79.8), "Punjab": (31.1, 75.3), "Rajasthan": (27.0, 74.2), "Sikkim": (27.5, 88.5),
    "Tamil Nadu": (11.1, 78.7), "Telangana": (18.1, 79.0), "Tripura": (23.9, 92.0), "Uttar Pradesh": (26.8, 80.9), "Uttarakhand": (30.1, 79.0),
    "West Bengal": (22.99, 87.9), "Jammu and Kashmir": (33.8, 76.6), "Ladakh": (34.2, 77.6)}


def lancer(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"ÉCHEC : {' '.join(cmd)}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r.stdout


def sql(fichier):
    print("->", os.path.basename(fichier))
    s = lancer(["sqlcmd", "-S", SERVEUR, "-E", "-b", "-I", "-W", "-f", "i:65001,o:65001", "-i", fichier])
    print("\n".join(x for x in s.splitlines() if x.strip() and "contexte" not in x and "context" not in x))


def scalaire(q):
    return lancer(["sqlcmd", "-S", SERVEUR, "-E", "-h", "-1", "-W", "-Q", "SET NOCOUNT ON; " + q]).strip()


d = pd.read_csv(os.path.join(D, "kaggle", "Bank_Transaction_Fraud_Detection.csv"))
d["empreinte"] = [hashlib.sha256(f"{a}|{b}".encode()).hexdigest() for a, b in zip(d["Customer_Contact"], d["Customer_Email"])]
d["Transaction_Date"] = pd.to_datetime(d["Transaction_Date"], format="%d-%m-%Y").dt.strftime("%Y-%m-%d")
garder = ["Customer_ID", "Gender", "Age", "State", "City", "Account_Type", "Transaction_ID", "Transaction_Date", "Transaction_Time",
          "Transaction_Amount", "Transaction_Type", "Merchant_Category", "Account_Balance", "Device_Type", "Transaction_Description",
          "Is_Fraud", "empreinte"]
temp = os.path.join(D, "chargement.tsv")
d[garder].to_csv(temp, sep="\t", index=False, header=False, lineterminator="\r\n", encoding="utf-8")

scripts = sorted(glob.glob(os.path.join(RACINE, "sql", "0*.sql")))
sql(scripts[0])
lancer(["bcp", "FraudeAML.brut.kaggle", "in", temp, "-S", SERVEUR, "-T", "-c", "-C", "65001", "-r", "\\n", "-b", "50000",
        "-h", "TABLOCK,CHECK_CONSTRAINTS"])
os.remove(temp)
n = int(scalaire("SELECT COUNT(*) FROM FraudeAML.brut.kaggle"))
if n != len(d):
    sys.exit(f"ÉCHEC : {n} lignes chargées sur {len(d)}")
print(f"  chargé : {n} lignes")
for f in scripts[1:]:
    sql(f)

for v in ("Regles", "Transactions", "Declenchements"):
    cible = os.path.join(D, v.lower() + ".csv")
    cols = scalaire("SELECT STRING_AGG(name, ';') WITHIN GROUP (ORDER BY column_id) FROM FraudeAML.sys.columns "
                    f"WHERE object_id = OBJECT_ID('FraudeAML.bi.{v}')")
    lancer(["bcp", f"SELECT * FROM FraudeAML.bi.{v} ORDER BY 1, 2", "queryout", cible + ".tmp", "-S", SERVEUR, "-T", "-c", "-C", "65001", "-t", ";"])
    with open(cible + ".tmp", encoding="utf-8", newline="") as a, open(cible, "w", encoding="utf-8", newline="") as b:
        b.write(cols + "\r\n")
        b.writelines(a)
    os.remove(cible + ".tmp")
    print("  exporté", v)
absents = set(d["State"]) - set(ETATS)
if absents:
    sys.exit(f"ÉCHEC : États sans coordonnées : {absents}")
pd.DataFrame([(e, *ETATS[e]) for e in sorted(d["State"].unique())], columns=["etat", "latitude", "longitude"]).to_csv(
    os.path.join(D, "etats.csv"), sep=";", index=False, encoding="utf-8")
