import sys
from pathlib import Path
import pandas as pd

# Force l'encodage UTF-8 dans la console Windows
if sys.platform.startswith('win'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

print("🚀 Démarrage du pipeline ETL SuperSmartMarket (Complet)...")

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
OUTPUT_DIR = PROJECT_ROOT / "output_csv"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

fichiers = list(PROJECT_ROOT.rglob("*Extraction*cube*OLAP*.xlsx"))
if not fichiers:
    print("❌ Fichier Excel introuvable dans le dossier.")
    sys.exit(1)

path_excel = fichiers[0]
print(f"📥 Chargement du fichier : {path_excel.name}...")

# 1. CHARGEMENT DES ONGLETS
df_ventes = pd.read_excel(path_excel, sheet_name="Vente Détail")
df_produits = pd.read_excel(path_excel, sheet_name="Produits")
df_clients = pd.read_excel(path_excel, sheet_name="Clients")
df_calendrier = pd.read_excel(path_excel, sheet_name="Calendrier")
df_employes = pd.read_excel(path_excel, sheet_name="Employé")

# 2. NETTOYAGE DES EN-TÊTES (Anti-espaces fantômes)
for df in [df_ventes, df_produits, df_clients, df_calendrier, df_employes]:
    df.columns = df.columns.str.strip()

# 3. FONCTION DE CONVERSION DES DATES (Format Excel & Format Classique)
def parse_dates_excel(series):
    # Cherche les numéros comme "43831"
    numeric_dates = pd.to_numeric(series, errors='coerce')
    mask = numeric_dates.notna()
    
    result = pd.Series(index=series.index, dtype=object)
    # Conversion des numéros Excel (Jours depuis le 30/12/1899)
    result[mask] = pd.to_datetime(numeric_dates[mask], unit='D', origin='1899-12-30').dt.strftime("%Y-%m-%d")
    # Conversion des dates classiques
    result[~mask] = pd.to_datetime(series[~mask], errors='coerce').dt.strftime("%Y-%m-%d")
    return result

# =====================================================================
# 4. TRANSFORMATION DES TABLES (Avec l'intégralité des colonnes)
# =====================================================================

print("⚙️ Traitement CALENDRIER...")
df_calendrier.rename(columns={
    "date": "date_calendrier", "annee": "annee", "mois": "mois", 
    "Jour": "jour", "mois_nom": "mois_nom", "annee_mois": "annee_mois", 
    "jour_semaine": "jour_semaine", "trimestre": "trimestre"
}, inplace=True)
df_calendrier["date_calendrier"] = parse_dates_excel(df_calendrier["date_calendrier"])
df_calendrier.dropna(subset=["date_calendrier"], inplace=True)
df_calendrier.drop_duplicates(subset=["date_calendrier"], inplace=True)

print("⚙️ Traitement EMPLOYES...")
df_employes.rename(columns={
    "id_employe": "id_employe", "employe": "employe", "prenom": "prenom", 
    "nom": "nom", "date_debut": "date_debut", "hash_mdp": "hash_mdp", "mail": "mail"
}, inplace=True)
df_employes["date_debut"] = parse_dates_excel(df_employes["date_debut"])
df_employes.drop_duplicates(subset=["id_employe"], inplace=True)

print("⚙️ Traitement PRODUITS...")
df_produits.rename(columns={
    "EAN": "ean", "categorie": "categorie", "Rayon": "rayon", 
    "Libelle_produit": "libelle_produit", "prix": "prix"
}, inplace=True)
df_produits.drop_duplicates(subset=["ean"], inplace=True)

print("⚙️ Traitement CLIENTS...")
# Gère l'orthographe CUSTUMER ou CUSTOMER
col_client = "CUSTUMER_ID" if "CUSTUMER_ID" in df_clients.columns else "CUSTOMER_ID"
df_clients.rename(columns={col_client: "customer_id", "date_inscription": "date_inscription"}, inplace=True)
df_clients["date_inscription"] = parse_dates_excel(df_clients["date_inscription"])
df_clients.drop_duplicates(subset=["customer_id"], inplace=True)

print("⚙️ Traitement VENTES...")
df_ventes.rename(columns={
    "ID_BDD": "id_bdd", "CUSTOMER_ID": "customer_id", "id_employe": "id_employe", 
    "EAN": "ean", "Date achat": "date_achat", "ID ticket": "id_ticket"
}, inplace=True)
df_ventes["date_achat"] = parse_dates_excel(df_ventes["date_achat"])
df_ventes.dropna(subset=["id_bdd", "customer_id", "id_employe", "ean", "date_achat"], inplace=True)

# =====================================================================
# 5. EXPORTATION
# =====================================================================
print("💾 Exportation des fichiers CSV...")
df_calendrier.to_csv(OUTPUT_DIR / "calendrier.csv", index=False, encoding="utf-8-sig")
df_employes.to_csv(OUTPUT_DIR / "employes.csv", index=False, encoding="utf-8-sig")
df_produits.to_csv(OUTPUT_DIR / "produits.csv", index=False, encoding="utf-8-sig")
df_clients.to_csv(OUTPUT_DIR / "clients.csv", index=False, encoding="utf-8-sig")
df_ventes.to_csv(OUTPUT_DIR / "ventes.csv", index=False, encoding="utf-8-sig")

print("\n✅ PIPELINE TERMINÉ AVEC SUCCÈS !")
print(f"📊 CALENDRIER : {len(df_calendrier)} lignes")
print(f"📊 EMPLOYES   : {len(df_employes)} lignes")
print(f"📊 PRODUITS   : {len(df_produits)} lignes")
print(f"📊 CLIENTS    : {len(df_clients)} lignes")
print(f"📊 VENTES     : {len(df_ventes)} lignes")

