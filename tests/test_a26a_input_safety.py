"""a26a: input safety. No export may lose or corrupt data without a visible warning.

Adopted from history/reviews/swarm_2026-12-28/pending_tests/swarm_adversarial_cases.py (D1, D2, D3,
D6, D7, D8, D9 and the empty-folder / overlap / stale findings), plus the new GATE_RESULT metrics.
"""
import csv
import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path

import openpyxl
import pytest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "src" / "forge_lite.py"
FIXTURE = ROOT / "testdata" / "FORGE_A26A_INPUT_SAFETY" / "inputs"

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
    spec = importlib.util.spec_from_file_location("forge_a26a", GEN)
    mod = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["x"]
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.argv = argv
    return mod


def write_inputs(folder, files):
    for rel, data in files.items():
        p = folder / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)


def pipeline(g, tmp_path, files):
    inp = tmp_path / "in"
    inp.mkdir(parents=True, exist_ok=True)
    write_inputs(inp, files)
    raw, manifest = g.load_source_rows(inp)
    norm = g.normalize_rows(raw, {}, {})
    return raw, manifest, norm, g.make_tables_lite(norm, [])


def cli_build(tmp_path, files=None, input_dir=None):
    inp, out = (input_dir or tmp_path / "in"), tmp_path / "out"
    inp.mkdir(parents=True, exist_ok=True)
    write_inputs(inp, files or {})
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(inp), "--out-dir", str(out),
                        "--run-id", "T01", "--environment", "TEST", "--static-only"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    gates = list(out.glob("*_GATE_RESULT.json")) if out.exists() else []
    gate = json.loads(gates[0].read_text(encoding="utf-8")) if gates else None
    return r.returncode, r.stderr[-1500:], gate, (Path(gate["final_workbook"]) if gate else None)


def sheet_rows(xlsx, name):
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    rows = list(wb[name].iter_rows(values_only=True))
    wb.close()
    return [dict(zip(rows[0], r)) for r in rows[1:] if any(v not in (None, "") for v in r)]


# ------------------------------------------------------------------ D2: control characters
@pytest.mark.parametrize("ch", ["\x00", "\x1b", "\x0b", "\x0c", "\x1f", "\ufffe"])
def test_control_character_in_plugin_text_does_not_crash_build(tmp_path, ch):
    # The pending case changed row 0 only and expected 3 rows; rows 0 and 1 then differ (4 rows).
    # Change both, so the expected shape stays 3 POAM rows.
    rc, err, gate, xlsx = cli_build(tmp_path, {"a.csv": csv_bytes(rows=rows_with("Plugin Text", "banner" + ch + "x", idx=(0, 1)))})
    assert rc == 0, err
    rows = sheet_rows(xlsx, "Vulnerability POAM")
    assert len(rows) == 3
    assert any(r["Plugin Output"] == "banner x" for r in rows), "control character must become one space"
    assert gate["metrics"]["input_safety"]["control_character_files"] == ["a.csv"]


def test_control_characters_become_one_space_each_and_keep_whitespace_keys(g):
    # \x0b, \x0c and \x1c-\x1f were already whitespace in POAMRowKey: their keys must not move.
    for ch in ("\x0b", "\x0c", "\x1c", "\x1f"):
        assert g.norm_output("a" + ch + "b") == g.norm_output(g.a26a_clean_controls("a" + ch + "b")) == "A B"
    assert g.a26a_clean_controls("a\x00\x00b\tc\r\nd") == "a  b\tc\r\nd"


# ------------------------------------------------------------------ D3: formula injection
def test_plugin_text_starting_with_equals_is_stored_as_text(tmp_path):
    rc, err, gate, xlsx = cli_build(tmp_path, {"a.csv": csv_bytes(rows=rows_with("Plugin Text", "=== SSH banner ===", idx=(0, 1)))})
    assert rc == 0, err
    wb = openpyxl.load_workbook(xlsx)
    ws = wb["Vulnerability POAM"]
    col = [c.value for c in ws[1]].index("Plugin Output")
    cells = [r[col] for r in ws.iter_rows(min_row=2) if r[col].value]
    wb.close()
    assert "f" not in {c.data_type for c in cells}, "scanner text was written as an Excel formula"
    assert "=== SSH banner ===" in [c.value for c in cells]
    assert gate["metrics"]["input_safety"]["cells_formula_text_written_as_text"] >= 1


