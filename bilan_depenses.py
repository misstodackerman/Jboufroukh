import sqlite3
import pandas as pd

def bilan_depenses_par_mois():
    """Analyse mensuelle des dépenses"""
    conn = sqlite3.connect("mabase_finance.db")
    
    query_mensuel = """
    SELECT 
        SUBSTR(date, 4, 2) as Mois,
        ROUND(SUM(ABS(montant)), 2) AS Total_Depenses,
        COUNT(*) AS Nombre_Transactions
    FROM comptabilite
    WHERE montant < 0
    GROUP BY Mois
    ORDER BY Mois
    """
    
    df_mensuel = pd.read_sql_query(query_mensuel, conn)
    
    print("\n" + "="*60)
    print("📊 ANALYSE MENSUELLE DES DÉPENSES")
    print("="*60)
    print(df_mensuel.to_string(index=False))
    print("-" * 60)
    print(f"TOTAL GLOBAL : {df_mensuel['Total_Depenses'].sum():,.2f} €".replace(',', ' '))
    
    conn.close()

def bilan_depenses_par_beneficiaire():
    """Analyse des dépenses par bénéficiaire"""
    conn = sqlite3.connect("mabase_finance.db")
    
    query = """
    SELECT 
        libelle AS Beneficiaire, 
        ROUND(SUM(ABS(montant)), 2) AS Total_Paye,
        COUNT(*) AS Nombre_Transactions
    FROM comptabilite
    WHERE montant < 0
    GROUP BY Beneficiaire
    ORDER BY Total_Paye DESC
    """
    
    df_bilan = pd.read_sql_query(query, conn)
    
    print("\n" + "="*60)
    print("📊 BILAN DES DÉPENSES PAR BÉNÉFICIAIRE")
    print("="*60)
    
    if df_bilan.empty:
        print("Aucune dépense trouvée.")
    else:
        print(df_bilan.to_string(index=False))
        
        total_global = df_bilan['Total_Paye'].sum()
        print("-" * 60)
        print(f"TOTAL SORTIES : {total_global:,.2f} €".replace(',', ' '))
    
    conn.close()

# Appel des deux analyses
if __name__ == "__main__":
    bilan_depenses_par_mois()
    bilan_depenses_par_beneficiaire()
