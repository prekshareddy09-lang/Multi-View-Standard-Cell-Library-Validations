
import csv
import json
from pathlib import Path

from src.config_manager import ConfigManager
from src.validation_result import ValidationReport
from src.library_version_compare import (
    parse_library,
    OLD_FILE,
    NEW_FILE,
)
from src.change_impact_analyzer import ChangeImpactAnalyzer
from src.release_policy import ReleasePolicyEngine


PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Only explicitly approved changes may pass warning review.
# Keep empty until a real approval workflow is implemented.
APPROVED_WARNINGS = []


class ReleaseReportError(Exception):
    """Raised when release report generation fails."""


def generate_release_report():

    config = ConfigManager()

    report_dir = PROJECT_ROOT / config.get(
        "reporting", "output_directory", "reports"
    )

    csv_file = report_dir / "validation_report.csv"
    json_file = report_dir / "structured_validation_report.json"

    if not csv_file.is_file():
        raise ReleaseReportError(
            f"Validation CSV not found: {csv_file}"
        )

    report = ValidationReport(config)

    # ======================================
    # 1. READ VALIDATION STAGE RESULTS
    # ======================================

    try:
        with csv_file.open(
            "r", newline="", encoding="utf-8"
        ) as file:

            reader = csv.DictReader(file)

            required_columns = {
                "Stage", "Validation", "Status"
            }

            if not required_columns.issubset(
                reader.fieldnames or []
            ):
                raise ReleaseReportError(
                    "CSV is missing required columns"
                )

            for row_number, row in enumerate(reader, start=2):

                stage = (row.get("Stage") or "").strip()
                validation = (
                    row.get("Validation") or ""
                ).strip()
                status = (
                    row.get("Status") or ""
                ).strip().upper()

                if not stage or not validation:
                    raise ReleaseReportError(
                        f"Invalid CSV row at line {row_number}"
                    )

                if status not in {"PASS", "FAIL"}:
                    raise ReleaseReportError(
                        f"Invalid status at CSV line {row_number}: "
                        f"{status!r}"
                    )

                severity = (
                    "INFO" if status == "PASS" else "ERROR"
                )

                report.add_finding(
                    code=f"STAGE-{row_number - 1:03d}",
                    severity=severity,
                    stage=stage,
                    message=f"{validation}: {status}",
                    source_file=str(csv_file),
                )

    except csv.Error as error:
        raise ReleaseReportError(
            f"Unable to parse validation CSV: {error}"
        ) from error

    # ======================================
    # 2. ANALYZE LIBRARY VERSION CHANGES
    # ======================================

    if not OLD_FILE.is_file() or not NEW_FILE.is_file():
        raise ReleaseReportError(
            "Library version comparison files are missing"
        )

    old_library = parse_library(OLD_FILE)
    new_library = parse_library(NEW_FILE)

    if not old_library or not new_library:
        raise ReleaseReportError(
            "Unable to parse old or new library"
        )

    analyzer = ChangeImpactAnalyzer()

    changes = analyzer.analyze(
        old_library,
        new_library
    )

    # ======================================
    # 3. APPLY RELEASE POLICY
    # ======================================

    policy = ReleasePolicyEngine()

    for approval in APPROVED_WARNINGS:
        policy.approve_warning(
            approval["code"],
            approval["cell"]
        )

    decision = policy.evaluate(changes)

    # ======================================
    # 4. PREPARE STRUCTURED CHANGE DATA
    # ======================================

    change_data = [
        change.to_dict()
        for change in changes
    ]

    # ======================================
    # 5. COMBINE RELEASE DECISIONS
    # ======================================

    stage_summary = report.summary()

    if stage_summary["release_status"] == "BLOCKED":
        final_status = "BLOCKED"

    elif decision.status == "BLOCKED":
        final_status = "BLOCKED"

    elif decision.status == "REVIEW_REQUIRED":
        final_status = "REVIEW_REQUIRED"

    else:
        final_status = "ELIGIBLE"

    # ======================================
    # 6. GENERATE JSON REPORT
    # ======================================

    data = {
        "project": config.get("project", "name"),
        "library": config.get("project", "library_name"),
        "library_version": config.get(
            "project", "library_version"
        ),
        "framework_version": config.get(
            "project", "framework_version"
        ),
        "validation_summary": stage_summary,
        "change_impact_summary": analyzer.summary(),
        "library_changes": change_data,
        "release_policy": {
            "status": decision.status,
            "approved": decision.approved,
            "blocking_errors": decision.blocking_errors,
            "pending_warnings": decision.pending_warnings,
            "message": decision.message,
        },
        "final_release_status": final_status,
        "stage_findings": [
            result.to_dict()
            for result in report.results
        ],
    }

    json_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with json_file.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(data, file, indent=4)

    # ======================================
    # 7. DISPLAY FINAL SUMMARY
    # ======================================

    print("\nSTRUCTURED RELEASE REPORT")
    print("=========================")

    print("Validation findings:", len(report.results))
    print("Library changes:", len(changes))

    print(
        "Change severity:",
        analyzer.summary()["severity_counts"]
    )

    print("Policy decision:", decision.status)
    print("Final release status:", final_status)
    print("JSON report:", json_file)

    return data


if __name__ == "__main__":

    try:
        generate_release_report()

    except (
        ReleaseReportError,
        OSError,
        ValueError
    ) as error:

        print("RELEASE REPORT ERROR:", error)
        raise SystemExit(1)

