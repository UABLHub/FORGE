"""D9: isolate actual Power Query health from differences with the Python harness.

The reports are synthetic and exercise parent-side gate verdict logic, not desktop Excel.
A count-only or parity mismatch must remain visible with advisory severity; lost native health
must be a hard failure even if Python parity itself is merely advisory.
"""
import copy

import pytest

from gate_fixture import EXP, complete_report, gate

P1, P2, P3 = gate.PHASES
Q = "qry_CompliancePOAM"


def checks(rep, expected=EXP):
    return gate.verdict(rep, expected, 180, 2400, gate.A24_ORDER, gate.CONNECTION_ONLY, strict_phase=True)


def hard(rep, expected=EXP):
    return [c["check"] for c in gate.hard_failures(checks(rep, expected))]


def advisories(rep, expected=EXP):
    return [c["check"] for c in gate.advisory_failures(checks(rep, expected))]


def assert_advisory(rep, name, expected=EXP):
    assert hard(rep, expected) == []
    assert any(name in c for c in advisories(rep, expected)), advisories(rep, expected)


def set_count(rep, phase, query, n):
    rep["native_health_by_phase"][phase][query]["rows"] = n
    if query == "qry_RawSource":
        rep["native_health_by_phase"][phase][query]["source_data_rows"] = n
    if phase == P3:
        rep["tests"][P3]["counts"][query] = n
    else:
        next(s for s in rep["tests"][phase] if s["query"] == query)["rows"] = n


@pytest.mark.parametrize("phase", gate.PHASES)
def test_nonzero_native_count_difference_is_advisory(phase):
    r = complete_report()
    set_count(r, phase, Q, EXP[Q] + 1)
    assert_advisory(r, f"{Q} rows equal Python build")


@pytest.mark.parametrize("phase", gate.PHASES)
def test_expected_zero_actual_nonzero_is_advisory(phase):
    r = complete_report()
    set_count(r, phase, "qry_ApplicationPOAM", 1)
    assert_advisory(r, "qry_ApplicationPOAM rows equal Python build")


@pytest.mark.parametrize("phase", gate.PHASES)
def test_expected_nonzero_actual_zero_is_hard(phase):
    r = complete_report()
    set_count(r, phase, Q, 0)
    assert any(Q in c for c in hard(r)), hard(r)
    assert any(f"{Q} rows equal Python build" in c for c in advisories(r)), advisories(r)


@pytest.mark.parametrize("phase", gate.PHASES)
@pytest.mark.parametrize("mutate,label", [
    (lambda r,p: r["parity_by_phase"][p][Q].update(only_python=1, only_power_query=1), "rows match Python"),
    (lambda r,p: r["parity_by_phase"][p][Q].update(missing_in_excel=["Flags"]), "has every Python column"),
    (lambda r,p: r["parity_by_phase"][p][Q].update(schema_order_match=False), "column order matches Python"),
    (lambda r,p: r["parity_by_phase"][p][Q].update(poam_order_match=False), "POAM row order matches Python"),
    (lambda r,p: r["raw_parity_by_phase"][p].update(only_python=1, only_power_query=1), "Raw Source rows match"),
    (lambda r,p: r["raw_parity_by_phase"][p].update(missing_in_excel=["CVE"]), "Raw Source has every Python column"),
    (lambda r,p: r["manual_state_by_phase"][p].update(match=False, python=["Matched"], excel=["No longer detected"], python_count=1, excel_count=1), "Manual State MatchStatus equals Python"),
    (lambda r,p: r["exec_summary_by_phase"][p]["values"].__setitem__("workload.source_rows", 99), "Executive Summary live values equal Python"),
])
def test_actual_data_differences_stay_visible_without_hard_failure(phase, mutate, label):
    r = complete_report()
    mutate(r, phase)
    assert_advisory(r, label)


@pytest.mark.parametrize("key", ["identity_checks", "parity_by_phase", "raw_parity_by_phase", "manual_state_by_phase", "exec_summary_by_phase", "build_input_safety", "native_health_by_phase"])
def test_missing_report_evidence_retains_hard_failure(key):
    r = complete_report()
    r.pop(key)
    assert hard(r), key


@pytest.mark.parametrize("mutate", [
    lambda r: r["tests"][P1][0].__setitem__("error", "COM query error"),
    lambda r: r["tests"][P2][0].__setitem__("seconds", 181),
    lambda r: r["tests"][P3].__setitem__("seconds", 2401),
    lambda r: r["tests"][P3]["counts"].pop(Q),
    lambda r: r["tests"][P3]["bindings_after"][Q].__setitem__("bound", False),
    lambda r: r["tests"][P3]["bindings_before"][Q].__setitem__("refresh_with_refresh_all", False),
    lambda r: r["tests"][P3].__setitem__("sentinel_left", [Q]),
    lambda r: r["tests"][P3]["sentinel_planted"].__setitem__("qry_ApplicationPOAM", False),
    lambda r: r["tests"][P3].__setitem__("still_refreshing", [Q]),
    lambda r: r["environment"].__setitem__("fast_combine_as_built", True),
    lambda r: r["environment"].__setitem__("macros", "enabled"),
    lambda r: r["environment"]["connection_only_after_reopen"]["qry_NormalizedSource"].__setitem__("table_count", 1),
    lambda r: r["exec_summary_by_phase"][P1].__setitem__("calculation_mode", -4135),
    lambda r: r["exec_summary_by_phase"][P2]["values"].__setitem__("workload.source_rows", -2146826265),
    lambda r: r["native_health_by_phase"][P2]["_manual_state"].update(error_cells=1),
    lambda r: r["native_health_by_phase"][P3][Q].update(error_cells=1),
    lambda r: r["native_health_by_phase"][P3]["qry_RawSource"].update(import_errors=1),
])
def test_actual_pq_and_excel_failures_remain_hard(mutate):
    r = complete_report()
    mutate(r)
    assert hard(r), checks(r)


