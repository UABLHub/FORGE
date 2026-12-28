"""a26d: the Executive Summary is live worksheet formulas over the six loaded tables.

Behaviour covered:
- every summary number is a formula, reads only real loaded tables (by INDIRECT text, so the
  native build's ListObject delete/re-create cannot turn it into #REF!), and the tracker lists
  exactly the six loaded tables;
- the Python numbers (BuildValue / GATE_RESULT) are right on the mirror and the edge fixture,
  checked against independent counts of the written sheets AND against LibreOffice evaluating
  the formulas themselves;
- the COUNTIFS emulation matches spreadsheet semantics on awkward values;
- the Dev gate fails when Excel's live values differ from Python's or Excel did not recalculate.
"""
import collections
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from openpyxl import load_workbook
from openpyxl.worksheet.table import Table

from test_rules import GEN, _load_generator
import es_recalc_helper as recalc

ROOT = Path(__file__).resolve().parents[1]
MIRROR_ZIP = ROOT / "testdata" / "FORGE_PROD_MIRROR_Run01.zip"
EDGE_INPUT = ROOT / "testdata" / "FORGE_A25_EDGE" / "inputs"
spec = importlib.util.spec_from_file_location("gate", ROOT / "tools" / "dev_workflow_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
needs_lo = pytest.mark.skipif(recalc.soffice() is None, reason="LibreOffice not installed")


def build(input_dir, out, run_id):
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(input_dir), "--out-dir", str(out),
                        "--run-id", run_id, "--environment", "TEST", "--static-only"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    gate_result = json.loads(next(out.glob("*_GATE_RESULT.json")).read_text(encoding="utf-8"))
    return Path(gate_result["final_workbook"]), gate_result


@pytest.fixture(scope="module")
def mirror(tmp_path_factory):
    import zipfile
    root = tmp_path_factory.mktemp("mirror")
    with zipfile.ZipFile(MIRROR_ZIP) as z:
        z.extractall(root)
    inp = next(p for p in root.iterdir() if p.is_dir())
    xlsx, result = build(inp, root / "out", "R01")
    return SimpleNamespace(input=inp, xlsx=xlsx, gate=result, root=root)


@pytest.fixture(scope="module")
def edge(tmp_path_factory):
    root = tmp_path_factory.mktemp("edge")
    xlsx, result = build(EDGE_INPUT, root / "out", "EDGE")
    return SimpleNamespace(input=EDGE_INPUT, xlsx=xlsx, gate=result, root=root)


def sheet_rows(wb, name):
    header, *rows = wb[name].values
    return [dict(zip(header, r)) for r in rows if any(v not in (None, "") for v in r)]


def table_columns(wb):
    out = {}
    for ws in wb.worksheets:
        for tbl in ws.tables.values():
            header_cells = ws[tbl.ref][0]
            out[tbl.displayName] = [c.value for c in header_cells]
    return out


# ---------------------------------------------------------------- formula contract
def test_formulas_present_and_point_at_real_tables(mirror):
    g = _load_generator()
    wb = load_workbook(mirror.xlsx)
    assert g.es_validate_live_summary(wb) == []
    cols = table_columns(wb)
    m_raw = g.build_pq_queries(Path("."))["qry_RawSource"]
    optional = {g.ES_OPTIONAL_INPUTS["unclassified_flag"][0], g.ES_OPTIONAL_INPUTS["closure_flag_column"],
                g.ES_OPTIONAL_INPUTS["manual_detection"][0]}
    ws = wb[g.ES_SHEET]
    reg = sheet_rows(wb, g.ES_SOURCE_SHEET)
    assert len(reg) >= 80 and len({r["MetricKey"] for r in reg}) == len(reg)
    seen_tables = set()
    for r in reg:
        f = ws[r["Cell"]].value
        assert isinstance(f, str) and f.startswith("=") and ws[r["Cell"]].data_type == "f", r
        assert r["LiveValue"] == f"='Executive Summary'!{r['Cell']}"
        for tbl, col in re.findall(r'INDIRECT\("(tbl\w+)\[([^\]]+)\]"\)', f):
            seen_tables.add(tbl)
            assert tbl in g.ES_ALLOWED_TABLES
            assert tbl in cols, f"{tbl} is not a table in the workbook"
            if col in optional:
                # a27c (RC2): the inputs are integrated, so a missing column must show as #REF! (fail
                # closed), never as an IFERROR 0. RC1 required the guard; that expectation is reversed.
                assert "IFERROR(" not in f, f"input {col} must not be IFERROR-guarded: {f}"
            elif tbl == "tblRawSource":
                assert f'"{col}"' in m_raw, f"qry_RawSource does not emit {col}"
            else:
                assert col in cols[tbl], f"{tbl} has no column {col}"
        # direct structured references become #REF! when COM re-creates the tables; a27c (RC2): only the
        # six exact distinct counts use them (non-volatile), and the native build re-applies them.
        if r["MetricKey"] in g.A27C_DIRECT_METRIC_KEYS:
            assert "INDIRECT(" not in f and "COUNTIF" not in f, f
            for tbl, col in re.findall(r"\b(tbl\w+)\[([^\]]+)\]", f):
                seen_tables.add(tbl)
                assert tbl in g.ES_ALLOWED_TABLES and col in cols[tbl], (tbl, col)
        else:
            assert not re.search(r"\btbl\w+\[", re.sub(r'INDIRECT\("[^"]*"\)', "", f)), f
    assert seen_tables == set(g.ES_ALLOWED_TABLES)
    assert [ws.cell(r, 1).value for r in range(46, 52)] == list(g.LITE_OUTPUT_LOADS)
    assert ws["C52"].value == "CONNECTION ONLY" and ws["C53"].value == "CONNECTION ONLY"
    text = " ".join(str(c.value) for row in ws.iter_rows() for c in row if c.value is not None)
    assert "SourcePivot" not in text and "tblExecutiveSummarySource" not in text
    assert len(ws._charts) == 4


def test_no_loaded_query_added_and_no_query_reads_the_summary():
    g = _load_generator()
    assert len(g.LITE_OUTPUT_LOADS) == 6
    for name, body in g.build_pq_queries(Path(".")).items():
        assert 'Name="tblExecutiveSummarySource"' not in body, name
        assert "Executive Summary" not in body or name == "qry_ExecutiveSummarySource", name


def test_release_check_rejects_a_static_or_direct_reference_summary():
    g = _load_generator()
    empty = {k: [] for k in ("Source Pivot", "Vulnerability POAM", "Compliance POAM", "Application POAM",
                             "Compliance Baseline", "Needs Classification", "Route Reconciliation")}
    wb = g.create_base_workbook(empty, [], [], "T", "TEST", "", "", [])
    assert g.es_validate_live_summary(wb) == []
    ws = wb[g.ES_SHEET]
    ws["D12"] = "=COUNTIFS(tblVulnerabilityPOAM[Status],\"<>Closed\")"
    assert any("direct structured reference" in p for p in g.es_validate_live_summary(wb))
    ws["D12"] = 560
    assert any("not a formula" in p for p in g.es_validate_live_summary(wb))
    ws["D12"] = '=COUNTIFS(INDIRECT("tblNormalizedSource[Status]"),"x")'
    assert any("static or connection-only" in p for p in g.es_validate_live_summary(wb))
    wb2 = g.create_base_workbook(empty, [], [], "T", "TEST", "", "", [])
    wb2[g.ES_SHEET]["D15"] = "=A15"
    assert any("route exceptions" in p for p in g.es_validate_live_summary(wb2))


# ---------------------------------------------------------------- Python numbers
def independent_counts(wb):
    """The headline numbers counted straight from the written sheets, without FORGE code."""
    vul, comp, app = (sheet_rows(wb, s) for s in ("Vulnerability POAM", "Compliance POAM", "Application POAM"))
    base, nc = sheet_rows(wb, "Compliance Baseline"), sheet_rows(wb, "Needs Classification")
    is_open = lambda r: str(r.get("Status") or "").lower() != "closed"
    out = {
        "workload.vulnerability_poam_open_rows": sum(map(is_open, vul)),
        "workload.compliance_poam_open_rows": sum(map(is_open, comp)),
        "workload.application_poam_rows": len(app),
        "compliance.baseline_rows": len(base),
        "routing.needs_classification": len(nc),
        "routing.route_exceptions": len(nc),  # no Unclassified flag column before W2
        "sla.overdue.all_poams": sum(1 for r in vul + comp + app if is_open(r) and r.get("SLAStatus") == "OVERDUE"),
        "sla.due_soon.all_poams": sum(1 for r in vul + comp + app if is_open(r) and r.get("SLAStatus") == "Due Soon"),
        "vulnerability.open_plugins": len({r["Plugin ID"] for r in vul if is_open(r) and r.get("Plugin ID")}),
        "compliance.baseline_plugins": len({r["Plugin ID"] for r in base if r.get("Plugin ID")}),
        "tracker.overall": "PASS",
    }
    for sev, n in collections.Counter(r["Severity"] for r in vul if is_open(r)).items():
        out[f"vulnerability.open_rows.{sev.lower()}"] = n
    for cat, n in collections.Counter(r["CAT"] for r in comp if is_open(r)).items():
        out[f"compliance.open_rows.{cat.lower().replace(' ', '_')}"] = n
    return out


def test_python_numbers_on_the_mirror(mirror):
    es = mirror.gate["metrics"]["executive_summary"]
    cells = mirror.gate["metrics"]["executive_summary_cells"]
    assert set(es) == set(cells) and len(es) >= 80
    # the pinned mirror counts (10923 / 560 / 123 / 97)
    assert es["workload.source_rows"] == mirror.gate["metrics"]["source_rows"] == 10923
    assert es["tracker.tblVulnerabilityPOAM.rows"] == 560
    assert es["tracker.tblCompliancePOAM.rows"] == 123
    assert es["tracker.tblComplianceBaseline.rows"] == 97
    assert es["workload.source_files"] == 24
    wb = load_workbook(mirror.xlsx, read_only=True)
    try:
        for key, value in independent_counts(wb).items():
            assert es[key] == value, key
    finally:
        wb.close()
    # values carried over from the previous (static) summary
    assert es["vulnerability.open_plugins"] == 280
    assert (es["compliance.completion_by_plugin"], es["compliance.completion_by_control"]) == (0.4409, 0.4805)
    # the registry (PYTHON_REFERENCE) and GATE_RESULT hold the same numbers
    g = _load_generator()
    assert {k: v["value"] for k, v in g.read_executive_summary_registry(mirror.xlsx).items()} == es


def test_python_numbers_on_the_edge_fixture(edge):
    es = edge.gate["metrics"]["executive_summary"]
    wb = load_workbook(edge.xlsx, read_only=True)
    try:
        for key, value in independent_counts(wb).items():
            assert es[key] == value, key
    finally:
        wb.close()
    assert es["workload.source_rows"] == edge.gate["metrics"]["source_rows"] == 7
    assert es["workload.source_files"] == 3
    assert es["routing.import_issues"] == 0


@needs_lo
@pytest.mark.parametrize("which", ["mirror", "edge"])
def test_spreadsheet_engine_computes_the_python_numbers(which, request, tmp_path):
    """LibreOffice evaluates the formulas themselves; each must equal the Python BuildValue."""
    fx = request.getfixturevalue(which)
    g = _load_generator()
    filled = recalc.fill_raw_source(g, fx.xlsx, fx.input, tmp_path / "in.xlsx")
    out = recalc.recalc(filled, tmp_path / "lo")
    got = recalc.computed_summary(g, out)
    bad = {k: v[:2] for k, v in got.items() if not g.es_values_match(v[0], v[1])}
    assert not bad
    assert len(got) == len(fx.gate["metrics"]["executive_summary"])


@needs_lo
def test_awkward_values_and_optional_inputs_match_in_both_lanes(tmp_path, monkeypatch):
    """Synthetic tables: mixed case, wildcards in Plugin IDs, pending-verification closures,
    blanks, and the optional W2/W3 columns present. Python == LibreOffice for every metric."""
    g = _load_generator()
    flag_col = g.ES_OPTIONAL_INPUTS["unclassified_flag"][0]
    fcol = g.ES_OPTIONAL_INPUTS["closure_flag_column"]
    det_col = g.ES_OPTIONAL_INPUTS["manual_detection"][0]
    monkeypatch.setattr(g, "VULN_HEADERS", g.VULN_HEADERS + [flag_col, fcol])
    monkeypatch.setattr(g, "MANUAL_STATE_HEADERS", g.MANUAL_STATE_HEADERS + [det_col])

    def v(i, plugin, sev, status, sla, **kw):
        row = {h: "" for h in g.VULN_HEADERS}
        row.update({"POAM ID": f"VUL{i:05d}", "Plugin ID": plugin, "Severity": sev, "Status": status, "SLAStatus": sla,
                    "FindingKey": f"FK{i}", "POAMRowKey": f"RK{i}", "Host (IP)": f"h{i} (192.0.2.{i})",
                    "RemediationSteps": "patch"})
        row.update(kw)
        return row

    vul = [v(1, "100", "High", "Open", "OVERDUE"), v(2, "100", "High", "In Progress", "OVERDUE"),
           v(3, "abc", "high", "open (new)", "Due Soon", RemediationSteps=""),
           v(4, "ABC", "High", "Open", "Due Soon"), v(5, "1*2", "High", "Open", "On Track"),
           v(6, "1x2", "High", "Open", "On Track", **{"Host (IP)": ""}),
           v(7, "200", "Critical", "Closed - pending verification", "OVERDUE", **{fcol: "Closure not confirmed by scan"}),
           v(8, "300", "Critical", "CLOSED", "Closed"),
           v(9, "", "Critical", "Open", "No Due Date", **{flag_col: "Unclassified - no Plugin ID"}),
           v(10, "400", "Medium", "Open", "Near Due", **{fcol: "Closure rejected: no justification"})]
    comp = [{**{h: "" for h in g.COMP_HEADERS}, "Plugin ID": p, "Control Reference": c, "CAT": cat, "Severity": "High",
             "Status": st, "SLAStatus": "OVERDUE", "FindingKey": f"CF{i}", "Host (IP)": "x", "RemediationSteps": "fix"}
            for i, (p, c, cat, st) in enumerate([("900", "CCI-000001", "CAT I", "Open"), ("900", "cci-000001", "CAT I", "Open"),
                                                  ("901", "", "CAT II", "Open"), ("902", "V-1234", "cat iii", "Closed")])]
    base = [{**{h: "" for h in g.BASELINE_HEADERS}, "Plugin ID": "900", "Control Reference": "CCI-000002", "FindingKey": "B1", "Status": "Closed"},
            {**{h: "" for h in g.BASELINE_HEADERS}, "Plugin ID": "905", "Control Reference": "", "FindingKey": "", "Compliance Title": "seed only", "Status": "Closed"}]
    nc = [{**{h: "" for h in g.NEEDS_CLASS_HEADERS}, "FindingKey": "N1", "RouteStatus": "Needs Classification"}]
    src = [{"SourceFile": "a.csv", "SourceRow": i} for i in range(2, 9)] + [{"SourceFile": "b.csv", "SourceRow": 1}]
    manual = [{**{h: "" for h in g.MANUAL_STATE_HEADERS}, "FindingKey": "FK99", det_col: "No longer detected"},
              {**{h: "" for h in g.MANUAL_STATE_HEADERS}, "FindingKey": "FK1", det_col: ""}]
    manifest = [{"SourceFile": "a.csv", "ImportStatus": "Imported"}, {"SourceFile": "b.csv", "ImportStatus": "ERROR"}]
    data = {"Source Pivot": src, "Vulnerability POAM": vul, "Compliance POAM": comp, "Application POAM": [],
            "Compliance Baseline": base, "Needs Classification": nc, "Route Reconciliation": []}
    # W1's writer stores any text starting with "=" as a string; the summary must not depend on it.
    real_writer = g.clear_and_write_sheet

    def w1_writer(ws, headers, rows, table_name=None):
        real_writer(ws, headers, rows, table_name)
        for row in ws.iter_rows(min_row=2):
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    c.data_type = "s"
    monkeypatch.setattr(g, "clear_and_write_sheet", w1_writer)
    wb = g.create_base_workbook(data, manifest, manual, "SYN", "TEST", "", "", [])
    assert g.es_validate_live_summary(wb) == []
    # Raw Source as qry_RawSource emits it (the static build leaves a placeholder there)
    idx = wb.sheetnames.index("Raw Source")
    wb.remove(wb["Raw Source"])
    ws = wb.create_sheet("Raw Source", idx)
    ws.append(["SourceFile", "SourcePath", "ImportStatus", "SourceRow"])
    for r in src:
        ws.append([r["SourceFile"], "/in", "ERROR" if r["SourceFile"] == "b.csv" else "Imported", r["SourceRow"]])
    ws.add_table(Table(displayName="tblRawSource", ref=f"A1:D{ws.max_row}"))
    path = tmp_path / "syn.xlsx"
    wb.save(path)
    got = recalc.computed_summary(g, recalc.recalc(path, tmp_path / "lo"))
    bad = {k: v[:2] for k, v in got.items() if not g.es_values_match(v[0], v[1])}
    assert not bad
    py = {k: v[0] for k, v in got.items()}
    # hand-checked expectations for the awkward cases
    assert py["workload.vulnerability_poam_open_rows"] == 9          # "CLOSED" (any case) is the only closed row
    assert py["closure.pending_verification"] == 1                   # stays open on its POAM (D1)
    assert py["closure.not_confirmed"] == 1 and py["closure.rejected"] == 1
    assert py["routing.unclassified_flagged"] == 1
    assert py["routing.route_exceptions"] == 2                       # 1 Needs Classification + 1 Unclassified
    assert py["routing.import_issues"] == 1
    # RC1 integration: MatchStatus is now a26c's live formula. Both synthetic rows carry only a FindingKey
    # (no POAM ID, POAMRowKey or host), so neither can match and both show "No longer detected";
    # LibreOffice evaluating the real formulas agrees (the both-lanes check above).
    assert py["manual.no_longer_detected"] == 2
    assert py["workload.source_files"] == 2 and py["workload.source_rows"] == 8
    assert py["vulnerability.open_rows.high"] == 6                   # "high" counts (case-insensitive)
    # a27c (RC2): the business rule, not COUNTIF semantics. Open rows' Plugin IDs: 100 (twice), abc/ABC
    # (one value, case-insensitive), 1*2 and 1x2 (two values: a * is a character, not a wildcard), 200
    # (pending verification stays open), 400; 300 is Closed and row 9 is blank -> 6. RC1 expected 5.5,
    # which encoded the wildcard miscount (ChatGPT M12).
    assert py["vulnerability.open_plugins"] == 6
    assert py["compliance.open_controls"] == 1                       # CCI-000001 == cci-000001
    assert py["compliance.baseline_rows"] == 2
    assert py["quality.missing_remediation"] == 1 and py["quality.missing_host"] == 1
    assert py["quality.missing_control_reference"] == 1
    assert py["sla.overdue.all_poams"] == 6 and py["tracker.overall"] == "PASS"


def test_criteria_emulation_semantics():
    g = _load_generator()
    m = g.xl_criteria_match
    assert m("Closed", "<>Closed") is False and m("closed", "<>Closed") is False and m(None, "<>Closed") is True
    assert m("", "") and m(None, "") and not m("x", "") and m("x", "<>") and not m("", "<>")
    assert m("Unclassified - no Plugin ID", "Unclassified*") and not m("Classified", "Unclassified*")
    assert m("19506", "19506") and m(19506, "19506") and m(19506.0, "19506") and not m("19506a", "19506")
    assert m("a*b", "a~*b") and not m("axb", "a~*b") and m("axb", "a?b")
    assert m("Closure rejected: x", "*rejected*") and m("CAT I", "cat i") and not m("CAT II", "CAT I")
    assert g._xl_round(0.44085, 4) == 0.4409 and g._xl_round(2.99999999, 4) == 3.0


# ---------------------------------------------------------------- gate and native check
def gate_expectations(es):
    return {"values": es["metrics"]["executive_summary"], "cells": es["metrics"]["executive_summary_cells"]}


def strict_ok_report(exp_summary):
    # a27c (RC2): a complete schema report whose table counts are the ones this summary describes
    # (the gate cross-checks the PQ tracker against its own counts).
    import gate_fixture
    counts = {q: exp_summary["values"][f"tracker.{t}.rows"] for t, q in gate.SUMMARY_TABLES.items()}
    rep, exp = gate_fixture.complete_report(counts), counts
    rep["exec_summary_expected"] = exp_summary
    rep["exec_summary_by_phase"] = {p: {"calculation_mode": -4105, "calculation_state": 0, "seconds": 0.4, "read_errors": [], "used_range_error_cells": 0,
                                        "values": {k: (float(v) if isinstance(v, int) else v) for k, v in exp_summary["values"].items()}}
                                    for p in gate.PHASES}
    return rep, exp


def failed_checks(rep, exp):
    return [c["check"] for c in gate.verdict(rep, exp, 180, 900, gate.A24_ORDER, gate.CONNECTION_ONLY, strict_phase=True) if not c["pass"]]


def test_gate_passes_when_excel_equals_python_and_reports_advisory_mismatch(edge, tmp_path):
    exp_summary = gate_expectations(edge.gate)
    gate_file = tmp_path / "x_GATE_RESULT.json"
    gate_file.write_text(json.dumps(edge.gate), encoding="utf-8")
    assert gate.load_summary_expectations(str(gate_file)) == exp_summary
    rep, exp = strict_ok_report(exp_summary)
    assert failed_checks(rep, exp) == []
    # one wrong number after T2 is advisory, and only that phase
    rep["exec_summary_by_phase"]["T2_clear_save_reopen_refresh"]["values"]["routing.needs_classification"] = 5.0
    # a27c: the wrong number also breaks the business rules (route exceptions, PQ tracker), same phase only
    assert failed_checks(rep, exp) == ["Executive Summary live values equal Python (T2_clear_save_reopen_refresh)",
                                       "Executive Summary satisfies the business rules (T2_clear_save_reopen_refresh)"]
    checks = gate.verdict(rep, exp, 180, 900)
    assert not gate.hard_failures(checks)
    assert len(gate.advisory_failures(checks)) == 2
    # an Excel error value (e.g. #REF! from a broken reference) never equals a number
    rep, exp = strict_ok_report(exp_summary)
    rep["exec_summary_by_phase"]["T3_refresh_all"]["values"]["workload.source_rows"] = -2146826265
    bad = gate.summary_mismatches(exp_summary["values"], exp_summary["cells"], rep["exec_summary_by_phase"]["T3_refresh_all"]["values"])
    assert bad == [{"metric": "workload.source_rows", "cell": "A12", "python": 7, "excel": "#REF!"}]
    assert "Executive Summary live values equal Python (T3_refresh_all)" in failed_checks(rep, exp)


def test_gate_fails_without_recalculation_or_reference(edge):
    exp_summary = gate_expectations(edge.gate)
    rep, exp = strict_ok_report(exp_summary)
    rep["exec_summary_by_phase"]["T1_refresh_in_order"]["calculation_state"] = 1  # still calculating
    assert failed_checks(rep, exp) == ["Executive Summary recalculated after T1_refresh_in_order"]
    rep, exp = strict_ok_report(exp_summary)
    rep["exec_summary_by_phase"]["T1_refresh_in_order"]["calculation_mode"] = -4135  # manual
    assert failed_checks(rep, exp) == ["Executive Summary recalculated after T1_refresh_in_order"]
    rep, exp = strict_ok_report(exp_summary)
    del rep["exec_summary_by_phase"]["T3_refresh_all"]
    assert failed_checks(rep, exp) == ["Executive Summary read after T3_refresh_all"]
    rep, exp = strict_ok_report(exp_summary)
    rep["exec_summary_expected"] = None
    assert "build manifest carries the live Executive Summary's Python values" in failed_checks(rep, exp)


class FakeRange:
    def __init__(self, value):
        self.Value = value


class FakeApp:
    def __init__(self):
        self.Calculation = -4135  # an operator left Excel in Manual
        self.calls = []
        self._state = 2

    @property
    def CalculationState(self):
        state, self._state = self._state, max(self._state - 1, 0)
        return state

    def CalculateFull(self):
        self.calls.append(("CalculateFull", self.Calculation))


def test_native_build_check_recalculates_then_compares(edge):
    g = _load_generator()
    expected = g.read_executive_summary_registry(edge.xlsx)
    app = FakeApp()
    cells = {spec["cell"]: spec["value"] for spec in expected.values()}
    cells[expected["routing.needs_classification"]["cell"]] = 3.0
    ws = SimpleNamespace(Range=lambda a: FakeRange(cells[a]))
    wb = SimpleNamespace(Application=app, Worksheets=lambda name: ws)
    res = g.es_check_live_values_com(wb, expected)
    assert app.calls == [("CalculateFull", -4105)]  # Automatic before the full recalculation
    assert res["calculation_state"] == 0 and res["compared"] == len(expected)
    assert [m["metric"] for m in res["mismatches"]] == ["routing.needs_classification"]
    src = __import__("inspect").getsource(g._excel_com_embed_inline)
    assert src.index("es_check_live_values_com(wb, es_expected)") < src.index("wb.SaveAs(str(xlsm_path), FileFormat=52)")


@pytest.mark.parametrize("live,blocker,advisory", [
    ({"compared": 98, "mismatches": [{"metric": "x", "python": 1, "excel": 2}],
      "excel_errors": [], "read_errors": [], "calculation_state": 0},
     None, "executive_summary_live_values_differ_from_python"),
    ({"compared": 98, "mismatches": [{"metric": "x", "python": 1, "excel": "#REF!"}],
      "excel_errors": [{"metric": "x", "cell": "A1", "excel": "#REF!"}], "read_errors": [], "calculation_state": 0},
     "executive_summary_live_excel_errors", None),
    ({"compared": 0, "mismatches": [], "excel_errors": [], "read_errors": [], "calculation_state": 0},
     "executive_summary_live_check_missing", None),
])
def test_native_build_summary_parity_is_advisory_but_excel_errors_hard(tmp_path, monkeypatch, live, blocker, advisory):
    """D9: native Excel is authoritative, but a missing or erroring native result blocks release."""
    g = _load_generator()
    xlsx = tmp_path / "stage.xlsx"
    monkeypatch.setattr(g, "build_static_workbook", lambda args: (xlsx, {}))
    monkeypatch.setattr(g, "excel_com_embed", lambda *a: {"success": True, "xlsm": str(xlsx), "release_package": {"ok": True},
                                                          "executive_summary_live_check": live})
    monkeypatch.setattr(g, "save_baseline_book", lambda *a: pytest.fail("fixture carries no companion"))
    monkeypatch.setattr(sys, "argv", ["forge", "--input-dir", str(tmp_path), "--out-dir", str(tmp_path), "--run-id", "M"])
    g.main()
    result = json.loads(next(tmp_path.glob("*GATE_RESULT.json")).read_text())
    if blocker:
        assert blocker in result["release_blockers"]
        assert result["release_status"] == "NOT_RELEASABLE"
    else:
        assert result["release_blockers"] == []
        assert result["release_status"] == "RELEASABLE_PENDING_DEV_BOX_GATES"
    if advisory:
        assert advisory in result["release_advisories"]
