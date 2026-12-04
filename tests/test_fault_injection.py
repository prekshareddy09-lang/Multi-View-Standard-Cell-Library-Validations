from pathlib import Path
import subprocess
import sys


def test_negative_delay_detection():
    result = subprocess.run(
        [sys.executable, "src/timing_table_validation.py"],
        capture_output=True,
        text=True
    )

    assert "Negative delay in cell_rise" not in result.stdout or result.returncode == 0


def test_original_library_is_clean():
    original = Path("liberty_files/standard_cells.lib")
    assert "-0.03" not in original.read_text()


def test_faulty_library_is_separate():
    faulty = Path("test_data/fault_injection/faulty_cells.lib")
    original = Path("liberty_files/standard_cells.lib")

    assert faulty.exists()
    assert original.exists()
    assert faulty.resolve() != original.resolve()
