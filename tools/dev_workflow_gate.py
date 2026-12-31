"""FORGE Dev-box workflow gate: proves on real Excel what the Linux sandbox cannot.

Run on the Dev Windows machine (Python + pywin32 + desktop Excel), against a workbook the
generator just built natively:

    py tools\\dev_workflow_gate.py --workbook C:\\ACAS\\Reports\\RUN_x\\FORGE_V25_1_LITE_A27E_R01_PROD.xlsx

Test the *_PROD.xlsx: it is the macro-free file meant for prod. The .xlsm stays on Dev.

It works on a COPY of the workbook and never touches the original. By default the copy runs the
way prod does: macros disabled, and Power Query privacy levels enforced (FastCombine off). Pass
--macros-on or --fast-combine only to compare against the old Dev behavior.

a27e (D9): the gate certifies the native Power Query/Excel workflow, not equivalence with
Python. Mandatory evidence must still be present. Python comparisons are reported as advisory
differences, never as gate failures (except a predicted nonempty output that is actually empty).

  I   identity (before Excel starts): the build manifest (*_GATE_RESULT.json) carries provenance
      (schema forge-build-provenance/1); the version string parses strictly; the workbook under test,
      the Python reference and the pending companion have the SHA-256 the build recorded; the build's
      commit is this checkout's HEAD and neither tree is dirty; the generator here has the build's
      line-ending-normalised SHA-256; the input folder still has the build's manifest fingerprint;
      the build itself was natively healthy. Structural/identity failures stop the gate before
      Excel opens. Python-only build blockers remain advisory.
  T0  open the copy; record privacy settings, table source types, conditional formatting, rows
  T1  refresh the six loaded query tables in dependency order
  T2  clear every query table, save, close, reopen, refresh in order
  T3  clear every query table and plant a sentinel in each, then Refresh All. Freshness: every
      loaded connection has RefreshWithRefreshAll on and is bound to its query, and no sentinel
      survives (a table Refresh All skipped keeps it), so cached values cannot pass.
  P   after T1, T2 and T3 (after CalculateFull and CalculationState = xlDone): all six native outputs
      and Manual State are readable, with no typed Excel errors or Raw Source import-error rows.
      Compare every stable cell, column order, POAM row order, Raw Source and Manual State against
      Python for advisory reporting.
  S   after T1, T2 and T3 the whole Executive Summary is checked for actual Excel errors. Python
      value equivalence and business-rule arithmetic are advisory, not gate criteria.
  C   fixture coverage is advisory. Nonempty Python predictions producing zero native rows are
      a hard workflow failure; other count differences are advisory.

On PASS the gate promotes the build's pending Dev companion (deferred from the build). Writes
<copy>.workflow_gate.json and .md next to the copy. The watchdog kills only the Excel process this
script started, never one you opened yourself.
"""
import argparse
import collections
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
import threading
import uuid
import zipfile
from pathlib import Path

GATE_SCHEMA = "forge-dev-gate/3"
PROVENANCE_SCHEMA = "forge-build-provenance/1"
MIN_LITE_PATCH = 27
VERSION_RE = re.compile(r"V25\.1 LITE A(\d+)([A-Z]+)")
ROOT = Path(__file__).resolve().parents[1]
COVERAGE_REGISTRY = ROOT / "testdata" / "FIXTURE_COVERAGE.json"
SENTINEL = "FORGE_T3_NOT_REFRESHED_"  # Prefix only; each COM run generates its own random marker.
PYTHON_ONLY_BUILD_BLOCKERS = {"executive_summary_live_values_differ_from_python", "source_import_errors", "no_source_rows", "zero_source_rows"}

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
LOADED_QUERIES = [q for q, _, _ in A24_ORDER]
PHASES = ("T1_refresh_in_order", "T2_clear_save_reopen_refresh", "T3_refresh_all")
VOLATILE_COLUMNS = {"LastModified"}
DATE_COLUMNS = {"DueDate", "TargetCompletion", "ActualCompletionDate", "First Observed"}
OPERATOR_SHEETS = ["Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline"]
CF_COLUMNS = ["Severity", "CAT", "Status", "SLAStatus"]
# Python-vs-Power-Query cell parity against *_PYTHON_REFERENCE.xlsx: operator tables + Needs Classification.
PARITY_SHEETS = {"qry_VulnerabilityPOAM": "Vulnerability POAM", "qry_CompliancePOAM": "Compliance POAM",
                 "qry_ApplicationPOAM": "Application POAM", "qry_ComplianceBaseline": "Compliance Baseline",
                 "qry_NeedsClassification": "Needs Classification"}
# Raw Source: the static reference holds a placeholder, so it is compared with the Python lane's import.
RAW_QUERY = ("qry_RawSource", "Raw Source", "tblRawSource")
RAW_DIAGNOSTIC_COLUMNS = {"ImportError"}  # message text differs by design (M: "Csv.Document failed")
# Multi-value cells: compare sorted members, retaining multiplicity (legacy mode only).
LIST_COLUMNS = {"Host (IP)", "EvidenceVariantKeyList"}
SUMMARY_SHEET = "Executive Summary"
XL_CALC_AUTOMATIC, XL_CALC_DONE = -4105, 0
XL_CALC_PENDING = 2  # a27h
CALC_PENDING_GRACE = 120  # a27h: seconds of quiet (nothing refreshing) before accepting xlPending
XL_ERROR_CODES = {-2146826281: "#DIV/0!", -2146826246: "#N/A", -2146826259: "#NAME?", -2146826288: "#NULL!",
                  -2146826252: "#NUM!", -2146826265: "#REF!", -2146826273: "#VALUE!"}
XL_ERROR_TEXT = set(XL_ERROR_CODES.values()) | {"#SPILL!", "#CALC!", "#GETTING_DATA"}
SCHEMA_SECTIONS = ("identity", "environment", "loaded_outputs", "phases", "t3_freshness", "native_health", "parity", "raw_source_parity",
                   "input_safety", "manual_state", "conditional_formatting", "executive_summary")
INPUT_SAFETY_KEYS = ("import_errors", "zero_source_rows", "input_files")
SEVERITIES = ("critical", "high", "medium", "low", "info", "unknown")
CATS = ("cat_i", "cat_ii", "cat_iii", "unknown")
SLAS = ("overdue", "due_soon", "near_due", "on_track", "no_due_date", "closed")
SUMMARY_TABLES = {"tblRawSource": "qry_RawSource", "tblNeedsClassification": "qry_NeedsClassification",
                  "tblVulnerabilityPOAM": "qry_VulnerabilityPOAM", "tblCompliancePOAM": "qry_CompliancePOAM",
                  "tblApplicationPOAM": "qry_ApplicationPOAM", "tblComplianceBaseline": "qry_ComplianceBaseline"}
RATIO_METRICS = {"compliance.completion_by_plugin", "compliance.completion_by_control"}
TEXT_METRICS = {"tracker.overall"} | {f"tracker.{t}.status" for t in SUMMARY_TABLES}
REQUIRED_SUMMARY_METRICS = (
    ["workload.source_rows", "workload.source_files", "workload.vulnerability_poam_open_rows",
     "workload.compliance_poam_open_rows", "workload.application_poam_rows", "routing.needs_classification",
     "routing.unclassified_flagged", "routing.route_exceptions", "routing.import_issues", "sla.overdue.all_poams",
     "sla.due_soon.all_poams", "compliance.baseline_rows", "compliance.open_plugins", "compliance.baseline_plugins",
     "compliance.open_controls", "compliance.baseline_controls", "vulnerability.open_plugins", "application.open_plugins",
     "compliance.completion_by_plugin", "compliance.completion_by_control", "closure.pending_verification",
     "closure.not_confirmed", "closure.rejected", "manual.no_longer_detected", "manual.conflict_not_applied",
     "manual.id_changed", "input.noheader_files", "input.warning_files", "vulnerability.open_rows.listed_severities",
     "compliance.open_rows.listed_cats", "tracker.overall"]
    + [f"vulnerability.open_rows.{s}" for s in SEVERITIES] + [f"application.open_rows.{s}" for s in SEVERITIES]
    + [f"compliance.open_rows.{c}" for c in CATS]
    + [f"sla.{t}.{s}" for t in ("vulnerability", "compliance", "application", "total") for s in SLAS]
    + [f"tracker.{t}.{k}" for t in SUMMARY_TABLES for k in ("rows", "status")])


# ---------------------------------------------------------------- values
def is_typed_excel_error(v):
    """COM VT_ERROR is a signed HRESULT integer, unlike normal Excel numeric cells (COM doubles).
    Snapshots retain the type marker; a literal string like "#N/A" in scan evidence is not an error.
    Include newer Excel CVErr codes as well as the seven traditional errors."""
    if isinstance(v, dict):
        return set(v) == {"excel_error_code"} and is_typed_excel_error(v["excel_error_code"])
    return (isinstance(v, int) and not isinstance(v, bool)
            and (v in XL_ERROR_CODES or 2000 <= v + 2146828288 <= 2099))


def is_excel_error(v):
    # Summary/expectation diagnostics also recognise textual error labels from a reference.
    return is_typed_excel_error(v) or (isinstance(v, str) and v.strip().upper() in XL_ERROR_TEXT)


def excel_value(v):
    if is_typed_excel_error(v):
        code = v["excel_error_code"] if isinstance(v, dict) else v
        return XL_ERROR_CODES.get(code, f"#EXCEL_ERROR({code})")
    return v


def com_cell_value(v):
    if is_typed_excel_error(v):
        return v if isinstance(v, dict) else {"excel_error_code": v}
    return v if isinstance(v, (float, int, str, type(None), bool)) else str(v)


def hard_failures(checks):
    return [c for c in checks if not c.get("pass") and c.get("severity", "hard") != "advisory"]


def advisory_failures(checks):
    return [c for c in checks if not c.get("pass") and c.get("severity") == "advisory"]


def native_snapshot_health(snap, query):
    """Independent native evidence, before any Python comparison."""
    if not isinstance(snap, dict):
        return {"error": f"Excel snapshot missing: {snap}"}
    header, rows = snap.get("header"), snap.get("rows")
    if (not isinstance(header, list) or not header or "" in header or len(set(header)) != len(header)
            or not isinstance(rows, list) or any(not isinstance(r, (list, tuple)) or len(r) != len(header) for r in rows)):
        return {"error": "Missing, blank or duplicate Excel headers, or inconsistent row width"}
    required = "ImportStatus" if query == RAW_QUERY[0] else "MatchStatus" if query == "_manual_state" else None
    if required and required not in header:
        return {"error": f"Excel snapshot has no {required} column"}
    index = header.index("ImportStatus") if query == RAW_QUERY[0] else None
    result = {"rows": sum(1 for r in rows if any(v not in (None, "") for v in r)),
              "error_cells": sum(is_typed_excel_error(v) for r in rows for v in r),
              "import_errors": sum(str(r[index]).strip().upper() == "ERROR" for r in rows) if index is not None else 0}
    if index is not None:
        # B05: NOROWS and ERROR are diagnostic placeholders, not imported source records.
        # NOHEADER/NOIDCOLUMN/encoding warning tokens on actual imported records are allowed.
        statuses = [str(r[index]).strip().upper().split("_") for r in rows]
        result["source_data_rows"] = sum(s[0] == "IMPORTED" and "NOROWS" not in s for s in statuses)
    return result


def summary_value_matches(expected, actual):
    """Python value vs Excel value: numbers within 1e-6, text exact; an Excel error never matches,
    not even when Python 'expected' the same error (a27c: correctness, not just parity)."""
    actual = excel_value(actual)
    if is_excel_error(actual) or is_excel_error(expected):
        return False
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        return isinstance(actual, (int, float)) and not isinstance(actual, bool) and abs(float(actual) - float(expected)) <= 1e-6
    return ("" if actual is None else str(actual).strip()) == ("" if expected is None else str(expected).strip())


