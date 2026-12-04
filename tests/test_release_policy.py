
import pytest

from types import SimpleNamespace
from src.release_policy import ReleasePolicyEngine


def make_change(severity, code="AREA-CHANGE", cell="NAND2_X1"):
    return SimpleNamespace(
        severity=severity,
        code=code,
        cell=cell
    )


def test_warning_requires_manual_approval():
    policy = ReleasePolicyEngine()

    decision = policy.evaluate([
        make_change("WARNING")
    ])

    assert decision.status == "REVIEW_REQUIRED"
    assert decision.approved is False
    assert decision.pending_warnings == 1


def test_approved_warning_allows_release():
    policy = ReleasePolicyEngine()

    policy.approve_warning("AREA-CHANGE", "NAND2_X1")

    decision = policy.evaluate([
        make_change("WARNING")
    ])

    assert decision.status == "ELIGIBLE"
    assert decision.approved is True


def test_error_blocks_release():
    policy = ReleasePolicyEngine()

    decision = policy.evaluate([
        make_change("ERROR")
    ])

    assert decision.status == "BLOCKED"
    assert decision.blocking_errors == 1


def test_error_blocks_even_if_warning_is_approved():
    policy = ReleasePolicyEngine()

    policy.approve_warning("AREA-CHANGE", "NAND2_X1")

    decision = policy.evaluate([
        make_change("WARNING"),
        make_change("ERROR", "PIN-DIRECTION", "INV_X1")
    ])

    assert decision.status == "BLOCKED"
    assert decision.blocking_errors == 1


def test_info_does_not_block_release():
    policy = ReleasePolicyEngine()

    decision = policy.evaluate([
        make_change("INFO")
    ])

    assert decision.status == "ELIGIBLE"


def test_invalid_severity_is_rejected():
    policy = ReleasePolicyEngine()

    with pytest.raises(ValueError):
        policy.evaluate([
            make_change("CRITICAL")
        ])
