"""Reusable native-Excel edge input and a pinned Python-lane operator-sheet oracle."""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

from openpyxl import load_workbook
from test_rules import GEN, _load_generator, static_workbook

FIXTURE = Path(__file__).resolve().parents[1] / "testdata" / "FORGE_A25_EDGE"
INPUT = FIXTURE / "inputs"


def _canonical(value):
    if isinstance(value, dt.datetime):
        return value.date().isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    return value


def test_dev_edge_fixture_python_reference(tmp_path):
    expected = json.loads((FIXTURE / "expected_python.json").read_text(encoding="utf-8"))
    # Assert the edge conditions themselves, not only the derived output.
    g = _load_generator()
    raw, _ = g.load_source_rows(INPUT)
    assert len(raw) == 7
    assert raw[0]["Plugin Output"] == "OUTPUT_WIN_SENTINEL"
    assert raw[0]["Plugin Text"] == "TEXT_LOSE_SENTINEL"
    assert raw[1]["Plugin Output"] == ""
    assert raw[2]["Plugin Output"] and not raw[2]["Plugin Output"].strip()
    assert raw[1]["Plugin Text"] == raw[2]["Plugin Text"] == "FALLBACK: “smart quotes” — non\u00a0breaking space"
    assert "Plugin Output" not in raw[4]
    assert raw[3]["Plugin ID"] == "ALPHA"
    assert raw[5]["Plugin Text"].endswith("Result: FAILED")
    assert raw[5]["Plugin Output"].endswith("Result: PASSED")
    assert all(r["First Observed"] == "Jan 1, 2026 08:00:00 EST" for r in raw)

    out = tmp_path / "out"
    result = subprocess.run(
        [sys.executable, "-B", str(GEN), "--input-dir", str(INPUT),
         "--out-dir", str(out), "--run-id", "EDGE", "--environment", "TEST", "--static-only"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600,
    )
    assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-3000:]
    workbook = static_workbook(out)
    gate = json.loads(next(out.glob("*_GATE_RESULT.json")).read_text(encoding="utf-8"))
    assert {key: gate["metrics"][key] for key in expected["metrics"]} == expected["metrics"]
    wb = load_workbook(workbook, read_only=True, data_only=True)
    try:
        for name, expected_rows in expected["sheets"].items():
            header, *rows = wb[name].values
            # Exclude only the two build-clock-dependent fields; retain exact order,
            # full evidence strings, Unicode whitespace, keys, dates and all other cells.
            actual = [
                {k: _canonical(v) for k, v in zip(header, row)
                 if k not in ("LastModified", "SLAStatus")}
                for row in rows if any(v is not None for v in row)
            ]
            assert actual == expected_rows, name
    finally:
        wb.close()


def test_edge_fixture_line_endings_are_lf():
    """Git on Windows can rewrite these files to CRLF; the exact snapshot then differs only in line breaks."""
    for f in sorted((Path(GEN).resolve().parents[1] / "testdata" / "FORGE_A25_EDGE" / "inputs").glob("*.csv")):
        assert b"\r" not in f.read_bytes(), (
            f"{f.name} has CRLF line endings (Git converted it on checkout). Fix once with: "
            "Remove-Item testdata\\FORGE_A25_EDGE\\inputs\\*.csv; git checkout -- testdata/FORGE_A25_EDGE")
