"""Verdict logic of tools/dev_workflow_gate.py, on simulated Excel reports (no Excel needed)."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("gate", Path(__file__).resolve().parents[1] / "tools" / "dev_workflow_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

EXP = {"qry_RawSource": 100, "qry_NormalizedSource": 100, "qry_VulnerabilityPOAM": 20, "qry_CompliancePOAM": 7,
       "qry_ApplicationPOAM": 0, "qry_ComplianceBaseline": 5}


def good_report(rows=None):
    rows = dict(EXP, **(rows or {}))
    steps = [{"query": q, "seconds": 3.0, "rows": rows.get(q, 0), "error": ""} for q, _, _ in gate.ORDER]
    return {"environment": {"macros": "disabled (prod-like)", "fast_combine_under_test": False}, "errors": [],
            "expected_source": "x_GATE_RESULT.json",
            "tests": {"T1_refresh_in_order": steps, "T2_clear_save_reopen_refresh": [dict(s) for s in steps],
                      "T2_counts_after_clear": {q: 0 for q, _, _ in gate.ORDER},
                      "T3_refresh_all": {"seconds": 30, "still_refreshing": [], "probe_errors": [], "counts": {q: rows.get(q, 0) for q, _, _ in gate.ORDER}},
                      "conditional_formatting": {"Compliance POAM!CAT": {"count": 4, "formulas": []}}}}


def failed(rep, exp=EXP):
    return [c["check"] for c in gate.verdict(rep, exp, 180, 900) if not c["pass"]]


def test_good_run_passes():
    assert failed(good_report()) == []


def test_empty_compliance_after_refresh_fails_even_if_prebake_was_empty():
    rep = good_report()
    for label in ("T1_refresh_in_order", "T2_clear_save_reopen_refresh"):
        for s in rep["tests"][label]:
            if s["query"] == "qry_CompliancePOAM":
                s["rows"] = 0
    f = failed(rep)
    assert any("Compliance POAM non-empty" in c for c in f)
    assert any("qry_CompliancePOAM rows equal Python build" in c for c in f)


def test_no_python_expectations_fails():
    assert "expected counts come from the Python build" in failed(good_report(), exp=None)


def test_macros_on_or_fastcombine_on_fails():
    rep = good_report()
    rep["environment"] = {"macros": "on", "fast_combine_under_test": True}
    f = failed(rep)
    assert "macros disabled as in prod" in f and "privacy levels enforced (FastCombine off)" in f


def test_refresh_all_still_running_fails():
    rep = good_report()
    rep["tests"]["T3_refresh_all"]["still_refreshing"] = ["qry_CompliancePOAM"]
    assert "T3 nothing still refreshing" in failed(rep)


def test_clear_that_leaves_data_fails():
    rep = good_report()
    rep["tests"]["T2_counts_after_clear"]["qry_CompliancePOAM"] = 7
    assert "Clear leaves no data in query tables" in failed(rep)