def test_unadvanced_refresh_date_is_advisory_with_positive_sentinel_proof():
    r = complete_report()
    for key in ("bindings_before", "bindings_after"):
        r["tests"][P3][key][Q]["refresh_date"] = "2026-12-28 12:00:00"
    assert_advisory(r, f"T3 {Q} connection RefreshDate advanced")
    r["tests"][P3]["sentinel_planted"][Q] = False
    assert hard(r), checks(r)


def test_coverage_shortfall_is_advisory_when_query_load_succeeds():
    r = complete_report()
    r["coverage"] = {"name": "declared fixture", "min_rows": {Q: EXP[Q] + 1}}
    assert_advisory(r, f"declared coverage: {Q}")


def test_no_hard_failure_for_legitimate_zero_table():
    assert hard(complete_report()) == []


def test_native_error_health_is_independent_of_textual_output():
    raw = {"header": ["ImportStatus", "Plugin Text"], "rows": [
        ["Imported", "#N/A"], ["Imported", gate.com_cell_value(-2146826246)], ["ERROR", "CSV failure"],
    ]}
    got = gate.native_snapshot_health(raw, "qry_RawSource")
    assert got == {"rows": 3, "error_cells": 1, "import_errors": 1, "source_data_rows": 2}
    assert "error" in gate.native_snapshot_health({"header": ["Plugin Text"], "rows": [["x"]]}, "qry_RawSource")
    assert "error" in gate.native_snapshot_health({"header": ["MatchStatus"], "rows": [["Matched", "wrong width"]]}, "_manual_state")
    assert "error" in gate.native_snapshot_health({"header": ["Flag", "Flag"], "rows": []}, Q)


def test_child_plants_marker_in_actually_empty_table_and_detects_unrefreshed_empty_table():
    # Execute the real child helpers in a tiny fake COM surface. A stale table retains the
    # marker in its own DataBodyRange. Merely writing to a sheet cell below a zero-row table
    # would not pass this test.
    import ast
    import inspect
    from types import SimpleNamespace

    class Cell:
        Row = 2
        Column = 1

        def __init__(self, body):
            self.body = body

        @property
        def Value(self):
            return self.body.value

        @Value.setter
        def Value(self, value):
            self.body.value = value

    class Body:
        value = None

        def ClearContents(self):
            self.value = None

        def Cells(self, i, j):
            assert (i, j) == (1, 1)
            return Cell(self)

        @property
        def Value(self):
            return self.value

    class LO:
        def __init__(self, addable=True):
            self.DataBodyRange = None
            self.addable = addable
            self.ListRows = SimpleNamespace(Add=self.add)

        def add(self):
            if not self.addable:
                raise RuntimeError("cannot create table row")
            self.DataBodyRange = Body()

    order = [("qry_ApplicationPOAM", "Application POAM", "tblApplicationPOAM")]
    marker = gate.SENTINEL + "actual-test"
    lo = LO()
    report = {"errors": []}
    ns = {"table": lambda *_: lo, "order": order, "report": report, "sentinel_value": marker,
          "sentinel_origins": {}}
    wb = SimpleNamespace(Worksheets=lambda _: SimpleNamespace(Cells=lambda *ij: Cell(origin_body)))
    child = ast.parse(inspect.getsource(gate.child)).body[0]
    for name in ("body_values", "clear_tables", "sentinels_left"):
        node = next(n for n in child.body if isinstance(n, ast.FunctionDef) and n.name == name)
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<actual gate child helper>", "exec"), ns)
    assert ns["clear_tables"](wb, sentinel=True) == {"qry_ApplicationPOAM": True}
    assert lo.DataBodyRange.Value == marker
    origin_body = lo.DataBodyRange
    assert ns["sentinels_left"](wb) == ["qry_ApplicationPOAM"]
    lo.DataBodyRange = None  # Table shrank but old worksheet cell still contains marker.
    assert ns["sentinels_left"](wb) == ["qry_ApplicationPOAM"]
    origin_body.ClearContents()  # Refresh All replaced the marker with a zero-row result.
    assert ns["sentinels_left"](wb) == []
    lo.addable = False
    assert ns["clear_tables"](None, sentinel=True) == {"qry_ApplicationPOAM": False}
    assert report["errors"]


@pytest.mark.parametrize("when", ["as_built", "after_reopen"])
def test_extra_query_surface_or_independent_refresh_is_hard(when):
    r = complete_report()
    r["environment"][f"query_surfaces_{when}"].append(["unexpected sheet", "tblUnexpected"])
    assert hard(r), checks(r)
    r = complete_report()
    r["environment"][f"extra_query_refresh_{when}"] = ["Query - extra"]
    assert hard(r), checks(r)


def test_native_health_snapshot_must_agree_with_refresh_count():
    r = complete_report()
    r["native_health_by_phase"][P2][Q]["rows"] += 1
    assert any("snapshot row count agrees with its refresh" in x for x in hard(r))


def test_summary_errors_outside_registered_metrics_are_still_hard():
    r = complete_report()
    r["exec_summary_by_phase"][P1]["used_range_error_cells"] = 1
    assert hard(r), checks(r)
