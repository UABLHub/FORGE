"""a27b: Python-lane behaviour for inputs and routing, with the expected result taken from the business rule.

Each expectation says why it is right (decision or finding). The M side of every rule is in
tests/test_a27b_parity_emulated_m.py. Adopted reviewer tests: R3 review_r3_inputs (both), R1 M2 (D3 Medium),
ChatGPT B06 (D3 matrix), M07 (reserved headers), M08 (encodings), R1 MAJOR-4 (non-scan CSV).
"""
import csv
import io
import json
import subprocess
import sys
from pathlib import Path

import pytest
from openpyxl import load_workbook

from test_rules import GEN, _load_generator, static_workbook

G = _load_generator()
ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "testdata" / "FORGE_A27B_PARITY_EDGE" / "inputs"
UNCLASSIFIED = "Unclassified \u2013 no Plugin ID"

H = ["Plugin", "Plugin Name", "Family", "Severity", "IP Address", "DNS Name", "Plugin Text",
     "First Discovered", "Synopsis", "Solution", "CVE"]
R = [["200001", "Pkg A", "Red Hat Local Security Checks", "High", "10.0.0.1", "hosta", "Installed : a",
      "2026-01-01", "Missing update", "Update", "CVE-2026-0001"]]


def body():
    s = io.StringIO(newline="")
    w = csv.writer(s, lineterminator="\r\n")
    w.writerow(H)
    w.writerows(R)
    return s.getvalue()


def run(tmp_path, files):
    for name, data in files.items():
        (tmp_path / name).write_bytes(data if isinstance(data, bytes) else data.encode())
    raw, manifest = G.load_source_rows(tmp_path)
    norm = G.normalize_rows(raw, {}, {})
    t = G.make_tables_lite(norm, [])
    return raw, norm, t, G.input_safety_report(manifest, len(raw))


# ------------------------------------------------------------------ R3-3 / R1 MAJOR-4: no silent total file loss
def test_preamble_line_with_two_probe_words_is_not_taken_as_header(tmp_path):
    """R3 (adopted): the line with the most header names is the header, not the first line with two."""
    pre = "Vulnerability Detail List\r\nFilters: ,Severity,Plugin Name\r\nGenerated 2026-12-01\r\n"
    _, _, t, rep = run(tmp_path, {"a.csv": pre + body()})
    assert len(t["Vulnerability POAM"]) == 1
    assert rep["preamble_skipped_files"] == [{"SourceFile": "a.csv", "HeaderLine": 4}]


def test_long_preamble_is_found_and_an_unrecognized_file_is_counted(tmp_path):
    """R3 (adopted, adapted): a 35-line preamble is inside the 100-line window; a file whose rows are all lost is
    always in import_warnings (the original asked for a blocker; RC2 makes it a visible warning, per the brief)."""
    pre = "".join(f"Report line {i}\r\n" for i in range(35))
    _, _, t, rep = run(tmp_path, {"a.csv": pre + body()})
    assert len(t["Vulnerability POAM"]) == 1 and rep["import_warnings"] == []
    beyond = "".join(f"Report line {i}\r\n" for i in range(100))
    (tmp_path / "a.csv").unlink()
    _, _, t, rep = run(tmp_path, {"b.csv": beyond + body()})
    lost = len(t["Vulnerability POAM"]) == 0
    assert lost and rep["import_warnings"][0]["Warnings"][0] == "NOHEADER"
    assert rep["import_warning_files"] == 1


def test_non_scan_csv_is_not_a_clean_import_and_its_rows_stay_visible(tmp_path):
    """R1 MAJOR-4: a CSV that is not a scan export carries NOHEADER; D3 keeps its rows on Needs Classification."""
    raw, norm, t, rep = run(tmp_path, {"junk.csv": "Asset Tag,Owner,Location\r\nAT-1,Ops,Rack 7\r\n"})
    assert {r["ImportStatus"] for r in raw} == {"Imported_NOHEADER"}
    assert len(t["Needs Classification"]) == 1
    assert rep["import_warnings"] == [{"SourceFile": "junk.csv", "ImportStatus": "Imported_NOHEADER", "Rows": 1, "Warnings": ["NOHEADER"]}]


