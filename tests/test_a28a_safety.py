"""A28A independent regression probes for global claims, full evidence and real input rows.

Assertions use public Python lifecycle behavior, not the implementation of a digest or
resolver. Native Power Query/Excel still needs a Dev box run; these are Linux fixtures.
"""
import datetime as dt

import pytest

from test_rules import _load_generator, comp, vuln
from test_a27a_matching import both, EM

G = _load_generator()
TODAY = dt.date(2026, 12, 29)
VUL, COMP, BASE = "Vulnerability POAM", "Compliance POAM", "Compliance Baseline"
MATCHED = "Matched"
CONFLICT = "Conflict – not applied"
MISSING = "Conflict – identity missing, not applied"
SEEN = "Still detected – ID changed"
SECRET = "operator evidence from a different finding"


def norm(raw):
    return G.normalize_rows([dict(row) for row in raw], {}, {})


def core(src, manual=(), seed=()):
    return G._a27a_core(src, list(seed), [dict(m) for m in manual], TODAY, 35)[0]


def only(data, sheet):
    assert len(data[sheet]) == 1, (sheet, data[sheet])
    return data[sheet][0]


def state(row, **kw):
    m = {k: row[k] for k in ("POAM ID", "StableIdentity", "FindingKey", "POAMRowKey", "Host (IP)")}
    m.update({"Status": "Closed", "ClosureDate": "2026-12-20",
              "AssignedTo": "other operator", "Admin Comments/Evidence": SECRET,
              "Justification": "PASSED"})
    m.update(kw)
    return m


def statuses(manual, data):
    return G.manual_state_match_report(manual, data)["aligned_statuses"]


def no_overlay(r):
    assert r["ManualStateRow"] is None and not r.get("ManualStateLink")
    assert r.get("AssignedTo") != "other operator"
    assert r.get("Admin Comments/Evidence") != SECRET
    assert not r.get("ClosureCheck")


def has_note(r, manual_idx, mark):
    tokens = (r.get("ManualStateNotes") or "").split(";")
    assert any(t.startswith(f"{manual_idx}|") and t.endswith(f"|{mark}") for t in tokens), tokens


def assert_conflicts_in_prod_and_dev(src, manual, targets, expected):
    # Both direct PROD semantics and DEV's potential re-key/migration must refuse
    # contradiction. DEV must not rewrite a contradictory row into a valid one.
    prod, _ = both(src, manual)
    dev, rewritten = G.build_lifecycle_tables(src, [], [dict(m) for m in manual], TODAY, 35)
    assert rewritten == manual
    for data in (prod, dev):
        assert statuses(manual, data) == expected
        for sheet, notes in targets.items():
            r = only(data, sheet)
            no_overlay(r)
            for n, mark in notes:
                has_note(r, n, mark)
            if sheet == BASE:
                assert (r["Status"], r["Justification"]) == ("Closed", "PASSED")
            else:
                assert not r["Status"].startswith("Closed")
    return prod


@pytest.mark.parametrize("identity_sheet,foreign_id_sheet", [(VUL, COMP), (COMP, VUL)])
def test_a28a_cross_route_conflicting_keys_cannot_apply_or_rewrite(identity_sheet, foreign_id_sheet):
    src = norm([vuln("701234", "High"), comp("900021", "High", "FAILED")])
    prior = core(src)
    a, b = only(prior, identity_sheet), only(prior, foreign_id_sheet)
    manual = [state(a, **{"POAM ID": b["POAM ID"]})]
    assert_conflicts_in_prod_and_dev(src, manual, {VUL: [(1, "C")], COMP: [(1, "C")]}, [CONFLICT])


def test_a28a_poam_conflict_blocks_other_routes_baseline_closure():
    old = core(norm([vuln("701234", "High"), comp("900021", "High", "FAILED")]))
    v, c = only(old, VUL), only(old, COMP)
    # A's ID points to an open vulnerability; its identity points to a now-passing
    # compliance check. Neither route may apply the user's closure/evidence.
    manual = [state(c, **{"POAM ID": v["POAM ID"]})]
    current = norm([vuln("701234", "High"), comp("900021", "Info", "PASSED", output="PASSED")])
    assert_conflicts_in_prod_and_dev(current, manual, {VUL: [(1, "C")], BASE: [(1, "C")]}, [CONFLICT])


