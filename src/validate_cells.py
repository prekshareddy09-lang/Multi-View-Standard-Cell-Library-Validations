from pathlib import Path
from library_parser import (
    parse_verilog,
    parse_liberty,
    parse_lef
)


def validate_cell_names(verilog, liberty, lef):

    views = {
        "Verilog": set(verilog),
        "Liberty": set(liberty),
        "LEF": set(lef)
    }

    all_cells = set.union(*views.values())

    print("\n===== MULTI-VIEW CELL VALIDATION =====")

    for cell in sorted(all_cells):

        missing = [
            view for view, cells in views.items()
            if cell not in cells
        ]

        if missing:
            print(f"FAIL: {cell} missing in {', '.join(missing)}")
        else:
            print(f"PASS: {cell} present in all views")

    passed = sum(
        all(cell in cells for cells in views.values())
        for cell in all_cells
    )

    print("\nTotal cells:", len(all_cells))
    print("Passed:", passed)
    print("Failed:", len(all_cells) - passed)


if __name__ == "__main__":

    base = Path(__file__).resolve().parent.parent

    verilog = parse_verilog(
        base / "verilog_files/standard_cells.v"
    )

    liberty = parse_liberty(
        base / "liberty_files/standard_cells.lib"
    )

    lef = parse_lef(
        base / "lef_files/standard_cells.lef"
    )

    validate_cell_names(verilog, liberty, lef)