def test_writer_never_emits_formula_illegal_or_oversize_cells(g):
    wb = openpyxl.Workbook()
    ws = wb.active
    g._A26A_STATE["write"] = {}
    g.clear_and_write_sheet(ws, ["A", "B", "C"], [{"A": '=HYPERLINK("http://x","y")', "B": "x\x1by", "C": "Z" * 40000}])
    a, b, c = ws["A2"], ws["B2"], ws["C2"]
    assert a.data_type == "s" and a.value.startswith("=HYPERLINK")
    assert b.value == "x y"
    assert 32700 < len(c.value) <= 32767 and c.value.endswith(" ... (+7262 more characters)")
    assert g._A26A_STATE["write"] == {"controls": 1, "capped": 1, "formula_text": 1}


# ------------------------------------------------------------------ D1: csv field limit, import errors
def test_plugin_text_over_csv_field_limit_does_not_drop_the_file(g, tmp_path):
    raw, manifest, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(rows=rows_with("Plugin Text", "P" * 140_000, idx=(3,)))})
    assert [m["ImportStatus"] for m in manifest] == ["Imported"], manifest
    assert len(raw) == 4 and len(t["Vulnerability POAM"]) == 3
    assert len(raw[3]["Plugin Text"]) == 140_000  # keys see the full text
    assert norm[3]["Plugin Output"].endswith(" ... (+107263 more characters)")
    assert len(norm[3]["Plugin Output"]) == 32767


def test_import_error_is_visible_in_gate_result_and_blocks_release(g, tmp_path, monkeypatch):
    # A file that cannot be parsed must leave a trace: metric + release blocker.
    manifest = [{"SourceFile": "a.csv", "SourcePath": "x", "ImportStatus": "ERROR", "Rows": 0, "ImportError": "boom"}]
    rep = g.input_safety_report(manifest, 1)
    assert rep["import_errors"] == [{"SourceFile": "a.csv", "ImportError": "boom"}]
    assert "source_import_errors" in rep["release_blockers"]
    # End to end through main(): the metric key and blocker reach GATE_RESULT.
    rc, err, gate, _ = cli_build(tmp_path, {"a.csv": csv_bytes(rows=rows_with("Plugin Text", "P" * 140_000, idx=(3,)))})
    assert rc == 0, err
    assert gate["metrics"]["import_error_count"] == 0 and gate["metrics"]["import_errors"] == []
    assert "source_import_errors" not in gate["release_blockers"]


def test_failed_file_reaches_gate_as_release_blocker(tmp_path):
    # Python's csv reader no longer fails on the adversarial inputs, so inject one per-file failure:
    # the file must become an ERROR manifest row, an import_errors metric and a release blocker.
    inp = tmp_path / "in"
    write_inputs(inp, {"a.csv": csv_bytes(), "b.csv": csv_bytes(rows=rows_with("Plugin Text", "BREAKME"))})
    runner = tmp_path / "run.py"
    runner.write_text(
        "import sys, importlib.util, csv\n"
        f"spec = importlib.util.spec_from_file_location('forge', {str(GEN)!r})\n"
        "m = importlib.util.module_from_spec(spec)\n"
        "sys.argv = ['forge', '--input-dir', sys.argv[1], '--out-dir', sys.argv[2], '--run-id', 'T01', '--environment', 'TEST', '--static-only']\n"
        "spec.loader.exec_module(m)\n"
        "orig = m.decode_source_bytes\n"
        "def bad(data):\n"
        "    if b'BREAKME' in data:\n"
        "        raise csv.Error('synthetic parse failure')\n"
        "    return orig(data)\n"
        "m.decode_source_bytes = bad\n"
        "m.main()\n", encoding="utf-8")
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, "-B", str(runner), str(inp), str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    assert r.returncode == 0, r.stderr[-1500:]
    gate = json.loads(next(out.glob("*_GATE_RESULT.json")).read_text(encoding="utf-8"))
    assert gate["metrics"]["import_errors"] == [{"SourceFile": "b.csv", "ImportError": "synthetic parse failure"}]
    assert gate["metrics"]["import_error_count"] == 1
    assert "source_import_errors" in gate["release_blockers"]


