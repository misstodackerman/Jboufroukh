import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "mabase_finance.db"
EXCEL_CANDIDATES = [
    ROOT / "compta_theorique.xlsx",
    ROOT / "data" / "relever bancaire" / "compta_theorique.xlsx",
]

if not DB_PATH.exists():
    raise FileNotFoundError(f"Base de données introuvable : {DB_PATH}")

excel_path = next((path for path in EXCEL_CANDIDATES if path.exists()), None)
if excel_path is None:
    raise FileNotFoundError(
        "Fichier théorique introuvable. Placez 'compta_theorique.xlsx' dans le répertoire du projet "
        "ou dans 'data/relever bancaire/'."
    )

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [row[0] for row in cur.fetchall()]
if "operations" in tables:
    banque_table = "operations"
elif "comptabilite" in tables:
    banque_table = "comptabilite"
else:
    raise RuntimeError(f"Aucune table de banque trouvée dans {DB_PATH}. Tables existantes : {tables}")

print(f"Chargement de la table banque : {banque_table}")
banque = pd.read_sql_query(f"SELECT * FROM {banque_table}", conn)
theorique = pd.read_excel(excel_path)

rapprochement = pd.merge(theorique, banque, on=["montant"], how="left", indicator=True)

ecarts = rapprochement[rapprochement["_merge"] == "left_only"]

print("--- ANALYSE DES ÉCARTS (RECO) ---")
if ecarts.empty:
    print("✅ Tout est parfaitement rapproché !")
else:
    print(f"⚠️ Attention, {len(ecarts)} opérations théoriques ne sont pas passées en banque :")
    cols = [col for col in ["libelle_x", "montant", "date_x"] if col in ecarts.columns]
    print(ecarts[cols].head(20).to_string(index=False))

conn.close()
