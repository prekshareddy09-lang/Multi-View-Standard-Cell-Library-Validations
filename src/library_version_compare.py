
import re
from pathlib import Path

OLD_FILE = Path("liberty_files/release_v1.lib")
NEW_FILE = Path("liberty_files/release_v2.lib")

TIMING_ATTRIBUTES = (
    "cell_rise",
    "cell_fall",
    "rise_transition",
    "fall_transition",
)

TIMING_WARNING_THRESHOLD = 5.0


def extract_blocks(text, pattern):
    """Extract named or unnamed nested Liberty blocks."""
    result = {}

    for match in re.finditer(pattern, text):
        # Some blocks, such as timing(), have no captured name.
        name = (
            match.group(1)
            if match.lastindex
            else f"__block_{len(result)}"
        )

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


def extract_timing_values(block):
    """Extract numerical values from a Liberty lookup table."""

    values_match = re.search(
        r"\bvalues\s*\(\s*(.*?)\s*\)\s*;",
        block,
        re.S
    )

    if not values_match:
        return None

    raw_values = values_match.group(1)

    quoted_values = re.findall(r'"([^"]*)"', raw_values)

    if not quoted_values:
        return None

    values = []

    try:
        for quoted in quoted_values:
            for item in quoted.split(","):
                item = item.strip()

                if item:
                    values.append(float(item))

    except ValueError:
        return None

    return values if values else None


def parse_timing_groups(pin_body):
    """Extract timing tables from a Liberty pin."""

    timing_groups = extract_blocks(
        pin_body,
        r"\btiming\s*\(\s*[^)]*\s*\)\s*\{"
    )

    result = []

    for timing_body in timing_groups.values():

        table_blocks = extract_blocks(
            timing_body,
            r"\b(cell_rise|cell_fall|rise_transition|fall_transition)"
            r"\s*\(\s*[^)]*\s*\)\s*\{"
        )

        group = {}

        for attribute in TIMING_ATTRIBUTES:

            if attribute in table_blocks:
                group[attribute] = extract_timing_values(
                    table_blocks[attribute]
                )
            else:
                group[attribute] = None

        result.append(group)

    return result


def parse_library(file_path):
    """Parse cell area, pins and timing tables from a Liberty file."""

    text = file_path.read_text(encoding="utf-8")

    cells = extract_blocks(
        text,
        r"\bcell\s*\(\s*([A-Za-z0-9_]+)\s*\)\s*\{"
    )

    library_data = {}

    for cell_name, body in cells.items():

        area_match = re.search(
            r"\barea\s*:\s*([-+]?\d*\.?\d+)\s*;",
            body
        )

        area = float(area_match.group(1)) if area_match else None

        pins = extract_blocks(
            body,
            r"\bpin\s*\(\s*([A-Za-z0-9_]+)\s*\)\s*\{"
        )

        pin_data = {}

        for pin_name, pin_body in pins.items():

            direction_match = re.search(
                r"\bdirection\s*:\s*(input|output|inout)\s*;",
                pin_body,
                re.I
            )

            function_match = re.search(
                r'\bfunction\s*:\s*"([^"]+)"\s*;',
                pin_body
            )

            pin_data[pin_name] = {
                "direction": (
                    direction_match.group(1).lower()
                    if direction_match else None
                ),
                "function": (
                    function_match.group(1)
                    if function_match else None
                ),
                "timing": parse_timing_groups(pin_body)
            }

        library_data[cell_name] = {
            "area": area,
            "pins": pin_data
        }

    return library_data


def compare_timing_values(
    cell,
    pin,
    group_index,
    attribute,
    old_values,
    new_values
):
    """Compare timing values and calculate percentage changes."""

    unchanged = 0
    warnings = 0
    errors = 0

    if old_values is None and new_values is None:
        return unchanged, warnings, errors

    if old_values is None or new_values is None:

        print(
            f"TIMING ERROR: {cell}/{pin}, group {group_index}: "
            f"{attribute} missing in one library version"
        )

        return unchanged, warnings, 1

    if len(old_values) != len(new_values):

        print(
            f"TIMING ERROR: {cell}/{pin}, group {group_index}: "
            f"{attribute} dimensions changed "
            f"({len(old_values)} -> {len(new_values)})"
        )

        return unchanged, warnings, 1

    for index, (old_value, new_value) in enumerate(
        zip(old_values, new_values)
    ):

        if old_value < 0 or new_value < 0:

            print(
                f"TIMING ERROR: {cell}/{pin}, group {group_index}: "
                f"{attribute}[{index}] contains negative value"
            )

            errors += 1
            continue

        if old_value == 0:

            if new_value != 0:

                print(
                    f"TIMING WARNING: {cell}/{pin}, "
                    f"group {group_index}: "
                    f"{attribute}[{index}] "
                    f"{old_value} -> {new_value}"
                )

                warnings += 1

            else:
                unchanged += 1

            continue

        percentage = (
            (new_value - old_value) / abs(old_value)
        ) * 100

        if abs(percentage) >= TIMING_WARNING_THRESHOLD:

            print(
                f"TIMING WARNING: {cell}/{pin}, "
                f"group {group_index}: "
                f"{attribute}[{index}] "
                f"{old_value} -> {new_value} "
                f"({percentage:+.2f}%)"
            )

            warnings += 1

        else:
            unchanged += 1

    return unchanged, warnings, errors


