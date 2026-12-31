"""Business-rule tests for the FORGE Lite Python lane (static build).

Each test builds a tiny input folder, runs the generator with --static-only (never starts Excel),
and reads the operator sheets back. These check the rules the user set; they do
not prove Power Query behavior, which only a real refresh on the Dev box can.

Run: python3 -m pytest -q tests/test_rules.py
Set FORGE_GENERATOR to test another generator file (default src/forge_lite.py).
"""
import csv
import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

import openpyxl
import pytest

ROOT = Path(__file__).resolve().parents[1]
GEN = Path(os.environ.get("FORGE_GENERATOR", ROOT / "src" / "forge_lite.py"))

COMP_HEADERS = ["Scanner", "Scan Type", "Policy Name", "Plugin ID", "Rule ID", "STIG ID", "CCI", "Rule Title",
                "Severity", "CAT Level", "Cross References", "Compliance Result", "Check Text", "Fix Text",
                "Plugin Output", "Host", "IP Address", "First Observed"]
VULN_HEADERS = ["Scanner", "Scan Type", "Plugin ID", "Plugin Name", "Severity", "Risk Factor", "CVE", "Synopsis",
                "Plugin Output", "Solution", "Host", "IP Address", "Port", "Protocol", "First Observed"]


def comp(plugin, sev, result, output="Evidence A", host="h1", ip="10.0.0.1", cat="II", xref=""):
    return {"Scanner": "SCC / SCAP", "Scan Type": "Compliance Benchmark", "Policy Name": "Test RHEL9 STIG",
            "Plugin ID": plugin, "Rule ID": f"AC-{plugin[-2:]}", "STIG ID": f"V-{plugin}", "CCI": f"CCI-{plugin}",
            "Rule Title": f"Requirement {plugin}", "Severity": sev, "CAT Level": cat, "Cross References": xref,
            "Compliance Result": result, "Check Text": "check", "Fix Text": "fix", "Plugin Output": output,
            "Host": host, "IP Address": ip, "First Observed": "2026-01-01"}


def vuln(plugin, sev, host="h1", ip="10.0.0.1", output="Vulnerable component found"):
    return {"Scanner": "Tenable.sc", "Scan Type": "Vulnerability Scan", "Plugin ID": plugin,
            "Plugin Name": f"Plugin {plugin}", "Severity": sev, "Risk Factor": sev, "CVE": f"CVE-2026-{plugin}",
            "Synopsis": f"Plugin {plugin}", "Plugin Output": output, "Solution": "Patch", "Host": host,
            "IP Address": ip, "Port": "22", "Protocol": "tcp", "First Observed": "2026-01-01"}


def write_csv(path, headers, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=headers)
        w.writeheader()
        w.writerows(rows)


def static_workbook(out):
    """Find the static workbook through the build's own gate result (adopted from ChatGPT's patch)."""
    import json as _json
    gates = list(out.glob("*_GATE_RESULT.json"))
    assert len(gates) == 1, f"expected one gate result: {list(out.iterdir())}"
    gate = _json.loads(gates[0].read_text(encoding="utf-8"))
    assert gate["artifact_mode"] == "STATIC_PREVIEW", gate.get("artifact_mode")
    assert gate["release_status"] == "NOT_RELEASABLE"
    assert gate["power_query_live"] is False
    assert not list(out.glob("*_PROD.xlsx")), "a static test build must not produce a prod candidate"
    xlsx = Path(gate["final_workbook"])
    assert xlsx.is_file() and xlsx.name.endswith(".xlsx"), xlsx
    return xlsx