# ------------------------------------------------------------------ D7, D8, D9: preamble and encodings
def test_utf16_export_is_decoded(g, tmp_path):
    for data in (b"\xff\xfe" + csv_bytes().decode("utf-8").encode("utf-16-le"),
                 b"\xfe\xff" + csv_bytes().decode("utf-8").encode("utf-16-be"),
                 csv_bytes().decode("utf-8").encode("utf-16-le")):  # no BOM: NUL as byte 2
        raw, manifest, norm, t = pipeline(g, tmp_path / str(len(data)) / data[:2].hex(), {"a.csv": data})
        assert len(raw) == 4, f"{len(raw)} garbage rows from a UTF-16 export"
        assert len(t["Vulnerability POAM"]) == 3
        assert manifest[0]["Encoding"] in ("UTF-16LE", "UTF-16BE")
        assert manifest[0]["RowImportStatus"] in ("Imported_UTF16LE", "Imported_UTF16BE")


def test_cp1252_characters_are_not_replaced_or_merged(g, tmp_path):
    rows = rows_with("Plugin Text", "user caf\u00e9 \u201cA\u201d", idx=(0,))
    rows[1][H.index("Plugin Text")] = "user caf\u00e8 \u201cA\u201d"
    raw, manifest, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(rows=rows, encoding="cp1252")})
    assert "\ufffd" not in norm[0]["Plugin Output"]
    assert norm[0]["Plugin Output"] == "user caf\u00e9 \u201cA\u201d"
    assert len(t["Vulnerability POAM"]) == 4, "two different accented outputs merged into one POAM row"
    assert manifest[0]["RowImportStatus"] == "Imported_CP1252"


def test_cp1252_undefined_bytes_map_like_windows(g):
    assert g.decode_source_bytes(b"Plugin ID,Severity\r\n1,\x81\x9d\xe9\r\n")["text"] == "Plugin ID,Severity\r\n1,\x81\x9d\u00e9\r\n"


def test_valid_utf8_is_not_redecoded(g):
    d = g.decode_source_bytes("Plugin ID,Plugin Text\r\n1,caf\u00e9 \u2014 \U0001f600\r\n".encode("utf-8"))
    assert d["Encoding"] == "UTF-8" and d["RowImportStatus"] == "Imported"


def test_security_center_admin_preamble_is_skipped(g, tmp_path):
    pre = b"Vulnerability Detail List\r\nGenerated: Dec 27, 2026 22:00 EST\r\nRepository: ACAS\r\n"
    raw, manifest, norm, t = pipeline(g, tmp_path, {"a.csv": pre + csv_bytes()})
    assert len(raw) == 4
    assert len(t["Vulnerability POAM"]) == 3, [n["ExpectedRoute"] for n in norm]
    assert manifest[0]["HeaderLine"] == 4 and manifest[0]["RowImportStatus"] == "Imported_HEADERLINE4"


def test_header_on_line_one_is_never_moved(g):
    # A data row that happens to hold header words must not win over a recognized line 1.
    text = "Plugin ID,Severity\r\nPlugin,Severity\r\n"
    assert g.decode_source_bytes(text.encode())["HeaderLine"] == 1
    d = g.decode_source_bytes(b"Foo,Bar\r\n1,2\r\n")
    assert d["HeaderLine"] == 1 and d["HeaderRecognized"] is False and d["RowImportStatus"] == "Imported_NOHEADER"


# ------------------------------------------------------------------ D6: Excel cell limit
def test_host_list_is_not_silently_truncated_at_excel_cell_limit(tmp_path):
    rows = [["200009", "Common", "General", "High", f"10.0.{i // 250}.{i % 250}", f"server-{i:05d}.example.mil",
             "Same output", "2026-01-01", "Syn", "Upd", "CVE-2026-0009"] for i in range(1500)]
    rc, err, gate, xlsx = cli_build(tmp_path, {"a.csv": csv_bytes(rows=rows)})
    assert rc == 0, err
    (row,) = sheet_rows(xlsx, "Vulnerability POAM")
    for col in ("Host (IP)", "EvidenceVariantKeyList"):
        cell = str(row[col])
        assert len(cell) <= 32767
        entries = cell.split("; ")
        marker = entries[-1]
        assert marker.startswith("... (+") and marker.endswith(" more)"), f"{col}: loss is not visible"
        assert len(entries) - 1 + int(marker[6:-6]) == 1500, f"{col}: shown + hidden must equal every host"
    assert row["SourceRowCount"] == 1500


