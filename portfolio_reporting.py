import sqlite3
import pandas as pd

# 1. Récupérer les données de ta base SQL
conn = sqlite3.connect("mabase_finance.db")

# 2. Créer un résumé financier par mois
query = """
SELECT
    SUBSTR(date, 4, 2) as Mois,
    SUM(CASE WHEN type = 'CREDIT' THEN montant ELSE 0 END) as Recettes,
    SUM(CASE WHEN type = 'DEBIT' THEN montant ELSE 0 END) as Depenses
FROM comptabilite
GROUP BY Mois
"""
df_synthese = pd.read_sql_query(query, conn)

# 3. Calculer le solde mensuel
df_synthese['Solde_Mensuel'] = df_synthese['Recettes'] - df_synthese['Depenses'].abs()

# 4. EXPORT POUR PORTFOLIO
# On crée un fichier Excel de présentation avec plusieurs onglets
with pd.ExcelWriter("Portfolio_Finance_Reporting.xlsx") as writer:
    df_synthese.to_excel(writer, sheet_name='Synthese_Mensuelle', index=False)
    # On remet aussi les écarts de rapprochement pour prouver l'audit
    # (Assure-toi que 'ecarts' existe encore dans ton environnement)
    # ecarts.to_excel(writer, sheet_name='Audit_Ecarts', index=False)

print("🚀 Ton rapport de Portfolio est prêt : Portfolio_Finance_Reporting.xlsx")
conn.close()