"""a27a B4 / D1 / D6: closure validity is separate from scanner state, in both lanes.

Expected values come from D1 (a passing check carries the closure note "closure verified"; a rejected closure is
always visible), B4 (a rejected closure is never "Closure verified"; ID-only compliance closures verify; a title
change does not lose evidence) and D6 (no Reopened; Baseline Seed never drives status).
"""
from pathlib import Path

from test_a27a_matching import (CONFLICT, G, MATCHED, NLD, PENDING, Q, STILL, TODAY, both, closed, comp, ms_row, norm, one, py)


def fail(plugin="900021", host="h1", output="Result: FAILED", title=None):
    r = comp(plugin, "High", "FAILED", output=output, host=host)
    if title:
        r["Rule Title"] = title
    return r


def passing(plugin="900021", host="h1", output="Result: PASSED", title=None):
    r = comp(plugin, "Low", "PASSED", output=output, host=host)
    if title:
        r["Rule Title"] = title
    return r


def month1_row(**kw):
    return py(norm([fail(**kw)]), [])["Compliance POAM"][0]


def test_rejected_then_passing_is_never_verified():
    """Month 1 closure without ClosureDate (rejected). Month 2 the check passes: it goes to the Baseline (scanner
    state Closed / PASSED), and ClosureCheck shows the rejection, not "Closure verified" (ChatGPT B03)."""
    c = month1_row()
    manual = [ms_row(c, Status="Closed", Justification="Compensating Control", **{"Admin Comments/Evidence": "GPO CHG-9"})]
    rej = py(norm([fail()]), manual)["Compliance POAM"][0]
    assert rej["ClosureCheck"] == "Rejected: ClosureDate missing"
    data, st = both(norm([passing()]), manual)
    base = data["Compliance Baseline"][0]
    assert (base["Status"], base["Justification"]) == ("Closed", "PASSED")
    assert base["ClosureCheck"] == "Rejected: ClosureDate missing"
    assert base["Admin Comments/Evidence"] == "GPO CHG-9"   # the operator's evidence is kept, not lost
    assert st == [MATCHED]


def test_valid_closure_verified_and_justification_passed_rejected():
    c = month1_row()
    ok = [ms_row(c, Justification="Compensating Control", **closed())]
    data, st = both(norm([passing()]), ok)
    assert data["Compliance Baseline"][0]["ClosureCheck"] == "Closure verified" and st == [MATCHED]
    bad = [ms_row(c, Justification="PASSED", **closed())]
    data, _ = both(norm([passing()]), bad)
    assert data["Compliance Baseline"][0]["ClosureCheck"] == "Rejected: Justification missing or PASSED"
    future = [ms_row(c, Justification="Compensating Control", **closed(ClosureDate="2027-01-15"))]
    assert both(norm([passing()]), future)[0]["Compliance Baseline"][0]["ClosureCheck"] == "Rejected: ClosureDate is in the future"


def test_id_only_compliance_closure_verifies():
    """R1 MAJOR-2 / B4: the runbook row (POAM ID + StableIdentity, no hidden keys) verifies when the check passes,
    although the passing output (and so the passing row's identity) differs."""
    c = month1_row()
    manual = [ms_row(c, keys=False, Justification="Compensating Control", **closed())]
    data, st = both(norm([passing()]), manual)
    base = data["Compliance Baseline"][0]
    assert base["ClosureCheck"] == "Closure verified" and base["Admin Comments/Evidence"] == "patched CHG-1" and st == [MATCHED]


def test_title_change_keeps_the_closure_evidence():
    """ChatGPT B03: the check passes under a new rule title (FindingKey changes). Verification matches family |
    plugin | control, so the evidence still reaches the Baseline."""
    c = month1_row(title="Old title")
    manual = [ms_row(c, Justification="Compensating Control", **closed())]
    data, st = both(norm([passing(title="New title")]), manual)
    assert data["Compliance Baseline"][0]["ClosureCheck"] == "Closure verified" and st == [MATCHED]


