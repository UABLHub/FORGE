"""FORGE Dev-box workflow gate: proves on real Excel what the Linux sandbox cannot.

Run on the Dev Windows machine (Python + pywin32 + desktop Excel), against a
workbook the generator just built natively:

    py tools\\dev_workflow_gate.py --workbook C:\\ACAS\\Reports\\FORGE_V25_1_LITE_A5_R01.xlsm

It works on a COPY of the workbook and never touches the original. Four tests,
in the order an operator works:

  T0  open the prebaked copy and count rows in every output table
  T1  refresh each query in dependency order (Raw -> Normalized -> POAMs -> Baseline -> Route Reconciliation)
  T2  Clear (ClearContents on query tables) -> save -> close -> reopen -> refresh in order again
  T3  Refresh All, then wait for every table to finish

Pass rules: every table refreshes without error; Compliance POAM is non-empty
whenever the prebake had rows; T1, T2 and T3 row counts equal the prebake
counts (the Python lane and Power Query agree); every refresh finishes inside
--table-budget seconds; Severity/CAT/Status columns on operator sheets carry
conditional formatting.

Writes <copy>.workflow_gate.json and .md next to the copy. Send back the .md
(or both files). A stall is reported with the step it stalled on; the watchdog
kills only the Excel processes this script started.
"""
import argparse
import json
import os
import shutil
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


def excel_pids():
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq EXCEL.EXE", "/FO", "CSV", "/NH"],
                             capture_output=True, text=True).stdout
        return {int(line.split('","')[1]) for line in out.splitlines() if line.startswith('"EXCEL.EXE"')}
    except Exception:
        return set()


# ---------------------------------------------------------------- child (does the Excel work)
def child(cfg_path):
    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    progress = Path(cfg["progress"])
    report = {"tests": {}, "errors": []}

    def mark(stage, **kw):
        kw.update(stage=stage, t=time.time())
        progress.write_text(json.dumps(kw), encoding="utf-8")

    def save_report():
        Path(cfg["result"]).write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    excel = win32com.client.DispatchEx("Excel.Application")
    excel.Visible = False
    excel.DisplayAlerts = False
    excel.AskToUpdateLinks = False
    path = cfg["copy"]

    def open_wb():
        mark("OPEN")
        return excel.Workbooks.Open(path, UpdateLinks=0)

    def table(wb, sheet, tbl):
        return wb.Worksheets(sheet).ListObjects(tbl)

    def counts(wb):
        out = {}
        for q, sheet, tbl in ORDER:
            try:
                out[q] = int(table(wb, sheet, tbl).ListRows.Count)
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
                rows = int(table(wb, sheet, tbl).ListRows.Count)
            except Exception as exc:
                rows = f"ERROR {exc}"
            steps.append({"query": q, "seconds": secs, "rows": rows, "error": err})
            mark("REFRESH_DONE", test=label, query=q, seconds=secs)
            report["tests"][label] = steps
            save_report()
        return steps

    wb = None
    try:
        wb = open_wb()
        report["tests"]["T0_prebake_counts"] = counts(wb)
        cf = {}
        for sheet in OPERATOR_SHEETS:
            try:
                ws = wb.Worksheets(sheet)
                hdr = {str(ws.Cells(1, c).Value or ""): c for c in range(1, 60)}
                for col in CF_COLUMNS:
                    if col in hdr:
                        cf[f"{sheet}!{col}"] = int(ws.Cells(2, hdr[col]).FormatConditions.Count)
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
        mark("SAVE_CLOSE")
        wb.Save()
        wb.Close(SaveChanges=False)
        wb = open_wb()
        refresh_in_order(wb, "T2_clear_save_reopen_refresh")

        mark("REFRESH_ALL")
        t0 = time.monotonic()
        try:
            wb.RefreshAll()
            deadline = time.monotonic() + cfg["table_budget"] * len(ORDER)
            while time.monotonic() < deadline:
                busy = []
                for q, sheet, tbl in ORDER:
                    try:
                        if table(wb, sheet, tbl).QueryTable.Refreshing:
                            busy.append(q)
                    except Exception:
                        pass
                if not busy:
                    break
                mark("REFRESH_ALL_WAIT", query=",".join(busy))
                time.sleep(2)
            report["tests"]["T3_refresh_all"] = {"seconds": round(time.monotonic() - t0, 1), "counts": counts(wb)}
        except Exception as exc:
            report["tests"]["T3_refresh_all"] = {"error": str(exc)}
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
        try:
            excel.Quit()
        except Exception:
            pass


