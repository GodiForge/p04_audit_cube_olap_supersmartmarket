import sys
from pathlib import Path
import pandas as pd


def configure_utf8_stdout() -> None:
    """Force l'encodage UTF-8 sur la sortie standard Windows."""
    if sys.platform.startswith("win"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass


def find_source_file(project_root: Path, pattern: str) -> Path:
    """Recherche un fichier Excel source à partir de la racine du projet."""
    matches = sorted(project_root.rglob(pattern))
    if not matches:
        print(f"❌ Fichier source introuvable pour le motif : {pattern}")
        sys.exit(1)
    return matches[0]


def parse_dates_to_iso(series: pd.Series) -> pd.Series:
    """Convertit une série de dates (datetime64, entier Excel ou texte) en chaîne YYYY-MM-DD."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return series.dt.strftime("%Y-%m-%d")

    numeric_dates = pd.to_numeric(series, errors="coerce")
    mask_excel = numeric_dates.notna() & (numeric_dates > 20000) & (numeric_dates < 100000)

    result = pd.Series(index=series.index, dtype=object)
    result[mask_excel] = pd.to_datetime(
        numeric_dates[mask_excel], unit="D", origin="1899-12-30", errors="coerce"
    ).dt.strftime("%Y-%m-%d")
    result[~mask_excel] = pd.to_datetime(series[~mask_excel], errors="coerce").dt.strftime("%Y-%m-%d")
    return result


def to_excel_serial_int(series: pd.Series) -> pd.Series:
    """Normalise une série de dates en clé numérique Excel Int64 (ex. 45518)."""
    epoch = pd.Timestamp("1899-12-30")
    if pd.api.types.is_datetime64_any_dtype(series):
        return (series - epoch).dt.days.astype("Int64")

    numeric_dates = pd.to_numeric(series, errors="coerce")
    mask_excel = numeric_dates.notna() & (numeric_dates > 20000) & (numeric_dates < 100000)

    if mask_excel.all():
        return numeric_dates.round().astype("Int64")

    result = pd.Series(pd.NA, index=series.index, dtype="Int64")
    result[mask_excel] = numeric_dates[mask_excel].round().astype("Int64")
    parsed = pd.to_datetime(series[~mask_excel], errors="coerce")
    result[~mask_excel] = (parsed - epoch).dt.days.astype("Int64")
    return result


def clean_mixed_text(value: object) -> object:
    """Formate les valeurs mixtes sans suffixe '.0' sur les entiers (ex. EAN dans les logs)."""
    if pd.isna(value):
        return pd.NA
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return str(int(value)) if value.is_integer() else str(value)
    return str(value)

