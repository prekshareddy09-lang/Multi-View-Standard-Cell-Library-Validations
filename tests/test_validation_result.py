
import json
import pytest

from src.validation_result import (
    ValidationResult,
    ValidationReport,
    ValidationConfigurationError,
)

from src.config_manager import ConfigManager


def test_valid_result_creation():
    result = ValidationResult(
        code="LIB-001",
        severity="ERROR",
        stage="LIBERTY",
        message="Missing cell",
        cell="INV_X1",
    )

    assert result.code == "LIB-001"
    assert result.severity == "ERROR"
    assert result.cell == "INV_X1"
    assert result.timestamp


def test_invalid_severity_rejected():
    with pytest.raises(ValueError):
        ValidationResult(
            code="LIB-002",
            severity="INVALID",
            stage="LIBERTY",
            message="Invalid severity",
        )


def test_error_blocks_release():
    report = ValidationReport()

    report.add_finding(
        "PIN-002",
        "ERROR",
        "PIN_CHECK",
        "Pin direction mismatch",
        cell="NAND2_X1",
    )

    assert report.release_blocked()


def test_warning_does_not_block_by_default():
    report = ValidationReport()

    report.add_finding(
        "PWR-004",
        "WARNING",
        "POWER_CHECK",
        "Optional power attribute missing",
    )

    assert not report.release_blocked()


def test_warning_blocks_when_policy_enabled():
    config = ConfigManager()
    config.config["policy"]["fail_on_warning"] = True

    report = ValidationReport(config)

    report.add_finding(
        "PWR-004",
        "WARNING",
        "POWER_CHECK",
        "Optional power attribute missing",
    )

    assert report.release_blocked()


def test_summary_counts_severity():
    report = ValidationReport()

    report.add_finding(
        "LIB-001", "ERROR", "LIBERTY", "Missing cell"
    )
    report.add_finding(
        "PWR-004", "WARNING", "POWER", "Missing optional attribute"
    )
    report.add_finding(
        "INF-001", "INFO", "REPORT", "Validation started"
    )

    summary = report.summary()

    assert summary["total_findings"] == 3
    assert summary["severity_counts"]["ERROR"] == 1
    assert summary["severity_counts"]["WARNING"] == 1
    assert summary["severity_counts"]["INFO"] == 1
    assert summary["release_blocked"]


def test_json_report_generation(tmp_path):
    report = ValidationReport()

    report.add_finding(
        "LIB-001",
        "ERROR",
        "LIBERTY",
        "Missing cell",
        cell="INV_X1",
    )

    output = tmp_path / "validation.json"
    report.to_json(output)

    data = json.loads(output.read_text())

    assert data["summary"]["total_findings"] == 1
    assert data["summary"]["release_status"] == "BLOCKED"
    assert data["findings"][0]["code"] == "LIB-001"


def test_empty_report_is_eligible():
    report = ValidationReport()

    assert report.summary()["total_findings"] == 0
    assert not report.release_blocked()


def test_add_rejects_invalid_object():
    report = ValidationReport()

    with pytest.raises(TypeError):
        report.add("not a validation result")


def test_configuration_controls_warning_policy():
    config = ConfigManager()
    report = ValidationReport(config)

    assert report.fail_on_warning == config.get(
        "policy", "fail_on_warning"
    )

    assert report.fail_on_error == config.get(
        "policy", "fail_on_error"
    )


def test_invalid_policy_severity_rejected():
    config = ConfigManager()
    config.config["severity"]["missing_cell"] = "UNKNOWN"

    with pytest.raises(ValidationConfigurationError):
        ValidationReport(config)


def test_configuration_controls_error_blocking():
    config = ConfigManager()
    config.config["policy"]["fail_on_error"] = False

    report = ValidationReport(config)

    report.add_finding(
        "LIB-001",
        "ERROR",
        "LIBERTY",
        "Missing cell",
    )

    assert not report.release_blocked()