def test_header_without_identity_column_is_flagged(tmp_path):
    raw, _, t, rep = run(tmp_path, {"inv.csv": "Host,IP Address,Port,Description\r\ninv.example.test,203.0.113.1,443,line\r\n"})
    assert raw[0]["ImportStatus"] == "Imported_NOIDCOLUMN" and len(t["Needs Classification"]) == 1
    assert rep["import_warnings"][0]["Warnings"] == ["NOIDCOLUMN"]


def test_empty_and_header_only_files_keep_a_visible_placeholder_row(tmp_path):
    """A truncated export must not vanish (D2b would read its findings as fixed): one Raw Source row, SourceRow 1."""
    header_only = ",".join(H) + "\r\n"
    raw, norm, t, rep = run(tmp_path, {"a-empty.csv": b"", "b-header.csv": header_only})
    assert [(r["SourceFile"], r["ImportStatus"], r["SourceRow"], r["ImportError"]) for r in raw] == [
        ("a-empty.csv", "Imported_NOHEADER_NOROWS", 1, "No data rows"), ("b-header.csv", "Imported_NOROWS", 1, "No data rows")]
    # The placeholder has no finding content: Source Pivot Only, never a POAM or Needs Classification row.
    assert [n["ExpectedRoute"] for n in norm] == ["Source Pivot Only"] * 2
    assert all(n["RouteReason"] == G.A27B_REASON_BLANK for n in norm)
    assert sum(len(t[k]) for k in ("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline", "Needs Classification")) == 0
    assert [w["Warnings"] for w in rep["import_warnings"]] == [["NOHEADER", "NOROWS"], ["NOROWS"]]


def test_zero_routed_file_is_a_warning(tmp_path):
    """Rows imported but none reached a POAM, the Baseline or Needs Classification (an all-informational export)."""
    info = ",".join(H) + "\r\n" + "\r\n".join(f"1999{i},Info plugin,General,Info,10.0.0.{i},h{i},x,2026-01-01,s,none," for i in range(3)) + "\r\n"
    raw, norm, t, rep = run(tmp_path, {"info.csv": info})
    assert {n["ExpectedRoute"] for n in norm} == {"Source Pivot Only"}
    assert rep["import_warnings"] == [{"SourceFile": "info.csv", "ImportStatus": "Imported", "Rows": 3, "Warnings": ["ZERO_ROUTED"]}]


def test_rows_carry_their_files_import_status(tmp_path):
    raw, norm, _, _ = run(tmp_path, {"a.csv": "Title\r\n" + body()})
    assert raw[0]["ImportStatus"] == norm[0]["ImportStatus"] == "Imported_HEADERLINE2"


# ------------------------------------------------------------------ M08: encodings
def test_valid_utf8_with_a_literal_replacement_character_stays_utf8(tmp_path):
    raw, _, _, rep = run(tmp_path, {"a.csv": (body().replace("Installed : a", "caf\u00e9 \ufffd")).encode()})
    assert raw[0]["Plugin Text"] == "caf\u00e9 \ufffd" and rep["redecoded_files"] == []


def test_stray_nul_does_not_make_a_file_utf16(tmp_path):
    head, row = body().split("\r\n", 1)
    data = ("S\x00canner," + head + "\r\nTenable.sc," + row).encode()
    raw, _, t, rep = run(tmp_path, {"a.csv": data})
    assert rep["redecoded_files"] == [] and len(t["Vulnerability POAM"]) == 1


