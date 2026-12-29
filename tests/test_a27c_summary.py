"""a27c (RC2 F3): Executive Summary correctness (R4 F2, ChatGPT M12) and the new cards.

Distinct counts. Business rule (both lanes): the number of distinct non-blank values among the
qualifying rows, compared case-insensitively (Excel's text equality) on their first 120 characters.
A '*', '?' or '~' is an ordinary character, numeric-looking text is text ("1.1" and "1.10" differ,
"01" and "1" differ) and a leading operator is text ("<5", "=1"). RC1's COUNTIFS formula broke every
one of these. The new formula is non-volatile (direct references, re-applied after the native loads).
LibreOffice evaluates the real formulas; each must equal the business-rule value derived by hand.
"""
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from test_rules import GEN, _load_generator
import es_recalc_helper as recalc

ROOT = Path(__file__).resolve().parents[1]
needs_lo = pytest.mark.skipif(recalc.soffice() is None, reason="LibreOffice not installed")
DASH = "\u2013"


def _data(g, comp_rows, base_rows, vul_rows=()):
    def row(headers, **kw):
        r = {h: "" for h in headers}
        r.update(kw)
        return r
    comp = [row(g.COMP_HEADERS, **{"Plugin ID": p, "Control Reference": c, "Status": st, "FindingKey": fk, "CAT": "CAT II",
                                   "Severity": "High", "SLAStatus": "OVERDUE", "Host (IP)": "h", "RemediationSteps": "x"})
            for p, c, st, fk in comp_rows]
    base = [row(g.BASELINE_HEADERS, **{"Plugin ID": p, "Control Reference": c, "FindingKey": fk, "Status": "Closed"})
            for p, c, fk in base_rows]
    vul = [row(g.VULN_HEADERS, **{"Plugin ID": p, "Status": st, "FindingKey": fk, "Severity": "High", "SLAStatus": "OVERDUE",
                                  "Host (IP)": "h", "RemediationSteps": "x"}) for p, st, fk in vul_rows]
    return {"Source Pivot": [{"SourceFile": "a.csv", "SourceRow": 2}], "Vulnerability POAM": vul, "Compliance POAM": comp,
            "Application POAM": [], "Compliance Baseline": base, "Needs Classification": [], "Route Reconciliation": []}


LONG = "X" * 130
# (Plugin ID, Control Reference, Status, FindingKey) on the Compliance POAM
COMP = [("A*", "AC-1", "Open", "k1"), ("AB", "ac-1", "Open", "k2"), ("~*", "1.1", "Open", "k3"), ("1.1", "1.10", "Open", "k4"),
        ("1.10", "01", "Open", "k5"), ("ab", "1", "Open", "k6"), ("X", "<5", "Closed", "k7"), ("X", "=1", "Open", "k8"),
        ("", "?", "Open", "k9"), ("Y", "A?", "Open", ""), ("?", "A~", "Open", "k10"), ("Z", "Z", "closed", "k11"),
        ("<5", LONG + "1", "Open", "k12"), ("=1", LONG + "2", "Open", "k13"), ("01", "", "Open", "k14"), ("1", "AC-1", "Open", "k15"),
        ("A?", "AC-1", "Closed - pending verification", "k16")]
# Open rows: FindingKey present and Status not "Closed" (any case). Excluded: k7, k11 (closed), Y (no FindingKey).
# Plugin IDs (non-blank) of open rows: A*, AB, ~*, 1.1, 1.10, ab(=AB), X(k8), ?, <5, =1, 01, 1, A? -> 12 distinct.
OPEN_PLUGINS = 12
# Control References of open rows: AC-1 (=ac-1, k15, k16), 1.1, 1.10, 01, 1, =1, ?, A~, LONG+1/LONG+2 (same first 120) -> 9.
OPEN_CONTROLS = 9
BASE = [("100", "CCI-1", "b1"), ("100", "cci-1", "b2"), ("1E2", "CCI-2", "b3"), ("1e2", "CCI-3", "b4"), ("0100", "", "b5")]
# Baseline (no conditions): Plugin IDs 100, 1E2 (= 1e2, case-insensitive; never the number 100), 0100 -> 3; controls CCI-1..3 -> 3.
BASE_PLUGINS, BASE_CONTROLS = 3, 3


