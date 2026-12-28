"""Adversarial input tests (swarm review, 2026-12-28).

Each test states the behaviour an operator needs. At commit 7ea9bbe most of them FAIL: they are
the repros for the defects in /home/claude/swarm/reports/adversarial.md. Do not "fix" a test by
weakening it; fix the generator in both lanes.

Fast by default (in-process ingest/normalize/route, a few CLI builds of a handful of rows).
The 50,000-row volume case runs only with FORGE_ADV_VOLUME=1.
"""
import csv
import importlib.util
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import openpyxl
import pytest

ROOT = Path(__file__).resolve().parents[1]
GEN = Path(os.environ.get("FORGE_GENERATOR", ROOT / "src" / "forge_lite.py"))

# Tenable Security Center "vulnerability detail" subset. Rows 0 and 1 share output (one POAM row),
# row 2 differs (own row), row 3 is another plugin with an embedded CRLF, comma and quotes.
H = ["Plugin", "Plugin Name", "Family", "Severity", "IP Address", "DNS Name", "Plugin Text",
     "First Discovered", "Synopsis", "Solution", "CVE"]
R = [
    ["200001", "Pkg A", "Red Hat Local Security Checks", "High", "10.0.0.1", "hosta", "Installed : openssl-3.0.1\nFixed : 3.0.7", "2026-01-01", "Missing update", "Update", "CVE-2026-0001"],
    ["200001", "Pkg A", "Red Hat Local Security Checks", "High", "10.0.0.2", "hostb", "Installed : openssl-3.0.1\nFixed : 3.0.7", "2026-01-01", "Missing update", "Update", "CVE-2026-0001"],
    ["200001", "Pkg A", "Red Hat Local Security Checks", "High", "10.0.0.3", "hostc", "Installed : openssl-3.0.2\nFixed : 3.0.7", "2026-01-01", "Missing update", "Update", "CVE-2026-0001"],
    ["200002", 'Pkg B, "q"', "Red Hat Local Security Checks", "Medium", "10.0.0.1", "hosta", 'l1\r\nl2, "q"', "2026-01-01", "Missing update", "Update", "CVE-2026-0002"],
]


def csv_bytes(header=H, rows=R, encoding="utf-8", newline="\r\n"):
    s = io.StringIO(newline="")
    w = csv.writer(s, lineterminator=newline)
    w.writerow(header)
    w.writerows(rows)
    return s.getvalue().encode(encoding)


def rows_with(col, value, idx=(0,)):
    rows = [list(r) for r in R]
    for i in idx:
        rows[i][H.index(col)] = value
    return rows


@pytest.fixture(scope="module")
def g():
    spec = importlib.util.spec_from_file_location("forge_adv", GEN)
    mod = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["x"]
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.argv = argv
    return mod


def pipeline(g, tmp_path, files):
    """Python lane, in process: ingest -> normalize -> route. Returns (raw, manifest, norm, tables)."""
    inp = tmp_path / "in"
    for rel, data in files.items():
        p = inp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    raw, manifest = g.load_source_rows(inp)
    norm = g.normalize_rows(raw, {}, {})
    return raw, manifest, norm, g.make_tables_lite(norm, [])


def cli_build(tmp_path, files):
    """Full static build. Returns (returncode, stderr tail, gate dict or None, workbook path or None)."""
    inp, out = tmp_path / "in", tmp_path / "out"
    for rel, data in files.items():
        p = inp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(inp), "--out-dir", str(out),
                        "--run-id", "T01", "--environment", "TEST", "--static-only"],
                       capture_output=True, text=True, timeout=900)
    gates = list(out.glob("*_GATE_RESULT.json")) if out.exists() else []
    gate = json.loads(gates[0].read_text(encoding="utf-8")) if gates else None
    return r.returncode, r.stderr[-1500:], gate, (Path(gate["final_workbook"]) if gate else None)


def sheet_rows(xlsx, name):
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    rows = list(wb[name].iter_rows(values_only=True))
    wb.close()
    return [dict(zip(rows[0], r)) for r in rows[1:] if any(v not in (None, "") for v in r)]


