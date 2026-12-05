import argparse
from pathlib import Path
import pandas as pd

from etl_utils import clean_mixed_text, configure_utf8_stdout, find_source_file, to_excel_serial_int


def main() -> None:
    """Nettoie le fichier Excel des logs et exporte logs.csv compatible avec PostgreSQL."""
    configure_utf8_stdout()

    parser = argparse.ArgumentParser(description="Nettoyage des logs système vers logs.csv pour PostgreSQL.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(r"C:\temp\p4_output_csv"),
        help=r"Dossier de sortie du fichier logs.csv (par défaut : C:\temp\p4_output_csv)",
    )
    args = parser.parse_args()

    output_dir: Path = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"🚀 Démarrage du nettoyage des LOGS (Dossier {output_dir})...")

    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent

    path_logs = find_source_file(project_root, "*Logs*.xlsx")
    print(f"📥 Chargement du fichier : {path_logs.name}")

    df_logs = pd.read_excel(path_logs)
    df_logs.columns = df_logs.columns.str.strip()

    # Suppression automatique de toute colonne "Unnamed" (comme Unnamed: 7)
    df_logs = df_logs.loc[:, ~df_logs.columns.str.contains("^Unnamed")].copy()

    print("⚙️ Normalisation des dates, types et colonnes...")
    df_logs["date"] = to_excel_serial_int(df_logs["date"])
    df_logs["action"] = df_logs["action"].where(
        df_logs["action"].isna(), df_logs["action"].astype(str).str.strip()
    )
    df_logs["id_ligne"] = df_logs["id_ligne"].map(clean_mixed_text)
    df_logs["detail"] = df_logs["detail"].map(clean_mixed_text)

    # Ordre exact attendu par COPY logs (id_user, "date", action, table_insert, id_ligne, champs, detail)
    df_logs = df_logs[["id_user", "date", "action", "table_insert", "id_ligne", "champs", "detail"]]

    fichier_sortie = output_dir / "logs.csv"
    df_logs.to_csv(fichier_sortie, index=False, encoding="utf-8", sep=",")

    print(f"\n✅ Terminé ! {len(df_logs)} lignes exportées dans : {fichier_sortie}")


if __name__ == "__main__":
    main()
