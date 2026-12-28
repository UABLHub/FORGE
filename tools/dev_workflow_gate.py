"""FORGE Dev-box workflow gate: proves on real Excel what the Linux sandbox cannot.

Run on the Dev Windows machine (Python + pywin32 + desktop Excel), against a workbook the
generator just built natively:

    py tools\\dev_workflow_gate.py --workbook C:\\ACAS\\Reports\\FORGE_V25_1_LITE_A24_R01_PROD.xlsx

Test the *_PROD.xlsx: it is the macro-free file meant for prod. The .xlsm stays on Dev.

It works on a COPY of the workbook and never touches the original. By default the copy runs the
way prod does: macros disabled, and Power Query privacy levels enforced (FastCombine off). Pass
--macros-on or --fast-combine only to compare against the old Dev behavior.

Expected row counts come from the build's own *_GATE_RESULT.json (the Python lane). They are not
taken from what the workbook already holds, so a build that prebaked 0 rows cannot pass. Rows are
counted only when they hold a value: a cleared table keeps blank rows, and those don't count.

Tests, in the order an operator works:
  T0  open the copy; record privacy settings, table source types, conditional formatting, rows
  T1  refresh the six loaded query tables in dependency order (A24; earlier builds have eight)
  T2  clear every query table (select the data, press Delete), save, close, reopen, refresh in order
  T3  Refresh All (a heartbeat keeps the watchdog informed while it runs); nothing may still be refreshing
  P   compare every stable operator-table column with *_PYTHON_REFERENCE.xlsx after T1, T2 and T3
  S   after T1, T2 and T3: set calculation to Automatic, CalculateFull, wait until CalculationState is
      xlDone, then read every live Executive Summary cell and compare it with the Python lane's number
      (metrics.executive_summary in *_GATE_RESULT.json). One mismatch fails the gate.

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
import re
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
# A24 defines these queries but does not bind their results to worksheets.
CONNECTION_ONLY = [x for x in ORDER if x[0] in {"qry_NormalizedSource", "qry_RouteReconciliation"}]
A24_ORDER = [x for x in ORDER if x not in CONNECTION_ONLY]
PHASES = ("T1_refresh_in_order", "T2_clear_save_reopen_refresh", "T3_refresh_all")
VOLATILE_COLUMNS = {"LastModified"}
DATE_COLUMNS = {"DueDate", "TargetCompletion", "ActualCompletionDate", "First Observed"}
OPERATOR_SHEETS = ["Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline"]
CF_COLUMNS = ["Severity", "CAT", "Status", "SLAStatus"]
# Python-vs-Power-Query parity: every stable reference column on these sheets.
PARITY_SHEETS = {"qry_VulnerabilityPOAM": "Vulnerability POAM", "qry_CompliancePOAM": "Compliance POAM",
                 "qry_ApplicationPOAM": "Application POAM", "qry_ComplianceBaseline": "Compliance Baseline"}
# Multi-value cells: compare sorted members, retaining multiplicity.
LIST_COLUMNS = {"Host (IP)", "EvidenceVariantKeyList"}
# a26d: live Executive Summary (worksheet formulas) checked after every refresh phase.
SUMMARY_SHEET = "Executive Summary"
XL_CALC_AUTOMATIC, XL_CALC_DONE = -4105, 0
XL_ERROR_CODES = {-2146826281: "#DIV/0!", -2146826246: "#N/A", -2146826259: "#NAME?", -2146826288: "#NULL!",
                  -2146826252: "#NUM!", -2146826265: "#REF!", -2146826273: "#VALUE!"}


def summary_value_matches(expected, actual):
    """Python number vs Excel value: numbers within 1e-6, text exact, Excel errors never match a number."""
    if isinstance(actual, int) and actual in XL_ERROR_CODES:
        actual = XL_ERROR_CODES[actual]
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        return isinstance(actual, (int, float)) and not isinstance(actual, bool) and abs(float(actual) - float(expected)) <= 1e-6
    return ("" if actual is None else str(actual).strip()) == ("" if expected is None else str(expected).strip())


def summary_mismatches(expected, cells, actual):
    """expected {metric: python value}, cells {metric: address}, actual {metric: Excel value}."""
    out = []
    for key, value in expected.items():
        got = actual.get(key, "MISSING")
        if isinstance(got, int) and got in XL_ERROR_CODES:
            got = XL_ERROR_CODES[got]
        if not summary_value_matches(value, got):
            out.append({"metric": key, "cell": cells.get(key), "python": value, "excel": got})
    return out


def load_summary_expectations(expected_src):
    if not expected_src:
        return None
    m = json.loads(Path(expected_src).read_text(encoding="utf-8")).get("metrics", {})
    values, cells = m.get("executive_summary"), m.get("executive_summary_cells")
    if not isinstance(values, dict) or not isinstance(cells, dict) or not values or set(values) != set(cells):
        return None
    return {"values": values, "cells": cells}


def norm_cell(v):
    if v is None:
        return ""
    if hasattr(v, "year") and hasattr(v, "month"):
        return f"{v.year:04d}-{v.month:02d}-{v.day:02d}"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def norm_value(col, v):
    t = norm_cell(v)
    # Never truncate date-looking evidence, identifiers or remarks.
    if col in DATE_COLUMNS and len(t) >= 10 and t[4] == "-" and t[7] == "-" and t[:4].isdigit():
        t = t[:10]
    if col in LIST_COLUMNS and t:
        import re as _re
        return "; ".join(sorted(x.strip() for x in _re.split(r"[;\n]", t) if x.strip()))
    return t


def exact_value(col, v):
    """A25: preserve textual content and list order; normalize only Excel value types.

    Empty cell vs empty string, integral COM doubles, and native/date-string dates
    are representation differences. Never trim, split, sort or truncate evidence.
    """
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    t = str(v)
    if col in DATE_COLUMNS:
        # Excel date-only cells may round-trip as a midnight COM datetime.
        # Reject extra prose/non-midnight time instead of blindly truncating.
        date = re.fullmatch(r"(\d{4}-\d{2}-\d{2})(?:[ T]00:00:00(?:\.0+)?(?:Z|[+-]00:00)?)?", t)
        if date:
            return date.group(1)
    return t


def parity_rows(header, rows, cols, exact=False):
    idx = [header.index(c) for c in cols]
    normalize = exact_value if exact else norm_value
    return [tuple(normalize(c, r[i]) for c, i in zip(cols, idx))
            for r in rows if any(v not in (None, "") for v in r)]


def compare_parity(excel_snap, reference_path, exact=False):
    """Compare all stable reference columns. A25 exact mode also requires POAM row order."""
    import collections
    import openpyxl
    out = {}
    wb = openpyxl.load_workbook(reference_path, read_only=True, data_only=True)
    try:
        for q, sheet in PARITY_SHEETS.items():
            snap = excel_snap.get(q)
            if not isinstance(snap, dict) or sheet not in wb.sheetnames:
                out[q] = {"error": "missing in Excel snapshot or Python reference"}
                continue
            ref = list(wb[sheet].iter_rows(values_only=True))
            ref_hdr = [str(h or "") for h in (ref[0] if ref else [])]
            excel_hdr = snap["header"]
            if (not ref_hdr or not excel_hdr or "" in ref_hdr or "" in excel_hdr
                    or len(set(ref_hdr)) != len(ref_hdr) or len(set(excel_hdr)) != len(excel_hdr)):
                out[q] = {"error": "empty, blank or duplicate header in comparison"}
                continue
            cols = [c for c in ref_hdr if c not in VOLATILE_COLUMNS and c in excel_hdr]
            missing_in_excel = [c for c in ref_hdr if c not in excel_hdr]
            extra_in_excel = [c for c in excel_hdr if c not in ref_hdr]
            if not cols:
                out[q] = {"error": "no stable columns to compare"}
                continue
            python_rows = parity_rows(ref_hdr, ref[1:], cols, exact)
            excel_rows = parity_rows(excel_hdr, snap["rows"], cols, exact)
            a = collections.Counter(python_rows)
            b = collections.Counter(excel_rows)
            only_py, only_pq = list((a - b).elements()), list((b - a).elements())
            out[q] = {"columns": cols, "missing_in_excel": missing_in_excel, "extra_in_excel": extra_in_excel,
                      "python_rows": sum(a.values()), "power_query_rows": sum(b.values()),
                      "only_python": len(only_py), "only_power_query": len(only_pq),
                      "sample_only_python": [dict(zip(cols, r)) for r in only_py[:3]],
                      "sample_only_power_query": [dict(zip(cols, r)) for r in only_pq[:3]],
                      "exact_text": exact, "schema_order_match": ref_hdr == excel_hdr,
                      # Baseline is a ledger without POAM IDs, so compare its row multiset.
                      "poam_order_match": (python_rows == excel_rows) if "POAM ID" in ref_hdr else True}
    finally:
        wb.close()
    return out

# Python build metric -> query whose loaded table should hold that many rows.
EXPECTED_FROM_METRICS = {
    "qry_RawSource": "source_rows",
    "qry_NormalizedSource": "source_rows",
    "qry_NeedsClassification": "needs_classification",
    "qry_VulnerabilityPOAM": "vulnerability_poam",
    "qry_CompliancePOAM": "compliance_poam",
    "qry_ApplicationPOAM": "application_poam",
    "qry_ComplianceBaseline": "compliance_baseline_seed_merge_estimate",
}


def compare_manual_state(snap, expected_statuses):
    """a26c: MatchStatus values (non-blank, in row order) must equal the Python build's expectation."""
    if not isinstance(snap, dict):
        return {"error": f"Manual State snapshot missing: {snap}"}
    hdr = snap.get("header", [])
    if "MatchStatus" not in hdr:
        return {"error": "tblManualState has no MatchStatus column"}
    i = hdr.index("MatchStatus")
    actual = [str(r[i]) for r in snap.get("rows", []) if r[i] not in (None, "")]
    bad = [str(r[i]) for r in snap.get("rows", []) if isinstance(r[i], str) and r[i].startswith("#")]
    return {"match": actual == list(expected_statuses) and not bad, "excel": actual[:20], "python": list(expected_statuses)[:20],
            "excel_count": len(actual), "python_count": len(expected_statuses), "errors": bad[:5]}


