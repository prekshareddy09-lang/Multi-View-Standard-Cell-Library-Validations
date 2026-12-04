
from pathlib import Path
import csv
import json
import html
from datetime import datetime

CSV_FILE = Path("reports/validation_report.csv")
JSON_FILE = Path("reports/structured_validation_report.json")
HTML_FILE = Path("reports/validation_report.html")


def safe(value):
    if value is None:
        return "-"
    return html.escape(str(value))


def format_value(value):
    if value is None:
        return "-"
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value)


def generate_report():

    # --------------------------------------------------
    # 1. READ VALIDATION CSV
    # --------------------------------------------------

    if not CSV_FILE.exists():
        raise FileNotFoundError(CSV_FILE)

    with CSV_FILE.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        rows = list(reader)

    passed = sum(row["Status"] == "PASS" for row in rows)
    failed = sum(row["Status"] == "FAIL" for row in rows)

    validation_status = "PASS" if failed == 0 else "FAIL"

    # --------------------------------------------------
    # 2. READ STRUCTURED RELEASE REPORT
    # --------------------------------------------------

    if JSON_FILE.exists():
        with JSON_FILE.open(encoding="utf-8") as file:
            data = json.load(file)
    else:
        data = {}

    changes = data.get("library_changes", [])

    change_summary = data.get(
        "change_impact_summary",
        {}
    )

    severity_counts = change_summary.get(
        "severity_counts",
        {}
    )

    release_policy = data.get("release_policy", {})

    release_status = data.get(
        "final_release_status",
        validation_status
    )

    project = data.get(
        "project",
        "Standard Cell Library Validation Framework"
    )

    library = data.get("library", "-")
    library_version = data.get("library_version", "-")

    # --------------------------------------------------
    # 3. VALIDATION STAGE TABLE
    # --------------------------------------------------

    table_rows = ""

    for row in rows:

        stage_status = row["Status"].upper()

        table_rows += f"""
        <tr>
            <td>{safe(row.get('Stage'))}</td>
            <td>{safe(row.get('Validation'))}</td>
            <td class="{stage_status.lower()}">
                {safe(stage_status)}
            </td>
        </tr>
        """

    # --------------------------------------------------
    # 4. LIBRARY CHANGE TABLE
    # --------------------------------------------------

    change_rows = ""

    for change in changes:

        severity = change.get("severity", "INFO").upper()

        change_rows += f"""
        <tr>
            <td>{safe(change.get('cell'))}</td>
            <td>{safe(change.get('change_type'))}</td>
            <td>{safe(change.get('pin'))}</td>
            <td>{safe(change.get('timing_attribute'))}</td>
            <td>{safe(format_value(change.get('old_value')))}</td>
            <td>{safe(format_value(change.get('new_value')))}</td>
            <td>{safe(change.get('percentage_change'))}</td>
            <td class="{severity.lower()}">
                {safe(severity)}
            </td>
            <td>{safe(change.get('message'))}</td>
        </tr>
        """

    if not change_rows:
        change_rows = """
        <tr>
            <td colspan="9">No library changes detected</td>
        </tr>
        """

    # --------------------------------------------------
    # 5. RELEASE STATUS CLASS
    # --------------------------------------------------

    release_class = (
        "pass"
        if release_status == "ELIGIBLE"
        else "fail"
        if release_status == "BLOCKED"
        else "warning"
    )

    # --------------------------------------------------
    # 6. HTML DASHBOARD
    # --------------------------------------------------

    html_report = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">

        <title>Standard Cell Library Release Dashboard</title>

        <style>

            body {{
                font-family: Arial, sans-serif;
                margin: 30px;
                background: #f3f5f8;
                color: #263238;
            }}

            h1, h2 {{
                color: #17365d;
            }}

            .header {{
                background: #17365d;
                color: white;
                padding: 25px;
                border-radius: 8px;
            }}

            .header h1 {{
                color: white;
                margin-top: 0;
            }}

            .summary {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
                gap: 15px;
                margin: 25px 0;
            }}

            .card {{
                background: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 2px 6px rgba(0,0,0,0.08);
            }}

            .card h3 {{
                color: #607d8b;
                margin-top: 0;
                font-size: 14px;
            }}

            .value {{
                font-size: 26px;
                font-weight: bold;
            }}

            .pass {{
                color: #16803c;
                font-weight: bold;
            }}

            .fail, .error {{
                color: #c62828;
                font-weight: bold;
            }}

            .warning {{
                color: #b77900;
                font-weight: bold;
            }}

            .info {{
                color: #1565c0;
                font-weight: bold;
            }}

            .section {{
                background: white;
                padding: 22px;
                margin-top: 25px;
                border-radius: 8px;
                box-shadow: 0 2px 6px rgba(0,0,0,0.06);
            }}

            .table-container {{
                overflow-x: auto;
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
                background: white;
                margin-top: 15px;
                min-width: 650px;
            }}

            th, td {{
                padding: 12px;
                border: 1px solid #ddd;
                text-align: left;
                vertical-align: top;
            }}

            th {{
                background: #17365d;
                color: white;
            }}

            tr:nth-child(even) {{
                background: #f7f9fb;
            }}

            .footer {{
                text-align: center;
                color: #607d8b;
                margin-top: 30px;
                font-size: 13px;
            }}

        </style>
    </head>

    <body>

        <div class="header">
            <h1>Standard Cell Library Release Dashboard</h1>
            <p>{safe(project)}</p>
            <p>Library: {safe(library)} |
               Version: {safe(library_version)}</p>
            <p>Generated: {datetime.now().strftime("%d-%m-%Y %H:%M:%S")}</p>
        </div>

        <div class="summary">

            <div class="card">
                <h3>Total Validations</h3>
                <div class="value">{len(rows)}</div>
            </div>

            <div class="card">
                <h3>Passed</h3>
                <div class="value pass">{passed}</div>
            </div>

            <div class="card">
                <h3>Failed</h3>
                <div class="value fail">{failed}</div>
            </div>

            <div class="card">
                <h3>Total Library Changes</h3>
                <div class="value">{change_summary.get('total_changes', len(changes))}</div>
            </div>

            <div class="card">
                <h3>Warnings</h3>
                <div class="value warning">{severity_counts.get('WARNING', 0)}</div>
            </div>

            <div class="card">
                <h3>Errors</h3>
                <div class="value error">{severity_counts.get('ERROR', 0)}</div>
            </div>

        </div>

        <div class="section">

            <h2>Final Release Decision</h2>

            <h2 class="{release_class}">
                {safe(release_status)}
            </h2>

            <p>
                Policy: {safe(release_policy.get('status', '-'))}
            </p>

            <p>
                Approved: {safe(release_policy.get('approved', '-'))}
            </p>

            <p>
                Pending warnings:
                {safe(release_policy.get('pending_warnings', 0))}
            </p>

            <p>
                Blocking errors:
                {safe(release_policy.get('blocking_errors', 0))}
            </p>

            <p>
                {safe(release_policy.get('message', ''))}
            </p>

        </div>

        <div class="section">

            <h2>Library Change Impact Analysis</h2>

            <div class="table-container">

                <table>
                    <tr>
                        <th>Cell</th>
                        <th>Change Type</th>
                        <th>Pin</th>
                        <th>Timing Attribute</th>
                        <th>Old Value</th>
                        <th>New Value</th>
                        <th>Change (%)</th>
                        <th>Severity</th>
                        <th>Details</th>
                    </tr>

                    {change_rows}

                </table>

            </div>

        </div>

        <div class="section">

            <h2>Validation Stage Results</h2>

            <div class="table-container">

                <table>
                    <tr>
                        <th>Stage</th>
                        <th>Validation</th>
                        <th>Status</th>
                    </tr>

                    {table_rows}

                </table>

            </div>

        </div>

        <div class="footer">
            Generated by Standard Cell Library Validation Framework
        </div>

    </body>
    </html>
    """

    HTML_FILE.parent.mkdir(parents=True, exist_ok=True)
    HTML_FILE.write_text(html_report, encoding="utf-8")

    print("HTML release dashboard generated:", HTML_FILE)


if __name__ == "__main__":
    generate_report()

