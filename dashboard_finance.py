import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# 1. Connexion et récupération des données
conn = sqlite3.connect("mabase_finance.db")
query = """
SELECT
    SUBSTR(date, 4, 2) as Mois,
    SUM(CASE WHEN type = 'CREDIT' THEN montant ELSE 0 END) as Recettes,
    SUM(CASE WHEN type = 'DEBIT' THEN ABS(montant) ELSE 0 END) as Depenses
FROM comptabilite
GROUP BY Mois
"""
df = pd.read_sql_query(query, conn)
df['Solde'] = df['Recettes'] - df['Depenses']

# 2. Configuration du style visuel (Finance Pro)
plt.style.use('seaborn-v0_8-whitegrid')
fig, ax1 = plt.subplots(figsize=(12, 6))

# 3. Création du graphique en barres (Recettes vs Dépenses)
df.plot(x='Mois', y=['Recettes', 'Depenses'], kind='bar', ax=ax1, color=['#2ecc71', '#e74c3c'], alpha=0.8)

# 4. Ajout de la ligne de Solde (Cash-Flow)
ax2 = ax1.twinx()
ax2.plot(df.index, df['Solde'], color='#3498db', marker='o', linewidth=2, label='Solde Mensuel')

# 5. Personnalisation du Dashboard
ax1.set_title("Dashboard de Trésorerie Automatisé - Junior-Entreprise", fontsize=16, pad=20)
ax1.set_ylabel("Montant (€)")
ax2.set_ylabel("Solde Net (€)")
ax1.legend(loc='upper left')
ax2.legend(loc='upper right')

# 6. Sauvegarde pour le Portfolio
plt.tight_layout()
plt.savefig("Dashboard_Finance_JE.png", dpi=300)
print("🚀 Dashboard généré : Dashboard_Finance_JE.png")

conn.close()