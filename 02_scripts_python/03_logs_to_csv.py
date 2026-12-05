import sys
from pathlib import Path
import pandas as pd

if sys.platform.startswith('win'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

print("🚀 Démarrage du nettoyage des LOGS (Dossier C:\\temp\\p4_output_csv)...")

# Définition de l'emplacement de sortie vers C:\temp\p4_output_csv
OUTPUT_DIR = Path(r"C:\temp\p4_output_csv")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

# 1. Recherche automatique du fichier Logs
fichiers_logs = list(PROJECT_ROOT.rglob("*Logs*.xlsx"))
if not fichiers_logs:
    print("❌ Fichier Logs introuvable. Vérifiez qu'il contient 'Logs' dans son nom.")
    sys.exit(1)

path_logs = fichiers_logs[0]
print(f"📥 Chargement du fichier : {path_logs.name}")

# Lecture de l'Excel
df_logs = pd.read_excel(path_logs)
df_logs.columns = df_logs.columns.str.strip()

# 2. Fonction de conversion des dates Excel
def parse_dates_excel(series):
    numeric_dates = pd.to_numeric(series, errors='coerce')
    mask_excel = numeric_dates.notna() & (numeric_dates > 20000)
    result = pd.Series(index=series.index, dtype=object)
    
    result[mask_excel] = pd.to_datetime(numeric_dates[mask_excel], unit='D', origin='1899-12-30').dt.strftime("%Y-%m-%d")
    result[~mask_excel] = pd.to_datetime(series[~mask_excel], errors='coerce').dt.strftime("%Y-%m-%d")
    return result

# 3. Application du traitement
print("⚙️ Conversion des dates et renommage...")
df_logs["date"] = parse_dates_excel(df_logs["date"])

# Renommage des colonnes pour correspondre EXACTEMENT à la table SQL
df_logs.rename(columns={
    "date": "date_log",
    "table_insert": "table_cible",
    "champs": "champs_modifie",
    "detail": "detail_valeur"
}, inplace=True)

# Nettoyage des espaces superflus sur les actions
df_logs["action"] = df_logs["action"].astype(str).str.strip()

# ⚠️ Suppression automatique de toute colonne "Unnamed" (comme Unnamed: 7)
df_logs = df_logs.loc[:, ~df_logs.columns.str.contains('^Unnamed')]

# 4. Exportation en UTF-8 pur (sans BOM) nommé logs.csv
fichier_sortie = OUTPUT_DIR / "logs.csv"
df_logs.to_csv(fichier_sortie, index=False, encoding="utf-8", sep=",")

print(f"\n✅ Terminé ! Le fichier propre est prêt ici : {fichier_sortie}")

