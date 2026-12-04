import re
import math
from pathlib import Path

LIBERTY_FILE = Path("liberty_files/standard_cells.lib")


def extract_blocks(text, pattern):
    """Extract brace-delimited blocks using nested brace matching."""
    blocks = []

    for match in re.finditer(pattern, text, re.S):
        opening = text.find("{", match.start(), match.end())

        if opening == -1:
            continue

        depth = 0

        for i in range(opening, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1

                if depth == 0:
                    blocks.append(text[opening + 1:i])
                    break

    return blocks


def extract_named_blocks(text, pattern):
    """Extract named Liberty blocks."""
    result = {}

    for match in re.finditer(pattern, text, re.S):
        name = match.group(1)
        opening = text.find("{", match.start(), match.end())

        if opening == -1:
            continue

        depth = 0

        for i in range(opening, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1

                if depth == 0:
                    result[name] = text[opening + 1:i]
                    break

    return result


def extract_cells(text):
    """Extract all Liberty cell definitions."""
    return extract_named_blocks(
        text,
        r"\bcell\s*\(\s*([A-Za-z0-9_]+)\s*\)\s*\{"
    )


def extract_templates(text):
    """Extract lookup-table templates."""
    return extract_named_blocks(
        text,
        r"\blu_table_template\s*\(\s*([A-Za-z0-9_]+)\s*\)\s*\{"
    )


def extract_pins(cell_body):
    """Extract Liberty pin names and directions."""
    pins = {}

    pattern = r"\bpin\s*\(\s*([A-Za-z0-9_]+)\s*\)\s*\{"

    pin_blocks = extract_named_blocks(cell_body, pattern)

    for pin_name, pin_body in pin_blocks.items():

        direction = re.search(
            r"\bdirection\s*:\s*(input|output|inout)\s*;",
            pin_body,
            re.I
        )

        pins[pin_name] = (
            direction.group(1).lower()
            if direction else None
        )

    return pins


def parse_index(text, index_name):
    """Parse numeric index values, including quoted Liberty values."""

    match = re.search(
        rf"\b{index_name}\s*\(\s*([^)]*)\s*\)\s*;",
        text,
        re.S
    )

    if not match:
        return None

    values = re.findall(
        r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?",
        match.group(1)
    )

    try:
        return [float(value) for value in values]
    except ValueError:
        return None


def parse_values(table):
    """Parse a two-dimensional timing values matrix."""

    match = re.search(
        r"\bvalues\s*\((.*?)\)\s*;",
        table,
        re.S
    )

    if not match:
        return None

    rows = re.findall(r'"([^"]*)"', match.group(1))

    if not rows:
        return None

    try:
        matrix = []

        for row in rows:
            values = [
                float(value.strip())
                for value in row.split(",")
                if value.strip()
            ]

            matrix.append(values)

        return matrix

    except ValueError:
        return None


def validate_index(index, index_name, table_name):
    """Validate index presence, numerical values and ordering."""

    if index is None:
        print(
            f"  FAIL: {table_name} {index_name} missing or invalid"
        )
        return False

    if not index:
        print(f"  FAIL: {table_name} {index_name} is empty")
        return False

    if not all(math.isfinite(value) for value in index):
        print(
            f"  FAIL: {table_name} {index_name} "
            "contains non-finite values"
        )
        return False

    if any(value <= 0 for value in index):
        print(
            f"  FAIL: {table_name} {index_name} "
            "contains non-positive values"
        )
        return False

    if any(
        index[i] >= index[i + 1]
        for i in range(len(index) - 1)
    ):
        print(
            f"  FAIL: {table_name} {index_name} "
            "is not strictly increasing"
        )
        return False

    return True


def resolve_indices(table, template_name, templates):
    """Resolve indices from the table or its referenced template."""

    index1 = parse_index(table, "index_1")
    index2 = parse_index(table, "index_2")

    template = templates.get(template_name)

    if template:
        if index1 is None:
            index1 = parse_index(template, "index_1")

        if index2 is None:
            index2 = parse_index(template, "index_2")

    return index1, index2


def validate_table(
    table,
    table_name,
    template_name,
    templates
):
    """Validate one cell_rise or cell_fall timing table."""

    index1, index2 = resolve_indices(
        table,
        template_name,
        templates
    )

    values = parse_values(table)

    valid = True

    if not validate_index(index1, "index_1", table_name):
        valid = False

    if not validate_index(index2, "index_2", table_name):
        valid = False

    if values is None:
        print(
            f"  FAIL: {table_name} values missing or malformed"
        )
        return False

    if not values or any(not row for row in values):
        print(f"  FAIL: {table_name} contains an empty row")
        return False

    if not all(
        math.isfinite(value)
        for row in values
        for value in row
    ):
        print(
            f"  FAIL: {table_name} contains non-finite values"
        )
        valid = False

    if any(
        value < 0
        for row in values
        for value in row
    ):
        print(f"  FAIL: Negative delay in {table_name}")
        valid = False

    if index1 is not None and len(values) != len(index1):
        print(
            f"  FAIL: {table_name} row count "
            "does not match index_1"
        )
        valid = False

    if index2 is not None and any(
        len(row) != len(index2)
        for row in values
    ):
        print(
            f"  FAIL: {table_name} column count "
            "does not match index_2"
        )
        valid = False

    if valid:
        print(
            f"  PASS: {table_name} table valid "
            f"({len(values)} x {len(values[0])})"
        )

    return valid


def validate(library_file=LIBERTY_FILE):

    library_file = Path(library_file)

    if not library_file.exists():
        print(
            f"ERROR: Liberty file not found: {library_file}"
        )
        return False

    text = library_file.read_text()

    passed = 0
    failed = 0

    print("\n========== TIMING TABLE VALIDATION ==========")

    templates = extract_templates(text)
    cells = extract_cells(text)

    if not cells:
        print("FAIL: No Liberty cells found")
        return False

    print(f"Templates found: {len(templates)}")
    print(f"Cells found: {len(cells)}")

    for cell_name, cell_body in cells.items():

        print(f"\nChecking cell: {cell_name}")

        pins = extract_pins(cell_body)

        timing_pattern = r"\btiming\s*\([^)]*\)\s*\{"

        timing_blocks = extract_blocks(
            cell_body,
            timing_pattern
        )

        if not timing_blocks:
            print("FAIL: No timing block found")
            failed += 1
            continue

        for number, timing_body in enumerate(
            timing_blocks,
            start=1
        ):

            print(f"  Timing group {number}")

            related_pin = re.search(
                r'\brelated_pin\s*:\s*"([^"]+)"\s*;',
                timing_body
            )

            if not related_pin:
                print("  FAIL: related_pin missing")
                failed += 1

            else:
                pin_name = related_pin.group(1)

                if pin_name not in pins:
                    print(
                        f"  FAIL: related_pin {pin_name} "
                        "not found in cell"
                    )
                    failed += 1

                elif pins[pin_name] != "input":
                    print(
                        f"  FAIL: related_pin {pin_name} "
                        "is not an input pin"
                    )
                    failed += 1

                else:
                    print(
                        f"  PASS: related_pin = {pin_name}"
                    )
                    passed += 1

            for table_name in ("cell_rise", "cell_fall"):

                pattern = (
                    rf"\b{table_name}\s*"
                    rf"\(\s*([A-Za-z0-9_]+)\s*\)\s*\{{"
                )

                matches = list(
                    re.finditer(pattern, timing_body, re.S)
                )

                tables = extract_blocks(
                    timing_body,
                    pattern
                )

                if not tables:
                    print(
                        f"  FAIL: {table_name} table missing"
                    )
                    failed += 1
                    continue

                for table_number, table in enumerate(
                    tables,
                    start=1
                ):

                    template_name = (
                        matches[table_number - 1].group(1)
                        if table_number <= len(matches)
                        else ""
                    )

                    if (
                        template_name
                        and template_name not in templates
                    ):
                        print(
                            f"  FAIL: Template "
                            f"{template_name} not defined"
                        )
                        failed += 1
                        continue

                    if validate_table(
                        table,
                        table_name,
                        template_name,
                        templates
                    ):
                        passed += 1
                    else:
                        failed += 1

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Passed checks: {passed}")
    print(f"Failed checks: {failed}")

    if failed == 0:
        print("RESULT: ALL TIMING TABLE CHECKS PASSED")
    else:
        print("RESULT: TIMING TABLE ERRORS DETECTED")

    return failed == 0


if __name__ == "__main__":

    success = validate()

    if not success:
        raise SystemExit(1)
