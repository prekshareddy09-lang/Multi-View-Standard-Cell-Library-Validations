from library_parser import (
    parse_verilog,
    parse_liberty,
    parse_lef,
    VERILOG_FILE,
    LIBERTY_FILE,
    LEF_FILE
)


def validate_cross_views(verilog, liberty, lef):

    views = {
        "Verilog": verilog,
        "Liberty": liberty,
        "LEF": lef
    }

    all_cells = set()

    for cells in views.values():
        all_cells.update(cells.keys())

    passed = 0
    failed = 0

    print("\n========== CROSS-VIEW VALIDATION ==========")

    for cell in sorted(all_cells):

        print(f"\nChecking cell: {cell}")

        # Check cell presence
        missing_views = [
            view for view, cells in views.items()
            if cell not in cells
        ]

        if missing_views:
            print(f"FAIL: Missing cell in {missing_views}")
            failed += 1
            continue

        print("PASS: Cell present in all three views")

        # Compare pin names
        pin_sets = {
            view: set(cells[cell].keys())
            for view, cells in views.items()
        }

        all_pins = set.union(*pin_sets.values())

        for pin in sorted(all_pins):

            missing = [
                view for view in views
                if pin not in views[view][cell]
            ]

            if missing:
                print(f"FAIL: {pin} missing in {missing}")
                failed += 1
                continue

            print(f"PASS: Pin {pin} present in all views")

            # Compare pin directions
            directions = {
                view: views[view][cell][pin]
                for view in views
            }

            if len(set(directions.values())) == 1:
                print(f"PASS: {pin} direction = {directions['Verilog']}")
                passed += 1
            else:
                print(f"FAIL: Direction mismatch for {pin}: {directions}")
                failed += 1

    print("\n========== VALIDATION SUMMARY ==========")
    print("Passed checks:", passed)
    print("Failed checks:", failed)

    if failed == 0:
        print("RESULT: ALL CHECKS PASSED")
    else:
        print("RESULT: VALIDATION ERRORS DETECTED")


def main():

    verilog = parse_verilog(VERILOG_FILE)
    liberty = parse_liberty(LIBERTY_FILE)
    lef = parse_lef(LEF_FILE)

    validate_cross_views(verilog, liberty, lef)


if __name__ == "__main__":
    main()
