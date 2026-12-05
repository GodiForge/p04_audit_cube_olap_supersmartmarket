import argparse
from pathlib import Path
import pandas as pd

from etl_utils import configure_utf8_stdout, find_source_file, parse_dates_to_iso


def main() -> None:
    """Exporte une version minimaliste (POC V1) du cube OLAP vers CSV."""
    configure_utf8_stdout()

    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent

    parser = argparse.ArgumentParser(description="Export minimaliste (POC V1) du cube OLAP vers CSV.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=project_root / "output_csv_minimaliste",
        help="Dossier de sortie des CSV minimalistes (par défaut : ./output_csv_minimaliste)",
    )
    args = parser.parse_args()

    output_dir: Path = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"🚀 Démarrage du pipeline ETL minimaliste (Dossier {output_dir})...")

    path_excel = find_source_file(project_root, "*Extraction*cube*OLAP*.xlsx")
    print(f"📥 Chargement du fichier : {path_excel.name}...")

    df_ventes = pd.read_excel(path_excel, sheet_name="Vente Détail")
    df_produits = pd.read_excel(path_excel, sheet_name="Produits")
    df_clients = pd.read_excel(path_excel, sheet_name="Clients")
    df_calendrier = pd.read_excel(path_excel, sheet_name="Calendrier")
    df_employes = pd.read_excel(path_excel, sheet_name="Employé")

    for df in (df_ventes, df_produits, df_clients, df_calendrier, df_employes):
        df.columns = df.columns.str.strip()

    print("⚙️ Table CALENDRIER...")
    df_calendrier = df_calendrier[["date"]].rename(columns={"date": "date_calendrier"})
    df_calendrier["date_calendrier"] = parse_dates_to_iso(df_calendrier["date_calendrier"])
    df_calendrier = df_calendrier.dropna(subset=["date_calendrier"]).drop_duplicates(subset=["date_calendrier"])

    print("⚙️ Table EMPLOYES...")
    df_employes = (
        df_employes[["id_employe", "employe"]]
        .rename(columns={"employe": "nom_employe"})
        .dropna(subset=["id_employe"])
        .drop_duplicates(subset=["id_employe"])
    )

    print("⚙️ Table PRODUITS...")
    df_produits = (
        df_produits[["EAN", "Libelle_produit", "prix"]]
        .rename(columns={"EAN": "ean", "Libelle_produit": "nom_produit"})
        .dropna(subset=["ean"])
        .drop_duplicates(subset=["ean"])
    )
    df_produits["ean"] = pd.to_numeric(df_produits["ean"], errors="coerce").astype("Int64")

    print("⚙️ Table CLIENTS...")
    col_client = "CUSTUMER_ID" if "CUSTUMER_ID" in df_clients.columns else "CUSTOMER_ID"
    df_clients = (
        df_clients[[col_client]]
        .rename(columns={col_client: "customer_id"})
        .dropna(subset=["customer_id"])
        .drop_duplicates(subset=["customer_id"])
    )

    print("⚙️ Table VENTES...")
    df_ventes = df_ventes[["ID_BDD", "CUSTOMER_ID", "id_employe", "EAN", "Date achat"]].rename(
        columns={
            "ID_BDD": "id_bdd",
            "CUSTOMER_ID": "customer_id",
            "EAN": "ean",
            "Date achat": "date_achat",
        }
    )
    df_ventes["date_achat"] = parse_dates_to_iso(df_ventes["date_achat"])
    df_ventes["ean"] = pd.to_numeric(df_ventes["ean"], errors="coerce").astype("Int64")
    df_ventes = df_ventes.dropna(
        subset=["id_bdd", "customer_id", "id_employe", "ean", "date_achat"]
    ).drop_duplicates(subset=["id_bdd"])

    print("💾 Exportation des fichiers CSV propres (sans BOM)...")
    for filename, df in (
        ("calendrier.csv", df_calendrier),
        ("employes.csv", df_employes),
        ("produits.csv", df_produits),
        ("clients.csv", df_clients),
        ("ventes.csv", df_ventes),
    ):
        df.to_csv(output_dir / filename, index=False, encoding="utf-8")

    print(f"\n✅ PIPELINE MINIMALISTE TERMINÉ ! Fichiers enregistrés dans {output_dir}.")


if __name__ == "__main__":
    main()