def test_check_still_failing_elsewhere_is_not_verified():
    """D1: verified only when the scan shows the check passing. The same control still fails on another host with
    another output: the Baseline row carries no verification, and the closure is not applied there."""
    c = month1_row()
    manual = [ms_row(c, keys=False, Justification="Compensating Control", **closed())]
    data, st = both(norm([passing(host="h1"), fail(host="h2", output="Result: FAILED other")]), manual)
    assert data["Compliance Baseline"][0]["ClosureCheck"] == ""
    assert data["Compliance Baseline"][0]["ManualStateRow"] is None
    # The row has no host (ID + identity only), so a failure of the same control anywhere counts: Still detected.
    assert st == [STILL]
    # With its host copied (h1), the failure on h2 is not the row's: on h1 the finding is gone.
    keyed = [ms_row(c, Justification="Compensating Control", **closed())]
    data, st = both(norm([passing(host="h1"), fail(host="h2", output="Result: FAILED other")]), keyed)
    assert data["Compliance Baseline"][0]["ClosureCheck"] == "" and st == [NLD]
    # Same failure on the row's own host under a new output -> still detected, closure stays unverified.
    data, st = both(norm([fail(host="h1", output="Result: FAILED other")]), [ms_row(c, Justification="Compensating Control", **closed())])
    assert st == [STILL] and data["Compliance POAM"][0]["Status"] != PENDING


def test_same_closure_still_failing_is_not_confirmed_on_the_poam():
    c = month1_row()
    manual = [ms_row(c, keys=False, Justification="Compensating Control", **closed())]
    data, st = both(norm([fail()]), manual)
    row = data["Compliance POAM"][0]
    assert row["Status"] == PENDING and st == [MATCHED]   # no Last Observed in the export -> pending (D1)
    assert data["Compliance Baseline"] == [] or all(not r.get("ClosureCheck") for r in data["Compliance Baseline"])


def test_two_rows_claiming_one_passing_check_conflict():
    c = month1_row()
    manual = [ms_row(c, keys=False, Justification="Compensating Control", **closed()),
              ms_row(c, ident=False, pid=False, Justification="Compensating Control", **closed())]
    data, st = both(norm([passing()]), manual)
    assert data["Compliance Baseline"][0]["ClosureCheck"] == "" and st == [CONFLICT, CONFLICT]


# ------------------------------------------------------------------ D6: no Reopened
def test_check_failing_again_is_open_and_seed_never_drives_status():
    """D6: a check that passed (it is in the Dev companion's Baseline Seed) and fails again shows Open/New, never
    Reopened; the seed row leaves the Baseline (content rule, Dev only)."""
    src = norm([fail("900011"), passing("900012")])
    open_row = py(src, [])["Compliance POAM"][0]
    seed = {h: open_row.get(h, "") for h in G.BASELINE_HEADERS}
    seed.update({"Status": "Closed", "Justification": "PASSED", "SourceRowCount": 1})
    with_seed = py(src, [], [seed])
    without = py(src, [])
    assert with_seed["Compliance POAM"][0]["Status"] == without["Compliance POAM"][0]["Status"] in ("Open", "New")
    assert [r["Plugin ID"] for r in with_seed["Compliance Baseline"]] == ["900012"]
    assert "Reopened" not in G.STATUS_VALUES and "Reopened" not in G._DROPDOWN_LISTS["Status"]
    assert "Reopened" not in G.COLOR and "REOPENED" not in G._PAINT_VALUE_COLORS
    assert not any("Reopened" in body for body in Q.values())
    # A28: the lazy global matcher needs baseline targets, not seed-driven POAM state.
    q = Q["qry_CompliancePOAM"]
    assert q.count("qry_BaselineSeed") == 1
    assert q.count("Seed0") == 2
    assert "GlobalClaims = if Table.IsEmpty(ActiveManual) then fxA28EmptyMatches() else" in q
    assert "let B = fxA28BaselineTargets(Src, Seed0)" in q
    assert "Grouped = fxA28ComplianceTargets(Src)" in q
    assert "qry_BaselineSeed" not in Q["fxA28ComplianceTargets"]
    assert "JoinKind.LeftAnti" in Q["fxA28BaselineTargets"]


def test_lifecycle_has_no_reopened_input():
    row = {"_Reopened": True, "_FirstObserved": None}
    assert G.a26c_lifecycle(row, True, TODAY, 35) == ("Open", "")
    assert "_Reopened" not in Q["fxPOAMLifecycle"]
