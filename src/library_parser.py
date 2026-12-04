import re
from pathlib import Path


# ==========================================
# MULTI-VIEW STANDARD CELL LIBRARY PARSER
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

VERILOG_FILE = BASE_DIR / "verilog_files" / "standard_cells.v"
LIBERTY_FILE = BASE_DIR / "liberty_files" / "standard_cells.lib"
LEF_FILE = BASE_DIR / "lef_files" / "standard_cells.lef"


# ==========================================
# HELPER: EXTRACT BRACE-DELIMITED BLOCK
# ==========================================

def extract_block(text, start):
    depth = 1
    position = start

    while position < len(text) and depth > 0:
        if text[position] == "{":
            depth += 1
        elif text[position] == "}":
            depth -= 1
        position += 1

    if depth != 0:
        raise ValueError("Unmatched braces found in input file")

    return text[start:position - 1]


# ==========================================
# 1. VERILOG PARSER
# ==========================================

def parse_verilog(file_path):
    text = Path(file_path).read_text()
    cells = {}

    module_pattern = r"\bmodule\s+(\w+)\s*\((.*?)\)\s*;(.*?)\bendmodule"

    for match in re.finditer(
        module_pattern, text, re.DOTALL
    ):
        cell_name = match.group(1)
        header = match.group(2)
        body = match.group(3)

        pins = {}

        # ANSI-style port declarations
        port_pattern = (
            r"\b(input|output|inout)\b"
            r"\s+(?:wire\s+|reg\s+)?"
            r"(\w+)"
        )

        for direction, pin_name in re.findall(
            port_pattern, header + "\n" + body
        ):
            pins[pin_name] = direction.lower()

        cells[cell_name] = pins

    return cells


# ==========================================
# 2. LIBERTY PARSER
# ==========================================

def parse_liberty(file_path):
    text = Path(file_path).read_text()
    cells = {}

    cell_pattern = r"\bcell\s*\(\s*(\w+)\s*\)\s*\{"

    for match in re.finditer(cell_pattern, text):
        cell_name = match.group(1)
        body = extract_block(text, match.end())

        pins = {}

        pin_pattern = r"\bpin\s*\(\s*(\w+)\s*\)\s*\{"

        for pin_match in re.finditer(pin_pattern, body):
            pin_name = pin_match.group(1)
            pin_body = extract_block(body, pin_match.end())

            direction = re.search(
                r"\bdirection\s*:\s*(input|output|inout)\s*;",
                pin_body,
                re.IGNORECASE
            )

            if direction:
                pins[pin_name] = direction.group(1).lower()

        cells[cell_name] = pins

    return cells


# ==========================================
# 3. LEF PARSER
# ==========================================

def parse_lef(file_path):
    text = Path(file_path).read_text()
    cells = {}

    macro_pattern = (
        r"\bMACRO\s+(\w+)\b(.*?)\bEND\s+\1\b"
    )

    for match in re.finditer(
        macro_pattern, text, re.DOTALL | re.IGNORECASE
    ):
        cell_name = match.group(1)
        body = match.group(2)

        pins = {}

        pin_pattern = (
            r"\bPIN\s+(\w+)\b(.*?)\bEND\s+\1\b"
        )

        for pin_match in re.finditer(
            pin_pattern, body, re.DOTALL | re.IGNORECASE
        ):
            pin_name = pin_match.group(1)
            pin_body = pin_match.group(2)

            direction = re.search(
                r"\bDIRECTION\s+(INPUT|OUTPUT|INOUT)\s*;",
                pin_body,
                re.IGNORECASE
            )

            if direction:
                pins[pin_name] = direction.group(1).lower()

        cells[cell_name] = pins

    return cells


# ==========================================
# 4. DISPLAY RESULTS
# ==========================================

def display_cells(title, cells):
    print(f"\n========== {title} ==========")

    for cell_name, pins in sorted(cells.items()):
        print(f"\n{cell_name}")

        if not pins:
            print("  No pin information found")
            continue

        for pin_name, direction in sorted(pins.items()):
            print(f"  {pin_name}: {direction}")


# ==========================================
# 5. MAIN PROGRAM
# ==========================================

def main():

    for file_path in (
        VERILOG_FILE,
        LIBERTY_FILE,
        LEF_FILE
    ):
        if not file_path.exists():
            raise FileNotFoundError(
                f"Required file not found: {file_path}"
            )

    verilog_cells = parse_verilog(VERILOG_FILE)
    liberty_cells = parse_liberty(LIBERTY_FILE)
    lef_cells = parse_lef(LEF_FILE)

    print("\n========== CELL SUMMARY ==========")

    print("VERILOG CELLS:", sorted(verilog_cells))
    print("LIBERTY CELLS:", sorted(liberty_cells))
    print("LEF CELLS:", sorted(lef_cells))

    display_cells("VERILOG PIN DETAILS", verilog_cells)
    display_cells("LIBERTY PIN DETAILS", liberty_cells)
    display_cells("LEF PIN DETAILS", lef_cells)


if __name__ == "__main__":
    main()
