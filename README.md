# Multi-View Standard-Cell Library Validation & Release QA Automation Framework

## 1. Project Overview

The **Multi-View Standard-Cell Library Validation & Release QA Automation Framework** is a Python-based automation framework designed to validate standard-cell library data across multiple design views used in digital IC design.

Standard-cell libraries contain essential information in different formats, including Liberty (`.lib`), LEF (`.lef`), and Verilog (`.v`). Inconsistencies between these views can cause issues during synthesis, physical design, and library integration.

This framework automates library parsing, cross-view consistency checks, validation, version comparison, regression testing, and release-quality reporting.

## 2. Project Objectives

- Automate standard-cell library validation.
- Verify consistency across Liberty, LEF, and Verilog views.
- Detect missing cells, mismatched pins, and invalid library definitions.
- Validate cell area, Boolean functions, and selected timing and power attributes.
- Compare library revisions and identify changes.
- Evaluate detected changes using a configurable release policy.
- Generate structured validation and release reports.

## 3. Tools and Technologies

| Technology | Purpose |
|---|---|
| Python 3.10 | Framework implementation |
| Pytest 9.2 | Automated regression testing |
| Liberty | Timing and power library input |
| LEF | Physical library input |
| Verilog | Logical library input |
| Bash | Validation workflow automation |
| JSON | Configuration and structured reporting |
| HTML | Validation dashboard |
| CSV | Tabular validation results |
| Ubuntu Linux | Development environment |

## 4. Framework Architecture

The framework follows a modular validation workflow:

1. **Input Library Views** – Reads Verilog, Liberty, and LEF files.
2. **Library Parsing** – Extracts cell, pin, area, Boolean, and selected timing information.
3. **Validation Engine** – Performs syntax-related checks, cross-view consistency checks, and individual validation checks.
4. **Version Comparison** – Compares two library revisions and identifies changes.
5. **Change Impact Analysis** – Classifies detected changes by severity.
6. **Release Policy Engine** – Evaluates validation findings and change severity.
7. **Reporting Engine** – Generates text, CSV, JSON, and HTML reports.

## 5. Implemented Features

### Multi-View Validation
- Verilog, Liberty, and LEF input handling.
- Cross-view cell consistency checks.
- Pin-name and pin-direction consistency checks.

### Library Validation
- Cell area validation.
- Boolean function validation.
- Pin consistency validation.
- Timing and power attribute validation.
- Selected timing table validation.

### Library Version Comparison
- Cell addition and removal detection.
- Area change detection.
- Pin and Boolean-function change detection.
- Selected timing table comparison.
- Timing increase and decrease analysis.

### Release Quality Analysis
- Severity classification: INFO, WARNING, and ERROR.
- Configurable release policy.
- Blocking error and pending warning evaluation.
- Release review status generation.

### Automation and Reporting
- Bash-based master validation runner.
- Pytest regression suite.
- Fault-injection testing.
- Structured JSON reporting.
- CSV and text reports.
- HTML release dashboard.

## 6. Project Directory Structure

```text
LIBRARY_VALIDATION_FRAMEWORK/
│
├── config/
│   └── library_config.json
│
├── demo/
│   └── timing_change/
│       ├── old_demo.lib
│       └── new_demo.lib
│
├── docs/
│
├── lef_files/
│   └── standard_cells.lef
│
├── liberty_files/
│   ├── standard_cells.lib
│   ├── release_v1.lib
│   └── release_v2.lib
│
├── reports/
│   ├── structured_validation_report.json
│   ├── validation_report.csv
│   ├── validation_report.html
│   └── validation_report.txt
│
├── scripts/
│   └── run_all_validations.sh
│
├── src/
│   ├── area_validation.py
│   ├── boolean_validation.py
│   ├── change_impact_analyzer.py
│   ├── config_manager.py
│   ├── cross_view_validation.py
│   ├── html_report.py
│   ├── library_parser.py
│   ├── library_version_compare.py
│   ├── pin_validation.py
│   ├── release_policy.py
│   ├── release_report.py
│   ├── timing_power_validation.py
│   ├── timing_table_validation.py
│   ├── validate_cells.py
│   └── validation_result.py
│
├── test_data/
│   └── fault_injection/
│       └── faulty_cells.lib
│
├── tests/
│   ├── test_change_impact_analyzer.py
│   ├── test_config_manager.py
│   ├── test_fault_injection.py
│   ├── test_library_parser.py
│   ├── test_library_version.py
│   ├── test_release_policy.py
│   ├── test_release_report.py
│   └── test_validation_result.py
│
├── verilog_files/
│   └── standard_cells.v
│
├── pytest.ini
├── README.md
└── scripts/run_all_validations.sh
```

## 7. Environment Setup

### Requirements
- Ubuntu Linux
- Python 3.10 or later
- pip
- Git

### Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd LIBRARY_VALIDATION_FRAMEWORK
```

### Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### Install Dependencies

```bash
pip install pytest
```

## 8. Running the Framework

Run the complete validation workflow:

```bash
chmod +x scripts/run_all_validations.sh
./scripts/run_all_validations.sh
```

Run the regression test suite independently:

```bash
python -m pytest -v
```

Generate the structured release report:

```bash
python -m src.release_report
```

Generate the HTML dashboard:

```bash
python -m src.html_report
```

## 9. Generated Reports

The framework generates the following reports:

| Report | Description |
|---|---|
| `validation_report.txt` | Detailed validation results |
| `validation_report.csv` | Tabular validation findings |
| `structured_validation_report.json` | Structured validation and release information |
| `validation_report.html` | HTML validation dashboard |

## 10. Demonstration Results

The sample library contains three standard cells:

- INV_X1
- NAND2_X1
- NOR2_X1

The version comparison demonstration identifies an area change in NAND2_X1 between the sample library revisions.

A separate controlled timing-change demonstration modifies a `cell_rise` timing-table value for NAND2_X1 to exercise timing impact analysis.

The current regression suite contains **54 tests**, all of which passed in the latest recorded run.

The master validation runner completed all **13 stages successfully** in the latest recorded run.

The sample release policy result is:

```text
Release Status: REVIEW_REQUIRED
Approved: False
Blocking Errors: 0
Pending Warnings: 1
```

A successful validation-runner result means the automated workflow completed successfully. It does not mean the sample library has been approved for release.

## 11. Current Limitations

- The Liberty parser uses a simplified parsing approach and does not implement the complete Liberty language specification.
- Timing comparison currently focuses on selected timing attributes and extracted table values.
- Timing index grids, related-pin information, timing sense, and conditional timing arcs are not fully compared.
- GDS validation is not implemented.
- The timing-change threshold is a configurable project heuristic, not an industry signoff standard.

The framework is intended as a library validation and release QA automation prototype, not a replacement for qualified foundry or EDA signoff tools.

## 12. Future Enhancements

- Complete Liberty syntax parsing.
- Enhanced timing-table comparison, including index-grid and timing-arc metadata.
- GDS and physical-view validation.
- Additional library quality checks.
- More comprehensive reporting and release traceability.
- Integration with CI/CD workflows.

## 13. Author

Developed as a VLSI library validation and release QA automation project.

**Focus Areas:** Standard-Cell Libraries | Python Automation | Liberty | LEF | Verilog | Regression Testing | Release Quality Assurance
