import re
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import datetime
import os

st.set_page_config(
    page_title="Trésorerie EEC",
    page_icon="💶",
    layout="wide"
)

# ─── CONFIG ───────────────────────────────────────────────
DB_PATH = "mabase_finance.db"

@st.cache_data(ttl=0)
def load_data(db_path):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql("SELECT * FROM comptabilite", conn)
    conn.close()

    def parse_date(d, source):
        if d is None:
            return None

        source_str = str(source).upper()
        raw = str(d).strip().replace("\r", "\n").replace("\t", " ")

        # Extraire la première date valide d'une chaîne multi-lignes
        candidates = re.split(r"[\n\s]+", raw)
        for candidate in candidates:
            candidate = candidate.strip()
            if not candidate:
                continue
            for fmt in ["%d.%m.%y", "%d.%m.%Y", "%d/%m/%y", "%d/%m/%Y"]:
                try:
                    return datetime.strptime(candidate, fmt)
                except ValueError:
                    continue

        # Format sans année, on déduit l'année depuis le nom de fichier
        annee = "2025"
        if "2026" in source_str:
            annee = "2026"
        elif "2025" in source_str:
            annee = "2025"

        try:
            jour, mois_str = raw.split("/")
            return datetime(int(annee), int(mois_str), int(jour))
        except ValueError:
            return None

    df["date_parsed"] = df.apply(lambda r: parse_date(r["date"], r["source"]), axis=1)
    df = df.dropna(subset=["date_parsed"])
    df["mois"] = df["date_parsed"].dt.to_period("M").astype(str)
    df["montant"] = pd.to_numeric(df["montant"], errors="coerce").abs()
    return df

with st.sidebar:
    st.title("⚙️ Paramètres")

    if st.button("🔄 Actualiser les données", width='stretch'):
        st.cache_data.clear()
        st.rerun()

    seuil_alerte = st.number_input(
        "Seuil d'alerte solde (€)",
        min_value=0, value=500, step=100
    )

    st.divider()
    st.caption("Europe Étude Conseil — Tableau de bord trésorerie")

if not os.path.exists(DB_PATH):
    st.error(f"Base de données introuvable : `{DB_PATH}`\nVérifie que tu lances le dashboard depuis le bon dossier.")
    st.stop()


df = load_data(DB_PATH)

credits = df[df["type"] == "CREDIT"]
debits = df[df["type"] == "DEBIT"]

total_credits = credits["montant"].sum()
total_debits = debits["montant"].sum()
solde = total_credits - total_debits

mois_dispos = sorted(df["mois"].unique(), reverse=True)
mois_choisi = st.selectbox("Filtrer par mois", ["Tous"] + mois_dispos, index=0)

if mois_choisi != "Tous":
    df_filtre = df[df["mois"] == mois_choisi]
else:
    df_filtre = df

cr_f = df_filtre[df_filtre["type"] == "CREDIT"]
db_f = df_filtre[df_filtre["type"] == "DEBIT"]

st.title("💶 Trésorerie — Europe Étude Conseil")
st.caption(f"Données issues de {df['source'].nunique()} relevés bancaires · {len(df)} opérations")

if solde < seuil_alerte:
    st.error(f"⚠️ Solde global ({solde:,.2f} €) en dessous du seuil d'alerte ({seuil_alerte} €)")
elif solde < seuil_alerte * 2:
    st.warning(f"📉 Solde global ({solde:,.2f} €) proche du seuil d'alerte")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Solde global", f"{solde:,.0f} €",
              delta=f"{solde:+,.0f} €",
              delta_color="normal")
with col2:
    st.metric(
        f"Recettes {'(période)' if mois_choisi != 'Tous' else '(total)'}",
        f"{cr_f['montant'].sum():,.0f} €"
    )
with col3:
    st.metric(
        f"Dépenses {'(période)' if mois_choisi != 'Tous' else '(total)'}",
        f"{db_f['montant'].sum():,.0f} €"
    )
with col4:
    st.metric("Opérations", len(df_filtre))

st.divider()

col_g1, col_g2 = st.columns(2)

with col_g1:
    st.subheader("Recettes vs Dépenses par mois")
    par_mois = df.groupby(["mois", "type"])["montant"].sum().reset_index()
    fig1 = px.bar(
        par_mois, x="mois", y="montant", color="type",
        barmode="group",
        color_discrete_map={"CREDIT": "#1D9E75", "DEBIT": "#D85A30"},
        labels={"montant": "Montant (€)", "mois": "Mois", "type": ""}
    )
    fig1.update_layout(margin=dict(t=10, b=10), height=320)
    st.plotly_chart(fig1, width='stretch')

with col_g2:
    st.subheader("Évolution du solde cumulé")
    df_sorted = df.sort_values("date_parsed").copy()
    df_sorted["signe"] = df_sorted["type"].map({"CREDIT": 1, "DEBIT": -1})
    df_sorted["flux"] = df_sorted["montant"] * df_sorted["signe"]
    df_sorted["solde_cumul"] = df_sorted["flux"].cumsum()

    fig2 = px.area(
        df_sorted, x="date_parsed", y="solde_cumul",
        labels={"date_parsed": "Date", "solde_cumul": "Solde (€)"},
        color_discrete_sequence=["#378ADD"]
    )
    fig2.update_layout(margin=dict(t=10, b=10), height=320)
    st.plotly_chart(fig2, width='stretch')

st.subheader("Top dépenses de la période")
top_dep = (
    db_f.groupby("libelle")["montant"]
    .sum()
    .sort_values(ascending=False)
    .head(10)
    .reset_index()
)
top_dep.columns = ["Libellé", "Montant (€)"]
top_dep["Montant (€)"] = top_dep["Montant (€)"].round(2)
st.dataframe(top_dep, width='stretch', hide_index=True)

st.subheader("Détail des opérations")
df_affiche = df_filtre[["date_parsed", "libelle", "montant", "type", "source"]].copy()
df_affiche = df_affiche.sort_values("date_parsed", ascending=False)
df_affiche.columns = ["Date", "Libellé", "Montant (€)", "Type", "Source"]
df_affiche["Montant (€)"] = df_affiche["Montant (€)"].round(2)
df_affiche["Date"] = df_affiche["Date"].dt.strftime("%d/%m/%Y")

st.dataframe(
    df_affiche,
    width='stretch',
    hide_index=True,
    column_config={
        "Type": st.column_config.TextColumn(width="small"),
        "Montant (€)": st.column_config.NumberColumn(format="%.2f €"),
    }
)

csv = df_affiche.to_csv(index=False).encode("utf-8")
st.download_button(
    "⬇️ Exporter en CSV",
    data=csv,
    file_name=f"tresorerie_eec_{mois_choisi}.csv",
    mime="text/csv"
)
