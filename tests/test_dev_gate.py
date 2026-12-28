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
            "parity": {q: {"columns": ["POAMRowKey"], "missing_in_excel": [], "python_rows": 1, "power_query_rows": 1, "only_python": 0,
                           "only_power_query": 0, "sample_only_python": [], "sample_only_power_query": []}
                       for q in gate.PARITY_SHEETS},
            "tests": {"T1_refresh_in_order": steps, "T2_clear_save_reopen_refresh": [dict(s) for s in steps],
                      "T2_counts_after_clear": {q: 0 for q, _, _ in gate.ORDER},
                      "T3_refresh_all": {"seconds": 30, "still_refreshing": [], "probe_errors": [], "counts": {q: rows.get(q, 0) for q, _, _ in gate.ORDER}},
                      "conditional_formatting": {"Compliance POAM!CAT": {"count": 5, "formulas": ['="CAT I"', '=AND(L2<>"",NOT(OR(L2="CAT I",L2="CAT II")))']}}}}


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


def test_missing_python_reference_fails():
    rep = good_report()
    rep.pop("parity")
    assert "Python reference found for row-by-row parity" in failed(rep)


def test_parity_detects_a_changed_cell(tmp_path):
    import openpyxl
    ref = tmp_path / "X_PYTHON_REFERENCE.xlsx"
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    hdr = ["POAMRowKey", "Host (IP)", "Severity", "CAT", "DueDate", "LastModified"]
    data = [["k1", "hostA", "High", "CAT II", "2026-04-01", "x"], ["k2", "hostB", "Medium", "CAT III", "", "y"]]
    for sheet in gate.PARITY_SHEETS.values():
        ws = wb.create_sheet(sheet)
        ws.append(hdr)
        for r in data:
            ws.append(r)
    wb.save(ref)
    import datetime as dt
    excel_rows = [["k1", "hostA", "High", "CAT II", dt.datetime(2026, 4, 1), "other"], ["k2", "hostB", "Medium", "CAT III", None, "z"]]
    snap = {q: {"header": hdr, "rows": [list(r) for r in excel_rows]} for q in gate.PARITY_SHEETS}
    same = gate.compare_parity(snap, ref)
    assert all(r["only_python"] == 0 and r["only_power_query"] == 0 for r in same.values()), same
    snap["qry_CompliancePOAM"]["rows"][0][3] = "CAT I"
    diff = gate.compare_parity(snap, ref)
    assert diff["qry_CompliancePOAM"]["only_python"] == 1 and diff["qry_CompliancePOAM"]["only_power_query"] == 1
    assert diff["qry_VulnerabilityPOAM"]["only_python"] == 0


def test_parity_fails_on_missing_column_and_ignores_list_order(tmp_path):
    import openpyxl
    ref = tmp_path / "Y_PYTHON_REFERENCE.xlsx"
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    hdr = ["POAMRowKey", "Host (IP)", "Severity"]
    for sheet in gate.PARITY_SHEETS.values():
        ws = wb.create_sheet(sheet)
        ws.append(hdr)
        ws.append(["k1", "hostA; hostB", "High"])
    wb.save(ref)
    reordered = {q: {"header": hdr, "rows": [["k1", "hostB; hostA", "High"]]} for q in gate.PARITY_SHEETS}
    res = gate.compare_parity(reordered, ref)
    assert all(r["only_python"] == 0 and not r["missing_in_excel"] for r in res.values()), res
    no_sev = {q: {"header": ["POAMRowKey", "Host (IP)"], "rows": [["k1", "hostA; hostB"]]} for q in gate.PARITY_SHEETS}
    res2 = gate.compare_parity(no_sev, ref)
    assert res2["qry_CompliancePOAM"]["missing_in_excel"] == ["Severity"]
    rep = good_report()
    rep["parity"] = res2
    assert any("has every Python column" in c for c in failed(rep))
