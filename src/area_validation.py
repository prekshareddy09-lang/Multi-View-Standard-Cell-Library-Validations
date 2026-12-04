import re
from pathlib import Path

LIBERTY_FILE = Path("liberty_files/standard_cells.lib")
LEF_FILE = Path("lef_files/standard_cells.lef")


def extract_liberty_areas():
    text = LIBERTY_FILE.read_text()

    pattern = r"cell\s*\(\s*(\w+)\s*\)\s*\{(.*?)(?=\n\s*cell\s*\(|\n\})"
    cells = {}

    for match in re.finditer(pattern, text, re.S):
        cell_name = match.group(1)
        cell_body = match.group(2)

        area_match = re.search(
            r"\barea\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*;",
            cell_body
        )

        if area_match:
            cells[cell_name] = float(area_match.group(1))

    return cells


def extract_lef_areas():
    text = LEF_FILE.read_text()

    pattern = (
        r"MACRO\s+(\w+)\s+(.*?)"
        r"(?=\n\s*END\s+\1\b)"
    )

    cells = {}

    for match in re.finditer(pattern, text, re.S):
        cell_name = match.group(1)
        cell_body = match.group(2)

        size_match = re.search(
            r"\bSIZE\s+([0-9]+(?:\.[0-9]+)?)"
            r"\s+BY\s+([0-9]+(?:\.[0-9]+)?)\s*;",
            cell_body,
            re.I
        )

        if size_match:
            width = float(size_match.group(1))
            height = float(size_match.group(2))

            cells[cell_name] = {
                "width": width,
                "height": height,
                "physical_area": width * height
            }

    return cells


def main():
    liberty_cells = extract_liberty_areas()
    lef_cells = extract_lef_areas()

    print("\n========== CELL AREA VALIDATION ==========")

    passed = 0
    failed = 0

    all_cells = sorted(set(liberty_cells) | set(lef_cells))

    for cell in all_cells:
        print(f"\nChecking cell: {cell}")

        if cell not in liberty_cells:
            print("FAIL: Cell area missing in Liberty")
            failed += 1
            continue

        if cell not in lef_cells:
            print("FAIL: Cell geometry missing in LEF")
            failed += 1
            continue

        liberty_area = liberty_cells[cell]
        lef_data = lef_cells[cell]

        width = lef_data["width"]
        height = lef_data["height"]
        physical_area = lef_data["physical_area"]

        if liberty_area <= 0:
            print("FAIL: Liberty area must be positive")
            failed += 1
            continue

        if width <= 0 or height <= 0:
            print("FAIL: LEF dimensions must be positive")
            failed += 1
            continue

        print(f"Liberty area       : {liberty_area}")
        print(f"LEF width          : {width}")
        print(f"LEF height         : {height}")
        print(f"LEF physical area  : {physical_area}")

        print("PASS: Liberty area is positive")
        print("PASS: LEF dimensions are positive")

        passed += 2

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Passed checks: {passed}")
    print(f"Failed checks: {failed}")

    if failed == 0:
        print("RESULT: ALL AREA CHECKS PASSED")
    else:
        print("RESULT: AREA VALIDATION ERRORS DETECTED")


if __name__ == "__main__":
    main()
