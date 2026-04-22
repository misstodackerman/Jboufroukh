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

def normalize_date(value):
    if pd.isna(value):
        return value
    text = str(value).strip()
    text = text.replace('.', '/').replace('-', '/')
    return text

banque["date"] = banque["date"].astype(str).apply(normalize_date)
theorique = pd.read_excel(excel_path, dtype={"date": str, "montant": float})
theorique["date"] = theorique["date"].astype(str).apply(normalize_date)

print(f"Lecture du fichier théorique : {excel_path}")

rapprochement = pd.merge(theorique, banque, on=["montant", "date"], how="left", indicator=True)

ecarts = rapprochement[rapprochement["_merge"] == "left_only"]

if not ecarts.empty:
    rapport_path = ROOT / "Rapport_Ecarts_Treso.xlsx"
    ecarts.to_excel(rapport_path, index=False)
    print(f"⚠️ {len(ecarts)} anomalies trouvées. Rapport généré : {rapport_path}")
else:
    print("✅ Réconciliation parfaite.")

conn.close()
