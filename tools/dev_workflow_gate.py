"""FORGE Dev-box workflow gate: proves on real Excel what the Linux sandbox cannot.

Run on the Dev Windows machine (Python + pywin32 + desktop Excel), against a workbook the
generator just built natively:

    py tools\\dev_workflow_gate.py --workbook C:\\ACAS\\Reports\\FORGE_V25_1_LITE_A13_R01_PROD.xlsx

Test the *_PROD.xlsx: it is the macro-free file meant for prod. The .xlsm stays on Dev.

It works on a COPY of the workbook and never touches the original. By default the copy runs the
way prod does: macros disabled, and Power Query privacy levels enforced (FastCombine off). Pass
--macros-on or --fast-combine only to compare against the old Dev behavior.

Expected row counts come from the build's own *_GATE_RESULT.json (the Python lane). They are not
taken from what the workbook already holds, so a build that prebaked 0 rows cannot pass. Rows are
counted only when they hold a value: a cleared table keeps blank rows, and those don't count.

Tests, in the order an operator works:
  T0  open the copy; record privacy settings, table source types, conditional formatting, rows
  T1  refresh each query in dependency order
  T2  clear every query table (select the data, press Delete), save, close, reopen, refresh in order
  T3  Refresh All, wait for every table, and check that nothing is still refreshing

Pass rules:
  - every table refreshes without error, inside --table-budget seconds
  - T1/T2/T3 non-blank row counts equal the Python build's counts
  - Compliance POAM is non-empty when Python had rows
  - T3 finishes inside --total-budget seconds
  - Severity/CAT/Status columns carry conditional formatting

Writes <copy>.workflow_gate.json and .md next to the copy. Send back the .md. The watchdog kills
only the Excel process this script started, never one you opened yourself.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ORDER = [
    ("qry_RawSource", "Raw Source", "tblRawSource"),
    ("qry_NormalizedSource", "Normalized Source", "tblNormalizedSource"),
    ("qry_NeedsClassification", "Needs Classification", "tblNeedsClassification"),
    ("qry_VulnerabilityPOAM", "Vulnerability POAM", "tblVulnerabilityPOAM"),
    ("qry_CompliancePOAM", "Compliance POAM", "tblCompliancePOAM"),
    ("qry_ApplicationPOAM", "Application POAM", "tblApplicationPOAM"),
    ("qry_ComplianceBaseline", "Compliance Baseline", "tblComplianceBaseline"),
    ("qry_RouteReconciliation", "Route Reconciliation", "tblRouteReconciliation"),
]
OPERATOR_SHEETS = ["Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline"]
CF_COLUMNS = ["Severity", "CAT", "Status", "SLAStatus"]
# Python build metric -> query whose loaded table should hold that many rows.
EXPECTED_FROM_METRICS = {
    "qry_RawSource": "source_rows",
    "qry_NormalizedSource": "source_rows",
    "qry_VulnerabilityPOAM": "vulnerability_poam",
    "qry_CompliancePOAM": "compliance_poam",
    "qry_ApplicationPOAM": "application_poam",
    "qry_ComplianceBaseline": "compliance_baseline_seed_merge_estimate",
}


def find_expected(src: Path, explicit: str):
    path = Path(explicit).resolve() if explicit else None
    if path is None:
        base = src.stem.split("_STATIC")[0]
        base = base[:-5] if base.endswith("_PROD") else base
        cands = sorted(src.parent.glob(base + "*GATE_RESULT.json")) or sorted(src.parent.glob("*GATE_RESULT.json"))
        path = cands[-1] if cands else None
    if path is None or not path.exists():
        return None, None
    m = json.loads(path.read_text(encoding="utf-8")).get("metrics", {})
    exp = {q: m[k] for q, k in EXPECTED_FROM_METRICS.items() if isinstance(m.get(k), int)}
    return exp, str(path)


# ---------------------------------------------------------------- child (does the Excel work)
def child(cfg_path):
    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    progress = Path(cfg["progress"])
    report = {"tests": {}, "errors": [], "environment": {}}

    def mark(stage, **kw):
        kw.update(stage=stage, t=time.time())
        progress.write_text(json.dumps(kw), encoding="utf-8")

    def save_report():
        Path(cfg["result"]).write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

    import pythoncom
    import win32com.client
    import win32process
    pythoncom.CoInitialize()
    excel = win32com.client.DispatchEx("Excel.Application")
    try:
        report["environment"]["excel_pid"] = win32process.GetWindowThreadProcessId(excel.Hwnd)[1]
    except Exception as exc:
        report["environment"]["excel_pid_error"] = str(exc)
    Path(cfg["pidfile"]).write_text(str(report["environment"].get("excel_pid", "")), encoding="utf-8")
    excel.Visible = False
    excel.DisplayAlerts = False
    excel.AskToUpdateLinks = False
    # 3 = msoAutomationSecurityForceDisable (prod blocks macros); 1 = low (macros on).
    excel.AutomationSecurity = 1 if cfg["macros_on"] else 3
    report["environment"]["macros"] = "on" if cfg["macros_on"] else "disabled (prod-like)"
    report["environment"]["excel_version"] = str(excel.Version)
    path = cfg["copy"]

    def open_wb():
        mark("OPEN")
        return excel.Workbooks.Open(path, UpdateLinks=0)

    def table(wb, sheet, tbl):
        return wb.Worksheets(sheet).ListObjects(tbl)

    def nonblank_rows(lo):
        body = lo.DataBodyRange
        if body is None:
            return 0
        vals = body.Value
        if not isinstance(vals, tuple):
            return 1 if vals not in (None, "") else 0
        return sum(1 for row in vals if any(v not in (None, "") for v in (row if isinstance(row, tuple) else (row,))))

    def counts(wb):
        out = {}
        for q, sheet, tbl in ORDER:
            try:
                out[q] = nonblank_rows(table(wb, sheet, tbl))
            except Exception as exc:
                out[q] = f"ERROR {exc}"
        return out

    def refresh_in_order(wb, label):
        steps = []
        for q, sheet, tbl in ORDER:
            mark("REFRESH_BEGIN", test=label, query=q)
            t0 = time.monotonic()
            err = ""
            try:
                lo = table(wb, sheet, tbl)
                lo.QueryTable.BackgroundQuery = False
                lo.QueryTable.Refresh(False)
            except Exception as exc:
                err = str(exc)
            secs = round(time.monotonic() - t0, 1)
            try:
                rows = nonblank_rows(table(wb, sheet, tbl))
            except Exception as exc:
                rows = f"ERROR {exc}"
            steps.append({"query": q, "seconds": secs, "rows": rows, "error": err})
            mark("REFRESH_DONE", test=label, query=q, seconds=secs)
            report["tests"][label] = steps
            save_report()
        return steps

    def privacy(wb, when):
        try:
            report["environment"][f"fast_combine_{when}"] = bool(wb.Queries.FastCombine)
        except Exception as exc:
            report["environment"][f"fast_combine_{when}"] = f"ERROR {exc}"

    wb = None
    try:
        wb = open_wb()
        privacy(wb, "as_built")
        if not cfg["fast_combine"]:
            try:
                wb.Queries.FastCombine = False
            except Exception as exc:
                report["errors"].append(f"could not turn FastCombine off: {exc}")
        privacy(wb, "under_test")
        src_types = {}
        for q, sheet, tbl in ORDER:
            try:
                src_types[q] = int(table(wb, sheet, tbl).SourceType)
            except Exception as exc:
                src_types[q] = f"ERROR {exc}"
        report["environment"]["list_object_source_types"] = src_types
        report["tests"]["T0_counts_as_opened"] = counts(wb)
        cf = {}
        for sheet in OPERATOR_SHEETS:
            try:
                ws = wb.Worksheets(sheet)
                hdr = {str(ws.Cells(1, c).Value or ""): c for c in range(1, 80)}
                for col in CF_COLUMNS:
                    if col in hdr:
                        fcs = ws.Cells(2, hdr[col]).FormatConditions
                        rules = []
                        for i in range(1, int(fcs.Count) + 1):
                            try:
                                rules.append(str(fcs(i).Formula1))
                            except Exception:
                                rules.append("?")
                        cf[f"{sheet}!{col}"] = {"count": len(rules), "formulas": rules[:12]}
            except Exception as exc:
                cf[sheet] = f"ERROR {exc}"
        report["tests"]["conditional_formatting"] = cf
        save_report()

        refresh_in_order(wb, "T1_refresh_in_order")

        mark("CLEAR")
        for q, sheet, tbl in ORDER:
            try:
                lo = table(wb, sheet, tbl)
                if lo.DataBodyRange is not None:
                    lo.DataBodyRange.ClearContents()
            except Exception as exc:
                report["errors"].append(f"clear {q}: {exc}")
        report["tests"]["T2_counts_after_clear"] = counts(wb)
        mark("SAVE_CLOSE")
        wb.Save()
        wb.Close(SaveChanges=False)
        wb = open_wb()
        privacy(wb, "after_reopen")
        refresh_in_order(wb, "T2_clear_save_reopen_refresh")

        mark("REFRESH_ALL")
        t0 = time.monotonic()
        t3 = {}
        try:
            wb.RefreshAll()
        except Exception as exc:
            t3["error"] = str(exc)
        deadline = time.monotonic() + cfg["total_budget"]
        busy, probe_errors = [], []
        while time.monotonic() < deadline:
            busy, probe_errors = [], []
            for q, sheet, tbl in ORDER:
                try:
                    if table(wb, sheet, tbl).QueryTable.Refreshing:
                        busy.append(q)
                except Exception as exc:
                    probe_errors.append(f"{q}: {exc}")
            if not busy:
                break
            mark("REFRESH_ALL_WAIT", query=",".join(busy))
            time.sleep(2)
        t3.update({"seconds": round(time.monotonic() - t0, 1), "still_refreshing": busy,
                   "probe_errors": probe_errors, "counts": counts(wb)})
        report["tests"]["T3_refresh_all"] = t3
        save_report()
        mark("DONE")
    except Exception as exc:
        report["errors"].append(str(exc))
        save_report()
    finally:
        try:
            if wb is not None:
                wb.Close(SaveChanges=False)
        except Exception:
            pass
        mark("QUIT")
        try:
            excel.Quit()
        except Exception:
            pass
        mark("EXITED")


# ---------------------------------------------------------------- parent (watchdog + verdict)
def verdict(rep, expected, table_budget, total_budget):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    env = rep.get("environment", {})
    add("expected counts come from the Python build", bool(expected), rep.get("expected_source") or "no *_GATE_RESULT.json found; pass --expected")
    add("macros disabled as in prod", env.get("macros", "").startswith("disabled"), env.get("macros", "unknown"))
    add("privacy levels enforced (FastCombine off)", env.get("fast_combine_under_test") is False, str(env.get("fast_combine_under_test")))
    expected = expected or {}
    if expected.get("qry_CompliancePOAM", 0) == 0:
        add("Python build produced Compliance POAM rows", False, f"{expected.get('qry_CompliancePOAM')}: use scans with compliance findings")

    for label in ("T1_refresh_in_order", "T2_clear_save_reopen_refresh"):
        steps = rep["tests"].get(label)
        if not steps:
            add(f"{label} completed", False, "did not run or stalled")
            continue
        add(f"{label} completed all {len(ORDER)} tables", len(steps) == len(ORDER), f"{len(steps)} of {len(ORDER)}")
        for s in steps:
            add(f"{label} {s['query']} no error", not s["error"], s["error"][:200])
            add(f"{label} {s['query']} under {table_budget}s", isinstance(s["seconds"], (int, float)) and s["seconds"] <= table_budget, f"{s['seconds']}s")
            exp = expected.get(s["query"])
            if isinstance(exp, int):
                add(f"{label} {s['query']} rows equal Python build", s["rows"] == exp, f"{s['rows']} vs {exp}")
        comp = next((s for s in steps if s["query"] == "qry_CompliancePOAM"), None)
        add(f"{label} Compliance POAM non-empty", comp is not None and isinstance(comp["rows"], int) and comp["rows"] > 0, str(comp and comp["rows"]))
    cleared = rep["tests"].get("T2_counts_after_clear", {})
    if cleared:
        add("Clear leaves no data in query tables", all(v == 0 for v in cleared.values() if isinstance(v, int)), json.dumps(cleared))
    t3 = rep["tests"].get("T3_refresh_all", {})
    if "counts" in t3:
        add("T3 Refresh All raised no error", "error" not in t3, t3.get("error", "")[:200])
        add("T3 nothing still refreshing", not t3.get("still_refreshing"), ",".join(t3.get("still_refreshing", [])))
        add("T3 refresh state readable", not t3.get("probe_errors"), "; ".join(t3.get("probe_errors", []))[:200])
        add(f"T3 Refresh All under {total_budget}s", t3.get("seconds", 1e9) <= total_budget, f"{t3.get('seconds')}s")
        for q, n in t3["counts"].items():
            exp = expected.get(q)
            if isinstance(exp, int):
                add(f"T3 {q} rows equal Python build", n == exp, f"{n} vs {exp}")
    else:
        add("T3 Refresh All completed", False, t3.get("error", "did not run"))
    for k, v in rep["tests"].get("conditional_formatting", {}).items():
        add(f"conditional formatting on {k}", isinstance(v, dict) and v.get("count", 0) > 0, json.dumps(v)[:200])
    for e in rep.get("errors", []):
        add("no script error", False, e[:200])
    return checks


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--_child":
        child(sys.argv[2])
        return
    ap = argparse.ArgumentParser(description="FORGE Dev-box operator workflow gate")
    ap.add_argument("--workbook", required=True)
    ap.add_argument("--expected", default="", help="the build's *_GATE_RESULT.json (found next to the workbook if omitted)")
    ap.add_argument("--table-budget", type=int, default=180, help="max seconds per table refresh")
    ap.add_argument("--total-budget", type=int, default=900, help="max seconds for Refresh All")
    ap.add_argument("--inactivity", type=int, default=600, help="kill Excel after this many seconds with no progress")
    ap.add_argument("--macros-on", action="store_true", help="run with macros enabled (not prod-like)")
    ap.add_argument("--fast-combine", action="store_true", help="keep FastCombine as built (not prod-like)")
    a = ap.parse_args()
    import shutil
    src = Path(a.workbook).resolve()
    copy = src.with_name(src.stem + "_WORKFLOW_TEST" + src.suffix)
    shutil.copy2(src, copy)
    expected, expected_src = find_expected(src, a.expected)
    cfg = {"copy": str(copy), "progress": str(copy) + ".progress.json", "result": str(copy) + ".workflow_raw.json",
           "pidfile": str(copy) + ".excel_pid", "table_budget": a.table_budget, "total_budget": a.total_budget,
           "macros_on": a.macros_on, "fast_combine": a.fast_combine}
    cfg_path = str(copy) + ".cfg.json"
    Path(cfg_path).write_text(json.dumps(cfg), encoding="utf-8")
    for f in (cfg["progress"], cfg["result"], cfg["pidfile"]):
        Path(f).unlink(missing_ok=True)
    proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--_child", cfg_path])
    last, last_stage, last_t, stalled = "", "", time.monotonic(), ""
    while proc.poll() is None:
        try:
            cur = Path(cfg["progress"]).read_text(encoding="utf-8")
            if cur != last:
                last, last_t = cur, time.monotonic()
                p = json.loads(cur)
                last_stage = p.get("stage", "")
                print("FORGE workflow:", last_stage, p.get("test", ""), p.get("query", ""), flush=True)
        except Exception:
            pass
        if time.monotonic() - last_t > a.inactivity:
            stalled = last
            proc.kill()
            try:
                pid = int(Path(cfg["pidfile"]).read_text(encoding="utf-8").strip())
                subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
            except Exception:
                pass
            break
        time.sleep(1)
    rep = json.loads(Path(cfg["result"]).read_text(encoding="utf-8")) if Path(cfg["result"]).exists() else {"tests": {}, "errors": [], "environment": {}}
    rep["expected_source"] = expected_src
    rep["expected_counts"] = expected
    if stalled:
        if last_stage in ("QUIT", "DONE"):
            rep.setdefault("notes", []).append("Excel hung while quitting after the tests finished; the tests themselves completed.")
        else:
            rep["errors"].append(f"STALLED (no progress for {a.inactivity}s) at {stalled}")
    checks = verdict(rep, expected, a.table_budget, a.total_budget)
    failed = [c for c in checks if not c["pass"]]
    rep["checks"] = checks
    rep["verdict"] = "PASS" if checks and not failed else "FAIL"
    rep["workbook"] = str(src)
    Path(str(copy) + ".workflow_gate.json").write_text(json.dumps(rep, indent=2, default=str), encoding="utf-8")
    env = rep.get("environment", {})
    lines = [f"# FORGE workflow gate: {rep['verdict']}", "", f"Workbook: {src}", f"Checks: {len(checks)}, failed: {len(failed)}", "",
             "## Environment", "", f"- Excel {env.get('excel_version')}; macros {env.get('macros')}",
             f"- FastCombine as built {env.get('fast_combine_as_built')}, under test {env.get('fast_combine_under_test')}, after reopen {env.get('fast_combine_after_reopen')}",
             f"- Table source types: {json.dumps(env.get('list_object_source_types'))}",
             f"- Expected counts ({expected_src}): {json.dumps(expected)}",
             "- Also check Excel > Options > Privacy (Trust Center/Query Options) is not set to 'Always ignore Privacy Level settings'.", ""]
    for label in ("T1_refresh_in_order", "T2_clear_save_reopen_refresh"):
        lines += [f"## {label}", "", "| Query | Rows | Seconds | Error |", "| --- | --- | --- | --- |"]
        for s in rep["tests"].get(label, []):
            lines.append(f"| {s['query']} | {s['rows']} | {s['seconds']} | {s['error'][:120]} |")
        lines.append("")
    t3 = rep["tests"].get("T3_refresh_all", {})
    lines += ["## T3 Refresh All", "", f"{t3.get('seconds')}s; still refreshing: {t3.get('still_refreshing')}; counts: {json.dumps(t3.get('counts'))}", ""]
    lines += ["## Failed checks", ""] + [f"- {c['check']}: {c['detail']}" for c in failed] + [""]
    lines += [f"- note: {n}" for n in rep.get("notes", [])]
    Path(str(copy) + ".workflow_gate.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:4]))
    print("Report:", str(copy) + ".workflow_gate.md")
    sys.exit(0 if rep["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
