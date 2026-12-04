
from src.change_impact_analyzer import ChangeImpactAnalyzer
from src.release_policy import ReleasePolicyEngine


def make_library(timing):
    return {
        "INV_X1": {
            "area": 1.0,
            "pins": {
                "A": {
                    "direction": "input",
                    "function": None,
                    "timing": []
                },
                "Y": {
                    "direction": "output",
                    "function": "!A",
                    "timing": timing
                }
            }
        }
    }


def make_timing(cell_rise):
    return [{
        "cell_rise": cell_rise,
        "cell_fall": [0.01, 0.02],
        "rise_transition": [0.02, 0.03],
        "fall_transition": [0.02, 0.03]
    }]


def test_timing_increase_creates_warning():
    old = make_library(make_timing([0.01, 0.02]))
    new = make_library(make_timing([0.012, 0.024]))

    analyzer = ChangeImpactAnalyzer()
    changes = analyzer.analyze(old, new)

    timing_changes = [
        change for change in changes
        if change.change_type == "CELL_RISE_CHANGED"
    ]

    assert len(timing_changes) == 1
    assert timing_changes[0].severity == "WARNING"

    # Verify detailed timing metadata.
    assert timing_changes[0].pin == "Y"
    assert timing_changes[0].timing_attribute == "cell_rise"
    assert timing_changes[0].percentage_change == 20.0


def test_timing_decrease_creates_info():
    old = make_library(make_timing([0.01, 0.02]))
    new = make_library(make_timing([0.008, 0.016]))

    analyzer = ChangeImpactAnalyzer()
    changes = analyzer.analyze(old, new)

    timing_changes = [
        change for change in changes
        if change.change_type == "CELL_RISE_CHANGED"
    ]

    assert len(timing_changes) == 1
    assert timing_changes[0].severity == "INFO"

    assert timing_changes[0].pin == "Y"
    assert timing_changes[0].timing_attribute == "cell_rise"
    assert timing_changes[0].percentage_change == -20.0


def test_missing_timing_table_creates_error():
    old = make_library(make_timing([0.01, 0.02]))

    new = make_library([{
        "cell_rise": None,
        "cell_fall": [0.01, 0.02],
        "rise_transition": [0.02, 0.03],
        "fall_transition": [0.02, 0.03]
    }])

    analyzer = ChangeImpactAnalyzer()
    changes = analyzer.analyze(old, new)

    errors = [
        change for change in changes
        if change.severity == "ERROR"
    ]

    assert len(errors) == 1
    assert errors[0].change_type == "TIMING_TABLE_MISSING"
    assert errors[0].pin == "Y"
    assert errors[0].timing_attribute == "cell_rise"


def test_timing_dimension_mismatch_creates_error():
    old = make_library(make_timing([0.01, 0.02]))
    new = make_library(make_timing([0.01, 0.02, 0.03]))

    analyzer = ChangeImpactAnalyzer()
    changes = analyzer.analyze(old, new)

    errors = [
        change for change in changes
        if change.change_type == "TIMING_TABLE_DIMENSION_CHANGED"
    ]

    assert len(errors) == 1
    assert errors[0].severity == "ERROR"
    assert errors[0].pin == "Y"
    assert errors[0].timing_attribute == "cell_rise"


def test_timing_warning_requires_release_review():
    old = make_library(make_timing([0.01, 0.02]))
    new = make_library(make_timing([0.012, 0.024]))

    analyzer = ChangeImpactAnalyzer()
    changes = analyzer.analyze(old, new)

    policy = ReleasePolicyEngine()
    decision = policy.evaluate(changes)

    assert decision.status == "REVIEW_REQUIRED"
    assert decision.approved is False


def test_timing_error_blocks_release():
    old = make_library(make_timing([0.01, 0.02]))

    new = make_library([{
        "cell_rise": None,
        "cell_fall": [0.01, 0.02],
        "rise_transition": [0.02, 0.03],
        "fall_transition": [0.02, 0.03]
    }])

    analyzer = ChangeImpactAnalyzer()
    changes = analyzer.analyze(old, new)

    policy = ReleasePolicyEngine()
    decision = policy.evaluate(changes)

    assert decision.status == "BLOCKED"
    assert decision.approved is False

