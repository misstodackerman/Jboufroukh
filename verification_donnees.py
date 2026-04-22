import sqlite3
import pandas as pd

conn = sqlite3.connect("mabase_finance.db")

# On regarde les 10 premières lignes pour voir si les montants sont bien des chiffres
print("--- VÉRIFICATION DES DONNÉES BRUTES ---")
query_check = "SELECT date, libelle, montant, type FROM comptabilite LIMIT 10"
print(pd.read_sql_query(query_check, conn))

# On vérifie le type de donnée stocké dans la colonne montant
print("\n--- TYPE DE DONNÉE ---")
query_type = "SELECT typeof(montant) FROM comptabilite LIMIT 1"
print(pd.read_sql_query(query_type, conn))

conn.close()