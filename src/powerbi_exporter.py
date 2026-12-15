#!/usr/bin/env python3
"""
Power BI analytics exporter for the Standard Cell Library Validation Framework.

Reads:
    reports/structured_validation_report.json
    reports/validation_report.csv

Creates/updates:
    powerbi/run_history.csv
    powerbi/stage_history.csv
    powerbi/findings_history.csv
    powerbi/library_changes_history.csv

The exporter does not modify the validation engine or original reports.
Repeated exports of the same report snapshot are idempotent.
"""

import argparse
import csv
import hashlib
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

JSON_REPORT = ROOT / "reports" / "structured_validation_report.json"
STAGE_REPORT = ROOT / "reports" / "validation_report.csv"
OUTPUT_DIR = ROOT / "powerbi"


SCHEMAS = {
    "run_history.csv": [
        "run_id", "run_timestamp", "project", "library",
        "library_version", "framework_version",
        "total_stages", "passed_stages", "failed_stages",
        "total_findings", "info_count", "warning_count",
        "error_count", "critical_count",
        "total_library_changes", "change_info_count",
        "change_warning_count", "change_error_count",
        "release_blocked", "validation_status",
        "policy_status", "approved", "blocking_errors",
        "pending_warnings", "final_release_status"
    ],
    "stage_history.csv": [
        "run_id", "stage", "validation", "status"
    ],
    "findings_history.csv": [
        "run_id", "code", "severity", "stage", "message",
        "cell", "source_file", "timestamp"
    ],
    "library_changes_history.csv": [
        "run_id", "code", "cell", "change_type", "severity",
        "old_value", "new_value", "message", "pin",
        "timing_attribute", "percentage_change",
        "calculated_percentage_change"
    ],
}


def load_inputs():
    """Load and validate the two original report files."""

    if not JSON_REPORT.is_file():
        raise FileNotFoundError(f"JSON report not found: {JSON_REPORT}")

    if not STAGE_REPORT.is_file():
        raise FileNotFoundError(f"CSV report not found: {STAGE_REPORT}")

    json_bytes = JSON_REPORT.read_bytes()
    csv_bytes = STAGE_REPORT.read_bytes()

    data = json.loads(json_bytes.decode("utf-8"))

    required_keys = {
        "project", "library", "library_version",
        "framework_version", "validation_summary",
        "change_impact_summary", "library_changes",
        "release_policy", "final_release_status",
        "stage_findings",
    }

    missing = required_keys - data.keys()
    if missing:
        raise ValueError(f"JSON report is missing keys: {sorted(missing)}")

    with STAGE_REPORT.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        required_columns = {"Stage", "Validation", "Status"}
        if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
            raise ValueError(
                "Stage CSV must contain columns: Stage, Validation, Status"
            )

        stages = list(reader)

    if not stages:
        raise ValueError("Stage CSV contains no validation records.")

    # A fingerprint of both exact report snapshots.
    # Re-exporting the same snapshot produces the same run ID.
    fingerprint = hashlib.sha256(
        json_bytes + b"\0" + csv_bytes
    ).hexdigest()

    run_id = fingerprint[:20]

    return data, stages, run_id


def get_run_timestamp(data):
    """Use the earliest valid stage-finding timestamp as run timestamp."""

    timestamps = []

    for finding in data.get("stage_findings", []):
        value = finding.get("timestamp")
        if value:
            try:
                timestamps.append(datetime.fromisoformat(value))
            except ValueError:
                continue

    if not timestamps:
        raise ValueError(
            "No valid timestamp found in JSON stage_findings."
        )

    return min(timestamps).isoformat()


def severity_count(counts, severity):
    return int(counts.get(severity, 0))


def calculate_percentage(old_value, new_value):
    """Calculate a derived percentage only when numeric inputs permit it."""

    try:
        old_number = float(old_value)
        new_number = float(new_value)
    except (TypeError, ValueError):
        return ""

    if old_number == 0:
        return ""

    return round(((new_number - old_number) / abs(old_number)) * 100, 4)