def run_build(tmp_path, comp_rows=(), vuln_rows=()):
    inp = tmp_path / "in"
    out = tmp_path / "out"
    inp.mkdir()
    if comp_rows:
        write_csv(inp / "compliance.csv", COMP_HEADERS, comp_rows)
    if vuln_rows:
        write_csv(inp / "vuln.csv", VULN_HEADERS, vuln_rows)
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(inp), "--out-dir", str(out),
                        "--run-id", "T01", "--environment", "TEST", "--static-only"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    xlsx = static_workbook(out)
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    sheets = {}
    for name in ("Vulnerability POAM", "Compliance POAM", "Compliance Baseline"):
        rows = list(wb[name].iter_rows(values_only=True))
        hdr = list(rows[0])
        sheets[name] = [dict(zip(hdr, r)) for r in rows[1:] if any(v not in (None, "") for v in r)]
        sheets[name + " headers"] = hdr
    wb.close()
    return sheets


def plugins(rows):
    return sorted(str(r.get("Plugin ID")) for r in rows)


def test_info_compliance_goes_to_baseline(tmp_path):
    s = run_build(tmp_path, comp_rows=[comp("900001", "Info", "PASSED")])
    assert plugins(s["Compliance POAM"]) == []
    assert plugins(s["Compliance Baseline"]) == ["900001"]


def test_low_passed_baseline_medium_high_poam(tmp_path):
    s = run_build(tmp_path, comp_rows=[comp("900011", "Low", "PASSED"), comp("900012", "Medium", "REVIEW"),
                                       comp("900013", "High", "FAILED")])
    assert plugins(s["Compliance Baseline"]) == ["900011"]
    assert plugins(s["Compliance POAM"]) == ["900012", "900013"]


def test_low_with_failed_result_stays_in_poam_flagged(tmp_path):
    s = run_build(tmp_path, comp_rows=[comp("900021", "Low", "FAILED")])
    assert plugins(s["Compliance POAM"]) == ["900021"]
    assert plugins(s["Compliance Baseline"]) == []


def test_cross_reference_column_present(tmp_path):
    s = run_build(tmp_path, comp_rows=[comp("900031", "High", "FAILED", xref="CCI-1; CAT II")])
    assert "Cross Reference" in s["Compliance POAM headers"]
    assert "CAT Source Value" in s["Compliance POAM headers"]


def test_same_plugin_different_output_separate_rows(tmp_path):
    s = run_build(tmp_path, comp_rows=[comp("900041", "High", "FAILED", output="value=1", host="h1", ip="10.0.0.1"),
                                       comp("900041", "High", "FAILED", output="value=2", host="h2", ip="10.0.0.2"),
                                       comp("900041", "High", "FAILED", output="value=1", host="h3", ip="10.0.0.3")])
    rows = s["Compliance POAM"]
    assert len(rows) == 2
    hosts = sorted(str(r["Host (IP)"]) for r in rows)
    assert any("h1" in h and "h3" in h and "h2" not in h for h in hosts)
    assert any("h2" in h and "h1" not in h for h in hosts)


@pytest.mark.parametrize("sev,days", [("Critical", 21), ("High", 21), ("Medium", 45), ("Low", 180)])
def test_vulnerability_sla_days(tmp_path, sev, days):
    s = run_build(tmp_path, vuln_rows=[vuln("700001", sev)])
    due = s["Vulnerability POAM"][0]["DueDate"]
    due = due.date() if isinstance(due, dt.datetime) else dt.date.fromisoformat(str(due)[:10])
    assert due == dt.date(2026, 1, 1) + dt.timedelta(days=days)


def test_no_rows_dropped(tmp_path):
    comp_rows = [comp(f"9005{i:02d}", sev, res) for i, (sev, res) in
                 enumerate([("Low", "PASSED"), ("Medium", "REVIEW"), ("High", "FAILED"), ("Info", "PASSED"), ("Low", "FAILED")])]
    s = run_build(tmp_path, comp_rows=comp_rows)
    routed = plugins(s["Compliance POAM"]) + plugins(s["Compliance Baseline"])
    assert sorted(routed) == sorted(r["Plugin ID"] for r in comp_rows)


