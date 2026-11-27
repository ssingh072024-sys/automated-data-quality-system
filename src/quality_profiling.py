
import pandas as pd
import json
from pathlib import Path

import re


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = PROJECT_ROOT / "data" / "raw" / "trx-10k.csv"
REPORT_PATH = PROJECT_ROOT / "reports" / "data_quality_report.json"

def analyze_missing_values(df):
    """Analyze missing values in the DataFrame."""
    
    total_rows = len(df)

    missing_counts = df.isnull().sum()
    missing_percentages = ((missing_counts / total_rows) * 100).round(2)
    missing_report = {}
    for column in df.columns:
        missing_report[column] = {
            "missing_count": int(missing_counts[column]),
            "missing_percentage": float(missing_percentages[column])
        }
        
    total_missing = int(missing_counts.sum())
    return{
        "total_missing_cells": total_missing,
        "columns": missing_report
    } 
    
def analyze_duplicates(df):

    total_rows = len(df)

    duplicate_count = int(df.duplicated().sum())

    duplicate_percentage = round(
        (duplicate_count / total_rows) * 100, 2
    )

    return {
        "total_duplicate_rows": duplicate_count,
        "duplicate_percentage": duplicate_percentage
    }       


def analyze_numeric_columns(df):

    numeric_columns = df.select_dtypes(include="number")
    numeric_columns = numeric_columns.drop(
    columns=["id"],
    errors="ignore"
    )
    numeric_report = {}

    for column in numeric_columns.columns:

        series = numeric_columns[column]

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)

        iqr = q3 - q1

        lower_bound = q1 - (1.5 * iqr)
        upper_bound = q3 + (1.5 * iqr)

        outlier_count = int(
            ((series < lower_bound) | (series > upper_bound)).sum()
        )

        numeric_report[column] = {
            "minimum": float(series.min()),
            "maximum": float(series.max()),
            "mean": round(float(series.mean()), 2),
            "median": float(series.median()),
            "standard_deviation": round(float(series.std()), 2),
            "q1": float(q1),
            "q3": float(q3),
            "iqr": float(iqr),
            "potential_outliers": outlier_count
        }

    return numeric_report


def analyze_id_column(df):

    if "id" not in df.columns:
        return {
            "status": "ID column not found"
        }

    total_records = len(df)
    unique_ids = int(df["id"].nunique())
    duplicate_ids = int(df["id"].duplicated().sum())
    missing_ids = int(df["id"].isnull().sum())

    return {
        "total_records": total_records,
        "unique_ids": unique_ids,
        "duplicate_ids": duplicate_ids,
        "missing_ids": missing_ids,
        "uniqueness_percentage": round(
            (unique_ids / total_records) * 100, 2
        ) if total_records > 0 else 0
    }


def analyze_datetime_columns(df):

    datetime_report = {}

    for column in df.columns:

        if column.lower() == "time":

            converted_dates = pd.to_datetime(
                df[column],
                errors="coerce"
            )

            valid_count = int(converted_dates.notna().sum())

            invalid_count = int(
                (converted_dates.isna() & df[column].notna()).sum()
            )

            missing_count = int(df[column].isna().sum())

            datetime_report[column] = {
                "valid_dates": valid_count,
                "invalid_dates": invalid_count,
                "missing_dates": missing_count,
                "earliest_date": (
                    str(converted_dates.min())
                    if valid_count > 0 else None
                ),
                "latest_date": (
                    str(converted_dates.max())
                    if valid_count > 0 else None
                )
            }

    return datetime_report


def analyze_categorical_columns(df):

    categorical_columns = df.select_dtypes(
        include=["object", "category"]
    )

    categorical_report = {}

    for column in categorical_columns.columns:

        if column.lower() == "time":
            continue

        value_counts = df[column].value_counts(dropna=False)

        top_values = {
            str(value): int(count)
            for value, count in value_counts.head(10).items()
        }

        categorical_report[column] = {
            "unique_values": int(df[column].nunique()),
            "missing_values": int(df[column].isnull().sum()),
            "top_categories": top_values
        }

    return categorical_report


def detect_category_inconsistencies(df):

    categorical_columns = df.select_dtypes(
        include=["object", "category"]
    )

    inconsistency_report = {}

    for column in categorical_columns.columns:

        if column.lower() == "time":
            continue

        values = df[column].dropna().astype(str)

        normalized_values = values.str.strip().str.lower()

        grouped_values = {}

        for original, normalized in zip(values, normalized_values):

            grouped_values.setdefault(normalized, set()).add(original)

        inconsistent_groups = {
            key: sorted(list(original_values))
            for key, original_values in grouped_values.items()
            if len(original_values) > 1
        }

        if inconsistent_groups:
            inconsistency_report[column] = inconsistent_groups

    return inconsistency_report

def detect_potential_pii(df):

    pii_report = {}

    pii_patterns = {
        "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "phone_number": r"(?<!\d)(?:\+?\d{1,3}[- ]?)?[6-9]\d{9}(?!\d)",
        "aadhaar_like": r"(?<!\d)\d{12}(?!\d)",
        "card_number_like": r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"
    }
    sensitive_keywords = [
        "email", "phone", "mobile", "aadhaar",
        "address", "passport", "customer_name",
        "full_name"
    ]

    for column in df.columns:

        column_lower = column.lower()

        detected_types = []

        for keyword in sensitive_keywords:
            if keyword in column_lower:
                detected_types.append(keyword)

        for pii_type, pattern in pii_patterns.items():
            
            column_values = df[column].dropna().astype(str)

            if pii_type == "phone_number":
               column_values = column_values[
                   ~column_values.str.contains(r"\.", regex=True)
                    ]

            matches = column_values.str.contains(
                pattern,
                regex=True
)

            

            if matches.any():
                detected_types.append(pii_type)

        if detected_types:
            pii_report[column] = {
                "potential_pii_types": sorted(set(detected_types)),
                "warning": "Review column for sensitive information"
            }

    return pii_report


def save_quality_report(report):

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(REPORT_PATH, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print(f"\nQuality report saved successfully: {REPORT_PATH}")
    
    
def load_dataset():
    df = pd.read_csv(DATA_PATH)
    return df


if __name__ == "__main__":

    # Step 1: Load dataset
    df = load_dataset()

    # Step 2: Perform all quality analyses
    quality_report = {
    "missing_values": analyze_missing_values(df),
    "duplicate_records": analyze_duplicates(df),
    "numeric_analysis": analyze_numeric_columns(df),
    "id_analysis": analyze_id_column(df),
    "datetime_analysis": analyze_datetime_columns(df),
    "categorical_analysis": analyze_categorical_columns(df),
    "category_inconsistencies": detect_category_inconsistencies(df),
    "potential_pii": detect_potential_pii(df),
    }
    
    
  


    # Step 3: Save consolidated report
    save_quality_report(quality_report)

    print("\nData Quality Profiling Completed Successfully!")
