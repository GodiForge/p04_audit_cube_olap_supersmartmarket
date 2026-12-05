import argparse
from pathlib import Path
import pandas as pd

from etl_utils import configure_utf8_stdout, find_source_file, parse_dates_to_iso, to_excel_serial_int


def main() -> None:
    """Exporte l'intégralité des tables du cube OLAP au format exact attendu par PostgreSQL."""
    configure_utf8_stdout()

    parser = argparse.ArgumentParser(description="Export complet du cube OLAP vers CSV pour PostgreSQL.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(r"C:\temp\p4_output_csv"),
        help=r"Dossier de sortie des CSV (par défaut : C:\temp\p4_output_csv)",
    )
    args = parser.parse_args()

    output_dir: Path = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"🚀 Démarrage du pipeline ETL SuperSmartMarket (Complet -> {output_dir})...")

    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent

    path_excel = find_source_file(project_root, "*Extraction*cube*OLAP*.xlsx")
    print(f"📥 Chargement du fichier : {path_excel.name}...")

    df_ventes = pd.read_excel(path_excel, sheet_name="Vente Détail")
    df_produits = pd.read_excel(path_excel, sheet_name="Produits")
    df_clients = pd.read_excel(path_excel, sheet_name="Clients")
    df_calendrier = pd.read_excel(path_excel, sheet_name="Calendrier")
    df_employes = pd.read_excel(path_excel, sheet_name="Employé")

    for df in (df_ventes, df_produits, df_clients, df_calendrier, df_employes):
        df.columns = df.columns.str.strip()

    print("⚙️ Traitement CALENDRIER...")
    df_calendrier = df_calendrier.rename(
        columns={
            "date": "date",
            "annee": "annee",
            "mois": "mois",
            "Jour": "jour",
            "mois_nom": "mois_nom",
            "annee_mois": "annee_mois",
            "jour_semaine": "jour_semaine",
            "trimestre": "trimestre",
        }
    )
    df_calendrier["date"] = to_excel_serial_int(df_calendrier["date"])
    df_calendrier = df_calendrier.dropna(subset=["date"]).drop_duplicates(subset=["date"])
    df_calendrier["annee"] = pd.to_numeric(df_calendrier["annee"], errors="coerce").astype("Int64")
    df_calendrier["mois"] = pd.to_numeric(df_calendrier["mois"], errors="coerce").astype("Int64")
    df_calendrier["jour_semaine"] = pd.to_numeric(df_calendrier["jour_semaine"], errors="coerce").astype("Int64")
    # Reconstruction de la vraie date YYYY-MM-DD (évite l'artefact Excel 1900-01-XX)
    real_dates = pd.to_datetime(df_calendrier["date"].astype("int64"), unit="D", origin="1899-12-30")
    df_calendrier["jour"] = real_dates.dt.strftime("%Y-%m-%d")
    df_calendrier["annee_mois"] = real_dates.dt.strftime("%Y-%m")
    df_calendrier = df_calendrier[
        ["date", "annee", "mois", "jour", "mois_nom", "annee_mois", "jour_semaine", "trimestre"]
    ]

    print("⚙️ Traitement EMPLOYES...")
    df_employes = (
        df_employes[["id_employe", "employe", "prenom", "nom", "date_debut", "hash_mdp", "mail"]]
        .dropna(subset=["id_employe"])
        .drop_duplicates(subset=["id_employe"])
    )
    df_employes["date_debut"] = to_excel_serial_int(df_employes["date_debut"])

    print("⚙️ Traitement PRODUITS...")
    df_produits = (
        df_produits.rename(
            columns={
                "EAN": "ean",
                "categorie": "categorie",
                "Rayon": "rayon",
                "Libelle_produit": "libelle_produit",
                "prix": "prix",
            }
        )[["ean", "categorie", "rayon", "libelle_produit", "prix"]]
        .dropna(subset=["ean"])
        .drop_duplicates(subset=["ean"])
    )
    df_produits["ean"] = pd.to_numeric(df_produits["ean"], errors="coerce").astype("Int64")

    print("⚙️ Traitement CLIENTS...")
    col_client = "CUSTUMER_ID" if "CUSTUMER_ID" in df_clients.columns else "CUSTOMER_ID"
    df_clients = (
        df_clients.rename(columns={col_client: "customer_id"})[["customer_id", "date_inscription"]]
        .dropna(subset=["customer_id"])
        .drop_duplicates(subset=["customer_id"])
    )
    df_clients["date_inscription"] = parse_dates_to_iso(df_clients["date_inscription"])

    print("⚙️ Traitement VENTES...")
    df_ventes = df_ventes.rename(
        columns={
            "ID_BDD": "id_bdd",
            "CUSTOMER_ID": "customer_id",
            "id_employe": "id_employe",
            "EAN": "ean",
            "Date achat": "date_achat",
            "ID ticket": "id_ticket",
        }
    )[["id_bdd", "customer_id", "id_employe", "ean", "date_achat", "id_ticket"]]
    df_ventes["ean"] = pd.to_numeric(df_ventes["ean"], errors="coerce").astype("Int64")
    df_ventes["date_achat"] = to_excel_serial_int(df_ventes["date_achat"])
    df_ventes = df_ventes.dropna(
        subset=["id_bdd", "customer_id", "id_employe", "ean", "date_achat"]
    ).drop_duplicates(subset=["id_bdd"])

    print("💾 Exportation des fichiers CSV (UTF-8 sans BOM)...")
    for filename, df in (
        ("calendrier.csv", df_calendrier),
        ("employes.csv", df_employes),
        ("produits.csv", df_produits),
        ("clients.csv", df_clients),
        ("ventes.csv", df_ventes),
    ):
        df.to_csv(output_dir / filename, index=False, encoding="utf-8")

    print("\n✅ PIPELINE TERMINÉ AVEC SUCCÈS !")
    print(f"📊 CALENDRIER : {len(df_calendrier)} lignes")
    print(f"📊 EMPLOYES   : {len(df_employes)} lignes")
    print(f"📊 PRODUITS   : {len(df_produits)} lignes")
    print(f"📊 CLIENTS    : {len(df_clients)} lignes")
    print(f"📊 VENTES     : {len(df_ventes)} lignes")


if __name__ == "__main__":
    main()