def summary_mismatches(expected, cells, actual):
    """expected {metric: python value}, cells {metric: address}, actual {metric: Excel value}."""
    out = []
    for key, value in expected.items():
        got = excel_value(actual.get(key, "MISSING"))
        if not summary_value_matches(value, got):
            out.append({"metric": key, "cell": cells.get(key), "python": value, "excel": got})
    return out


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def summary_rule_violations(values, counts=None):
    """Business rules for the Executive Summary (independent of Python's numbers).

    values {metric: value}; counts {query: rows the gate itself counted in this phase} (optional)."""
    out = []
    v = {k: excel_value(x) for k, x in (values or {}).items()}
    for k, x in sorted(v.items()):
        if is_excel_error(x):
            out.append(f"{k} is an Excel error {x}")
        elif k in TEXT_METRICS:
            want = "PASS" if k == "tracker.overall" else "LOADED"
            if str(x) != want:
                out.append(f"{k} is {x!r}, expected {want}")
        elif _num(x) is None:
            out.append(f"{k} is not a number: {x!r}")
        elif k in RATIO_METRICS:
            if not 0.0 <= _num(x) <= 1.0:
                out.append(f"{k} = {x} is outside 0..1")
        elif _num(x) < 0 or abs(_num(x) - round(_num(x))) > 1e-9:
            out.append(f"{k} = {x} is not a non-negative whole count")

    def n(k):
        return _num(v.get(k))

    def same(a, parts, label):
        if n(a) is not None and all(n(p) is not None for p in parts) and abs(n(a) - sum(n(p) for p in parts)) > 1e-9:
            out.append(f"{label}: {a} = {n(a)} but its parts sum to {sum(n(p) for p in parts)}")

    def within(a, b):
        if n(a) is not None and n(b) is not None and n(a) > n(b) + 1e-9:
            out.append(f"{a} = {n(a)} exceeds {b} = {n(b)}")

    same("vulnerability.open_rows.listed_severities", [f"vulnerability.open_rows.{s}" for s in SEVERITIES], "severity total")
    same("compliance.open_rows.listed_cats", [f"compliance.open_rows.{c}" for c in CATS], "CAT total")
    for s in SLAS:
        same(f"sla.total.{s}", [f"sla.{t}.{s}" for t in ("vulnerability", "compliance", "application")], f"SLA {s} total")
    same("sla.overdue.all_poams", ["sla.total.overdue"], "overdue card")
    same("sla.due_soon.all_poams", ["sla.total.due_soon"], "due-soon card")
    same("routing.route_exceptions", ["routing.needs_classification", "routing.unclassified_flagged"], "route exceptions")
    same("tracker.tblRawSource.rows", ["workload.source_rows"], "Raw Source tracker")
    same("tracker.tblNeedsClassification.rows", ["routing.needs_classification"], "Needs Classification tracker")
    same("tracker.tblComplianceBaseline.rows", ["compliance.baseline_rows"], "Baseline tracker")
    same("tracker.tblApplicationPOAM.rows", ["workload.application_poam_rows"], "Application tracker")
    within("vulnerability.open_rows.listed_severities", "workload.vulnerability_poam_open_rows")
    within("compliance.open_rows.listed_cats", "workload.compliance_poam_open_rows")
    within("workload.vulnerability_poam_open_rows", "tracker.tblVulnerabilityPOAM.rows")
    within("workload.compliance_poam_open_rows", "tracker.tblCompliancePOAM.rows")
    within("vulnerability.open_plugins", "workload.vulnerability_poam_open_rows")
    within("compliance.open_plugins", "workload.compliance_poam_open_rows")
    within("compliance.open_controls", "workload.compliance_poam_open_rows")
    within("application.open_plugins", "workload.application_poam_rows")
    within("compliance.baseline_plugins", "compliance.baseline_rows")
    within("compliance.baseline_controls", "compliance.baseline_rows")
    within("input.noheader_files", "input.warning_files")
    within("input.warning_files", "workload.source_files")
    within("routing.import_issues", "workload.source_files")
    if all(n(k) is not None for k in [f"application.open_rows.{s}" for s in SEVERITIES] + ["workload.application_poam_rows"]):
        if sum(n(f"application.open_rows.{s}") for s in SEVERITIES) > n("workload.application_poam_rows") + 1e-9:
            out.append("application severity rows exceed Application POAM rows")
    for ratio, op, bl in (("compliance.completion_by_plugin", "compliance.open_plugins", "compliance.baseline_plugins"),
                          ("compliance.completion_by_control", "compliance.open_controls", "compliance.baseline_controls")):
        if all(n(k) is not None for k in (ratio, op, bl)):
            want = 0.0 if n(op) + n(bl) == 0 else round(n(bl) / (n(op) + n(bl)) + 1e-12, 4)
            if abs(n(ratio) - want) > 1e-4:
                out.append(f"{ratio} = {n(ratio)}, expected {want} from {op} and {bl}")
    for tbl, q in SUMMARY_TABLES.items():
        got = n(f"tracker.{tbl}.rows")
        if counts is not None and got is not None and isinstance(counts.get(q), int) and abs(got - counts[q]) > 1e-9:
            out.append(f"tracker.{tbl}.rows = {got} but the gate counted {counts[q]} rows in {q}")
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
    if col in DATE_COLUMNS and len(t) >= 10 and t[4] == "-" and t[7] == "-" and t[:4].isdigit():
        t = t[:10]
    if col in LIST_COLUMNS and t:
        return "; ".join(sorted(x.strip() for x in re.split(r"[;\n]", t) if x.strip()))
    return t


def exact_value(col, v):
    """A25: preserve textual content and list order; normalize only Excel value types.

    Empty cell vs empty string, integral COM doubles, and native/date-string dates
    are representation differences. Never trim, split, sort or truncate evidence."""
    if v is None:
        return ""
    if is_typed_excel_error(v):
        return excel_value(v)
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    t = str(v)
    if col in DATE_COLUMNS:
        date = re.fullmatch(r"(\d{4}-\d{2}-\d{2})(?:[ T]00:00:00(?:\.0+)?(?:Z|[+-]00:00)?)?", t)
        if date:
            return date.group(1)
    return t


def parity_rows(header, rows, cols, exact=False):
    idx = [header.index(c) for c in cols]
    normalize = exact_value if exact else norm_value
    return [tuple(normalize(c, r[i]) for c, i in zip(cols, idx))
            for r in rows if any(v not in (None, "") for v in r)]


def sample_cell_differences(cols, only_py, only_pq, key_candidates):
    keys = next((candidate for candidate in key_candidates if all(k in cols for k in candidate)), None)
    if not keys:
        return []
    indices = [cols.index(k) for k in keys]
    def index(rows):
        out = collections.defaultdict(list)
        for row in rows:
            key = tuple(row[i] for i in indices)
            if any(key):
                out[key].append(row)
        return out
    a, b = index(only_py), index(only_pq)
    diffs = []
    for key in a:
        if len(a[key]) != 1 or len(b.get(key, [])) != 1:
            continue
        for col, x, y in zip(cols, a[key][0], b[key][0]):
            if x != y:
                diffs.append({"key": dict(zip(keys, key)), "column": col, "python": x, "power_query": y})
                if len(diffs) == 5:
                    return diffs
    return diffs


def compare_parity(excel_snap, reference_path, exact=False, sheets=None):
    """Compare all stable reference columns. Exact mode also requires column order and POAM row order."""
    import openpyxl
    out = {}
    wb = openpyxl.load_workbook(reference_path, read_only=True, data_only=True)
    try:
        for q, sheet in (sheets or PARITY_SHEETS).items():
            snap = (excel_snap or {}).get(q)
            if not isinstance(snap, dict) or sheet not in wb.sheetnames:
                out[q] = {"error": "missing in Excel snapshot or Python reference"}
                continue
            ref = list(wb[sheet].iter_rows(values_only=True))
            ref_hdr = [str(h or "") for h in (ref[0] if ref else [])]
            while ref_hdr and ref_hdr[-1] == "":
                ref_hdr.pop()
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
            ref_rows = [list(r[:len(ref_hdr)]) for r in ref[1:]]
            python_rows = parity_rows(ref_hdr, ref_rows, cols, exact)
            excel_rows = parity_rows(excel_hdr, snap["rows"], cols, exact)
            a = collections.Counter(python_rows)
            b = collections.Counter(excel_rows)
            only_py, only_pq = list((a - b).elements()), list((b - a).elements())
            errors = sum(is_typed_excel_error(v) for r in snap["rows"] for v in r)
            out[q] = {"columns": cols, "missing_in_excel": missing_in_excel, "extra_in_excel": extra_in_excel,
                      "python_rows": sum(a.values()), "power_query_rows": sum(b.values()),
                      "only_python": len(only_py), "only_power_query": len(only_pq), "excel_error_cells": errors,
                      "sample_cell_differences": sample_cell_differences(cols, only_py, only_pq, [("POAMRowKey",), ("FindingKey",)]),
                      "sample_only_python": [dict(zip(cols, r)) for r in only_py[:3]],
                      "sample_only_power_query": [dict(zip(cols, r)) for r in only_pq[:3]],
                      "exact_text": exact, "schema_order_match": ref_hdr == excel_hdr,
                      # Baseline and Needs Classification have no POAM ID: compare their row multiset.
                      "poam_order_match": (python_rows == excel_rows) if "POAM ID" in ref_hdr else True}
    finally:
        wb.close()
    return out


