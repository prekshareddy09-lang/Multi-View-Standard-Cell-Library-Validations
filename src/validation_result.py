
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional
from pathlib import Path
import json


VALID_SEVERITIES = {
    "INFO",
    "WARNING",
    "ERROR",
    "CRITICAL",
}


class ValidationConfigurationError(Exception):
    """Raised when validation policy configuration is invalid."""


@dataclass
class ValidationResult:
    code: str
    severity: str
    stage: str
    message: str
    cell: Optional[str] = None
    source_file: Optional[str] = None
    timestamp: str = ""

    def __post_init__(self):
        self.severity = self.severity.upper()

        if self.severity not in VALID_SEVERITIES:
            raise ValueError(
                f"Unsupported severity: {self.severity}"
            )

        if not self.code.strip():
            raise ValueError("Error code cannot be empty")

        if not self.stage.strip():
            raise ValueError("Stage cannot be empty")

        if not self.message.strip():
            raise ValueError("Message cannot be empty")

        if not self.timestamp:
            self.timestamp = datetime.now(
                timezone.utc
            ).isoformat()

    def to_dict(self):
        return asdict(self)


class ValidationReport:

    def __init__(self, config_manager=None):
        self.results = []

        if config_manager is not None:
            self.fail_on_warning = config_manager.get(
                "policy", "fail_on_warning", False
            )

            self.fail_on_error = config_manager.get(
                "policy", "fail_on_error", True
            )

            self.severity_policy = config_manager.get(
                "severity", "missing_cell", "ERROR"
            ).upper()

            if not isinstance(self.fail_on_warning, bool):
                raise ValidationConfigurationError(
                    "fail_on_warning must be boolean"
                )

            if not isinstance(self.fail_on_error, bool):
                raise ValidationConfigurationError(
                    "fail_on_error must be boolean"
                )

            if self.severity_policy not in VALID_SEVERITIES:
                raise ValidationConfigurationError(
                    "Invalid missing_cell severity policy"
                )

        else:
            self.fail_on_warning = False
            self.fail_on_error = True
            self.severity_policy = "ERROR"

    def add(self, result):
        if not isinstance(result, ValidationResult):
            raise TypeError(
                "Expected a ValidationResult object"
            )

        self.results.append(result)

    def add_finding(
        self,
        code,
        severity,
        stage,
        message,
        cell=None,
        source_file=None,
    ):
        result = ValidationResult(
            code=code,
            severity=severity,
            stage=stage,
            message=message,
            cell=cell,
            source_file=source_file,
        )

        self.add(result)
        return result

    def release_blocked(self):
        blocking_levels = set()

        if self.fail_on_error:
            blocking_levels.update({"ERROR", "CRITICAL"})

        if self.fail_on_warning:
            blocking_levels.add("WARNING")

        return any(
            result.severity in blocking_levels
            for result in self.results
        )

    def summary(self):
        counts = {
            severity: sum(
                result.severity == severity
                for result in self.results
            )
            for severity in VALID_SEVERITIES
        }

        blocked = self.release_blocked()

        return {
            "total_findings": len(self.results),
            "severity_counts": counts,
            "release_blocked": blocked,
            "release_status": (
                "BLOCKED" if blocked else "ELIGIBLE"
            ),
        }

    def to_json(self, output_path):
        output_path = Path(output_path)
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        data = {
            "summary": self.summary(),
            "findings": [
                result.to_dict()
                for result in self.results
            ],
        }

        with output_path.open(
            "w", encoding="utf-8"
        ) as file:
            json.dump(data, file, indent=4)


if __name__ == "__main__":

    from src.config_manager import ConfigManager

    manager = ConfigManager()
    report = ValidationReport(manager)

    report.add_finding(
        code="PWR-004",
        severity="WARNING",
        stage="POWER_CHECK",
        message="Optional power attribute missing",
        cell="INV_X1",
    )

    print("STRUCTURED VALIDATION REPORT")
    print("============================")
    print(json.dumps(report.summary(), indent=4))