def build_records(data, stages, run_id):
    """Transform the source reports into four analytics tables."""

    validation = data["validation_summary"]
    validation_counts = validation.get("severity_counts", {})

    impact = data["change_impact_summary"]
    change_counts = impact.get("severity_counts", {})

    policy = data["release_policy"]

    passed = sum(
        row.get("Status", "").strip().upper() == "PASS"
        for row in stages
    )
    failed = sum(
        row.get("Status", "").strip().upper() == "FAIL"
        for row in stages
    )

    run_record = {
        "run_id": run_id,
        "run_timestamp": get_run_timestamp(data),
        "project": data.get("project", ""),
        "library": data.get("library", ""),
        "library_version": data.get("library_version", ""),
        "framework_version": data.get("framework_version", ""),
        "total_stages": len(stages),
        "passed_stages": passed,
        "failed_stages": failed,
        "total_findings": validation.get("total_findings", 0),
        "info_count": severity_count(validation_counts, "INFO"),
        "warning_count": severity_count(validation_counts, "WARNING"),
        "error_count": severity_count(validation_counts, "ERROR"),
        "critical_count": severity_count(validation_counts, "CRITICAL"),
        "total_library_changes": impact.get("total_changes", 0),
        "change_info_count": severity_count(change_counts, "INFO"),
        "change_warning_count": severity_count(change_counts, "WARNING"),
        "change_error_count": severity_count(change_counts, "ERROR"),
        "release_blocked": validation.get("release_blocked", False),
        "validation_status": validation.get("release_status", ""),
        "policy_status": policy.get("status", ""),
        "approved": policy.get("approved", False),
        "blocking_errors": policy.get("blocking_errors", 0),
        "pending_warnings": policy.get("pending_warnings", 0),
        "final_release_status": data.get("final_release_status", ""),
    }

    stage_records = []
    for row in stages:
        stage_records.append({
            "run_id": run_id,
            "stage": row.get("Stage", ""),
            "validation": row.get("Validation", ""),
            "status": row.get("Status", "").strip().upper(),
        })

    finding_records = []
    for finding in data.get("stage_findings", []):
        finding_records.append({
            "run_id": run_id,
            "code": finding.get("code", ""),
            "severity": finding.get("severity", ""),
            "stage": finding.get("stage", ""),
            "message": finding.get("message", ""),
            "cell": finding.get("cell") or "",
            "source_file": finding.get("source_file") or "",
            "timestamp": finding.get("timestamp", ""),
        })

    change_records = []
    for change in data.get("library_changes", []):
        old_value = change.get("old_value")
        new_value = change.get("new_value")

        change_records.append({
            "run_id": run_id,
            "code": change.get("code", ""),
            "cell": change.get("cell", ""),
            "change_type": change.get("change_type", ""),
            "severity": change.get("severity", ""),
            "old_value": old_value if old_value is not None else "",
            "new_value": new_value if new_value is not None else "",
            "message": change.get("message", ""),
            "pin": change.get("pin") or "",
            "timing_attribute": change.get("timing_attribute") or "",
            "percentage_change": (
                change.get("percentage_change")
                if change.get("percentage_change") is not None
                else ""
            ),
            "calculated_percentage_change": calculate_percentage(
                old_value, new_value
            ),
        })

    return {
        "run_history.csv": [run_record],
        "stage_history.csv": stage_records,
        "findings_history.csv": finding_records,
        "library_changes_history.csv": change_records,
    }


def row_key(filename, row):
    """Define the natural key used to prevent duplicate history rows."""

    key_columns = {
        "run_history.csv": ["run_id"],
        "stage_history.csv": ["run_id", "stage", "validation"],
        "findings_history.csv": [
            "run_id", "code", "stage", "timestamp"
        ],
        "library_changes_history.csv": [
            "run_id", "code", "cell", "change_type",
            "pin", "timing_attribute"
        ],
    }

    return tuple(str(row.get(column, "")) for column in key_columns[filename])


def update_history(filename, new_records):
    """Safely update one history CSV without duplicating records."""

    path = OUTPUT_DIR / filename
    columns = SCHEMAS[filename]

    existing = []

    if path.exists():
        with path.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            if reader.fieldnames != columns:
                raise ValueError(
                    f"Unexpected schema in {path}. "
                    "Existing history was not modified."
                )

            existing = list(reader)

    known_keys = {
        row_key(filename, row)
        for row in existing
    }

    for record in new_records:
        key = row_key(filename, record)

        if key not in known_keys:
            existing.append(record)
            known_keys.add(key)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Write to a temporary file in the same directory, then replace.
    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            newline="",
            encoding="utf-8",
            dir=OUTPUT_DIR,
            delete=False,
        ) as temp_file:
            temp_path = Path(temp_file.name)
            writer = csv.DictWriter(
                temp_file,
                fieldnames=columns,
                extrasaction="ignore",
            )
            writer.writeheader()
            writer.writerows(existing)

        os.replace(temp_path, path)

    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()

    return len(existing)


def main():
    parser = argparse.ArgumentParser(
        description="Export validation reports for Power BI analytics."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate and preview records without writing history files.",
    )
    args = parser.parse_args()

    data, stages, run_id = load_inputs()
    records = build_records(data, stages, run_id)

    print("\nPOWER BI ANALYTICS EXPORT")
    print("=" * 45)
    print("Run ID:", run_id)
    print("Project:", data.get("project"))
    print("Final release status:", data.get("final_release_status"))
    print("Validation stages:", len(stages))

    if args.check:
        print("\nCHECK MODE: no history files were changed.")
        for filename, rows in records.items():
            print(f"{filename}: {len(rows)} new candidate rows")
        return

    print("\nUpdating Power BI history tables:")

    for filename, rows in records.items():
        count = update_history(filename, rows)
        print(f"{filename}: {count} total historical rows")

    print("\nExport completed successfully.")


if __name__ == "__main__":
    main()
