import re
from pathlib import Path

LIBERTY_FILE = Path("liberty_files/standard_cells.lib")

REQUIRED_LIBRARY_ATTRIBUTES = [
    "time_unit",
    "voltage_unit",
    "current_unit",
    "capacitive_load_unit"
]

REQUIRED_CELL_ATTRIBUTES = [
    "area"
]

OPTIONAL_CELL_ATTRIBUTES = [
    "cell_leakage_power"
]


def extract_blocks(text, keyword):
    pattern = rf"\b{keyword}\s*\(\s*(\w+)\s*\)\s*\{{"
    results = {}

    for match in re.finditer(pattern, text):
        name = match.group(1)
        start = match.end() - 1
        depth = 0

        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1

                if depth == 0:
                    results[name] = text[start + 1:i]
                    break

    return results


def validate():
    text = LIBERTY_FILE.read_text()

    passed = 0
    failed = 0

    print("\n========== TIMING AND POWER ATTRIBUTE VALIDATION ==========")

    # Library-level attributes
    print("\nLIBRARY ATTRIBUTES")

    for attribute in REQUIRED_LIBRARY_ATTRIBUTES:
        pattern = rf"\b{attribute}\s*(?::|\()\s*[^;{{}}]+[;)]"

        if re.search(pattern, text, re.I):
            print(f"PASS: {attribute} is present")
            passed += 1
        else:
            print(f"FAIL: {attribute} is missing")
            failed += 1

    cells = extract_blocks(text, "cell")

    print("\nCELL AREA VALIDATION")

    for cell, body in cells.items():
        print(f"\nChecking cell: {cell}")

        for attribute in REQUIRED_CELL_ATTRIBUTES:
            match = re.search(
                rf"\b{attribute}\s*:\s*([0-9.eE+-]+)\s*;",
                body,
                re.I
            )

            if match and float(match.group(1)) > 0:
                print(f"PASS: {attribute} = {match.group(1)}")
                passed += 1
            else:
                print(f"FAIL: {attribute} missing or invalid")
                failed += 1

        for attribute in OPTIONAL_CELL_ATTRIBUTES:
            match = re.search(
                rf"\b{attribute}\s*:\s*([0-9.eE+-]+)\s*;",
                body,
                re.I
            )

            if match:
                print(f"INFO: {attribute} = {match.group(1)}")
            else:
                print(f"INFO: {attribute} not provided in sample library")

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Passed checks: {passed}")
    print(f"Failed checks: {failed}")

    if failed == 0:
        print("RESULT: ALL AVAILABLE ATTRIBUTE CHECKS PASSED")
    else:
        print("RESULT: ATTRIBUTE VALIDATION ERRORS DETECTED")


if __name__ == "__main__":
    validate()
