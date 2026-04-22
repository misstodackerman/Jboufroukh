import sqlite3
import pandas as pd

conn = sqlite3.connect("mabase_finance.db")

# Récupérer les dépenses (Nov-Déc 2025 + 2026)
query = """
SELECT 
    date AS Date,
    libelle AS "Où (Bénéficiaire)",
    ROUND(ABS(montant), 2) AS "Montant (€)",
    source AS "Source/Relevé"
FROM comptabilite
WHERE montant < 0
  AND (
    (SUBSTR(date, 4, 2) IN ('11', '12'))
    OR source LIKE '%2026%'
  )
ORDER BY date DESC
"""

df = pd.read_sql_query(query, conn)

# Ajouter une colonne "Catégorie" basée sur le libellé
def categoriser(libelle):
    libelle_upper = libelle.upper()
    
    if 'ALSACIENNE' in libelle_upper or 'PRLV SEPA' in libelle_upper:
        return 'Fournisseur/Boisson'
    elif 'CB****' in libelle_upper or 'CARTE' in libelle_upper:
        return 'Paiement Carte'
    elif 'VIR' in libelle_upper:
        return 'Virement'
    elif 'IONOS' in libelle_upper or 'DOMAIN' in libelle_upper:
        return 'Informatique'
    elif 'COTIS' in libelle_upper or 'RYTHMEO' in libelle_upper:
        return 'Cotisations'
    elif 'REMBOURSEMENT' in libelle_upper:
        return 'Remboursement'
    elif 'FRAIS' in libelle_upper:
        return 'Frais'
    else:
        return 'Autre'

df['Catégorie'] = df['Où (Bénéficiaire)'].apply(categoriser)

# Réorganiser les colonnes
df = df[['Date', 'Où (Bénéficiaire)', 'Montant (€)', 'Catégorie', 'Source/Relevé']]

# Exporter vers Excel
excel_path = "Synthese_Depenses_2025_2026.xlsx"
with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
    df.to_excel(writer, sheet_name='Détail Dépenses', index=False)
    
    # Feuille 2 : résumé par catégorie
    summary_cat = df.groupby('Catégorie')['Montant (€)'].agg(['sum', 'count']).round(2)
    summary_cat.columns = ['Total (€)', 'Nombre']
    summary_cat = summary_cat.sort_values('Total (€)', ascending=False)
    summary_cat.to_excel(writer, sheet_name='Résumé par Catégorie')
    
    # Feuille 3 : résumé par mois
    df['Mois'] = df['Date'].str.slice(3, 5)
    summary_mois = df.groupby('Mois')['Montant (€)'].agg(['sum', 'count']).round(2)
    summary_mois.columns = ['Total (€)', 'Nombre']
    summary_mois.to_excel(writer, sheet_name='Résumé par Mois')

print(f"✅ Excel créé : {excel_path}")
print(f"\n📊 Résumé rapide:")
print(f"   Total dépenses : {df['Montant (€)'].sum():,.2f} €")
print(f"   Nombre de transactions : {len(df)}")
print(f"\n📁 Fichier sauvegardé dans : /Users/shisho/trésorerie-eec/{excel_path}")

conn.close()