def _registry(g, wb):
    return {r[0]: r for r in wb[g.ES_SOURCE_SHEET].iter_rows(min_row=2, values_only=True) if r and r[0]}


def test_python_business_rule_values():
    g = _load_generator()
    wb = g.create_base_workbook(_data(g, COMP, BASE), [], [], "SYN", "TEST", "", "", [])
    build = {k: r[6] for k, r in _registry(g, wb).items()}
    assert build["compliance.open_plugins"] == OPEN_PLUGINS
    assert build["compliance.open_controls"] == OPEN_CONTROLS
    assert build["compliance.baseline_plugins"] == BASE_PLUGINS
    assert build["compliance.baseline_controls"] == BASE_CONTROLS
    # RC1's COUNTIFS emulation (kept for reference) gave fractions and errors here
    assert g._es_python_distinct([{"P": v} for v in ("A*", "AB")], "P", []) == 1.5
    assert g.a27c_python_distinct([{"P": v} for v in ("A*", "AB")], "P", []) == 2
    assert g._es_python_distinct([{"P": "~*"}], "P", []) == "#DIV/0!"
    assert g.a27c_python_distinct([{"P": "~*"}], "P", []) == 1
    assert g.a27c_python_distinct([{"P": "1.1"}, {"P": "1.10"}, {"P": "01"}, {"P": "1"}], "P", []) == 4


@needs_lo
def test_spreadsheet_engine_agrees_on_awkward_values(tmp_path):
    g = _load_generator()
    wb = g.create_base_workbook(_data(g, COMP, BASE), [], [], "SYN", "TEST", "", "", [])
    assert g.es_validate_live_summary(wb) == []
    path = tmp_path / "syn.xlsx"
    wb.save(path)
    got = recalc.computed_summary(g, recalc.recalc(path, tmp_path / "lo"))
    for key, want in (("compliance.open_plugins", OPEN_PLUGINS), ("compliance.open_controls", OPEN_CONTROLS),
                      ("compliance.baseline_plugins", BASE_PLUGINS), ("compliance.baseline_controls", BASE_CONTROLS),
                      ("vulnerability.open_plugins", 0), ("application.open_plugins", 0)):
        assert got[key][0] == want and got[key][1] == want, (key, got[key][:2])
    ratio = round(BASE_PLUGINS / (OPEN_PLUGINS + BASE_PLUGINS), 4)
    assert got["compliance.completion_by_plugin"][0] == ratio and abs(got["compliance.completion_by_plugin"][1] - ratio) < 1e-9


@needs_lo
@pytest.mark.parametrize("n", [1, 2])
def test_one_and_two_row_tables(tmp_path, n):
    """An empty query table keeps one blank row, and a one-row table makes the key a scalar."""
    g = _load_generator()
    comp = [("P1", "C1", "Open", "k1"), ("P1", "C2", "Open", "k2")][:n]
    wb = g.create_base_workbook(_data(g, comp, []), [], [], "SYN", "TEST", "", "", [])
    path = tmp_path / "one.xlsx"
    wb.save(path)
    got = recalc.computed_summary(g, recalc.recalc(path, tmp_path / "lo"))
    assert got["compliance.open_plugins"][:2] == (1, 1)
    assert got["compliance.open_controls"][:2] == (n, n)
    assert got["compliance.baseline_plugins"][:2] == (0, 0)