def test_a28a_collision_claim_vetoes_independent_valid_manual_rows_on_both_targets():
    src = norm([vuln("701234", "High"), comp("900021", "High", "FAILED")])
    old = core(src)
    v, c = only(old, VUL), only(old, COMP)
    # A third manual row claims two different targets. It must veto the otherwise
    # valid rows 1/2 rather than being ignored and silently applying their claims.
    manual = [state(v), state(c), state(v, **{"POAM ID": c["POAM ID"]})]
    assert_conflicts_in_prod_and_dev(src, manual,
                                    {VUL: [(1, "C"), (3, "C")], COMP: [(2, "C"), (3, "C")]},
                                    [CONFLICT, CONFLICT, CONFLICT])


def test_a28a_identity_missing_claim_vetoes_other_valid_claim_on_target():
    src = norm([vuln("701234", "High")])
    row = only(core(src), VUL)
    manual = [state(row), {"POAM ID": row["POAM ID"], "Status": "Closed", "AssignedTo": "wrong owner"}]
    assert_conflicts_in_prod_and_dev(src, manual, {VUL: [(1, "C"), (2, "M")]}, [CONFLICT, MISSING])


def test_a28a_exact_duplicate_manual_rows_never_arbitrarily_choose_owner():
    src = norm([vuln("701234", "High")])
    row = only(core(src), VUL)
    manual = [state(row), state(row, AssignedTo="second owner")]
    assert_conflicts_in_prod_and_dev(src, manual, {VUL: [(1, "C"), (2, "C")]}, [CONFLICT, CONFLICT])


def test_a28a_stale_seen_row_does_not_veto_real_apply():
    old = only(core(norm([vuln("701234", "High", output="old install")])), VUL)
    src = norm([vuln("701234", "High", output="new install")])
    current = only(core(src), VUL)
    manual = [state(current, Status="In Progress", AssignedTo="right owner"), state(old)]
    data, _ = both(src, manual)
    r = only(data, VUL)
    assert r["AssignedTo"] == "right owner" and r["ManualStateRow"] == 1
    has_note(r, 2, "S")
    assert statuses(manual, data) == [MATCHED, SEEN]


def test_a28a_cross_route_seen_is_diagnostic_not_second_target():
    # A VUL plugin ID deliberately equals a COMP control reference. Identity is
    # VUL only; COMP can contribute a same-reference S, not a claim or closure.
    src = norm([vuln("AC-21", "High"), comp("900021", "High", "FAILED")])
    v = only(core(src), VUL)
    manual = [state(v, Status="In Progress", AssignedTo="right owner")]
    data, _ = both(src, manual)
    v, c = only(data, VUL), only(data, COMP)
    assert v["AssignedTo"] == "right owner" and v["ManualStateRow"] == 1
    no_overlay(c)
    has_note(c, 1, "S")
    assert statuses(manual, data) == [MATCHED]