# ------------------------------------------------------------------ baseline sanity (passes today)
def test_control_case_shape_is_correct(g, tmp_path):
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes()})
    assert len(raw) == 4 and len(t["Vulnerability POAM"]) == 3
    assert norm[3]["Plugin Output"] == 'l1\r\nl2, "q"'


# ------------------------------------------------------------------ crash: illegal XML characters
@pytest.mark.parametrize("ch", ["\x00", "\x1b", "\x0b", "\x0c"])
def test_control_character_in_plugin_text_does_not_crash_build(tmp_path, ch):
    rc, err, gate, xlsx = cli_build(tmp_path, {"a.csv": csv_bytes(rows=rows_with("Plugin Text", "banner" + ch + "x"))})
    assert rc == 0, err
    assert len(sheet_rows(xlsx, "Vulnerability POAM")) == 3


# ------------------------------------------------------------------ formula injection / corrupt workbook
def test_plugin_text_starting_with_equals_is_stored_as_text(tmp_path):
    rc, err, gate, xlsx = cli_build(tmp_path, {"a.csv": csv_bytes(rows=rows_with("Plugin Text", "=== SSH banner ===", idx=(0, 1)))})
    assert rc == 0, err
    wb = openpyxl.load_workbook(xlsx)
    ws = wb["Vulnerability POAM"]
    col = [c.value for c in ws[1]].index("Plugin Output")
    types = {r[col].data_type for r in ws.iter_rows(min_row=2) if r[col].value}
    wb.close()
    assert "f" not in types, "scanner text was written as an Excel formula"


# ------------------------------------------------------------------ silent whole-file loss
def test_plugin_text_over_csv_field_limit_does_not_drop_the_file(g, tmp_path):
    raw, manifest, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(rows=rows_with("Plugin Text", "P" * 140_000, idx=(3,)))})
    assert [m["ImportStatus"] for m in manifest] == ["Imported"], manifest
    assert len(raw) == 4 and len(t["Vulnerability POAM"]) == 3


def test_import_error_is_visible_in_gate_result(tmp_path):
    rc, err, gate, _ = cli_build(tmp_path, {"a.csv": csv_bytes(rows=rows_with("Plugin Text", "P" * 140_000, idx=(3,)))})
    assert rc == 0, err
    # Look at keys and blocker names only: values hold tmp paths that contain this test's name.
    names = [k.lower() for k in gate["metrics"]] + [b.lower() for b in gate["release_blockers"]]
    assert any("import" in n for n in names), "an ERROR import leaves no trace in the gate result"


# ------------------------------------------------------------------ encodings
def test_utf16_export_is_decoded(g, tmp_path):
    data = b"\xff\xfe" + csv_bytes().decode("utf-8").encode("utf-16-le")
    raw, manifest, norm, t = pipeline(g, tmp_path, {"a.csv": data})
    assert len(raw) == 4, f"{len(raw)} garbage rows from a UTF-16 export"
    assert len(t["Vulnerability POAM"]) == 3


def test_cp1252_characters_are_not_replaced_or_merged(g, tmp_path):
    rows = rows_with("Plugin Text", "user caf\u00e9 \u201cA\u201d", idx=(0,))
    rows[1][H.index("Plugin Text")] = "user caf\u00e8 \u201cA\u201d"
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(rows=rows, encoding="cp1252")})
    assert "\ufffd" not in norm[0]["Plugin Output"]
    assert len(t["Vulnerability POAM"]) == 4, "two different accented outputs merged into one POAM row"


# ------------------------------------------------------------------ header problems
def test_security_center_admin_preamble_is_skipped(g, tmp_path):
    pre = b"Vulnerability Detail List\r\nGenerated: Dec 27, 2026 22:00 EST\r\nRepository: ACAS\r\n"
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": pre + csv_bytes()})
    assert len(t["Vulnerability POAM"]) == 3, [n["ExpectedRoute"] for n in norm]