# ------------------------------------------------------------------ M07: reserved metadata headers
def test_reserved_headers_are_kept_as_data_and_never_spoof_provenance(tmp_path):
    h = "SourceFile,ImportStatus,SourceRow,__a26b_merge_Plugin Output," + ",".join(H) + "\r\n"
    row = "STIG_benchmark.csv,ERROR,999,temp," + ",".join(R[0]) + "\r\n"
    raw, norm, t, _ = run(tmp_path, {"vuln.csv": h + row})
    r = raw[0]
    assert (r["SourceFile"], r["ImportStatus"], r["SourceRow"]) == ("vuln.csv", "Imported", 2)
    assert (r["SourceFile (export)"], r["ImportStatus (export)"], r["SourceRow (export)"]) == ("STIG_benchmark.csv", "ERROR", "999")
    assert r["__a26b_merge_Plugin Output (export)"] == "temp"
    # "STIG" in the export's own SourceFile column must not turn a vulnerability into a compliance finding.
    assert norm[0]["SourceProvenance"] == "Vulnerability Scanner" and len(t["Vulnerability POAM"]) == 1


# ------------------------------------------------------------------ B05: reversed duplicate headers across files
def test_reversed_duplicate_headers_choose_the_same_column_in_every_file(tmp_path):
    """One precedence contract: the exact canonical spelling wins in both files, whatever the column order."""
    a = "Plugin ID,Severity,IP Address,Plugin Output,PLUGIN OUTPUT\r\n1,High,192.0.2.1,A canonical,A upper\r\n"
    b = "Plugin ID,Severity,IP Address,PLUGIN OUTPUT,Plugin Output\r\n2,High,192.0.2.2,B upper,B canonical\r\n"
    _, norm, _, _ = run(tmp_path, {"a.csv": a, "b.csv": b})
    assert [n["Plugin Output"] for n in norm] == ["A canonical", "B canonical"]


def test_copy_number_then_spelling_then_ordinal():
    rank = lambda names: sorted(names, key=lambda n: G.a27b_header_rank(n, "Plugin Output"))
    assert rank(["Plugin Output_2", "PLUGIN OUTPUT", "Plugin Output_1", "Plugin Output", "plugin output"]) == [
        "Plugin Output", "PLUGIN OUTPUT", "plugin output", "Plugin Output_1", "Plugin Output_2"]
    assert G._a26b_canonical_row({"PLUGIN OUTPUT": "", "Plugin Output": "  ", "plugin output": "x"}) == {"Plugin Output": "x"}


# ------------------------------------------------------------------ M05: alias registry covers every looked-up name
def test_case_variants_of_looked_up_headers_are_canonical():
    for name in ("LAST OBSERVED", "last seen", "Last  Found", "ENDPOINT", "line number"):
        assert G._a26b_header_target(name) in G.A26C_LAST_OBSERVED_ALIASES + ("Endpoint", "Line Number"), name
    row = G._a26b_canonical_row({"PLUGIN ID": "5", "LAST OBSERVED": "2026-12-01"})
    assert row == {"Plugin ID": "5", "Last Observed": "2026-12-01"}


# ------------------------------------------------------------------ D3 decision table (B06)
def _d3(sev, **kw):
    r = {"Severity": sev, "Name": "no id finding", "Host": "h", "IP Address": "192.0.2.9", "First Observed": "2026-01-01",
         "SourceFile": "export.csv", "SourcePath": r"C:\Data", "SourceRow": 2}
    r.update(kw)
    return r


@pytest.mark.parametrize("sev,route,flag", [
    ("Critical", "Vulnerability POAM", UNCLASSIFIED), ("High", "Vulnerability POAM", UNCLASSIFIED),
    ("Medium", "Needs Classification", ""), ("Low", "Needs Classification", ""), ("Info", "Needs Classification", ""),
    ("", "Needs Classification", ""), ("garbage", "Needs Classification", "")])
