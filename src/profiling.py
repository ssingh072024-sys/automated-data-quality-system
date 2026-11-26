
from pathlib import Path
import pandas as pd
import json


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = PROJECT_ROOT / "data" / "raw" / "trx-10k.csv"

REPORT_DIR = PROJECT_ROOT / "reports"


# ==================================================
# 2. DATASET LOADER
# ==================================================

def load_dataset(file_path=DATA_PATH):
    """Load and validate a CSV dataset."""

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    if file_path.suffix.lower() != ".csv":
        raise ValueError(
            "Unsupported file format. Expected CSV."
        )

    df = pd.read_csv(file_path)

    if df.empty:
        raise ValueError("The dataset is empty.")

    if len(df.columns) == 0:
        raise ValueError("The dataset contains no columns.")

    return df


# ==================================================
# 3. METADATA EXTRACTION ENGINE
# ==================================================

def extract_metadata(df):
    """Extract structural metadata for every column."""

    metadata = {}

    total_rows = len(df)

    for column in df.columns:

        series = df[column]

        missing_count = int(series.isnull().sum())

        unique_count = int(series.nunique())

        cardinality = (
            round((unique_count / total_rows) * 100, 2)
            if total_rows > 0 else 0
        )

        # Semantic type detection

        if pd.api.types.is_datetime64_any_dtype(series):

            semantic_type = "datetime"

        elif pd.api.types.is_numeric_dtype(series):

            if "id" in column.lower():
                semantic_type = "identifier"
            else:
                semantic_type = "numeric"

        else:

            parsed_dates = pd.to_datetime(
                series.dropna(),
                errors="coerce",
                format="%Y-%m-%d %H:%M:%S"
            )

            valid_date_count = parsed_dates.notna().sum()

            non_missing_count = series.notna().sum()

            if (
                non_missing_count > 0
                and valid_date_count / non_missing_count >= 0.90
            ):
                semantic_type = "datetime"

            else:
                semantic_type = "categorical"

        metadata[column] = {

            "original_dtype": str(series.dtype),

            "semantic_type": semantic_type,

            "missing_count": missing_count,

            "missing_percentage": round(
                (missing_count / total_rows) * 100, 2
            ),

            "unique_count": unique_count,

            "cardinality_percentage": cardinality,

            "repeated_value_count": int(
                total_rows - unique_count
            ),

            "memory_usage_bytes": int(
                series.memory_usage(
                    index=False,
                    deep=True
                )
            )
        }

    return metadata


# ==================================================
# 4. JSON REPORT GENERATION
# ==================================================

def save_metadata_report(df, metadata):
    """Generate and save the metadata report as JSON."""

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = {

        "dataset_name": DATA_PATH.name,

        "dataset_shape": {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1])
        },

        "column_metadata": metadata
    }

    report_path = REPORT_DIR / "metadata_report.json"

    with open(report_path, "w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    return report_path


# ==================================================
# 5. MAIN EXECUTION
# ==================================================

if __name__ == "__main__":

    dataset = load_dataset()

    print("Dataset loaded successfully!")
    print("-" * 40)

    print("File:", DATA_PATH.name)
    print("Rows:", dataset.shape[0])
    print("Columns:", dataset.shape[1])

    metadata = extract_metadata(dataset)

    print("\nMETADATA EXTRACTION RESULTS")
    print("-" * 40)

    for column, details in metadata.items():

        print(f"\nColumn: {column}")

        for key, value in details.items():

            print(f"  {key}: {value}")

    # Generate JSON report

    report_path = save_metadata_report(
        dataset,
        metadata
    )

    print("\n" + "=" * 40)
    print("METADATA REPORT GENERATED")
    print("=" * 40)

    print("Report location:", report_path)
