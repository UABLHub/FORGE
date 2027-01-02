"""a26c: lifecycle Status, scan-verified closure (D1), Manual State view (D2b).

a27a (RC2 F1): Reopened is gone (D6), matching and MatchStatus follow D5/B3 (tests in test_a27a_*.py); the
cases below that encoded RC1-only behaviour were updated or moved, each marked "a27a:".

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
           'computed = if firstObs <> null and firstObs <> "" and firstObs >= NewCutoff then "New" else "Open"',  # a27a: no Reopened (D6)
           'ms = fxAsciiUpper(fxSafeText(r[_ManualStatus]))',
           'suppressed = r[_InspectorSuppressed] = true', 'valid = closeReq and not suppressed and List.IsEmpty(reasons)',
           'status = if suppressed then "Suppressed"', 'check = if suppressed then (if closeReq then "Rejected: Suppressed in AWS Inspector" else "")',
           'notConfirmed = valid and hasLast and lastObs > cd', 'else if ms = "IN PROGRESS" then "In Progress"',
           'else if ms = "OPEN" then "Open"', '"Rejected: " & Text.Combine(reasons, "; ")',
           'NewCutoff = Date.AddDays(runDate, -newWindowDays)', PENDING,
           'Pending verification \u2013 scan has no Last Observed')
    ms = m_safe(r.get("_ManualStatus")).upper()
    close_req = ms.startswith("CLOSED")
    # A27K: scanner-only status overrides Manual State status/closure, not its notes.
    if r.get("_InspectorSuppressed") is True:
        return "Suppressed", "Rejected: Suppressed in AWS Inspector" if close_req else ""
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
    computed = "New" if first not in (None, "") and first >= run_date - dt.timedelta(days=window) else "Open"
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
    # a27a (D6): RC1's "reopened beats new" case; a seed flag no longer changes the status.
    ("seed flag is ignored", {"_Reopened": True, "_FirstObserved": D(2026, 12, 20)}, True, "New", ""),
    ("suppressed beats ordinary analyst status", {"_InspectorSuppressed": True, "_ManualStatus": "IN PROGRESS"}, False, "Suppressed", ""),
    ("suppressed rejects valid closure", {"_InspectorSuppressed": True, "_ManualStatus": "CLOSED",
                                         "Admin Comments/Evidence": "x", "_ClosureDate": D(2026, 12, 1),
                                         "_LastObserved": D(2026, 11, 1)}, False, "Suppressed", "Rejected: Suppressed in AWS Inspector"),
    ("pasted manual suppression not scanner authoritative", {"_ManualStatus": "SUPPRESSED"}, False, "Open", ""),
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
    ("rejected everything", {"_ManualStatus": "CLOSED", "_Reopened": True}, True, "Open",  # a27a (D6): was Reopened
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


# a27a: the Reopened test moved to test_a27a_closure.py (D6: the seed row leaves the Baseline, status Open).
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
    # a27a (ChatGPT M02): a row applied to the Baseline keeps its own keys and COMP ID (RC1 rewrote them).
    assert migrated[0]["POAMRowKey"] == failing["POAMRowKey"]
    anchor("fxBaselineClosure", '"CLOSED")', 'then "Closure verified" else "Rejected: "')
    anchor("qry_ComplianceBaseline", "BaseMatches = fxResolveBaselineMatches(GroupedB, qry_ManualState, OpenChecks)",
           '{"Admin Comments/Evidence", each CurrentFirstText(_,"Admin Comments/Evidence"), type text}')


# a27a: RC1's resolver, formula-semantics, formula-text and COM tests are superseded by D5/B3; their cases
# moved to test_a27a_matching.py, test_a27a_formula_lo.py and test_a27a_ui.py.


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
                        "--run-id", "A26C", "--environment", "TEST", "--static-only"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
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
    assert cp["900031"]["Status"] == "Open"   # a27a (D6): was Reopened
    assert cp["900033"]["ClosureCheck"] == "Rejected: Justification missing or PASSED" and cp["900033"]["Status"] == "Open"
    base = {x["Plugin ID"]: x for x in sheet("Compliance Baseline")}
    assert "900031" not in base  # fails again: the seed row left the Baseline (Dev content rule)
    assert base["900032"]["ClosureCheck"] == "Closure verified" and base["900032"]["Admin Comments/Evidence"] == "GPO fixed"
    # Manual State: the formula columns are real formulas in the FINAL workbook (after every load/save pass).
    ws = wb["Manual State"]
    hdr_ms = [c.value for c in ws[1]]
    assert hdr_ms[:len(G.MANUAL_STATE_HEADERS) + 3] == G.MANUAL_STATE_HEADERS + ["MatchKey", "MatchFingerprint", "MatchStatus"]  # a27a
    f = G.a26c_manual_state_formulas()
    for row in range(2, 2 + len(manual)):
        for col in ("MatchKey", "MatchFingerprint", "MatchStatus"):
            cell = ws.cell(row, hdr_ms.index(col) + 1)
            assert cell.data_type == "f" and cell.value == f[col]
    # (Operator text that starts with "=" is kept as text by W1's clear_and_write_sheet fix.)
    assert "tblManualState" in ws.tables and ws.tables["tblManualState"].ref.startswith("A1:U")  # a27a: 18 operator + 3 formula columns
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


# a27a: RC1's POAM-ID-first matcher tests (m_resolve) are superseded by D5 (identity-checked matching);
# the feed-update, A11 and ambiguity cases are in test_a27a_matching.py.
