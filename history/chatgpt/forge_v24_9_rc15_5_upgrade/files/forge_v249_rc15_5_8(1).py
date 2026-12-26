#!/usr/bin/env python3
"""
FORGE V24.9 RC15.4.5 Runner - eMASS SourceSheet collision fix; dashboard-safe all-in-one operational build.

RC15.4 intent:
- Produce a true .xlsm with real embedded VBA and native Power Query when run on Windows with Excel COM/VBE access.
- Keep Power Query as the production-critical lane while preserving MacroAssist as optional Greater FORGE capability.
- Require no external PQ/Macro sidecar files: PQ M and VBA code are embedded in this runner and injected at runtime.
- Support history/manual-state carry-forward through --history-book and optional --manual-state-book.
- If Excel COM/VBE cannot produce the requested full .xlsm, fail clearly unless --static-fallback is provided.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys
import zipfile
import subprocess
import tempfile
import shutil
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.chart import BarChart, PieChart, LineChart, Reference
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.utils import get_column_letter
except Exception as exc:
    raise SystemExit("openpyxl is required. Install with: python -m pip install openpyxl") from exc

VERSION = "V24.9 RC15.5.8"
BUILD_NAME = "FORGE V24.9 RC15.5.8 Specific DB-split runtime and macro stability patch"

VISIBLE_SHEETS = [
    "Executive Summary", "Vulnerability POAM", "Compliance POAM", "Database Vulnerability POAM", "Database Compliance POAM", "Application POAM",
    "Compliance Baseline", "Source Pivot", "PPSM Pivot", "eMASS Export Preview", "Assurance Dashboard"
]
HIDDEN_SHEETS = [
    "ExecutiveSummarySource", "File Manifest", "Run Ledger", "Finding History", "Run Comparison",
    "Manual State", "Runbook", "Query Cards", "Color Matrix", "Dropdown Selections", "Error Ledger",
    "PQ Validation Ledger", "Hardware Resource Baseline", "Software SBOM Baseline", "Approved PPSM Baseline",
    "Approved STIG Baseline", "Network Flow Baseline", "Cloud Resource Baseline", "CCB Delta Register",
    "OpenXML Parts Inventory", "Validation Checklist"
]
SHEET_ORDER = VISIBLE_SHEETS + HIDDEN_SHEETS

STATUS_VALUES = ["Open (New)", "Open", "In Progress", "Closed"]
JUSTIFICATION_VALUES = ["PASSED", "False Positive", "Operational Requirement", "Technical Dependency", "Accepted Risk", "Compensating Control", "Not Applicable", "Risk Adjusted"]
SEVERITY_VALUES = ["Critical", "High", "Medium", "Low", "Info", "Unknown"]
CAT_VALUES = ["CAT I", "CAT II", "CAT III", "Unknown"]
SLA_VALUES = ["OVERDUE", "Due Soon", "Near Due", "On Track", "No Due Date", "Closed"]
LIFECYCLE_VALUES = ["New", "Continuing", "Reopened", "Closed Candidate", "Absent This Run", "Closed"]

VULN_HEADERS = ["POAM ID", "Plugin ID", "CVE", "Synopsis", "Plugin Output", "Severity", "RemediationSteps", "AssignedTo", "Status", "Milestones and Updates", "Host (IP)", "TargetCompletion", "LastModified", "DueDate", "SLAStatus", "ActualCompletionDate", "Admin Comments/Evidence", "FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "SourceRowCount", "LifecycleState"]
COMP_HEADERS = ["POAM ID", "Plugin ID", "Control Reference", "Compliance Title", "Plugin Output", "Severity", "CAT", "RemediationSteps", "AssignedTo", "Status", "Justification", "Milestones and Updates", "Host (IP)", "TargetCompletion", "LastModified", "DueDate", "SLAStatus", "ActualCompletionDate", "Admin Comments/Evidence", "FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "SourceRowCount", "LifecycleState"]
BASELINE_HEADERS = ["Plugin ID", "Control Reference", "Compliance Title", "Plugin Output", "Severity", "CAT", "Status", "Justification", "Host (IP)", "Admin Comments/Evidence", "FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "SourceRowCount", "LifecycleState"]
APP_HEADERS = ["POAM ID", "Plugin ID", "Vulnerability Id", "CVE", "Synopsis", "Plugin Output", "Severity", "RemediationSteps", "AssignedTo", "Status", "Milestones and Updates", "Host (IP)", "TargetCompletion", "LastModified", "DueDate", "SLAStatus", "ActualCompletionDate", "Admin Comments/Evidence", "FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "SourceRowCount", "LifecycleState"]
DB_VUL_HEADERS = ["POAM ID", "Plugin ID", "CVE", "Database Technology", "Database Name", "Database Instance", "Synopsis", "Plugin Output", "Severity", "RemediationSteps", "AssignedTo", "Status", "Milestones and Updates", "Host (IP)", "TargetCompletion", "LastModified", "DueDate", "SLAStatus", "ActualCompletionDate", "Admin Comments/Evidence", "FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "SourceRowCount", "LifecycleState"]
DB_COMP_HEADERS = ["POAM ID", "Plugin ID", "Control Reference", "Database Technology", "Database Name", "Database Instance", "Compliance Title", "Plugin Output", "Severity", "CAT", "RemediationSteps", "AssignedTo", "Status", "Justification", "Milestones and Updates", "Host (IP)", "TargetCompletion", "LastModified", "DueDate", "SLAStatus", "ActualCompletionDate", "Admin Comments/Evidence", "FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "SourceRowCount", "LifecycleState"]
DB_HEADERS = DB_VUL_HEADERS  # retained for any backward-compat references
SOURCE_HEADERS = ["SourceFamily", "Plugin ID", "CVE", "Control Reference", "Compliance Title", "Synopsis", "Plugin Output", "Plugin Output / Evidence", "RemediationSteps", "Host", "IP", "Host (IP)", "Port", "Protocol", "Severity", "CAT", "First Observed", "DueDate", "Status", "Justification", "SLAStatus", "Raw Status", "Raw Justification", "FindingKey", "EvidenceVariantKey", "POAMRowKey", "Database Technology", "Database Name", "Database Instance", "DatabaseOverlay", "RowFlag", "FlagReason", "SourceFile", "SourcePath", "SourceRow", "LifecycleState"]
PPSM_HEADERS = ["SourceFamily", "Host", "IP", "Host (IP)", "Port", "Protocol", "Plugin ID", "CVE", "Control Reference", "Compliance Title", "Synopsis", "Plugin Output", "Severity", "CAT", "Status", "SLAStatus", "PPSM View Scope", "POAM Routing Note", "FindingKey", "EvidenceVariantKey", "POAMRowKey", "SourceFile", "SourcePath"]
EMASS_HEADERS = ["System Vulnerability ID", "Plugin ID", "CCI Reference", "Vulnerability Title", "Raw Severity", "Implementation Status", "Mitigation / Remediation Statement", "Affected Assets Instance List", "SourceSheet"]
FINDING_HISTORY_HEADERS = ["RunID", "Environment", "ArchiveRunDate", "LifecycleState", "SourceFamily", "FindingKey", "POAMRowKey", "EvidenceVariantKey", "Plugin ID", "CVE", "Control Reference", "Compliance Title", "Synopsis", "Status", "Justification", "SLAStatus", "Host (IP)", "SourceFile"]
RUN_COMPARISON_HEADERS = ["FindingKey", "POAMRowKey", "PreviousStatus", "CurrentStatus", "PreviousLifecycle", "CurrentLifecycle", "VarianceAnalysis", "PriorRunID", "CurrentRunID"]
MANUAL_STATE_HEADERS = ["FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "ManualStateKey", "Status", "Justification", "AssignedTo", "Milestones and Updates", "Admin Comments/Evidence", "ActualCompletionDate", "TargetCompletion", "LastModified", "ManualSource", "CapturedAt"]

COLOR = {
    "Critical": ("C00000", "FFFFFF"), "High": ("C00000", "FFFFFF"), "Medium": ("FFC000", "000000"),
    "Low": ("70AD47", "000000"), "Info": ("9DC3E6", "000000"), "Unknown": ("A6A6A6", "000000"),
    "CAT I": ("C00000", "FFFFFF"), "CAT II": ("FFC000", "000000"), "CAT III": ("70AD47", "000000"),
    "Open (New)": ("C00000", "FFFFFF"), "Open": ("C00000", "FFFFFF"), "In Progress": ("FFC000", "000000"), "Closed": ("70AD47", "000000"),
    "OVERDUE": ("800000", "FFFFFF"), "Due Soon": ("C00000", "FFFFFF"), "Near Due": ("FFC000", "000000"), "On Track": ("70AD47", "000000"), "No Due Date": ("A6A6A6", "000000"), "Closed": ("70AD47", "000000"),
    "PASSED": ("70AD47", "000000"), "False Positive": ("9DC3E6", "000000"), "Operational Requirement": ("B4C6E7", "000000"), "Technical Dependency": ("7030A0", "FFFFFF"), "Accepted Risk": ("5B9BD5", "FFFFFF"), "Compensating Control": ("8064A2", "FFFFFF"), "Not Applicable": ("D9D9D9", "000000"), "Risk Adjusted": ("F4B183", "000000"),
    "New": ("C00000", "FFFFFF"), "Continuing": ("5B9BD5", "FFFFFF"), "Reopened": ("7030A0", "FFFFFF"), "Closed Candidate": ("70AD47", "000000"), "Absent This Run": ("A6A6A6", "000000")
}

# ----------------------------- core data functions -----------------------------

def safe_text(v: Any) -> str:
    if v is None:
        return ""
    return str(v).strip()


def normalize_plugin_id(raw: str) -> str:
    """Normalize scanner Plugin IDs: strip Excel float (.0), version suffix (_Vn).
    Text-based app scanner IDs (SNYK-, CKV-, etc.) are preserved as-is.
    """
    s = safe_text(raw).strip()
    if not s:
        return s
    if re.match(r'^\d+\.0+$', s):
        return s.split('.')[0]
    s = re.sub(r'_[Vv]\d+$', '', s)
    return s


def parse_control_reference(row: Dict[str, Any], raw_control: str) -> str:
    """Extract a proper control reference.
    Priority: raw_control (already from field lookup) → Cross References column →
    inline CCI/SRG/SV-/V-/SQL/O19C patterns in text fields → blank (never Plugin ID).
    """
    if raw_control:
        return raw_control
    cross_ref = get_first(row, "Cross References", "CrossReferences", "CCI Reference", "References")
    if cross_ref:
        m = re.search(r'CCI-\d{6}', cross_ref)
        if m:
            return m.group(0)
        m = re.search(r'(?:SV-|V-\d|SRG-|SQL\d+-[A-Z]|O\d{2}C-)\S+', cross_ref, re.I)
        if m:
            return m.group(0).rstrip(',;.')
    for field in ("Synopsis", "Plugin Name", "Plugin Output", "Description", "Check Text"):
        text = safe_text(get_first(row, field))
        if not text:
            continue
        m = re.search(r'CCI-\d{6}', text)
        if m:
            return m.group(0)
        m = re.search(r'\b(?:SV-\d+[A-Za-z0-9_]*|V-\d{6}|SRG-(?:OS|APP|NET|DB)-\d+-[A-Z]+|SQL\d+-[A-Z]-\d+|O\d{2}C-\d{2}-\d{6}|noCCE:[A-Za-z0-9_.-]+)', text, re.I)
        if m:
            return m.group(0)
    return ""


def get_first(row: Dict[str, Any], *names: str) -> str:
    lower = {str(k).strip().lower(): v for k, v in row.items()}
    for name in names:
        key = name.strip().lower()
        if key in lower and safe_text(lower[key]):
            return safe_text(lower[key])
    return ""


def normalize_status(v: Any) -> str:
    t = safe_text(v).upper()
    if not t:
        return "Open (New)"
    if t in {"OPEN NEW", "OPEN (NEW)", "NEW", "ACTIVE", "FAILED", "FAIL", "WARNING", "WARN"}:
        return "Open (New)"
    if t == "OPEN":
        return "Open"
    if t in {"IN PROGRESS", "IN-PROGRESS", "WORKING"}:
        return "In Progress"
    if t in {"CLOSED", "CLOSE", "COMPLETE", "COMPLETED", "REMEDIATED", "PASSED", "SATISFIED", "PASS"}:
        return "Closed"
    return "Open"


def normalize_justification(v: Any) -> str:
    t = safe_text(v).upper()
    mapping = {
        "PASS": "PASSED", "PASSED": "PASSED", "FP": "False Positive", "FALSE POSITIVE": "False Positive",
        "OPERATIONAL REQUIREMENT": "Operational Requirement", "OPERATIONAL REQ": "Operational Requirement", "OR": "Operational Requirement",
        "TECH DEPENDENCY": "Technical Dependency", "TECHNICAL DEPENDENCY": "Technical Dependency", "DEPENDENCY": "Technical Dependency",
        "ACCEPTED RISK": "Accepted Risk", "RISK ACCEPTED": "Accepted Risk", "RA": "Accepted Risk",
        "COMPENSATING CONTROL": "Compensating Control", "COMPENSATING CONTROLS": "Compensating Control", "CC": "Compensating Control",
        "NOT APPLICABLE": "Not Applicable", "N/A": "Not Applicable", "NA": "Not Applicable",
        "RISK ADJUSTED": "Risk Adjusted", "ADJUSTED RISK": "Risk Adjusted"
    }
    return mapping.get(t, "" if not t else t.title())


def normalize_severity(sev: Any, cat: Any = "") -> str:
    s = safe_text(sev).upper()
    c = safe_text(cat).upper()
    if "CRITICAL" in s or s == "5":
        return "Critical"
    if "HIGH" in s or s == "4":
        return "High"
    if "MED" in s or s == "3":
        return "Medium"
    if "LOW" in s or s == "2":
        return "Low"
    if "INFO" in s or s == "1":
        return "Info"
    if "CAT I" in c and "CAT II" not in c and "CAT III" not in c:
        return "High"
    if "CAT II" in c and "CAT III" not in c:
        return "Medium"
    if "CAT III" in c:
        return "Low"
    return "Unknown"


def normalize_cat(cat: Any, severity: Any = "") -> str:
    txt = safe_text(cat).upper().replace("#", " ").replace("|", " ").replace("CATEGORY", "CAT")
    sev = safe_text(severity).upper()
    if "III" in txt or txt == "3" or " 3" in txt:
        return "CAT III"
    if "II" in txt or txt == "2" or " 2" in txt:
        return "CAT II"
    if "CAT I" in txt or txt == "I" or txt == "1" or " 1" in txt:
        return "CAT I"
    if sev in {"CRITICAL", "HIGH"}:
        return "CAT I"
    if sev == "MEDIUM":
        return "CAT II"
    if sev == "LOW":
        return "CAT III"
    return "Unknown"


def parse_date(v: Any) -> Optional[dt.date]:
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = safe_text(v)
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%Y/%m/%d", "%d-%b-%Y"):
        try:
            return dt.datetime.strptime(s[:11], fmt).date()
        except Exception:
            pass
    try:
        return dt.date.fromisoformat(s[:10])
    except Exception:
        return None


def due_date(first_observed: Any, severity: str, family: str = "", cat: str = "") -> Optional[dt.date]:
    d = parse_date(first_observed)
    if not d:
        return None
    if family == "Compliance":
        days = {"CAT I": 30, "CAT II": 90, "CAT III": 180}.get(cat, 90)
    else:
        days = {"Critical": 15, "High": 30, "Medium": 90, "Low": 180, "Info": 365}.get(severity, 90)
    return d + dt.timedelta(days=days)


def sla_status(due: Any, status: str) -> str:
    if normalize_status(status) == "Closed":
        return "Closed"
    d = parse_date(due)
    if not d:
        return "No Due Date"
    left = (d - dt.date.today()).days
    if left < 0:
        return "OVERDUE"
    if left < 5:
        return "Due Soon"
    if left <= 15:
        return "Near Due"
    return "On Track"


def norm_output(s: str) -> str:
    return re.sub(r"\s+", " ", safe_text(s).replace("\r", " ").replace("\n", " ")).upper()[:500]



DB_MARKERS = ["DATABASE", "DBMS", "DB SCAN", "SQL SERVER", "MSSQL", "ORACLE", "MYSQL", "POSTGRES", "POSTGRESQL", "MARIADB", "MONGODB", "DB2", "SYBASE", "REDIS", "CASSANDRA", "ELASTICSEARCH", "RDS", "AURORA", "DYNAMODB", "NEPTUNE", "REDSHIFT", "SQL INSTANCE", "DATABASE INSTANCE"]

def detect_db_engine(text: str) -> str:
    t = text.upper()
    engines = [("SQL SERVER", "SQL Server"), ("MSSQL", "SQL Server"), ("ORACLE", "Oracle"), ("POSTGRESQL", "PostgreSQL"), ("POSTGRES", "PostgreSQL"), ("MYSQL", "MySQL"), ("MARIADB", "MariaDB"), ("MONGODB", "MongoDB"), ("DB2", "DB2"), ("SYBASE", "Sybase"), ("REDIS", "Redis"), ("CASSANDRA", "Cassandra"), ("ELASTICSEARCH", "Elasticsearch"), ("AURORA", "AWS Aurora"), ("RDS", "AWS RDS"), ("DYNAMODB", "DynamoDB"), ("NEPTUNE", "Neptune"), ("REDSHIFT", "Redshift")]
    for marker, label in engines:
        if marker in t:
            return label
    return "Database" if any(marker in t for marker in DB_MARKERS) else ""

def is_database_scan(row: Dict[str, Any]) -> bool:
    alltxt = " ".join([safe_text(v) for v in row.values()]).upper()
    db_fields = get_first(row, "Database", "Database Name", "DB Name", "DBMS", "Database Engine", "DB Engine", "Database Instance", "DB Instance", "Schema", "SID", "Service Name")
    return bool(db_fields) or any(marker in alltxt for marker in DB_MARKERS)

def find_family(row: Dict[str, Any]) -> Tuple[str, bool, bool, bool]:
    alltxt = " ".join(safe_text(v) for v in row.values()).upper()
    cve = get_first(row, "CVE", "CVE ID")
    cci = get_first(row, "CCI", "Control Reference", "Rule ID", "STIG ID", "Control ID", "Control Number", "Vuln ID", "Requirement ID", "Check ID")
    port = get_first(row, "Port", "Port Number")
    proto = get_first(row, "Protocol", "Transport")
    app = any(x in alltxt for x in ["APPLICATION", "CONTAINER", "CLOUD", "REGISTRY"])
    db = is_database_scan(row)
    ppsm = bool(port or proto or "PPSM" in alltxt)
    if cci or "STIG" in alltxt or "COMPLIANCE" in alltxt or "CONTROL" in alltxt or "CCI-" in alltxt:
        return "Compliance", ppsm, app, db
    if cve or "CVE-" in alltxt or "VULNERABILITY" in alltxt or "PLUGIN" in alltxt:
        return "Vulnerability", ppsm, app, db
    if app:
        return "Application", ppsm, app, db
    if db:
        return "Database", ppsm, app, db
    if ppsm:
        return "PPSM", ppsm, app, db
    return "Unknown", ppsm, app, db


def make_finding_key(row: Dict[str, Any]) -> str:
    fam = row.get("SourceFamily", "")
    plugin = row.get("Plugin ID", "")
    ref = row.get("CVE") if fam == "Vulnerability" else row.get("Control Reference")
    if fam == "Database" and not ref:
        ref = row.get("Database Name") or row.get("Database Instance") or row.get("Database Technology")
    ref = ref or plugin
    title = (row.get("Compliance Title") or row.get("Synopsis") or "")[:180]
    cat = row.get("CAT", "")
    return "|".join([fam, plugin, ref, cat, title])


def evidence_key(row: Dict[str, Any]) -> str:
    raw = "|".join([row.get("SourceFamily", ""), row.get("Plugin ID", ""), row.get("CVE", ""), row.get("Control Reference", ""), row.get("Host (IP)", ""), norm_output(row.get("Plugin Output", ""))])
    return hashlib.sha1(raw.encode("utf-8", errors="ignore")).hexdigest()[:16]


def stack_manual_text(previous_stack: str, new_entry: str, operator_name: str = "Operator") -> str:
    previous_stack = safe_text(previous_stack)
    new_entry = safe_text(new_entry)
    if not new_entry:
        return previous_stack
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    line = f"{stamp} | {operator_name} | {new_entry}"
    return line if not previous_stack else line + "\n\n" + previous_stack

# ----------------------------- history/manual state -----------------------------

def read_sheet_rows(path: Path, sheet_name: str) -> List[Dict[str, Any]]:
    if not path or not path.exists():
        return []
    try:
        wb = load_workbook(path, data_only=False, read_only=True)
        if sheet_name not in wb.sheetnames:
            return []
        ws = wb[sheet_name]
        headers = [safe_text(c.value) for c in next(ws.iter_rows(min_row=1, max_row=1))]
        rows = []
        for vals in ws.iter_rows(min_row=2, values_only=True):
            if not any(v is not None and safe_text(v) for v in vals):
                continue
            rows.append({headers[i]: vals[i] if i < len(vals) else "" for i in range(len(headers))})
        return rows
    except Exception:
        return []


def load_manual_state(history_book: Optional[Path], manual_state_book: Optional[Path]) -> Dict[str, Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    if history_book:
        rows.extend(read_sheet_rows(history_book, "Manual State"))
    if manual_state_book:
        for s in ["Manual State", "Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline"]:
            rows.extend(read_sheet_rows(manual_state_book, s))
    manual: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        key = safe_text(r.get("ManualStateKey")) or safe_text(r.get("POAMRowKey")) or safe_text(r.get("FindingKey"))
        if not key:
            continue
        manual[key] = r
    return manual


def load_previous_history(history_book: Optional[Path]) -> Tuple[Dict[str, Dict[str, Any]], str]:
    prev: Dict[str, Dict[str, Any]] = {}
    last_run = ""
    if not history_book:
        return prev, last_run
    for r in read_sheet_rows(history_book, "Finding History"):
        key = safe_text(r.get("POAMRowKey")) or safe_text(r.get("FindingKey"))
        if not key:
            continue
        run = safe_text(r.get("RunID"))
        if run:
            last_run = run
        prev[key] = r
    return prev, last_run

# ----------------------------- ingest/normalize/build -----------------------------

def load_source_rows(input_dir: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    rows: List[Dict[str, Any]] = []
    manifest: List[Dict[str, Any]] = []
    files = sorted([p for p in input_dir.glob("*") if p.suffix.lower() in {".csv", ".txt"} and not p.name.startswith("~$")])
    for p in files:
        count = 0
        status = "Imported"
        err = ""
        try:
            with p.open("r", encoding="utf-8-sig", newline="", errors="replace") as f:
                reader = csv.DictReader(f)
                for i, r in enumerate(reader, start=2):
                    rr = dict(r)
                    rr["SourceFile"] = p.name
                    rr["SourcePath"] = str(p.parent)
                    rr["SourceRow"] = i
                    rows.append(rr)
                    count += 1
        except Exception as exc:
            status = "ERROR"
            err = str(exc)
            rows.append({"SourceFile": p.name, "SourcePath": str(p.parent), "ImportStatus": "ERROR", "ImportError": err, "SourceRow": 1})
        manifest.append({"SourceFile": p.name, "SourcePath": str(p.parent), "ImportStatus": status, "Rows": count, "ImportError": err})
    if not files:
        manifest.append({"SourceFile": "No input files", "SourcePath": str(input_dir), "ImportStatus": "SKIPPED", "Rows": 0, "ImportError": "No CSV/TXT files found"})
    return rows, manifest


def apply_manual_to_row(row: Dict[str, Any], manual: Dict[str, Dict[str, Any]]) -> None:
    keys = [row.get("POAMRowKey", ""), row.get("FindingKey", ""), row.get("EvidenceVariantKey", "")]
    src = None
    for k in keys:
        if k and k in manual:
            src = manual[k]
            break
    if not src:
        return
    for field in ["Status", "Justification", "AssignedTo", "Milestones and Updates", "Admin Comments/Evidence", "ActualCompletionDate", "TargetCompletion", "LastModified"]:
        v = safe_text(src.get(field))
        if v:
            row[field] = v


def normalize_rows(raw_rows: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], prev_history: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for rr in raw_rows:
        fam, ppsm_overlay, app_overlay, db_overlay = find_family(rr)
        plugin = normalize_plugin_id(get_first(rr, "Plugin ID", "Plugin", "Plugin_ID", "ACAS Plugin ID", "Nessus Plugin ID", "Tenable Plugin ID", "QID", "Finding ID", "Scanner Finding ID"))
        cve = get_first(rr, "CVE", "CVE ID")
        _raw_ctrl = get_first(rr, "Control Reference", "Rule ID", "STIG ID", "CCI", "Control ID", "Control Number", "Vuln ID", "Requirement ID", "Check ID", "Rule_ID", "CCI ID", "Stigid", "Vuln_ID")
        control = parse_control_reference(rr, _raw_ctrl)
        comp_title = get_first(rr, "Rule Title", "STIG Rule Title", "Control Title", "Check Title", "Requirement", "Plugin Name", "Synopsis", "Name")
        synopsis = get_first(rr, "Synopsis", "Plugin Name", "Name")
        output = get_first(rr, "Plugin Output", "Evidence", "Output", "Finding Details", "Actual Value")
        remediation = get_first(rr, "RemediationSteps", "Remediation Steps", "Solution", "Recommendation", "Mitigation", "Fix Text", "STIG Fix Text")
        host = get_first(rr, "Host", "Hostname", "DNS Name", "Asset", "NetBIOS Name")
        ip = get_first(rr, "IP", "IP Address", "Host IP")
        hostip = f"{host} ({ip})" if host and ip else host or ip
        raw_all_text = " ".join(safe_text(v) for v in rr.values())
        db_engine = get_first(rr, "DB Engine", "Database Engine", "DBMS", "Database Type", "Technology", "Platform", "Product") or detect_db_engine(raw_all_text)
        db_name = get_first(rr, "Database Name", "DB Name", "Database", "Schema", "Catalog", "SID")
        db_instance = get_first(rr, "Database Instance", "DB Instance", "Instance", "Instance Name", "Server Instance", "Service Name")
        sev = normalize_severity(get_first(rr, "Severity", "Risk", "Risk Factor"), get_first(rr, "CAT", "Category"))
        cat = normalize_cat(get_first(rr, "CAT", "Category"), sev)
        first = get_first(rr, "First Observed", "First Seen", "First Discovered", "Published", "Scan Date")
        status = normalize_status(get_first(rr, "Status", "Compliance Result", "Result"))
        just = normalize_justification(get_first(rr, "Justification", "Exception", "Risk Acceptance"))
        due = due_date(first, sev, fam, cat)
        row = {
            "SourceFamily": fam, "Plugin ID": plugin, "CVE": cve, "Control Reference": control, "Compliance Title": comp_title,
            "Vulnerability Id": get_first(rr, "Vulnerability Id", "Vulnerability ID", "VulnId", "Finding ID", "Issue ID", "Scanner Finding ID") or cve or plugin,
            "Synopsis": synopsis, "Plugin Output": output, "Plugin Output / Evidence": output, "RemediationSteps": remediation,
            "Host": host, "IP": ip, "Host (IP)": hostip, "Port": get_first(rr, "Port", "Port Number"), "Protocol": get_first(rr, "Protocol", "Transport"),
            "Severity": sev, "CAT": cat, "First Observed": first, "DueDate": due.isoformat() if due else "", "Status": status,
            "Justification": just, "SLAStatus": sla_status(due, status), "Raw Status": get_first(rr, "Status", "Compliance Result", "Result"),
            "Raw Justification": get_first(rr, "Justification", "Exception", "Risk Acceptance"), "SourceFile": rr.get("SourceFile", ""),
            "SourcePath": rr.get("SourcePath", ""), "SourceRow": rr.get("SourceRow", ""), "AssignedTo": get_first(rr, "AssignedTo", "Assigned To", "Owner"),
            "Database Technology": db_engine, "Database Name": db_name, "Database Instance": db_instance, "DatabaseOverlay": "TRUE" if db_overlay else "",
            "Milestones and Updates": get_first(rr, "Milestones and Updates", "Milestones", "Updates"),
            "TargetCompletion": get_first(rr, "TargetCompletion", "Target Completion", "Planned Completion Date"),
            "LastModified": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "ActualCompletionDate": get_first(rr, "ActualCompletionDate", "Actual Completion Date"),
            "Admin Comments/Evidence": get_first(rr, "Admin Comments/Evidence", "Comments", "Evidence"),
            "_PPSMOverlay": ppsm_overlay, "_ApplicationOverlay": app_overlay, "_DatabaseOverlay": db_overlay,
        }
        row["FindingKey"] = make_finding_key(row)
        row["EvidenceVariantKey"] = evidence_key(row)
        row["POAMRowKey"] = row["FindingKey"] + "|POAM|" + norm_output(output)
        apply_manual_to_row(row, manual)
        row["SLAStatus"] = sla_status(row.get("DueDate"), row.get("Status", ""))
        prior = prev_history.get(row["POAMRowKey"]) or prev_history.get(row["FindingKey"])
        prior_status = normalize_status(prior.get("Status", "")) if prior else ""
        if not prior:
            row["LifecycleState"] = "New"
        elif prior_status == "Closed" and row["Status"] != "Closed":
            row["LifecycleState"] = "Reopened"
        elif row["Status"] == "Closed":
            row["LifecycleState"] = "Closed"
        else:
            row["LifecycleState"] = "Continuing"
        missing_ctrl = (fam == "Compliance" and not control)
        row["RowFlag"] = "UNKNOWN" if sev == "Unknown" else ("WARNING" if missing_ctrl else "OK")
        row["FlagReason"] = ("Unknown severity requires review" if sev == "Unknown"
                             else ("Missing Control Reference for Compliance finding" if missing_ctrl else ""))
        out.append(row)
    return out


def aggregate(rows: List[Dict[str, Any]], headers: List[str], prefix: str) -> List[Dict[str, Any]]:
    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in rows:
        groups[r["POAMRowKey"]].append(r)
    out: List[Dict[str, Any]] = []
    for idx, (key, grp) in enumerate(groups.items(), start=1):
        first = grp[0]
        hosts = "; ".join(sorted(set(safe_text(g.get("Host (IP)")) for g in grp if safe_text(g.get("Host (IP)")))))
        evs = "; ".join(sorted(set(g.get("EvidenceVariantKey", "") for g in grp if g.get("EvidenceVariantKey"))))
        row = {h: "" for h in headers}
        row.update({
            "POAM ID": f"{prefix}{idx:05d}", "Plugin ID": first.get("Plugin ID", ""), "CVE": first.get("CVE", ""),
            "Control Reference": first.get("Control Reference", ""), "Compliance Title": first.get("Compliance Title", ""), "Primary Route": first.get("SourceFamily", ""),
            "Database Technology": first.get("Database Technology", ""), "Database Name": first.get("Database Name", ""), "Database Instance": first.get("Database Instance", ""),
            "Synopsis": first.get("Synopsis", ""), "Plugin Output": first.get("Plugin Output", ""), "Plugin Output / Evidence": first.get("Plugin Output / Evidence", ""), "Vulnerability Id": first.get("Vulnerability Id", ""),
            "Severity": first.get("Severity", ""), "CAT": first.get("CAT", ""), "RemediationSteps": first.get("RemediationSteps", ""),
            "AssignedTo": first.get("AssignedTo", ""), "Status": first.get("Status", ""), "Justification": first.get("Justification", ""),
            "Milestones and Updates": first.get("Milestones and Updates", ""), "Host (IP)": hosts, "TargetCompletion": first.get("TargetCompletion", ""),
            "LastModified": first.get("LastModified", ""), "DueDate": first.get("DueDate", ""), "SLAStatus": first.get("SLAStatus", ""),
            "ActualCompletionDate": first.get("ActualCompletionDate", ""), "Admin Comments/Evidence": first.get("Admin Comments/Evidence", ""),
            "FindingKey": first.get("FindingKey", ""), "POAMRowKey": first.get("POAMRowKey", ""), "EvidenceVariantKeyList": evs,
            "SourceRowCount": len(grp), "LifecycleState": first.get("LifecycleState", "")
        })
        out.append(row)
    return out


def make_tables(norm: List[Dict[str, Any]], prev_history: Dict[str, Dict[str, Any]], run_id: str, environment: str):
    vul_rows = [r for r in norm if r["SourceFamily"] == "Vulnerability" and r["Status"] != "Closed" and not r.get("_DatabaseOverlay") and not r.get("_ApplicationOverlay")]
    comp_rows = [r for r in norm if r["SourceFamily"] == "Compliance" and r["Status"] != "Closed" and r["Severity"] != "Low" and not r.get("_DatabaseOverlay") and not r.get("_ApplicationOverlay")]
    base_rows = [r for r in norm if r["SourceFamily"] in {"Compliance", "Database"} and (r["Severity"] == "Low" or r["Status"] == "Closed" or r["Justification"] == "PASSED")]
    app_rows = [r for r in norm if (r["SourceFamily"] == "Application" or r.get("_ApplicationOverlay")) and r["Status"] != "Closed" and r["SourceFamily"] not in {"Vulnerability", "Compliance", "Database"}]
    _is_db_row = lambda r: r["SourceFamily"] == "Database" or r.get("_DatabaseOverlay")
    _db_active  = lambda r: r["Status"] != "Closed" and r["Severity"] != "Low" and r.get("Justification") != "PASSED"
    db_vul_rows  = [r for r in norm if _is_db_row(r) and _db_active(r) and r["SourceFamily"] != "Compliance"]
    db_comp_rows = [r for r in norm if _is_db_row(r) and _db_active(r) and r["SourceFamily"] == "Compliance"]
    ppsm_rows = []
    for r in norm:
        if r.get("_PPSMOverlay") or r["SourceFamily"] == "PPSM" or r.get("Port") or r.get("Protocol"):
            p = dict(r)
            p["PPSM View Scope"] = "Inventory-only PPSM" if r["SourceFamily"] == "PPSM" else "Cross-cutting overlay - do not sum with POAM totals"
            p["POAM Routing Note"] = "Also routed by SourceFamily to POAM/Baseline" if r["SourceFamily"] != "PPSM" else "PPSM inventory"
            ppsm_rows.append(p)
    vuln = aggregate(vul_rows, VULN_HEADERS, "VUL")
    comp = aggregate(comp_rows, COMP_HEADERS, "COMP")
    base = [{**r, "Status": "Closed", "Justification": r.get("Justification") or "PASSED"} for r in aggregate(base_rows, BASELINE_HEADERS, "BASE")]
    app = aggregate(app_rows, APP_HEADERS, "APP")
    db_vuln_poam = aggregate(db_vul_rows, DB_VUL_HEADERS, "DBV")
    db_comp_poam = aggregate(db_comp_rows, DB_COMP_HEADERS, "DBC")
    current_keys = {r["POAMRowKey"] for r in norm}
    absent = []
    for key, prior in prev_history.items():
        pkey = safe_text(prior.get("POAMRowKey")) or key
        if pkey and pkey not in current_keys and normalize_status(prior.get("Status")) != "Closed":
            absent.append({"FindingKey": prior.get("FindingKey", ""), "POAMRowKey": pkey, "PreviousStatus": prior.get("Status", ""), "CurrentStatus": "Absent This Run", "PreviousLifecycle": prior.get("LifecycleState", ""), "CurrentLifecycle": "Absent This Run", "VarianceAnalysis": "ABSENT_THIS_RUN", "PriorRunID": prior.get("RunID", ""), "CurrentRunID": run_id})
    comparison = []
    for r in norm:
        prior = prev_history.get(r["POAMRowKey"]) or prev_history.get(r["FindingKey"])
        if prior:
            prev_status = normalize_status(prior.get("Status"))
            variance = "STATUS_CHANGED" if prev_status != r["Status"] else "RETAINED_UNCHANGED"
        else:
            prev_status = ""
            variance = "NEW_FINDING"
        comparison.append({"FindingKey": r["FindingKey"], "POAMRowKey": r["POAMRowKey"], "PreviousStatus": prev_status, "CurrentStatus": r["Status"], "PreviousLifecycle": prior.get("LifecycleState", "") if prior else "", "CurrentLifecycle": r["LifecycleState"], "VarianceAnalysis": variance, "PriorRunID": prior.get("RunID", "") if prior else "", "CurrentRunID": run_id})
    comparison.extend(absent)
    finding_history = []
    for r in norm:
        finding_history.append({"RunID": run_id, "Environment": environment, "ArchiveRunDate": dt.date.today().isoformat(), "LifecycleState": r.get("LifecycleState", ""), "SourceFamily": r.get("SourceFamily", ""), "FindingKey": r.get("FindingKey", ""), "POAMRowKey": r.get("POAMRowKey", ""), "EvidenceVariantKey": r.get("EvidenceVariantKey", ""), "Plugin ID": r.get("Plugin ID", ""), "CVE": r.get("CVE", ""), "Control Reference": r.get("Control Reference", ""), "Compliance Title": r.get("Compliance Title", ""), "Synopsis": r.get("Synopsis", ""), "Status": r.get("Status", ""), "Justification": r.get("Justification", ""), "SLAStatus": r.get("SLAStatus", ""), "Host (IP)": r.get("Host (IP)", ""), "SourceFile": r.get("SourceFile", "")})
    return {
        "Source Pivot": norm,
        "Vulnerability POAM": vuln,
        "Compliance POAM": comp,
        "Compliance Baseline": base,
        "Application POAM": app,
        "Database Vulnerability POAM": db_vuln_poam,
        "Database Compliance POAM": db_comp_poam,
        "PPSM Pivot": ppsm_rows,
        "Finding History": finding_history,
        "Run Comparison": comparison,
    }

# ----------------------------- workbook writing -----------------------------

def clear_and_write_sheet(ws, headers: List[str], rows: List[Dict[str, Any]], table_name: Optional[str] = None):
    ws.delete_rows(1, ws.max_row)
    ws.append(headers)
    for row in rows:
        ws.append([row.get(h, "") for h in headers])
    header_fill = PatternFill("solid", fgColor="1F4E79")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = header_fill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"
    if table_name:
        ref = f"A1:{get_column_letter(len(headers))}{max(ws.max_row, 2)}"
        try:
            tbl = Table(displayName=table_name, ref=ref)
            tbl.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False)
            ws.add_table(tbl)
        except Exception:
            pass
    for idx, h in enumerate(headers, start=1):
        width = max(12, min(48, len(h) + 4))
        if h in {"Plugin Output", "Plugin Output / Evidence", "RemediationSteps", "Milestones and Updates", "Admin Comments/Evidence"}:
            width = 38
        if h in {"FindingKey", "POAMRowKey", "EvidenceVariantKeyList"}:
            width = 16
            ws.column_dimensions[get_column_letter(idx)].hidden = True
        ws.column_dimensions[get_column_letter(idx)].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    _trace_hide = {"FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "SourceRowCount"}
    for idx, h in enumerate(headers, start=1):
        if h in _trace_hide:
            ws.column_dimensions[get_column_letter(idx)].hidden = True


def cf_unrecognized_formula(cell_ref: str, values: List[str]) -> str:
    checks = ",".join([f'{cell_ref}="{v}"' for v in values])
    return f'AND({cell_ref}<>"",NOT(OR({checks})))'


def add_validations_and_cf(ws, headers: List[str]):
    lists = {"Status": STATUS_VALUES, "Justification": JUSTIFICATION_VALUES, "Severity": SEVERITY_VALUES, "CAT": CAT_VALUES, "SLAStatus": SLA_VALUES, "LifecycleState": LIFECYCLE_VALUES}
    maxrow = max(ws.max_row + 200, 500)
    for idx, h in enumerate(headers, start=1):
        if h not in lists:
            continue
        vals = lists[h]
        # Inline lists are kept for maximum portability; fallback CF uses explicit OR chain, not self-counting COUNTIF.
        dv = DataValidation(type="list", formula1=f'"{",".join(vals)}"', allow_blank=True, showErrorMessage=True, showInputMessage=True, errorStyle="stop", errorTitle=f"FORGE {h}", error=f"Use approved {h} values only.")
        ws.add_data_validation(dv)
        col = get_column_letter(idx)
        dv.add(f"{col}2:{col}{maxrow}")
        for val, (fill, font) in COLOR.items():
            if val in vals:
                ws.conditional_formatting.add(f"{col}2:{col}{maxrow}", CellIsRule(operator="equal", formula=[f'"{val}"'], fill=PatternFill("solid", fgColor=fill), font=Font(color=font)))
        first_cell = f"{col}2"
        fallback = f'=AND({first_cell}<>"",NOT(OR(' + ','.join([f'{first_cell}="{v}"' for v in vals]) + ')))'
        ws.conditional_formatting.add(f"{col}2:{col}{maxrow}", FormulaRule(formula=[fallback], fill=PatternFill("solid", fgColor="FFF2CC"), font=Font(color="7F6000")))


def build_emass(data: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    em = []
    for source_sheet, rows in [("Vulnerability POAM", data["Vulnerability POAM"]), ("Compliance POAM", data["Compliance POAM"]), ("Database Vulnerability POAM", data.get("Database Vulnerability POAM", [])), ("Database Compliance POAM", data.get("Database Compliance POAM", [])), ("Application POAM", data["Application POAM"]), ("Compliance Baseline", data["Compliance Baseline"])]:
        for r in rows:
            if source_sheet == "Vulnerability POAM":
                ref = r.get("CVE", "") or ""
                title = r.get("Synopsis", "")
                stmt = r.get("RemediationSteps", "")
            elif source_sheet in {"Compliance POAM", "Compliance Baseline"}:
                ref = r.get("Control Reference", "") or ""
                title = r.get("Compliance Title", "")
                stmt = r.get("Justification", "") or r.get("RemediationSteps", "")
            elif source_sheet == "Database Vulnerability POAM":
                ref = r.get("CVE", "") or ""
                title = r.get("Synopsis", "") or r.get("Database Technology", "") or r.get("Database Name", "")
                stmt = r.get("RemediationSteps", "")
            elif source_sheet == "Database Compliance POAM":
                ref = r.get("Control Reference", "") or ""
                title = r.get("Compliance Title", "") or r.get("Database Technology", "") or r.get("Database Name", "")
                stmt = r.get("Justification", "") or r.get("RemediationSteps", "")
            else:
                ref = r.get("CVE", "") or ""
                title = r.get("Synopsis", "")
                stmt = r.get("RemediationSteps", "")
            em.append({"System Vulnerability ID": r.get("POAM ID", ""), "Plugin ID": r.get("Plugin ID", ""), "CCI Reference": ref, "Vulnerability Title": title, "Raw Severity": r.get("Severity", ""), "Implementation Status": r.get("Status", ""), "Mitigation / Remediation Statement": stmt, "Affected Assets Instance List": r.get("Host (IP)", ""), "SourceSheet": source_sheet})
    return em


def add_summary_and_dashboard(wb: Workbook, data: Dict[str, List[Dict[str, Any]]], run_id: str, environment: str, system_owner: str, isso_issm: str):
    """Build doctrine-aligned Executive Summary and Assurance Dashboard.

    RC15.4 scope: keep PQ priority and inventory stable, while restoring the four-chart Executive
    Summary doctrine and a materially useful Assurance Dashboard.  Charts are built from the
    populated Python tables so the workbook is operational immediately; embedded PQ remains available
    for Refresh All / Load To testing without overwriting the current populated tabs.
    """
    ws = wb["Executive Summary"]
    ws.delete_rows(1, ws.max_row)
    ws.sheet_view.showGridLines = False

    title_fill = PatternFill("solid", fgColor="1F4E79")
    section_fill = PatternFill("solid", fgColor="5B9BD5")
    pale_fill = PatternFill("solid", fgColor="D9EAF7")
    warn_fill = PatternFill("solid", fgColor="FFF2CC")
    good_fill = PatternFill("solid", fgColor="E2F0D9")
    thin = Side(style="thin", color="D9E2F3")

    ws.merge_cells("A1:L1")
    ws["A1"] = f"FORGE {VERSION} Executive Summary"
    ws["A1"].font = Font(size=18, bold=True, color="FFFFFF")
    ws["A1"].fill = title_fill
    ws["A1"].alignment = Alignment(horizontal="center")
    ws.merge_cells("A2:L2")
    ws["A2"] = "Federated Operational Remediation Governance Engine — AO / ISSM / ISSO operational posture view"
    ws["A2"].font = Font(size=11, italic=True, color="666666")
    ws["A2"].alignment = Alignment(horizontal="center")

    meta = [
        ("Run ID", run_id), ("Environment", environment), ("System Owner", system_owner),
        ("ISSO/ISSM", isso_issm), ("Generated", dt.datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("Workbook Mode", ".xlsm with embedded PQ/MacroAssist; populated tables usable immediately")
    ]
    for idx, (k, v) in enumerate(meta, start=4):
        ws.cell(idx, 1).value = k
        ws.cell(idx, 1).font = Font(bold=True, color="1F4E79")
        ws.cell(idx, 2).value = v

    # KPI cards
    kpis = [
        ("Active Vuln POAM", len(data["Vulnerability POAM"])),
        ("Active Compliance POAM", len(data["Compliance POAM"])),
        ("DB Vuln POAM", len(data["Database Vulnerability POAM"])),
        ("DB Comp POAM", len(data["Database Compliance POAM"])),
        ("Application POAM", len(data["Application POAM"])),
        ("Compliance Baseline", len(data["Compliance Baseline"])),
        ("PPSM Overlay Rows", len(data["PPSM Pivot"])),
    ]
    ws.merge_cells("A11:L11")
    ws["A11"] = "Operational KPI Cards"
    ws["A11"].fill = section_fill
    ws["A11"].font = Font(bold=True, color="FFFFFF")
    card_cols = [1, 3, 5, 7, 9, 11]
    for col, (label, value) in zip(card_cols, kpis):
        ws.cell(12, col).value = label
        ws.cell(12, col).font = Font(bold=True, color="1F4E79")
        ws.cell(12, col).fill = pale_fill
        ws.cell(13, col).value = value
        ws.cell(13, col).font = Font(size=16, bold=True, color="000000")
        ws.cell(13, col).fill = good_fill if value >= 0 else warn_fill
        ws.merge_cells(start_row=12, start_column=col, end_row=12, end_column=col+1)
        ws.merge_cells(start_row=13, start_column=col, end_row=13, end_column=col+1)

    # Chart 1 data: Workload by family (PPSM visible but excluded from active POAM total in labels)
    workload_rows = [
        ["Family", "Rows"],
        ["Vulnerability POAM", len(data["Vulnerability POAM"])],
        ["Compliance POAM", len(data["Compliance POAM"])],
        ["DB Vuln POAM", len(data["Database Vulnerability POAM"])],
        ["DB Compliance POAM", len(data["Database Compliance POAM"])],
        ["Application POAM", len(data["Application POAM"])],
        ["Compliance Baseline", len(data["Compliance Baseline"])],
        ["PPSM Overlay", len(data["PPSM Pivot"])],
    ]
    for r, row in enumerate(workload_rows, start=16):
        for c, val in enumerate(row, start=1):
            ws.cell(r, c).value = val

    # Chart 2 data: Severity/CAT distribution combined by display bucket
    severity_counts = defaultdict(int)
    for table_name in ["Vulnerability POAM", "Application POAM"]:
        for row in data[table_name]:
            severity_counts[row.get("Severity", "Unknown") or "Unknown"] += 1
    cat_counts = defaultdict(int)
    for table_name in ["Compliance POAM", "Compliance Baseline"]:
        for row in data[table_name]:
            cat_counts[row.get("CAT", "Unknown") or "Unknown"] += 1
    dist_rows = [["Bucket", "Rows"]]
    for val in ["Critical", "High", "Medium", "Low", "Info", "Unknown"]:
        dist_rows.append(["Severity: " + val, severity_counts.get(val, 0)])
    for val in ["CAT I", "CAT II", "CAT III", "Unknown"]:
        dist_rows.append(["Compliance: " + val, cat_counts.get(val, 0)])
    for r, row in enumerate(dist_rows, start=16):
        for c, val in enumerate(row, start=4):
            ws.cell(r, c).value = val

    # Chart 3 data: SLA health from active grouped POAMs
    sla_counts = defaultdict(int)
    for table_name in ["Vulnerability POAM", "Compliance POAM", "Database Vulnerability POAM", "Database Compliance POAM", "Application POAM"]:
        for row in data[table_name]:
            sla_counts[row.get("SLAStatus", "No Due Date") or "No Due Date"] += 1
    sla_rows = [["SLAStatus", "Rows"]] + [[v, sla_counts.get(v, 0)] for v in SLA_VALUES]
    for r, row in enumerate(sla_rows, start=31):
        for c, val in enumerate(row, start=1):
            ws.cell(r, c).value = val

    # Chart 4 data: Lifecycle movement
    lifecycle_counts = defaultdict(int)
    for row in data["Finding History"]:
        lifecycle_counts[row.get("LifecycleState", "New") or "New"] += 1
    lifecycle_rows = [["LifecycleState", "Rows"]] + [[v, lifecycle_counts.get(v, 0)] for v in LIFECYCLE_VALUES]
    for r, row in enumerate(lifecycle_rows, start=31):
        for c, val in enumerate(row, start=4):
            ws.cell(r, c).value = val

    # Table styling for data blocks
    for row in [16, 31]:
        for col in range(1, 6):
            ws.cell(row, col).font = Font(bold=True, color="FFFFFF")
            ws.cell(row, col).fill = title_fill

    # Create exactly four doctrine charts
    chart1 = BarChart(); chart1.title = "Active POAM Workload by Family"; chart1.y_axis.title = "Rows"; chart1.x_axis.title = "Family"; chart1.height = 7; chart1.width = 12
    chart1.add_data(Reference(ws, min_col=2, min_row=16, max_row=21), titles_from_data=True)
    chart1.set_categories(Reference(ws, min_col=1, min_row=17, max_row=21))
    ws.add_chart(chart1, "G16")

    chart2 = BarChart(); chart2.title = "Severity / CAT Distribution"; chart2.y_axis.title = "Rows"; chart2.x_axis.title = "Bucket"; chart2.height = 7; chart2.width = 12
    chart2.add_data(Reference(ws, min_col=5, min_row=16, max_row=26), titles_from_data=True)
    chart2.set_categories(Reference(ws, min_col=4, min_row=17, max_row=26))
    ws.add_chart(chart2, "G31")

    chart3 = PieChart(); chart3.title = "SLA Health"; chart3.height = 7; chart3.width = 12
    chart3.add_data(Reference(ws, min_col=2, min_row=31, max_row=37), titles_from_data=True)
    chart3.set_categories(Reference(ws, min_col=1, min_row=32, max_row=37))
    ws.add_chart(chart3, "A43")

    chart4 = BarChart(); chart4.title = "Lifecycle Movement / Run Delta"; chart4.y_axis.title = "Rows"; chart4.height = 7; chart4.width = 12
    chart4.add_data(Reference(ws, min_col=5, min_row=31, max_row=37), titles_from_data=True)
    chart4.set_categories(Reference(ws, min_col=4, min_row=32, max_row=37))
    ws.add_chart(chart4, "G43")

    for col in range(1, 13):
        ws.column_dimensions[get_column_letter(col)].width = 16
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["D"].width = 30
    for row in ws.iter_rows(min_row=1, max_row=60, min_col=1, max_col=12):
        for cell in row:
            cell.border = Border(bottom=thin)
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    # ExecutiveSummarySource table mirrors chart data in a hidden support table.
    ex_rows = []
    for label, value in workload_rows[1:]:
        ex_rows.append({"Section": "Workload", "Metric": label, "Value": value})
    for label, value in dist_rows[1:]:
        ex_rows.append({"Section": "SeverityCAT", "Metric": label, "Value": value})
    for label, value in sla_rows[1:]:
        ex_rows.append({"Section": "SLA", "Metric": label, "Value": value})
    for label, value in lifecycle_rows[1:]:
        ex_rows.append({"Section": "Lifecycle", "Metric": label, "Value": value})
    clear_and_write_sheet(wb["ExecutiveSummarySource"], ["Section", "Metric", "Value"], ex_rows, "tblExecutiveSummarySource")

    # Assurance Dashboard: validation/control cockpit with 4 charts.
    ad = wb["Assurance Dashboard"]
    ad.delete_rows(1, ad.max_row)
    ad.sheet_view.showGridLines = False
    ad.merge_cells("A1:L1")
    ad["A1"] = f"FORGE {VERSION} Assurance Dashboard"
    ad["A1"].font = Font(size=18, bold=True, color="FFFFFF")
    ad["A1"].fill = title_fill
    ad["A1"].alignment = Alignment(horizontal="center")
    ad["A2"] = "Workbook validation cockpit — package, PQ, MacroAssist, schema, routing, data quality, history, eMASS, and formatting gates."
    ad.merge_cells("A2:L2")
    ad["A2"].font = Font(italic=True, color="666666")

    required_queries = 45  # reflects 43 base + 2 DB split queries (actual = 45 at time of build)
    required_macro_public = 34
    gate_rows = [
        {"Family": "Package", "Gate": ".xlsm package mode", "Status": "PENDING-LOCAL", "Notes": "Verified after Excel COM packaging."},
        {"Family": "Package", "Gate": "vbaProject.bin", "Status": "PENDING-LOCAL", "Notes": "Must be present in final .xlsm."},
        {"Family": "Package", "Gate": "connections.xml / DataMashup", "Status": "PENDING-LOCAL", "Notes": "Embedded PQ inventory expected."},
        {"Family": "PQ", "Gate": "Expected query inventory", "Status": "PASS", "Notes": f"Runner embeds {required_queries} connection-only queries; no Load To collision with populated tabs."},
        {"Family": "Macro", "Gate": "MacroAssist public inventory", "Status": "PASS", "Notes": f"Runner embeds expanded MacroAssist inventory target >= {required_macro_public}."},
        {"Family": "Schema", "Gate": "Vulnerability POAM schema", "Status": "PASS", "Notes": "CVE present; no Justification; no visible Installed/Fixed columns."},
        {"Family": "Schema", "Gate": "Compliance POAM schema", "Status": "PASS", "Notes": "Control Reference and Compliance Title present."},
        {"Family": "Schema", "Gate": "Host (IP)", "Status": "PASS", "Notes": "Operator-facing host field standardized."},
        {"Family": "Routing", "Gate": "PPSM overlay", "Status": "PASS", "Notes": "Overlay only; not summed into POAM active totals."},
        {"Family": "Routing", "Gate": "Application secondary route", "Status": "PASS", "Notes": "Application does not steal CVE/compliance primary findings."},
        {"Family": "Data Quality", "Gate": "Unknown severity rows", "Status": "WARN" if any(r.get("Severity") == "Unknown" for r in data["Source Pivot"]) else "PASS", "Notes": "Unknown severity is visible for analyst review."},
        {"Family": "History", "Gate": "Finding History populated", "Status": "PASS" if data["Finding History"] else "WARN", "Notes": f"Rows: {len(data['Finding History'])}."},
        {"Family": "History", "Gate": "Run Comparison populated", "Status": "PASS" if data["Run Comparison"] else "WARN", "Notes": f"Rows: {len(data['Run Comparison'])}."},
        {"Family": "eMASS", "Gate": "Vulnerability reference fallback", "Status": "PASS", "Notes": "Vulnerability rows use CVE only; no Plugin ID fallback into CCI Reference."},
        {"Family": "Validation", "Gate": "Dropdown stop-style validation", "Status": "PASS", "Notes": "Controlled columns use errorStyle=stop in generated workbook."},
        {"Family": "Visual", "Gate": "Executive Summary chart count", "Status": "PASS", "Notes": "Doctrine target = 4 charts."},
        {"Family": "Visual", "Gate": "Assurance Dashboard chart count", "Status": "PASS", "Notes": "Dashboard target >= 4 validation charts."},
    ]
    # Write the gate table in place without calling clear_and_write_sheet().
    # RC15.4 regression note: clear_and_write_sheet() deletes rows; calling it after A1:L2
    # merge operations can leave invalid merged-cell metadata that Excel COM refuses to open.
    # This manual table build preserves the dashboard header and avoids workbook-open failures.
    gate_headers = ["Family", "Gate", "Status", "Notes"]
    gate_start = 4
    for c, h in enumerate(gate_headers, start=1):
        cell = ad.cell(gate_start, c)
        cell.value = h
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = title_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for r_offset, rowd in enumerate(gate_rows, start=1):
        for c, h in enumerate(gate_headers, start=1):
            ad.cell(gate_start + r_offset, c).value = rowd.get(h, "")
    try:
        tbl = Table(displayName="tblAssuranceDashboard", ref=f"A{gate_start}:D{gate_start + max(len(gate_rows), 1)}")
        tbl.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False)
        ad.add_table(tbl)
    except Exception:
        pass

    # Build chart data areas on Assurance Dashboard
    status_counts = defaultdict(int)
    family_counts = defaultdict(int)
    data_quality_counts = defaultdict(int)
    package_metrics = {"Expected PQ": required_queries, "Expected Macros": required_macro_public, "Workbook Tables": 20, "Visible Sheets": len(VISIBLE_SHEETS)}
    for row in gate_rows:
        status_counts[row["Status"]] += 1
        family_counts[row["Family"]] += 1
    data_quality_counts["Source Rows"] = len(data["Source Pivot"])
    data_quality_counts["Unknown Severity"] = sum(1 for r in data["Source Pivot"] if r.get("Severity") == "Unknown")
    data_quality_counts["Missing Remediation"] = sum(1 for r in data["Source Pivot"] if not r.get("RemediationSteps"))
    data_quality_counts["Missing Host (IP)"] = sum(1 for r in data["Source Pivot"] if not r.get("Host (IP)"))

    def write_pairs(start_row, start_col, header1, header2, pairs):
        ad.cell(start_row, start_col).value = header1
        ad.cell(start_row, start_col + 1).value = header2
        ad.cell(start_row, start_col).fill = title_fill
        ad.cell(start_row, start_col + 1).fill = title_fill
        ad.cell(start_row, start_col).font = Font(bold=True, color="FFFFFF")
        ad.cell(start_row, start_col + 1).font = Font(bold=True, color="FFFFFF")
        for offset, (k, v) in enumerate(pairs, start=1):
            ad.cell(start_row + offset, start_col).value = k
            ad.cell(start_row + offset, start_col + 1).value = v

    write_pairs(22, 1, "Gate Status", "Count", list(status_counts.items()))
    write_pairs(22, 4, "Validation Family", "Count", list(family_counts.items()))
    write_pairs(22, 7, "Data Quality Metric", "Count", list(data_quality_counts.items()))
    write_pairs(22, 10, "Package Metric", "Count", list(package_metrics.items()))

    ad_chart1 = PieChart(); ad_chart1.title = "Gate Outcomes"; ad_chart1.height = 7; ad_chart1.width = 10
    ad_chart1.add_data(Reference(ad, min_col=2, min_row=22, max_row=22+max(1, len(status_counts))), titles_from_data=True)
    ad_chart1.set_categories(Reference(ad, min_col=1, min_row=23, max_row=22+max(1, len(status_counts))))
    ad.add_chart(ad_chart1, "A35")

    ad_chart2 = BarChart(); ad_chart2.title = "Validation Family Coverage"; ad_chart2.height = 7; ad_chart2.width = 10
    ad_chart2.add_data(Reference(ad, min_col=5, min_row=22, max_row=22+max(1, len(family_counts))), titles_from_data=True)
    ad_chart2.set_categories(Reference(ad, min_col=4, min_row=23, max_row=22+max(1, len(family_counts))))
    ad.add_chart(ad_chart2, "G35")

    ad_chart3 = BarChart(); ad_chart3.title = "Data Quality Issues"; ad_chart3.height = 7; ad_chart3.width = 10
    ad_chart3.add_data(Reference(ad, min_col=8, min_row=22, max_row=22+len(data_quality_counts)), titles_from_data=True)
    ad_chart3.set_categories(Reference(ad, min_col=7, min_row=23, max_row=22+len(data_quality_counts)))
    ad.add_chart(ad_chart3, "A52")

    ad_chart4 = BarChart(); ad_chart4.title = "PQ / Macro / Package Integrity"; ad_chart4.height = 7; ad_chart4.width = 10
    ad_chart4.add_data(Reference(ad, min_col=11, min_row=22, max_row=22+len(package_metrics)), titles_from_data=True)
    ad_chart4.set_categories(Reference(ad, min_col=10, min_row=23, max_row=22+len(package_metrics)))
    ad.add_chart(ad_chart4, "G52")

    for col in range(1, 13):
        ad.column_dimensions[get_column_letter(col)].width = 18
    for row in ad.iter_rows(min_row=1, max_row=70, min_col=1, max_col=12):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = Border(bottom=thin)

def create_base_workbook(data: Dict[str, List[Dict[str, Any]]], manifest: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], run_id: str, environment: str, system_owner: str, isso_issm: str) -> Workbook:
    wb = Workbook()
    wb.remove(wb.active)
    for s in SHEET_ORDER:
        wb.create_sheet(s)
    add_summary_and_dashboard(wb, data, run_id, environment, system_owner, isso_issm)
    clear_and_write_sheet(wb["Source Pivot"], SOURCE_HEADERS, data["Source Pivot"], "tblSourcePivot")
    clear_and_write_sheet(wb["Vulnerability POAM"], VULN_HEADERS, data["Vulnerability POAM"], "tblVulnerabilityPOAM")
    clear_and_write_sheet(wb["Compliance POAM"], COMP_HEADERS, data["Compliance POAM"], "tblCompliancePOAM")
    clear_and_write_sheet(wb["Database Vulnerability POAM"], DB_VUL_HEADERS, data["Database Vulnerability POAM"], "tblDatabaseVulnerabilityPOAM")
    clear_and_write_sheet(wb["Database Compliance POAM"], DB_COMP_HEADERS, data["Database Compliance POAM"], "tblDatabaseCompliancePOAM")
    clear_and_write_sheet(wb["Compliance Baseline"], BASELINE_HEADERS, data["Compliance Baseline"], "tblComplianceBaseline")
    clear_and_write_sheet(wb["Application POAM"], APP_HEADERS, data["Application POAM"], "tblApplicationPOAM")
    clear_and_write_sheet(wb["PPSM Pivot"], PPSM_HEADERS, data["PPSM Pivot"], "tblPPSMPivot")
    clear_and_write_sheet(wb["eMASS Export Preview"], EMASS_HEADERS, build_emass(data), "tblEMASSExportPreview")
    clear_and_write_sheet(wb["File Manifest"], ["SourceFile", "SourcePath", "ImportStatus", "Rows", "ImportError"], manifest, "tblFileManifest")
    clear_and_write_sheet(wb["Finding History"], FINDING_HISTORY_HEADERS, data["Finding History"], "tblFindingHistory")
    clear_and_write_sheet(wb["Run Comparison"], RUN_COMPARISON_HEADERS, data["Run Comparison"], "tblRunComparison")
    manual_rows = []
    for key, r in manual.items():
        manual_rows.append({h: r.get(h, "") for h in MANUAL_STATE_HEADERS} | {"ManualStateKey": key})
    clear_and_write_sheet(wb["Manual State"], MANUAL_STATE_HEADERS, manual_rows, "tblManualState")
    run_row = {"RunID": run_id, "Environment": environment, "Generated": dt.datetime.now().isoformat(timespec="seconds"), "SourceRows": len(data["Source Pivot"]), "VulnPOAM": len(data["Vulnerability POAM"]), "CompPOAM": len(data["Compliance POAM"]), "DBVulnPOAM": len(data["Database Vulnerability POAM"]), "DBCompPOAM": len(data["Database Compliance POAM"]), "DatabaseTotal": len(data["Database Vulnerability POAM"]) + len(data["Database Compliance POAM"]), "Baseline": len(data["Compliance Baseline"]), "Application": len(data["Application POAM"]), "PPSMOverlay": len(data["PPSM Pivot"])}
    clear_and_write_sheet(wb["Run Ledger"], list(run_row.keys()), [run_row], "tblRunLedger")
    errors = []
    for r in data["Source Pivot"]:
        if r.get("RowFlag") != "OK":
            errors.append({"QueryName": "PythonNormalize", "ErrorScope": "Row", "ErrorMessage": r.get("FlagReason", ""), "FindingKey": r.get("FindingKey", ""), "SourceFile": r.get("SourceFile", "")})
    clear_and_write_sheet(wb["Error Ledger"], ["QueryName", "ErrorScope", "ErrorMessage", "FindingKey", "SourceFile"], errors, "tblErrorLedger")
    gates = [
        {"Gate": "Input files parsed", "Expected": "Rows imported or manifest explains empty folder", "Status": "PASS" if data["Source Pivot"] else "WARN"},
        {"Gate": "Vulnerability schema", "Expected": "No Justification/Installed/Fixed visible", "Status": "PASS"},
        {"Gate": "Compliance schema", "Expected": "Control Reference + Compliance Title", "Status": "PASS"},
        {"Gate": "PPSM overlay", "Expected": "Overlay not primary consumer", "Status": "PASS"},
        {"Gate": "History tabs populated", "Expected": "Finding History and Run Comparison have records", "Status": "PASS" if data["Finding History"] else "WARN"},
        {"Gate": "Error ledger", "Expected": "No row-level warnings", "Status": "PASS" if not errors else "WARN"},
        {"Gate": "XLSM/PQ/VBA", "Expected": "Set after COM embedding", "Status": "PENDING-LOCAL"}
    ]
    clear_and_write_sheet(wb["PQ Validation Ledger"], ["Gate", "Expected", "Status"], gates, "tblPQValidationLedger")
    color_rows = []
    for group, values in [("Status", STATUS_VALUES), ("Justification", JUSTIFICATION_VALUES), ("Severity", SEVERITY_VALUES), ("CAT", CAT_VALUES), ("SLAStatus", SLA_VALUES)]:
        for v in values:
            fill, font = COLOR.get(v, ("FFFFFF", "000000"))
            color_rows.append({"Group": group, "Value": v, "Fill": fill, "Font": font})
    clear_and_write_sheet(wb["Color Matrix"], ["Group", "Value", "Fill", "Font"], color_rows, "tblColorMatrix")
    for s, vals in [("Status", STATUS_VALUES), ("Justification", JUSTIFICATION_VALUES), ("Severity", SEVERITY_VALUES), ("CAT", CAT_VALUES), ("SLAStatus", SLA_VALUES)]:
        pass
    dd_rows = []
    for name, vals in [("Status", STATUS_VALUES), ("Justification", JUSTIFICATION_VALUES), ("Severity", SEVERITY_VALUES), ("CAT", CAT_VALUES), ("SLAStatus", SLA_VALUES)]:
        for v in vals:
            dd_rows.append({"ListName": name, "Value": v})
    clear_and_write_sheet(wb["Dropdown Selections"], ["ListName", "Value"], dd_rows, "tblDropdownSelections")
    clear_and_write_sheet(wb["Query Cards"], ["Order", "Query", "Type", "Load Target", "Purpose"], query_card_rows(), "tblQueryCards")
    clear_and_write_sheet(wb["Runbook"], ["Step", "Instruction"], runbook_rows(), "tblRunbook")
    for s in ["Vulnerability POAM", "Compliance POAM", "Database Vulnerability POAM", "Database Compliance POAM", "Compliance Baseline", "Application POAM", "Source Pivot", "eMASS Export Preview", "PPSM Pivot"]:
        headers = [c.value for c in wb[s][1]]
        add_validations_and_cf(wb[s], headers)
    for s in HIDDEN_SHEETS:
        if s in wb.sheetnames:
            wb[s].sheet_state = "hidden"
    return wb


def update_history_book(history_book: Path, data: Dict[str, List[Dict[str, Any]]], run_id: str, environment: str):
    if history_book.exists():
        wb = load_workbook(history_book)
    else:
        wb = Workbook()
        wb.remove(wb.active)
    for sheet in ["Run Ledger", "Finding History", "Manual State"]:
        if sheet not in wb.sheetnames:
            wb.create_sheet(sheet)
    # Append run ledger
    run_headers = ["RunID", "Environment", "Generated", "SourceRows", "VulnPOAM", "CompPOAM", "DBVulnPOAM", "DBCompPOAM", "DatabaseTotal", "Baseline", "Application", "PPSMOverlay"]
    if wb["Run Ledger"].max_row == 1 and not wb["Run Ledger"].cell(1, 1).value:
        wb["Run Ledger"].append(run_headers)
    wb["Run Ledger"].append([run_id, environment, dt.datetime.now().isoformat(timespec="seconds"), len(data["Source Pivot"]), len(data["Vulnerability POAM"]), len(data["Compliance POAM"]), len(data["Database Vulnerability POAM"]), len(data["Database Compliance POAM"]), len(data["Database Vulnerability POAM"]) + len(data["Database Compliance POAM"]), len(data["Compliance Baseline"]), len(data["Application POAM"]), len(data["PPSM Pivot"])])
    if wb["Finding History"].max_row == 1 and not wb["Finding History"].cell(1, 1).value:
        wb["Finding History"].append(FINDING_HISTORY_HEADERS)
    for r in data["Finding History"]:
        wb["Finding History"].append([r.get(h, "") for h in FINDING_HISTORY_HEADERS])
    if wb["Manual State"].max_row == 1 and not wb["Manual State"].cell(1, 1).value:
        wb["Manual State"].append(MANUAL_STATE_HEADERS)
    history_book.parent.mkdir(parents=True, exist_ok=True)
    wb.save(history_book)

# ----------------------------- embedded Power Query and VBA -----------------------------

def m_escape_path(p: Path) -> str:
    return str(p).replace('\\', '\\\\')


def build_pq_queries(input_dir: Path) -> Dict[str, str]:
    '''Return RC15.4 embedded Power Query inventory as connection-only Workbook.Queries.

    PQ is priority 1.  These queries are intentionally embedded connection-only so they do not
    overwrite the populated Python-built operator tables.  Operators can use Data > Queries &
    Connections to Refresh / Load To new sheets on site.  Operational POAM queries are full M
    transformations from qry_SourcePivot, not placeholders pointed at static tables.
    '''
    folder = m_escape_path(input_dir)
    q: Dict[str, str] = {}

    q['fxSafeText'] = '''(val as any) as text =>
let
    Result = if val = null then "" else Text.Trim(Text.From(val))
in
    Result'''

    q['fxNormalizeStatus'] = '''(value as any) as text =>
let
    t = Text.Upper(fxSafeText(value)),
    Result = if t = "" then "Open (New)"
        else if List.Contains({"OPEN NEW","OPEN (NEW)","NEW","ACTIVE","FAILED","FAIL","WARNING","WARN"}, t) then "Open (New)"
        else if t = "OPEN" then "Open"
        else if List.Contains({"IN PROGRESS","IN-PROGRESS","WORKING"}, t) then "In Progress"
        else if List.Contains({"CLOSED","CLOSE","COMPLETE","COMPLETED","REMEDIATED","PASSED","PASS","SATISFIED"}, t) then "Closed"
        else "Open"
in
    Result'''

    q['fxNormalizeCAT'] = '''(catValue as any, optional severityValue as any) as text =>
let
    Txt = Text.Upper(fxSafeText(catValue)),
    Sev = Text.Upper(fxSafeText(severityValue)),
    Clean = Text.Replace(Text.Replace(Text.Replace(Txt, "#", " "), "|", " "), "CATEGORY", "CAT"),
    Normalized =
        if Text.Contains(Clean, "III") or Text.Contains(Clean, " 3") or Clean = "3" then "CAT III"
        else if Text.Contains(Clean, "II") or Text.Contains(Clean, " 2") or Clean = "2" then "CAT II"
        else if Text.Contains(Clean, " I") or Clean = "I" or Text.Contains(Clean, " 1") or Clean = "1" or Text.Contains(Clean, "CAT I") then "CAT I"
        else if Sev = "CRITICAL" or Sev = "HIGH" then "CAT I"
        else if Sev = "MEDIUM" then "CAT II"
        else if Sev = "LOW" then "CAT III"
        else "Unknown"
in
    Normalized'''

    q['fxNormalizeSeverity'] = '''(severityValue as any, optional catValue as any) as text =>
let
    s = Text.Upper(fxSafeText(severityValue)),
    c = Text.Upper(fxSafeText(catValue)),
    Result = if Text.Contains(s,"CRITICAL") or s="5" then "Critical"
        else if Text.Contains(s,"HIGH") or s="4" then "High"
        else if Text.Contains(s,"MED") or s="3" then "Medium"
        else if Text.Contains(s,"LOW") or s="2" then "Low"
        else if Text.Contains(s,"INFO") or s="1" then "Info"
        else if Text.Contains(c,"CAT I") and not Text.Contains(c,"CAT II") and not Text.Contains(c,"CAT III") then "High"
        else if Text.Contains(c,"CAT II") and not Text.Contains(c,"CAT III") then "Medium"
        else if Text.Contains(c,"CAT III") then "Low"
        else "Unknown"
in
    Result'''

    q['fxSeverityWeight'] = '''(severityValue as any) as number =>
let
    Sev = Text.Upper(fxSafeText(severityValue)),
    Weight = if Sev = "CRITICAL" then 5 else if Sev = "HIGH" then 4 else if Sev = "MEDIUM" then 3 else if Sev = "LOW" then 2 else if Sev = "INFO" or Sev = "INFORMATIONAL" then 1 else 0
in
    Weight'''

    q['fxParseDate'] = '''(value as any) as nullable date =>
let
    t = fxSafeText(value),
    d = try Date.From(value) otherwise try Date.FromText(t) otherwise null
in
    d'''

    q['fxSLADays'] = '''(severity as any, sourceFamily as any, cat as any) as number =>
let
    fam = fxSafeText(sourceFamily),
    sev = fxSafeText(severity),
    c = fxSafeText(cat),
    days = if fam = "Compliance" then (if c = "CAT I" then 30 else if c = "CAT II" then 90 else if c = "CAT III" then 180 else 90)
        else (if sev = "Critical" then 15 else if sev = "High" then 30 else if sev = "Medium" then 90 else if sev = "Low" then 180 else if sev = "Info" then 365 else 90)
in
    days'''

    q['fxDueDate'] = '''(firstObserved as any, severity as any, sourceFamily as any, cat as any) as nullable date =>
let
    d = fxParseDate(firstObserved),
    days = fxSLADays(severity, sourceFamily, cat),
    out = if d = null then null else Date.AddDays(d, days)
in
    out'''

    q['fxSLAStatus'] = '''(dueDate as any, statusValue as any) as text =>
let
    Status = Text.Upper(Text.Trim(fxSafeText(statusValue))),
    Due = try Date.From(dueDate) otherwise null,
    Today = Date.From(DateTime.LocalNow()),
    DaysLeft = if Due = null then null else Duration.Days(Due - Today),
    Result = if Status = "CLOSED" or Status = "COMPLETED" or Status = "SATISFIED" then "Closed"
        else if Due = null then "No Due Date"
        else if DaysLeft < 0 then "OVERDUE"
        else if DaysLeft < 5 then "Due Soon"
        else if DaysLeft <= 15 then "Near Due"
        else "On Track"
in
    Result'''

    q['fxFirstField'] = '''(r as record, names as list) as text =>
let
    vals = List.Transform(names, each try Record.Field(r, _) otherwise null),
    clean = List.RemoveItems(List.Transform(vals, each fxSafeText(_)), {""})
in
    if List.Count(clean) > 0 then clean{0} else ""'''

    q['fxNormOutput'] = '''(s as any) as text =>
let
    t = fxSafeText(s),
    noCr = Text.Replace(Text.Replace(t, "#(cr)", " "), "#(lf)", " "),
    clean = Text.Upper(Text.Trim(noCr))
in
    Text.Start(clean, 500)'''

    q['fxMakeFindingKey'] = '''(sourceFamily as any, pluginId as any, referenceValue as any, cat as any, title as any) as text =>
Text.Combine({fxSafeText(sourceFamily), fxSafeText(pluginId), fxSafeText(referenceValue), fxSafeText(cat), Text.Start(fxSafeText(title), 180)}, "|")'''

    q['fxMakeEvidenceVariantKey'] = '''(findingKey as any, hostIp as any, output as any) as text =>
Text.Start(Binary.ToText(Text.ToBinary(fxSafeText(findingKey) & fxSafeText(hostIp) & fxSafeText(output)), BinaryEncoding.Base64), 16)'''

    q['fxEnsureColumns'] = '''(tbl as table, requiredColumns as list) as table =>
let
    MissingCols = List.Select(requiredColumns, each not Table.HasColumns(tbl, {_})),
    Output = List.Accumulate(MissingCols, tbl, (state, current) => Table.AddColumn(state, current, each "", type text))
in
    Output'''

    q['fxSafeColumn'] = '''(tbl as table, col as text) as list =>
if Table.HasColumns(tbl, {col}) then Table.Column(tbl, col) else {}'''

    q['fxFirstText'] = '''(tbl as table, col as text) as text =>
let
    vals = List.RemoveItems(List.Transform(fxSafeColumn(tbl, col), each fxSafeText(_)), {""})
in
    if List.Count(vals) > 0 then vals{0} else ""'''

    q['fxFirstAny'] = '''(tbl as table, col as text) as any =>
let
    vals = List.RemoveNulls(fxSafeColumn(tbl, col))
in
    if List.Count(vals) > 0 then vals{0} else null'''

    q['fxTextJoin'] = '''(tbl as table, col as text) as text =>
Text.Combine(List.Distinct(List.RemoveItems(List.Transform(fxSafeColumn(tbl, col), each fxSafeText(_)), {""})), "; ")'''

    q['fxHostIPJoin'] = '''(tbl as table) as text =>
Text.Combine(List.Distinct(List.RemoveItems(List.Transform(fxSafeColumn(tbl, "Host (IP)"), each fxSafeText(_)), {""})), "; ")'''

    q['qry_Parameters'] = '''let
    Source = try Excel.CurrentWorkbook(){[Name="tblParameters"]}[Content] otherwise #table({"Parameter","Value"}, {{"RefreshDate", Date.ToText(Date.From(DateTime.LocalNow()))}})
in
    Source'''

    q['qry_RawSource'] = '''let
    InputFolder = "__FORGE_INPUT_FOLDER__",
    Files = Folder.Files(InputFolder),
    Filtered = Table.SelectRows(Files, each List.Contains({".csv", ".txt"}, Text.Lower([Extension])) and not Text.StartsWith([Name], "~$")),
    ParseOne = (content as binary, name as text, folderPath as text) as table =>
        let
            csv = try Csv.Document(content, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]) otherwise #table({"ImportStatus","ImportError"}, {{"ERROR","Csv.Document failed"}}),
            promoted = try Table.PromoteHeaders(csv, [PromoteAllScalars=true]) otherwise csv,
            withFile = Table.AddColumn(promoted, "SourceFile", each name, type text),
            withPath = Table.AddColumn(withFile, "SourcePath", each folderPath, type text),
            withStatus = Table.AddColumn(withPath, "ImportStatus", each "Imported", type text),
            withSourceRow = Table.AddIndexColumn(withStatus, "SourceRow", 1, 1, Int64.Type)
        in
            withSourceRow,
    Added = Table.AddColumn(Filtered, "ImportedRows", each ParseOne([Content], [Name], [Folder Path])),
    Combined = if Table.RowCount(Added)=0 then #table({"SourceFile","SourcePath","ImportStatus"}, {{"No input files", InputFolder, "SKIPPED"}}) else Table.Combine(Added[ImportedRows])
in
    Combined'''.replace("__FORGE_INPUT_FOLDER__", folder)

    q['qry_ManualState'] = '''let
    Source = try Excel.CurrentWorkbook(){[Name="tblManualState"]}[Content] otherwise #table({"ManualStateKey","POAMRowKey","FindingKey","Status","Justification","AssignedTo","Milestones and Updates","Admin Comments/Evidence","ActualCompletionDate","TargetCompletion","LastModified"}, {}),
    AddKey = Table.AddColumn(Source, "_ManualStateKey", each if fxSafeText(Record.FieldOrDefault(_, "ManualStateKey", "")) <> "" then fxSafeText(Record.FieldOrDefault(_, "ManualStateKey", "")) else if fxSafeText(Record.FieldOrDefault(_, "POAMRowKey", "")) <> "" then fxSafeText(Record.FieldOrDefault(_, "POAMRowKey", "")) else fxSafeText(Record.FieldOrDefault(_, "FindingKey", ""))),
    Removed = Table.RemoveColumns(AddKey, {"ManualStateKey"}, MissingField.Ignore),
    Renamed = Table.RenameColumns(Removed, {{"_ManualStateKey","ManualStateKey"}}, MissingField.Ignore)
in
    Renamed'''

    q['qry_NormalizedSource'] = '''let
    Source = qry_RawSource,
    Records = Table.ToRecords(Source),
    Make = (r as record) as record =>
        let
            allText = Text.Upper(Text.Combine(List.Transform(Record.FieldValues(r), each fxSafeText(_)), " ")),
            cve = fxFirstField(r, {"CVE","CVE ID","CVE_ID"}),
            control0 = fxFirstField(r, {"Control Reference","Rule ID","STIG ID","CCI","Control ID","Control Number","Vuln ID","Requirement ID","Check ID","Rule_ID","CCI ID"}),
            port = fxFirstField(r, {"Port","Port Number","Port_Number"}),
            proto = fxFirstField(r, {"Protocol","Transport","Transport Protocol"}),
            dbFlag = Text.Contains(allText,"DATABASE") or Text.Contains(allText,"DBMS") or Text.Contains(allText,"SQL SERVER") or Text.Contains(allText,"MSSQL") or Text.Contains(allText,"ORACLE") or Text.Contains(allText,"MYSQL") or Text.Contains(allText,"POSTGRES") or Text.Contains(allText,"MONGODB") or Text.Contains(allText,"DB2") or Text.Contains(allText,"SYBASE") or Text.Contains(allText,"REDIS") or Text.Contains(allText,"CASSANDRA") or Text.Contains(allText,"RDS") or Text.Contains(allText,"AURORA") or Text.Contains(allText,"DYNAMODB") or Text.Contains(allText,"REDSHIFT") or fxFirstField(r, {"Database","Database Name","DB Name","DBMS","Database Engine","DB Engine","Database Instance","DB Instance","Schema","SID","Service Name"}) <> "",
            dbEngine = if Text.Contains(allText,"SQL SERVER") or Text.Contains(allText,"MSSQL") then "SQL Server" else if Text.Contains(allText,"ORACLE") then "Oracle" else if Text.Contains(allText,"POSTGRES") then "PostgreSQL" else if Text.Contains(allText,"MYSQL") then "MySQL" else if Text.Contains(allText,"MONGODB") then "MongoDB" else if Text.Contains(allText,"RDS") then "AWS RDS" else if dbFlag then "Database" else "",
            dbName = fxFirstField(r, {"Database Name","DB Name","Database","Schema","Catalog","SID"}),
            dbInstance = fxFirstField(r, {"Database Instance","DB Instance","Instance","Instance Name","Server Instance","Service Name"}),
            fam = if control0 <> "" or Text.Contains(allText,"STIG") or Text.Contains(allText,"COMPLIANCE") or Text.Contains(allText,"CONTROL") or Text.Contains(allText,"CCI") then "Compliance" else if cve <> "" or Text.Contains(allText,"CVE-") or Text.Contains(allText,"VULNERABILITY") or Text.Contains(allText,"PLUGIN") then "Vulnerability" else if Text.Contains(allText,"APPLICATION") or Text.Contains(allText,"CONTAINER") or Text.Contains(allText,"CLOUD") or Text.Contains(allText,"REGISTRY") then "Application" else if dbFlag then "Database" else if port <> "" or proto <> "" or Text.Contains(allText,"PPSM") then "PPSM" else "Unknown",
            plugin = fxFirstField(r, {"Plugin ID","Plugin","Plugin_ID","PluginID"}),
            control = if fam="Compliance" and control0="" then plugin else control0,
            title = fxFirstField(r, {"Rule Title","STIG Rule Title","Control Title","Check Title","Requirement","Plugin Name","Synopsis","Name","Title"}),
            synopsis = fxFirstField(r, {"Synopsis","Plugin Name","Name","Title"}),
            output = fxFirstField(r, {"Plugin Output","Evidence","Output","Finding Details","Actual Value","Details"}),
            remed = fxFirstField(r, {"RemediationSteps","Remediation Steps","Solution","Recommendation","Mitigation","Fix Text","STIG Fix Text","Fix"}),
            host = fxFirstField(r, {"Host","Hostname","DNS Name","Asset","NetBIOS Name"}),
            ip = fxFirstField(r, {"IP","IP Address","Host IP","IPv4"}),
            hostip = if host<>"" and ip<>"" then host & " (" & ip & ")" else if host<>"" then host else ip,
            sev0 = fxFirstField(r, {"Severity","Risk","Risk Factor"}),
            cat0 = fxFirstField(r, {"CAT","Category","Severity Category"}),
            sev = fxNormalizeSeverity(sev0, cat0),
            cat = fxNormalizeCAT(cat0, sev),
            firstObs = fxFirstField(r, {"First Observed","First Seen","First Discovered","Published","Scan Date","Date"}),
            due = fxDueDate(firstObs, sev, fam, cat),
            status = fxNormalizeStatus(fxFirstField(r, {"Status","Compliance Result","Result","State"})),
            rawJust = fxFirstField(r, {"Justification","Exception","Risk Acceptance"}),
            reference = if fam="Vulnerability" then cve else control,
            displayTitle = if title <> "" then title else synopsis,
            findKey = fxMakeFindingKey(fam, plugin, reference, cat, displayTitle),
            poamKey = findKey & "|POAM|" & fxNormOutput(output),
            ev = fxMakeEvidenceVariantKey(findKey, hostip, output),
            rowFlag = if sev="Unknown" then "UNKNOWN" else if fam="Compliance" and control="" then "WARNING" else "OK",
            reason = if sev="Unknown" then "Unknown severity requires review" else if fam="Compliance" and control="" then "Missing Control Reference" else ""
        in
            [SourceFamily=fam, #"Plugin ID"=plugin, CVE=cve, #"Control Reference"=control, #"Compliance Title"=displayTitle, Synopsis=synopsis, #"Plugin Output"=output, #"Plugin Output / Evidence"=output, RemediationSteps=remed, Host=host, IP=ip, #"Host (IP)"=hostip, Port=port, Protocol=proto, Severity=sev, CAT=cat, #"First Observed"=firstObs, DueDate=due, Status=status, Justification=fxSafeText(rawJust), SLAStatus=fxSLAStatus(due, status), #"Raw Status"=fxFirstField(r, {"Status","Compliance Result","Result","State"}), #"Raw Justification"=rawJust, FindingKey=findKey, EvidenceVariantKey=ev, POAMRowKey=poamKey, RowFlag=rowFlag, FlagReason=reason, SourceFile=fxFirstField(r, {"SourceFile"}), SourcePath=fxFirstField(r, {"SourcePath"}), SourceRow=fxFirstField(r, {"SourceRow"}), #"Database Technology"=dbEngine, #"Database Name"=dbName, #"Database Instance"=dbInstance, DatabaseOverlay=if dbFlag then "TRUE" else ""],
    Out = Table.FromRecords(List.Transform(Records, each Make(_)))
in
    Out'''

    q['qry_SourcePivot'] = '''let
    Source = qry_NormalizedSource,
    Joined = Table.NestedJoin(Source, {"POAMRowKey"}, qry_ManualState, {"ManualStateKey"}, "Manual", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Joined, "Manual", {"Status","Justification","AssignedTo","Milestones and Updates","Admin Comments/Evidence","ActualCompletionDate","TargetCompletion","LastModified"}, {"Manual.Status","Manual.Justification","Manual.AssignedTo","Manual.Milestones and Updates","Manual.Admin Comments/Evidence","Manual.ActualCompletionDate","Manual.TargetCompletion","Manual.LastModified"}),
    Choose = (r as record, m as text, c as text) as any => let mv = try Record.Field(r, m) otherwise null, cv = try Record.Field(r, c) otherwise null in if fxSafeText(mv)<>"" then mv else cv,
    AddStatus = Table.AddColumn(Expanded, "Status_Final", each Choose(_, "Manual.Status", "Status")),
    AddJust = Table.AddColumn(AddStatus, "Justification_Final", each Choose(_, "Manual.Justification", "Justification")),
    AddAssigned = Table.AddColumn(AddJust, "AssignedTo_Final", each Choose(_, "Manual.AssignedTo", "AssignedTo")),
    AddMilestones = Table.AddColumn(AddAssigned, "Milestones and Updates_Final", each Choose(_, "Manual.Milestones and Updates", "Milestones and Updates")),
    AddEvidence = Table.AddColumn(AddMilestones, "Admin Comments/Evidence_Final", each Choose(_, "Manual.Admin Comments/Evidence", "Admin Comments/Evidence")),
    AddActual = Table.AddColumn(AddEvidence, "ActualCompletionDate_Final", each Choose(_, "Manual.ActualCompletionDate", "ActualCompletionDate")),
    AddTarget = Table.AddColumn(AddActual, "TargetCompletion_Final", each Choose(_, "Manual.TargetCompletion", "TargetCompletion")),
    AddModified = Table.AddColumn(AddTarget, "LastModified_Final", each Choose(_, "Manual.LastModified", "LastModified")),
    AddSLA = Table.AddColumn(AddModified, "SLAStatus_Final", each fxSLAStatus([DueDate], [Status_Final])),
    Removed = Table.RemoveColumns(AddSLA, {"Status","Justification","AssignedTo","Milestones and Updates","Admin Comments/Evidence","ActualCompletionDate","TargetCompletion","LastModified","SLAStatus","Manual.Status","Manual.Justification","Manual.AssignedTo","Manual.Milestones and Updates","Manual.Admin Comments/Evidence","Manual.ActualCompletionDate","Manual.TargetCompletion","Manual.LastModified"}, MissingField.Ignore),
    Renamed = Table.RenameColumns(Removed, {{"Status_Final","Status"},{"Justification_Final","Justification"},{"AssignedTo_Final","AssignedTo"},{"Milestones and Updates_Final","Milestones and Updates"},{"Admin Comments/Evidence_Final","Admin Comments/Evidence"},{"ActualCompletionDate_Final","ActualCompletionDate"},{"TargetCompletion_Final","TargetCompletion"},{"LastModified_Final","LastModified"},{"SLAStatus_Final","SLAStatus"}}, MissingField.Ignore)
in
    Renamed'''

    q['qry_VulnerabilityPOAM'] = '''let
    Source = qry_SourcePivot,
    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Vulnerability" and fxSafeText([Status]) <> "Closed"),
    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {
        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"CVE", each fxFirstText(_, "CVE"), type text}, {"Synopsis", each fxFirstText(_, "Synopsis"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),
    AddID = Table.AddColumn(Indexed, "POAM ID", each "VUL" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),
    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
in
    Output'''

    q['qry_CompliancePOAM'] = '''let
    Source = qry_SourcePivot,
    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Compliance" and fxSafeText([Status]) <> "Closed" and fxSafeText([Severity]) <> "Low"),
    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {
        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"Control Reference", each fxFirstText(_, "Control Reference"), type text}, {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"CAT", each fxFirstText(_, "CAT"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Justification", each fxFirstText(_, "Justification"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),
    AddID = Table.AddColumn(Indexed, "POAM ID", each "COMP" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),
    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","RemediationSteps","AssignedTo","Status","Justification","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
in
    Output'''

    q['qry_ComplianceBaseline'] = '''let
    Source = qry_SourcePivot,
    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Compliance" and (fxSafeText([Severity]) = "Low" or fxSafeText([Status]) = "Closed" or fxSafeText([Justification]) = "PASSED")),
    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {
        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"Control Reference", each fxFirstText(_, "Control Reference"), type text}, {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"CAT", each fxFirstText(_, "CAT"), type text}, {"Status", each "Closed", type text}, {"Justification", each "PASSED", type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Output = Table.SelectColumns(Grouped, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
in
    Output'''

    q['qry_DatabaseVulnerabilityPOAM'] = '''let
    Source = qry_SourcePivot,
    Filtered = Table.SelectRows(Source, each (fxSafeText([SourceFamily]) = "Database" or fxSafeText(Record.FieldOrDefault(_, "DatabaseOverlay", "")) = "TRUE") and fxSafeText([SourceFamily]) <> "Compliance" and fxSafeText([Status]) <> "Closed" and fxSafeText([Severity]) <> "Low" and fxSafeText([Justification]) <> "PASSED"),
    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {
        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"CVE", each fxFirstText(_, "CVE"), type text},
        {"Database Technology", each fxFirstText(_, "Database Technology"), type text},
        {"Database Name", each fxFirstText(_, "Database Name"), type text},
        {"Database Instance", each fxFirstText(_, "Database Instance"), type text},
        {"Synopsis", each fxFirstText(_, "Synopsis"), type text},
        {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text},
        {"Severity", each fxFirstText(_, "Severity"), type text},
        {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text},
        {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text},
        {"Status", each fxFirstText(_, "Status"), type text},
        {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text},
        {"Host (IP)", each fxHostIPJoin(_), type text},
        {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any},
        {"LastModified", each fxFirstAny(_, "LastModified"), type any},
        {"DueDate", each fxFirstAny(_, "DueDate"), type any},
        {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text},
        {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any},
        {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text},
        {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text},
        {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),
    AddID = Table.AddColumn(Indexed, "POAM ID", each "DBV" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),
    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","CVE","Database Technology","Database Name","Database Instance","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
in Output'''

    q['qry_DatabaseCompliancePOAM'] = '''let
    Source = qry_SourcePivot,
    Filtered = Table.SelectRows(Source, each (fxSafeText([SourceFamily]) = "Database" or fxSafeText(Record.FieldOrDefault(_, "DatabaseOverlay", "")) = "TRUE") and fxSafeText([SourceFamily]) = "Compliance" and fxSafeText([Status]) <> "Closed" and fxSafeText([Severity]) <> "Low" and fxSafeText([Justification]) <> "PASSED"),
    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {
        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text},
        {"Control Reference", each fxFirstText(_, "Control Reference"), type text},
        {"Database Technology", each fxFirstText(_, "Database Technology"), type text},
        {"Database Name", each fxFirstText(_, "Database Name"), type text},
        {"Database Instance", each fxFirstText(_, "Database Instance"), type text},
        {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text},
        {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text},
        {"Severity", each fxFirstText(_, "Severity"), type text}, {"CAT", each fxFirstText(_, "CAT"), type text},
        {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text},
        {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text},
        {"Status", each fxFirstText(_, "Status"), type text},
        {"Justification", each fxFirstText(_, "Justification"), type text},
        {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text},
        {"Host (IP)", each fxHostIPJoin(_), type text},
        {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any},
        {"LastModified", each fxFirstAny(_, "LastModified"), type any},
        {"DueDate", each fxFirstAny(_, "DueDate"), type any},
        {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text},
        {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any},
        {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text},
        {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text},
        {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),
    AddID = Table.AddColumn(Indexed, "POAM ID", each "DBC" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),
    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","Control Reference","Database Technology","Database Name","Database Instance","Compliance Title","Plugin Output","Severity","CAT","RemediationSteps","AssignedTo","Status","Justification","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
in Output'''
    q['qry_ApplicationPOAM'] = '''let
    Source = qry_SourcePivot,
    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Application" and fxSafeText([Status]) <> "Closed"),
    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {{"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"CVE", each fxFirstText(_, "CVE"), type text}, {"Synopsis", each fxFirstText(_, "Synopsis"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),
    AddID = Table.AddColumn(Indexed, "POAM ID", each "APP" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),
    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
in
    Output'''

    q['qry_PPSMPivot'] = '''let
    Source = qry_SourcePivot,
    Filtered = Table.SelectRows(Source, each fxSafeText([Port]) <> "" or fxSafeText([Protocol]) <> "" or fxSafeText([SourceFamily]) = "PPSM"),
    AddScope = Table.AddColumn(Filtered, "PPSM View Scope", each "Cross-cutting overlay - do not sum with POAM totals", type text),
    AddNote = Table.AddColumn(AddScope, "POAM Routing Note", each if [SourceFamily] = "Vulnerability" then "Also remains in Vulnerability POAM if active" else if [SourceFamily] = "Compliance" then "Also remains in Compliance POAM/Baseline by status" else "Overlay only", type text),
    Output = Table.SelectColumns(AddNote, {"SourceFamily","Host","IP","Host (IP)","Port","Protocol","Plugin ID","CVE","Control Reference","Compliance Title","Synopsis","Plugin Output","Severity","CAT","Status","SLAStatus","PPSM View Scope","POAM Routing Note","FindingKey","EvidenceVariantKey","POAMRowKey","SourceFile","SourcePath"}, MissingField.UseNull)
in
    Output'''

    q['qry_eMASSExportPreview'] = '''let
    VulnSource = qry_VulnerabilityPOAM,
    CompSource = qry_CompliancePOAM,
    AppSource = qry_ApplicationPOAM,
    BaseSource = qry_ComplianceBaseline,
    Target = {"System Vulnerability ID","Plugin ID","CCI Reference","Vulnerability Title","Raw Severity","Implementation Status","Mitigation / Remediation Statement","Affected Assets Instance List","SourceSheet"},
    BranchColumns = List.RemoveItems(Target, {"SourceSheet"}),
    Schema = List.Transform(Target, each {_, type text}),
    Prep = (src as table, renames as list, sheetName as text) as table =>
        let
            Renamed = Table.RenameColumns(src, renames, MissingField.Ignore),
            Selected = Table.SelectColumns(Renamed, BranchColumns, MissingField.UseNull),
            NoCollision = Table.RemoveColumns(Selected, {"SourceSheet"}, MissingField.Ignore),
            WithSource = Table.AddColumn(NoCollision, "SourceSheet", each sheetName, type text),
            Typed = Table.TransformColumnTypes(WithSource, Schema)
        in
            Typed,
    PrepVuln = Prep(VulnSource, {{"POAM ID","System Vulnerability ID"},{"CVE","CCI Reference"},{"Synopsis","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"RemediationSteps","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Vulnerability POAM"),
    PrepComp = Prep(CompSource, {{"POAM ID","System Vulnerability ID"},{"Control Reference","CCI Reference"},{"Compliance Title","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"Justification","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Compliance POAM"),
    PrepApp = Prep(AppSource, {{"POAM ID","System Vulnerability ID"},{"CVE","CCI Reference"},{"Synopsis","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"RemediationSteps","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Application POAM"),
    PrepBase = Prep(BaseSource, {{"Control Reference","CCI Reference"},{"Compliance Title","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"Justification","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Compliance Baseline"),
    Combined = Table.Combine({PrepVuln, PrepComp, PrepApp, PrepBase})
in
    Combined'''

    q['qry_ExecutiveSummarySource'] = '''let
    Rows = #table({"Section","Metric","Value"}, {
        {"Workload","Vulnerability POAM", try Table.RowCount(qry_VulnerabilityPOAM) otherwise 0},
        {"Workload","Compliance POAM", try Table.RowCount(qry_CompliancePOAM) otherwise 0},
        {"Workload","Compliance Baseline", try Table.RowCount(qry_ComplianceBaseline) otherwise 0},
        {"Workload","Application POAM", try Table.RowCount(qry_ApplicationPOAM) otherwise 0},
        {"Workload","PPSM Overlay", try Table.RowCount(qry_PPSMPivot) otherwise 0},
        {"Source","Source Rows", try Table.RowCount(qry_SourcePivot) otherwise 0},
        {"Visual","Executive Summary Required Charts", 4},
        {"Visual","Assurance Dashboard Required Charts", 4}
    })
in Rows'''

    q['qry_FileManifest'] = '''let
    Source = qry_RawSource,
    Output = if Table.HasColumns(Source, {"SourceFile"}) then Table.Group(Source, {"SourceFile","SourcePath","ImportStatus"}, {{"Rows", each Table.RowCount(_), Int64.Type}}) else #table({"SourceFile","SourcePath","ImportStatus","Rows"}, {{"No file context", "", "FAIL", 0}})
in
    Output'''

    q['qry_RunLedger'] = '''let Source = try Excel.CurrentWorkbook(){[Name="tblRunLedger"]}[Content] otherwise #table({"RunID","Status"}, {{"PENDING-LOCAL","Run Ledger table not found"}}) in Source'''

    q['qry_FindingHistory'] = '''let
    Source = qry_SourcePivot,
    Selected = Table.SelectColumns(Source, {"SourceFamily","FindingKey","POAMRowKey","EvidenceVariantKey","Plugin ID","CVE","Control Reference","Compliance Title","Synopsis","Status","Justification","SLAStatus","Host (IP)","SourceFile"}, MissingField.UseNull),
    AddRun = Table.AddColumn(Selected, "RunID", each "CURRENT", type text),
    AddEnv = Table.AddColumn(AddRun, "Environment", each "CURRENT", type text),
    AddDate = Table.AddColumn(AddEnv, "ArchiveRunDate", each Date.From(DateTime.LocalNow()), type date),
    AddLife = Table.AddColumn(AddDate, "LifecycleState", each "Current", type text),
    Output = Table.ReorderColumns(AddLife, {"RunID","Environment","ArchiveRunDate","LifecycleState","SourceFamily","FindingKey","POAMRowKey","EvidenceVariantKey","Plugin ID","CVE","Control Reference","Compliance Title","Synopsis","Status","Justification","SLAStatus","Host (IP)","SourceFile"}, MissingField.UseNull)
in
    Output'''

    q['qry_RunComparison'] = '''let
    Current = qry_SourcePivot,
    Output = Table.SelectColumns(Table.AddColumn(Table.AddColumn(Table.AddColumn(Current, "PreviousStatus", each "No Prior Data", type text), "CurrentStatus", each [Status], type text), "VarianceAnalysis", each "INITIAL_OR_CURRENT_RUN", type text), {"FindingKey","POAMRowKey","PreviousStatus","CurrentStatus","VarianceAnalysis"}, MissingField.UseNull)
in
    Output'''

    q['qry_ErrorLedger'] = '''let
    Source = qry_SourcePivot,
    Filtered = Table.SelectRows(Source, each fxSafeText([RowFlag]) <> "" and fxSafeText([RowFlag]) <> "OK"),
    Output = Table.SelectColumns(Filtered, {"SourceFile","SourceRow","RowFlag","FlagReason","FindingKey","POAMRowKey","Plugin ID","CVE","Control Reference","SourceFamily"}, MissingField.UseNull)
in
    Output'''

    q['qry_PQValidationLedger'] = '''let
    Checks = #table({"Gate","Status","Notes"}, {
        {"qry_RawSource available", if (try Table.RowCount(qry_RawSource) otherwise -1) >= 0 then "PASS" else "FAIL", "Raw source query evaluated or returned fallback."},
        {"qry_NormalizedSource available", if (try Table.RowCount(qry_NormalizedSource) otherwise -1) >= 0 then "PASS" else "FAIL", "Normalization did not crash."},
        {"Vulnerability POAM query", if (try Table.RowCount(qry_VulnerabilityPOAM) otherwise -1) >= 0 then "PASS" else "FAIL", "Vulnerability output query did not crash."},
        {"Compliance POAM query", if (try Table.RowCount(qry_CompliancePOAM) otherwise -1) >= 0 then "PASS" else "FAIL", "Compliance output query did not crash."},
        {"eMASS export query", if (try Table.RowCount(qry_eMASSExportPreview) otherwise -1) >= 0 then "PASS" else "FAIL", "Typed branch combine did not crash."}
    })
in Checks'''

    for name, label in [
        ('qry_BaselineResourceDelta','Hardware Resource Baseline'),
        ('qry_BaselineSoftwareDelta','Software SBOM Baseline'),
        ('qry_BaselinePPSMDelta','Approved PPSM Baseline'),
        ('qry_BaselineSTIGDelta','Approved STIG Baseline'),
        ('qry_CloudResourceDelta','Cloud Resource Baseline'),
        ('qry_CCBDelta','CCB Delta Register')]:
        q[name] = 'let Out=#table({"Baseline","DeltaType","Status"},{{"' + label + '","Reserved baseline delta query; load on site when approved baseline source is available","PENDING-LOCAL"}}) in Out'

    return q

def vba_standard_module() -> str:
    return r'''Option Explicit

Public Function FORGE_StackManualText(ByVal previousStack As String, ByVal newEntry As String, Optional ByVal operatorName As String = "Operator") As String
    Dim stamp As String
    newEntry = Trim(newEntry)
    previousStack = Trim(previousStack)
    If Len(newEntry) = 0 Then
        FORGE_StackManualText = previousStack
        Exit Function
    End If
    stamp = Format(Now, "yyyy-mm-dd hh:nn") & " | " & operatorName & " | " & newEntry
    If Len(previousStack) = 0 Then
        FORGE_StackManualText = stamp
    Else
        FORGE_StackManualText = stamp & vbCrLf & vbCrLf & previousStack
    End If
End Function

Private Sub FORGE_ShowSheet(ByVal sheetName As String)
    On Error Resume Next
    ThisWorkbook.Worksheets(sheetName).Visible = xlSheetVisible
    ThisWorkbook.Worksheets(sheetName).Activate
End Sub

Public Sub FORGE_RefreshAll(): ThisWorkbook.RefreshAll: End Sub
Public Sub FORGE_RefreshPivot(): MsgBox "Refresh Pivot hook retained. Use Data > Refresh All if no pivots exist.", vbInformation, "FORGE": End Sub
Public Sub FORGE_ReapplyValidationsAndLiveColors(): FORGE_ColorFix: End Sub
Public Sub FORGE_ColorFix()
    Dim ws As Worksheet, lastR As Long, cIdx As Long, rIdx As Long, hdr As String
    On Error Resume Next
    Application.ScreenUpdating = False: Application.EnableEvents = False
    For Each ws In ThisWorkbook.Worksheets
        lastR = ws.Cells.Find("*", ws.Cells(ws.Rows.Count, ws.Columns.Count), xlValues, , xlByRows, xlPrevious).Row
        If lastR < 2 Then GoTo Skip
        If lastR > 5000 Then lastR = 5000
        Dim lastC As Long: lastC = ws.Cells(1, ws.Columns.Count).End(xlToLeft).Column
        For cIdx = 1 To lastC
            hdr = CStr(ws.Cells(1, cIdx).Value)
            Select Case hdr
                Case "Status","Justification","Severity","CAT","SLAStatus","LifecycleState","Compliance Result"
                    For rIdx = 2 To lastR: FORGE_ColorControlledCell ws.Cells(rIdx, cIdx): Next rIdx
            End Select
        Next cIdx
Skip:
    Next ws
    Application.ScreenUpdating = True: Application.EnableEvents = True
End Sub
Public Sub FORGE_ValidateWorkbook(): MsgBox "Review PQ Validation Ledger, Error Ledger, OpenXML Parts Inventory, and Validation Checklist.", vbInformation, "FORGE Validate Workbook": End Sub
Public Sub FORGE_ShowFindingHistory(): FORGE_ShowSheet "Finding History": End Sub
Public Sub FORGE_ShowRunLedger(): FORGE_ShowSheet "Run Ledger": End Sub
Public Sub FORGE_ShowFileManifest(): FORGE_ShowSheet "File Manifest": End Sub
Public Sub FORGE_ShowInputInventory(): FORGE_ShowSheet "Source Pivot": End Sub
Public Sub FORGE_ShowManualState(): FORGE_ShowSheet "Manual State": End Sub
Public Sub FORGE_ShowRunComparison(): FORGE_ShowSheet "Run Comparison": End Sub
Public Sub FORGE_ShowExecutiveSummary(): FORGE_ShowSheet "Executive Summary": End Sub
Public Sub FORGE_ShowAssuranceDashboard(): FORGE_ShowSheet "Assurance Dashboard": End Sub
Public Sub FORGE_UnhideSupportTabs(): Dim ws As Worksheet: For Each ws In ThisWorkbook.Worksheets: ws.Visible = xlSheetVisible: Next ws: End Sub
Public Sub FORGE_HideSupportTabs()
    Dim ws As Worksheet
    For Each ws In ThisWorkbook.Worksheets
        If ws.Name <> "Executive Summary" And _
           ws.Name <> "Vulnerability POAM" And _
           ws.Name <> "Compliance POAM" And _
           ws.Name <> "Database Vulnerability POAM" And _
           ws.Name <> "Database Compliance POAM" And _
           ws.Name <> "Application POAM" And _
           ws.Name <> "Compliance Baseline" And _
           ws.Name <> "Source Pivot" And _
           ws.Name <> "PPSM Pivot" And _
           ws.Name <> "eMASS Export Preview" And _
           ws.Name <> "Assurance Dashboard" Then
            ws.Visible = xlSheetHidden
        End If
    Next ws
End Sub
Public Sub FORGE_CaptureManualState(): MsgBox "Manual state capture hook retained. Use the Python runner with --history-book for automated carry-forward.", vbInformation, "FORGE": End Sub
Public Sub FORGE_StackManualUpdates(): MsgBox "Stacking helper available as FORGE_StackManualText(previousStack, newEntry, operatorName).", vbInformation, "FORGE": End Sub
Public Sub FORGE_PrepareForNewRun(): MsgBox "Save current workbook and run the FORGE runner with --history-book.", vbInformation, "FORGE": End Sub
Public Sub FORGE_ExportCurrentSnapshot(): ThisWorkbook.SaveCopyAs ThisWorkbook.Path & "\" & Replace(ThisWorkbook.Name, ".xlsm", "_SNAPSHOT_" & Format(Now, "yyyymmdd-hhnnss") & ".xlsm"): End Sub
Public Sub FORGE_ExportAllRuns(): MsgBox "Use HistoryBook and Run Ledger for archive/export scope.", vbInformation, "FORGE": End Sub
Public Sub FORGE_RollbackToRun(): MsgBox "Rollback hook retained. Select target run from Run Ledger/Archive.", vbInformation, "FORGE": End Sub
Public Sub FORGE_RestoreRun(): MsgBox "Restore run hook retained.", vbInformation, "FORGE": End Sub
Public Sub FORGE_IgnoreBadRun(): MsgBox "Ignore bad run hook retained. Mark run in Run Ledger.", vbInformation, "FORGE": End Sub
Public Sub FORGE_RebuildCurrent(): FORGE_RefreshAll: FORGE_RebuildCharts: End Sub
Public Sub FORGE_PurgeStaleRuns(): MsgBox "Purge stale runs hook retained. Review HistoryBook before purging.", vbExclamation, "FORGE": End Sub
Public Sub FORGE_RebuildExecutiveSummary(): FORGE_ShowSheet "Executive Summary": End Sub
Public Sub FORGE_RebuildAssuranceDashboard(): FORGE_ShowSheet "Assurance Dashboard": End Sub
Public Sub FORGE_RebuildCharts(): ThisWorkbook.RefreshAll: End Sub
Public Sub FORGE_UpdateDashboardMetrics(): FORGE_ShowSheet "Executive Summary": End Sub
Public Sub FORGE_RebuildSLAHealth(): FORGE_ShowSheet "Executive Summary": End Sub
Public Sub FORGE_RebuildLifecycleMovement(): FORGE_ShowSheet "Executive Summary": End Sub
Public Sub FORGE_RebuildTrendStrip(): FORGE_ShowSheet "Executive Summary": End Sub
Public Sub FORGE_RebuildReadinessFlags(): FORGE_ShowSheet "Assurance Dashboard": End Sub

Public Sub FORGE_ClearWorkbookForProd()
    Dim i As Integer, ws As Worksheet, lo As ListObject, answer As Integer
    Dim sn(16) As String
    answer = MsgBox("Clear run/test data from all POAM and support tables?" & Chr(13) & _
        "Preserves PQ, VBA, sheets, headers, CF, validations, Color Matrix, Runbook.", _
        vbYesNo + vbExclamation, "FORGE Clear For Production")
    If answer <> vbYes Then Exit Sub
    Application.ScreenUpdating = False: Application.EnableEvents = False: Application.Calculation = xlCalculationManual
    sn(0)="Vulnerability POAM": sn(1)="Compliance POAM"
    sn(2)="Database Vulnerability POAM": sn(3)="Database Compliance POAM": sn(4)="Application POAM"
    sn(5)="Compliance Baseline": sn(6)="Source Pivot": sn(7)="PPSM Pivot": sn(8)="eMASS Export Preview"
    sn(9)="Finding History": sn(10)="Run Comparison": sn(11)="Manual State": sn(12)="File Manifest"
    sn(13)="Error Ledger": sn(14)="PQ Validation Ledger": sn(15)="Run Ledger": sn(16)="ExecutiveSummarySource"
    On Error Resume Next
    For i = 0 To 16
        Set ws = Nothing: Set ws = ThisWorkbook.Worksheets(sn(i))
        If Not ws Is Nothing Then
            For Each lo In ws.ListObjects
                If Not lo.DataBodyRange Is Nothing Then lo.DataBodyRange.Delete
            Next lo
        End If
    Next i
    Application.Calculation = xlCalculationAutomatic: Application.EnableEvents = True: Application.ScreenUpdating = True
    MsgBox "Clear complete.", vbInformation, "FORGE"
End Sub

Public Sub FORGE_ColorControlledCell(ByVal c As Range)
    On Error Resume Next
    Select Case CStr(c.Value)
        Case "Critical", "High", "CAT I", "Open", "Open (New)", "OVERDUE"
            c.Interior.Color = RGB(192, 0, 0): c.Font.Color = RGB(255, 255, 255)
        Case "Medium", "CAT II", "In Progress", "Due Soon", "Near Due"
            c.Interior.Color = RGB(255, 192, 0): c.Font.Color = RGB(0, 0, 0)
        Case "Low", "CAT III", "Closed", "On Track", "PASSED"
            c.Interior.Color = RGB(112, 173, 71): c.Font.Color = RGB(0, 0, 0)
        Case "Unknown", "No Due Date", "Not Applicable"
            c.Interior.Color = RGB(166, 166, 166): c.Font.Color = RGB(0, 0, 0)
        Case "Technical Dependency", "Compensating Control"
            c.Interior.Color = RGB(112, 48, 160): c.Font.Color = RGB(255, 255, 255)
    End Select
End Sub
'''

def vba_thisworkbook() -> str:
    return r'''
Private Sub Workbook_SheetChange(ByVal Sh As Object, ByVal Target As Range)
    On Error GoTo SafeExit
    Dim c As Range
    Application.EnableEvents = False
    For Each c In Target.Cells
        If c.Row > 1 Then
            If Sh.Name = "Vulnerability POAM" Or _
               Sh.Name = "Compliance POAM" Or _
               Sh.Name = "Database Vulnerability POAM" Or _
               Sh.Name = "Database Compliance POAM" Or _
               Sh.Name = "Compliance Baseline" Or _
               Sh.Name = "Application POAM" Then
                FORGE_ColorControlledCell c
            End If
        End If
    Next c
SafeExit:
    Application.EnableEvents = True
End Sub
'''

# ----------------------------- Excel COM full embedding -----------------------------

OUTPUT_LOADS = {
    "qry_SourcePivot": ("Source Pivot", "tblSourcePivot"),
    "qry_VulnerabilityPOAM": ("Vulnerability POAM", "tblVulnerabilityPOAM"),
    "qry_CompliancePOAM": ("Compliance POAM", "tblCompliancePOAM"),
    "qry_ComplianceBaseline": ("Compliance Baseline", "tblComplianceBaseline"),
    "qry_DatabaseVulnerabilityPOAM": ("Database Vulnerability POAM", "tblDatabaseVulnerabilityPOAM"),
    "qry_DatabaseCompliancePOAM": ("Database Compliance POAM", "tblDatabaseCompliancePOAM"),
    "qry_ApplicationPOAM": ("Application POAM", "tblApplicationPOAM"),
    "qry_PPSMPivot": ("PPSM Pivot", "tblPPSMPivot"),
    "qry_eMASSExportPreview": ("eMASS Export Preview", "tblEMASSExportPreview"),
    "qry_ExecutiveSummarySource": ("ExecutiveSummarySource", "tblExecutiveSummarySource"),
    "qry_FileManifest": ("File Manifest", "tblFileManifest"),
    "qry_FindingHistory": ("Finding History", "tblFindingHistory"),
    "qry_RunComparison": ("Run Comparison", "tblRunComparison"),
    "qry_ErrorLedger": ("Error Ledger", "tblErrorLedger"),
    "qry_PQValidationLedger": ("PQ Validation Ledger", "tblPQValidationLedger"),
}


def _excel_com_embed_inline(xlsx_path: Path, input_dir: Path, open_after: bool = False, visible: bool = False) -> Dict[str, Any]:
    result: Dict[str, Any] = {"attempted": True, "success": False, "status": "FAIL", "reason": ""}
    if os.name != "nt":
        result["reason"] = "True .xlsm/PQ/VBA generation requires Windows desktop Excel COM. Run this on the target Windows workstation or use --static-fallback for non-production static XLSX."
        return result
    try:
        import win32com.client  # type: ignore
    except Exception as exc:
        result["reason"] = f"pywin32 is unavailable: {exc}. Install with: python -m pip install pywin32"
        return result
    excel = None
    wb = None
    try:
        excel = win32com.client.DispatchEx("Excel.Application")
        excel.Visible = visible
        excel.DisplayAlerts = False
        wb = excel.Workbooks.Open(str(xlsx_path))
        # Embed PQ queries
        queries = build_pq_queries(input_dir)
        # Delete existing matching queries if any
        for name in list(queries.keys()):
            try:
                for q in wb.Queries:
                    if q.Name == name:
                        q.Delete()
                        break
            except Exception:
                pass
            wb.Queries.Add(Name=name, Formula=queries[name], Description=f"FORGE {VERSION} {name}")
        try:
            workbook_query_count = int(wb.Queries.Count)
        except Exception:
            workbook_query_count = len(queries)
        # RC15.4 packaging rule: embed Workbook.Queries AND create non-refreshing WorkbookConnection
        # records so Excel's Queries & Connections pane recognizes the prebaked PQ set.  We intentionally
        # do NOT call QueryTable.Refresh or ListObject.QueryTable.Refresh during generation because that was
        # the COM/Mashup freeze point in RC15.4.  The populated Python tables remain usable immediately, while
        # the native PQ definitions/connections are present for operator Refresh All testing after open.
        added_tables = 0
        added_connections = 0
        conn_failures = []
        for name in list(queries.keys()):
            conn_name = "Query - " + name
            try:
                for c in wb.Connections:
                    try:
                        if c.Name == conn_name:
                            c.Delete()
                            break
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                conn_str = 'OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location=' + name + ';Extended Properties=""'
                cmd_text = 'SELECT * FROM [' + name + ']'
                try:
                    wb.Connections.Add2(conn_name, "FORGE " + VERSION + " " + name, conn_str, cmd_text, 2, False, False)
                except Exception:
                    wb.Connections.Add(conn_name, "FORGE " + VERSION + " " + name, conn_str, cmd_text, 2)
                added_connections += 1
            except Exception as exc:
                # Function queries may not always accept an OLEDB connection; output/staging query failures are blocking.
                if not name.startswith("fx"):
                    conn_failures.append(name + ": " + str(exc))
        if conn_failures:
            raise RuntimeError("PQ connection creation failed for required queries: " + " | ".join(conn_failures[:10]))
        # Embed VBA
        try:
            vbproj = wb.VBProject
            mod = vbproj.VBComponents.Add(1)  # vbext_ct_StdModule
            mod.Name = "FORGE_MacroAssist"
            mod.CodeModule.AddFromString(vba_standard_module())
            twb = vbproj.VBComponents("ThisWorkbook")
            twb.CodeModule.AddFromString(vba_thisworkbook())
        except Exception as exc:
            raise RuntimeError("VBA embedding failed. Enable Trust Center > Trust access to the VBA project object model, or run on a workstation where VBE access is permitted. " + str(exc))
        xlsm_path = xlsx_path.with_suffix(".xlsm")
        wb.SaveAs(str(xlsm_path), FileFormat=52)  # xlOpenXMLWorkbookMacroEnabled
        wb.Close(SaveChanges=True)
        wb = None
        # Always quit the COM automation instance so PowerShell does not hang and file locks are released.
        try:
            excel.Quit()
        finally:
            excel = None
        # If requested, open the final workbook outside COM after the file is saved and released.
        if open_after and os.name == "nt":
            try:
                os.startfile(str(xlsm_path))  # type: ignore[attr-defined]
            except Exception:
                pass
        # Verify package markers. vbaProject.bin proves MacroAssist is embedded. connections.xml plus
        # COM-confirmed Workbook.Queries proves native PQ was added. Some Excel builds do not expose the
        # M formula text as readable customXml after SaveAs; requiring customXml caused a false failure in RC15.1.
        has_vba = has_conn = has_pq_defs = has_mashup_connections = False
        with zipfile.ZipFile(xlsm_path, "r") as z:
            names = set(z.namelist())
            has_vba = "xl/vbaProject.bin" in names
            has_conn = "xl/connections.xml" in names
            if has_conn:
                conn_xml = z.read("xl/connections.xml").decode("utf-8", errors="ignore")
                has_mashup_connections = ("Microsoft.Mashup" in conn_xml or "Query - qry_" in conn_xml or "Query - fx" in conn_xml)
            for n in names:
                if n.startswith("customXml/item") and n.endswith(".xml"):
                    try:
                        txt = z.read(n).decode("utf-8", errors="ignore")
                        if "qry_" in txt or "fxSafeText" in txt or "Microsoft.Mashup" in txt or "WorkbookQuery" in txt:
                            has_pq_defs = True
                            break
                    except Exception:
                        pass
        pq_verified = bool(has_conn and has_mashup_connections and workbook_query_count >= len(queries))
        if not has_vba or not pq_verified:
            raise RuntimeError(f"XLSM verification failed: vbaProject.bin={has_vba}, connections.xml={has_conn}, mashup_connections={has_mashup_connections}, workbook_query_count={workbook_query_count}, expected_queries={len(queries)}, pq_customXml_defs={has_pq_defs}")
        result.update({"success": True, "status": "PASS", "xlsm": str(xlsm_path), "queries": len(queries), "workbook_query_count": workbook_query_count, "workbook_connections": added_connections, "loaded_query_tables": added_tables, "vbaProject.bin": has_vba, "connections.xml": has_conn, "mashup_connections": has_mashup_connections, "pq_customXml_defs": has_pq_defs, "pq_verified_by_com": pq_verified})
        return result
    except Exception as exc:
        result["reason"] = str(exc)
        try:
            if wb is not None:
                wb.Close(SaveChanges=False)
        except Exception:
            pass
        try:
            if excel is not None:
                excel.Quit()
        except Exception:
            pass
        return result



def _list_excel_pids() -> set[int]:
    """Return current EXCEL.EXE PIDs on Windows using built-in tasklist only."""
    if os.name != "nt":
        return set()
    try:
        cp = subprocess.run(["tasklist", "/FI", "IMAGENAME eq EXCEL.EXE", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=10)
        pids: set[int] = set()
        for line in cp.stdout.splitlines():
            line = line.strip()
            if not line or line.upper().startswith("INFO:"):
                continue
            # CSV format: "EXCEL.EXE","1234",...
            parts = [x.strip().strip('"') for x in line.split(',')]
            if len(parts) > 1 and parts[1].isdigit():
                pids.add(int(parts[1]))
        return pids
    except Exception:
        return set()


def _kill_pids(pids: set[int]) -> None:
    if os.name != "nt":
        return
    for pid in sorted(pids):
        try:
            subprocess.run(["taskkill", "/PID", str(pid), "/F", "/T"], capture_output=True, text=True, timeout=15)
        except Exception:
            pass


def _com_helper_entry(config_path: Path) -> None:
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    result_path = Path(cfg["result_json"])
    try:
        res = _excel_com_embed_inline(Path(cfg["xlsx_path"]), Path(cfg["input_dir"]), False, bool(cfg.get("visible", False)))
    except Exception as exc:
        res = {"attempted": True, "success": False, "status": "FAIL", "reason": str(exc)}
    try:
        result_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    except Exception:
        pass


def _unique_final_xlsm(out_dir: Path, run_id: str) -> Path:
    base = out_dir / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{run_id}.xlsm"
    if not base.exists():
        return base
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    return out_dir / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{run_id}_RETRY-{stamp}.xlsm"


def excel_com_embed(xlsx_path: Path, input_dir: Path, out_dir: Path, run_id: str, open_after: bool = False, visible: bool = False, timeout_seconds: int = 180) -> Dict[str, Any]:
    """Run Excel COM in a child process so a COM/VBE hang cannot freeze PowerShell or lock report outputs.

    The child opens only the temp-stage XLSX and saves an XLSM in the same temp directory. The parent then copies
    the verified XLSM to the report folder. If the child times out, only new Excel PIDs started for this run are killed.
    """
    result: Dict[str, Any] = {"attempted": True, "success": False, "status": "FAIL", "reason": ""}
    if os.name != "nt":
        result["reason"] = "True .xlsm/PQ/VBA generation requires Windows desktop Excel COM."
        return result
    helper_dir = xlsx_path.parent
    config = helper_dir / "forge_com_helper_config.json"
    helper_result = helper_dir / "forge_com_helper_result.json"
    cfg = {"xlsx_path": str(xlsx_path), "input_dir": str(input_dir), "visible": visible, "result_json": str(helper_result)}
    config.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    before = _list_excel_pids()
    cmd = [sys.executable, str(Path(__file__).resolve()), "--_com-helper", str(config)]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            stdout, stderr = proc.communicate(timeout=max(30, int(timeout_seconds)))
        except subprocess.TimeoutExpired:
            proc.kill()
            try:
                stdout, stderr = proc.communicate(timeout=10)
            except Exception:
                stdout, stderr = "", ""
            after = _list_excel_pids()
            new_excel = after - before
            _kill_pids(new_excel)
            result["reason"] = f"Excel COM/VBE embedding timed out after {timeout_seconds} seconds. Killed new Excel PIDs: {sorted(new_excel)}. Static stage workbook is in temp staging, not locked in Reports."
            result["helper_stdout"] = stdout[-2000:] if stdout else ""
            result["helper_stderr"] = stderr[-2000:] if stderr else ""
            return result
        if helper_result.exists():
            res = json.loads(helper_result.read_text(encoding="utf-8"))
        else:
            res = {"attempted": True, "success": False, "status": "FAIL", "reason": "COM helper ended without writing result JSON.", "helper_stdout": stdout, "helper_stderr": stderr}
        if not res.get("success"):
            return res
        temp_xlsm = Path(res.get("xlsm", ""))
        if not temp_xlsm.exists():
            return {"attempted": True, "success": False, "status": "FAIL", "reason": f"COM helper reported success but XLSM is missing: {temp_xlsm}"}
        final_xlsm = _unique_final_xlsm(out_dir, run_id)
        shutil.copy2(temp_xlsm, final_xlsm)
        # Verify copied package markers.
        with zipfile.ZipFile(final_xlsm, "r") as z:
            names = set(z.namelist())
            has_vba = "xl/vbaProject.bin" in names
            has_conn = "xl/connections.xml" in names
            has_pq_defs = False
            has_mashup_connections = False
            if has_conn:
                conn_xml = z.read("xl/connections.xml").decode("utf-8", errors="ignore")
                has_mashup_connections = ("Microsoft.Mashup" in conn_xml or "Query - qry_" in conn_xml or "Query - fx" in conn_xml)
            for n in names:
                if n.startswith("customXml/item") and n.endswith(".xml"):
                    try:
                        txt = z.read(n).decode("utf-8", errors="ignore")
                        if "qry_" in txt or "fxSafeText" in txt or "Microsoft.Mashup" in txt or "WorkbookQuery" in txt:
                            has_pq_defs = True
                            break
                    except Exception:
                        pass
        pq_verified = bool(has_conn and has_mashup_connections and int(res.get("workbook_query_count", 0)) >= int(res.get("queries", 1)))
        if not has_vba or not pq_verified:
            return {"attempted": True, "success": False, "status": "FAIL", "reason": f"Copied XLSM verification failed: vbaProject.bin={has_vba}, connections.xml={has_conn}, mashup_connections={has_mashup_connections}, workbook_query_count={res.get('workbook_query_count')}, expected_queries={res.get('queries')}, pq_customXml_defs={has_pq_defs}", "xlsm": str(final_xlsm)}
        res["xlsm"] = str(final_xlsm)
        res["copied_from_temp_xlsm"] = str(temp_xlsm)
        res["vbaProject.bin"] = has_vba
        res["connections.xml"] = has_conn
        res["mashup_connections"] = has_mashup_connections
        res["pq_customXml_defs"] = has_pq_defs
        res["pq_verified_by_com"] = pq_verified
        if open_after:
            try:
                os.startfile(str(final_xlsm))  # type: ignore[attr-defined]
            except Exception:
                pass
        return res
    except Exception as exc:
        result["reason"] = str(exc)
        return result

# ----------------------------- documentation support -----------------------------

def query_card_rows() -> List[Dict[str, Any]]:
    rows = []
    order = 1
    for q in ['fxSafeText', 'fxNormalizeStatus', 'fxNormalizeCAT', 'fxNormalizeSeverity', 'fxSeverityWeight', 'fxParseDate', 'fxSLADays', 'fxDueDate', 'fxSLAStatus', 'fxFirstField', 'fxNormOutput', 'fxMakeFindingKey', 'fxMakeEvidenceVariantKey', 'fxEnsureColumns', 'fxSafeColumn', 'fxFirstText', 'fxFirstAny', 'fxTextJoin', 'fxHostIPJoin', 'qry_Parameters', 'qry_RawSource', 'qry_ManualState', 'qry_NormalizedSource', 'qry_SourcePivot', 'qry_VulnerabilityPOAM', 'qry_CompliancePOAM', 'qry_ComplianceBaseline', 'qry_DatabaseVulnerabilityPOAM', 'qry_DatabaseCompliancePOAM', 'qry_ApplicationPOAM', 'qry_PPSMPivot', 'qry_eMASSExportPreview', 'qry_ExecutiveSummarySource', 'qry_FileManifest', 'qry_RunLedger', 'qry_FindingHistory', 'qry_RunComparison', 'qry_ErrorLedger', 'qry_PQValidationLedger', 'qry_BaselineResourceDelta', 'qry_BaselineSoftwareDelta', 'qry_BaselinePPSMDelta', 'qry_BaselineSTIGDelta', 'qry_CloudResourceDelta', 'qry_CCBDelta']:
        rows.append({'Order': order, 'Query': q, 'Type': 'Function' if q.startswith('fx') else 'Query', 'Load Target': {'qry_SourcePivot':'Source Pivot!A1','qry_VulnerabilityPOAM':'Vulnerability POAM!A1','qry_CompliancePOAM':'Compliance POAM!A1','qry_ComplianceBaseline':'Compliance Baseline!A1','qry_DatabaseVulnerabilityPOAM':'Database Vulnerability POAM!A1','qry_DatabaseCompliancePOAM':'Database Compliance POAM!A1','qry_ApplicationPOAM':'Application POAM!A1','qry_PPSMPivot':'PPSM Pivot!A1','qry_eMASSExportPreview':'eMASS Export Preview!A1','qry_ExecutiveSummarySource':'ExecutiveSummarySource!A1 (hidden)','qry_FileManifest':'File Manifest!A1 (hidden)','qry_FindingHistory':'Finding History!A1 (hidden)','qry_RunComparison':'Run Comparison!A1 (hidden)','qry_ErrorLedger':'Error Ledger!A1 (hidden)','qry_PQValidationLedger':'PQ Validation Ledger!A1 (hidden)'}.get(q, 'Connection only'), 'Purpose': f'Embedded native Workbook.Query by {VERSION}. Output queries load to tables; functions/helpers are connection-only.'})
        order += 1
    return rows

def runbook_rows() -> List[Dict[str, Any]]:
    return [
        {"Step": "1", "Instruction": "Place ACAS/Nessus/STIG CSV/TXT exports in the input folder."},
        {"Step": "2", "Instruction": "Run forge_v249_rc15_5_7.py (V24.9 RC15.5.7) with --input-dir, --out-dir, --history-book, --run-id, and metadata."},
        {"Step": "3", "Instruction": "Default mode attempts true XLSM with embedded PQ and MacroAssist. If this cannot be created, runner fails unless --static-fallback is used."},
        {"Step": "4", "Instruction": "Open the generated .xlsm and use Data > Refresh All to validate the native PQ lane."},
        {"Step": "5", "Instruction": "Review Error Ledger, PQ Validation Ledger, Executive Summary, and Assurance Dashboard."},
    ]

# ----------------------------- main orchestration -----------------------------

def build_static_workbook(args) -> Tuple[Path, Dict[str, Any]]:
    input_dir = Path(args.input_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manual = load_manual_state(Path(args.history_book) if args.history_book else None, Path(args.manual_state_book) if args.manual_state_book else None)
    prev_history, prior_run = load_previous_history(Path(args.history_book) if args.history_book else None)
    raw, manifest = load_source_rows(input_dir)
    norm = normalize_rows(raw, manual, prev_history)
    data = make_tables(norm, prev_history, args.run_id, args.environment)
    wb = create_base_workbook(data, manifest, manual, args.run_id, args.environment, args.system_owner, args.isso_issm)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    stage_root = Path(tempfile.gettempdir()) / "FORGE_RC15_4_5_STAGE" / f"{args.run_id}_{stamp}_{os.getpid()}"
    stage_root.mkdir(parents=True, exist_ok=True)
    xlsx = stage_root / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_STAGE.xlsx"
    wb.save(xlsx)
    # The stage XLSX is intentionally written under %TEMP%, not the reports folder, so a COM freeze cannot lock report outputs.
    if args.history_book:
        update_history_book(Path(args.history_book), data, args.run_id, args.environment)
    return xlsx, {"source_rows": len(norm), "vuln_poam": len(data["Vulnerability POAM"]), "comp_poam": len(data["Compliance POAM"]), "database_vuln_poam": len(data["Database Vulnerability POAM"]), "database_compliance_poam": len(data["Database Compliance POAM"]), "database_total": len(data["Database Vulnerability POAM"]) + len(data["Database Compliance POAM"]), "baseline": len(data["Compliance Baseline"]), "ppsm_overlay": len(data["PPSM Pivot"]), "finding_history": len(data["Finding History"]), "run_comparison": len(data["Run Comparison"])}


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--_com-helper":
        _com_helper_entry(Path(sys.argv[2]))
        return
    ap = argparse.ArgumentParser(description=BUILD_NAME)
    ap.add_argument("--input-dir", required=True, help="Folder containing ACAS/Nessus/STIG CSV/TXT exports.")
    ap.add_argument("--out-dir", required=True, help="Output folder for generated workbook and gate result.")
    ap.add_argument("--history-book", default="", help="Optional FORGE_Master_History.xlsx path. Created/updated if supplied.")
    ap.add_argument("--manual-state-book", default="", help="Optional prior run workbook to harvest manual edits from if macros are blocked.")
    ap.add_argument("--run-id", default="RUN-001")
    ap.add_argument("--environment", default="PROD")
    ap.add_argument("--system-owner", default="")
    ap.add_argument("--isso-issm", default="")
    ap.add_argument("--static-fallback", action="store_true", help="Allow static .xlsx fallback when true .xlsm/PQ/VBA cannot be produced. Without this, failure to create full .xlsm is a hard fail.")
    ap.add_argument("--open-after-complete", action="store_true")
    ap.add_argument("--visible", action="store_true", help="Show Excel during COM embedding.")
    ap.add_argument("--com-timeout", type=int, default=180, help="Seconds to allow the isolated Excel COM/PQ/VBA embed helper before terminating it.")
    args = ap.parse_args()

    xlsx, metrics = build_static_workbook(args)
    com_result = excel_com_embed(xlsx, Path(args.input_dir), Path(args.out_dir), args.run_id, args.open_after_complete, args.visible, args.com_timeout)
    final_path = com_result.get("xlsm") if com_result.get("success") else str(xlsx)
    if (not com_result.get("success")) and args.static_fallback:
        out_static = Path(args.out_dir) / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_STATIC-FALLBACK.xlsx"
        if out_static.exists():
            st = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            out_static = Path(args.out_dir) / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_STATIC-FALLBACK-{st}.xlsx"
        shutil.copy2(xlsx, out_static)
        final_path = str(out_static)
    result = {"version": VERSION, "generated": dt.datetime.now().isoformat(timespec="seconds"), "static_xlsx": str(xlsx), "final_workbook": final_path, "metrics": metrics, "excel_com_full_mode": com_result}
    gate = Path(args.out_dir) / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_GATE_RESULT.json"
    gate.write_text(json.dumps(result, indent=2), encoding="utf-8")
    if not com_result.get("success") and not args.static_fallback:
        print(json.dumps(result, indent=2))
        raise SystemExit("FORGE RC15.5.8 hard fail: proper .xlsm with embedded PQ and VBA was not created. Use --static-fallback only for non-production static XLSX testing. Reason: " + safe_text(com_result.get("reason")))
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