@pytest.mark.parametrize("length", [500, 40000, 30000])
def test_a28a_full_evidence_after_old_caps_never_groups_or_carries_closure(length):
    # At 30k the old display still fits but EV1 was already over the Excel cell
    # limit because Base64 expands. At 40k the two displays both truncate.
    first = "x" * length + "A"
    second = "x" * length + "B"
    prior = only(core(norm([vuln("701234", "High", output=first)])), VUL)
    current_src = norm([vuln("701234", "High", output=second)])
    current = only(core(current_src), VUL)
    for k in ("POAMRowKey", "StableIdentity", "POAM ID"):
        assert prior[k] != current[k], k
    norm1 = only({"rows": norm([vuln("701234", "High", output=first)])}, "rows")
    norm2 = current_src[0]
    assert norm1["EvidenceVariantKey"] != norm2["EvidenceVariantKey"]
    # Independently normalize original full evidence in the M emulator; the
    # Python-normalized fixture itself is not proof of M normalization.
    assert EM.poam_parts(norm1["POAMRowKey"])[1] == EM.norm_output(first)
    assert EM.poam_parts(norm2["POAMRowKey"])[1] == EM.norm_output(second)
    for r in (prior, current, norm1, norm2):
        for k in ("POAMRowKey", "StableIdentity", "EvidenceVariantKey", "EvidenceVariantKeyList"):
            if r.get(k):
                assert len(str(r[k]).encode("utf-16-le")) // 2 <= 32767, k
    combined = core(norm([vuln("701234", "High", output=first),
                          vuln("701234", "High", output=second, host="h2", ip="10.0.0.2")]))
    assert len(combined[VUL]) == 2
    assert {r["POAMRowKey"] for r in combined[VUL]} == {prior["POAMRowKey"], current["POAMRowKey"]}
    manual = [state(prior)]
    result, _ = both(current_src, manual)
    no_overlay(only(result, VUL))
    assert statuses(manual, result) == [SEEN]
    # Same full text still matches, including content beyond Excel's display cap.
    same, _ = both(norm([vuln("701234", "High", output=first)]), manual)
    assert only(same, VUL)["ManualStateRow"] == 1
    assert statuses(manual, same) == [MATCHED]


@pytest.mark.parametrize("length", [499, 500])
def test_a28a_legacy_cap_boundary_does_not_guess_full_evidence(length):
    # Old safe-looking output at 499/500 UTF16 units cannot prove the full input:
    # it could also have come from a longer string cut before an astral character.
    src = norm([vuln("701234", "High", output="x" * length)])
    row = only(core(src), VUL)
    old_key = row["FindingKey"] + "|POAM|" + "X" * length
    legacy = {"FindingKey": row["FindingKey"], "POAMRowKey": old_key, "Host (IP)": row["Host (IP)"],
              "Status": "Closed", "Admin Comments/Evidence": SECRET, "AssignedTo": "other operator"}
    result, _ = both(src, [legacy])
    no_overlay(only(result, VUL))
    assert statuses([legacy], result)[0] not in (MATCHED, "Matched by finding + host")
    modern = dict(legacy, StableIdentity="Vulnerability|701234||" + "X" * length)
    result, _ = both(src, [modern])
    no_overlay(only(result, VUL))
    assert statuses([modern], result)[0] not in (MATCHED, "Matched by finding + host")


def test_a28a_delimiter_like_evidence_and_marker_have_distinct_identity_and_no_ambiguous_migration():
    # A literal '|POAM|' inside evidence is not a second structural delimiter.
    src = norm([vuln("701234", "High", output="x|POAM|y")])
    current = only(core(src), VUL)
    old_key = current["FindingKey"] + "|POAM|X|POAM|Y"
    assert current["POAMRowKey"] != old_key
    old_manual = {"FindingKey": current["FindingKey"], "POAMRowKey": old_key,
                  "Host (IP)": current["Host (IP)"], "Status": "Closed",
                  "Admin Comments/Evidence": SECRET, "AssignedTo": "other operator"}
    result, _ = both(src, [old_manual])
    no_overlay(only(result, VUL))
    assert statuses([old_manual], result)[0] not in (MATCHED, "Matched by finding + host")
    l = only(core(norm([vuln("701234", "High", output="x/POAM/y")])), VUL)
    assert current["StableIdentity"] != l["StableIdentity"]
    # New, unambiguous copy survives a title change with same full evidence.
    renamed = dict(vuln("701234", "Critical", output="x|POAM|y"),
                   **{"Plugin Name": "Renamed", "Synopsis": "Renamed"})
    attached, _ = both(norm([renamed]), [state(current)])
    assert only(attached, VUL)["ManualStateRow"] == 1
    assert statuses([state(current)], attached) == [MATCHED]