def compare_libraries(old, new):

    passed = 0
    changes = 0
    timing_warnings = 0
    timing_errors = 0

    old_cells = set(old)
    new_cells = set(new)

    print("\n========== LIBRARY VERSION COMPARISON ==========")

    added = sorted(new_cells - old_cells)
    removed = sorted(old_cells - new_cells)

    print("\nNEW CELLS:")

    if added:
        for cell in added:
            print(f"ADDED: {cell}")
            changes += 1
    else:
        print("None")

    print("\nREMOVED CELLS:")

    if removed:
        for cell in removed:
            print(f"REMOVED: {cell}")
            changes += 1
    else:
        print("None")

    for cell in sorted(old_cells & new_cells):

        print(f"\nChecking cell: {cell}")

        old_area = old[cell]["area"]
        new_area = new[cell]["area"]

        if old_area != new_area:

            print(f"AREA CHANGED: {old_area} -> {new_area}")
            changes += 1

        else:
            print(f"PASS: Area unchanged ({old_area})")
            passed += 1

        old_pins = old[cell]["pins"]
        new_pins = new[cell]["pins"]

        for pin in sorted(set(old_pins) - set(new_pins)):
            print(f"PIN REMOVED: {pin}")
            changes += 1

        for pin in sorted(set(new_pins) - set(old_pins)):
            print(f"PIN ADDED: {pin}")
            changes += 1

        for pin in sorted(set(old_pins) & set(new_pins)):

            old_direction = old_pins[pin]["direction"]
            new_direction = new_pins[pin]["direction"]

            if old_direction != new_direction:

                print(
                    f"DIRECTION CHANGED: {pin}: "
                    f"{old_direction} -> {new_direction}"
                )

                changes += 1

            else:
                passed += 1

            old_function = old_pins[pin]["function"]
            new_function = new_pins[pin]["function"]

            if old_function != new_function:

                print(
                    f"FUNCTION CHANGED: {pin}: "
                    f"{old_function} -> {new_function}"
                )

                changes += 1

            else:
                passed += 1

            old_timing = old_pins[pin]["timing"]
            new_timing = new_pins[pin]["timing"]

            if len(old_timing) != len(new_timing):

                print(
                    f"TIMING ERROR: {cell}/{pin}: "
                    f"timing group count changed "
                    f"({len(old_timing)} -> {len(new_timing)})"
                )

                timing_errors += 1
                continue

            for group_index, (old_group, new_group) in enumerate(
                zip(old_timing, new_timing),
                start=1
            ):

                for attribute in TIMING_ATTRIBUTES:

                    unchanged, warnings, errors = compare_timing_values(
                        cell,
                        pin,
                        group_index,
                        attribute,
                        old_group[attribute],
                        new_group[attribute]
                    )

                    passed += unchanged
                    timing_warnings += warnings
                    timing_errors += errors

    print("\n========== COMPARISON SUMMARY ==========")
    print(f"Unchanged checks: {passed}")
    print(f"Detected changes: {changes}")
    print(f"Timing warnings: {timing_warnings}")
    print(f"Timing errors: {timing_errors}")

    if changes == 0 and timing_warnings == 0 and timing_errors == 0:

        print("RESULT: LIBRARIES IDENTICAL")

    else:

        print("RESULT: LIBRARY DIFFERENCES DETECTED")


def main():

    if not OLD_FILE.exists() or not NEW_FILE.exists():

        print("ERROR: Library version file not found")
        return

    old = parse_library(OLD_FILE)
    new = parse_library(NEW_FILE)

    if not old or not new:

        print("ERROR: No cells could be parsed")
        return

    print(f"Old library cells: {len(old)}")
    print(f"New library cells: {len(new)}")

    compare_libraries(old, new)


if __name__ == "__main__":
    main()