def test_distinct_formulas_are_non_volatile_and_validated():
    g = _load_generator()
    wb = g.create_base_workbook(_data(g, COMP, BASE), [], [], "SYN", "TEST", "", "", [])
    reg = {k: r[4] for k, r in _registry(g, wb).items()}
    ws = wb[g.ES_SHEET]
    assert set(g.A27C_DIRECT_METRIC_KEYS) <= set(reg)
    for key in g.A27C_DIRECT_METRIC_KEYS:
        f = ws[reg[key]].value
        assert "INDIRECT" not in f and "COUNTIF" not in f and "OFFSET" not in f and "MATCH(" in f
        assert len(f) < 8000 and "_xlfn" not in f
    # the validator rejects RC1's volatile COUNTIFS form in a distinct cell, and a direct ref elsewhere
    old = "=" + g.es_distinct_formula("tblCompliancePOAM", "Plugin ID", [])
    assert g.a27c_validate_direct_metric("compliance.open_plugins", old)
    ws[reg["compliance.open_plugins"]] = old
    ws[reg["workload.source_rows"]] = '=COUNTIFS(tblRawSource[SourceFile],"<>")'
    problems = g.es_validate_live_summary(wb)
    assert any("compliance.open_plugins" in p for p in problems)
    assert any("workload.source_rows uses a direct structured reference" in p for p in problems)


def test_native_build_reapplies_the_direct_formulas(tmp_path):
    g = _load_generator()
    wb = g.create_base_workbook(_data(g, COMP, BASE), [], [], "SYN", "TEST", "", "", [])
    path = tmp_path / "s.xlsx"
    wb.save(path)
    formulas = g.a27c_read_direct_summary_formulas(path)
    assert len(formulas) == 6 and all(f.startswith("=") and "MATCH(" in f for f in formulas.values())

    class Rng:
        def __init__(self):
            self.Formula = "=#REF!"
    cells = {a: Rng() for a in formulas}
    fake = SimpleNamespace(Worksheets=lambda name: SimpleNamespace(Range=lambda a: cells[a]))
    marks = []
    g._a27c_post_load_summary_formulas_com(fake, formulas, lambda stage, **kw: marks.append(stage))
    # a27f: entered with Formula2 (array semantics); .Formula would gain implicit intersection natively
    assert {a: getattr(r, "Formula2", None) for a, r in cells.items()} == formulas and marks == ["A27C_SUMMARY_FORMULAS_DONE"]
    with pytest.raises(RuntimeError):
        g._a27c_post_load_summary_formulas_com(fake, {}, None)  # fail closed: never leave #REF! silently
    checks = g._clean_build_integrity_gate()
    assert checks["com_reapplies_summary_direct_formulas"] is True
    assert checks["summary_distinct_counts_exact_and_non_volatile"] is True
    assert checks["summary_has_conflict_and_noheader_cards"] is True
    assert checks["companion_deferred_to_workflow_gate"] is True and checks["gate_result_records_provenance"] is True


# ---------------------------------------------------------------- new cards
def test_manual_state_cards_count_what_matchstatus_shows(monkeypatch):
    g = _load_generator()
    # RC2 integration (a27d): F1 emits two refusal statuses; the card counts both ("Conflict*").
    statuses = [f"Conflict {DASH} not applied", "Matched", f"Still detected {DASH} ID changed", f"Conflict {DASH} not applied",
                "No longer detected", "", f"Conflict {DASH} identity missing, not applied"]
    manual = [{**{h: "" for h in g.MANUAL_STATE_HEADERS}, "FindingKey": f"F{i}"} for i in range(len(statuses))]
    monkeypatch.setattr(g, "manual_state_match_report", lambda rows, data: {"aligned_statuses": statuses, "statuses": [s for s in statuses if s]})
    wb = g.create_base_workbook(_data(g, COMP, BASE), [], manual, "SYN", "TEST", "", "", [])
    reg = _registry(g, wb)
    assert reg["manual.conflict_not_applied"][6] == 3
    assert reg["manual.id_changed"][6] == 1
    assert reg["manual.no_longer_detected"][6] == 1  # RC1: always 0 (MatchStatus was not a known column)
    ws = wb[g.ES_SHEET]
    assert ws[reg["manual.conflict_not_applied"][4]].value == '=COUNTIFS(INDIRECT("tblManualState[MatchStatus]"),"Conflict*")'
    assert "ACTION" in ws["A18"].value and reg["manual.conflict_not_applied"][4] in ws["A18"].value
    assert g.A27C_MATCH_CONFLICT == f"Conflict {DASH} not applied" and g.A27C_MATCH_ID_CHANGED == f"Still detected {DASH} ID changed"