@pytest.mark.parametrize("data_rows", [False, True])
def test_a28a_placeholder_rows_do_not_count_as_actual_scanner_data(tmp_path, data_rows):
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    (tmp_path / "header-only.csv").write_text("Plugin ID,Severity,Host,IP Address\n", encoding="utf-8")
    if data_rows:
        (tmp_path / "observations.csv").write_text("Plugin ID,Severity,Host,IP Address\n701234,High,h1,10.0.0.1\n", encoding="utf-8")
    raw, manifest = G.load_source_rows(tmp_path)
    assert len(raw) == (3 if data_rows else 2)  # visible import diagnostics preserved
    assert sum(int(m["Rows"]) for m in manifest) == int(data_rows)
    report = G.input_safety_report(manifest, len(raw))
    assert report["source_data_rows"] == int(data_rows)
    assert report["zero_source_rows"] is (not data_rows)
    assert ("no_source_rows" in report["release_blockers"]) is (not data_rows)
    assert sum("NOROWS" in w["Warnings"] for w in report["import_warnings"]) == 2


@pytest.mark.parametrize("statuses,expected", [
    (["Imported_NOROWS", "Imported_NOHEADER_NOROWS", None], 0),
    (["Imported", "Imported_NOIDCOLUMN", "Imported_NOROWS", "ERROR"], 2),
    (["SKIPPED_DUPLICATE_FILE", "ERROR", "N/A", "NOT_IMPORTED"], 0),
])
def test_a28a_native_raw_health_distinguishes_import_diagnostics(statuses, expected):
    from gate_fixture import gate

    raw = {"header": ["ImportStatus", "Plugin ID", "SourceFile"],
           "rows": [[s, None, "fixture.csv"] for s in statuses]}
    result = gate.native_snapshot_health(raw, "qry_RawSource")
    assert result["source_data_rows"] == expected
    assert result["rows"] == len(statuses)
    assert result["import_errors"] == statuses.count("ERROR")


@pytest.mark.parametrize("phase_index", [0, 1, 2])
def test_a28a_native_placeholder_only_is_hard_even_if_python_reference_also_has_no_data(phase_index):
    from gate_fixture import EXP, complete_report, gate

    report = complete_report()
    # Keep all six native loaded count and schema comparisons healthy, with
    # an apparently positive Raw Source table; only real-data count is zero.
    # This represents a placeholder-only import that also matched Python.
    for phase in gate.PHASES:
        report["native_health_by_phase"][phase]["qry_RawSource"]["source_data_rows"] = EXP["qry_RawSource"]
    phase = gate.PHASES[phase_index]
    report["native_health_by_phase"][phase]["qry_RawSource"]["source_data_rows"] = 0
    verdict = gate.verdict(report, EXP, 180, 2400, gate.A24_ORDER, gate.CONNECTION_ONLY, strict_phase=True)
    hard = gate.hard_failures(verdict)
    assert any("native Raw Source contains at least one imported data row" in h["check"] for h in hard), hard


def test_a28a_no_plugin_title_pipe_does_not_alias_literal_slash():
    def no_plugin(title):
        return dict(vuln("", "High", output="same evidence"), CVE="",
                    **{"Plugin Name": title, "Synopsis": title})
    prior = only(core(norm([no_plugin("A|B")])), VUL)
    current = only(core(norm([no_plugin("A/B")])), VUL)
    assert prior["StableIdentity"] != current["StableIdentity"]
    assert prior["POAM ID"] != current["POAM ID"]
    data = core(norm([no_plugin("A|B"), no_plugin("A/B")]))
    assert len(data[VUL]) == 2 and len({row["StableIdentity"] for row in data[VUL]}) == 2
    data, _ = both(norm([no_plugin("A/B")]), [state(prior)])
    no_overlay(only(data, VUL))
    assert statuses([state(prior)], data)[0] not in (MATCHED, "Matched by finding + host")


def test_a28a_actual_plugin_identifier_no_ref_prefix_cannot_impersonate_unclassified_title():
    no_plugin = dict(vuln("", "High", output="same evidence"), CVE="",
                     **{"Plugin Name": "Synthetic title", "Synopsis": "Synthetic title"})
    literal = vuln("NOREF:Synthetic title", "High", output="same evidence")
    prior = only(core(norm([no_plugin])), VUL)
    current = only(core(norm([literal])), VUL)
    assert prior["StableIdentity"] != current["StableIdentity"]
    assert prior["POAM ID"] != current["POAM ID"]
    data, _ = both(norm([literal]), [state(prior)])
    no_overlay(only(data, VUL))
    assert statuses([state(prior)], data)[0] not in (MATCHED, "Matched by finding + host")