# ---------------------------------------------------------------- Raw Source reference (Python lane's import)
def load_generator(root=ROOT):
    spec = importlib.util.spec_from_file_location("forge_lite_for_gate", Path(root) / "src" / "forge_lite.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _norm_path(p):
    t = ("" if p is None else str(p)).replace("\\", "/").rstrip("/")
    return t.casefold()


def python_raw_reference(input_dir, generator=None):
    """Raw Source rows as qry_RawSource emits them, from the Python lane's own reader."""
    g = generator or load_generator()
    raw, manifest = g.load_source_rows(Path(input_dir))
    status = {(_norm_path(m.get("SourcePath")), m.get("SourceFile")): m.get("RowImportStatus") or m.get("ImportStatus")
              for m in manifest}
    rows, cols = [], []
    for r in raw:
        row = {k: v for k, v in r.items() if k is not None}
        row.setdefault("ImportStatus", status.get((_norm_path(row.get("SourcePath")), row.get("SourceFile")), "Imported"))
        rows.append(row)
        for k in row:
            if k not in cols:
                cols.append(k)
    return {"columns": cols, "rows": rows}


def compare_raw_source(snap, reference):
    """Every Raw Source row and column, exact text, as a row multiset (file order is not a rule).
    SourcePath is compared without trailing separators and case (path representation only);
    ImportError message text differs by design and is not compared (ImportStatus is)."""
    if not isinstance(snap, dict) or not isinstance(reference, dict):
        return {"error": "Raw Source snapshot or Python reference missing"}
    hdr = [str(h or "") for h in snap.get("header", [])]
    if not hdr or len(set(hdr)) != len(hdr):
        return {"error": "Raw Source header empty or duplicated in Excel"}
    py_cols = list(reference["columns"])
    missing = [c for c in py_cols if c not in hdr]
    extra = [c for c in hdr if c not in py_cols and c not in RAW_DIAGNOSTIC_COLUMNS]
    cols = [c for c in py_cols if c in hdr and c not in RAW_DIAGNOSTIC_COLUMNS]

    def norm(col, v):
        return _norm_path(v) if col == "SourcePath" else exact_value(col, v)
    idx = [hdr.index(c) for c in cols]
    excel_rows = [tuple(norm(c, r[i]) for c, i in zip(cols, idx)) for r in snap.get("rows", [])
                  if any(x not in (None, "") for x in r)]
    python_rows = [tuple(norm(c, r.get(c)) for c in cols) for r in reference["rows"]]
    a, b = collections.Counter(python_rows), collections.Counter(excel_rows)
    only_py, only_pq = list((a - b).elements()), list((b - a).elements())
    return {"columns": len(cols), "missing_in_excel": missing, "extra_in_excel": extra,
            "python_rows": len(python_rows), "power_query_rows": len(excel_rows),
            "only_python": len(only_py), "only_power_query": len(only_pq),
            "excel_error_cells": sum(is_typed_excel_error(v) for r in snap.get("rows", []) for v in r),
            "sample_cell_differences": sample_cell_differences(cols, only_py, only_pq, [("SourceFile", "SourcePath", "SourceRow")]),
            "sample_only_python": [dict(zip(cols, r)) for r in only_py[:2]],
            "sample_only_power_query": [dict(zip(cols, r)) for r in only_pq[:2]]}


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
    """MatchStatus values (non-blank, in row order) must equal the Python build's expectation, and
    no cell may hold an Excel error (COM gives an int error code, LibreOffice/openpyxl the text)."""
    if not isinstance(snap, dict):
        return {"error": f"Manual State snapshot missing: {snap}", "match": False}
    if not isinstance(expected_statuses, list):
        return {"error": "build manifest has no Manual State expectation", "match": False}
    hdr = snap.get("header", [])
    if "MatchStatus" not in hdr:
        return {"error": "tblManualState has no MatchStatus column", "match": False}
    i = hdr.index("MatchStatus")
    cells = [excel_value(r[i]) for r in snap.get("rows", []) if len(r) > i]
    actual = [str(c) for c in cells if c not in (None, "")]
    bad = [str(c) for c in cells if is_excel_error(c)] + [str(s) for s in expected_statuses if is_excel_error(s)]
    return {"match": actual == list(expected_statuses) and not bad, "excel": actual[:20], "python": list(expected_statuses)[:20],
            "excel_count": len(actual), "python_count": len(expected_statuses), "errors": bad[:5]}


def find_reference(src: Path, explicit: str, provenance=None):
    if explicit:
        p = Path(explicit).resolve()
        return str(p) if p.exists() else None
    recorded = (provenance or {}).get("python_reference")
    if recorded and Path(recorded).exists():
        return str(Path(recorded).resolve())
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


def parse_version(version):
    """(patch number, letters) for 'V25.1 LITE A27C'; None for anything else (never a silent legacy mode)."""
    match = VERSION_RE.fullmatch(str(version or ""))
    return (int(match.group(1)), match.group(2)) if match else None


def lite_patch_version(gate):
    parsed = parse_version(gate.get("version", ""))
    return parsed[0] if parsed else None


def version_file_token(version):
    return str(version).replace(".", "_").replace(" ", "_")


def load_plan(expected_src):
    """Fail closed: use the build manifest, never infer a plan from missing Excel tables."""
    if not expected_src:
        raise ValueError("Matching build gate not found; pass --expected.")
    gate = json.loads(Path(expected_src).read_text(encoding="utf-8"))
    metrics = gate.get("metrics", {})
    declared = metrics.get("loaded_query_outputs")
    retired = metrics.get("connection_only_queries")
    if (declared != {q: [s, t] for q, s, t in A24_ORDER}
            or retired != {q: [s, t] for q, s, t in CONNECTION_ONLY}):
        raise ValueError("Build output manifest does not match the A24 six-load contract.")
    return A24_ORDER, CONNECTION_ONLY


def file_sha256(path):
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def lf_sha256(path):
    try:
        data = Path(path).read_bytes()
    except Exception:
        return ""
    return hashlib.sha256(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")).hexdigest()


def input_manifest_fingerprint(input_dir):
    """Same definition as the generator's a27c_input_manifest_fingerprint (a test keeps them equal)."""
    input_dir = Path(input_dir).absolute()
    files = sorted((p for p in input_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".csv", ".txt"} and not p.name.startswith("~$")),
                   key=lambda p: p.relative_to(input_dir).as_posix())
    lines = "".join(f"{p.relative_to(input_dir).as_posix()}\t{p.stat().st_size}\t{file_sha256(p)}\n" for p in files)
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def git_state(repo=ROOT):
    def git(*a):
        r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        return r.returncode, r.stdout.strip()
    try:
        code, head = git("rev-parse", "HEAD")
        if code != 0:
            return {"head": "", "dirty": True, "error": "not a git checkout"}
        code, dirty = git("status", "--porcelain", "--untracked-files=no", "--", "src", "tools")
        return {"head": head, "dirty": bool(dirty) or code != 0}
    except Exception as exc:
        return {"head": "", "dirty": True, "error": str(exc)[:200]}


def coverage_for(fingerprint, registry=COVERAGE_REGISTRY):
    """Positive-coverage declaration for a known fixture, or None (unknown data: parity only)."""
    try:
        reg = json.loads(Path(registry).read_text(encoding="utf-8"))
    except Exception:
        return None
    for fx in reg.get("fixtures", []):
        if fingerprint and fx.get("input_manifest_fingerprint") == fingerprint:
            return fx
    return None


def inspect_macro_free_prod(workbook):
    """Check the packaged file itself, not just the build manifest/Excel's automation setting."""
    try:
        with zipfile.ZipFile(workbook) as z:
            names = [n.lower() for n in z.namelist()]
            ct = z.read("[Content_Types].xml").lower()
            unsafe = (any("vbaproject" in n or n.startswith("xl/macrosheets/") for n in names)
                      or b"macroenabled" in ct or b"vbaproject" in ct or b"macrosheet" in ct)
            return Path(workbook).suffix.lower() == ".xlsx" and not unsafe, "VBA/XLM package components found" if unsafe else ""
    except Exception as exc:
        return False, str(exc)[:200]


def check_identity(workbook, manifest, manifest_path, reference, repo_state=None, generator_path=None, explicit_reference=""):
    """Before Excel: is this the build, workbook, reference and input folder the candidate claims?
    Returns (checks, facts). Every check here is mandatory."""
    checks, facts = [], {}

    def add(name, ok, detail="", severity="hard"):
        checks.append({"check": name, "pass": bool(ok), "detail": str(detail)[:300], "section": "identity", "severity": severity})

    prov = manifest.get("provenance") if isinstance(manifest, dict) else None
    add("build manifest found", isinstance(manifest, dict), manifest_path or "no *_GATE_RESULT.json; pass --expected")
    if not isinstance(prov, dict) or prov.get("schema") != PROVENANCE_SCHEMA:
        add(f"build manifest carries provenance ({PROVENANCE_SCHEMA})", False, "missing: rebuild with this candidate")
        return checks, facts
    add(f"build manifest carries provenance ({PROVENANCE_SCHEMA})", True)
    facts.update({k: prov.get(k) for k in ("candidate_commit", "generator_sha256", "generator_sha256_lf", "run_id", "build_id",
                                           "input_manifest_fingerprint", "python_reference_sha256", "prod_workbook_sha256",
                                           "version", "input_dir")})
    version = manifest.get("version")
    parsed = parse_version(version)
    add("version string parses strictly (V25.1 LITE A<nn><X>)", parsed is not None and parsed[0] >= MIN_LITE_PATCH and version == prov.get("version"),
        f"{version!r} (provenance {prov.get('version')!r})")
    wb = Path(workbook)
    add("workbook file name carries the build's version and run ID",
        f"_{version_file_token(version)}_" in wb.name and f"_{prov.get('run_id')}_" in wb.name, wb.name)
    blockers = manifest.get("release_blockers")
    blocker_list_valid = isinstance(blockers, list) and all(isinstance(b, str) for b in blockers)
    hard_blockers = [b for b in blockers if b not in PYTHON_ONLY_BUILD_BLOCKERS] if blocker_list_valid else ["missing or malformed blocker list"]
    status = manifest.get("release_status")
    status_valid = (status == "RELEASABLE_PENDING_DEV_BOX_GATES" and not blockers) or (status == "NOT_RELEASABLE" and bool(blockers))
    add("build was releasable pending Dev-box gates (no hard build blockers)",
        status_valid and not hard_blockers and manifest.get("artifact_mode") == "NATIVE_PQ_XLSM",
        f"{status} {hard_blockers} {manifest.get('artifact_mode')}")
    advisory_blockers = [b for b in blockers if b in PYTHON_ONLY_BUILD_BLOCKERS] if blocker_list_valid else []
    build_advisories = manifest.get("release_advisories") or []
    facts["build_release_advisories"] = build_advisories
    add("Python-only build blockers (D9 advisory)", not advisory_blockers, json.dumps(advisory_blockers), "advisory")
    add("build release advisories (D9 advisory)", not build_advisories, json.dumps(build_advisories), "advisory")
    macro_free, macro_detail = inspect_macro_free_prod(wb)
    add("workbook is a macro-free XLSX package (no VBA or XLM)", macro_free, macro_detail)
    sha = file_sha256(wb)
    facts["workbook_sha256"] = sha
    add("workbook under test is the build's _PROD.xlsx (SHA-256)", bool(sha) and sha == prov.get("prod_workbook_sha256"),
        f"{sha[:16]} vs recorded {str(prov.get('prod_workbook_sha256'))[:16]}")
    ref_sha = file_sha256(reference) if reference else ""
    facts["python_reference"], facts["python_reference_sha256_actual"] = reference, ref_sha
    add("Python reference is the build's own (SHA-256), not stale or unrelated",
        bool(ref_sha) and ref_sha == prov.get("python_reference_sha256") and ref_sha == prov.get("static_xlsx_sha256"),
        f"{reference}: {ref_sha[:16]} vs recorded {str(prov.get('python_reference_sha256'))[:16]}")
    if explicit_reference:
        add("explicit --python-reference matches the recorded reference", ref_sha == prov.get("python_reference_sha256"), explicit_reference)
    state = repo_state if repo_state is not None else git_state()
    facts["gate_checkout"] = state
    add("build commit recorded and equal to this checkout's HEAD", bool(prov.get("candidate_commit")) and prov.get("candidate_commit") == state.get("head"),
        f"build {prov.get('candidate_commit')} vs checkout {state.get('head')}")
    add("build and gate trees were clean (no local edits to src/ or tools/)",
        prov.get("candidate_tree_dirty") is False and state.get("dirty") is False,
        f"build dirty {prov.get('candidate_tree_dirty')}, checkout dirty {state.get('dirty')}")
    gen = Path(generator_path or (ROOT / "src" / "forge_lite.py"))
    gen_lf = lf_sha256(gen)
    facts["generator_sha256_lf_here"] = gen_lf
    add("generator here equals the build's (SHA-256, line endings normalised)", bool(gen_lf) and gen_lf == prov.get("generator_sha256_lf"),
        f"{gen_lf[:16]} vs {str(prov.get('generator_sha256_lf'))[:16]} (raw build hash {str(prov.get('generator_sha256'))[:16]})")
    in_dir = prov.get("input_dir")
    fp = input_manifest_fingerprint(in_dir) if in_dir and Path(in_dir).is_dir() else ""
    facts["input_manifest_fingerprint_now"] = fp
    add("input folder unchanged since the build (manifest fingerprint)", bool(fp) and fp == prov.get("input_manifest_fingerprint"),
        f"{in_dir}: {fp[:16]} vs {str(prov.get('input_manifest_fingerprint'))[:16]}")
    pend = prov.get("companion_pending")
    if pend:
        add("pending Dev companion is the build's (SHA-256)", file_sha256(pend) == prov.get("companion_pending_sha256"), pend)
    return checks, facts


def promote_companion(manifest):
    """On PASS: replace the Dev companion with the build's pending one (deferred from the build)."""
    prov = manifest.get("provenance") or {}
    pend, final = prov.get("companion_pending"), prov.get("companion_final")
    if (manifest.get("metrics") or {}).get("state_commit") != "PENDING_WORKFLOW_GATE" or not pend:
        return {"status": "NOTHING_PENDING"}
    pend, final = Path(pend), Path(final)
    if file_sha256(pend) != prov.get("companion_pending_sha256"):
        return {"status": "FAILED", "error": "pending companion missing or changed since the build"}
    previous = final.with_name(final.stem + ".previous.xlsx")
    try:
        if final.exists():
            os.replace(final, previous)
        os.replace(pend, final)
        return {"status": "PROMOTED", "companion": str(final), "previous": str(previous) if previous.exists() else ""}
    except Exception as exc:
        return {"status": "FAILED", "error": str(exc)[:300]}


def atomic_json(path, obj):
    path = Path(path)
    temp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    payload = json.dumps(obj, default=str)
    try:
        for attempt in range(10):
            try:
                temp.write_text(payload, encoding="utf-8")
                temp.replace(path)
                return
            except OSError as exc:
                # Windows/AV can briefly lock either the temporary file or the destination.
                if not (isinstance(exc, PermissionError) or getattr(exc, "winerror", None) in (5, 32, 33)) or attempt == 9:
                    raise
                time.sleep(0.05)
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass


def timeout_reason(now, last_activity, refresh_started, inactivity, total_budget):
    if refresh_started is not None and now - refresh_started > total_budget:
        return f"REFRESH ALL hard budget exceeded ({total_budget}s)"
    if now - last_activity > inactivity:
        return f"STALLED (no progress for {inactivity}s)"
    return ""


def refresh_heartbeat(path, stop, started, interval=15, clock=time.monotonic, writer=atomic_json):
    """Pure Python, separate from the STA's progress/report streams. A failed write is not fatal.

    The heartbeat proves the child process is alive, NOT that Excel made progress. The parent
    enforces an independent hard elapsed budget even while heartbeats arrive.
    """
    while not stop.is_set():
        try:
            writer(path, {"stage": "REFRESH_ALL_HEARTBEAT", "refresh_active": True,
                          "seconds": max(0.0, clock() - started), "t": time.time()})
        except Exception as exc:
            try:
                print(f"FORGE T3 heartbeat write failed (will retry): {type(exc).__name__}: {exc}", flush=True)
            except Exception:
                pass
        if stop.wait(interval):
            break


def watchdog_refresh_message(now, started, finished, msg):
    """Latch the hard timer across all T3 stages; only explicit completion stops it.

    This is independent of the inactivity clock, and a stale heartbeat cannot restart it.
    """
    if finished:
        return started, finished
    if msg.get("refresh_active") is True:
        candidate = now - max(0, float(msg.get("seconds") or 0))
        started = candidate if started is None else min(started, candidate)
    elif msg.get("refresh_active") is False and msg.get("stage") in (
            "REFRESH_ALL_COMPLETED", "REFRESH_ALL_FAILED", "REFRESH_ALL_HEARTBEAT_STOPPED"):
        started, finished = None, True
    return started, finished


def configure_background_queries(wb, order, table, checkpoint, enable=True, results=None):
    """Read back each *loaded* QueryTable and associated OLEDBConnection. Only the explicit
    diagnostic mode changes BackgroundQuery; unsupported setters/getters remain diagnostic.
    """
    out = results if results is not None else {}
    for q, sheet, tbl in order:
        st = out[q] = {"query_table": {"errors": []}, "oledb": {"errors": []}}
        qt = None
        checkpoint("T3_BACKGROUND_QUERYTABLE", query=q)
        try:
            qt = table(wb, sheet, tbl).QueryTable
        except Exception as exc:
            st["query_table"]["errors"].append(str(exc)[:300])
        for key in ("query_table", "oledb"):
            spec = st[key]
            obj = qt
            if key == "oledb":
                checkpoint("T3_BACKGROUND_OLEDB", query=q)
                try:
                    obj = qt.WorkbookConnection.OLEDBConnection
                except Exception as exc:
                    spec["errors"].append(str(exc)[:300])
                    obj = None
            if obj is None:
                checkpoint("T3_BACKGROUND_READBACK", query=q, target=key)
                continue
            checkpoint("T3_BACKGROUND_READ_BEFORE", query=q, target=key)
            try:
                spec["before"] = bool(obj.BackgroundQuery)
            except Exception as exc:
                spec["errors"].append("read before: " + str(exc)[:200])
            if enable:
                checkpoint("T3_BACKGROUND_SET", query=q, target=key)
                try:
                    obj.BackgroundQuery = True
                except Exception as exc:
                    spec["errors"].append("set: " + str(exc)[:200])
            checkpoint("T3_BACKGROUND_READ_AFTER", query=q, target=key)
            try:
                spec["after"] = bool(obj.BackgroundQuery)
            except Exception as exc:
                spec["errors"].append("read after: " + str(exc)[:200])
            checkpoint("T3_BACKGROUND_READBACK", query=q, target=key)
    return out


def run_refresh_all(wb, excel, order, table, t3, checkpoint, total_budget, heartbeat_path=None,
                    inspect=None, clock=time.monotonic, sleep=time.sleep, background=False):
    """Run one actual RefreshAll on the main COM STA. The separate pure-Python heartbeat and
    hard timer cover the call, probes, optional async drain, and final inspection/report save.
    Default: preserve the production synchronous settings. Background mode is diagnostic-only.
    """
    started = clock()
    deadline = started + total_budget
    t3.update({"refresh_mode": "diagnostic_background" if background else "as_built_sync",
               "refresh_started_monotonic": started, "refresh_active": True,
               "refreshall_returned": False, "async_drain_required": bool(background),
               "async_drain_completed": False, "drain_calls": 0, "completion_verified": False,
               "complete": False, "refresh_attempt_finished": False, "timed_out": False,
               "probe_errors": [], "poll_count": 0})
    stop = threading.Event()
    hb = None
    stage = "REFRESH_ALL_BEGIN"

    def point(name, **kw):
        nonlocal stage
        stage = name
        t3["seconds"] = round(max(0.0, clock() - started), 1)
        checkpoint(name, seconds=t3["seconds"], refresh_active=True, **kw)

    def budget():
        if clock() >= deadline:
            t3["timed_out"] = True
            raise TimeoutError(f"Refresh All hard budget exceeded ({total_budget}s)")

    def probe(reason):
        budget()
        t3["poll_count"] += 1
        current = {"reason": reason, "queries": {}, "calculation_state": None}
        t3["current_probe"] = current
        busy = []
        for q, sheet, tbl in order:
            budget()
            st = current["queries"][q] = {}
            point("REFRESH_ALL_POLL_QUERY", query=q, reason=reason)
            try:
                qt = table(wb, sheet, tbl).QueryTable
                st["query_refreshing"] = bool(qt.Refreshing)
            except Exception as exc:
                st["error"] = str(exc)[:300]
                t3["probe_errors"].append(f"{q} QueryTable.Refreshing: {exc}")
                continue
            budget()
            point("REFRESH_ALL_POLL_CONNECTION", query=q, reason=reason)
            try:
                st["oledb_refreshing"] = bool(qt.WorkbookConnection.OLEDBConnection.Refreshing)
            except Exception as exc:
                # Some Mashup/OLEDB drivers do not expose this optional second probe.
                st["oledb_probe_note"] = str(exc)[:300]
            if st.get("query_refreshing") is True or st.get("oledb_refreshing") is True:
                busy.append(q)
        budget()
        point("REFRESH_ALL_POLL_CALCULATION", reason=reason)
        try:
            current["calculation_state"] = int(excel.CalculationState)
            if current["calculation_state"] not in (0, 1, 2):
                raise RuntimeError(f"Unexpected CalculationState {current['calculation_state']}")
        except Exception as exc:
            t3["probe_errors"].append(f"CalculationState: {exc}")
            current["error"] = str(exc)[:300]
        t3["still_refreshing"] = busy
        t3["calculation_state"] = current["calculation_state"]
        if busy:
            t3["async_drain_required"] = True
        point("REFRESH_ALL_POLL_DONE", reason=reason, query=",".join(busy))
        if t3["probe_errors"]:
            raise RuntimeError("Refresh All probe failed: " + "; ".join(t3["probe_errors"])[:500])
        budget()
        return not busy and current["calculation_state"] == XL_CALC_DONE

    ok = False
    try:
        # Persist before calling COM. Keep heartbeat running even if RefreshAll is synchronous.
        point("REFRESH_ALL_BEGIN")
        if heartbeat_path is not None:
            hb = threading.Thread(target=refresh_heartbeat,
                                  args=(heartbeat_path, stop, started), kwargs={"clock": clock}, daemon=True)
            hb.start()
        budget()
        point("REFRESH_ALL_ISSUE")
        wb.RefreshAll()  # Exactly once; no fallback to an in-order refresh.
        t3["refreshall_returned"] = True
        point("REFRESH_ALL_RETURNED")
        budget()
        idle = probe("initial")
        pending_since = None  # a27h
        t3["calculation_pending_unresolved"] = False
        t3["calc_nudges"] = 0
        t3["calc_pending_drained"] = False
        # Even an initially idle background refresh must pass the async drain barrier. In
        # synchronous mode, only observed asynchronous work requires the barrier.
        while True:
            budget()
            if t3["async_drain_required"] and (not t3["async_drain_completed"] or t3["still_refreshing"]):
                t3["drain_calls"] += 1
                t3["async_drain_completed"] = False
                point("REFRESH_ALL_ASYNC_DRAIN_BEGIN")
                try:
                    excel.CalculateUntilAsyncQueriesDone()
                except Exception as exc:
                    t3["drain_error"] = str(exc)[:300]
                    raise
                t3["async_drain_completed"] = True
                pending_since = None  # a27h: quiet is measured after the last drain
                point("REFRESH_ALL_ASYNC_DRAIN_DONE")
                idle = probe("post_drain")
            if idle and (not t3["async_drain_required"] or t3["async_drain_completed"]):
                # A first all-idle probe can race with queued work. Require a quiet re-probe.
                pending_since = None  # a27h: an idle probe ends any pending interval
                point("REFRESH_ALL_QUIET_WAIT")
                sleep(min(2.0, max(0.0, deadline - clock())))
                idle = probe("quiet_confirmation")
                if idle and (not t3["async_drain_required"] or t3["async_drain_completed"]):
                    break
            else:
                if (not t3["still_refreshing"] and t3.get("calculation_state") == XL_CALC_PENDING
                        and (not t3["async_drain_required"] or t3["async_drain_completed"])):  # a27h
                    if not t3["calc_pending_drained"]:
                        # One tracked drain and one Calculate; both fail closed (H01). Quiet starts after (H02/H04).
                        t3["drain_calls"] += 1
                        point("REFRESH_ALL_CALC_PENDING_DRAIN")
                        try:
                            excel.CalculateUntilAsyncQueriesDone()
                        except Exception as exc:
                            t3["drain_error"] = str(exc)[:300]
                            raise
                        point("REFRESH_ALL_CALC_PENDING_CALCULATE")
                        try:
                            excel.Calculate()
                        except Exception as exc:
                            t3["calc_nudge_error"] = str(exc)[:300]
                            raise
                        t3["calc_pending_drained"] = True
                        t3["calc_nudges"] += 1
                        pending_since = None
                        idle = probe("post_pending_drain")
                        continue
                    if pending_since is None:
                        pending_since = clock()
                    t3["pending_quiet_seconds"] = round(clock() - pending_since, 1)
                    if clock() - pending_since >= CALC_PENDING_GRACE:
                        idle = probe("pending_final")
                        if not idle and not t3["still_refreshing"] and t3.get("calculation_state") == XL_CALC_PENDING:
                            t3["pending_quiet_seconds"] = round(clock() - pending_since, 1)
                            t3["calculation_pending_unresolved"] = True
                            point("REFRESH_ALL_CALC_PENDING_UNRESOLVED", quiet=t3["pending_quiet_seconds"])
                            break
                        continue
                else:
                    pending_since = None
                point("REFRESH_ALL_WAIT")
                sleep(min(2.0, max(0.0, deadline - clock())))
                idle = probe("wait")
        t3["completion_verified"] = True
        point("REFRESH_ALL_FINAL_INSPECTION")
        if inspect is not None:
            inspect()  # caller checkpoints each count, marker and binding read
        budget()
        t3["complete"] = True
        ok = True
    except Exception as exc:
        t3["error"] = f"{stage}: {type(exc).__name__}: {exc}"[:1000]
    finally:
        # Final report is persisted while the timer/heartbeat are still active.
        t3["seconds"] = round(max(0.0, clock() - started), 1)
        if t3["seconds"] >= total_budget:
            t3["timed_out"] = True
            t3["error"] = f"{stage}: Refresh All hard budget exceeded ({total_budget}s)"
            t3["complete"] = False
            ok = False
        t3["refresh_attempt_finished"] = True
        t3["refresh_active"] = False
        final_stage = "REFRESH_ALL_COMPLETED" if ok else "REFRESH_ALL_FAILED"
        try:
            checkpoint(final_stage, seconds=t3["seconds"], refresh_active=False)
        finally:
            stop.set()
            if hb is not None:
                hb.join(timeout=3)
                if not hb.is_alive():
                    try:
                        atomic_json(heartbeat_path, {"stage": "REFRESH_ALL_HEARTBEAT_STOPPED",
                                                    "refresh_active": False, "seconds": t3["seconds"],
                                                    "t": time.time()})
                    except Exception as exc:
                        print(f"FORGE T3 final heartbeat write failed: {exc}", flush=True)
    return ok


# ---------------------------------------------------------------- child (does the Excel work)
def child(cfg_path):
    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    progress = Path(cfg["progress"])
    order = cfg["order"]
    retired = cfg["connection_only"]
    report = {"tests": {}, "errors": [], "environment": {}, "snapshot_files": {}, "recalc_by_phase": {}}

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
    sentinel_value = SENTINEL + uuid.uuid4().hex
    sentinel_origins = {}

    def open_wb():
        mark("OPEN")
        return excel.Workbooks.Open(path, UpdateLinks=0)

    def table(wb, sheet, tbl):
        return wb.Worksheets(sheet).ListObjects(tbl)

    def body_values(lo):
        body = lo.DataBodyRange
        if body is None:
            return []
        vals = body.Value
        if not isinstance(vals, tuple):
            return [(vals,)]
        return [row if isinstance(row, tuple) else (row,) for row in vals]

    def nonblank_rows(lo):
        return sum(1 for row in body_values(lo) if any(v not in (None, "") for v in row))

    def counts(wb, checkpoint=None, out=None):
        out = out if out is not None else {}
        for q, sheet, tbl in order:
            if checkpoint:
                checkpoint("REFRESH_ALL_FINAL_COUNT", query=q)
            try:
                out[q] = nonblank_rows(table(wb, sheet, tbl))
            except Exception as exc:
                out[q] = f"ERROR {exc}"
            if checkpoint:
                checkpoint("REFRESH_ALL_FINAL_COUNT_DONE", query=q)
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
                result = lo.QueryTable.Refresh(False)
                if result is False:  # a27e1: only an explicit False is a failed refresh
                    err = f"QueryTable.Refresh returned {result!r}, not success"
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

    def recalc(label):
        """a27c: Automatic + CalculateFull + wait for xlDone BEFORE any snapshot (MatchStatus too)."""
        mark("RECALC", test=label)
        out = {}
        t0 = time.monotonic()
        try:
            try:
                excel.Calculation = XL_CALC_AUTOMATIC  # an operator's Manual mode must not hide stale numbers
            except Exception as exc:
                out["set_calculation_error"] = str(exc)[:200]
            excel.CalculateFull()
            next_mark = time.monotonic() + 30  # a27h: keep the watchdog informed during the wait
            while int(excel.CalculationState) != XL_CALC_DONE and time.monotonic() - t0 < 300:
                time.sleep(0.5)
                if time.monotonic() >= next_mark:
                    mark("RECALC_WAIT", test=label, seconds=round(time.monotonic() - t0))
                    next_mark += 30
            out["calculation_mode"] = int(excel.Calculation)
            out["calculation_state"] = int(excel.CalculationState)
        except Exception as exc:
            out["error"] = str(exc)[:300]
        out["seconds"] = round(time.monotonic() - t0, 1)
        report["recalc_by_phase"][label] = out
        return out

    def grab(lo):
        hdr = [str(h or "") for h in (lo.HeaderRowRange.Value[0] if lo.HeaderRowRange is not None else [])]
        return {"header": hdr, "rows": [[com_cell_value(v) for v in r] for r in body_values(lo)]}

    def take_snapshot(wb, label):
        snap = {}
        wanted = [(q, s, t) for q, s, t in order if q in PARITY_SHEETS or q == RAW_QUERY[0]]
        for q, sheet, tbl in wanted:
            try:
                snap[q] = grab(table(wb, sheet, tbl))
            except Exception as exc:
                snap[q] = f"ERROR {exc}"
        try:  # the Manual State MatchStatus formula column (Excel-only view; Power Query never reads it)
            snap["_manual_state"] = grab(table(wb, "Manual State", "tblManualState"))
        except Exception as exc:
            snap["_manual_state"] = f"ERROR {exc}"
        snap_path = f"{cfg['copy']}.snapshot_{label}.json"
        Path(snap_path).write_text(json.dumps(snap, default=str), encoding="utf-8")
        report["snapshot_files"][label] = snap_path
        save_report()

    def read_summary(wb, label):
        exp = cfg.get("summary") or {}
        out = dict(report["recalc_by_phase"].get(label) or {})
        out["values"] = {}
        if not exp:
            out["error"] = "no summary cells to read"
        try:
            ws = wb.Worksheets(SUMMARY_SHEET)
            # Include cards/formulas outside the metric registry, not just compared cells.
            matrix = ws.UsedRange.Value
            matrix = matrix if isinstance(matrix, tuple) else ((matrix,),)
            out["used_range_error_cells"] = sum(
                is_typed_excel_error(v) for row in matrix for v in (row if isinstance(row, tuple) else (row,)))
            for key, addr in (exp.get("cells") or {}).items():
                try:
                    v = ws.Range(addr).Value
                except Exception as exc:
                    out.setdefault("read_errors", {})[key] = str(exc)[:200]
                    v = f"READ ERROR {exc}"
                out["values"][key] = com_cell_value(v)
        except Exception as exc:
            out["error"] = str(exc)[:300]
        report.setdefault("exec_summary_by_phase", {})[label] = out
        save_report()

    def check_point(wb, label):
        recalc(label)
        take_snapshot(wb, label)
        read_summary(wb, label)
        if label == PHASES[2]:  # a27h (H03): nothing may still be refreshing after the T3 snapshots
            mark("T3_POST_SNAPSHOT_REFRESH_PROBE")
            busy, errors = [], {}
            for q, sheet, tbl in order:
                try:
                    if bool(table(wb, sheet, tbl).QueryTable.Refreshing):
                        busy.append(q)
                except Exception as exc:
                    errors[q] = str(exc)[:200]
            t3rec = report.setdefault("tests", {}).setdefault(PHASES[2], {})
            t3rec["post_snapshot_refreshing"] = busy
            t3rec["post_snapshot_probe_errors"] = errors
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
        # Inspect the entire workbook, not only the two explicitly retired diagnostic sheets.
        # Query-bound surfaces must be exactly the six allowed worksheet tables.
        try:
            surfaces = sorted([str(ws.Name), str(lo.Name)] for ws in wb.Worksheets for lo in ws.ListObjects
                              if int(lo.SourceType) == 3)
            report["environment"]["query_surfaces_" + when] = surfaces
        except Exception as exc:
            report["environment"]["query_surfaces_" + when] = {"error": str(exc)[:200]}
        try:
            bound = {str(table(wb, sheet, tbl).QueryTable.WorkbookConnection.Name) for _, sheet, tbl in order}
            qnames = {str(wb.Queries(i).Name) for i in range(1, int(wb.Queries.Count) + 1)}
            extras = []
            for conn in wb.Connections:
                name = str(conn.Name)
                if name in bound:
                    continue
                pq = name in qnames or (name.startswith("Query - ") and name[8:] in qnames)
                if not pq:
                    try:
                        pq = "microsoft.mashup" in str(conn.OLEDBConnection.Connection).lower()
                    except Exception:
                        pass  # non-OLEDB/non-PQ connection
                if pq and bool(conn.RefreshWithRefreshAll):
                    extras.append(name)
            report["environment"]["extra_query_refresh_" + when] = sorted(extras)
        except Exception as exc:
            report["environment"]["extra_query_refresh_" + when] = {"error": str(exc)[:200]}

    def bindings(wb, checkpoint=None, out=None, prefix="T3_BINDINGS_BEFORE"):
        """Each loaded table's connection, RefreshWithRefreshAll and exact query binding."""
        out = out if out is not None else {}
        for q, sheet, tbl in order:
            st = out[q] = {}
            if checkpoint:
                checkpoint(prefix + "_CONNECTION", query=q)
            try:
                qt = table(wb, sheet, tbl).QueryTable
                conn = qt.WorkbookConnection
                st["connection"] = str(conn.Name)
                st["refresh_with_refresh_all"] = bool(conn.RefreshWithRefreshAll)
                if checkpoint:
                    checkpoint(prefix + "_COMMAND", query=q)
                try:
                    cmd = qt.CommandText
                    st["command_text"] = " ".join(map(str, cmd)) if isinstance(cmd, (tuple, list)) else str(cmd)
                except Exception as exc:
                    st["command_text"] = f"ERROR {exc}"[:200]
                if checkpoint:
                    checkpoint(prefix + "_DATE", query=q)
                try:
                    st["refresh_date"] = str(conn.OLEDBConnection.RefreshDate)
                except Exception as exc:
                    st["refresh_date"] = ""
                    st["refresh_date_error"] = str(exc)[:120]
                # Generator binds exactly SELECT * FROM [query]. Connection display names cannot
                # establish the binding (they may be changed or misleading).
                if checkpoint:
                    checkpoint(prefix + "_QUERY", query=q)
                st["bound"] = (str(wb.Queries(q).Name) == q and
                               bool(re.fullmatch(r"\s*SELECT\s+\*\s+FROM\s+\[" + re.escape(q) + r"\]\s*;?\s*",
                                                 st["command_text"], flags=re.IGNORECASE)))
            except Exception as exc:
                st["error"] = str(exc)[:200]
            if checkpoint:
                checkpoint(prefix + "_DONE", query=q)
        return out

    def clear_tables(wb, sentinel=False, checkpoint=None, planted=None):
        planted = planted if planted is not None else {}
        for q, sheet, tbl in order:
            if sentinel:
                planted[q] = False  # pending is never mistaken for planted
            if checkpoint:
                checkpoint("T3_SENTINEL_TABLE_BEGIN", query=q)
            try:
                lo = table(wb, sheet, tbl)
                if checkpoint:
                    checkpoint("T3_SENTINEL_CLEAR", query=q)
                if lo.DataBodyRange is not None:
                    lo.DataBodyRange.ClearContents()
                if sentinel:
                    # A worksheet cell below an empty table is NOT freshness evidence. Ensure
                    # the marker belongs to the actual query table's DataBodyRange, even at zero rows.
                    if checkpoint:
                        checkpoint("T3_SENTINEL_INSERT_ROW", query=q)
                    if lo.DataBodyRange is None:  # a27e1: insert-row write first (proven natively in A25C)
                        try:
                            lo.Range.Cells(2, 1).Value = sentinel_value
                        except Exception:
                            pass
                    if checkpoint:
                        checkpoint("T3_SENTINEL_LISTROWS", query=q)
                    if lo.DataBodyRange is None:
                        try:
                            lo.ListRows.Add()
                        except Exception:
                            if lo.DataBodyRange is None:
                                if checkpoint:
                                    checkpoint("T3_SENTINEL_RESIZE", query=q)
                                r = lo.Range
                                lo.Resize(r.Resize(int(r.Rows.Count) + 1, int(r.Columns.Count)))
                    if checkpoint:
                        checkpoint("T3_SENTINEL_BODY", query=q)
                    body = lo.DataBodyRange
                    if body is None:
                        raise RuntimeError("Refresh freshness marker cannot be planted inside empty DataBodyRange")
                    cell = body.Cells(1, 1)
                    sentinel_origins[q] = (int(cell.Row), int(cell.Column))
                    if checkpoint:
                        checkpoint("T3_SENTINEL_WRITE", query=q)
                    cell.Value = sentinel_value
                    if checkpoint:
                        checkpoint("T3_SENTINEL_VERIFY", query=q)
                    planted[q] = any(v == sentinel_value for row in body_values(lo) for v in row)
            except Exception as exc:
                report["errors"].append(f"clear {q}: {exc}")
                if sentinel:
                    planted[q] = False
            if checkpoint:
                checkpoint("T3_SENTINEL_TABLE_DONE", query=q)
        return planted

    def sentinels_left(wb, checkpoint=None, left=None):
        left = left if left is not None else []
        for q, sheet, tbl in order:
            if checkpoint:
                checkpoint("REFRESH_ALL_FINAL_SENTINEL_BODY", query=q)
            try:
                in_table = any(v == sentinel_value for row in body_values(table(wb, sheet, tbl)) for v in row)
                origin = sentinel_origins.get(q)
                if checkpoint:
                    checkpoint("REFRESH_ALL_FINAL_SENTINEL_ORIGIN", query=q)
                at_origin = origin is not None and wb.Worksheets(sheet).Cells(*origin).Value == sentinel_value
                if in_table or at_origin:
                    left.append(q)
            except Exception as exc:
                left.append(f"{q}: {exc}")
            if checkpoint:
                checkpoint("REFRESH_ALL_FINAL_SENTINEL_DONE", query=q)
        return left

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
        check_point(wb, PHASES[0])

        mark("CLEAR")
        clear_tables(wb)
        report["tests"]["T2_counts_after_clear"] = counts(wb)
        mark("SAVE_CLOSE")
        wb.Save()
        wb.Close(SaveChanges=False)
        wb = open_wb()
        privacy(wb, "after_reopen")
        check_connection_only(wb, "after_reopen")
        refresh_in_order(wb, PHASES[1])
        check_point(wb, PHASES[1])

        # T3: persist an incomplete report before any setup/refresh COM call.
        background = bool(cfg.get("t3_background"))
        t3 = {"sentinel_value": sentinel_value, "sentinel_planted": {}, "bindings_before": {},
              "background_query": {}, "complete": False, "refresh_attempt_finished": False,
              "refresh_mode": "diagnostic_background" if background else "as_built_sync"}
        report["tests"][PHASES[2]] = t3

        def t3_checkpoint(stage, **kw):
            if t3.get("refresh_active") is True:
                kw.setdefault("refresh_active", True)
                kw.setdefault("seconds", round(time.monotonic() - t3["refresh_started_monotonic"], 1))
                t3["seconds"] = kw["seconds"]
            t3["checkpoint"] = {"stage": stage, **kw, "t": time.time()}
            # Save completed substeps first, then mark the *next* main-thread COM operation.
            save_report()
            mark(stage, **kw)

        t3_checkpoint("T3_PREPARE")
        bindings(wb, checkpoint=t3_checkpoint, out=t3["bindings_before"])
        t3_checkpoint("T3_CLEAR_AND_SENTINEL")
        clear_tables(wb, sentinel=True, checkpoint=t3_checkpoint, planted=t3["sentinel_planted"])
        if not all(t3["sentinel_planted"].get(q) is True for q, _, _ in order):
            t3["error"] = "Cannot verify T3 freshness: a table's sentinel was not planted"
            t3_checkpoint("T3_PREPARE_FAILED")
        else:
            configure_background_queries(wb, order, table, t3_checkpoint,
                                         enable=background, results=t3["background_query"])

            def inspect():
                t3["counts"] = {}
                counts(wb, checkpoint=t3_checkpoint, out=t3["counts"])
                t3["sentinel_left"] = []
                sentinels_left(wb, checkpoint=t3_checkpoint, left=t3["sentinel_left"])
                t3["bindings_after"] = {}
                bindings(wb, checkpoint=t3_checkpoint, out=t3["bindings_after"], prefix="REFRESH_ALL_FINAL_BINDINGS")

            if run_refresh_all(wb, excel, order, table, t3, t3_checkpoint, cfg["total_budget"],
                               heartbeat_path=cfg["heartbeat"], inspect=inspect, background=background):
                check_point(wb, PHASES[2])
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
def verdict(rep, expected, table_budget, total_budget, order=A24_ORDER, retired=CONNECTION_ONLY, strict_phase=True):
    """Every section in SCHEMA_SECTIONS is mandatory; a section with no evidence FAILS.
    D9: hard_failures(checks) determines the verdict; advisory differences are retained for review.
    (strict_phase is kept for callers; the schema is always enforced.)"""
    checks = []
    section = ["identity"]

    def add(name, ok, detail="", severity="hard"):
        checks.append({"check": name, "pass": bool(ok), "detail": str(detail)[:400], "section": section[0], "severity": severity})

    def advisory(name, ok, detail=""):
        add(name, ok, detail, "advisory")

    _a27e1_files = (rep.get("build_input_safety") or {}).get("input_files") if isinstance(rep.get("build_input_safety"), dict) else None
    _a27e1_raw_needed = isinstance(_a27e1_files, int) and not isinstance(_a27e1_files, bool) and _a27e1_files > 0  # a27e1

    def count_health(label, q, actual, predicted):
        valid = isinstance(actual, int) and not isinstance(actual, bool) and actual >= 0
        add(f"{label} {q} has readable nonnegative row count", valid, actual)
        if q == "qry_RawSource" and _a27e1_raw_needed and not (isinstance(predicted, int) and predicted > 0):  # a27e1
            add(f"{label} {q} is nonempty when the build saw input files", valid and actual > 0,
                f"Excel {actual}; input files {_a27e1_files}")
        if isinstance(predicted, int) and predicted > 0:
            add(f"{label} {q} is nonempty when expected nonempty", valid and actual > 0,
                f"Excel {actual} vs Python {predicted}")
        advisory(f"{label} {q} rows equal Python build", valid and actual == predicted,
                 f"Excel {actual} vs Python {predicted}")

    env = rep.get("environment", {}) or {}
    tests = rep.get("tests", {}) or {}
    query_names = [q for q, _, _ in order]
    expected = expected if isinstance(expected, dict) else None

    # ---- identity (computed before Excel started)
    ident = rep.get("identity_checks")
    if isinstance(ident, list) and ident:
        for c in ident:
            add(c.get("check", "identity"), c.get("pass") is True, c.get("detail", ""), c.get("severity", "hard"))
    else:
        add("identity checks ran (provenance, workbook, reference, commit, inputs)", False, "missing")

    # ---- environment
    section[0] = "environment"
    add("privacy enforced as built and after reopen", env.get("fast_combine_as_built") is False and env.get("fast_combine_after_reopen") is False)
    add("privacy levels enforced (FastCombine off)", env.get("fast_combine_under_test") is False, str(env.get("fast_combine_under_test")))
    add("macros disabled as in prod", str(env.get("macros", "")).startswith("disabled"), env.get("macros", "unknown"))
    types = env.get("list_object_source_types", {}) or {}
    add("every loaded surface is query-bound", set(types) == set(query_names) and all(v == 3 for v in types.values()), json.dumps(types))
    for when in ("as_built", "after_reopen"):
        actual = env.get("connection_only_" + when, {}) or {}
        surfaces = env.get("query_surfaces_" + when)
        add(f"only the declared six query table surfaces are loaded ({when})",
            isinstance(surfaces, list) and sorted(surfaces) == sorted([sheet, tbl] for _, sheet, tbl in order),
            json.dumps(surfaces)[:300])
        extras = env.get("extra_query_refresh_" + when)
        add(f"no independent refresh of other Power Query connections ({when})", extras == [], json.dumps(extras)[:300])
        for q, _, _ in retired:
            state = actual.get(q, {})
            add(f"{q} connection-only {when}", state.get("query_exists") is True and state.get("table_count") == 0 and state.get("independent_refresh") == [], json.dumps(state))

    # ---- loaded outputs: Python counts for all six
    section[0] = "loaded_outputs"
    add("expected counts come from the Python build", bool(expected), rep.get("expected_source") or "no *_GATE_RESULT.json found; pass --expected")
    exp = expected or {}
    add("every loaded output has a Python reference count", all(isinstance(exp.get(q), int) for q in query_names),
        json.dumps({q: exp.get(q) for q in query_names}))

    # ---- phases
    section[0] = "phases"
    phase_counts = {}
    for label in PHASES[:2]:
        steps = tests.get(label)
        if not steps:
            add(f"{label} completed", False, "did not run or stalled")
            continue
        add(f"{label} completed all {len(order)} tables", [s.get("query") for s in steps] == query_names, f"{len(steps)} of {len(order)}")
        phase_counts[label] = {s.get("query"): s.get("rows") for s in steps}
        for s in steps:
            add(f"{label} {s['query']} no error", not s.get("error"), str(s.get("error"))[:200])
            add(f"{label} {s['query']} under {table_budget}s", isinstance(s.get("seconds"), (int, float)) and s["seconds"] <= table_budget, f"{s.get('seconds')}s")
            count_health(label, s["query"], s.get("rows"), exp.get(s["query"]))
    cleared = tests.get("T2_counts_after_clear", {}) or {}
    add("Clear leaves no data in query tables", set(cleared) == set(query_names) and all(isinstance(v, int) and v == 0 for v in cleared.values()), json.dumps(cleared))
    t3 = tests.get("T3_refresh_all", {}) or {}
    add("T3 ran actual Refresh All and verified completion",
        t3.get("refreshall_returned") is True and t3.get("completion_verified") is True
        and t3.get("refresh_attempt_finished") is True and t3.get("complete") is True
        and t3.get("timed_out") is False, json.dumps(t3.get("checkpoint"))[:300])
    add("T3 uses as-built synchronous refresh (background diagnostics cannot certify)",
        t3.get("refresh_mode") == "as_built_sync", t3.get("refresh_mode"))
    required, completed = t3.get("async_drain_required"), t3.get("async_drain_completed")
    add("T3 required async drain completed", isinstance(required, bool) and isinstance(completed, bool)
        and (not required or completed) and not t3.get("drain_error"),
        f"required {required}, completed {completed}, error {t3.get('drain_error')}")
    add("T3 no query table refreshing after the final snapshots",  # a27h (H03): evidence is mandatory
        t3.get("post_snapshot_refreshing") == [] and t3.get("post_snapshot_probe_errors") == {},
        json.dumps({k: t3.get(k) for k in ("post_snapshot_refreshing", "post_snapshot_probe_errors")}))
    if (t3.get("calculation_state") == XL_CALC_PENDING and t3.get("calculation_pending_unresolved") is True
            and t3.get("still_refreshing") == [] and not t3.get("probe_errors")
            and not t3.get("calc_nudge_error") and not t3.get("drain_error")
            and t3.get("calc_pending_drained") is True and t3.get("calc_nudges") == 1
            and (t3.get("pending_quiet_seconds") or 0) >= CALC_PENDING_GRACE):  # a27h: D9 advisory
        advisory("T3 final calculation state is xlDone", False,
                 f"xlPending after {t3.get('pending_quiet_seconds')} s of quiet with nothing refreshing (drain and Calculate succeeded)")
    else:
        add("T3 final calculation state is xlDone", t3.get("calculation_state") == XL_CALC_DONE, str(t3.get("calculation_state")))
    if isinstance(t3.get("counts"), dict):
        add("T3 Refresh All raised no error", "error" not in t3, str(t3.get("error", ""))[:200])
        add("T3 nothing still refreshing", t3.get("still_refreshing") == [], json.dumps(t3.get("still_refreshing")))
        add("T3 refresh state readable", t3.get("probe_errors") == [], json.dumps(t3.get("probe_errors"))[:200])
        add(f"T3 Refresh All under {total_budget}s", isinstance(t3.get("seconds"), (int, float)) and t3["seconds"] <= total_budget, f"{t3.get('seconds')}s")
        add("T3 counts include every loaded table", set(t3["counts"]) == set(query_names), json.dumps(t3["counts"]))
        phase_counts[PHASES[2]] = dict(t3["counts"])
        for q in query_names:
            if q in t3["counts"]:
                count_health("T3", q, t3["counts"][q], exp.get(q))
    else:
        add("T3 Refresh All completed", False, t3.get("error", "did not run"))

    # ---- T3 freshness
    section[0] = "t3_freshness"
    planted = t3.get("sentinel_planted")
    add("T3 sentinel planted in every loaded table before Refresh All", isinstance(planted, dict) and set(planted) == set(query_names)
        and all(v is True for v in planted.values()), json.dumps(planted))
    left = t3.get("sentinel_left")
    add("T3 Refresh All replaced every loaded table (no sentinel left)", isinstance(left, list) and not left, json.dumps(left))
    for when in ("bindings_before", "bindings_after"):
        b = t3.get(when)
        ok = isinstance(b, dict) and set(b) == set(query_names) and all(
            isinstance(x, dict) and x.get("refresh_with_refresh_all") is True and x.get("bound") is True for x in b.values())
        add(f"every loaded connection refreshes with Refresh All and is bound to its query ({when})", ok, json.dumps(b)[:400])
    before, after = t3.get("bindings_before") or {}, t3.get("bindings_after") or {}
    for q in query_names:
        d0, d1 = (before.get(q) or {}).get("refresh_date"), (after.get(q) or {}).get("refresh_date")
        if d0 and d1:  # informational where Excel exposes it; the sentinel is the proof
            advisory(f"T3 {q} connection RefreshDate advanced", d0 != d1, f"{d0} -> {d1}")

    # ---- native snapshot health, independent of all Python equality comparisons
    section[0] = "native_health"
    for label in PHASES:
        h = (rep.get("native_health_by_phase") or {}).get(label)
        add(f"native snapshots read after {label}", isinstance(h, dict) and set(h) == set(query_names + ["_manual_state"]), json.dumps(h)[:300])
        for q in query_names + ["_manual_state"]:
            r = (h or {}).get(q) if isinstance(h, dict) else None
            if not isinstance(r, dict) or "error" in r:
                add(f"native {q} snapshot readable ({label})", False, json.dumps(r)[:300])
                continue
            add(f"native {q} has no Excel error cells ({label})", r.get("error_cells") == 0, str(r.get("error_cells")))
            if q in query_names:
                actual_rows = (phase_counts.get(label) or {}).get(q)
                add(f"native {q} snapshot row count agrees with its refresh ({label})",
                    isinstance(actual_rows, int) and r.get("rows") == actual_rows,
                    f"snapshot {r.get('rows')} vs refresh {actual_rows}")
            if q == RAW_QUERY[0]:
                add(f"native Raw Source reports no import errors ({label})", r.get("import_errors") == 0, str(r.get("import_errors")))
                native_data_rows = r.get("source_data_rows")
                add(f"native Raw Source contains at least one imported data row ({label})",
                    type(native_data_rows) is int and type(r.get("rows")) is int and 0 < native_data_rows <= r["rows"],
                    f"data rows {native_data_rows}; visible rows {r.get('rows')}")

    # ---- parity (operator tables + Needs Classification) and Raw Source
    section[0] = "parity"
    exact_text = rep.get("parity_mode") == "exact_stable_cells"
    add("parity runs in exact stable-cell mode", exact_text, rep.get("parity_mode"))
    for label in PHASES:
        parity = (rep.get("parity_by_phase") or {}).get(label)
        if not isinstance(parity, dict):
            add(f"row-by-row parity ran after {label}", False, "reference missing" if not rep.get("python_reference") else "no Excel snapshot")
            continue
        add(f"row-by-row parity measured after {label}", set(parity) == set(PARITY_SHEETS), json.dumps(sorted(parity)))
        for q in PARITY_SHEETS:
            r = parity.get(q)
            if not isinstance(r, dict):
                add(f"parity {q} ({label}) evidence present", False, "missing")
                continue
            if "error" in r:
                advisory(f"parity {q} comparison unavailable ({label})", False, r["error"])
                continue
            advisory(f"parity {q} has every Python column ({label})", not r.get("missing_in_excel") and not r.get("extra_in_excel"),
                json.dumps({"missing": r.get("missing_in_excel", []), "extra": r.get("extra_in_excel", [])}))
            add(f"parity {q} exact stable-cell comparison ({label})", r.get("exact_text") is True)
            advisory(f"parity {q} column order matches Python ({label})", r.get("schema_order_match") is True)
            advisory(f"parity {q} POAM row order matches Python ({label})", r.get("poam_order_match") is True)
            advisory(f"parity {q} rows match Python ({label})", r.get("only_python") == 0 and r.get("only_power_query") == 0,
                f"only in Python {r.get('only_python')}, only in Power Query {r.get('only_power_query')}; e.g. "
                f"{json.dumps((r.get('sample_only_python') or [])[:1] + (r.get('sample_only_power_query') or [])[:1], default=str)[:300]}")
    section[0] = "raw_source_parity"
    for label in PHASES:
        r = (rep.get("raw_parity_by_phase") or {}).get(label)
        if not isinstance(r, dict):
            add(f"Raw Source parity ran after {label}", False, "missing")
            continue
        if "error" in r:
            advisory(f"Raw Source comparison unavailable ({label})", False, r["error"])
            continue
        advisory(f"Raw Source has every Python column ({label})", not r.get("missing_in_excel") and not r.get("extra_in_excel"),
            json.dumps({"missing": r.get("missing_in_excel"), "extra": r.get("extra_in_excel")}))
        advisory(f"Raw Source rows match the Python import ({label})", r.get("only_python") == 0 and r.get("only_power_query") == 0
            and r.get("python_rows") == exp.get("qry_RawSource"),
            f"Python {r.get('python_rows')}, Power Query {r.get('power_query_rows')}, only in Python {r.get('only_python')}, "
            f"only in Power Query {r.get('only_power_query')}; e.g. {json.dumps((r.get('sample_only_python') or [])[:1] + (r.get('sample_only_power_query') or [])[:1], default=str)[:300]}")

    # ---- input safety (Python build, same files)
    section[0] = "input_safety"
    safety = rep.get("build_input_safety")
    if isinstance(safety, dict) and all(k in safety for k in INPUT_SAFETY_KEYS):
        errors = safety.get("import_errors") or []
        advisory("Python build imported every source file", not errors,
            "; ".join(f"{e.get('SourceFile')}: {e.get('ImportError')}" for e in errors)[:300])
        advisory("Python build read at least one source row", safety.get("zero_source_rows") is False,
            f"input files: {safety.get('input_files')}")
    else:
        add("build manifest carries the input-safety section", False, json.dumps(safety)[:200])

    # ---- Manual State
    section[0] = "manual_state"
    add("build manifest carries the Manual State expectation", isinstance(rep.get("manual_state_expected"), list),
        "metrics.manual_state_match.statuses missing")
    for label in PHASES:
        r = (rep.get("manual_state_by_phase") or {}).get(label)
        add(f"Manual State comparison ran after {label}", isinstance(r, dict), json.dumps(r)[:300])
        advisory(f"Manual State MatchStatus equals Python ({label})", isinstance(r, dict) and r.get("match") is True, json.dumps(r)[:300])

    # ---- conditional formatting
    section[0] = "conditional_formatting"
    cf = tests.get("conditional_formatting", {}) or {}
    cf_expected = rep.get("cf_expected")
    add("native conditional-formatting probe ran", isinstance(cf, dict) and all(
        any(k.startswith(sheet + "!") and isinstance(v, dict) and isinstance(v.get("count"), int)
            for k, v in cf.items()) for sheet in OPERATOR_SHEETS), json.dumps(cf)[:300])
    advisory("conditional-formatting expectation derived from the Python reference", isinstance(cf_expected, list) and bool(cf_expected),
             str(rep.get("cf_reference_error") or json.dumps(cf_expected)))
    for k in (cf_expected or []):
        v = cf.get(k)
        advisory(f"conditional formatting on {k}", isinstance(v, dict) and v.get("count", 0) > 0, json.dumps(v)[:200])
        # a25d: the amber 'unexpected value' fallback rule must exist too; it silently failed A16-A25C.
        advisory(f"amber unexpected-value rule on {k}",
            isinstance(v, dict) and any("NOT(OR(" in str(f).upper() for f in v.get("formulas", [])), json.dumps(v)[:200])

    # ---- Executive Summary
    section[0] = "executive_summary"
    summary = rep.get("exec_summary_expected")
    add("build manifest carries the live Executive Summary's Python values", isinstance(summary, dict) and bool(summary.get("values")),
        "metrics.executive_summary missing from *_GATE_RESULT.json (static summary build?)")
    if isinstance(summary, dict) and summary.get("values"):
        missing = [k for k in REQUIRED_SUMMARY_METRICS if k not in summary["values"]]
        add("Executive Summary has every required metric", not missing, ", ".join(missing)[:300])
        bad_py = summary_rule_violations(summary["values"])
        advisory("Python's Executive Summary values satisfy the business rules", not bad_py, "; ".join(bad_py)[:400])
        for label in PHASES:
            got = (rep.get("exec_summary_by_phase") or {}).get(label)
            if not got:
                add(f"Executive Summary read after {label}", False, "not read")
                continue
            _rc = json.dumps({k: got.get(k) for k in ("calculation_mode", "calculation_state", "seconds", "error")})
            if ("error" not in got and got.get("calculation_mode") == XL_CALC_AUTOMATIC
                    and got.get("calculation_state") == XL_CALC_PENDING):  # a27h: lone xlPending is advisory (D9)
                advisory(f"Executive Summary recalculated after {label}", False, _rc)
            else:
                add(f"Executive Summary recalculated after {label}", "error" not in got and got.get("calculation_state") == XL_CALC_DONE
                    and got.get("calculation_mode") == XL_CALC_AUTOMATIC, _rc)
            values = got.get("values")
            add(f"Executive Summary cells readable after {label}", isinstance(values, dict) and
                set(values) == set(summary["values"]) and not got.get("read_errors"), json.dumps(got.get("read_errors"))[:300])
            typed_errors = {k: excel_value(v) for k, v in (values or {}).items() if is_typed_excel_error(v)}
            add(f"Executive Summary has no actual Excel error cells ({label})",
                not typed_errors and got.get("used_range_error_cells") == 0,
                f"UsedRange errors {got.get('used_range_error_cells')}; metric errors {json.dumps(typed_errors)[:250]}")
            bad = summary_mismatches(summary["values"], summary.get("cells", {}), got.get("values", {}))
            advisory(f"Executive Summary live values equal Python ({label})", not bad,
                f"{len(bad)} of {len(summary['values'])} differ; e.g. {json.dumps(bad[:3], default=str)[:400]}")
            rules = summary_rule_violations(got.get("values", {}), phase_counts.get(label))
            advisory(f"Executive Summary satisfies the business rules ({label})", not rules, "; ".join(rules)[:400])

    # ---- positive coverage: only for declared fixtures (M10)
    section[0] = "coverage"
    cov = rep.get("coverage")
    if isinstance(cov, dict):
        for q, n in sorted((cov.get("min_rows") or {}).items()):
            advisory(f"declared coverage: {q} has at least {n} rows ({cov.get('name')})", isinstance(exp.get(q), int) and exp[q] >= n,
                f"Python {exp.get(q)}")
        for k, n in sorted((cov.get("min_summary") or {}).items()):
            v = _num(((summary or {}).get("values") or {}).get(k))
            advisory(f"declared coverage: {k} at least {n} ({cov.get('name')})", v is not None and v >= n, str(v))

    section[0] = "errors"
    for e in rep.get("errors", []) or []:
        add("no script error", False, str(e)[:200])

    # ---- schema: every mandatory section produced evidence
    section[0] = "schema"
    present = {c["section"] for c in checks}
    for s in SCHEMA_SECTIONS:
        add(f"schema {GATE_SCHEMA}: section '{s}' present", s in present, "a missing section fails the gate")
    return checks


def cf_expectation(reference_path):
    """{sheet}!{column} pairs that must carry conditional formatting: CF_COLUMNS present in the reference."""
    import openpyxl
    out = []
    wb = openpyxl.load_workbook(reference_path, read_only=True)
    try:
        for sheet in OPERATOR_SHEETS:
            if sheet not in wb.sheetnames:
                out.append(f"{sheet}!(sheet missing)")
                continue
            hdr = [str(h or "") for h in next(wb[sheet].iter_rows(max_row=1, values_only=True), [])]
            out += [f"{sheet}!{c}" for c in CF_COLUMNS if c in hdr]
    finally:
        wb.close()
    return out


def evaluate(rep, manifest, reference, order, snapshots, raw_reference):
    """Parent-side comparisons from the child's snapshots (pure; used by main and by tests)."""
    metrics = (manifest or {}).get("metrics", {}) or {}
    rep["parity_mode"] = "exact_stable_cells"
    rep["parity_by_phase"], rep["raw_parity_by_phase"], rep["manual_state_by_phase"] = {}, {}, {}
    rep["native_health_by_phase"] = {}
    statuses = (metrics.get("manual_state_match") or {}).get("statuses")
    rep["manual_state_expected"] = statuses if isinstance(statuses, list) else None
    for label, snap in (snapshots or {}).items():
        if not isinstance(snap, dict):
            continue
        rep["native_health_by_phase"][label] = {
            q: native_snapshot_health(snap.get(q), q)
            for q in [item[0] for item in order] + ["_manual_state"]}
        if reference:
            try:
                rep["parity_by_phase"][label] = compare_parity(snap, reference, exact=True)
            except Exception as exc:
                rep["parity_by_phase"][label] = {q: {"error": f"parity compare failed: {exc}"} for q in PARITY_SHEETS}
        try:
            rep["raw_parity_by_phase"][label] = (compare_raw_source(snap.get(RAW_QUERY[0]), raw_reference)
                                                 if isinstance(raw_reference, dict) else {"error": f"Python raw reference unavailable: {raw_reference}"})
        except Exception as exc:
            rep["raw_parity_by_phase"][label] = {"error": f"Raw parity compare failed: {exc}"}
        try:
            rep["manual_state_by_phase"][label] = compare_manual_state(snap.get("_manual_state"), statuses)
        except Exception as exc:
            rep["manual_state_by_phase"][label] = {"error": f"Manual State compare failed: {exc}"}
    return rep


def write_markdown(path, rep, checks, failed, expected, summary_expected, src):
    env = rep.get("environment", {})
    ident = rep.get("identity", {}) or {}
    lines = [f"# FORGE workflow gate: {rep['verdict']}", "", f"Workbook: {src}", f"Gate schema: {GATE_SCHEMA}",
             f"Checks: {len(checks)}, hard failures: {len(failed)}, advisory differences: {len(advisory_failures(checks))}", "",
             "## Provenance", "",
             f"- candidate commit: {ident.get('candidate_commit')} (gate checkout {(ident.get('gate_checkout') or {}).get('head')}, dirty {(ident.get('gate_checkout') or {}).get('dirty')})",
             f"- version {ident.get('version')}; run ID {ident.get('run_id')}; build ID {ident.get('build_id')}",
             f"- generator SHA-256 as built {ident.get('generator_sha256')}; LF-normalised {ident.get('generator_sha256_lf')} (here {ident.get('generator_sha256_lf_here')})",
             f"- input folder {ident.get('input_dir')}: manifest fingerprint {ident.get('input_manifest_fingerprint')} (now {ident.get('input_manifest_fingerprint_now')})",
             f"- Python reference {ident.get('python_reference')}: SHA-256 {ident.get('python_reference_sha256_actual')}",
             f"- workbook SHA-256 {ident.get('workbook_sha256')}; gate script SHA-256 {rep.get('gate_script_sha256')}",
             f"- coverage declaration: {(rep.get('coverage') or {}).get('name') or 'none (unknown input set; zero rows allowed unless predicted nonempty)'}",
             f"- build release advisories: {json.dumps(ident.get('build_release_advisories'))}",
             f"- Dev companion: {json.dumps(rep.get('companion_commit'))}", "",
             "## Environment", "", f"- Excel {env.get('excel_version')}; macros {env.get('macros')}",
             f"- FastCombine as built {env.get('fast_combine_as_built')}, under test {env.get('fast_combine_under_test')}, after reopen {env.get('fast_combine_after_reopen')}",
             f"- Table source types: {json.dumps(env.get('list_object_source_types'))}",
             f"- Expected counts ({rep.get('expected_source')}): {json.dumps(expected)}",
             "- Also check Excel > Options > Privacy (Trust Center/Query Options) is not set to 'Always ignore Privacy Level settings'.", ""]
    for label in PHASES[:2]:
        lines += [f"## {label}", "", "| Query | Rows | Seconds | Error |", "| --- | --- | --- | --- |"]
        for s in rep.get("tests", {}).get(label, []):
            lines.append(f"| {s['query']} | {s['rows']} | {s['seconds']} | {str(s['error'])[:120]} |")
        lines.append("")
    t3 = rep.get("tests", {}).get("T3_refresh_all", {})
    lines += ["## T3 Refresh All", "", f"Mode: {t3.get('refresh_mode')}; {t3.get('seconds')}s; complete: {t3.get('complete')}; RefreshAll returned: {t3.get('refreshall_returned')}",
              f"Last main checkpoint: {json.dumps(t3.get('checkpoint'))}",
              f"Async drain required/completed: {t3.get('async_drain_required')}/{t3.get('async_drain_completed')}; calls: {t3.get('drain_calls')}; calculation state {t3.get('calculation_state')}",
              f"Last poll: {json.dumps(t3.get('current_probe'))}",
              f"Still refreshing: {t3.get('still_refreshing')}; counts: {json.dumps(t3.get('counts'))}",
              f"Freshness: sentinel planted {json.dumps(t3.get('sentinel_planted'))}; left after Refresh All {json.dumps(t3.get('sentinel_left'))}",
              f"BackgroundQuery readbacks: {json.dumps(t3.get('background_query'))}", ""]
    lines += ["## Python vs Power Query parity", "", f"Reference: {rep.get('python_reference')}", f"Mode: {rep.get('parity_mode')}", "",
              "| Table | Python rows | Power Query rows | Only in Python | Only in Power Query |", "| --- | --- | --- | --- | --- |"]
    for label in PHASES:
        for q, r in (rep.get("parity_by_phase", {}).get(label) or {}).items():
            lines.append(f"| {label}: {q} | {r.get('python_rows')} | {r.get('power_query_rows')} | {r.get('only_python')} | {r.get('only_power_query')} |")
        r = (rep.get("raw_parity_by_phase") or {}).get(label) or {}
        lines.append(f"| {label}: qry_RawSource (vs Python import) | {r.get('python_rows')} | {r.get('power_query_rows')} | {r.get('only_python')} | {r.get('only_power_query')} |")
    lines.append("")
    for label in PHASES:
        reports = dict((rep.get("parity_by_phase") or {}).get(label) or {})
        reports[RAW_QUERY[0]] = (rep.get("raw_parity_by_phase") or {}).get(label) or {}
        for q, r in reports.items():
            for d in (r.get("sample_cell_differences") or [])[:3]:
                lines.append(f"- {label} {q}, {d['column']}: Python {str(d['python'])[:160]!r}; PQ {str(d['power_query'])[:160]!r}")
    lines.append("")
    ms = rep.get("manual_state_expected")
    lines += ["## Manual State", "", f"- expected MatchStatus rows: {len(ms) if isinstance(ms, list) else 'MISSING'}"
              + (" (empty: this run does not exercise Manual State formulas; D7)" if ms == [] else ""), ""]
    safety = rep.get("build_input_safety") or {}
    if safety:
        lines += ["## Input safety (Python build, same files)", "",
                  f"- import errors: {len(safety.get('import_errors') or [])}; source rows zero: {safety.get('zero_source_rows')}; imported data rows: {safety.get('source_data_rows')}",
                  f"- re-decoded: {json.dumps(safety.get('redecoded_files'))}",
                  f"- preamble skipped: {json.dumps(safety.get('preamble_skipped_files'))}; header not recognized: {json.dumps(safety.get('header_not_recognized_files'))}",
                  f"- rows repeated across files: {safety.get('overlapping_rows')}; stale files: {json.dumps(safety.get('stale_files'))}",
                  # F2: per-file warnings NOHEADER / NOIDCOLUMN / NOROWS (both lanes) and ZERO_ROUTED (Python only)
                  f"- import warning files: {safety.get('import_warning_files', 'not reported by this build')}"]
        for w in (safety.get("import_warnings") or [])[:20]:
            lines.append(f"  - {w.get('SourceFile')}: {w.get('Warnings')} (ImportStatus {w.get('ImportStatus')}, rows {w.get('Rows')})")
        lines.append("")
    lines += ["## Executive Summary (live formulas vs Python, and business rules)", ""]
    for label in PHASES:
        got = (rep.get("exec_summary_by_phase") or {}).get(label) or {}
        bad = summary_mismatches(summary_expected["values"], summary_expected["cells"], got.get("values", {})) if summary_expected else None
        lines.append(f"- {label}: " + ("no Python reference" if bad is None else f"{len(summary_expected['values']) - len(bad)} of {len(summary_expected['values'])} equal, "
                                         f"recalc {got.get('seconds')}s, mode {got.get('calculation_mode')}, state {got.get('calculation_state')}"))
        for b in (bad or [])[:10]:
            lines.append(f"  - {b['metric']} ({b['cell']}): Python {b['python']}, Excel {b['excel']}")
    lines.append("")
    lines += ["## Hard failures", ""] + [f"- [{c.get('section')}] {c['check']}: {c['detail']}" for c in failed] + [""]
    lines += ["## Advisory differences (do not affect PASS/FAIL)", ""] + [
        f"- [{c.get('section')}] {c['check']}: {c['detail']}" for c in advisory_failures(checks)] + [""]
    lines += [f"- note: {n}" for n in rep.get("notes", [])]
    Path(path).write_text("\n".join(lines), encoding="utf-8")
    return lines


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--_child":
        child(sys.argv[2])
        return
    ap = argparse.ArgumentParser(description="FORGE Dev-box operator workflow gate")
    ap.add_argument("--workbook", required=True)
    ap.add_argument("--expected", default="", help="the build's *_GATE_RESULT.json (found next to the workbook if omitted)")
    ap.add_argument("--python-reference", default="", help="the build's *_PYTHON_REFERENCE.xlsx (recorded in the build manifest if omitted)")
    ap.add_argument("--table-budget", type=int, default=180, help="max seconds per table refresh")
    ap.add_argument("--total-budget", type=int, default=1800, help="max seconds for Refresh All")
    ap.add_argument("--inactivity", type=int, default=600, help="kill Excel after this many seconds with no progress")
    ap.add_argument("--macros-on", action="store_true", help="run with macros enabled (not prod-like)")
    ap.add_argument("--fast-combine", action="store_true", help="keep FastCombine as built (not prod-like)")
    ap.add_argument("--t3-background", action="store_true",
                    help="diagnostic only: set T3 BackgroundQuery on supported loaded connections; cannot certify release")
    a = ap.parse_args()
    import shutil
    src = Path(a.workbook).resolve()
    copy = src.with_name(src.stem + "_WORKFLOW_TEST" + src.suffix)
    expected, expected_src = find_expected(src, a.expected)
    manifest = json.loads(Path(expected_src).read_text(encoding="utf-8")) if expected_src else None
    prov = (manifest or {}).get("provenance") or {}
    ref = find_reference(src, a.python_reference, prov)
    identity_checks, identity = check_identity(src, manifest, expected_src, ref, explicit_reference=a.python_reference)
    try:
        order, retired = load_plan(expected_src)
    except Exception as exc:
        order, retired = A24_ORDER, CONNECTION_ONLY
        identity_checks.append({"check": "build manifest declares the six-load contract", "pass": False, "detail": str(exc), "section": "identity"})
    summary_expected = load_summary_expectations(expected_src)
    rep = {"tests": {}, "errors": [], "environment": {}}
    out_base = copy  # reports sit next to the copy (written even when identity stops the run)
    if not hard_failures(identity_checks):
        shutil.copy2(src, copy)
        if expected is not None:
            expected = {q: n for q, n in expected.items() if q in {item[0] for item in order}}
        cfg = {"summary": summary_expected, "order": order, "connection_only": retired, "copy": str(copy), "progress": str(copy) + ".progress.json",
               "result": str(copy) + ".workflow_raw.json", "pidfile": str(copy) + ".excel_pid", "table_budget": a.table_budget,
               "heartbeat": str(copy) + ".heartbeat.json", "t3_background": a.t3_background,
               "total_budget": a.total_budget, "macros_on": a.macros_on, "fast_combine": a.fast_combine}
        cfg_path = str(copy) + ".cfg.json"
        Path(cfg_path).write_text(json.dumps(cfg), encoding="utf-8")
        for f in (cfg["progress"], cfg["result"], cfg["pidfile"], cfg["heartbeat"]):
            Path(f).unlink(missing_ok=True)
        proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--_child", cfg_path])
        last, last_stage, last_t, stalled = "", "", time.monotonic(), ""
        refresh_started, refresh_finished = None, False
        last_heartbeat = ""
        stopped_reason = ""
        while proc.poll() is None:
            # Read main-thread checkpoints and heartbeat separately: a heartbeat cannot obscure
            # the exact COM operation the main thread may be blocked inside.
            try:
                cur = Path(cfg["progress"]).read_text(encoding="utf-8")
                if cur != last:
                    msg = json.loads(cur)
                    last, last_t = cur, time.monotonic()
                    last_stage = msg.get("stage", "")
                    refresh_started, refresh_finished = watchdog_refresh_message(
                        last_t, refresh_started, refresh_finished, msg)
                    print("FORGE workflow:", last_stage, msg.get("test", ""), msg.get("query", ""), flush=True)
            except (OSError, ValueError, TypeError):
                pass
            try:
                cur = Path(cfg["heartbeat"]).read_text(encoding="utf-8")
                if cur != last_heartbeat:
                    msg = json.loads(cur)
                    last_heartbeat = cur
                    # A stale or final heartbeat must not extend inactivity after completion.
                    if not refresh_finished:
                        last_t = time.monotonic()
                        refresh_started, refresh_finished = watchdog_refresh_message(
                            last_t, refresh_started, refresh_finished, msg)
                        print("FORGE T3 heartbeat:", msg.get("seconds"), "s; last main stage:", last_stage, flush=True)
            except (OSError, ValueError, TypeError):
                pass
            # If the main thread moved on before the one-second observer saw the final marker,
            # the persisted report can prove explicit completion. Never reset merely because a
            # different progress stage was observed.
            if refresh_started is not None and not refresh_finished and not last_stage.startswith("REFRESH_ALL"):
                try:
                    partial = json.loads(Path(cfg["result"]).read_text(encoding="utf-8"))
                    phase = (partial.get("tests") or {}).get(PHASES[2]) or {}
                    if phase.get("refresh_attempt_finished") is True:
                        refresh_started, refresh_finished = None, True
                except (OSError, ValueError, TypeError):
                    pass
            stopped_reason = timeout_reason(time.monotonic(), last_t, refresh_started, a.inactivity, a.total_budget)
            if stopped_reason:
                stalled = last or "no main-thread checkpoint"
                proc.kill()
                proc.wait(timeout=10)
                try:
                    pid = int(Path(cfg["pidfile"]).read_text(encoding="utf-8").strip())
                    subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
                except Exception:
                    pass
                break
            time.sleep(1)
        if Path(cfg["result"]).exists():
            rep = json.loads(Path(cfg["result"]).read_text(encoding="utf-8"))
        if stopped_reason:
            phase = (rep.get("tests") or {}).get(PHASES[2]) or {}
            if last_stage in ("QUIT", "DONE") and phase.get("complete") is True:
                rep.setdefault("notes", []).append("Excel hung while quitting after the tests finished; the tests themselves completed.")
            else:
                rep["errors"].append(f"{stopped_reason} at main checkpoint {stalled}; heartbeat {last_heartbeat or 'none'}")
        elif proc.returncode not in (0, None):
            rep["errors"].append(f"Excel child exited with code {proc.returncode}")
        snapshots = {}
        for label, f in (rep.pop("snapshot_files", None) or {}).items():
            try:
                snapshots[label] = json.loads(Path(f).read_text(encoding="utf-8"))
                Path(f).unlink(missing_ok=True)
            except Exception as exc:
                rep["errors"].append(f"snapshot {label} unreadable: {exc}")
        try:
            raw_reference = python_raw_reference(prov.get("input_dir"))
        except Exception as exc:
            raw_reference = f"{type(exc).__name__}: {exc}"[:300]
        evaluate(rep, manifest, ref, order, snapshots, raw_reference)
        try:
            rep["cf_expected"] = cf_expectation(ref)
        except Exception as exc:
            rep["cf_reference_error"] = f"conditional-formatting expectation unreadable: {exc}"
    else:
        rep.setdefault("notes", []).append("Identity checks failed: Excel was not started.")
    rep["identity_checks"], rep["identity"] = identity_checks, identity
    rep["expected_source"] = expected_src
    rep["build_input_safety"] = ((manifest or {}).get("metrics") or {}).get("input_safety")
    rep["exec_summary_expected"] = summary_expected
    rep["expected_counts"] = expected
    rep["python_reference"] = ref
    rep["coverage"] = coverage_for(prov.get("input_manifest_fingerprint"))
    rep["gate_schema"], rep["gate_script_sha256"] = GATE_SCHEMA, file_sha256(__file__)
    checks = verdict(rep, expected, a.table_budget, a.total_budget, order, retired, strict_phase=True)
    failed = hard_failures(checks)
    rep["verdict"] = "PASS" if checks and not failed else "FAIL"
    if a.t3_background:
        rep["diagnostic_only"] = True
        rep["diagnostic_workflow_healthy"] = bool(checks) and all(
            c["check"] == "T3 uses as-built synchronous refresh (background diagnostics cannot certify)" for c in failed)
    rep["companion_commit"] = promote_companion(manifest) if rep["verdict"] == "PASS" else {"status": "NOT_PROMOTED (gate did not pass)"}
    if rep["companion_commit"].get("status") == "FAILED":
        checks.append({"check": "Dev companion promoted after PASS", "pass": False, "detail": rep["companion_commit"].get("error", ""), "section": "companion"})
        failed = hard_failures(checks)
        rep["verdict"] = "FAIL"
    rep["checks"] = checks
    rep["hard_failures"] = hard_failures(checks)
    rep["advisory_failures"] = advisory_failures(checks)
    rep["workbook"] = str(src)
    Path(str(out_base) + ".workflow_gate.json").write_text(json.dumps(rep, indent=2, default=str), encoding="utf-8")
    lines = write_markdown(str(out_base) + ".workflow_gate.md", rep, checks, failed, expected, summary_expected, src)
    print("\n".join(lines[:5]))
    print("Report:", str(out_base) + ".workflow_gate.md")
    sys.exit(0 if rep["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