def test_d3_matrix_unknown_provenance(sev, route, flag):
    """D3: Critical/High with no Plugin ID or CVE -> Vulnerability POAM flagged; Medium and below (Info, Unknown too)
    -> Needs Classification. Never hidden on Source Pivot Only."""
    n = G.normalize_rows([_d3(sev)], {}, {})[0]
    assert (n["ExpectedRoute"], n["Flags"]) == (route, flag)


@pytest.mark.parametrize("sev,route", [("Critical", "Vulnerability POAM"), ("High", "Vulnerability POAM"),
                                       ("Medium", "Needs Classification"), ("Low", "Needs Classification"), ("Info", "Needs Classification")])
def test_d3_matrix_vulnerability_scanner_rows_without_plugin(sev, route):
    """R1 M2: a Medium from a vulnerability scanner with no Plugin ID and no CVE was on the POAM as VUL-NOREF; D3 says
    Needs Classification. Critical/High keep the POAM with the Unclassified finding type and flag."""
    n = G.normalize_rows([_d3(sev, Scanner="Tenable.sc", **{"Scan Type": "Vulnerability Scan"})], {}, {})[0]
    assert n["ExpectedRoute"] == route
    if route == "Vulnerability POAM":
        assert n["FindingType"] == "Unclassified" and n["Flags"] == UNCLASSIFIED


@pytest.mark.parametrize("extra,route", [
    ({"Rule ID": "SV-1234r1_rule", "CCI": "CCI-000366", "Compliance Result": "FAILED"}, "Compliance POAM"),
    ({"Project": "p", "Repository": "r", "CWE": "CWE-79"}, "Application POAM"),
    ({"CVE": "CVE-2026-0001"}, "Vulnerability POAM"),
    ({"Plugin ID": "1234", "Scanner": "Tenable.sc"}, "Vulnerability POAM")])
def test_d3_does_not_misroute_identified_findings(extra, route):
    """Identified Compliance (control), Application (AppSec schema), CVE or Plugin ID rows keep their own route."""
    n = G.normalize_rows([_d3("Medium", **extra)], {}, {})[0]
    assert n["ExpectedRoute"] == route and n["Flags"] == ""


def test_blank_row_and_import_placeholders_are_not_findings():
    rows = [{"SourceFile": "STIG_export.csv", "SourcePath": "p", "SourceRow": 3, "ImportStatus": "Imported", "Plugin ID": "", "Severity": ""},
            {"SourceFile": "STIG_bad.csv", "SourcePath": "p", "ImportStatus": "ERROR", "ImportError": "x", "SourceRow": 1}]
    for n in G.normalize_rows(rows, {}, {}):
        # A file name with "STIG" used to make an empty row a Compliance POAM row.
        assert (n["SourceFamily"], n["ExpectedRoute"], n["RouteReason"]) == ("Informational", "Source Pivot Only", G.A27B_REASON_BLANK)


# ------------------------------------------------------------------ minors
def test_python_ordinal_is_utf16():
    rows = [{"Severity": "High", "Plugin ID": p, "POAMRowKey": "k"} for p in ("\uff21", "\U0001F600")]
    assert [r["Plugin ID"] for r in G._lite_vuln_ordered(rows)] == ["\U0001F600", "\uff21"]


# ------------------------------------------------------------------ the a27b fixture, Python lane
EXPECTED_WARNINGS = [
    {"SourceFile": "10-not-a-scan-export.csv", "ImportStatus": "Imported_NOHEADER", "Rows": 2, "Warnings": ["NOHEADER"]},
    {"SourceFile": "11-inventory-without-id-column.csv", "ImportStatus": "Imported_NOIDCOLUMN", "Rows": 1, "Warnings": ["NOIDCOLUMN"]},
    {"SourceFile": "12-header-only.csv", "ImportStatus": "Imported_NOROWS", "Rows": 0, "Warnings": ["NOROWS"]},
    {"SourceFile": "13-zero-bytes.csv", "ImportStatus": "Imported_NOHEADER_NOROWS", "Rows": 0, "Warnings": ["NOHEADER", "NOROWS"]},
]