# ---------------------------------------------------------------- Tenable Security Center (ACAS) export format
# Column names follow the Tenable.sc / Nessus "vulnerability detail" CSV: the per-host output column is
# "Plugin Text", the plugin id column is "Plugin", hosts are "IP Address" / "DNS Name", dates are
# "First Discovered" / "Last Observed". Compliance results arrive as plugins whose Plugin Text holds the
# check name, result, actual value and policy value.
SC_HEADERS = ["Plugin", "Plugin Name", "Family", "Severity", "IP Address", "Protocol", "Port", "Exploit?",
              "Repository", "MAC Address", "DNS Name", "NetBIOS Name", "Plugin Text", "First Discovered",
              "Last Observed", "Exploit Frameworks", "Synopsis", "Description", "Solution", "See Also",
              "Risk Factor", "STIG Severity", "CVSS V3 Base Score", "CPE", "CVE", "BID", "Cross References",
              "Vuln Publication Date", "Patch Publication Date", "Plugin Publication Date",
              "Plugin Modification Date", "Exploit Ease", "Check Type", "Version"]


def sc_row(**kw):
    base = {h: "" for h in SC_HEADERS}
    base.update({"Protocol": "TCP", "Port": "0", "Repository": "ACAS", "First Discovered": "Jan 1, 2026 08:00:00 EST",
                 "Last Observed": "Jan 2, 2026 08:00:00 EST", "Check Type": "local", "Version": "1.1"})
    base.update(kw)
    return base


def sc_comp(plugin, check, sev, result, actual, host, ip, xref="CAT|II,STIG-ID|RHEL-09-211010,CCI|CCI-000366"):
    text = (f"Check Name: {check}\n\nInformation: The system must be configured.\n\nResult: {result}\n\n"
            f"Actual Value: {actual}\n\nPolicy Value: expected")
    return sc_row(**{"Plugin": plugin, "Plugin Name": check, "Family": "Unix Compliance Checks", "Severity": sev,
                     "IP Address": ip, "DNS Name": host, "Plugin Text": text, "Synopsis": "Compliance check",
                     "Description": f"{check} must be configured. Shared description for every host.",
                     "Solution": "Configure per STIG.", "Risk Factor": "None", "Cross References": xref})


def sc_vuln(plugin, sev, host, ip, text):
    return sc_row(**{"Plugin": plugin, "Plugin Name": f"RHEL 9 : package update ({plugin})", "Family": "Red Hat Local Security Checks",
                     "Severity": sev, "IP Address": ip, "DNS Name": host, "Plugin Text": text,
                     "Synopsis": "The remote host is missing a security update.", "Description": "Shared description.",
                     "Solution": "Update the affected packages.", "Risk Factor": sev, "CVE": f"CVE-2026-{plugin}"})


def run_sc_build(tmp_path, rows):
    inp = tmp_path / "in"; out = tmp_path / "out"; inp.mkdir()
    write_csv(inp / "acas_export.csv", SC_HEADERS, rows)
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(inp), "--out-dir", str(out),
                        "--run-id", "T01", "--environment", "TEST", "--static-only"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    wb = openpyxl.load_workbook(static_workbook(out), read_only=True, data_only=True)
    res = {}
    for name in ("Vulnerability POAM", "Compliance POAM", "Compliance Baseline", "Needs Classification"):
        rows_ = list(wb[name].iter_rows(values_only=True))
        hdr = list(rows_[0]) if rows_ else []
        res[name] = [dict(zip(hdr, x)) for x in rows_[1:] if any(v not in (None, "") for v in x)]
    wb.close()
    return res


