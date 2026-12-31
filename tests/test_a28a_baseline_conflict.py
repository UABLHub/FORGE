"""B01: the Baseline may not hide a contradictory explicit key.

Both Python lifecycle and independently emulated M candidate/collect/overlay
paths run in each case; native M still requires the Dev box.
"""
import pytest

from test_a28a_safety import (
    BASE, COMP, VUL, CONFLICT, MATCHED, G, TODAY, both, core, norm,
    state, statuses, has_note, no_overlay, only, comp, vuln,
)


def fail(plugin):
    return comp(plugin, "High", "FAILED", output="Result: FAILED")


def passing(plugin):
    return comp(plugin, "Info", "PASSED", output="Result: PASSED")


def keyed(sid_row, key_row):
    return state(sid_row, **{k: key_row[k] for k in ("FindingKey", "POAMRowKey")})


def assert_no_base_claims(src, manual, *, expected_rows=None):
    prod, _ = both(src, manual)
    dev, rewritten = G.build_lifecycle_tables(src, [], manual, TODAY, 35)
    assert rewritten == manual
    for data in (prod, dev):
        if expected_rows is not None:
            assert len(data[BASE]) == expected_rows
        assert statuses(manual, data) == [CONFLICT] * len(manual)
        for r in data[BASE]:
            no_overlay(r)
            has_note(r, 1, "C")
            assert (r["Status"], r["Justification"]) == ("Closed", "PASSED")
    return prod


def test_baseline_both_conflicting_check_keys_visible_and_veto_independent_claims():
    a, b = core(norm([fail("900021"), fail("900022")]))[COMP]
    manual = [keyed(a, b), state(a, Status="Closed", Justification="Compensating Control"),
             state(b, Status="Closed", Justification="Compensating Control")]
    data = assert_no_base_claims(norm([passing("900021"), passing("900022")]), manual, expected_rows=2)
    for r in data[BASE]:
        has_note(r, 2 if r["Plugin ID"] == a["Plugin ID"] else 3, "C")


@pytest.mark.parametrize("missing", ["identity", "key"])
@pytest.mark.parametrize("still_open", [False, True])
def test_baseline_disagreement_conflicts_even_if_only_one_check_qualifies(missing, still_open):
    a, b = core(norm([fail("900021"), fail("900022")]))[COMP]
    absent, present = (a, b) if missing == "identity" else (b, a)
    raw = [passing(present["Plugin ID"])]
    if still_open:
        # The other check exists, but is not eligible because it still fails.
        raw += [passing(absent["Plugin ID"]), fail(absent["Plugin ID"])]
    if still_open:
        prod, st = both(norm(raw), [keyed(a, b)])
        assert st == [CONFLICT]
        r = next(r for r in prod[BASE] if r["Plugin ID"] == present["Plugin ID"])
        no_overlay(r)
        has_note(r, 1, "C")
        excluded = next(r for r in prod[BASE] if r["Plugin ID"] == absent["Plugin ID"])
        no_overlay(excluded)
        # Not eligible; unchanged, no claim on the Baseline row for the failing check.
        assert not excluded["ManualStateNotes"]
    else:
        assert_no_base_claims(norm(raw), [keyed(a, b)], expected_rows=1)


@pytest.mark.parametrize("sid_sheet", [VUL, COMP])
def test_baseline_key_claim_is_not_hidden_by_foreign_sid(sid_sheet):
    old = core(norm([vuln("701234", "High"), fail("900021")]))
    v, c = only(old, VUL), only(old, COMP)
    manual = [keyed(v, c) if sid_sheet == VUL else keyed(c, v)]
    prod, st = both(norm([vuln("701234", "High"), passing("900021")]), manual)
    assert st == [CONFLICT]
    for r in (only(prod, VUL), only(prod, BASE)):
        no_overlay(r)
        has_note(r, 1, "C")
    dev, rewritten = G.build_lifecycle_tables(norm([vuln("701234", "High"), passing("900021")]), [], manual, TODAY, 35)
    assert rewritten == manual


def test_baseline_id_only_is_not_identity_and_never_applies():
    old = only(core(norm([fail("900021")])), COMP)
    manual = [{"POAM ID": old["POAM ID"], "Status": "Closed",
               "Admin Comments/Evidence": "untrusted ID-only evidence"}]
    data, st = both(norm([passing("900021")]), manual)
    r = only(data, BASE)
    no_overlay(r)
    assert r.get("Admin Comments/Evidence") != "untrusted ID-only evidence"
    assert not r["ManualStateNotes"] and st != [MATCHED]


def test_baseline_id_plus_sid_without_other_keys_still_verifies_legitimate_closure():
    old = only(core(norm([fail("900021")])), COMP)
    m = state(old, Justification="Compensating Control")
    for field in ("FindingKey", "POAMRowKey"):
        m.pop(field)
    data, st = both(norm([passing("900021")]), [m])
    r = only(data, BASE)
    assert st == [MATCHED]
    assert r["ManualStateRow"] == 1 and r["ClosureCheck"] == "Closure verified"
    assert r["Admin Comments/Evidence"] == m["Admin Comments/Evidence"]