def find_reference(src: Path, explicit: str):
    if explicit:
        p = Path(explicit).resolve()
        return str(p) if p.exists() else None
    base = src.stem.split("_STATIC")[0]
    base = base[:-5] if base.endswith("_PROD") else base
    path = src.parent / (base + "_PYTHON_REFERENCE.xlsx")
    return str(path) if path.exists() else None


def find_expected(src: Path, explicit: str):
    path = Path(explicit).resolve() if explicit else None
    if path is None:
        base = src.stem.split("_STATIC")[0]
        base = base[:-5] if base.endswith("_PROD") else base
        path = src.parent / (base + "_GATE_RESULT.json")
    if path is None or not path.exists():
        return None, None
    m = json.loads(path.read_text(encoding="utf-8")).get("metrics", {})
    exp = {q: m[k] for q, k in EXPECTED_FROM_METRICS.items() if isinstance(m.get(k), int)}
    return exp, str(path)


def lite_patch_version(gate):
    match = re.fullmatch(r"V25\.1 LITE A(\d+)[A-Z]*", str(gate.get("version", "")))
    return int(match.group(1)) if match else None


def load_plan(expected_src):
    """Fail closed: use the build manifest, never infer a plan from missing Excel tables."""
    if not expected_src:
        raise ValueError("Matching build gate not found; pass --expected.")
    gate = json.loads(Path(expected_src).read_text(encoding="utf-8"))
    metrics = gate.get("metrics", {})
    declared = metrics.get("loaded_query_outputs")
    retired = metrics.get("connection_only_queries")
    if declared is None and retired is None and (lite_patch_version(gate) or 0) < 24:
        return ORDER, []
    if (declared != {q: [s, t] for q, s, t in A24_ORDER}
            or retired != {q: [s, t] for q, s, t in CONNECTION_ONLY}):
        raise ValueError("Build output manifest does not match the A24 six-load contract.")
    return A24_ORDER, CONNECTION_ONLY