def test_join_capped_rule(g):
    assert g.join_capped(["a", "b"]) == "a; b"
    vals = [f"h{i:04d}" for i in range(10000)]
    out = g.join_capped(vals)
    shown = out.split("; ")[:-1]
    assert len(out) <= 32767 and shown == vals[:len(shown)]
    assert out.endswith(f"... (+{10000 - len(shown)} more)")
    # one more whole entry would not have fit
    assert len("; ".join(vals[:len(shown) + 1] + [f"... (+{10000 - len(shown) - 1} more)"])) > 32767
    assert g.join_capped(["x" * 40000]) == "... (+1 more)"
    # UTF-16 units, as Excel counts: an astral character is 2 units
    astral = [f"\U0001f600{i:05d}" for i in range(5000)]
    out = g.join_capped(astral)
    assert g._a26a_u16len(out) <= 32767


def test_cap_text_rule(g):
    assert g.cap_text("abc") == "abc"
    t = "\U0001f600" * 20000  # 40,000 UTF-16 units
    out = g.cap_text(t)
    assert g._a26a_u16len(out) <= 32767 and out.endswith(" more characters)")
    out.encode("utf-8")  # never ends in a lone surrogate


# ------------------------------------------------------------------ item 6: flags only
def test_empty_input_folder_is_a_release_blocker_and_zero_row_warning(tmp_path):
    rc, err, gate, _ = cli_build(tmp_path)
    assert rc == 0, err
    s = gate["metrics"]["input_safety"]
    assert s["empty_input_folder"] is True and s["zero_source_rows"] is True
    assert "no_source_rows" in gate["release_blockers"]


def test_overlap_and_stale_files_are_counted_without_changing_counts(g, tmp_path):
    hdr = H + ["Last Observed"]
    a = [r + ["2026-12-01"] for r in R]
    b = [r + ["2026-12-01"] for r in R[:2]]  # same rows, byte-different file
    old = [["300001", "Old", "General", "High", "10.9.0.1", "oldhost", "old", "2024-01-01", "s", "u", "CVE-2024-0001", "2024-06-01"]]
    raw, manifest, norm, t = pipeline(g, tmp_path, {"a.csv": csv_bytes(hdr, a), "b.csv": csv_bytes(hdr, b, newline="\n"),
                                                    "c.csv": csv_bytes(hdr, old)})
    assert len(raw) == 7  # counts unchanged: overlap is a flag only
    assert sum(r["SourceRowCount"] for r in t["Vulnerability POAM"]) == 7
    rep = g.input_safety_report(manifest, len(norm))
    assert rep["overlapping_rows"] == 2 and rep["overlapping_files"][0]["OverlapWith"] == "a.csv"
    assert [s["SourceFile"] for s in rep["stale_files"]] == ["c.csv"]
    assert rep["release_blockers"] == []


def test_dev_gate_fails_on_python_import_errors():
    spec = importlib.util.spec_from_file_location("gate_a26a", ROOT / "tools" / "dev_workflow_gate.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    sys.path.insert(0, str(ROOT / "tests"))
    from test_dev_gate import EXP, good_report
    rep = good_report()
    rep["build_input_safety"] = {"import_errors": [{"SourceFile": "a.csv", "ImportError": "boom"}], "zero_source_rows": False, "input_files": 1}
    failed = [c["check"] for c in gate.verdict(rep, EXP, 180, 900) if not c["pass"]]
    assert failed == ["Python build imported every source file"]
    rep["build_input_safety"] = {"import_errors": [], "zero_source_rows": True, "input_files": 0}
    failed = [c["check"] for c in gate.verdict(rep, EXP, 180, 900) if not c["pass"]]
    assert failed == ["Python build read at least one source row"]


# ------------------------------------------------------------------ Dev-box corpus
def test_a26a_dev_fixture_python_lane(tmp_path):
    rc, err, gate, xlsx = cli_build(tmp_path, input_dir=FIXTURE)
    assert rc == 0, err
    m = gate["metrics"]
    assert (m["source_rows"], m["vulnerability_poam"], m["import_error_count"]) == (1514, 11, 0)
    s = m["input_safety"]
    assert [f["SourceFile"] for f in s["redecoded_files"]] == ["01-cp1252-accented.csv", "02-utf16le-bom.csv"]
    assert s["preamble_skipped_files"] == [{"SourceFile": "03-preamble-3-lines.csv", "HeaderLine": 4}]
    assert s["control_character_files"] == ["04-control-chars-and-formula-text.csv"]
    assert s["overlapping_rows"] == 2 and [f["SourceFile"] for f in s["stale_files"]] == ["08-stale-last-observed.csv"]
    rows = sheet_rows(xlsx, "Vulnerability POAM")
    assert all(len(str(v)) <= 32767 for r in rows for v in r.values() if v is not None)
