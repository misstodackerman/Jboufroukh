import sqlite3
import pandas as pd
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "mabase_finance.db"

# ─── CHARGEMENT ───────────────────────────────────────────
conn = sqlite3.connect(DB_PATH)
df = pd.read_sql("SELECT * FROM comptabilite", conn)
conn.close()

# ─── NETTOYAGE DATES ──────────────────────────────────────
def parse_date(row):
    d = str(row["date"]).strip()
    source = str(row["source"])
    try:
        return pd.to_datetime(d, format="%d.%m.%y")
    except:
        pass
    try:
        annee = "2026" if "2026" in source else "2025"
        jour, mois = d.split("/")
        return pd.to_datetime(f"{annee}-{mois}-{jour}")
    except:
        return None


df["date_parsed"] = df.apply(parse_date, axis=1)
df = df.dropna(subset=["date_parsed"])
df["montant"] = pd.to_numeric(df["montant"], errors="coerce").abs()
df["mois"] = df["date_parsed"].dt.to_period("M")

# ─── AGRÉGATION PAR MOIS ──────────────────────────────────
credits = df[df["type"] == "CREDIT"].groupby("mois")["montant"].sum()
debits = df[df["type"] == "DEBIT"].groupby("mois")["montant"].sum()

par_mois = pd.DataFrame({
    "recettes": credits,
    "depenses": debits
}).fillna(0)

par_mois["solde_net"] = par_mois["recettes"] - par_mois["depenses"]
par_mois["solde_cumul"] = par_mois["solde_net"].cumsum()

# ─── PRÉVISIONNEL 3 MOIS ──────────────────────────────────
# Moyenne mobile sur les 3 derniers mois connus
derniers = par_mois.tail(3)
moy_recettes = derniers["recettes"].mean()
moy_depenses = derniers["depenses"].mean()

dernier_mois = par_mois.index[-1]
prevision = []
solde_courant = par_mois["solde_cumul"].iloc[-1]

for i in range(1, 4):
    mois_prev = dernier_mois + i
    solde_courant += (moy_recettes - moy_depenses)
    prevision.append({
        "mois": str(mois_prev),
        "recettes_prev": round(moy_recettes, 2),
        "depenses_prev": round(moy_depenses, 2),
        "solde_net_prev": round(moy_recettes - moy_depenses, 2),
        "solde_cumul_prev": round(solde_courant, 2)
    })


df_prev = pd.DataFrame(prevision)

# ─── AFFICHAGE ────────────────────────────────────────────
print("\n=== HISTORIQUE PAR MOIS ===")
print(par_mois.to_string())

print("\n=== PRÉVISIONNEL 3 MOIS (moyenne mobile) ===")
print(df_prev.to_string(index=False))

print(f"\n=== SOLDE ACTUEL : {par_mois['solde_cumul'].iloc[-1]:,.2f} € ===")
print(f"=== SOLDE PRÉVU DANS 3 MOIS : {df_prev['solde_cumul_prev'].iloc[-1]:,.2f} € ===")

# ─── EXPORT EXCEL ─────────────────────────────────────────
output_path = ROOT / "output" / "previsionnel_cashflow.xlsx"
output_path.parent.mkdir(exist_ok=True)

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    par_mois.reset_index().to_excel(writer, sheet_name="Historique", index=False)
    df_prev.to_excel(writer, sheet_name="Prévisionnel 3 mois", index=False)

print(f"\n✅ Export Excel : {output_path}")
