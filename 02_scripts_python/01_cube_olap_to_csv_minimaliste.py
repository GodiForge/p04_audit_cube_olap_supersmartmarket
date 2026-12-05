import sys
from pathlib import Path
import pandas as pd

if sys.platform.startswith('win'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

print("🚀 Démarrage du pipeline ETL SuperSmartMarket (Dossier C:\\temp\\p4_output_csv)...")

# Modification de l'emplacement de sortie vers C:\temp\p4_output_csv
OUTPUT_DIR = Path(r"C:\temp\p4_output_csv")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

fichiers = list(PROJECT_ROOT.rglob("*Extraction*cube*OLAP*.xlsx"))
if not fichiers:
    print("❌ Fichier Excel introuvable.")
    sys.exit(1)

path_excel = fichiers[0]
print(f"📥 Chargement du fichier : {path_excel.name}...")

# 1. Chargement brut
df_ventes = pd.read_excel(path_excel, sheet_name="Vente Détail")
df_produits = pd.read_excel(path_excel, sheet_name="Produits")
df_clients = pd.read_excel(path_excel, sheet_name="Clients")
df_calendrier = pd.read_excel(path_excel, sheet_name="Calendrier")
df_employes = pd.read_excel(path_excel, sheet_name="Employé")

# 2. Nettoyage des espaces invisibles dans les en-têtes
for df in [df_ventes, df_produits, df_clients, df_calendrier, df_employes]:
    df.columns = df.columns.str.strip()

# 3. Fonction pour les dates Excel
def parse_dates_excel(series):
    numeric_dates = pd.to_numeric(series, errors='coerce')
    mask_excel = numeric_dates.notna() & (numeric_dates > 20000) & (numeric_dates < 100000)
    result = pd.Series(index=series.index, dtype=object)
    result[mask_excel] = pd.to_datetime(numeric_dates[mask_excel], unit='D', origin='1899-12-30', errors='coerce').dt.strftime("%Y-%m-%d")
    result[~mask_excel] = pd.to_datetime(series[~mask_excel], errors='coerce').dt.strftime("%Y-%m-%d")
    return result

# =====================================================================
# 4. FILTRAGE ET RENOMMAGE (STRICTEMENT MINIMALISTE)
# =====================================================================

print("⚙️ Table CALENDRIER...")
df_calendrier = df_calendrier[["date"]].copy()
df_calendrier.rename(columns={"date": "date_calendrier"}, inplace=True)
df_calendrier["date_calendrier"] = parse_dates_excel(df_calendrier["date_calendrier"])
df_calendrier.dropna(subset=["date_calendrier"], inplace=True)
df_calendrier.drop_duplicates(subset=["date_calendrier"], inplace=True)

print("⚙️ Table EMPLOYES...")
df_employes = df_employes[["id_employe", "employe"]].copy()
df_employes.rename(columns={"employe": "nom_employe"}, inplace=True)
df_employes.drop_duplicates(subset=["id_employe"], inplace=True)

print("⚙️ Table PRODUITS...")
df_produits = df_produits[["EAN", "Libelle_produit", "prix"]].copy()
df_produits.rename(columns={"EAN": "ean", "Libelle_produit": "nom_produit"}, inplace=True)
df_produits.drop_duplicates(subset=["ean"], inplace=True)

print("⚙️ Table CLIENTS...")
col_client = "CUSTUMER_ID" if "CUSTUMER_ID" in df_clients.columns else "CUSTOMER_ID"
df_clients = df_clients[[col_client]].copy()
df_clients.rename(columns={col_client: "customer_id"}, inplace=True)
df_clients.drop_duplicates(subset=["customer_id"], inplace=True)

print("⚙️ Table VENTES...")
df_ventes = df_ventes[["ID_BDD", "CUSTOMER_ID", "id_employe", "EAN", "Date achat"]].copy()
df_ventes.rename(columns={
    "ID_BDD": "id_bdd",
    "CUSTOMER_ID": "customer_id",
    "EAN": "ean",
    "Date achat": "date_achat"
}, inplace=True)
df_ventes["date_achat"] = parse_dates_excel(df_ventes["date_achat"])
df_ventes.dropna(subset=["id_bdd", "customer_id", "id_employe", "ean", "date_achat"], inplace=True)

# =====================================================================
# 5. EXPORT VERS C:\temp\p4_output_csv
# =====================================================================
print("💾 Exportation des fichiers CSV propres (sans BOM)...")
df_calendrier.to_csv(OUTPUT_DIR / "calendrier.csv", index=False, encoding="utf-8")
df_employes.to_csv(OUTPUT_DIR / "employes.csv", index=False, encoding="utf-8")
df_produits.to_csv(OUTPUT_DIR / "produits.csv", index=False, encoding="utf-8")
df_clients.to_csv(OUTPUT_DIR / "clients.csv", index=False, encoding="utf-8")
df_ventes.to_csv(OUTPUT_DIR / "ventes.csv", index=False, encoding="utf-8")

print("\n✅ PIPELINE TERMINÉ ! Les fichiers CSV sont enregistrés dans C:\\temp\\p4_output_csv et prêts pour DBeaver.")

