
import csv
import pytest

from src import release_report
from src.release_report import (
    generate_release_report,
    ReleaseReportError,
)


@pytest.fixture
def report_environment(tmp_path, monkeypatch):
    report_dir = tmp_path / "reports"
    report_dir.mkdir()

    csv_file = report_dir / "validation_report.csv"

    monkeypatch.setattr(
        release_report,
        "PROJECT_ROOT",
        tmp_path
    )

    return report_dir, csv_file


def write_csv(csv_file, headers, rows):
    with csv_file.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


def test_all_stages_pass_make_report_review_required(
    report_environment
):
    report_dir, csv_file = report_environment

    write_csv(
        csv_file,
        ["Stage", "Validation", "Status"],
        [
            ["1", "Library parser", "PASS"],
            ["2", "Cross-view validation", "PASS"],
        ]
    )

    data = generate_release_report()

    assert data["validation_summary"]["release_status"] == "ELIGIBLE"
    assert data["final_release_status"] == "REVIEW_REQUIRED"
    assert len(data["library_changes"]) == 1

    json_file = report_dir / "structured_validation_report.json"
    assert json_file.is_file()


def test_failed_stage_blocks_release(report_environment):
    report_dir, csv_file = report_environment

    write_csv(
        csv_file,
        ["Stage", "Validation", "Status"],
        [
            ["1", "Library parser", "PASS"],
            ["2", "Cross-view validation", "FAIL"],
        ]
    )

    data = generate_release_report()

    assert data["final_release_status"] == "BLOCKED"


def test_missing_csv_raises_error(report_environment):
    with pytest.raises(
        ReleaseReportError,
        match="Validation CSV not found"
    ):
        generate_release_report()


def test_missing_required_columns_raises_error(
    report_environment
):
    report_dir, csv_file = report_environment

    write_csv(
        csv_file,
        ["Stage", "Validation"],
        [["1", "Library parser"]]
    )

    with pytest.raises(
        ReleaseReportError,
        match="CSV is missing required columns"
    ):
        generate_release_report()


def test_invalid_status_raises_error(report_environment):
    report_dir, csv_file = report_environment

    write_csv(
        csv_file,
        ["Stage", "Validation", "Status"],
        [["1", "Library parser", "UNKNOWN"]]
    )

    with pytest.raises(
        ReleaseReportError,
        match="Invalid status"
    ):
        generate_release_report()

