import sys
from pathlib import Path

# Add the project src directory to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_DIR))

from library_parser import (
    parse_verilog,
    parse_liberty,
    parse_lef,
)


def test_parse_verilog_cells(tmp_path):
    file_path = tmp_path / "cells.v"

    file_path.write_text("""
module INV_X1 (
    input A,
    output Y
);
endmodule
""")

    cells = parse_verilog(file_path)

    assert "INV_X1" in cells
    assert cells["INV_X1"]["A"] == "input"
    assert cells["INV_X1"]["Y"] == "output"


def test_parse_liberty_cells(tmp_path):
    file_path = tmp_path / "cells.lib"

    file_path.write_text("""
library (TEST) {
    cell (INV_X1) {
        pin (A) {
            direction : input;
        }

        pin (Y) {
            direction : output;
        }
    }
}
""")

    cells = parse_liberty(file_path)

    assert "INV_X1" in cells
    assert cells["INV_X1"]["A"] == "input"
    assert cells["INV_X1"]["Y"] == "output"


def test_parse_lef_cells(tmp_path):
    file_path = tmp_path / "cells.lef"

    file_path.write_text("""
MACRO INV_X1
    PIN A
        DIRECTION INPUT ;
    END A

    PIN Y
        DIRECTION OUTPUT ;
    END Y
END INV_X1
""")

    cells = parse_lef(file_path)

    assert "INV_X1" in cells
    assert cells["INV_X1"]["A"] == "input"
    assert cells["INV_X1"]["Y"] == "output"


def test_missing_file_raises_error(tmp_path):
    missing_file = tmp_path / "missing.lib"

    try:
        parse_liberty(missing_file)
        assert False, "Expected FileNotFoundError"
    except FileNotFoundError:
        pass
