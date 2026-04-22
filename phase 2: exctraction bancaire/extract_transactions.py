import pdfplumber
import pandas as pd
import re
import os

# -----------------------------------------------
# CHEMIN DU SCRIPT
# -----------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "data", "relever bancaire")

DOSSIERS = [
    os.path.join(BASE_DIR, "relever JE 2025"),
    os.path.join(BASE_DIR, "relever JE 2026"),
]
FICHIER_SORTIE = os.path.join(os.path.dirname(SCRIPT_DIR), "output", "transactions_eec.xlsx")

# -----------------------------------------------
# FONCTION : nettoyer un montant texte en nombre
# Ex: "- 1 249,76 €" → -1249.76
# Ex: "790,34 €"     → 790.34
# -----------------------------------------------
def nettoyer_montant(texte):
    if not texte:
        return None
    texte = texte.replace(" ", "").replace("€", "").replace("\xa0", "")
    texte = texte.replace(",", ".")
    negatif = texte.startswith("-")
    texte = texte.replace("-", "").strip()
    try:
        valeur = float(texte)
        return -valeur if negatif else valeur
    except ValueError:
        return None

# -----------------------------------------------
# FONCTION : extraire les transactions d'un PDF
# -----------------------------------------------

def split_multiline_cell(cell):
    return [ligne.strip() for ligne in str(cell).splitlines() if ligne.strip()]