def test_a28a_conflicted_duplicate_sid_exposes_every_direct_target_for_veto():
    # The stored identity is duplicated by two rows with the same plugin/evidence
    # but different finding keys. Foreign ID points to a third row. All three
    # are claims, including the target whose ID conflicts with the duplicate SID.
    src = norm([vuln("701234", "High", output="same evidence"),
                dict(vuln("701234", "Critical", output="same evidence"),
                     **{"Plugin Name": "Different title", "Synopsis": "Different title"}),
                vuln("702345", "High", output="different evidence")])
    initial = core(src)[VUL]
    same = [r for r in initial if r["Plugin ID"] == "701234"]
    third = next(r for r in initial if r["Plugin ID"] == "702345")
    assert len(same) == 2 and same[0]["StableIdentity"] == same[1]["StableIdentity"]
    manual = [state(same[0], **{"POAM ID": third["POAM ID"]}), state(third)]
    data, _ = both(src, manual)
    assert statuses(manual, data) == [CONFLICT, CONFLICT]
    for r in data[VUL]:
        no_overlay(r)
        has_note(r, 1, "C")
        if r["Plugin ID"] == "702345":
            has_note(r, 2, "C")


def test_a28a_unmatched_sid_with_disagreeing_id_and_key_claims_vetoes_both_targets():
    src = norm([vuln("701234", "High"), vuln("702345", "High")])
    a, b = sorted(core(src)[VUL], key=lambda r: r["Plugin ID"])
    vanished = only(core(norm([vuln("799999", "High")])), VUL)
    contradictory = state(b, **{"POAM ID": a["POAM ID"], "StableIdentity": vanished["StableIdentity"]})
    manual = [contradictory, state(a), state(b)]
    data, _ = both(src, manual)
    assert statuses(manual, data) == [CONFLICT, CONFLICT, CONFLICT]
    for r in data[VUL]:
        no_overlay(r)
        has_note(r, 1, "C")
        has_note(r, 2 if r["Plugin ID"] == "701234" else 3, "C")


@pytest.mark.parametrize("title", ["A/B", "Synthetic title"])
def test_a28a_old_no_ref_sid_without_unambiguous_key_cannot_migrate(title):
    # Historically 'NOREF:A/B' also encoded a title 'A|B', and any 'NOREF:<title>'
    # could be an actual scanner Plugin ID. The old SID+ID alone cannot prove
    # whether the operator intended the no-ID title or the actual plugin.
    source = dict(vuln("", "High", output="same text"), CVE="",
                  **{"Plugin Name": title, "Synopsis": title})
    old_sid = "Vulnerability|NOREF:" + title + "||SAME TEXT"
    manual = [{"POAM ID": "VUL-NOREF-" + G.poam_id_code(old_sid), "StableIdentity": old_sid,
               "Status": "Closed", "AssignedTo": "other operator", "Admin Comments/Evidence": SECRET}]
    data, _ = both(norm([source]), manual)
    no_overlay(only(data, VUL))
    assert statuses(manual, data)[0] not in (MATCHED, "Matched by finding + host")


def test_a28a_legacy_literal_digest_marker_is_not_a_versioned_key():
    from a28_key_memu import digest
    text="X"*4097
    src=norm([vuln("701234","High",output=text)])
    current=only(core(src),VUL)
    old_key=current["FindingKey"]+"|POAM|~A28~H"+digest(text)
    old_manual={"FindingKey":current["FindingKey"],"POAMRowKey":old_key,"Host (IP)":current["Host (IP)"],
                "Status":"Closed","Admin Comments/Evidence":SECRET,"AssignedTo":"other operator"}
    result,_=both(src,[old_manual])
    no_overlay(only(result,VUL))
    assert statuses([old_manual], result)==[CONFLICT]
