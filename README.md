# Détection de fraude et anomalies financières

**Power BI · SQL Server · Python.** Un dashboard à 3 niveaux (fraude, alertes AML, clients) construit sur 200 000 transactions bancaires, avec une question simple au bout : **mes règles d'alerte détectent-elles vraiment la fraude ?**

![Vue d'ensemble](captures/page1.png)

## Les données

Base publique Kaggle : [Bank Transaction Fraud Detection](https://www.kaggle.com/datasets/marusagar/bank-transaction-fraud-detection), par Sagar Maru.
200 000 transactions en Inde, janvier 2025, 24 colonnes, montants en roupies.

- **Ce ne sont pas des données bancaires réelles** : la répartition très régulière des valeurs et le nom de la banque indiquent une base fabriquée pour s'exercer.
- La licence n'est pas précisée par l'auteur : le fichier **n'est donc pas redistribué ici**, seul le lien est fourni.
- Les noms, téléphones et e-mails ne sont pas chargés. Seule une empreinte SHA-256 du couple téléphone + e-mail sert à la règle S6.
- Les alertes, niveaux de risque et scores ne viennent pas de Kaggle : ils sont **calculés par les règles SQL de ce projet**.

## Les 3 pages

| Alerts & AML Monitoring | Customer & Transaction Intelligence |
|---|---|
| ![Alertes](captures/page2.png) | ![Clients](captures/page3.png) |

1. **Overview & Risk Monitoring** : volumes, taux de fraude (5,04 %), fraudes par genre, compte, canal et État.
2. **Alerts & AML Monitoring** : 5 956 alertes, leur niveau de risque et l'efficacité mesurée de chaque règle.
3. **Customer & Transaction Intelligence** : clients signalés, tranches d'âge, heures, États, scores les plus élevés.

Les filtres (État, type de compte, type d'opération) restent actifs d'une page à l'autre.

## Les règles de détection

| Règle | Définition | Alertes | Dont fraudes |
|---|---|---:|---:|
| S1 Montant sans rapport avec le solde | montant ≥ 15 × solde | 416 | 4,33 % |
| S2 Compte vidé | montant entre 99 % et 100 % du solde | 1 072 | 4,94 % |
| S3 Juste sous le seuil | retrait ou crédit de 49 000 à 49 999 ₹ (seuil retenu : 50 000 ₹) | 791 | 5,06 % |
| S4 Achat de crypto-actifs | libellé bitcoin ou crypto, montant ≥ 50 000 ₹ | 1 181 | 5,33 % |
| S5 Gros montant de nuit | ≥ 95 000 ₹ entre minuit et 5 h | 1 599 | 5,19 % |
| S6 Coordonnées partagées | même téléphone et même e-mail pour plusieurs clients | 987 | 5,47 % |

Les règles ne lisent jamais la colonne « fraude ». Elle ne sert qu'à les évaluer ensuite. Une transaction peut déclencher plusieurs règles.
Les seuils et les points du score (0 à 100) sont des choix de ma part, à recalibrer sur de vraies données.

## Le résultat principal

**Les alertes contiennent 5,09 % de fraude, contre 5,04 % dans l'ensemble des transactions.** Un tirage au hasard du même nombre de transactions fait au moins aussi bien dans 45 % des cas : sur cette base, ces règles n'apportent donc rien de mesurable, et 94,9 % des alertes sont des faux positifs.

L'explication probable vient des données : aucune colonne testée (canal, État, heure, montant, solde, âge…) n'est liée de façon significative à la fraude. L'étiquette semble avoir été tirée au hasard. Le dashboard affiche ce constat au lieu de le masquer, car mesurer une règle avant de la déployer fait partie du travail.

## Limites

- Une seule transaction par client : pas d'historique, donc pas de scénario comportemental (rafale, rupture d'habitude).
- La base ne contient ni traitement des alertes ni déclaration de soupçon (SAR) : ces indicateurs ne sont pas présentés.
- Un seul mois ; le 31 janvier ne compte qu'une transaction et il est exclu des courbes.
- La carte place chaque État à une position approximative, sans fond de carte.

## Architecture

```
CSV Kaggle → Python (chargement) → SQL Server (nettoyage, règles, score, vues) → CSV → Power BI (modèle en étoile, DAX)
                                         └── contrôle indépendant avec pandas ──┘
```

| Dossier | Contenu |
|---|---|
| `sql/` | 6 scripts T-SQL : schéma, préparation, détection, score, vues, contrôles |
| `scripts/executer_sql.py` | charge la base, exécute le SQL, exporte les vues |
| `scripts/verifier.py` | refait détection et indicateurs avec pandas, à partir du fichier Kaggle brut |
| `scripts/verifier_dax.ps1` | compare les mesures DAX du rapport ouvert aux valeurs pandas |
| `scripts/construire_pbip.py` | génère le modèle (TMDL) et le rapport (PBIR) |
| `FraudeAML.pbip` | projet Power BI à ouvrir |

**Vérification :** 8 contrôles SQL sur 8 corrects, mêmes transactions signalées par SQL et pandas pour les 6 règles, et 227 valeurs DAX comparées à pandas sans écart.

## Reproduire

Prérequis : Windows, SQL Server Express (instance `.\SQLEXPRESS`), `sqlcmd` et `bcp`, Python 3.12, Power BI Desktop.

1. Télécharger la base sur Kaggle et placer `Bank_Transaction_Fraud_Detection.csv` dans `donnees/kaggle/`.
2. Lancer :
   ```
   pip install -r requirements.txt
   python scripts/executer_sql.py
   python scripts/verifier.py
   python scripts/construire_pbip.py
   ```
   La dernière commande inscrit le chemin de votre dossier `donnees` dans le modèle.
3. Ouvrir `FraudeAML.pbip` et cliquer sur **Actualiser**.

---
Frédéric Agbodjete · [Portfolio](https://frederic-agbodjete.github.io)