def split_libelle_par_transactions(libelle_cell, count):
    lignes = [ligne.strip() for ligne in str(libelle_cell).splitlines() if ligne.strip()]
    if not lignes:
        return [""] * count

    groupes = []
    current = []
    for ligne in lignes:
        if re.match(r'^(VIR|VIRSCT|VIRSEP|PRLV|CB\*\*\*\*|FRAIS|TOTAL|SOLDE|DATE|\(\*\))', ligne, re.IGNORECASE):
            if current:
                groupes.append(" ".join(current))
                current = []
        current.append(ligne)
    if current:
        groupes.append(" ".join(current))

    if len(groupes) == count:
        return groupes
    if len(groupes) > count:
        return groupes[:count]
    if len(groupes) == 0:
        return [" ".join(lignes)] * count

    # Si on a moins de groupes que de transactions, on répartit les lignes de façon approximative.
    avg = max(1, len(lignes) // count)
    grouped = []
    for i in range(count):
        start = i * avg
        end = None if i == count - 1 else (i + 1) * avg
        grouped.append(" ".join(lignes[start:end]))
    return grouped


def parse_table_row(ligne):
    date_values = split_multiline_cell(ligne[0])
    debit_values = split_multiline_cell(ligne[3]) if len(ligne) > 3 else []
    credit_values = split_multiline_cell(ligne[4]) if len(ligne) > 4 else []
    n = max(len(date_values), len(debit_values), len(credit_values), 1)
    libelles = split_libelle_par_transactions(ligne[1], n)

    rows = []
    for i in range(n):
        date_brute = date_values[i] if i < len(date_values) else ""
        debit = nettoyer_montant(debit_values[i]) if i < len(debit_values) else None
        credit = nettoyer_montant(credit_values[i]) if i < len(credit_values) else None
        montant_final = None
        if credit is not None:
            montant_final = credit
        elif debit is not None:
            montant_final = -debit
        else:
            continue

        rows.append({
            "date": date_brute,
            "libelle": libelles[i] if i < len(libelles) else str(ligne[1]).replace("\n", " "),
            "montant": montant_final,
        })
    return rows


def extraire_transactions(chemin_pdf):
    transactions = []
    nom_fichier = os.path.basename(chemin_pdf)

    with pdfplumber.open(chemin_pdf) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            if tables:
                # Extraction par tables (BNP 2026)
                for table in tables:
                    for ligne in table:
                        if not ligne or len(ligne) < 2:
                            continue

                        if len(ligne) >= 5 and "\n" in str(ligne[0]):
                            for row in parse_table_row(ligne):
                                if not re.match(r"\d{2}[/.]\d{2}", row["date"]):
                                    continue
                                transactions.append({
                                    "source": nom_fichier,
                                    "date": row["date"],
                                    "libelle": row["libelle"],
                                    "montant": row["montant"],
                                    "type": "DEBIT" if row["montant"] < 0 else "CREDIT",
                                })
                            continue

                        # On nettoie la première case pour la date
                        date_brute = str(ligne[0]).strip()
                        
                        # FILTRE : On accepte 04/11 (2025) OU 05.01.26 (2026)
                        if not re.match(r"\d{2}[/.]\d{2}", date_brute):
                            continue

                        libelle = str(ligne[1]).replace("\n", " ").strip()
                        
                        # LOGIQUE BNP : débit en index 3, crédit en index 4
                        if len(ligne) >= 5: 
                            debit = nettoyer_montant(ligne[3])
                            credit = nettoyer_montant(ligne[4])
                            montant_final = credit if credit is not None else -debit if debit is not None else 0
                        else:
                            montant_final = nettoyer_montant(ligne[-1])

                        transactions.append({
                            "source": nom_fichier,
                            "date": date_brute,
                            "libelle": libelle,
                            "montant": montant_final,
                            "type": "DEBIT" if montant_final < 0 else "CREDIT"
                        })
            else:
                # Extraction par texte (Banque Pop 2025)
                texte = page.extract_text() or ""
                for ligne in texte.splitlines():
                    ligne = ligne.strip()
                    if not ligne:
                        continue

                    if "TOTAL DES MOUVEMENTS" in ligne.upper() or "SOLDE" in ligne.upper():
                        continue

                    ligne_regex = re.compile(r"^\s*(?P<date>\d{2}[/.]\d{2})\s+(?P<libelle>.+?)\s+(?P<montant>-?\s*[0-9][0-9 \.,]*€)\s*$")
                    match = ligne_regex.match(ligne)
                    if not match:
                        continue

                    date = match.group("date")
                    libelle = match.group("libelle")
                    libelle = re.sub(r"\b\d{2}[/.]\d{2}\b", "", libelle).strip()
                    if not libelle or libelle.upper().startswith("DATE"):
                        continue

                    montant_propre = nettoyer_montant(match.group("montant"))
                    if montant_propre is None:
                        continue

                    transactions.append({
                        "source": nom_fichier,
                        "date": date,
                        "libelle": libelle,
                        "montant": montant_propre,
                        "type": "DEBIT" if montant_propre < 0 else "CREDIT",
                    })

    return transactions

# -----------------------------------------------
# PROGRAMME PRINCIPAL
# -----------------------------------------------

def main():
    toutes_transactions = []

    for dossier in DOSSIERS:
        if not os.path.exists(dossier):
            print(f"⚠️  Dossier introuvable : {dossier}")
            continue

        for fichier in sorted(os.listdir(dossier)):
            if fichier.lower().endswith(".pdf"):
                chemin = os.path.join(dossier, fichier)
                print(f"📄 Lecture : {fichier}")
                try:
                    transactions = extraire_transactions(chemin)
                    toutes_transactions.extend(transactions)
                    print(f"   ✅ {len(transactions)} transactions extraites")
                except Exception as e:
                    print(f"   ❌ Erreur : {e}")

    if toutes_transactions:
        os.makedirs(os.path.dirname(FICHIER_SORTIE), exist_ok=True)
        df = pd.DataFrame(toutes_transactions)
        df.to_excel(FICHIER_SORTIE, index=False)
        print(f"\n✅ Fichier Excel créé : {FICHIER_SORTIE}")
        print(f"   Total : {len(df)} transactions")
    else:
        print("\n⚠️  Aucune transaction extraite.")


if __name__ == "__main__":
    main()