@needs_lo
def test_manual_state_cards_in_the_spreadsheet_engine(tmp_path, monkeypatch):
    """The COUNTIFS on MatchStatus (en dash) counts what the formula column shows."""
    g = _load_generator()
    statuses = [f"Conflict {DASH} not applied", "Matched", f"Still detected {DASH} ID changed", "No longer detected"]
    manual = [{**{h: "" for h in g.MANUAL_STATE_HEADERS}, "FindingKey": f"F{i}"} for i in range(len(statuses))]
    monkeypatch.setattr(g, "manual_state_match_report", lambda rows, data: {"aligned_statuses": statuses, "statuses": statuses})
    wb = g.create_base_workbook(_data(g, COMP, BASE), [], manual, "SYN", "TEST", "", "", [])
    ws = wb["Manual State"]
    col = [c.value for c in ws[1]].index("MatchStatus") + 1
    for i, st in enumerate(statuses, start=2):  # stand-in for F1's formula results
        ws.cell(i, col).value = st
    path = tmp_path / "ms.xlsx"
    wb.save(path)
    got = recalc.computed_summary(g, recalc.recalc(path, tmp_path / "lo"))
    for key in ("manual.conflict_not_applied", "manual.id_changed", "manual.no_longer_detected"):
        assert got[key][0] == 1 and got[key][1] == 1, (key, got[key][:2])


def test_missing_input_column_fails_closed(monkeypatch):
    """RC1 wrapped Flags/ClosureCheck/MatchStatus counts in IFERROR(…,0): a renamed column read as 0."""
    g = _load_generator()
    monkeypatch.setattr(g, "VULN_HEADERS", [h for h in g.VULN_HEADERS if h != "ClosureCheck"])
    with pytest.raises(ValueError, match="required column missing"):
        g.create_base_workbook(_data(g, COMP, BASE), [], [], "SYN", "TEST", "", "", [])


def test_import_warning_file_counts_follow_f2_tokens():
    """F2's per-row ImportStatus: 'Imported_' + tokens in the order CP1252|UTF16LE|UTF16BE, HEADERLINE<n>,
    NOHEADER, NOIDCOLUMN, NOROWS; a NOROWS file keeps one placeholder row. Count FILES, by inclusion-exclusion."""
    g = _load_generator()
    man = [{"RowImportStatus": "Imported_NOHEADER", "Rows": 3}, {"RowImportStatus": "Imported_CP1252_NOHEADER_NOIDCOLUMN", "Rows": 2},
           {"RowImportStatus": "Imported_NOROWS", "Rows": 0}, {"RowImportStatus": "Imported_NOHEADER_NOROWS", "Rows": 0},
           {"RowImportStatus": "Imported_HEADERLINE3", "Rows": 4}, {"ImportStatus": "ERROR", "Rows": 0}, {"RowImportStatus": "Imported", "Rows": 9}]
    ctx = g._ESContext({"Source Pivot": []}, man, [])
    wb = g.Workbook()
    b = g._ESBuilder(wb.active, ctx)
    g.a27c_add_summary_cards(wb.active, b, ctx)
    assert b.values["input.noheader_files"] == 3
    assert b.values["input.warning_files"] == 4
    f = wb.active[b.cells["input.warning_files"]].value
    for pat in ("*NOHEADER*", "*NOIDCOLUMN*", "*NOROWS*", "*NOHEADER*NOIDCOLUMN*NOROWS*", "*NOHEADER*NOIDCOLUMN*", "*NOHEADER*NOROWS*", "*NOIDCOLUMN*NOROWS*"):
        assert f'"{pat}"' in f
    assert '"<=2"' not in f
    # the formula's semantics, emulated on Raw Source rows (one row per file with SourceRow 1 or 2)
    rows = []
    for m in man:
        st = m.get("RowImportStatus") or m["ImportStatus"]
        if m["Rows"] or "NOROWS" in st or st == "ERROR":
            rows.append({"ImportStatus": st, "SourceRow": 2 if m["Rows"] else 1})
            rows += [{"ImportStatus": st, "SourceRow": 3 + i} for i in range(max(m["Rows"] - 1, 0))]
    cnt = lambda pat: sum(g._es_python_countifs(rows, [("SourceRow", sr), ("ImportStatus", pat)]) for sr in ("2", "1"))
    plus = sum(cnt(p) for p in ("*NOHEADER*", "*NOIDCOLUMN*", "*NOROWS*", "*NOHEADER*NOIDCOLUMN*NOROWS*"))
    minus = sum(cnt(p) for p in ("*NOHEADER*NOIDCOLUMN*", "*NOHEADER*NOROWS*", "*NOIDCOLUMN*NOROWS*"))
    assert plus - minus == 4 and cnt("*NOHEADER*") == 3


