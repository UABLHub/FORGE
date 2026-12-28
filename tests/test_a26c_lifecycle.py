"""a26c: lifecycle Status, scan-verified closure (D1), Reopened parity (H7), Manual State view (D2b).

Each rule is checked in the Python lane and in an emulated-M port of the generated M (anchor-checked),
plus one static end-to-end build that carries Manual State from a companion book.
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import openpyxl
import pytest

from test_rules import COMP_HEADERS, GEN, VULN_HEADERS, _load_generator, comp, static_workbook, vuln, write_csv

G = _load_generator()
Q = G.build_pq_queries(Path("."))
TODAY = dt.date(2026, 12, 28)
PENDING = "Closed \u2013 pending verification"


def anchor(name, *snippets):
    for s in snippets:
        assert s in Q[name], f"M anchor moved in {name}: {s!r} (re-check the emulation)"


def m_safe(v):
    return "" if v is None else str(v).strip()


def m_lifecycle(r, is_comp, run_date, window):
    """Emulated fxPOAMLifecycle (a line-by-line port of the generated M)."""
    anchor("fxPOAMLifecycle", 'closeReq = Text.StartsWith(ms, "CLOSED")',
           'if isCompliance and (just = "" or just = "PASSED") then "Justification missing or PASSED" else ""',
           'if admin = "" then "Admin Comments/Evidence missing" else ""',
           'if cdText = "" then "ClosureDate missing" else if cd = null then "ClosureDate is not a date" else if cd > runDate then "ClosureDate is in the future" else ""',
           'computed = if r[_Reopened] = true then "Reopened"', 'firstObs >= NewCutoff then "New" else "Open"',
           'notConfirmed = valid and hasLast and lastObs > cd', 'else if ms = "IN PROGRESS" then "In Progress"',
           'else if ms = "OPEN" then "Open"', '"Rejected: " & Text.Combine(reasons, "; ")',
           'NewCutoff = Date.AddDays(runDate, -newWindowDays)', PENDING,
           'Pending verification \u2013 scan has no Last Observed')
    ms = m_safe(r.get("_ManualStatus")).upper()
    close_req = ms.startswith("CLOSED")
    just = m_safe(r.get("Justification")).upper() if is_comp else ""
    admin = m_safe(r.get("Admin Comments/Evidence"))
    cd_raw = r.get("_ClosureDate")
    cd_text = m_safe(cd_raw)
    cd = None if cd_text == "" else G.parse_date(cd_raw)  # fxParseDate parity is pinned by A24B tests
    reasons = [x for x in [
        "Justification missing or PASSED" if is_comp and just in ("", "PASSED") else "",
        "Admin Comments/Evidence missing" if admin == "" else "",
        "ClosureDate missing" if cd_text == "" else "ClosureDate is not a date" if cd is None else
        "ClosureDate is in the future" if cd > run_date else ""] if x]
    valid = close_req and not reasons
    first, last = r.get("_FirstObserved"), r.get("_LastObserved")
    computed = ("Reopened" if r.get("_Reopened") is True else
                "New" if first not in (None, "") and first >= run_date - dt.timedelta(days=window) else "Open")
    has_last = last not in (None, "")
    not_conf = valid and has_last and last > cd
    status = ((("Closure not confirmed" if not_conf else PENDING)) if valid else computed if close_req else
              "In Progress" if ms == "IN PROGRESS" else "Open" if ms == "OPEN" else computed)
    check = (("Not confirmed" if not_conf else "Pending verification \u2013 scan has no Last Observed" if not has_last
              else "Pending verification") if valid else ("Rejected: " + "; ".join(reasons)) if close_req else "")
    return status, check


D = dt.date
CASES = [
    # (name, row, is_compliance, expected status, expected check)
    ("new within window", {"_FirstObserved": D(2026, 12, 1)}, False, "New", ""),
    ("new on window edge", {"_FirstObserved": D(2026, 11, 23)}, False, "New", ""),
    ("open after window", {"_FirstObserved": D(2026, 11, 22)}, False, "Open", ""),
    ("open without date", {}, False, "Open", ""),
    ("reopened beats new", {"_Reopened": True, "_FirstObserved": D(2026, 12, 20)}, True, "Reopened", ""),
    ("operator in progress", {"_ManualStatus": "IN PROGRESS", "_FirstObserved": D(2026, 12, 20)}, False, "In Progress", ""),
    ("operator open beats reopened", {"_ManualStatus": "OPEN", "_Reopened": True}, True, "Open", ""),
    ("legacy Open (New) is computed", {"_ManualStatus": "OPEN (NEW)", "_FirstObserved": D(2026, 1, 1)}, False, "Open", ""),
    ("vuln pending, last before closure", {"_ManualStatus": "CLOSED", "Admin Comments/Evidence": "KB123",
                                           "_ClosureDate": D(2026, 12, 20), "_LastObserved": D(2026, 12, 19)}, False, PENDING, "Pending verification"),
    ("pending on the same day", {"_ManualStatus": "CLOSED", "Admin Comments/Evidence": "KB",
                                 "_ClosureDate": "2026-12-20", "_LastObserved": D(2026, 12, 20)}, False, PENDING, "Pending verification"),
    ("pending, no Last Observed", {"_ManualStatus": "CLOSED", "Admin Comments/Evidence": "KB",
                                   "_ClosureDate": dt.datetime(2026, 12, 1)}, False, PENDING, "Pending verification \u2013 scan has no Last Observed"),
    ("not confirmed", {"_ManualStatus": "CLOSED", "Admin Comments/Evidence": "KB", "_ClosureDate": "12/01/2026",
                       "_LastObserved": D(2026, 12, 15)}, False, "Closure not confirmed", "Not confirmed"),
    ("compliance valid closure", {"_ManualStatus": "CLOSED", "Justification": "False Positive", "Admin Comments/Evidence": "ticket",
                                  "_ClosureDate": D(2026, 12, 1)}, True, PENDING, "Pending verification \u2013 scan has no Last Observed"),
    ("copied display status counts as Closed", {"_ManualStatus": PENDING.upper(), "Admin Comments/Evidence": "x",
                                                "_ClosureDate": D(2026, 12, 1)}, False, PENDING, "Pending verification \u2013 scan has no Last Observed"),
    ("rejected PASSED", {"_ManualStatus": "CLOSED", "Justification": "PASSED", "Admin Comments/Evidence": "x",
                         "_ClosureDate": D(2026, 12, 1), "_FirstObserved": D(2026, 1, 1)}, True, "Open", "Rejected: Justification missing or PASSED"),
    ("rejected everything", {"_ManualStatus": "CLOSED", "_Reopened": True}, True, "Reopened",
     "Rejected: Justification missing or PASSED; Admin Comments/Evidence missing; ClosureDate missing"),
    ("rejected bad date", {"_ManualStatus": "CLOSED", "Admin Comments/Evidence": "x", "_ClosureDate": "soon",
                           "_FirstObserved": D(2026, 12, 27)}, False, "New", "Rejected: ClosureDate is not a date"),
    ("rejected Excel serial number", {"_ManualStatus": "CLOSED", "Admin Comments/Evidence": "x", "_ClosureDate": 46000},
     False, "Open", "Rejected: ClosureDate is not a date"),
    ("rejected future date", {"_ManualStatus": "CLOSED", "Admin Comments/Evidence": "x", "_ClosureDate": D(2026, 12, 29)},
     False, "Open", "Rejected: ClosureDate is in the future"),
    ("vuln needs no justification", {"_ManualStatus": "CLOSED", "Admin Comments/Evidence": "x", "Justification": "",
                                     "_ClosureDate": D(2026, 12, 28)}, False, PENDING, "Pending verification \u2013 scan has no Last Observed"),
]


@pytest.mark.parametrize("name,row,is_comp,status,check", CASES, ids=[c[0] for c in CASES])
def test_every_status_transition_both_lanes(name, row, is_comp, status, check):
    assert G.a26c_lifecycle(dict(row), is_comp, TODAY, 35) == (status, check)
    assert m_lifecycle(dict(row), is_comp, TODAY, 35) == (status, check)


@pytest.mark.parametrize("value,expected", [(35, 35), ("7", 7), ("0", 0), (" 10 ", 10), ("", 35), (None, 35), ("-1", 35),
                                            ("2.5", 35), ("abc", 35), ("inf", 35), ("99999", 35), ("30.0", 30)])
def test_new_window_parameter(value, expected):
    anchor("fxNewWindowDays", 'params{[Parameter = "NewWindowDays"]}[Value]',
           'if n = null or n < 0 or n > 3650 or n <> Number.RoundDown(n) then 35 else n')
    assert G.a26c_new_window_days(value) == expected


def test_sla_pending_is_closed_others_by_due_date():
    norm = G.normalize_rows([vuln("300001", "High")], {}, {})
    data, _ = G.build_lifecycle_tables(norm, [], [{"POAMRowKey": norm[0]["POAMRowKey"], "Status": "Closed",
                                                   "Admin Comments/Evidence": "x", "ClosureDate": "2026-12-01"}], run_date=TODAY)
    row = data["Vulnerability POAM"][0]
    assert row["Status"] == PENDING and row["SLAStatus"] == "Closed"
    anchor("fxPOAMLifecycle", f'fxSLAStatus([DueDate], if [Status] = "{PENDING}" then "Closed" else [Status])')


# ------------------------------------------------------------------ Reopened (H7) in both lanes
def m_baseline_seed_kept(norm, seed):
    """Emulated qry_ComplianceBaseline seed anti-join on the open Compliance POAM identities."""
    anchor("qry_ComplianceBaseline", 'ActiveCompIds = Table.Buffer(Table.Distinct(', '="Compliance POAM" and fxSafeText(fxRecordFieldOrDefault(_,"Status",""))<>"Closed"',
           'JoinKind.LeftAnti', 'Combined = Table.Combine({Table.AddColumn(SeedColumns,')
    anchor("fxBaselineIdentity", '"CTRL|" & Text.Upper(c) & "|PLUGIN|" & Text.Upper(p)', '"FINDING|" & f')
    ident = lambda r: G.a26c_baseline_identity(r.get("Control Reference"), r.get("Plugin ID"), r.get("FindingKey"),
                                               r.get("Compliance Title"), r.get("Host (IP)"))
    active = {ident(r) for r in norm if r.get("ExpectedRoute") == "Compliance POAM" and m_safe(r.get("Status")) != "Closed"}
    return [s for s in seed if ident(s) not in active]


def test_reopened_seed_leaves_baseline_and_row_is_reopened_both_lanes():
    norm = G.normalize_rows([comp("900011", "High", "FAILED", host="h1"), comp("900012", "Low", "PASSED", host="h1")], {}, {})
    open_row = G.make_tables_lite(norm, [])["Compliance POAM"][0]
    seed = {h: open_row.get(h, "") for h in G.BASELINE_HEADERS}
    seed.update({"Status": "Closed", "Justification": "PASSED", "SourceRowCount": 1})
    data = G.make_tables_lite(norm, [seed])
    assert [r["Plugin ID"] for r in data["Compliance Baseline"]] == ["900012"]
    assert m_baseline_seed_kept(norm, [seed]) == []
    assert data["Compliance POAM"][0]["Status"] == "Reopened"
    anchor("qry_CompliancePOAM", 'Table.AddColumn(qry_BaselineSeed, "_BaselineIdentity"', '"_Reopened", each not Table.IsEmpty([_Seed])',
           'Lifecycle = fxPOAMLifecycle(WithReopen, true')
    assert 'Name="tblBaselineSeed"' not in Q["qry_CompliancePOAM"] and "qry_ComplianceBaseline" not in Q["qry_CompliancePOAM"]
    # A seed for a different check stays on the Baseline and is not Reopened.
    other = dict(seed, **{"Control Reference": "V-1", "Plugin ID": "1"})
    assert len(m_baseline_seed_kept(norm, [other])) == 1
    assert any(r["Control Reference"] == "V-1" for r in G.make_tables_lite(norm, [other])["Compliance Baseline"])


def test_closure_verified_on_baseline_when_check_now_passes():
    failing = G.normalize_rows([comp("900021", "High", "FAILED", output="Result: FAILED", host="h1")], {}, {})[0]
    passing = G.normalize_rows([comp("900021", "Low", "PASSED", output="Result: PASSED", host="h1")], {}, {})
    assert failing["FindingKey"] == passing[0]["FindingKey"] and failing["POAMRowKey"] != passing[0]["POAMRowKey"]
    manual = [{"POAMRowKey": failing["POAMRowKey"], "FindingKey": failing["FindingKey"], "Host (IP)": failing["Host (IP)"],
               "Status": "Closed", "Justification": "False Positive", "Admin Comments/Evidence": "Fixed by GPO", "ClosureDate": "2026-12-01"}]
    data, migrated = G.build_lifecycle_tables(passing, [], manual, run_date=TODAY)
    base = data["Compliance Baseline"][0]
    assert base["ClosureCheck"] == "Closure verified" and base["Admin Comments/Evidence"] == "Fixed by GPO"
    assert base["Status"] == "Closed" and base["Justification"] == "PASSED"
    assert migrated[0]["POAMRowKey"] == base["POAMRowKey"]
    anchor("fxBaselineClosureVerified", '"CLOSED"), type logical)', 'then "Closure verified" else ""')
    anchor("qry_ComplianceBaseline", "BaseManual = fxResolveManualMatches(CurrentColumns0,qry_ManualState)",
           '{"ClosureCheck", each CurrentFirstText(_,"ClosureCheck"), type text}',
           '{"Admin Comments/Evidence", each CurrentFirstText(_,"Admin Comments/Evidence"), type text}')


def test_manual_resolution_python_matches_old_reattach_rules():
    """Per-table resolution keeps the A11 rules: exact first, unique finding+host fallback, ambiguity applies nothing."""
    def cur(key, host, finding="Compliance|1"):
        return {"POAMRowKey": key, "FindingKey": finding, "Host (IP)": host}
    rows = [cur("new1", "HOST1"), cur("new2", "h2"), cur("new3", "h3"), cur("new4", "h3")]
    manual = [{"POAMRowKey": "old1", "FindingKey": "Compliance|1", "Host (IP)": "host1"},
              {"POAMRowKey": "new2", "FindingKey": "Compliance|1", "Host (IP)": "x"},
              {"POAMRowKey": "old2", "FindingKey": "Compliance|1", "Host (IP)": "h2"},
              {"POAMRowKey": "old3", "FindingKey": "Compliance|1", "Host (IP)": "h3"},
              {"POAMRowKey": "", "ManualStateKey": "", "FindingKey": ""}]
    assert G.a26c_resolve_manual(rows, manual) == {"new1": 0, "new2": 1}


# ------------------------------------------------------------------ Manual State view (D2b) and migration counts
def test_manual_state_formula_semantics_python_expectation():
    data = {"Vulnerability POAM": [{"POAMRowKey": "K1", "FindingKey": "F1", "Host (IP)": "h1"}],
            "Compliance POAM": [{"POAMRowKey": "K2", "FindingKey": "F2", "Host (IP)": "Host2 (10.0.0.2)"}],
            "Application POAM": [], "Compliance Baseline": [{"POAMRowKey": "K3", "FindingKey": "F3", "Host (IP)": "h3", "ClosureCheck": "Closure verified"}]}
    manual = [{"POAMRowKey": "K1"}, {"ManualStateKey": "K3"}, {"POAMRowKey": "old", "FindingKey": "F2", "Host (IP)": "HOST2 (10.0.0.2)"},
              {"POAMRowKey": "gone", "FindingKey": "F9", "Host (IP)": "h9"}, {"POAMRowKey": "k1"}, {},
              {"POAMRowKey": "K2"}, {"POAMRowKey": "K2"}]
    rep = G.manual_state_match_report(manual, data)
    assert rep["statuses"] == ["Matched", "Matched", "Matched by finding + host", "No longer detected", "No longer detected",
                               "Duplicate key \u2013 not applied", "Duplicate key \u2013 not applied"]
    assert rep["counts"]["reattached"] == 3 and rep["counts"]["No longer detected"] == 2
    assert rep["closure_checks"] == {"Closure verified": 1}


def test_manual_state_formulas_reference_operator_and_loaded_tables_only():
    f = G.a26c_manual_state_formulas()
    assert set(f) == {"MatchKey", "MatchStatus"}
    for t in ("tblVulnerabilityPOAM", "tblCompliancePOAM", "tblApplicationPOAM", "tblComplianceBaseline"):
        assert f"EXACT({t}[POAMRowKey],tblManualState[[#This Row],[MatchKey]])" in f["MatchStatus"]
        assert f"({t}[Host (IP)]=tblManualState[[#This Row],[Host (IP)]])" in f["MatchStatus"]
    assert "COUNTIF(" not in f["MatchStatus"]  # COUNTIF fails on keys longer than 255 characters
    assert "INDIRECT" not in f["MatchStatus"]  # not volatile; COM re-applies after table re-creation
    assert len(f["MatchStatus"]) < 8000
    # Power Query never reads the formula columns, and reads operator columns explicitly.
    for name, body in Q.items():
        assert "MatchKey" not in body and "MatchStatus" not in body, name
    anchor("qry_ManualState", "Ensured = Table.SelectColumns(Source, " + G._a26c_m_list(G.MANUAL_STATE_HEADERS) + ", MissingField.UseNull)")
    assert G.MANUAL_STATE_HEADERS[-2:] == ["ClosureDate", "POAM ID"]
    assert G.MANUAL_STATE_HEADERS[:15] == ["FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "ManualStateKey", "Status",
                                           "Justification", "AssignedTo", "Milestones and Updates", "Admin Comments/Evidence",
                                           "ActualCompletionDate", "TargetCompletion", "LastModified", "ManualSource", "CapturedAt", "Host (IP)"]


def test_com_reapplies_the_same_formulas_after_bindings():
    import inspect
    src = inspect.getsource(G._excel_com_embed_inline)
    assert src.index("_a26c_post_load_formulas_com(wb, mark)") > src.index("mark('REFRESH_ALL_DONE')")
    assert src.index("_a26c_post_load_formulas_com(wb, mark)") < src.index("FileFormat=51")  # before the _PROD.xlsx save

    class Rng:
        def __init__(self, log, addr):
            self.log, self.addr = log, addr

        def __setattr__(self, k, v):
            if k in ("Formula", "Value"):
                self.log.append((self.addr, k, v))
            object.__setattr__(self, k, v)

    class LC:
        def __init__(self, log, name):
            self.DataBodyRange = Rng(log, name)

    class LO:
        def __init__(self, log):
            self.log = log

        def ListColumns(self, name):
            return LC(self.log, name)

    class WS:
        def __init__(self, log):
            self.log = log

        def ListObjects(self, name):
            assert name == "tblManualState"
            return LO(self.log)

        def Range(self, addr):
            return Rng(self.log, addr)

    class WB:
        def __init__(self, log):
            self.ws = WS(log)

        def Worksheets(self, name):
            assert name == "Manual State"
            return self.ws

    log, marks = [], []
    G._a26c_post_load_formulas_com(WB(log), lambda stage, **kw: marks.append(stage))
    f = G.a26c_manual_state_formulas()
    assert ("MatchKey", "Formula", f["MatchKey"]) in log and ("MatchStatus", "Formula", f["MatchStatus"]) in log
    assert marks == ["A26C_MANUAL_STATE_FORMULAS_DONE"]
    cells = G.a26c_manual_state_check_cells(len(G._a26c_layout_headers()) + 2)
    assert all((vc, "Formula", fo) in log for _c, _l, vc, fo in cells if fo)


# ------------------------------------------------------------------ static end to end with a companion
def _today_minus(days):
    return (dt.date.today() - dt.timedelta(days=days)).isoformat()


def test_static_build_lifecycle_closures_and_manual_state(tmp_path):
    hdr = VULN_HEADERS + ["Last Observed"]
    def v(plugin, first_days, last_days=None, **kw):
        r = vuln(plugin, "High", **kw)
        r["First Observed"] = _today_minus(first_days)
        r["Last Observed"] = _today_minus(last_days) if last_days is not None else ""
        return r
    vrows = [v("300001", 200, 10), v("300002", 200, 2), v("300003", 200), v("300004", 3), v("300005", 200)]
    crows = [comp("900031", "High", "FAILED", output="Result: FAILED", host="hc"),
             comp("900032", "Low", "PASSED", output="Result: PASSED", host="hc"),
             comp("900033", "High", "FAILED", output="Result: FAILED x", host="hc")]
    for c in crows:
        c["First Observed"] = _today_minus(300)
    norm_v = G.normalize_rows([dict(r) for r in vrows], {}, {})
    norm_c = G.normalize_rows([dict(r) for r in crows], {}, {})
    old_fail_32 = G.normalize_rows([comp("900032", "High", "FAILED", output="Result: FAILED", host="hc")], {}, {})[0]
    key = {r["Plugin ID"]: r for r in norm_v + norm_c}
    def ms(r, **kw):
        d = {"FindingKey": r["FindingKey"], "POAMRowKey": r["POAMRowKey"], "ManualStateKey": r["POAMRowKey"], "Host (IP)": r["Host (IP)"]}
        d.update(kw)
        return d
    manual = [ms(key["300001"], Status="Closed", **{"Admin Comments/Evidence": "patched", "ClosureDate": _today_minus(5)}),
              ms(key["300002"], Status="Closed", **{"Admin Comments/Evidence": "patched", "ClosureDate": _today_minus(5)}),
              ms(key["300003"], Status="Closed"),
              ms(key["300005"], Status="In Progress", AssignedTo="J. Smith"),
              ms(old_fail_32, Status="Closed", Justification="False Positive", **{"Admin Comments/Evidence": "GPO fixed", "ClosureDate": _today_minus(20)}),
              ms(key["900033"], Status="Closed", Justification="PASSED", **{"Admin Comments/Evidence": "x", "ClosureDate": _today_minus(1)}),
              {"FindingKey": "Vulnerability|999|999|High|gone", "POAMRowKey": "Vulnerability|999|999|High|gone|POAM|", "Host (IP)": "z",
               "Status": "Closed", "Admin Comments/Evidence": "decommissioned"}]
    seed = {h: "" for h in G.BASELINE_HEADERS}
    seed.update({"Plugin ID": key["900031"]["Plugin ID"], "Control Reference": key["900031"]["Control Reference"],
                 "Compliance Title": key["900031"]["Compliance Title"], "FindingKey": key["900031"]["FindingKey"],
                 "Status": "Closed", "Justification": "PASSED", "SourceRowCount": 1})
    book = tmp_path / "companion.xlsx"
    G.save_baseline_book(book, [seed], None, manual)
    inp, out = tmp_path / "in", tmp_path / "out"
    inp.mkdir()
    write_csv(inp / "vuln.csv", hdr, vrows)
    write_csv(inp / "comp.csv", COMP_HEADERS, crows)
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(inp), "--out-dir", str(out), "--baseline-book", str(book),
                        "--run-id", "A26C", "--environment", "TEST", "--static-only"], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    path = static_workbook(out)
    wb = openpyxl.load_workbook(path, data_only=False)
    def sheet(name):
        rows = list(wb[name].values)
        return [dict(zip(rows[0], x)) for x in rows[1:] if any(c is not None for c in x)]
    vp = {x["Plugin ID"]: x for x in sheet("Vulnerability POAM")}
    assert (vp["300001"]["Status"], vp["300001"]["ClosureCheck"]) == (PENDING, "Pending verification")
    assert vp["300001"]["SLAStatus"] == "Closed"
    assert (vp["300002"]["Status"], vp["300002"]["ClosureCheck"]) == ("Closure not confirmed", "Not confirmed")
    assert vp["300003"]["Status"] == "Open"
    assert vp["300003"]["ClosureCheck"] == "Rejected: Admin Comments/Evidence missing; ClosureDate missing"
    assert vp["300004"]["Status"] == "New"
    assert (vp["300005"]["Status"], vp["300005"]["AssignedTo"]) == ("In Progress", "J. Smith")
    assert all(x["POAM ID"].startswith("VUL-" + p + "-") for p, x in vp.items())
    cp = {x["Plugin ID"]: x for x in sheet("Compliance POAM")}
    assert cp["900031"]["Status"] == "Reopened"
    assert cp["900033"]["ClosureCheck"] == "Rejected: Justification missing or PASSED" and cp["900033"]["Status"] == "Open"
    base = {x["Plugin ID"]: x for x in sheet("Compliance Baseline")}
    assert "900031" not in base  # reopened: left the Baseline
    assert base["900032"]["ClosureCheck"] == "Closure verified" and base["900032"]["Admin Comments/Evidence"] == "GPO fixed"
    # Manual State: the formula columns are real formulas in the FINAL workbook (after every load/save pass).
    ws = wb["Manual State"]
    hdr_ms = [c.value for c in ws[1]]
    assert hdr_ms[:len(G.MANUAL_STATE_HEADERS) + 2] == G.MANUAL_STATE_HEADERS + ["MatchKey", "MatchStatus"]
    f = G.a26c_manual_state_formulas()
    for row in range(2, 2 + len(manual)):
        for col in ("MatchKey", "MatchStatus"):
            cell = ws.cell(row, hdr_ms.index(col) + 1)
            assert cell.data_type == "f" and cell.value == f[col]
    # (Operator text that starts with "=" is kept as text by W1's clear_and_write_sheet fix.)
    assert "tblManualState" in ws.tables and ws.tables["tblManualState"].ref.startswith("A1:S")
    assert wb["Manual State"].sheet_state == "visible"
    cfg = {x["Parameter"]: x["Value"] for x in sheet("Lite Config")}
    assert cfg["NewWindowDays"] == 35
    gate = json.loads(next(out.glob("*_GATE_RESULT.json")).read_text(encoding="utf-8"))
    rep = gate["metrics"]["manual_state_match"]
    assert rep["statuses"] == ["Matched"] * 6 + ["No longer detected"]
    assert rep["counts"]["reattached"] == 6 and rep["counts"]["No longer detected"] == 1
    assert rep["closure_checks"] == {"Pending verification": 1, "Not confirmed": 1, "rejected": 2, "Closure verified": 1}
    ms_rows = sheet("Manual State")
    assert {x["POAM ID"] for x in ms_rows if x.get("POAM ID")} >= {vp["300001"]["POAM ID"], vp["300005"]["POAM ID"]}
    wb.close()


def test_gate_compares_manual_state_match_status():
    sys.path.insert(0, str(Path(GEN).resolve().parents[1] / "tools"))
    import dev_workflow_gate as gate
    snap = {"header": ["POAMRowKey", "MatchKey", "MatchStatus"], "rows": [["a", "a", "Matched"], [None, "", ""], ["b", "b", "No longer detected"]]}
    assert gate.compare_manual_state(snap, ["Matched", "No longer detected"])["match"] is True
    assert gate.compare_manual_state(snap, ["Matched"])["match"] is False
    bad = {"header": ["MatchStatus"], "rows": [["#REF!"]]}
    assert gate.compare_manual_state(bad, ["#REF!"])["match"] is False
    rep = {"manual_state_by_phase": {"T1_refresh_in_order": {"match": False}}, "tests": {}, "environment": {}}
    checks = gate.verdict(rep, {}, 180, 1800)
    assert any(c["check"].startswith("Manual State MatchStatus equals Python") and not c["pass"] for c in checks)


# ------------------------------------------------------------------ POAM ID matching (survives plugin feed updates)
def m_resolve(current, manual, use_ids=True):
    """Emulated fxResolveManualMatches (joins): rank 2 POAM ID, 1 exact key, 0 FindingKey + host set."""
    anchor("fxResolveManualMatches", 'J1 = Table.NestedJoin(M5, {"_pid"}, SlimId, {"_id"}, "_ById", JoinKind.LeftOuter)',
           'J2 = Table.NestedJoin(J1, {"_key"}, Slim, {"_pk"}, "_ByKey", JoinKind.LeftOuter)',
           'hasId = Table.RowCount(byId) = 1', 'matches = if hasId then byId else if hasExact then exact',
           'Rank = if hasId then 2 else if hasExact then 1 else 0', 'top = List.Max([Rank])',
           'mk = fxSafeText(fxRecordFieldOrDefault([_State],"ManualStateKey","")) in if pk <> "" then pk else mk')
    anchor("qry_ManualState", 'fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) else fxSafeText(fxRecordFieldOrDefault(_, "FindingKey", ""))')
    hs = lambda v: ";".join(sorted({t.strip().upper() for t in m_safe(v).split(";") if t.strip()}))
    slim = [{"_pk": m_safe(r.get("POAMRowKey")), "_id": m_safe(r.get("POAM ID")) if use_ids else "",
             "_fh": m_safe(r.get("FindingKey")) + "\n" + hs(r.get("Host (IP)"))} for r in current]
    cands = []
    for i, m in enumerate(manual):
        msk = m_safe(m.get("ManualStateKey")) or m_safe(m.get("POAMRowKey")) or m_safe(m.get("FindingKey"))  # qry_ManualState
        pid, key, fk, h = m_safe(m.get("POAM ID")), m_safe(m.get("POAMRowKey")) or msk, m_safe(m.get("FindingKey")), hs(m.get("Host (IP)"))
        by_id = [s for s in slim if s["_id"] and s["_id"] == pid] if pid else []
        exact = [s for s in slim if s["_pk"] == key] if key else []
        if len(by_id) == 1:
            matches, rank = by_id, 2
        elif exact:
            matches, rank = exact, 1
        elif key and fk and h:
            matches, rank = [s for s in slim if s["_fh"] == fk + "\n" + h], 0
        else:
            matches, rank = [], 0
        if len(matches) == 1:
            cands.append((matches[0]["_pk"], rank, i))
    out = {}
    for t in dict.fromkeys(c[0] for c in cands):
        group = [c for c in cands if c[0] == t]
        top = max(c[1] for c in group)
        pref = [c for c in group if c[1] == top]
        if len(pref) == 1:
            out[t] = pref[0][2]
    return out


def test_manual_state_matches_poam_id_first_then_keys_both_lanes():
    cur = [{"POAM ID": "VUL-1-AAA", "POAMRowKey": "new1", "FindingKey": "F1", "Host (IP)": "h1"},
           {"POAM ID": "VUL-2-BBB", "POAMRowKey": "new2", "FindingKey": "F2", "Host (IP)": "h2"},
           {"POAM ID": "VUL-3-CCC", "POAMRowKey": "new3", "FindingKey": "F3", "Host (IP)": "h3"},
           {"POAM ID": "VUL-4-DDD", "POAMRowKey": "new4", "FindingKey": "F4", "Host (IP)": "h4"}]
    manual = [{"POAM ID": "VUL-1-AAA", "POAMRowKey": "stale-after-plugin-update"},   # 0: POAM ID wins
              {"POAMRowKey": "new1"},                                                   # 1: exact key, outranked
              {"POAM ID": "VUL-9-ZZZ", "POAMRowKey": "new2"},                            # 2: unknown ID -> key
              {"POAMRowKey": "old3", "FindingKey": "F3", "Host (IP)": "H3"},             # 3: A11 fallback
              {"POAM ID": "VUL-4-DDD"}, {"POAM ID": "VUL-4-DDD"}]                        # 4, 5: ambiguous
    expected = {"new1": 0, "new2": 2, "new3": 3}
    assert G.a26c_resolve_manual(cur, manual) == expected == m_resolve(cur, manual)
    # The Baseline has no POAM ID: keys only.
    assert G.a26c_resolve_manual(cur, manual, use_ids=False) == m_resolve(cur, manual, use_ids=False)


def test_old_reattach_rules_still_hold_in_both_lanes():
    def cur(key, host, finding="Compliance|1"):
        return {"POAMRowKey": key, "FindingKey": finding, "Host (IP)": host}
    rows = [cur("new1", "HOST1"), cur("new2", "h2"), cur("new3", "h3"), cur("new4", "h3"), cur("new6", "h6"), cur("new7", "h7")]
    manual = [{"POAMRowKey": "old1", "FindingKey": "Compliance|1", "Host (IP)": "host1"},
              {"POAMRowKey": "new2", "FindingKey": "Compliance|1", "Host (IP)": "x"},
              {"POAMRowKey": "old2", "FindingKey": "Compliance|1", "Host (IP)": "h2"},
              {"POAMRowKey": "old3", "FindingKey": "Compliance|1", "Host (IP)": "h3"},
              {"POAMRowKey": "old5", "FindingKey": "Compliance|1", "Host (IP)": ""},
              {"POAMRowKey": "merged", "FindingKey": "Compliance|1", "Host (IP)": "h6; h7"}]
    assert G.a26c_resolve_manual(rows, manual) == m_resolve(rows, manual) == {"new1": 0, "new2": 1}


def test_manual_state_note_survives_a_plugin_feed_update():
    """Month 1: the note is keyed by POAM ID. Month 2: Tenable re-rated the plugin and added a CVE, so
    POAMRowKey changed; the note still attaches, and the Manual State row is rewritten to the new key."""
    m1 = G.normalize_rows([vuln("200001", "High", output="Vulnerable component found", host="hA")], {}, {})
    row1 = G.make_tables_lite(m1, [])["Vulnerability POAM"][0]
    upd = vuln("200001", "Critical", output="Vulnerable component found", host="hA")
    upd.update({"CVE": "CVE-2026-9999", "Synopsis": "Renamed", "Plugin Name": "Renamed"})
    m2 = G.normalize_rows([upd], {}, {})
    manual = [{"POAM ID": row1["POAM ID"], "POAMRowKey": row1["POAMRowKey"], "FindingKey": row1["FindingKey"],
               "Host (IP)": "different text", "Status": "In Progress", "AssignedTo": "J. Smith"}]
    data, migrated = G.build_lifecycle_tables(m2, [], manual, run_date=TODAY)
    row2 = data["Vulnerability POAM"][0]
    assert row2["POAMRowKey"] != row1["POAMRowKey"] and row2["POAM ID"] == row1["POAM ID"]
    assert (row2["Status"], row2["AssignedTo"]) == ("In Progress", "J. Smith")
    assert m_resolve(data["Vulnerability POAM"], manual) == {row2["POAMRowKey"]: 0}
    assert migrated[0]["POAMRowKey"] == row2["POAMRowKey"]
    # The formula view: matched by POAM ID even before the key is rewritten.
    assert G.manual_state_match_report(manual, data)["statuses"] == ["Matched"]
    f = G.a26c_manual_state_formulas()["MatchStatus"]
    for t in ("tblVulnerabilityPOAM", "tblCompliancePOAM", "tblApplicationPOAM"):
        assert f"EXACT({t}[POAM ID],tblManualState[[#This Row],[POAM ID]])" in f
    assert "tblComplianceBaseline[POAM ID]" not in f