def test_sc_compliance_same_check_different_actual_value_separate_rows(tmp_path):
    rows = [sc_comp("1000123", "RHEL-09-211010 - SSH must use FIPS ciphers", "High", "FAILED", "aes128-cbc", "hostA", "10.1.0.1"),
            sc_comp("1000123", "RHEL-09-211010 - SSH must use FIPS ciphers", "High", "FAILED", "3des-cbc", "hostB", "10.1.0.2"),
            sc_comp("1000123", "RHEL-09-211010 - SSH must use FIPS ciphers", "High", "FAILED", "aes128-cbc", "hostC", "10.1.0.3")]
    s = run_sc_build(tmp_path, rows)
    comp_rows = s["Compliance POAM"]
    assert len(comp_rows) == 2, [r.get("Host (IP)") for r in comp_rows]
    hosts = sorted(str(r["Host (IP)"]) for r in comp_rows)
    assert any("hostA" in h and "hostC" in h and "hostB" not in h for h in hosts)
    assert all("Actual Value" in str(r.get("Plugin Output")) for r in comp_rows)


def test_sc_compliance_passed_info_goes_to_baseline(tmp_path):
    rows = [sc_comp("1000124", "RHEL-09-211020 - audit enabled", "Info", "PASSED", "1", "hostA", "10.1.0.1"),
            sc_comp("1000125", "RHEL-09-211030 - banner set", "Medium", "WARNING", "manual", "hostA", "10.1.0.1")]
    s = run_sc_build(tmp_path, rows)
    assert [str(r["Plugin ID"]) for r in s["Compliance Baseline"]] == ["1000124"]
    assert [str(r["Plugin ID"]) for r in s["Compliance POAM"]] == ["1000125"]


def test_sc_cat_from_stig_severity_column(tmp_path):
    row = sc_comp("1000126", "RHEL-09-211040 - no CAT in cross references", "High", "FAILED", "x", "hostA", "10.1.0.1",
                  xref="STIG-ID|RHEL-09-211040")
    row["STIG Severity"] = "I"
    s = run_sc_build(tmp_path, [row])
    assert s["Compliance POAM"][0]["CAT"] == "CAT I"


def test_sc_vulnerability_different_plugin_text_separate_rows(tmp_path):
    rows = [sc_vuln("200001", "High", "hostA", "10.1.0.1", "Installed package : openssl-3.0.1\nFixed package : openssl-3.0.7"),
            sc_vuln("200001", "High", "hostB", "10.1.0.2", "Installed package : openssl-3.0.2\nFixed package : openssl-3.0.7")]
    s = run_sc_build(tmp_path, rows)
    assert len(s["Vulnerability POAM"]) == 2
    assert all("Installed package" in str(r.get("Plugin Output")) for r in s["Vulnerability POAM"])


def test_info_vulnerability_has_no_due_date():
    import importlib.util
    spec = importlib.util.spec_from_file_location("g", str(GEN)); g = importlib.util.module_from_spec(spec)
    import sys as _s; _argv = _s.argv; _s.argv = ["x"]
    try:
        spec.loader.exec_module(g)
    except SystemExit:
        pass
    finally:
        _s.argv = _argv
    assert g.due_date("2026-01-01", "Info") is None
    assert str(g.due_date("2026-01-01", "Low")) == "2026-06-30"


def test_raw_cross_reference_is_not_cat_provenance(tmp_path):
    rows = [comp("900071", "High", "FAILED", cat="I", xref="STIG-ID|V-111,CCI|CCI-123"),
            comp("900072", "Info", "PASSED", cat="II", xref="STIG-ID|V-222")]
    result = run_build(tmp_path, comp_rows=rows)
    for sheet, expected, cat in (("Compliance POAM", rows[0]["Cross References"], "I"),
                                 ("Compliance Baseline", rows[1]["Cross References"], "II")):
        r = result[sheet][0]
        assert r["Cross Reference"] == expected
        assert r["CAT Source Field"] == "CAT Level"
        assert r["CAT Source Value"] == cat


def _load_generator():
    import importlib.util
    spec = importlib.util.spec_from_file_location("forge_under_test", GEN)
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


