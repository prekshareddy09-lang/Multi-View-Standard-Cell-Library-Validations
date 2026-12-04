
from pathlib import Path
import sys

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "src")
)

from library_version_compare import (
    parse_library,
    compare_timing_values,
)


# ------------------------------------------------------------
# EXISTING LIBRARY TESTS
# ------------------------------------------------------------

def test_library_cells_exist():

    library = parse_library(
        Path("liberty_files/release_v1.lib")
    )

    assert "INV_X1" in library
    assert "NAND2_X1" in library
    assert "NOR2_X1" in library


def test_cell_area():

    library = parse_library(
        Path("liberty_files/release_v1.lib")
    )

    assert library["INV_X1"]["area"] == 1.0
    assert library["NAND2_X1"]["area"] == 1.5
    assert library["NOR2_X1"]["area"] == 1.5


def test_pin_details():

    library = parse_library(
        Path("liberty_files/release_v1.lib")
    )

    assert library["INV_X1"]["pins"]["A"]["direction"] == "input"
    assert library["INV_X1"]["pins"]["Y"]["direction"] == "output"


def test_version_area_change():

    old = parse_library(
        Path("liberty_files/release_v1.lib")
    )

    new = parse_library(
        Path("liberty_files/release_v2.lib")
    )

    assert old["NAND2_X1"]["area"] != new["NAND2_X1"]["area"]


def test_version_cell_count():

    old = parse_library(
        Path("liberty_files/release_v1.lib")
    )

    new = parse_library(
        Path("liberty_files/release_v2.lib")
    )

    assert len(old) == 3
    assert len(new) == 3


# ------------------------------------------------------------
# TIMING CHANGE IMPACT TESTS
# ------------------------------------------------------------

def test_timing_delay_increase_detected(capsys):

    unchanged, warnings, errors = compare_timing_values(
        "INV_X1",
        "Y",
        1,
        "cell_rise",
        [0.010, 0.020, 0.030],
        [0.012, 0.024, 0.036]
    )

    output = capsys.readouterr().out

    assert warnings == 3
    assert errors == 0
    assert unchanged == 0
    assert "TIMING WARNING" in output


def test_timing_delay_decrease_detected(capsys):

    unchanged, warnings, errors = compare_timing_values(
        "INV_X1",
        "Y",
        1,
        "cell_fall",
        [0.010, 0.020],
        [0.008, 0.016]
    )

    output = capsys.readouterr().out

    assert warnings == 2
    assert errors == 0
    assert unchanged == 0
    assert "TIMING WARNING" in output


def test_missing_timing_table_detected(capsys):

    unchanged, warnings, errors = compare_timing_values(
        "NAND2_X1",
        "Y",
        1,
        "cell_rise",
        [0.010, 0.020],
        None
    )

    output = capsys.readouterr().out

    assert errors == 1
    assert warnings == 0
    assert "TIMING ERROR" in output


def test_timing_table_dimension_mismatch(capsys):

    unchanged, warnings, errors = compare_timing_values(
        "NOR2_X1",
        "Y",
        1,
        "cell_fall",
        [0.010, 0.020],
        [0.010, 0.020, 0.030]
    )

    output = capsys.readouterr().out

    assert errors == 1
    assert warnings == 0
    assert "dimensions changed" in output


def test_unchanged_timing_values():

    unchanged, warnings, errors = compare_timing_values(
        "INV_X1",
        "Y",
        1,
        "cell_rise",
        [0.010, 0.020, 0.030],
        [0.010, 0.020, 0.030]
    )

    assert unchanged == 3
    assert warnings == 0
    assert errors == 0

