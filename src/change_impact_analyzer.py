
from dataclasses import dataclass, asdict
from typing import Optional


TIMING_ATTRIBUTES = (
    "cell_rise",
    "cell_fall",
    "rise_transition",
    "fall_transition",
)

TIMING_WARNING_THRESHOLD = 5.0


@dataclass
class LibraryChange:
    code: str
    cell: str
    change_type: str
    severity: str
    old_value: Optional[object]
    new_value: Optional[object]
    message: str
    pin: Optional[str] = None
    timing_attribute: Optional[str] = None
    percentage_change: Optional[float] = None

    def to_dict(self):
        return asdict(self)


class ChangeImpactAnalyzer:

    def __init__(self):
        self.changes = []

    def add_change(
        self,
        code,
        cell,
        change_type,
        severity,
        old_value,
        new_value,
        message,
        pin=None,
        timing_attribute=None,
        percentage_change=None
    ):
        self.changes.append(
            LibraryChange(
                code=code,
                cell=cell,
                change_type=change_type,
                severity=severity,
                old_value=old_value,
                new_value=new_value,
                message=message,
                pin=pin,
                timing_attribute=timing_attribute,
                percentage_change=percentage_change
            )
        )

    # --------------------------------------------------------
    # TIMING CHANGE ANALYSIS
    # --------------------------------------------------------

    def analyze_timing(
        self,
        cell,
        pin,
        old_groups,
        new_groups
    ):

        if len(old_groups) != len(new_groups):

            self.add_change(
                "TIMING-GROUP-COUNT",
                cell,
                "TIMING_GROUP_COUNT_CHANGED",
                "ERROR",
                len(old_groups),
                len(new_groups),
                f"Timing group count changed for {cell}.{pin}",
                pin=pin
            )

            return

        for group_index, (old_group, new_group) in enumerate(
            zip(old_groups, new_groups),
            start=1
        ):

            for attribute in TIMING_ATTRIBUTES:

                old_values = old_group.get(attribute)
                new_values = new_group.get(attribute)

                # Both versions have no corresponding timing table.
                if old_values is None and new_values is None:
                    continue

                # A timing table is missing in one version.
                if old_values is None or new_values is None:

                    self.add_change(
                        f"TIMING-MISSING-{attribute.upper()}-{pin}-G{group_index}",
                        cell,
                        "TIMING_TABLE_MISSING",
                        "ERROR",
                        old_values,
                        new_values,
                        f"{attribute} missing in one version "
                        f"for {cell}.{pin}, group {group_index}",
                        pin=pin,
                        timing_attribute=attribute
                    )

                    continue

                # Table dimensions must match for point comparison.
                if len(old_values) != len(new_values):

                    self.add_change(
                        f"TIMING-DIMENSION-{attribute.upper()}-{pin}-G{group_index}",
                        cell,
                        "TIMING_TABLE_DIMENSION_CHANGED",
                        "ERROR",
                        len(old_values),
                        len(new_values),
                        f"{attribute} dimensions changed for "
                        f"{cell}.{pin}, group {group_index}",
                        pin=pin,
                        timing_attribute=attribute
                    )

                    continue

                # Validate numerical values.
                if any(
                    value < 0
                    for value in old_values + new_values
                ):

                    self.add_change(
                        f"TIMING-INVALID-{attribute.upper()}-{pin}-G{group_index}",
                        cell,
                        "INVALID_TIMING_VALUE",
                        "ERROR",
                        old_values,
                        new_values,
                        f"Negative timing value found in "
                        f"{cell}.{pin}, {attribute}",
                        pin=pin,
                        timing_attribute=attribute
                    )

                    continue

                changed = False
                significant_increase = False
                significant_decrease = False

                maximum_increase = 0.0
                maximum_decrease = 0.0
                percentage_changes = []

                for old_value, new_value in zip(
                    old_values,
                    new_values
                ):

                    if old_value == new_value:
                        continue

                    changed = True

                    # Percentage change is undefined when old value is zero.
                    if old_value == 0:
                        if new_value > 0:
                            significant_increase = True
                        elif new_value < 0:
                            significant_decrease = True

                        continue

                    percentage = (
                        (new_value - old_value) / abs(old_value)
                    ) * 100

                    percentage_changes.append(percentage)

                    if percentage >= TIMING_WARNING_THRESHOLD:

                        significant_increase = True
                        maximum_increase = max(
                            maximum_increase,
                            percentage
                        )

                    elif percentage <= -TIMING_WARNING_THRESHOLD:

                        significant_decrease = True
                        maximum_decrease = max(
                            maximum_decrease,
                            abs(percentage)
                        )

                if not changed:
                    continue

                # Select the largest absolute percentage change.
                percentage_change = (
                    max(percentage_changes, key=abs)
                    if percentage_changes
                    else None
                )

                # Increases in delay or transition are potential
                # timing regressions and require manual review.
                if significant_increase:

                    severity = "WARNING"

                    message = (
                        f"{attribute} increased by up to "
                        f"{maximum_increase:.2f}% in "
                        f"{cell}.{pin}, group {group_index}"
                    )

                # A significant decrease is reported as INFO.
                elif significant_decrease:

                    severity = "INFO"

                    message = (
                        f"{attribute} decreased by up to "
                        f"{maximum_decrease:.2f}% in "
                        f"{cell}.{pin}, group {group_index}"
                    )

                else:

                    severity = "INFO"

                    message = (
                        f"{attribute} changed below the "
                        f"{TIMING_WARNING_THRESHOLD}% warning "
                        f"threshold in {cell}.{pin}"
                    )

                self.add_change(
                    f"TIMING-{attribute.upper()}-{pin}-G{group_index}",
                    cell,
                    f"{attribute.upper()}_CHANGED",
                    severity,
                    old_values,
                    new_values,
                    message,
                    pin=pin,
                    timing_attribute=attribute,
                    percentage_change=percentage_change
                )

    # --------------------------------------------------------
    # MAIN LIBRARY CHANGE ANALYSIS
    # --------------------------------------------------------

    def analyze(self, old_library, new_library):

        self.changes = []

        old_cells = set(old_library)
        new_cells = set(new_library)

        # Detect added cells.
        for cell in sorted(new_cells - old_cells):

            self.add_change(
                "CELL-ADD",
                cell,
                "CELL_ADDED",
                "INFO",
                None,
                cell,
                f"New cell {cell} added"
            )

        # Detect removed cells.
        for cell in sorted(old_cells - new_cells):

            self.add_change(
                "CELL-REMOVE",
                cell,
                "CELL_REMOVED",
                "ERROR",
                cell,
                None,
                f"Cell {cell} removed"
            )

        # Compare common cells.
        for cell in sorted(old_cells & new_cells):

            old_data = old_library[cell]
            new_data = new_library[cell]

            # Area comparison.
            old_area = old_data["area"]
            new_area = new_data["area"]

            if old_area != new_area:

                self.add_change(
                    "AREA-CHANGE",
                    cell,
                    "AREA_CHANGED",
                    "WARNING",
                    old_area,
                    new_area,
                    f"Area changed from {old_area} to {new_area}"
                )

            old_pins = old_data["pins"]
            new_pins = new_data["pins"]

            # Removed pins.
            for pin in sorted(set(old_pins) - set(new_pins)):

                self.add_change(
                    "PIN-REMOVE",
                    cell,
                    "PIN_REMOVED",
                    "ERROR",
                    pin,
                    None,
                    f"Pin {pin} removed from {cell}"
                )

            # Added pins.
            for pin in sorted(set(new_pins) - set(old_pins)):

                self.add_change(
                    "PIN-ADD",
                    cell,
                    "PIN_ADDED",
                    "ERROR",
                    None,
                    pin,
                    f"Pin {pin} added to {cell}"
                )

            # Compare common pins.
            for pin in sorted(set(old_pins) & set(new_pins)):

                old_pin = old_pins[pin]
                new_pin = new_pins[pin]

                # Pin direction.
                if old_pin["direction"] != new_pin["direction"]:

                    self.add_change(
                        "PIN-DIRECTION",
                        cell,
                        "PIN_DIRECTION_CHANGED",
                        "ERROR",
                        old_pin["direction"],
                        new_pin["direction"],
                        f"Direction changed for {cell}.{pin}"
                    )

                # Boolean function.
                if old_pin["function"] != new_pin["function"]:

                    self.add_change(
                        "BOOLEAN-FUNCTION",
                        cell,
                        "BOOLEAN_FUNCTION_CHANGED",
                        "ERROR",
                        old_pin["function"],
                        new_pin["function"],
                        f"Function changed for {cell}.{pin}"
                    )

                # Timing analysis.
                self.analyze_timing(
                    cell,
                    pin,
                    old_pin.get("timing", []),
                    new_pin.get("timing", [])
                )

        return self.changes

    # --------------------------------------------------------
    # CHANGE SUMMARY
    # --------------------------------------------------------

    def summary(self):

        counts = {
            "INFO": 0,
            "WARNING": 0,
            "ERROR": 0
        }

        for change in self.changes:
            counts[change.severity] += 1

        return {
            "total_changes": len(self.changes),
            "severity_counts": counts
        }