def test_fixture_is_the_generator_output():
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import make_a27b_parity_fixture as mk
    finally:
        sys.path.pop(0)
    files = mk.files()
    assert sorted(files) == sorted(p.name for p in FIXTURE.glob("*.csv"))
    for name, data in files.items():
        assert (FIXTURE / name).read_bytes() == data, name


def test_fixture_static_build(tmp_path):
    out = tmp_path / "out"
    result = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(FIXTURE), "--out-dir", str(out), "--run-id", "A27B",
                             "--environment", "TEST", "--static-only"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-3000:]
    gate = json.loads(next(out.glob("*_GATE_RESULT.json")).read_text(encoding="utf-8"))
    safety = gate["metrics"]["input_safety"]
    assert safety["import_warnings"] == EXPECTED_WARNINGS and safety["import_warning_files"] == 4
    assert safety["redecoded_files"] == []                                       # 06 stays UTF-8, 07 is not UTF-16
    assert safety["preamble_skipped_files"] == [{"SourceFile": "08-preamble-two-header-words.csv", "HeaderLine": 4},
                                                {"SourceFile": "09-preamble-35-lines.csv", "HeaderLine": 36}]
    wb = load_workbook(static_workbook(out), read_only=True, data_only=True)
    try:
        def rows(name):
            header, *data = wb[name].values
            return [dict(zip(header, r)) for r in data if any(v is not None for v in r)]
        vuln = {r["Plugin ID"]: r for r in rows("Vulnerability POAM") if r["Plugin ID"]}
        assert vuln["270001"]["Plugin Output"] == "Installed extension: Smile \U0001F600"
        assert vuln["270006"]["Plugin Output"].endswith(" ... (+7263 more characters)")      # 40000 - (32738 - 1): the cut steps back off the pair
        assert vuln["270007"]["Host (IP)"].startswith("\U0001F600-host")                       # UTF-16 ordinal
        assert vuln["270101"]["Plugin Output"] == "A canonical spelling wins"
        assert vuln["270102"]["Plugin Output"] == "B canonical spelling wins"
        assert vuln["270103"]["Plugin Output"] == "C only the upper-case copy has a value"
        assert vuln["270501"]["Plugin Output"] == "reserved headers kept as data"
        assert vuln["270601"]["Plugin Output"] == "caf\u00e9 \ufffd already replaced upstream"
        for p in ("270701", "270801", "270901", "271401"):
            assert p in vuln, p
        unclassified = [r for r in rows("Vulnerability POAM") if not r["Plugin ID"]]
        assert sorted(r["Severity"] for r in unclassified) == ["Critical", "High"] and all(r["Flags"] == UNCLASSIFIED for r in unclassified)
        assert vuln["CVE-2026-27040"]["Flags"] is None
        nc = rows("Needs Classification")
        assert sorted((r["SourceFile"], r["Severity"]) for r in nc) == sorted(
            [("04-d3-severity-matrix.csv", s) for s in ("Medium", "Low", "Info", "Unknown")]
            + [("10-not-a-scan-export.csv", "Unknown")] * 2 + [("11-inventory-without-id-column.csv", "Unknown")])
        assert [r["Compliance Title"] for r in rows("Compliance POAM")] == ["D3 identified compliance check"]
        assert len(rows("Application POAM")) == 1
        base = {r["Control Reference"]: r for r in rows("Compliance Baseline")}
        hosts = base["SV-271501r1_rule"]["Host (IP)"]
        assert hosts.endswith(" more)") and len(hosts) <= 32767
        # Golden EV2 digest of the complete deterministic 15-compliance-baseline-caps.csv row,
        # no discarded evidence marker (A28).
        assert base["SV-271502r1_rule"]["EvidenceVariantKeyList"] == "EV2.80250:7967DA821BD684D231033E6DEA39EF"
        assert {r["RouteResult"] for r in rows("Route Reconciliation")} == {"PASS"}
    finally:
        wb.close()