# ---------------------------------------------------------------- parent (watchdog + verdict)
def verdict(rep, budget):
    checks = []
    t0 = rep["tests"].get("T0_prebake_counts", {})

    def add(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    for label in ("T1_refresh_in_order", "T2_clear_save_reopen_refresh"):
        steps = rep["tests"].get(label)
        if not steps:
            add(f"{label} completed", False, "did not run or stalled")
            continue
        add(f"{label} completed all {len(ORDER)} tables", len(steps) == len(ORDER), f"{len(steps)} of {len(ORDER)}")
        for s in steps:
            add(f"{label} {s['query']} no error", not s["error"], s["error"][:200])
            add(f"{label} {s['query']} under {budget}s", isinstance(s["seconds"], (int, float)) and s["seconds"] <= budget, f"{s['seconds']}s")
            exp = t0.get(s["query"])
            if isinstance(exp, int):
                add(f"{label} {s['query']} rows equal prebake", s["rows"] == exp, f"{s['rows']} vs prebake {exp}")
        comp = next((s for s in steps if s["query"] == "qry_CompliancePOAM"), None)
        if comp and isinstance(t0.get("qry_CompliancePOAM"), int) and t0["qry_CompliancePOAM"] > 0:
            add(f"{label} Compliance POAM non-empty", isinstance(comp["rows"], int) and comp["rows"] > 0, str(comp["rows"]))
    t3 = rep["tests"].get("T3_refresh_all", {})
    if "counts" in t3:
        for q, n in t3["counts"].items():
            exp = t0.get(q)
            if isinstance(exp, int):
                add(f"T3 Refresh All {q} rows equal prebake", n == exp, f"{n} vs prebake {exp}")
    else:
        add("T3 Refresh All completed", False, t3.get("error", "did not run"))
    for k, v in rep["tests"].get("conditional_formatting", {}).items():
        add(f"conditional formatting on {k}", isinstance(v, int) and v > 0, str(v))
    for e in rep.get("errors", []):
        add("no script error", False, e[:200])
    return checks


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--_child":
        child(sys.argv[2])
        return
    ap = argparse.ArgumentParser(description="FORGE Dev-box operator workflow gate")
    ap.add_argument("--workbook", required=True)
    ap.add_argument("--table-budget", type=int, default=180, help="max seconds per table refresh")
    ap.add_argument("--inactivity", type=int, default=600, help="kill Excel after this many seconds with no progress")
    a = ap.parse_args()
    src = Path(a.workbook)
    copy = src.with_name(src.stem + "_WORKFLOW_TEST" + src.suffix)
    shutil.copy2(src, copy)
    cfg = {"copy": str(copy), "progress": str(copy) + ".progress.json", "result": str(copy) + ".workflow_raw.json",
           "table_budget": a.table_budget}
    cfg_path = str(copy) + ".cfg.json"
    Path(cfg_path).write_text(json.dumps(cfg), encoding="utf-8")
    before = excel_pids()
    proc = subprocess.Popen([sys.executable, __file__, "--_child", cfg_path])
    last, last_t, stalled = "", time.monotonic(), ""
    while proc.poll() is None:
        try:
            cur = Path(cfg["progress"]).read_text(encoding="utf-8")
            if cur != last:
                last, last_t = cur, time.monotonic()
                p = json.loads(cur)
                print("FORGE workflow:", p.get("stage"), p.get("test", ""), p.get("query", ""), flush=True)
        except Exception:
            pass
        if time.monotonic() - last_t > a.inactivity:
            stalled = last
            proc.kill()
            for pid in excel_pids() - before:
                subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
            break
        time.sleep(1)
    rep = json.loads(Path(cfg["result"]).read_text(encoding="utf-8")) if Path(cfg["result"]).exists() else {"tests": {}, "errors": []}
    if stalled:
        rep["errors"].append(f"STALLED (no progress for {a.inactivity}s) at {stalled}")
    checks = verdict(rep, a.table_budget)
    failed = [c for c in checks if not c["pass"]]
    rep["checks"] = checks
    rep["verdict"] = "PASS" if checks and not failed else "FAIL"
    rep["workbook"] = str(src)
    out_json = Path(str(copy) + ".workflow_gate.json")
    out_json.write_text(json.dumps(rep, indent=2, default=str), encoding="utf-8")
    lines = [f"# FORGE workflow gate: {rep['verdict']}", "", f"Workbook: {src}", f"Checks: {len(checks)}, failed: {len(failed)}", ""]
    for label in ("T1_refresh_in_order", "T2_clear_save_reopen_refresh"):
        lines += [f"## {label}", "", "| Query | Rows | Seconds | Error |", "| --- | --- | --- | --- |"]
        for s in rep["tests"].get(label, []):
            lines.append(f"| {s['query']} | {s['rows']} | {s['seconds']} | {s['error'][:120]} |")
        lines.append("")
    lines += ["## Failed checks", ""] + [f"- {c['check']}: {c['detail']}" for c in failed] + [""]
    Path(str(copy) + ".workflow_gate.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:4]))
    print("Report:", str(copy) + ".workflow_gate.md")
    sys.exit(0 if rep["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