def atomic_json(path, obj):
    path = Path(path)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(obj, default=str), encoding="utf-8")
    for attempt in range(10):
        try:
            temp.replace(path)
            return
        except PermissionError:
            # Windows may briefly lock the progress file while the parent reads it.
            if attempt == 9:
                raise
            time.sleep(0.05)


def timeout_reason(now, last_activity, refresh_started, inactivity, total_budget):
    if refresh_started is not None and now - refresh_started > total_budget:
        return f"REFRESH ALL hard budget exceeded ({total_budget}s)"
    if now - last_activity > inactivity:
        return f"STALLED (no progress for {inactivity}s)"
    return ""


# ---------------------------------------------------------------- child (does the Excel work)
def child(cfg_path):
    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    progress = Path(cfg["progress"])
    order = cfg["order"]
    retired = cfg["connection_only"]
    report = {"tests": {}, "errors": [], "environment": {}, "excel_snapshots": {}}

    def mark(stage, **kw):
        kw.update(stage=stage, t=time.time())
        atomic_json(progress, kw)

    def save_report():
        atomic_json(cfg["result"], report)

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
        for q, sheet, tbl in order:
            try:
                out[q] = nonblank_rows(table(wb, sheet, tbl))
            except Exception as exc:
                out[q] = f"ERROR {exc}"
        return out

    def refresh_in_order(wb, label):
        steps = []
        for q, sheet, tbl in order:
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

    def take_snapshot(wb, label):
        snap = {}
        for q, sheet in PARITY_SHEETS.items():
            tbl = next(t for qq, _, t in order if qq == q)
            try:
                lo = table(wb, sheet, tbl)
                hdr = [str(h or "") for h in (lo.HeaderRowRange.Value[0] if lo.HeaderRowRange is not None else [])]
                body = lo.DataBodyRange
                vals = [] if body is None else body.Value
                if vals and not isinstance(vals[0], tuple):
                    vals = (vals,)
                snap[q] = {"header": hdr, "rows": [list(r) for r in (vals or [])]}
            except Exception as exc:
                snap[q] = f"ERROR {exc}"
        # a26c: the Manual State MatchStatus formula column (Excel-only view; Power Query never reads it).
        try:
            lo = table(wb, "Manual State", "tblManualState")
            hdr = [str(h or "") for h in lo.HeaderRowRange.Value[0]]
            body = lo.DataBodyRange
            vals = [] if body is None else body.Value
            if vals and not isinstance(vals[0], tuple):
                vals = (vals,)
            snap["_manual_state"] = {"header": hdr, "rows": [list(r) for r in (vals or [])]}
        except Exception as exc:
            snap["_manual_state"] = f"ERROR {exc}"
        report["excel_snapshots"][label] = snap
        save_report()


    def read_summary(wb, label):
        """Force a full recalculation, then read the live Executive Summary cells."""
        exp = cfg.get("summary") or {}
        if not exp:
            return
        mark("SUMMARY_RECALC", test=label)
        out = {"values": {}}
        t0 = time.monotonic()
        try:
            try:
                excel.Calculation = XL_CALC_AUTOMATIC  # an operator's Manual mode must not hide stale numbers
            except Exception as exc:
                out["set_calculation_error"] = str(exc)[:200]
            excel.CalculateFull()
            while int(excel.CalculationState) != XL_CALC_DONE and time.monotonic() - t0 < 300:
                time.sleep(0.5)
            out["calculation_mode"] = int(excel.Calculation)
            out["calculation_state"] = int(excel.CalculationState)
            out["seconds"] = round(time.monotonic() - t0, 1)
            ws = wb.Worksheets(SUMMARY_SHEET)
            for key, addr in exp["cells"].items():
                try:
                    v = ws.Range(addr).Value
                except Exception as exc:
                    v = f"READ ERROR {exc}"
                out["values"][key] = v if isinstance(v, (int, float, str, type(None))) else str(v)
        except Exception as exc:
            out["error"] = str(exc)[:300]
        report.setdefault("exec_summary_by_phase", {})[label] = out
        save_report()

    def check_connection_only(wb, when):
        state = {}
        for q, sheet, _tbl in retired:
            try:
                query_exists = str(wb.Queries(q).Name) == q
                table_count = int(wb.Worksheets(sheet).ListObjects.Count)
                independent = [str(conn.Name) for conn in wb.Connections
                               if str(conn.Name) in (q, "Query - " + q) and bool(conn.RefreshWithRefreshAll)]
                state[q] = {"query_exists": query_exists, "table_count": table_count, "independent_refresh": independent}
            except Exception as exc:
                state[q] = {"error": str(exc)}
        report["environment"]["connection_only_" + when] = state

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
        check_connection_only(wb, "as_built")
        src_types = {}
        for q, sheet, tbl in order:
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

        refresh_in_order(wb, PHASES[0])
        mark("SNAPSHOT", test="T1")
        take_snapshot(wb, PHASES[0])
        read_summary(wb, PHASES[0])

        mark("CLEAR")
        for q, sheet, tbl in order:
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
        check_connection_only(wb, "after_reopen")
        refresh_in_order(wb, PHASES[1])

        mark("SNAPSHOT", test="T2")
        take_snapshot(wb, PHASES[1])
        read_summary(wb, PHASES[1])

        # Refresh All runs synchronously (BackgroundQuery is off), so this call blocks until every
        # table is done. A side thread keeps the progress file moving so the watchdog does not
        # mistake a long Refresh All for a hang; --total-budget still caps it.
        import threading
        done = threading.Event()
        t0 = time.monotonic()
        deadline = t0 + cfg["total_budget"]

        def heartbeat():
            while not done.wait(15):
                mark("REFRESH_ALL_RUNNING", seconds=round(time.monotonic() - t0))

        mark("REFRESH_ALL")
        hb = threading.Thread(target=heartbeat, daemon=True)
        hb.start()
        t3 = {}
        try:
            wb.RefreshAll()
        except Exception as exc:
            t3["error"] = str(exc)
        finally:
            done.set()
            hb.join()
        busy, probe_errors = [], []
        while True:
            busy, probe_errors = [], []
            for q, sheet, tbl in order:
                try:
                    if table(wb, sheet, tbl).QueryTable.Refreshing:
                        busy.append(q)
                except Exception as exc:
                    probe_errors.append(f"{q}: {exc}")
            if not busy or time.monotonic() >= deadline:
                break
            mark("REFRESH_ALL_WAIT", query=",".join(busy), seconds=round(time.monotonic() - t0))
            time.sleep(2)
        t3.update({"seconds": round(time.monotonic() - t0, 1), "still_refreshing": busy,
                   "probe_errors": probe_errors, "counts": counts(wb)})
        report["tests"]["T3_refresh_all"] = t3
        save_report()
        mark("SNAPSHOT", test="T3")
        take_snapshot(wb, PHASES[2])
        read_summary(wb, PHASES[2])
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
def verdict(rep, expected, table_budget, total_budget, order=ORDER, retired=(), strict_phase=False):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    env = rep.get("environment", {})
    query_names = [q for q, _, _ in order]
    if strict_phase:
        add("privacy enforced as built and after reopen", env.get("fast_combine_as_built") is False and env.get("fast_combine_after_reopen") is False)
        types = env.get("list_object_source_types", {})
        add("every loaded surface is query-bound", set(types) == set(query_names) and all(v == 3 for v in types.values()), json.dumps(types))
        if retired:
            add("every A24 load has Python reference count", all(isinstance((expected or {}).get(q), int) for q in query_names))
            for when in ("as_built", "after_reopen"):
                actual = env.get("connection_only_" + when, {})
                for q, _, _ in retired:
                    state = actual.get(q, {})
                    add(f"{q} connection-only {when}", state.get("query_exists") is True and state.get("table_count") == 0 and state.get("independent_refresh") == [], json.dumps(state))
    add("expected counts come from the Python build", bool(expected), rep.get("expected_source") or "no *_GATE_RESULT.json found; pass --expected")
    # a26a: the Python build reads the same files with the same per-file rule as qry_RawSource.
    # A file it could not import, or an input folder with no rows, makes every count comparison
    # meaningless, so fail on it here instead of passing on silently missing data.
    safety = rep.get("build_input_safety")
    if isinstance(safety, dict):
        errors = safety.get("import_errors") or []
        add("Python build imported every source file", not errors,
            "; ".join(f"{e.get('SourceFile')}: {e.get('ImportError')}" for e in errors)[:300])
        add("Python build read at least one source row", not safety.get("zero_source_rows"),
            f"input files: {safety.get('input_files')}")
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
        add(f"{label} completed all {len(order)} tables", [step.get("query") for step in steps] == query_names, f"{len(steps)} of {len(order)}")
        for s in steps:
            add(f"{label} {s['query']} no error", not s["error"], s["error"][:200])
            add(f"{label} {s['query']} under {table_budget}s", isinstance(s["seconds"], (int, float)) and s["seconds"] <= table_budget, f"{s['seconds']}s")
            exp = expected.get(s["query"])
            if isinstance(exp, int):
                add(f"{label} {s['query']} rows equal Python build", s["rows"] == exp, f"{s['rows']} vs {exp}")
        comp = next((s for s in steps if s["query"] == "qry_CompliancePOAM"), None)
        add(f"{label} Compliance POAM non-empty", comp is not None and isinstance(comp["rows"], int) and comp["rows"] > 0, str(comp and comp["rows"]))
    cleared = rep["tests"].get("T2_counts_after_clear", {})
    add("Clear leaves no data in query tables", set(cleared) == set(query_names) and all(isinstance(v, int) and v == 0 for v in cleared.values()), json.dumps(cleared))
    t3 = rep["tests"].get("T3_refresh_all", {})
    if "counts" in t3:
        add("T3 Refresh All raised no error", "error" not in t3, t3.get("error", "")[:200])
        add("T3 nothing still refreshing", not t3.get("still_refreshing"), ",".join(t3.get("still_refreshing", [])))
        add("T3 refresh state readable", not t3.get("probe_errors"), "; ".join(t3.get("probe_errors", []))[:200])
        add(f"T3 Refresh All under {total_budget}s", t3.get("seconds", 1e9) <= total_budget, f"{t3.get('seconds')}s")
        add("T3 counts include every loaded table", set(t3["counts"]) == set(query_names), json.dumps(t3["counts"]))
        for q, n in t3["counts"].items():
            exp = expected.get(q)
            if isinstance(exp, int):
                add(f"T3 {q} rows equal Python build", n == exp, f"{n} vs {exp}")
    else:
        add("T3 Refresh All completed", False, t3.get("error", "did not run"))
    exact_text = rep.get("parity_mode") == "exact_stable_cells"

    def check_parity(parity, label):
        if parity is None:
            add("Python reference found for row-by-row parity" if not rep.get("python_reference") else f"row-by-row parity ran after {label}", False,
                "reference missing" if not rep.get("python_reference") else "no Excel snapshot")
            return
        add(f"row-by-row parity measured after {label}", set(parity) == set(PARITY_SHEETS), label)
        for q, r in parity.items():
            if "error" in r:
                add(f"parity {q} ({label})", False, r["error"])
                continue
            add(f"parity {q} has every Python column ({label})", not r.get("missing_in_excel") and not r.get("extra_in_excel"),
                json.dumps({"missing": r.get("missing_in_excel", []), "extra": r.get("extra_in_excel", [])}))
            if exact_text:
                add(f"parity {q} exact stable-cell comparison ({label})", r.get("exact_text") is True)
                add(f"parity {q} column order matches Python ({label})", r.get("schema_order_match") is True)
                add(f"parity {q} POAM row order matches Python ({label})", r.get("poam_order_match") is True)
            add(f"parity {q} rows match Python ({label})", r["only_python"] == 0 and r["only_power_query"] == 0,
                f"only in Python {r['only_python']}, only in Power Query {r['only_power_query']}; e.g. {json.dumps(r['sample_only_python'][:1] + r['sample_only_power_query'][:1])[:300]}")
    if strict_phase:
        for label in PHASES:
            check_parity(rep.get("parity_by_phase", {}).get(label), label)
    else:
        check_parity(rep.get("parity"), rep.get("excel_snapshot_after", "?"))
    for label, r in (rep.get("manual_state_by_phase") or {}).items():
        add(f"Manual State MatchStatus equals Python ({label})", r.get("match") is True, json.dumps(r)[:300])
    for k, v in rep["tests"].get("conditional_formatting", {}).items():
        add(f"conditional formatting on {k}", isinstance(v, dict) and v.get("count", 0) > 0, json.dumps(v)[:200])
        # a25d: the amber 'unexpected value' fallback rule must exist too; it silently failed A16-A25C.
        add(f"amber unexpected-value rule on {k}",
            isinstance(v, dict) and any("NOT(OR(" in str(f).upper() for f in v.get("formulas", [])), json.dumps(v)[:200])
    summary = rep.get("exec_summary_expected")
    if strict_phase or summary:
        add("build manifest carries the live Executive Summary's Python values", bool(summary),
            "metrics.executive_summary missing from *_GATE_RESULT.json (static summary build?)")
    if summary:
        for label in PHASES:
            got = (rep.get("exec_summary_by_phase") or {}).get(label)
            if not got:
                add(f"Executive Summary read after {label}", False, "not read")
                continue
            add(f"Executive Summary recalculated after {label}", "error" not in got and got.get("calculation_state") == XL_CALC_DONE
                and got.get("calculation_mode") == XL_CALC_AUTOMATIC, json.dumps({k: got.get(k) for k in ("calculation_mode", "calculation_state", "seconds", "error")}))
            bad = summary_mismatches(summary["values"], summary["cells"], got.get("values", {}))
            add(f"Executive Summary live values equal Python ({label})", not bad,
                f"{len(bad)} of {len(summary['values'])} differ; e.g. {json.dumps(bad[:3], default=str)[:400]}")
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
    ap.add_argument("--python-reference", default="", help="the build's *_PYTHON_REFERENCE.xlsx (found next to the workbook if omitted)")
    ap.add_argument("--table-budget", type=int, default=180, help="max seconds per table refresh")
    ap.add_argument("--total-budget", type=int, default=1800, help="max seconds for Refresh All")
    ap.add_argument("--inactivity", type=int, default=600, help="kill Excel after this many seconds with no progress")
    ap.add_argument("--macros-on", action="store_true", help="run with macros enabled (not prod-like)")
    ap.add_argument("--fast-combine", action="store_true", help="keep FastCombine as built (not prod-like)")
    a = ap.parse_args()
    import shutil
    src = Path(a.workbook).resolve()
    copy = src.with_name(src.stem + "_WORKFLOW_TEST" + src.suffix)
    expected, expected_src = find_expected(src, a.expected)
    order, retired = load_plan(expected_src)
    expected_gate = json.loads(Path(expected_src).read_text(encoding="utf-8"))
    exact_text = (lite_patch_version(expected_gate) or 0) >= 25
    # Protect against accidentally pairing an A25 filename with an older gate.
    workbook_version = re.search(r"_LITE_A(\d+)([A-Z]*)_", src.stem)
    if workbook_version and int(workbook_version.group(1)) >= 25 and expected_gate.get("version") != "V25.1 LITE A" + workbook_version.group(1) + workbook_version.group(2):
        raise ValueError("A25 or later workbook requires its matching build manifest and exact parity mode.")
    shutil.copy2(src, copy)
    if expected is not None:
        expected = {q: n for q, n in expected.items() if q in {item[0] for item in order}}
    summary_expected = load_summary_expectations(expected_src)
    cfg = {"summary": summary_expected, "order": order, "connection_only": retired, "copy": str(copy), "progress": str(copy) + ".progress.json", "result": str(copy) + ".workflow_raw.json",
           "pidfile": str(copy) + ".excel_pid", "table_budget": a.table_budget, "total_budget": a.total_budget,
           "macros_on": a.macros_on, "fast_combine": a.fast_combine}
    cfg_path = str(copy) + ".cfg.json"
    Path(cfg_path).write_text(json.dumps(cfg), encoding="utf-8")
    for f in (cfg["progress"], cfg["result"], cfg["pidfile"]):
        Path(f).unlink(missing_ok=True)
    proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--_child", cfg_path])
    last, last_stage, last_t, stalled = "", "", time.monotonic(), ""
    refresh_started = None
    stopped_reason = ""
    while proc.poll() is None:
        try:
            cur = Path(cfg["progress"]).read_text(encoding="utf-8")
            if cur != last:
                p = json.loads(cur)
                last, last_t = cur, time.monotonic()
                last_stage = p.get("stage", "")
                if last_stage.startswith("REFRESH_ALL"):
                    if refresh_started is None:
                        refresh_started = last_t - max(0, p.get("seconds", 0))
                else:
                    refresh_started = None
                print("FORGE workflow:", last_stage, p.get("test", ""), p.get("query", ""), flush=True)
        except Exception:
            pass
        stopped_reason = timeout_reason(time.monotonic(), last_t, refresh_started, a.inactivity, a.total_budget)
        if stopped_reason:
            stalled = last
            proc.kill()
            proc.wait(timeout=10)
            try:
                pid = int(Path(cfg["pidfile"]).read_text(encoding="utf-8").strip())
                subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
            except Exception:
                pass
            break
        time.sleep(1)
    rep = json.loads(Path(cfg["result"]).read_text(encoding="utf-8")) if Path(cfg["result"]).exists() else {"tests": {}, "errors": [], "environment": {}}
    rep["expected_source"] = expected_src
    rep["build_input_safety"] = (expected_gate.get("metrics") or {}).get("input_safety")
    rep["exec_summary_expected"] = summary_expected
    rep["expected_counts"] = expected
    ref = find_reference(src, a.python_reference)
    rep["python_reference"] = ref
    rep["parity_by_phase"] = {}
    rep["parity_mode"] = "exact_stable_cells" if exact_text else "legacy_normalized_cells"
    if ref:
        for label, snapshot in rep.get("excel_snapshots", {}).items():
            try:
                rep["parity_by_phase"][label] = compare_parity(snapshot, ref, exact=exact_text)
            except Exception as exc:
                rep["parity_by_phase"][label] = {"all": {"error": f"parity compare failed: {exc}"}}
    manual_expected = ((expected_gate.get("metrics") or {}).get("manual_state_match") or {}).get("statuses")
    if manual_expected is not None:
        rep["manual_state_by_phase"] = {label: compare_manual_state(snapshot.get("_manual_state"), manual_expected)
                                        for label, snapshot in rep.get("excel_snapshots", {}).items()}
    rep.pop("excel_snapshots", None)
    # Compatibility summary; phase-specific results remain authoritative.
    for label in reversed(PHASES):
        if label in rep["parity_by_phase"]:
            rep["parity"] = rep["parity_by_phase"][label]
            rep["excel_snapshot_after"] = label
            break
    if stalled:
        if last_stage in ("QUIT", "DONE"):
            rep.setdefault("notes", []).append("Excel hung while quitting after the tests finished; the tests themselves completed.")
        else:
            rep["errors"].append(f"{stopped_reason} at {stalled}")
    elif proc.returncode not in (0, None):
        rep["errors"].append(f"Excel child exited with code {proc.returncode}")
    checks = verdict(rep, expected, a.table_budget, a.total_budget, order, retired, strict_phase=True)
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
    lines += ["## Python vs Power Query parity", "", f"Reference: {rep.get('python_reference')}", f"Mode: {rep.get('parity_mode')}", "",
              "| Table | Python rows | Power Query rows | Only in Python | Only in Power Query |", "| --- | --- | --- | --- | --- |"]
    for label in PHASES:
        for q, r in rep["parity_by_phase"].get(label, {}).items():
            lines.append(f"| {label}: {q} | {r.get('python_rows')} | {r.get('power_query_rows')} | {r.get('only_python')} | {r.get('only_power_query')} |")
    lines.append("")
    safety = rep.get("build_input_safety") or {}
    if safety:
        lines += ["## Input safety (Python build, same files)", "",
                  f"- import errors: {len(safety.get('import_errors') or [])}; source rows zero: {safety.get('zero_source_rows')}",
                  f"- re-decoded: {json.dumps(safety.get('redecoded_files'))}",
                  f"- preamble skipped: {json.dumps(safety.get('preamble_skipped_files'))}; header not recognized: {json.dumps(safety.get('header_not_recognized_files'))}",
                  f"- rows repeated across files: {safety.get('overlapping_rows')}; stale files: {json.dumps(safety.get('stale_files'))}",
                  f"- cells repaired by the writer: controls {safety.get('cells_control_characters_replaced')}, capped {safety.get('cells_capped_at_excel_limit')}, '=' text {safety.get('cells_formula_text_written_as_text')}", ""]
    lines += ["## Executive Summary (live formulas vs Python)", ""]
    for label in PHASES:
        got = (rep.get("exec_summary_by_phase") or {}).get(label) or {}
        bad = summary_mismatches(summary_expected["values"], summary_expected["cells"], got.get("values", {})) if summary_expected else None
        lines.append(f"- {label}: " + ("no Python reference" if bad is None else f"{len(summary_expected['values']) - len(bad)} of {len(summary_expected['values'])} equal, "
                                         f"recalc {got.get('seconds')}s, mode {got.get('calculation_mode')}, state {got.get('calculation_state')}"))
        for b in (bad or [])[:10]:
            lines.append(f"  - {b['metric']} ({b['cell']}): Python {b['python']}, Excel {b['excel']}")
    lines.append("")
    lines += ["## Failed checks", ""] + [f"- {c['check']}: {c['detail']}" for c in failed] + [""]
    lines += [f"- note: {n}" for n in rep.get("notes", [])]
    Path(str(copy) + ".workflow_gate.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:4]))
    print("Report:", str(copy) + ".workflow_gate.md")
    sys.exit(0 if rep["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
