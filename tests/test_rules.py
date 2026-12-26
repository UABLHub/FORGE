"""Business-rule tests for the FORGE Lite Python lane (static build).

Each test builds a tiny input folder, runs the generator with --static-fallback,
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


def run_build(tmp_path, comp_rows=(), vuln_rows=()):
    inp = tmp_path / "in"
    out = tmp_path / "out"
    inp.mkdir()
    if comp_rows:
        write_csv(inp / "compliance.csv", COMP_HEADERS, comp_rows)
    if vuln_rows:
        write_csv(inp / "vuln.csv", VULN_HEADERS, vuln_rows)
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(inp), "--out-dir", str(out),
                        "--run-id", "T01", "--environment", "TEST", "--static-fallback"],
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    xlsx = next(out.glob("*STATIC-FALLBACK.xlsx"))
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    sheets = {}
    for name in ("Vulnerability POAM", "Compliance POAM", "Compliance Baseline"):
        rows = list(wb[name].iter_rows(values_only=True))
        hdr = list(rows[0])
        sheets[name] = [dict(zip(hdr, r)) for r in rows[1:] if any(v not in (None, "") for v in r)]
        sheets[name + " headers"] = hdr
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
    assert "CAT Source Value" not in s["Compliance POAM headers"]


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