def test_cross_reference_aliases_and_seed_upgrade(tmp_path):
    g = _load_generator()
    aliases = ("Cross References", "CrossReferences", "References", "Reference", "STIG Reference")
    for alias in aliases:
        r = comp("900073", "High", "FAILED", cat="III")
        r.pop("Cross References")
        r[alias] = "STIG-ID|V-333"
        rr = g.normalize_rows([r], {}, {})[0]
        assert rr["Cross Reference"] == "STIG-ID|V-333"
        assert rr["CAT Source Value"] == "III"
    for legacy in (True, False):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Compliance Baseline"
        ws.append(["Plugin ID", "CAT", "CAT Source Field", "CAT Source Value" if legacy else "Cross Reference"])
        ws.append(["900074", "CAT I", "STIG Severity", "I"])
        path = tmp_path / f"legacy-{legacy}.xlsx"
        wb.save(path)
        seed = g.load_baseline_seed_rows(path)[0]
        assert seed["CAT Source Value"] == "I"
        assert not seed["Cross Reference"]
    q = g.build_pq_queries(tmp_path)
    assert 'crossRef = fxFirstField(r,{"Cross References","CrossReferences","References","Reference","STIG Reference"})' in q["qry_NormalizedSource"]
    assert '#"CAT Source Value"=catSourceValue, #"Cross Reference"=crossRef' in q["qry_NormalizedSource"]
    for key in ("qry_CompliancePOAM", "qry_ComplianceBaseline", "qry_BaselineSeed"):
        assert '"CAT Source Value","Cross Reference"' in q[key]
    assert 'Table.HasColumns(Seed0,"CAT Source Value")' in q["qry_BaselineSeed"]


def test_release_gap_contract_is_explicit_and_fail_closed():
    g = _load_generator()
    resolved = dict(g._RELEASE_GAP_RESOLVED)
    assert g.release_blockers_for_checks(resolved) == []
    resolved["unrelated_diagnostic"] = "disabled TEMPORARY"
    assert g.release_blockers_for_checks(resolved) == []
    resolved["executive_summary_live_pq"] = "unrecognized"
    del resolved["compliance_baseline_carryforward"]
    assert g.release_blockers_for_checks(resolved) == [
        "compliance_baseline_carryforward", "executive_summary_live_pq"]
    # a26d: the live formula summary clears both summary gaps honestly; the build is then
    # releasable only pending the Dev-box gates (native build + workflow gate still required).
    checks = g._clean_build_integrity_gate()
    assert checks["executive_summary_live_pq"] == "live_worksheet_formulas_over_loaded_tables"
    assert checks["executive_summary_route_exceptions_kpi"] == "live_formula_needs_classification_plus_unclassified"
    assert checks["release_blockers"] == []
    assert checks["release_status"] == "RELEASABLE_PENDING_DEV_BOX_GATES"


def test_blocked_native_build_cannot_certify_or_overwrite_baseline(tmp_path, monkeypatch):
    import json
    g = _load_generator()
    baseline = tmp_path / "baseline.xlsx"
    baseline.write_bytes(b"prior state sentinel")
    xlsx = tmp_path / "stage.xlsx"
    monkeypatch.setattr(g, "build_static_workbook", lambda args: (xlsx, {"baseline_book": str(baseline)}))
    monkeypatch.setattr(g, "excel_com_embed", lambda *a: {"success": True, "xlsm": str(xlsx), "release_package": {"ok": True}})
    def never_save(*args):
        pytest.fail("A build with release blockers must not save the companion")
    monkeypatch.setattr(g, "save_baseline_book", never_save)
    monkeypatch.setattr(sys, "argv", ["forge", "--input-dir", str(tmp_path),
                                     "--out-dir", str(tmp_path), "--run-id", "RELEASE"])
    g.main()
    result = json.loads(next(tmp_path.glob("*GATE_RESULT.json")).read_text())
    assert result["release_status"] == "NOT_RELEASABLE"
    # a26d: a native build that never compared its live summary with Python is not releasable.
    assert result["release_blockers"] == ["executive_summary_live_check_missing"]
    assert result["metrics"]["state_commit"] == "SKIPPED_RELEASE_BLOCKERS"
    assert baseline.read_bytes() == b"prior state sentinel"