@pytest.fixture(scope="module")
def noheader(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("noheader")
    inp = tmp / "in"
    inp.mkdir()
    edge = ROOT / "testdata" / "FORGE_A25_EDGE" / "inputs"
    (inp / "a.csv").write_bytes((edge / "01-vulnerability-both-aliases.csv").read_bytes())
    # no recognisable header: line 1 is read as the header (flagged NOHEADER); two data lines
    (inp / "b.csv").write_bytes(b"alpha,beta,gamma\r\n1,2,3\r\n4,5,6\r\n")
    out = tmp / "out"
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(inp), "--out-dir", str(out), "--run-id", "NH",
                        "--environment", "TEST", "--static-only"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    res = json.loads(next(out.glob("*_GATE_RESULT.json")).read_text(encoding="utf-8"))
    return SimpleNamespace(input=inp, xlsx=Path(res["final_workbook"]), gate=res)


def test_noheader_card_python(noheader):
    m = noheader.gate["metrics"]
    assert m["input_safety"]["header_not_recognized_files"] == ["b.csv"]
    assert m["executive_summary"]["input.noheader_files"] == 1
    assert m["executive_summary"]["input.warning_files"] == 1


@needs_lo
def test_noheader_card_in_the_spreadsheet_engine(noheader, tmp_path):
    g = _load_generator()
    filled = recalc.fill_raw_source(g, noheader.xlsx, noheader.input, tmp_path / "in.xlsx")
    got = recalc.computed_summary(g, recalc.recalc(filled, tmp_path / "lo"))
    assert got["input.noheader_files"][:2] == (1, 1) and got["input.warning_files"][:2] == (1, 1)
    bad = {k: v[:2] for k, v in got.items() if not g.es_values_match(v[0], v[1])}
    assert not bad


def test_summary_never_mentions_reopened():
    """D6: the Reopened status is dropped; the summary must not count or label it."""
    g = _load_generator()
    wb = g.create_base_workbook(_data(g, COMP, BASE), [], [], "SYN", "TEST", "", "", [])
    text = " ".join(str(c.value) for name in (g.ES_SHEET, g.ES_SOURCE_SHEET) for row in wb[name].iter_rows() for c in row if c.value is not None)
    assert "reopen" not in text.lower()


def test_an_excel_error_never_matches_in_the_build_check():
    g = _load_generator()
    assert not g.es_values_match("#DIV/0!", "#DIV/0!")
    assert not g.es_values_match("#DIV/0!", -2146826281)
    assert not g.es_values_match(3, -2146826265)
    assert g.es_values_match(3, 3.0)
