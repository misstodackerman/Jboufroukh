import sqlite3
import pandas as pd

conn = sqlite3.connect("mabase_finance.db")

# 1. Dépenses PAR MOIS (2026 + Nov/Déc 2025)
print("\n" + "="*60)
print("📅 DÉPENSES PAR MOIS (Nov-Déc 2025 + 2026)")
print("="*60)

query_mois = """
SELECT 
    SUBSTR(date, 4, 2) as Mois,
    ROUND(SUM(ABS(montant)), 2) AS Montant
FROM comptabilite
WHERE montant < 0
  AND (
    (SUBSTR(date, 4, 2) IN ('11', '12') AND source LIKE '%2025%')
    OR source LIKE '%2026%'
  )
GROUP BY Mois
ORDER BY Mois
"""

df_mois = pd.read_sql_query(query_mois, conn)
print(df_mois.to_string(index=False))
print("-" * 60)
print(f"TOTAL : {df_mois['Montant'].sum():,.2f} €".replace(',', ' '))

# 2. Dépenses VERS QUI (bénéficiaires)
print("\n" + "="*60)
print("💰 DÉPENSES VERS QUI (TOP 20)")
print("="*60)

query_beneficiaires = """
SELECT 
    libelle AS Bénéficiaire,
    ROUND(SUM(ABS(montant)), 2) AS Total
FROM comptabilite
WHERE montant < 0
  AND (
    (SUBSTR(date, 4, 2) IN ('11', '12') AND source LIKE '%2025%')
    OR source LIKE '%2026%'
  )
GROUP BY libelle
ORDER BY Total DESC
LIMIT 20
"""

df_beneficiaires = pd.read_sql_query(query_beneficiaires, conn)
print(df_beneficiaires.to_string(index=False))

conn.close()