def test_duplicate_output_column_does_not_blank_the_output(g, tmp_path):
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(header=H + ["Plugin Text"], rows=[r + [""] for r in R])})
    assert norm[0]["Plugin Output"].startswith("Installed")
    assert len(t["Vulnerability POAM"]) == 3


def test_output_header_with_double_space_is_recognized(g, tmp_path):
    hdr = [("Plugin  Output" if h == "Plugin Text" else h) for h in H]
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(header=hdr)})
    assert len(t["Vulnerability POAM"]) == 3


def test_documented_details_and_ipv4_aliases_match_power_query(g, tmp_path):
    # ACAS_COLUMNS.md and qry_NormalizedSource accept "Details" (output) and "IPv4" (IP); Python does not.
    hdr = [{"Plugin Text": "Details", "IP Address": "IPv4"}.get(h, h) for h in H]
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(header=hdr)})
    assert norm[0]["Plugin Output"].startswith("Installed")
    assert norm[0]["Host (IP)"] == "hosta (10.0.0.1)"
    assert len(t["Vulnerability POAM"]) == 3


def test_cat_column_is_case_insensitive_like_other_fields(g):
    row = {"Plugin ID": "1", "Severity": "High", "stig severity": "I", "Rule ID": "V-123456"}
    assert g.extract_cat(row)[0] == "CAT I"


# ------------------------------------------------------------------ dates
@pytest.mark.parametrize("value", ["Jan 1, 2026 08:00:00 EST", "Jan 1, 2026", "01/01/2026 08:00", "1/1/2026 8:00:00 AM"])
def test_security_center_date_formats_give_a_due_date(g, value):
    assert str(g.parse_date(value)) == "2026-01-01"


def test_repo_sc_fixture_vulnerability_gets_a_due_date(g, tmp_path):
    sys.path.insert(0, str(ROOT / "tests"))
    from test_rules import SC_HEADERS, sc_vuln
    s = io.StringIO(newline="")
    w = csv.DictWriter(s, fieldnames=SC_HEADERS, lineterminator="\r\n")
    w.writeheader()
    w.writerow(sc_vuln("200001", "High", "hostA", "10.1.0.1", "txt"))
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": s.getvalue().encode()})
    assert t["Vulnerability POAM"][0]["DueDate"] == "2026-01-22"


def test_actionable_finding_without_parseable_date_is_flagged(g, tmp_path):
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(rows=rows_with("First Discovered", "garbage"))})
    assert norm[0]["DueDate"] == ""
    assert norm[0]["RowFlag"] != "OK", "High finding silently shows 'No Due Date'"


# ------------------------------------------------------------------ severity
@pytest.mark.parametrize("raw,expected", [("0", "Info"), ("1", "Low"), ("2", "Medium"), ("3", "High"), ("4", "Critical")])
def test_tenable_numeric_severity_scale(g, raw, expected):
    # Tenable / Nessus numeric severity is 0=Info, 1=Low, 2=Medium, 3=High, 4=Critical.
    assert g.normalize_severity(raw) == expected


# ------------------------------------------------------------------ hosts and merging
def test_same_host_different_case_listed_once(g, tmp_path):
    rows = [list(R[0]), list(R[0])]
    rows[0][H.index("DNS Name")] = "HOSTA.example.mil"
    rows[1][H.index("DNS Name")] = "hosta.example.mil"
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(rows=rows)})
    assert t["Vulnerability POAM"][0]["Host (IP)"].count(";") == 0


def test_outputs_differing_after_500_chars_are_not_merged(g, tmp_path):
    # Known limit (ACAS_COLUMNS.md "Known limits"); hostb's evidence is lost from the POAM row.
    rows = rows_with("Plugin Text", "X" * 500 + "value 1", idx=(0,))
    rows[1][H.index("Plugin Text")] = "X" * 500 + "value 2"
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(rows=rows)})
    assert len(t["Vulnerability POAM"]) == 4


