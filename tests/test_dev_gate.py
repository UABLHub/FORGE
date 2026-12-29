"""Verdict logic of tools/dev_workflow_gate.py, on simulated Excel reports (no Excel needed)."""
from pathlib import Path

# a27c (RC2): the gate's schema is mandatory, so the base report carries every section (gate_fixture).
from gate_fixture import EXP, complete_report, failed_checks, gate


def good_report(rows=None):
    return complete_report(dict(EXP, **(rows or {})))


def failed(rep, exp=EXP):
    return failed_checks(rep, exp)


def test_good_run_passes():
    assert failed(good_report()) == []


def test_empty_compliance_after_refresh_fails_even_if_prebake_was_empty():
    rep = good_report()
    for label in ("T1_refresh_in_order", "T2_clear_save_reopen_refresh"):
        for s in rep["tests"][label]:
            if s["query"] == "qry_CompliancePOAM":
                s["rows"] = 0
        rep["native_health_by_phase"][label]["qry_CompliancePOAM"]["rows"] = 0
    f = failed(rep)
    # Python had 7 rows: the count comparison fails. RC1 also required "non-empty" unconditionally;
    # a27c (ChatGPT M10) keeps that only for fixtures that declare it (test_a27c_gate_verdict).
    # The summary's PQ tracker (7) also disagrees with the gate's own count (0) in both phases.
    checks = gate.verdict(rep, EXP, 180, 900)
    hard = [c["check"] for c in gate.hard_failures(checks)]
    assert hard == ["T1_refresh_in_order qry_CompliancePOAM is nonempty when expected nonempty",
                    "T2_clear_save_reopen_refresh qry_CompliancePOAM is nonempty when expected nonempty"]
    assert "T1_refresh_in_order qry_CompliancePOAM rows equal Python build" in f
    assert "T2_clear_save_reopen_refresh qry_CompliancePOAM rows equal Python build" in f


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
    rep.pop("parity_by_phase")
    rep.pop("python_reference")
    assert [c for c in failed(rep) if "parity" in c] == [f"row-by-row parity ran after {p}" for p in gate.PHASES]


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
    rep["parity_by_phase"]["T2_clear_save_reopen_refresh"] = res2
    assert any("has every Python column" in c and "T2" in c for c in failed(rep))
