import re
from pathlib import Path

LIBERTY_FILE = Path("liberty_files/standard_cells.lib")
LEF_FILE = Path("lef_files/standard_cells.lef")
VERILOG_FILE = Path("verilog_files/standard_cells.v")


def extract_balanced_block(text, opening):
    depth = 0

    for i in range(opening, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[opening + 1:i]

    return ""


def extract_liberty():
    text = LIBERTY_FILE.read_text()
    cells = {}

    for match in re.finditer(
        r"\bcell\s*\(\s*(\w+)\s*\)\s*\{", text
    ):
        cell = match.group(1)
        body = extract_balanced_block(text, match.end() - 1)
        pins = {}

        for pm in re.finditer(
            r"\bpin\s*\(\s*(\w+)\s*\)\s*\{", body
        ):
            pin = pm.group(1)
            pbody = extract_balanced_block(body, pm.end() - 1)

            dm = re.search(
                r"\bdirection\s*:\s*(input|output|inout)\s*;",
                pbody, re.I
            )

            direction = dm.group(1).lower() if dm else None
            pins.setdefault(pin, []).append(direction)

        cells[cell] = pins

    return cells


def extract_lef():
    text = LEF_FILE.read_text()
    cells = {}

    for match in re.finditer(r"\bMACRO\s+(\w+)\b", text):
        cell = match.group(1)
        remaining = text[match.end():]

        end = re.search(
            rf"\bEND\s+{re.escape(cell)}\b", remaining
        )

        if not end:
            continue

        body = remaining[:end.start()]
        pins = {}

        for pm in re.finditer(
            r"\bPIN\s+(\w+)\b(.*?)\bEND\s+\1\b",
            body, re.S
        ):
            pin = pm.group(1)
            pbody = pm.group(2)

            dm = re.search(
                r"\bDIRECTION\s+(INPUT|OUTPUT|INOUT)\s*;",
                pbody, re.I
            )

            direction = dm.group(1).lower() if dm else None
            pins.setdefault(pin, []).append(direction)

        cells[cell] = pins

    return cells


def extract_verilog():
    text = VERILOG_FILE.read_text()
    cells = {}

    pattern = (
        r"\bmodule\s+(\w+)\s*\((.*?)\)\s*;"
        r"(.*?)\bendmodule\b"
    )

    for match in re.finditer(pattern, text, re.S):
        cell = match.group(1)
        header = match.group(2)
        body = match.group(3)
        pins = {}

        # ANSI-style declarations: input A, output Y
        for item in header.split(","):
            item = item.strip()

            dm = re.match(
                r"^(input|output|inout)\b\s*(.*)$",
                item, re.I
            )

            if not dm:
                continue

            direction = dm.group(1).lower()
            names = dm.group(2)

            names = re.sub(
                r"\b(wire|reg|logic|signed|unsigned)\b",
                "", names
            )
            names = re.sub(r"\[[^\]]+\]", "", names)

            for name in names.split(","):
                name = name.strip()

                if re.fullmatch(r"[A-Za-z_]\w*", name):
                    pins.setdefault(name, []).append(direction)

        # Non-ANSI declarations inside the module body
        if not pins:
            for dm in re.finditer(
                r"\b(input|output|inout)\b\s+([^;]+);",
                body, re.I
            ):
                direction = dm.group(1).lower()
                names = re.sub(
                    r"\[[^\]]+\]", "", dm.group(2)
                )

                for name in names.split(","):
                    name = name.strip()

                    if re.fullmatch(r"[A-Za-z_]\w*", name):
                        pins.setdefault(name, []).append(direction)

        cells[cell] = pins

    return cells


def validate():
    liberty = extract_liberty()
    lef = extract_lef()
    verilog = extract_verilog()

    views = {
        "Liberty": liberty,
        "LEF": lef,
        "Verilog": verilog
    }

    passed = 0
    failed = 0

    print("\n========== PIN CONSISTENCY VALIDATION ==========")

    all_cells = sorted(
        set(liberty) | set(lef) | set(verilog)
    )

    for cell in all_cells:
        print(f"\nChecking cell: {cell}")

        if not all(cell in view for view in views.values()):
            print("FAIL: Cell missing from a library view")
            failed += 1
            continue

        cell_failed = False

        # Check duplicate pins and missing directions
        for view_name, view in views.items():
            for pin, directions in view[cell].items():
                if len(directions) > 1:
                    print(f"FAIL: Duplicate pin {pin} in {view_name}")
                    failed += 1
                    cell_failed = True

                if not directions or directions[0] is None:
                    print(f"FAIL: Missing direction for {pin} in {view_name}")
                    failed += 1
                    cell_failed = True

        pin_sets = {
            name: set(view[cell])
            for name, view in views.items()
        }

        reference = pin_sets["Liberty"]

        for view_name, pins in pin_sets.items():
            missing = reference - pins
            extra = pins - reference

            if missing:
                print(f"FAIL: Pins missing in {view_name}: {sorted(missing)}")
                failed += 1
                cell_failed = True

            if extra:
                print(f"FAIL: Extra pins in {view_name}: {sorted(extra)}")
                failed += 1
                cell_failed = True

        common = (
            reference
            & pin_sets["LEF"]
            & pin_sets["Verilog"]
        )

        for pin in sorted(common):
            directions = {
                name: view[cell][pin][0]
                for name, view in views.items()
            }

            if len(set(directions.values())) != 1:
                print(f"FAIL: Direction mismatch for {pin}: {directions}")
                failed += 1
                cell_failed = True

        if not cell_failed:
            print("PASS: No duplicate pins")
            print("PASS: Pin names match in all views")
            print("PASS: Pin directions match")
            passed += 3

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Passed checks: {passed}")
    print(f"Failed checks: {failed}")

    if failed == 0:
        print("RESULT: ALL PIN CHECKS PASSED")
    else:
        print("RESULT: PIN VALIDATION ERRORS DETECTED")


if __name__ == "__main__":
    validate()