def test_compliance_baseline_keeps_every_passing_host(g, tmp_path):
    sys.path.insert(0, str(ROOT / "tests"))
    from test_rules import COMP_HEADERS, comp
    rows = [comp("900501", "Low", "PASSED", output="value=1", host="hA", ip="10.0.0.1"),
            comp("900501", "Low", "PASSED", output="value=2", host="hB", ip="10.0.0.2"),
            comp("900501", "Low", "PASSED", output="value=1", host="hC", ip="10.0.0.3")]
    s = io.StringIO(newline="")
    w = csv.DictWriter(s, fieldnames=COMP_HEADERS, lineterminator="\r\n")
    w.writeheader()
    w.writerows(rows)
    raw, _, norm, t = pipeline(g, tmp_path, {"c.csv": s.getvalue().encode()})
    hosts = " ".join(str(r["Host (IP)"]) for r in t["Compliance Baseline"])
    assert all(h in hosts for h in ("hA", "hB", "hC")), hosts
    assert sum(int(r["SourceRowCount"]) for r in t["Compliance Baseline"]) == 3
    assert not [r for r in t["Route Reconciliation"] if r["RouteResult"] != "PASS"]


def test_host_list_is_not_silently_truncated_at_excel_cell_limit(tmp_path):
    rows = [["200009", "Common", "General", "High", f"10.0.{i // 250}.{i % 250}", f"server-{i:05d}.example.mil",
             "Same output", "2026-01-01", "Syn", "Upd", "CVE-2026-0009"] for i in range(1500)]
    rc, err, gate, xlsx = cli_build(tmp_path, {"a.csv": csv_bytes(rows=rows)})
    assert rc == 0, err
    listed = sum(str(r["Host (IP)"]).count(";") + 1 for r in sheet_rows(xlsx, "Vulnerability POAM"))
    assert listed == 1500, f"only {listed} of 1500 hosts reach the POAM sheet"


# ------------------------------------------------------------------ folder contents
def test_file_differing_only_by_trailing_newline_is_not_double_counted(g, tmp_path):
    base = csv_bytes()
    raw, manifest, norm, t = pipeline(g, tmp_path, {"a.csv": base, "b.csv": base + b"\r\n"})
    assert len(raw) == 4, [(m["SourceFile"], m["ImportStatus"]) for m in manifest]


def test_ignored_non_csv_files_are_listed_in_manifest(g, tmp_path):
    raw, manifest, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(), "export.xlsx": b"PK\x03\x04", "export.zip": b"PK\x05\x06"})
    names = {m["SourceFile"] for m in manifest}
    assert {"export.xlsx", "export.zip"} <= names, "operator gets no notice that their export was ignored"


def test_short_ragged_row_is_flagged(g, tmp_path):
    lines = csv_bytes().split(b"\r\n")
    lines[2] = b",".join(lines[2].split(b",")[:5])
    raw, _, norm, t = pipeline(g, tmp_path, {"a.csv": b"\r\n".join(lines)})
    assert norm[1]["RowFlag"] != "OK", "a truncated CSV row routes to a POAM with no flag"


# ------------------------------------------------------------------ volume (opt-in)
@pytest.mark.skipif(os.environ.get("FORGE_ADV_VOLUME") != "1", reason="set FORGE_ADV_VOLUME=1 for the 50k-row case")
def test_volume_50k_rows(tmp_path):
    rows = []
    for i in range(50_000):
        p, host = 200000 + i % 2500, i // 2500
        rows.append([str(p), f"Plugin {p}", "General", ["Critical", "High", "Medium", "Low"][p % 4],
                     f"10.1.{host // 250}.{host % 250}", f"h{host:03d}", f"pkg-{p}\nFixed : {host % 3}",
                     "2026-01-01", f"Syn {p}", "Upd", f"CVE-2026-{p:05d}"])
    t0 = time.time()
    rc, err, gate, xlsx = cli_build(tmp_path, {"a.csv": csv_bytes(rows=rows)})
    secs = time.time() - t0
    assert rc == 0, err
    assert gate["metrics"]["source_rows"] == 50_000
    assert gate["metrics"]["vulnerability_poam"] == 7_500
    assert secs < 300, f"50k rows took {secs:.0f}s"