def test_manual_state_upgrade_unique_exact_ambiguous_and_hostless():
    g = _load_generator()
    def current(key, host, finding="Compliance|1"):
        return {"POAMRowKey": key, "FindingKey": finding, "Host (IP)": host,
                "Status": "Open (New)", "AssignedTo": "", "Justification": "",
                "Admin Comments/Evidence": "", "DueDate": "2026-01-01"}
    def state(key, host, assigned, finding="Compliance|1"):
        return {"POAMRowKey": key, "ManualStateKey": key, "FindingKey": finding,
                "Host (IP)": host, "AssignedTo": assigned, "Status": "In Progress"}
    rows = [current("new1", "HOST1 (10.0.0.1)"), current("new2", "host2 (10.0.0.2)"),
            current("new3", "host3"), current("new4", "host3"), current("new5", "host5"),
            current("new6", "host6"), current("new7", "host7")]
    states = [state("old1", "host1 (10.0.0.1)", "Migrated"),
              state("new2", "old host", "Exact wins"),
              state("old2", "host2 (10.0.0.2)", "Must not overwrite exact"),
              state("old3", "host3", "Ambiguous"), state("old5", "", "Hostless"),
              state("merged", "host6; host7", "Must not broadcast")]
    upgraded = g.apply_manual_state_upgrade(rows, states)
    assert rows[0]["AssignedTo"] == "Migrated" and rows[0]["Status"] == "In Progress"
    assert rows[1]["AssignedTo"] == "Exact wins"
    assert all(not r["AssignedTo"] for r in rows[2:])
    assert upgraded[0]["POAMRowKey"] == upgraded[0]["ManualStateKey"] == "new1"
    assert [x["POAMRowKey"] for x in upgraded[2:]] == ["old2","old3","old5","merged"]
    assert g.apply_manual_state_upgrade(rows, upgraded)[0]["POAMRowKey"] == "new1"
    q = g.build_pq_queries(Path("."))
    assert "hasExact" in q["fxResolveManualMatches"] and "HostSig" in q["fxResolveManualMatches"]
    for name in ("qry_CompliancePOAM","qry_VulnerabilityPOAM","qry_ApplicationPOAM"):
        assert "fxA28ResolveGlobalClaims" in q[name] and "fxOverlayManualState" in q[name]
    assert "fxResolveManualMatches" in q["fxA28ResolveGlobalClaims"]
    assert "fxResolveBaselineMatches" in q["fxA28ResolveGlobalClaims"]
    assert not g._m_balance_errors(q["fxResolveManualMatches"])
    assert not g._m_balance_errors(q["fxA28ResolveGlobalClaims"])


