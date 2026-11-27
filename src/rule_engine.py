import json
from pathlib import Path

def evaluate_rule(rule_name, condition, message):

    if condition:
        status = "PASS"
    else:
        status = "WARNING"

    return {
        "rule_name": rule_name,
        "status": status,
        "message": message
    }


def evaluate_missing_values_rule(report):

    missing_info = report["missing_values"]

    total_missing = missing_info["total_missing_cells"]

    condition = total_missing == 0

    if condition:
        message = "No missing values detected."
    else:
        message = f"{total_missing} missing cells detected."

    return evaluate_rule(
        "Missing Values Check",
        condition,
        message
    )

def evaluate_duplicates_rule(report):

    duplicate_info = report["duplicate_records"]
    duplicate_count = duplicate_info["total_duplicate_rows"]
    
    condition = duplicate_count == 0

    if condition:
        message = "No duplicate records detected."
    else:
        message = f"{duplicate_count} duplicate records detected."

    return evaluate_rule(
        "Duplicate Records Check",
        condition,
        message
    )
    

def evaluate_id_uniqueness_rule(report):

    id_info = report["id_analysis"]

    total_ids = id_info["total_records"]
    unique_ids = id_info["unique_ids"]
    duplicate_ids = id_info["duplicate_ids"]

    condition = duplicate_ids == 0

    if condition:
        message = "All IDs are unique."
    else:
        message = (
            f"{duplicate_ids} repeated ID occurrences detected. "
            f"Only {unique_ids} unique IDs found among "
            f"{total_ids} records."
        )

    return evaluate_rule(
        "ID Uniqueness Check",
        condition,
        message
    )
    
def evaluate_category_inconsistency_rule(report):

    inconsistencies = report["category_inconsistencies"]

    inconsistent_columns = len(inconsistencies)

    condition = inconsistent_columns == 0

    if condition:
        message = "No category inconsistencies detected."
    else:
        message = (
            f"Category inconsistencies detected in "
            f"{inconsistent_columns} columns: "
            f"{', '.join(inconsistencies.keys())}."
        )

    return evaluate_rule(
        "Category Inconsistency Check",
        condition,
        message
    )
def evaluate_pii_rule(report):

    pii_info = report["potential_pii"]

    condition = len(pii_info) == 0

    if condition:
        message = "No potential PII detected."
    else:
        message = (
            f"Potential PII detected in "
            f"{len(pii_info)} columns: "
            f"{', '.join(pii_info.keys())}."
        )

    return evaluate_rule(
        "Potential PII Detection",
        condition,
        message
    )

def evaluate_datetime_rule(report):

    datetime_info = report["datetime_analysis"]

    total_invalid = sum(
        info["invalid_dates"]
        for info in datetime_info.values()
    )

    total_missing = sum(
        info["missing_dates"]
        for info in datetime_info.values()
    )

    condition = total_invalid == 0 and total_missing == 0

    if condition:
        message = "All datetime values are valid. No missing dates detected."
    else:
        message = (
            f"{total_invalid} invalid dates and "
            f"{total_missing} missing dates detected."
        )

    return evaluate_rule(
        "Datetime Validation Check",
        condition,
        message
    )

def generate_rule_summary(results):

    total_rules = len(results)

    passed_rules = sum(
        1 for result in results
        if result["status"] == "PASS"
    )

    warning_rules = sum(
        1 for result in results
        if result["status"] == "WARNING"
    )

    failed_rules = sum(
        1 for result in results
        if result["status"] == "FAIL"
    )

    return {
        "total_rules": total_rules,
        "passed_rules": passed_rules,
        "warning_rules": warning_rules,
        "failed_rules": failed_rules
    }
    
def save_rule_evaluation_report(results, report_path):

    summary = generate_rule_summary(results)

    evaluation_report = {
        "summary": summary,
        "rule_results": results
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(
            evaluation_report,
            file,
            indent=4
        )

    print("\nRule Evaluation Report saved successfully!")
    
                       
if __name__ == "__main__":

    project_root = Path(__file__).resolve().parent.parent

    report_path = project_root / "reports" / "data_quality_report.json"

    with open(report_path, "r", encoding="utf-8") as file:
        quality_report = json.load(file)

    results = []
    results.append(
        evaluate_missing_values_rule(quality_report)
    )
    results.append(
        evaluate_duplicates_rule(quality_report)
    )
    results.append(
        evaluate_id_uniqueness_rule(quality_report)
    )
    results.append(
        evaluate_category_inconsistency_rule(quality_report)
    )
    results.append(
        evaluate_pii_rule(quality_report)
    )
    results.append(
        evaluate_datetime_rule(quality_report)
    )
    print("\nActual Data Quality Rule Results:")
    
    for result in results:
        print(result)
        
    evaluation_report_path = (
        project_root / "reports" / "rule_evaluation_report.json"
    )
    save_rule_evaluation_report(
        results,
        evaluation_report_path
    )
    


    print("\nRule Summary:")
    print(generate_rule_summary(results))