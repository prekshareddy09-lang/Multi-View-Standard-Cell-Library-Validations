
#!/bin/bash

# ============================================================
# STANDARD CELL LIBRARY VALIDATION FRAMEWORK
# Master Validation Runner - 13 Stages
# ============================================================

cd "$(dirname "$0")/.." || exit 1

# Activate virtual environment
if [ -f ".venv/bin/activate" ]; then
    source ".venv/bin/activate"
elif [ -f "venv/bin/activate" ]; then
    source "venv/bin/activate"
else
    echo "ERROR: Virtual environment not found."
    exit 1
fi

mkdir -p reports

REPORT="reports/validation_report.txt"
CSV="reports/validation_report.csv"
TEMP=$(mktemp)

TOTAL_STAGES=13
PASSED_STAGES=0
FAILED_STAGES=0

# Initialize reports
echo "Stage,Validation,Status" > "$CSV"

{
    echo "STANDARD CELL LIBRARY VALIDATION REPORT"
    echo "Date: $(date)"
    echo "========================================"
    echo
} > "$REPORT"

# ------------------------------------------------------------
# COMMON STAGE EXECUTION FUNCTION
# ------------------------------------------------------------

run_stage() {

    local number="$1"
    local name="$2"

    shift 2

    echo
    echo "================================================"
    echo "STAGE $number: $name"
    echo "================================================"

    "$@" 2>&1 | tee "$TEMP"

    local command_status=${PIPESTATUS[0]}

    cat "$TEMP" >> "$REPORT"

    local status="PASS"

    if [ "$command_status" -ne 0 ] ||
       grep -qE '(^FAIL:|FAILED|ERROR:|ERROR )' "$TEMP"; then

        status="FAIL"
        FAILED_STAGES=$((FAILED_STAGES + 1))

    else

        PASSED_STAGES=$((PASSED_STAGES + 1))

    fi

    echo "$number,\"$name\",$status" >> "$CSV"

    echo
    echo "Stage $number Result: $status"
}

# ============================================================
# CORE VALIDATION STAGES
# ============================================================

# Stage 1: Library Parser
run_stage 1 "Library Parser" \
    python src/library_parser.py

# Stage 2: Cell Validation
run_stage 2 "Cell Validation" \
    python src/validate_cells.py

# Stage 3: Cross-View Validation
run_stage 3 "Cross-View Validation" \
    python src/cross_view_validation.py

# Stage 4: Area Validation
run_stage 4 "Area Validation" \
    python src/area_validation.py

# Stage 5: Boolean Function Validation
run_stage 5 "Boolean Function Validation" \
    python src/boolean_validation.py

# Stage 6: Pin Validation
run_stage 6 "Pin Validation" \
    python src/pin_validation.py

# Stage 7: Timing and Power Validation
run_stage 7 "Timing and Power Validation" \
    python src/timing_power_validation.py

# Stage 8: Timing Table Validation
run_stage 8 "Timing Table Validation" \
    python src/timing_table_validation.py

# Stage 9: Library Version Comparison
run_stage 9 "Library Version Comparison" \
    python src/library_version_compare.py

# ==========================================AUTOMATED TESTING STAGES
# ============================================================

# Stage 10: Complete Regression Test Suite
run_stage 10 "Complete Regression Test Suite" \
    python -m pytest -v

# Stage 11: Fault Injection Tests
run_stage 11 "Fault Injection Tests" \
    python -m pytest -v tests/test_fault_injection.py

# Stage 12: Structured Release Report Tests
run_stage 12 "Release Report Tests" \
    python -m pytest -v tests/test_release_report.py

# Stage 13: Release Policy Tests
run_stage 13 "Release Policy Tests" \
    python -m pytest -v tests/test_release_policy.py


# ============================================================
# STRUCTURED JSON RELEASE REPORT
# ============================================================

echo
echo "================================================"
echo "GENERATING STRUCTURED RELEASE REPORT"
echo "================================================"

if python -m src.release_report; then

    echo "Structured release report generated successfully."

else

    echo "Structured release report generation failed."
    FAILED_STAGES=$((FAILED_STAGES + 1))

fi

# ============================================================
# HTML REPORT GENERATION
# ============================================================

echo
echo "================================================"
echo "GENERATING HTML REPORT"
echo "================================================"

if python -m src.html_report; then

    echo "HTML report generated successfully."

else

    echo "HTML report generation failed."
    FAILED_STAGES=$((FAILED_STAGES + 1))

fi

# ============================================================
# FINAL SUMMARY
# ============================================================

rm -f "$TEMP"

echo
echo "================================================"
echo "FINAL VALIDATION SUMMARY"
echo "================================================"

echo "Total Stages : $TOTAL_STAGES"
echo "Passed       : $PASSED_STAGES"
echo "Failed       : $FAILED_STAGES"

echo
echo "CSV Report   : $CSV"
echo "Text Report  : $REPORT"
echo "HTML Report  : reports/"
echo "JSON Report  : reports/structured_validation_report.json"

echo
echo "CSV STAGE SUMMARY"
echo "-----------------"

column -t -s, "$CSV"

echo
echo "================================================"

if [ "$FAILED_STAGES" -eq 0 ]; then

    echo "OVERALL VALIDATION RUNNER RESULT: PASS"

else

    echo "OVERALL VALIDATION RUNNER RESULT: FAIL"

fi

echo "================================================"

if [ "$FAILED_STAGES" -eq 0 ]; then
    exit 0
else
    exit 1
fi

