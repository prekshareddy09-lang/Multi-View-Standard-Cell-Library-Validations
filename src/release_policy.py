
from dataclasses import dataclass


VALID_SEVERITIES = {"INFO", "WARNING", "ERROR"}


@dataclass
class ReleaseDecision:
    status: str
    approved: bool
    blocking_errors: int
    pending_warnings: int
    message: str


class ReleasePolicyEngine:

    def __init__(self):
        self.approved_warnings = set()

    def approve_warning(self, change_code, cell):
        """Record explicit manual approval for a warning."""

        self.approved_warnings.add(
            (change_code, cell)
        )

    def evaluate(self, changes):

        errors = []
        pending_warnings = []

        for change in changes:

            if change.severity not in VALID_SEVERITIES:
                raise ValueError(
                    f"Invalid severity: {change.severity}"
                )

            if change.severity == "ERROR":
                errors.append(change)

            elif change.severity == "WARNING":

                approval_key = (
                    change.code,
                    change.cell
                )

                if approval_key not in self.approved_warnings:
                    pending_warnings.append(change)

        if errors:

            return ReleaseDecision(
                status="BLOCKED",
                approved=False,
                blocking_errors=len(errors),
                pending_warnings=len(pending_warnings),
                message="Critical library changes detected"
            )

        if pending_warnings:

            return ReleaseDecision(
                status="REVIEW_REQUIRED",
                approved=False,
                blocking_errors=0,
                pending_warnings=len(pending_warnings),
                message="Manual approval required for warnings"
            )

        return ReleaseDecision(
            status="ELIGIBLE",
            approved=True,
            blocking_errors=0,
            pending_warnings=0,
            message="All release policy checks passed"
        )