def test_manual_state_upgrade_in_static_prebake(tmp_path):
    g = _load_generator()
    raw = comp("900081", "High", "FAILED", host="hostA", ip="10.1.0.1")
    row = g.normalize_rows([raw], {}, {})[0]
    baseline = tmp_path / "prior.xlsx"
    old_key = row["FindingKey"] + "|POAM|OLD DESCRIPTION"
    # Simulate the old register, with host recoverable from the prior POAM sheet.
    g.save_baseline_book(baseline, [], None, [{"FindingKey": row["FindingKey"],
        "POAMRowKey": old_key, "ManualStateKey": old_key, "AssignedTo": "Analyst",
        "Status": "In Progress", "Admin Comments/Evidence": "Operator note"}])
    wb = openpyxl.load_workbook(baseline)
    old = wb.create_sheet("Compliance POAM")
    old.append(["FindingKey","POAMRowKey","Host (IP)"])
    old.append([row["FindingKey"],old_key,row["Host (IP)"]])
    wb.save(baseline)
    inp = tmp_path / "in"; inp.mkdir()
    out = tmp_path / "out"
    write_csv(inp / "compliance.csv", COMP_HEADERS, [raw])
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(inp), "--out-dir", str(out),
                        "--baseline-book", str(baseline), "--run-id", "UPGRADE", "--environment", "TEST",
                        "--static-only"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    wb = openpyxl.load_workbook(static_workbook(out), read_only=True, data_only=True)
    def first(sheet):
        rows = list(wb[sheet].values)
        return dict(zip(rows[0], rows[1]))
    poam, manual = first("Compliance POAM"), first("Manual State")
    wb.close()
    assert poam["AssignedTo"] == "Analyst" and poam["Status"] == "In Progress"
    assert poam["Admin Comments/Evidence"] == "Operator note"
    assert manual["POAMRowKey"] == manual["ManualStateKey"] == poam["POAMRowKey"]
    assert manual["Host (IP)"] == poam["Host (IP)"]
    assert manual["POAMRowKey"] != old_key


def test_scanner_result_diagnostic_does_not_change_routing(tmp_path):
    rows = [
        sc_comp("1000901", "STIG check passed", "Info", "FAILED", "x", "h1", "10.0.0.1"),
        sc_comp("1000902", "STIG check high", "High", "PASSED", "x", "h2", "10.0.0.2"),
        sc_comp("1000903", "STIG check warning", "Medium", "WARNING", "x", "h3", "10.0.0.3"),
        sc_comp("1000904", "STIG check error", "Critical", "ERROR", "x", "h4", "10.0.0.4"),
        sc_comp("1000905", "STIG check failed", "High", "FAILED", "x", "h5", "10.0.0.5"),
    ]
    result = run_sc_build(tmp_path, rows)
    poam = {str(r["Plugin ID"]): r for r in result["Compliance POAM"]}
    baseline = {str(r["Plugin ID"]): r for r in result["Compliance Baseline"]}
    assert sorted(poam) == ["1000902","1000903","1000904","1000905"]
    assert sorted(baseline) == ["1000901"]
    for r, scanner_result, status in [
        (baseline["1000901"], "FAILED", "CONFLICT"),
        (poam["1000902"], "PASSED", "CONFLICT"),
        (poam["1000903"], "WARNING", "PASS"),
        (poam["1000904"], "ERROR", "CONFLICT"),
        (poam["1000905"], "FAILED", "PASS"),
    ]:
        assert r["Scanner Result"] == scanner_result
        assert r["Scanner Result Validation"] == status


def test_scanner_result_parsing_and_conflict_survives_grouping():
    g = _load_generator()
    assert g.parse_scanner_result(" Result: passed\r\nActual Value: Result: FAILED") == "PASSED"
    assert g.parse_scanner_result("Description: Result: PASSED\nResult: UNKNOWN\nResult: UNFAILED") == ""
    assert g.parse_scanner_result("Result:\tWARNING\nResult: ERROR\nResult: warning") == "ERROR; WARNING"
    assert g.scanner_result_validation("Manual", "ERROR; WARNING") == "CONFLICT"
    assert g.scanner_result_validation("Manual", "") == "NOT_PRESENT"
    r = sc_comp("1000906", "STIG check", "High", "PASSED", "x", "hostA", "10.1.0.1")
    rr = g.normalize_rows([r], {}, {})[0]
    assert rr["RowFlag"] == "WARNING" and "Scanner Result/severity conflict" in rr["FlagReason"]
    base = dict(rr, **{"Scanner Result": "FAILED", "Scanner Result Validation": "PASS"})
    other = dict(rr, **{"Scanner Result": "PASSED", "Scanner Result Validation": "CONFLICT"})
    combined = g.aggregate([base, other], g.COMP_HEADERS, "COMP")[0]
    assert combined["Scanner Result"] == "FAILED; PASSED"
    assert combined["Scanner Result Validation"] == "CONFLICT"
    prior = dict(base, **{"Scanner Result": "FAILED", "Scanner Result Validation": "CONFLICT"})
    current = dict(base, **{"Scanner Result": "PASSED", "Scanner Result Validation": "PASS"})
    merged = g.merge_baseline_rows([prior], [current])[0]
    assert (merged["Scanner Result"], merged["Scanner Result Validation"]) == ("PASSED","PASS")
    q = g.build_pq_queries(Path("."))
    assert 'fxScannerResult(fxFirstField(r,{"Plugin Text","Plugin Output"}))' in q["qry_NormalizedSource"]
    assert 'scannerValidation="CONFLICT"' in q["qry_NormalizedSource"]
    assert 'expected = if family="Compliance" then (if complianceResult="Passed" and resultValidation<>"CONFLICT"' in q["qry_NormalizedSource"]
    for name in ("qry_CompliancePOAM","qry_ComplianceBaseline","qry_BaselineSeed"):
        assert '"Scanner Result","Scanner Result Validation"' in q[name]