def test_baseline_same_check_different_historical_evidence_is_conflict():
    # The passing output differs legitimately, but the Manual State's two OLD
    # identifiers cannot refer to different failing evidence variants.
    rows = core(norm([
        comp("900021", "High", "FAILED", output="historical evidence A"),
        comp("900021", "High", "FAILED", output="historical evidence B"),
    ]))[COMP]
    assert len(rows) == 2
    manual = [keyed(*rows), state(rows[0], Justification="Compensating Control")]
    data = assert_no_base_claims(norm([passing("900021")]), manual, expected_rows=1)
    has_note(only(data, BASE), 2, "C")


@pytest.mark.parametrize("sheet", [VUL, COMP])
def test_stale_contradictory_explicit_poam_key_cannot_be_ignored(sheet):
    row = vuln if sheet == VUL else lambda p, s, **kw: comp(p, s, "FAILED", **kw)
    p = "701234" if sheet == VUL else "900021"
    old_a = row(p, "High", output="historical evidence A")
    old_b = row(p, "High", output="historical evidence B")
    a, b = core(norm([old_a, old_b]))[sheet]
    # Determine which old input produced A (stable aggregation order is unrelated
    # to the tested semantics).
    current = norm([old_a if a["Plugin Output"] == old_a.get("Plugin Text", old_a.get("Plugin Output")) else old_b])
    assert only(core(current), sheet)["StableIdentity"] == a["StableIdentity"]
    manual = [keyed(a, b)]
    data, st = both(current, manual)
    assert st == [CONFLICT]
    no_overlay(only(data, sheet))
    has_note(only(data, sheet), 1, "C")


@pytest.mark.parametrize("make_passing", [False, True])
def test_same_control_plugin_reference_is_disambiguated_by_agreeing_sid(make_passing):
    old = only(core(norm([fail("AC-21")])), COMP)
    manual = [state(old, Justification="Compensating Control")]
    data, st = both(norm([passing("AC-21") if make_passing else fail("AC-21")]), manual)
    assert st == [MATCHED]
    row = only(data, BASE if make_passing else COMP)
    assert row["ManualStateRow"] == 1
    if make_passing:
        assert row["ClosureCheck"] == "Closure verified"


@pytest.mark.parametrize("sheet", [VUL, BASE])
def test_valid_si2_does_not_authenticate_separate_ambiguous_legacy_key(sheet):
    if sheet == VUL:
        old_raw = vuln("701234", "High", output="a" * 700)
        old = only(core(norm([old_raw])), VUL)
        current = norm([old_raw])
    else:
        old = only(core(norm([comp("900021", "High", "FAILED", output="a" * 700)])), COMP)
        current = norm([passing("900021")])
    assert old["StableIdentity"].startswith("SI2:")
    manual = [state(old, POAMRowKey=old["FindingKey"] + "|POAM|" + "A" * 500)]
    data, st = both(current, manual)
    assert st == [CONFLICT]
    no_overlay(only(data, sheet))
    has_note(only(data, sheet), 1, "C")


def test_findingkey_only_legacy_manual_claims_remain_visible_and_reattach():
    q = G.build_pq_queries("inputs")
    assert 'or fxSafeText([FindingKey]) <> ""' in q["fxA28ActiveManual"]
    for name in ("fxResolveManualMatches", "fxResolveBaselineMatches"):
        assert 'else if mk <> "" then mk else fxSafeText([FindingKey])' in q[name]
    cur = norm([vuln("701234", "High")])
    r = only(core(cur), VUL)
    manual = [{"FindingKey": r["FindingKey"], "Host (IP)": r["Host (IP)"], "AssignedTo": "legacy operator"}]
    data, st = both(cur, manual)
    assert only(data, VUL)["AssignedTo"] == "legacy operator"
    assert st == ["Matched by finding + host"]


def test_trimmed_old_surrogate_boundary_key_is_not_silent_identity():
    prefix = "X" * 498
    original_output = prefix + " " + "U0001f600" + " old tail"
    # The historical 500-unit guard shortened this to 499 units (cannot take the
    # first half of the following surrogate pair). Legacy cell trim then reduced
    # the evidence token to 498 characters, indistinguishable from a short one.
    old_units = original_output.encode("utf-16-le")[:499 * 2].decode("utf-16-le")
    assert old_units == prefix + " " and old_units.strip() == prefix
    current = norm([vuln("701234", "High", output=prefix)])
    r = only(core(current), VUL)
    old_key = r["FindingKey"] + "|POAM|" + old_units
    assert r["POAMRowKey"] != old_key.strip()
    m = {"FindingKey": r["FindingKey"], "POAMRowKey": old_key, "Host (IP)": r["Host (IP)"],
         "Status": "Closed", "AssignedTo": "other operator", "Admin Comments/Evidence": "old truncated evidence"}
    data, st = both(current, [m])
    assert st == [CONFLICT]
    no_overlay(only(data, VUL))
    has_note(only(data, VUL), 1, "C")
