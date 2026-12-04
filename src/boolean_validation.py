import re
from pathlib import Path

LIBERTY_FILE = Path("liberty_files/standard_cells.lib")
VERILOG_FILE = Path("verilog_files/standard_cells.v")

EXPECTED_FUNCTIONS = {
    "INV_X1": "!A",
    "NAND2_X1": "!(A & B)",
    "NOR2_X1": "!(A | B)"
}


def extract_liberty_functions():
    text = LIBERTY_FILE.read_text()
    functions = {}

    cell_pattern = (
        r"cell\s*\(\s*(\w+)\s*\)\s*\{(.*?)"
        r"(?=\n\s*cell\s*\(|\n\})"
    )

    for match in re.finditer(cell_pattern, text, re.S):
        cell_name = match.group(1)
        body = match.group(2)

        function_match = re.search(
            r'function\s*:\s*"([^"]+)"\s*;',
            body
        )

        if function_match:
            functions[cell_name] = function_match.group(1).strip()

    return functions


def extract_verilog_logic():
    text = VERILOG_FILE.read_text()
    logic = {}

    patterns = {
        "INV_X1": r"module\s+INV_X1\b.*?assign\s+Y\s*=\s*(.*?)\s*;",
        "NAND2_X1": r"module\s+NAND2_X1\b.*?assign\s+Y\s*=\s*(.*?)\s*;",
        "NOR2_X1": r"module\s+NOR2_X1\b.*?assign\s+Y\s*=\s*(.*?)\s*;"
    }

    for cell_name, pattern in patterns.items():
        match = re.search(pattern, text, re.S)

        if match:
            logic[cell_name] = match.group(1).strip()

    return logic


def normalize(expression):
    expression = expression.replace(" ", "")
    expression = expression.replace("~", "!")
    return expression


def main():
    liberty = extract_liberty_functions()
    verilog = extract_verilog_logic()

    passed = 0
    failed = 0

    print("\n========== BOOLEAN FUNCTION VALIDATION ==========")

    for cell_name, expected in EXPECTED_FUNCTIONS.items():
        print(f"\nChecking cell: {cell_name}")

        if cell_name not in liberty:
            print("FAIL: Function missing in Liberty")
            failed += 1
            continue

        if cell_name not in verilog:
            print("FAIL: Verilog implementation missing")
            failed += 1
            continue

        liberty_function = normalize(liberty[cell_name])
        verilog_function = normalize(verilog[cell_name])
        expected_function = normalize(expected)

        print(f"Liberty function : {liberty[cell_name]}")
        print(f"Verilog logic    : {verilog[cell_name]}")

        if liberty_function != expected_function:
            print("FAIL: Liberty function does not match expected function")
            failed += 1
            continue

        if verilog_function != expected_function:
            print("FAIL: Verilog logic does not match expected function")
            failed += 1
            continue

        print("PASS: Liberty function is correct")
        print("PASS: Verilog logic is correct")
        passed += 2

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Passed checks: {passed}")
    print(f"Failed checks: {failed}")

    if failed == 0:
        print("RESULT: ALL BOOLEAN CHECKS PASSED")
    else:
        print("RESULT: BOOLEAN VALIDATION ERRORS DETECTED")


if __name__ == "__main__":
    main()