def test_seeded_baseline_prefers_current_raw_cross_reference():
    g = _load_generator()
    shared = {"Plugin ID": "900091", "Control Reference": "V-111", "Compliance Title": "check",
              "CAT": "CAT I", "CAT Source Field": "STIG Severity", "CAT Source Value": "I"}
    old = dict(shared, **{"Cross Reference": "CCI|old"})
    now = dict(shared, **{"Cross Reference": "CCI|current"})
    assert g.merge_baseline_rows([old],[now])[0]["Cross Reference"] == "CCI|current"
    assert g.merge_baseline_rows([old],[dict(now, **{"Cross Reference": ""})])[0]["Cross Reference"] == "CCI|old"
    q = g.build_pq_queries(Path("."))["fxA28BaselineTargets"]
    assert 'CrossReferenceEvidence = (t as table)' in q
    assert '{"Cross Reference", each CrossReferenceEvidence(_), type text}' in q
    assert '{"CAT Source Value", each BestCATValue(_), type text}' in q


def test_sc_compliance_unknown_cat_has_no_due_date(tmp_path):
    row = sc_comp("1000127", "RHEL-09-211050 - no CAT anywhere", "High", "FAILED", "x", "hostA", "10.1.0.1",
                  xref="STIG-ID|RHEL-09-211050")
    s = run_sc_build(tmp_path, [row])
    r = s["Compliance POAM"][0]
    assert r["CAT"] in ("Unknown", "", None)
    assert r["DueDate"] in ("", None)


def test_sc_first_discovered_date_gives_due_date(tmp_path):
    """Security Center writes 'Jan 1, 2026 08:00:00 EST' (a24b). A High vulnerability is due 21 days later."""
    rows = [sc_vuln("200099", "High", "hostA", "10.1.0.1", "Installed package : x-1\nFixed package : x-2")]
    s = run_sc_build(tmp_path, rows)
    due = s["Vulnerability POAM"][0]["DueDate"]
    assert due not in (None, ""), "Security Center date format not parsed"
    assert str(due)[:10] == "2026-01-22"


def test_parse_date_formats():
    import importlib.util as _u
    spec = _u.spec_from_file_location("g", str(GEN)); g = _u.module_from_spec(spec)
    _argv = sys.argv; sys.argv = ["x"]
    try:
        spec.loader.exec_module(g)
    except SystemExit:
        pass
    finally:
        sys.argv = _argv
    cases = {"Jan 1, 2026 08:00:00 EST": "2026-01-01", "2026-01-01T08:00:00": "2026-01-01", "01/02/2026": "2026-01-02",
             "1/2/26": "2026-01-02", "01-Jan-2026": "2026-01-01", "garbage": None, "": None}
    for raw, want in cases.items():
        got = g.parse_date(raw)
        assert (got.isoformat() if got else None) == want, (raw, got)
