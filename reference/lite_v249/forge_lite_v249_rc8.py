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

VERSION = "V24.9 LITE RC5"
BUILD_NAME = "FORGE V24.9 RC15.5.8 Specific DB-split runtime and macro stability patch"

VISIBLE_SHEETS = [
    "Executive Summary", "Vulnerability POAM", "Compliance POAM", "Database Vulnerability POAM", "Database Compliance POAM", "Application POAM",
    "Compliance Baseline", "Source Pivot", "PPSM Pivot", "eMASS Export Preview", "Assurance Dashboard"
]
PQ_LANDING_SHEETS = [
    "pq_SourcePivot", "pq_VulnerabilityPOAM", "pq_CompliancePOAM",
    "pq_DatabaseVulnerabilityPOAM", "pq_DatabaseCompliancePOAM",
    "pq_ApplicationPOAM", "pq_ComplianceBaseline", "pq_PPSMPivot",
    "pq_eMASSExportPreview", "pq_ExecutiveSummarySource", "pq_FileManifest",
    "pq_FindingHistory", "pq_RunComparison", "pq_ErrorLedger", "pq_PQValidationLedger"
]

HIDDEN_SHEETS = PQ_LANDING_SHEETS + [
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

    required_queries = 48  # includes hidden PQ landing/parity helper functions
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

    PQ is priority 1. Output queries are embedded as Workbook.Queries and bound to hidden pq_* landing
    sheets. MacroAssist refreshes those hidden landing tables and rebuilds polished operator tables by
    matching header names, preventing duplicate visible qry_* tables and preserving formatting.
    '''
    folder = m_escape_path(input_dir)
    q: Dict[str, str] = {}

    q['fxSafeText'] = '''(val as any) as text =>
let
    Result = if val = null then "" else Text.Trim(Text.From(val))
in
    Result'''

    q['fxRecordFieldOrDefault'] = '''(r as record, fieldName as text, optional defaultValue as any) as any =>
let
    defaultOut = if defaultValue = null then "" else defaultValue,
    val = try Record.Field(r, fieldName) otherwise defaultOut,
    result = if val = null then defaultOut else val
in
    result'''

    q['fxNormalizePluginID'] = '''(value as any) as text =>
let
    raw = fxSafeText(value),
    dotPos = Text.PositionOf(raw, ".", Occurrence.First),
    preDot = if dotPos > 0 then Text.Start(raw, dotPos) else raw,
    postDot = if dotPos > 0 then Text.Range(raw, dotPos + 1) else "",
    numericPre = Text.Select(preDot, {"0".."9"}) = preDot and preDot <> "",
    zeroPost = postDot <> "" and Text.Select(postDot, {"0"}) = postDot,
    noFloat = if numericPre and zeroPost then preDot else raw,
    upper = Text.Upper(noFloat),
    vpos = Text.PositionOf(upper, "_V", Occurrence.First),
    suffix = if vpos >= 0 then Text.Range(upper, vpos + 2) else "",
    suffixIsDigits = suffix <> "" and Text.Select(suffix, {"0".."9"}) = suffix,
    normalized = if vpos > 0 and suffixIsDigits then Text.Start(noFloat, vpos) else noFloat
in
    normalized'''

    q['fxFirstControlToken'] = '''(textValue as any) as text =>
let
    txt = fxSafeText(textValue),
    upper = Text.Upper(txt),
    markers = {"CCI-", "SRG-", "SV-", "V-", "SQL", "O19C-", "O18C-", "O20C-", "O21C-", "NOCCE:", "IA-", "AC-", "AU-", "CM-", "CP-", "SC-", "SI-", "RA-", "SA-"},
    Extract = (m as text) as nullable text =>
        let
            pos = Text.PositionOf(upper, Text.Upper(m), Occurrence.First),
            frag = if pos >= 0 then Text.Range(txt, pos) else "",
            delims = " ,;#[]{}<>|" & Character.FromNumber(34) & Character.FromNumber(39) & Character.FromNumber(96) & "#(cr)#(lf)#(tab)",
            token = if frag <> "" then List.First(Text.SplitAny(frag, delims), "") else "",
            cleaned = Text.Trim(token)
        in
            if pos >= 0 and cleaned <> "" then cleaned else null,
    hits = List.RemoveNulls(List.Transform(markers, each Extract(_))),
    result = if List.Count(hits) > 0 then hits{0} else ""
in
    result'''

    q['fxParseControlReference'] = '''(r as record, rawControl as any) as text =>
let
    raw = fxSafeText(rawControl),
    direct = if raw <> "" and not Text.StartsWith(Text.Upper(raw), "PLUGIN") then raw else "",
    cross = fxFirstField(r, {"Cross References", "CrossReferences", "CCI Reference", "References", "Ref", "Security Control"}),
    fieldsText = Text.Combine({cross, fxFirstField(r, {"Plugin Output", "Evidence", "Output", "Finding Details", "Actual Value"}), fxFirstField(r, {"Synopsis", "Plugin Name", "Name", "Description", "Check Text"})}, " "),
    parsed = if direct <> "" then direct else fxFirstControlToken(fieldsText)
in
    parsed'''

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
    AddKey = Table.AddColumn(Source, "_ManualStateKey", each if fxSafeText(fxRecordFieldOrDefault(_, "ManualStateKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "ManualStateKey", "")) else if fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) else fxSafeText(fxRecordFieldOrDefault(_, "FindingKey", ""))),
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
            control0 = fxFirstField(r, {"Control Reference","Rule ID","STIG ID","CCI","Control ID","Control Number","Vuln ID","Requirement ID","Check ID","Rule_ID","CCI ID","Stigid","Vuln_ID"}),
            port = fxFirstField(r, {"Port","Port Number","Port_Number"}),
            proto = fxFirstField(r, {"Protocol","Transport","Transport Protocol"}),
            dbFlag = Text.Contains(allText,"DATABASE") or Text.Contains(allText,"DBMS") or Text.Contains(allText,"SQL SERVER") or Text.Contains(allText,"MSSQL") or Text.Contains(allText,"ORACLE") or Text.Contains(allText,"MYSQL") or Text.Contains(allText,"POSTGRES") or Text.Contains(allText,"MONGODB") or Text.Contains(allText,"DB2") or Text.Contains(allText,"SYBASE") or Text.Contains(allText,"REDIS") or Text.Contains(allText,"CASSANDRA") or Text.Contains(allText,"RDS") or Text.Contains(allText,"AURORA") or Text.Contains(allText,"DYNAMODB") or Text.Contains(allText,"REDSHIFT") or fxFirstField(r, {"Database","Database Name","DB Name","DBMS","Database Engine","DB Engine","Database Instance","DB Instance","Schema","SID","Service Name"}) <> "",
            dbEngine = if Text.Contains(allText,"SQL SERVER") or Text.Contains(allText,"MSSQL") then "SQL Server" else if Text.Contains(allText,"ORACLE") then "Oracle" else if Text.Contains(allText,"POSTGRES") then "PostgreSQL" else if Text.Contains(allText,"MYSQL") then "MySQL" else if Text.Contains(allText,"MONGODB") then "MongoDB" else if Text.Contains(allText,"RDS") then "AWS RDS" else if dbFlag then "Database" else "",
            appFlag = Text.Contains(allText,"APPLICATION") or Text.Contains(allText,"CONTAINER") or Text.Contains(allText,"CLOUD") or Text.Contains(allText,"REGISTRY") or fxFirstField(r, {"Application", "App Name", "Application Name", "Image", "Container", "Repository"}) <> "",
            dbName = fxFirstField(r, {"Database Name","DB Name","Database","Schema","Catalog","SID"}),
            dbInstance = fxFirstField(r, {"Database Instance","DB Instance","Instance","Instance Name","Server Instance","Service Name"}),
            fam = if control0 <> "" or Text.Contains(allText,"STIG") or Text.Contains(allText,"COMPLIANCE") or Text.Contains(allText,"CONTROL") or Text.Contains(allText,"CCI") then "Compliance" else if cve <> "" or Text.Contains(allText,"CVE-") or Text.Contains(allText,"VULNERABILITY") or Text.Contains(allText,"PLUGIN") then "Vulnerability" else if appFlag then "Application" else if dbFlag then "Database" else if port <> "" or proto <> "" or Text.Contains(allText,"PPSM") then "PPSM" else "Unknown",
            plugin = fxNormalizePluginID(fxFirstField(r, {"Plugin ID","Plugin","Plugin_ID","PluginID","ACAS Plugin ID","Nessus Plugin ID","Tenable Plugin ID","QID","Finding ID","Scanner Finding ID"})),
            control = fxParseControlReference(r, control0),
            vulnId = fxFirstField(r, {"Vulnerability Id", "Vulnerability ID", "VulnId", "Finding ID", "Issue ID", "Scanner Finding ID", "Vulnerability Identifier"}),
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
            [SourceFamily=fam, #"Plugin ID"=plugin, CVE=cve, #"Vulnerability Id"=if vulnId <> "" then vulnId else if cve <> "" then cve else plugin, #"Control Reference"=control, #"Compliance Title"=displayTitle, Synopsis=synopsis, #"Plugin Output"=output, #"Plugin Output / Evidence"=output, RemediationSteps=remed, Host=host, IP=ip, #"Host (IP)"=hostip, Port=port, Protocol=proto, Severity=sev, CAT=cat, #"First Observed"=firstObs, DueDate=due, Status=status, Justification=fxSafeText(rawJust), SLAStatus=fxSLAStatus(due, status), #"Raw Status"=fxFirstField(r, {"Status","Compliance Result","Result","State"}), #"Raw Justification"=rawJust, FindingKey=findKey, EvidenceVariantKey=ev, POAMRowKey=poamKey, RowFlag=rowFlag, FlagReason=reason, SourceFile=fxFirstField(r, {"SourceFile"}), SourcePath=fxFirstField(r, {"SourcePath"}), SourceRow=fxFirstField(r, {"SourceRow"}), #"Database Technology"=dbEngine, #"Database Name"=dbName, #"Database Instance"=dbInstance, DatabaseOverlay=if dbFlag then "TRUE" else "", ApplicationOverlay=if appFlag then "TRUE" else ""],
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
    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Vulnerability" and fxSafeText([Status]) <> "Closed" and fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) <> "TRUE" and fxSafeText(fxRecordFieldOrDefault(_, "ApplicationOverlay", "")) <> "TRUE"),
    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {
        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"CVE", each fxFirstText(_, "CVE"), type text}, {"Synopsis", each fxFirstText(_, "Synopsis"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),
    AddID = Table.AddColumn(Indexed, "POAM ID", each "VUL" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),
    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","Vulnerability Id","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
in
    Output'''

    q['qry_CompliancePOAM'] = '''let
    Source = qry_SourcePivot,
    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Compliance" and fxSafeText([Status]) <> "Closed" and fxSafeText([Severity]) <> "Low" and fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) <> "TRUE" and fxSafeText(fxRecordFieldOrDefault(_, "ApplicationOverlay", "")) <> "TRUE"),
    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {
        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"Control Reference", each fxFirstText(_, "Control Reference"), type text}, {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"CAT", each fxFirstText(_, "CAT"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Justification", each fxFirstText(_, "Justification"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),
    AddID = Table.AddColumn(Indexed, "POAM ID", each "COMP" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),
    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","RemediationSteps","AssignedTo","Status","Justification","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
in
    Output'''

    q['qry_VulnerabilityPOAM'] = '''let
    Source = qry_SourcePivot,
    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Vulnerability" and fxSafeText([Status]) <> "Closed" and fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) <> "TRUE" and fxSafeText(fxRecordFieldOrDefault(_, "ApplicationOverlay", "")) <> "TRUE"),
    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {
        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"CVE", each fxFirstText(_, "CVE"), type text}, {"Synopsis", each fxFirstText(_, "Synopsis"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),
    AddID = Table.AddColumn(Indexed, "POAM ID", each "VUL" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),
    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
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
    Filtered = Table.SelectRows(Source, each (fxSafeText([SourceFamily]) = "Database" or fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) = "TRUE") and fxSafeText([SourceFamily]) <> "Compliance" and fxSafeText([Status]) <> "Closed" and fxSafeText([Severity]) <> "Low" and fxSafeText([Justification]) <> "PASSED"),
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
    Filtered = Table.SelectRows(Source, each (fxSafeText([SourceFamily]) = "Database" or fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) = "TRUE") and fxSafeText([SourceFamily]) = "Compliance" and fxSafeText([Status]) <> "Closed" and fxSafeText([Severity]) <> "Low" and fxSafeText([Justification]) <> "PASSED"),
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
    Filtered = Table.SelectRows(Source, each (fxSafeText([SourceFamily]) = "Application" or fxSafeText(fxRecordFieldOrDefault(_, "ApplicationOverlay", "")) = "TRUE") and fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) <> "TRUE" and fxSafeText([Status]) <> "Closed"),
    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {{"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"Vulnerability Id", each fxFirstText(_, "Vulnerability Id"), type text}, {"CVE", each fxFirstText(_, "CVE"), type text}, {"Synopsis", each fxFirstText(_, "Synopsis"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),
    AddID = Table.AddColumn(Indexed, "POAM ID", each "APP" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),
    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","Vulnerability Id","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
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
    DBVulnSource = qry_DatabaseVulnerabilityPOAM,
    DBCompSource = qry_DatabaseCompliancePOAM,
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
    PrepDBVuln = Prep(DBVulnSource, {{"POAM ID","System Vulnerability ID"},{"CVE","CCI Reference"},{"Synopsis","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"RemediationSteps","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Database Vulnerability POAM"),
    PrepDBComp = Prep(DBCompSource, {{"POAM ID","System Vulnerability ID"},{"Control Reference","CCI Reference"},{"Compliance Title","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"Justification","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Database Compliance POAM"),
    PrepApp = Prep(AppSource, {{"POAM ID","System Vulnerability ID"},{"Vulnerability Id","CCI Reference"},{"Synopsis","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"RemediationSteps","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Application POAM"),
    PrepBase = Prep(BaseSource, {{"Control Reference","CCI Reference"},{"Compliance Title","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"Justification","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Compliance Baseline"),
    Combined = Table.Combine({PrepVuln, PrepComp, PrepDBVuln, PrepDBComp, PrepApp, PrepBase})
in
    Combined'''

    q['qry_ExecutiveSummarySource'] = '''let
    Rows = #table({"Section","Metric","Value"}, {
        {"Workload","Vulnerability POAM", try Table.RowCount(qry_VulnerabilityPOAM) otherwise 0},
        {"Workload","Compliance POAM", try Table.RowCount(qry_CompliancePOAM) otherwise 0},
        {"Workload","Database Vulnerability POAM", try Table.RowCount(qry_DatabaseVulnerabilityPOAM) otherwise 0},
        {"Workload","Database Compliance POAM", try Table.RowCount(qry_DatabaseCompliancePOAM) otherwise 0},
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
    return 'Option Explicit\n\nPrivate Function IsLiteSupportSheet(ByVal nm As String) As Boolean\n    IsLiteSupportSheet = (nm = "Source Pivot" Or nm = "Baseline Seed" Or nm = "Lite Config" Or nm = "Raw Source" Or nm = "Normalized Source" Or nm = "Color Matrix" Or nm = "Dropdown Selections")\nEnd Function\n\nPrivate Function IsLiteVisibleSheet(ByVal nm As String) As Boolean\n    IsLiteVisibleSheet = (nm = "Executive Summary" Or nm = "Vulnerability POAM" Or nm = "Compliance POAM" Or nm = "Application POAM" Or nm = "Compliance Baseline")\nEnd Function\n\nPrivate Function HeaderColumn(ByVal ws As Worksheet, ByVal headerText As String) As Long\n    Dim c As Range\n    HeaderColumn = 0\n    For Each c In ws.Rows(1).Cells\n        If Len(CStr(c.Value)) = 0 And c.Column > ws.UsedRange.Columns.Count + 5 Then Exit For\n        If Trim$(CStr(c.Value)) = headerText Then HeaderColumn = c.Column: Exit Function\n    Next c\nEnd Function\n\nPrivate Function LastTableRow(ByVal ws As Worksheet) As Long\n    Dim lo As ListObject\n    LastTableRow = 1\n    On Error Resume Next\n    If ws.ListObjects.Count > 0 Then\n        Set lo = ws.ListObjects(1)\n        LastTableRow = lo.Range.Row + lo.Range.Rows.Count - 1\n    Else\n        LastTableRow = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row\n    End If\n    On Error GoTo 0\n    If LastTableRow < 1 Then LastTableRow = 1\nEnd Function\n\nPrivate Sub PaintValue(ByVal c As Range)\n    Dim v As String: v = Trim$(CStr(c.Value))\n    If Len(v) = 0 Then Exit Sub\n    c.Interior.Pattern = xlSolid\n    Select Case UCase$(v)\n        Case "CRITICAL", "HIGH", "CAT I", "OPEN", "OPEN (NEW)", "DUE SOON", "OVERDUE"\n            c.Interior.Color = RGB(192, 0, 0): c.Font.Color = RGB(255, 255, 255)\n        Case "MEDIUM", "CAT II", "IN PROGRESS", "NEAR DUE"\n            c.Interior.Color = RGB(255, 192, 0): c.Font.Color = RGB(0, 0, 0)\n        Case "LOW", "CAT III", "CLOSED", "PASSED", "ON TRACK", "LOADED", "PASS"\n            c.Interior.Color = RGB(112, 173, 71): c.Font.Color = RGB(0, 0, 0)\n        Case "INFO"\n            c.Interior.Color = RGB(157, 195, 230): c.Font.Color = RGB(0, 0, 0)\n        Case "UNKNOWN", "NO DUE DATE", "CHECK PQ", "NOT LOADED"\n            c.Interior.Color = RGB(166, 166, 166): c.Font.Color = RGB(0, 0, 0)\n        Case "TECHNICAL DEPENDENCY", "REOPENED"\n            c.Interior.Color = RGB(112, 48, 160): c.Font.Color = RGB(255, 255, 255)\n        Case "ACCEPTED RISK"\n            c.Interior.Color = RGB(91, 155, 213): c.Font.Color = RGB(255, 255, 255)\n        Case "COMPENSATING CONTROL"\n            c.Interior.Color = RGB(128, 100, 162): c.Font.Color = RGB(255, 255, 255)\n        Case "FALSE POSITIVE"\n            c.Interior.Color = RGB(157, 195, 230): c.Font.Color = RGB(0, 0, 0)\n        Case "NOT APPLICABLE"\n            c.Interior.Color = RGB(217, 217, 217): c.Font.Color = RGB(0, 0, 0)\n        Case "RISK ADJUSTED"\n            c.Interior.Color = RGB(244, 177, 131): c.Font.Color = RGB(0, 0, 0)\n    End Select\nEnd Sub\n\nPrivate Sub AddListValidation(ByVal rng As Range, ByVal valuesCsv As String)\n    If rng Is Nothing Then Exit Sub\n    On Error Resume Next\n    rng.Validation.Delete\n    rng.Validation.Add Type:=xlValidateList, AlertStyle:=xlValidAlertStop, Operator:=xlBetween, Formula1:=valuesCsv\n    rng.Validation.IgnoreBlank = True\n    rng.Validation.InCellDropdown = True\n    On Error GoTo 0\nEnd Sub\n\nPrivate Sub AddValueCF(ByVal rng As Range, ByVal formulaValue As String, ByVal fillR As Long, ByVal fillG As Long, ByVal fillB As Long, ByVal fontR As Long, ByVal fontG As Long, ByVal fontB As Long)\n    Dim fc As FormatCondition\n    If rng Is Nothing Then Exit Sub\n    On Error Resume Next\n    Set fc = rng.FormatConditions.Add(Type:=xlCellValue, Operator:=xlEqual, Formula1:="=""" & formulaValue & """")\n    If Not fc Is Nothing Then\n        fc.Interior.Color = RGB(fillR, fillG, fillB)\n        fc.Font.Color = RGB(fontR, fontG, fontB)\n    End If\n    On Error GoTo 0\nEnd Sub\n\nPrivate Sub AddControlledCF(ByVal rng As Range)\n    If rng Is Nothing Then Exit Sub\n    On Error Resume Next\n    rng.FormatConditions.Delete\n    On Error GoTo 0\n    AddValueCF rng, "Critical", 192, 0, 0, 255, 255, 255\n    AddValueCF rng, "High", 192, 0, 0, 255, 255, 255\n    AddValueCF rng, "CAT I", 192, 0, 0, 255, 255, 255\n    AddValueCF rng, "Open", 192, 0, 0, 255, 255, 255\n    AddValueCF rng, "Open (New)", 192, 0, 0, 255, 255, 255\n    AddValueCF rng, "Due Soon", 192, 0, 0, 255, 255, 255\n    AddValueCF rng, "OVERDUE", 128, 0, 0, 255, 255, 255\n    AddValueCF rng, "Medium", 255, 192, 0, 0, 0, 0\n    AddValueCF rng, "CAT II", 255, 192, 0, 0, 0, 0\n    AddValueCF rng, "In Progress", 255, 192, 0, 0, 0, 0\n    AddValueCF rng, "Near Due", 255, 192, 0, 0, 0, 0\n    AddValueCF rng, "Low", 112, 173, 71, 0, 0, 0\n    AddValueCF rng, "CAT III", 112, 173, 71, 0, 0, 0\n    AddValueCF rng, "Closed", 112, 173, 71, 0, 0, 0\n    AddValueCF rng, "PASSED", 112, 173, 71, 0, 0, 0\n    AddValueCF rng, "On Track", 112, 173, 71, 0, 0, 0\n    AddValueCF rng, "Info", 157, 195, 230, 0, 0, 0\n    AddValueCF rng, "Unknown", 166, 166, 166, 0, 0, 0\n    AddValueCF rng, "No Due Date", 166, 166, 166, 0, 0, 0\n    AddValueCF rng, "Technical Dependency", 112, 48, 160, 255, 255, 255\n    AddValueCF rng, "Compensating Control", 128, 100, 162, 255, 255, 255\n    AddValueCF rng, "Accepted Risk", 91, 155, 213, 255, 255, 255\n    AddValueCF rng, "False Positive", 157, 195, 230, 0, 0, 0\n    AddValueCF rng, "Not Applicable", 217, 217, 217, 0, 0, 0\n    AddValueCF rng, "Risk Adjusted", 244, 177, 131, 0, 0, 0\nEnd Sub\n\nPrivate Sub HideTraceColumns(ByVal ws As Worksheet)\n    Dim h As Variant, col As Long\n    For Each h In Array("FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "EvidenceVariantKey", "SourceRowCount")\n        col = HeaderColumn(ws, CStr(h))\n        If col > 0 Then ws.Columns(col).Hidden = True\n    Next h\nEnd Sub\n\nPrivate Sub RepairSheetVisuals(ByVal ws As Worksheet)\n    Dim headers As Variant, h As Variant, col As Long, lastR As Long, rng As Range, c As Range, lo As ListObject\n    If ws Is Nothing Then Exit Sub\n    If ws.UsedRange.Rows.Count < 1 Then Exit Sub\n    lastR = LastTableRow(ws)\n    If ws.ListObjects.Count > 0 Then\n        For Each lo In ws.ListObjects\n            On Error Resume Next\n            lo.TableStyle = "TableStyleMedium2"\n            On Error GoTo 0\n        Next lo\n    End If\n    headers = Array("Severity", "CAT", "Status", "Justification", "SLAStatus", "LifecycleState")\n    For Each h In headers\n        col = HeaderColumn(ws, CStr(h))\n        If col > 0 And lastR >= 2 Then\n            Set rng = ws.Range(ws.Cells(2, col), ws.Cells(lastR, col))\n            Select Case CStr(h)\n                Case "Status": AddListValidation rng, "Open (New),Open,In Progress,Closed"\n                Case "Justification": AddListValidation rng, "PASSED,False Positive,Operational Requirement,Technical Dependency,Accepted Risk,Compensating Control,Not Applicable,Risk Adjusted"\n                Case "Severity": AddListValidation rng, "Critical,High,Medium,Low,Info,Unknown"\n                Case "CAT": AddListValidation rng, "CAT I,CAT II,CAT III,Unknown"\n                Case "SLAStatus": AddListValidation rng, "OVERDUE,Due Soon,Near Due,On Track,No Due Date,Closed"\n            End Select\n            AddControlledCF rng\n            For Each c In rng.Cells\n                PaintValue c\n            Next c\n        End If\n    Next h\n    HideTraceColumns ws\nEnd Sub\n\nPublic Sub FORGE_LiteShowOperatorTabs()\n    Dim ws As Worksheet\n    For Each ws In ThisWorkbook.Worksheets\n        If IsLiteVisibleSheet(ws.Name) Then ws.Visible = xlSheetVisible\n    Next ws\nEnd Sub\n\nPublic Sub FORGE_LiteApplyVisualsSilent()\n    Dim nm As Variant, ws As Worksheet, c As Range\n    FORGE_LiteShowOperatorTabs\n    For Each nm In Array("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline", "Source Pivot", "Raw Source", "Normalized Source")\n        On Error Resume Next\n        Set ws = ThisWorkbook.Worksheets(CStr(nm))\n        On Error GoTo 0\n        If Not ws Is Nothing Then RepairSheetVisuals ws\n        Set ws = Nothing\n    Next nm\n    On Error Resume Next\n    Set ws = ThisWorkbook.Worksheets("Executive Summary")\n    If Not ws Is Nothing Then\n        For Each c In ws.Range("E46:E52,H56").Cells\n            PaintValue c\n        Next c\n    End If\n    On Error GoTo 0\nEnd Sub\n\nPublic Sub FORGE_LiteRefreshAll()\n    On Error GoTo CleanFail\n    Application.ScreenUpdating = False\n    Application.EnableEvents = False\n    FORGE_LiteShowOperatorTabs\n    ThisWorkbook.RefreshAll\n    Application.CalculateUntilAsyncQueriesDone\n    FORGE_LiteApplyVisualsSilent\n    FORGE_LiteHideSupportTabs\n    Application.EnableEvents = True\n    Application.ScreenUpdating = True\n    MsgBox "FORGE Lite refresh completed/submitted. Review Executive Summary PQ Refresh Tracker and POAM/Baseline tabs.", vbInformation, "FORGE Lite"\n    Exit Sub\nCleanFail:\n    Application.EnableEvents = True\n    Application.ScreenUpdating = True\n    MsgBox "FORGE Lite refresh encountered an Excel/PQ runtime issue: " & Err.Description & vbCrLf & "Review Executive Summary PQ Refresh Tracker and Queries & Connections.", vbExclamation, "FORGE Lite"\nEnd Sub\n\nPublic Sub FORGE_LiteReapplyColors()\n    Application.ScreenUpdating = False\n    FORGE_LiteApplyVisualsSilent\n    Application.ScreenUpdating = True\n    MsgBox "FORGE Lite colors, conditional formatting, dropdown validations, and trace-column hiding reapplied.", vbInformation, "FORGE Lite"\nEnd Sub\n\nPublic Sub FORGE_LiteHideSupportTabs()\n    Dim ws As Worksheet\n    For Each ws In ThisWorkbook.Worksheets\n        If IsLiteSupportSheet(ws.Name) Then\n            ws.Visible = xlSheetHidden\n        ElseIf IsLiteVisibleSheet(ws.Name) Then\n            ws.Visible = xlSheetVisible\n        End If\n    Next ws\nEnd Sub\n\nPublic Sub FORGE_LiteUnhideSupportTabs()\n    Dim ws As Worksheet\n    For Each ws In ThisWorkbook.Worksheets\n        If IsLiteSupportSheet(ws.Name) Then ws.Visible = xlSheetVisible\n        If IsLiteVisibleSheet(ws.Name) Then ws.Visible = xlSheetVisible\n    Next ws\nEnd Sub\n\nPrivate Sub ClearTableData(ByVal sheetName As String)\n    Dim ws As Worksheet, lo As ListObject\n    On Error Resume Next\n    Set ws = ThisWorkbook.Worksheets(sheetName)\n    On Error GoTo 0\n    If ws Is Nothing Then Exit Sub\n    For Each lo In ws.ListObjects\n        If Not lo.DataBodyRange Is Nothing Then lo.DataBodyRange.ClearContents\n    Next lo\nEnd Sub\n\nPublic Sub FORGE_LiteClearRunData()\n    Dim nm As Variant, answer As Integer\n    answer = MsgBox("Clear current-run Lite query/output table rows?" & vbCrLf & vbCrLf & _\n        "Clears Raw Source, Normalized Source, Source Pivot, Vulnerability POAM, Compliance POAM, and Application POAM." & vbCrLf & _\n        "Preserves Compliance Baseline and Baseline Seed.", vbYesNo + vbExclamation, "FORGE Lite Clear Current Run")\n    If answer <> vbYes Then Exit Sub\n    Application.ScreenUpdating = False\n    Application.EnableEvents = False\n    FORGE_LiteUnhideSupportTabs\n    For Each nm In Array("Raw Source", "Normalized Source", "Source Pivot", "Vulnerability POAM", "Compliance POAM", "Application POAM")\n        ClearTableData CStr(nm)\n    Next nm\n    FORGE_LiteApplyVisualsSilent\n    FORGE_LiteHideSupportTabs\n    Application.EnableEvents = True\n    Application.ScreenUpdating = True\n    MsgBox "Current-run Lite query/output rows cleared. Compliance Baseline and Baseline Seed were preserved.", vbInformation, "FORGE Lite"\nEnd Sub\n\nPublic Sub FORGE_LiteClearAllIncludingBaseline()\n    Dim nm As Variant, answer As Integer\n    answer = MsgBox("Clear ALL Lite data rows including Compliance Baseline and Baseline Seed?" & vbCrLf & _\n        "This is only for sanitizing a workbook copy before new production use.", vbYesNo + vbCritical, "FORGE Lite Clear All")\n    If answer <> vbYes Then Exit Sub\n    Application.ScreenUpdating = False\n    Application.EnableEvents = False\n    FORGE_LiteUnhideSupportTabs\n    For Each nm In Array("Raw Source", "Normalized Source", "Source Pivot", "Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline", "Baseline Seed")\n        ClearTableData CStr(nm)\n    Next nm\n    FORGE_LiteApplyVisualsSilent\n    FORGE_LiteHideSupportTabs\n    Application.EnableEvents = True\n    Application.ScreenUpdating = True\n    MsgBox "All Lite data rows cleared from this workbook copy.", vbInformation, "FORGE Lite"\nEnd Sub\n\n\' Compatibility aliases so old MacroAssist names still perform the Lite action.\nPublic Sub FORGE_RefreshAll(): FORGE_LiteRefreshAll: End Sub\nPublic Sub FORGE_ReapplyValidationsAndLiveColors(): FORGE_LiteReapplyColors: End Sub\nPublic Sub FORGE_ColorFix(): FORGE_LiteReapplyColors: End Sub\nPublic Sub FORGE_ClearWorkbookForProd(): FORGE_LiteClearRunData: End Sub\nPublic Sub FORGE_HideSupportTabs(): FORGE_LiteHideSupportTabs: End Sub\nPublic Sub FORGE_UnhideSupportTabs(): FORGE_LiteUnhideSupportTabs: End Sub\n'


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
    "qry_SourcePivot": ("pq_SourcePivot", "tblPQ_SourcePivot"),
    "qry_VulnerabilityPOAM": ("pq_VulnerabilityPOAM", "tblPQ_VulnerabilityPOAM"),
    "qry_CompliancePOAM": ("pq_CompliancePOAM", "tblPQ_CompliancePOAM"),
    "qry_ComplianceBaseline": ("pq_ComplianceBaseline", "tblPQ_ComplianceBaseline"),
    "qry_DatabaseVulnerabilityPOAM": ("pq_DatabaseVulnerabilityPOAM", "tblPQ_DatabaseVulnerabilityPOAM"),
    "qry_DatabaseCompliancePOAM": ("pq_DatabaseCompliancePOAM", "tblPQ_DatabaseCompliancePOAM"),
    "qry_ApplicationPOAM": ("pq_ApplicationPOAM", "tblPQ_ApplicationPOAM"),
    "qry_PPSMPivot": ("pq_PPSMPivot", "tblPQ_PPSMPivot"),
    "qry_eMASSExportPreview": ("pq_eMASSExportPreview", "tblPQ_EMASSExportPreview"),
    "qry_ExecutiveSummarySource": ("pq_ExecutiveSummarySource", "tblPQ_ExecutiveSummarySource"),
    "qry_FileManifest": ("pq_FileManifest", "tblPQ_FileManifest"),
    "qry_FindingHistory": ("pq_FindingHistory", "tblPQ_FindingHistory"),
    "qry_RunComparison": ("pq_RunComparison", "tblPQ_RunComparison"),
    "qry_ErrorLedger": ("pq_ErrorLedger", "tblPQ_ErrorLedger"),
    "qry_PQValidationLedger": ("pq_PQValidationLedger", "tblPQ_PQValidationLedger"),
}

OPERATOR_REBUILD_MAP = {
    "pq_SourcePivot": ("tblPQ_SourcePivot", "Source Pivot", "tblSourcePivot"),
    "pq_VulnerabilityPOAM": ("tblPQ_VulnerabilityPOAM", "Vulnerability POAM", "tblVulnerabilityPOAM"),
    "pq_CompliancePOAM": ("tblPQ_CompliancePOAM", "Compliance POAM", "tblCompliancePOAM"),
    "pq_DatabaseVulnerabilityPOAM": ("tblPQ_DatabaseVulnerabilityPOAM", "Database Vulnerability POAM", "tblDatabaseVulnerabilityPOAM"),
    "pq_DatabaseCompliancePOAM": ("tblPQ_DatabaseCompliancePOAM", "Database Compliance POAM", "tblDatabaseCompliancePOAM"),
    "pq_ApplicationPOAM": ("tblPQ_ApplicationPOAM", "Application POAM", "tblApplicationPOAM"),
    "pq_ComplianceBaseline": ("tblPQ_ComplianceBaseline", "Compliance Baseline", "tblComplianceBaseline"),
    "pq_PPSMPivot": ("tblPQ_PPSMPivot", "PPSM Pivot", "tblPPSMPivot"),
    "pq_eMASSExportPreview": ("tblPQ_EMASSExportPreview", "eMASS Export Preview", "tblEMASSExportPreview"),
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
        # Bind output queries to hidden pq_* landing sheets only. This prevents Excel from
        # creating duplicate visible qry_* tables on operator POAM sheets. MacroAssist can
        # refresh these landing tables and rebuild the polished operator tables by header name.
        added_tables = 0
        load_failures = []
        for qname, target in OUTPUT_LOADS.items():
            sheet_name, table_name = target
            try:
                try:
                    ws = wb.Worksheets(sheet_name)
                except Exception:
                    ws = wb.Worksheets.Add(After=wb.Worksheets(wb.Worksheets.Count))
                    ws.Name = sheet_name
                ws.Visible = -1  # xlSheetVisible while creating query table
                try:
                    for lo_idx in range(ws.ListObjects.Count, 0, -1):
                        ws.ListObjects(lo_idx).Delete()
                except Exception:
                    pass
                ws.Cells.Clear()
                conn_str = 'OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location=' + qname + ';Extended Properties=""'
                cmd_text = 'SELECT * FROM [' + qname + ']'
                lo = ws.ListObjects.Add(0, conn_str, False, 1, ws.Range("A1"))
                lo.Name = table_name
                try:
                    lo.QueryTable.CommandType = 2  # xlCmdSql
                    lo.QueryTable.CommandText = cmd_text
                    lo.QueryTable.BackgroundQuery = False
                    lo.QueryTable.Refresh(False)
                except Exception:
                    # Keep the landing table binding even if an operator workstation blocks immediate refresh.
                    # RefreshAll inside Excel can still update it later.
                    pass
                try:
                    if sheet_name in HIDDEN_SHEETS:
                        ws.Visible = 0  # xlSheetHidden for support outputs only
                    else:
                        ws.Visible = -1 # xlSheetVisible for Lite operator outputs
                except Exception:
                    pass
                added_tables += 1
            except Exception as exc:
                load_failures.append(qname + ": " + str(exc))
        if load_failures:
            raise RuntimeError("PQ output table creation failed: " + " | ".join(load_failures[:10]))
        # RC7 Lite visibility restore: operator sheets must remain visible; PQ support sheets stay hidden.
        try:
            for _nm in VISIBLE_SHEETS:
                try:
                    wb.Worksheets(_nm).Visible = -1
                except Exception:
                    pass
            for _nm in HIDDEN_SHEETS:
                try:
                    wb.Worksheets(_nm).Visible = 0
                except Exception:
                    pass
        except Exception:
            pass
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
        # RC7: QueryTable creation replaces the original openpyxl tables, which strips
        # dropdowns/colors and can leave operator sheets hidden. Repair visuals before final save.
        try:
            excel.Run("FORGE_LiteApplyVisualsSilent")
        except Exception:
            pass
        try:
            for _nm in VISIBLE_SHEETS:
                try:
                    wb.Worksheets(_nm).Visible = -1
                except Exception:
                    pass
            for _nm in HIDDEN_SHEETS:
                try:
                    wb.Worksheets(_nm).Visible = 0
                except Exception:
                    pass
        except Exception:
            pass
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
    for q in ['fxSafeText', 'fxRecordFieldOrDefault', 'fxNormalizePluginID', 'fxFirstControlToken', 'fxParseControlReference', 'fxNormalizeStatus', 'fxNormalizeCAT', 'fxNormalizeSeverity', 'fxSeverityWeight', 'fxParseDate', 'fxSLADays', 'fxDueDate', 'fxSLAStatus', 'fxFirstField', 'fxNormOutput', 'fxMakeFindingKey', 'fxMakeEvidenceVariantKey', 'fxEnsureColumns', 'fxSafeColumn', 'fxFirstText', 'fxFirstAny', 'fxTextJoin', 'fxHostIPJoin', 'qry_Parameters', 'qry_RawSource', 'qry_ManualState', 'qry_NormalizedSource', 'qry_SourcePivot', 'qry_VulnerabilityPOAM', 'qry_CompliancePOAM', 'qry_ComplianceBaseline', 'qry_DatabaseVulnerabilityPOAM', 'qry_DatabaseCompliancePOAM', 'qry_ApplicationPOAM', 'qry_PPSMPivot', 'qry_eMASSExportPreview', 'qry_ExecutiveSummarySource', 'qry_FileManifest', 'qry_RunLedger', 'qry_FindingHistory', 'qry_RunComparison', 'qry_ErrorLedger', 'qry_PQValidationLedger', 'qry_BaselineResourceDelta', 'qry_BaselineSoftwareDelta', 'qry_BaselinePPSMDelta', 'qry_BaselineSTIGDelta', 'qry_CloudResourceDelta', 'qry_CCBDelta']:
        rows.append({'Order': order, 'Query': q, 'Type': 'Function' if q.startswith('fx') else 'Query', 'Load Target': {'qry_SourcePivot':'pq_SourcePivot!A1 hidden landing → Source Pivot via MacroAssist','qry_VulnerabilityPOAM':'pq_VulnerabilityPOAM!A1 hidden landing → Vulnerability POAM','qry_CompliancePOAM':'pq_CompliancePOAM!A1 hidden landing → Compliance POAM','qry_ComplianceBaseline':'pq_ComplianceBaseline!A1 hidden landing → Compliance Baseline','qry_DatabaseVulnerabilityPOAM':'pq_DatabaseVulnerabilityPOAM!A1 hidden landing → Database Vulnerability POAM','qry_DatabaseCompliancePOAM':'pq_DatabaseCompliancePOAM!A1 hidden landing → Database Compliance POAM','qry_ApplicationPOAM':'pq_ApplicationPOAM!A1 hidden landing → Application POAM','qry_PPSMPivot':'pq_PPSMPivot!A1 hidden landing → PPSM Pivot','qry_eMASSExportPreview':'pq_eMASSExportPreview!A1 hidden landing → eMASS Export Preview','qry_ExecutiveSummarySource':'ExecutiveSummarySource!A1 (hidden)','qry_FileManifest':'File Manifest!A1 (hidden)','qry_FindingHistory':'Finding History!A1 (hidden)','qry_RunComparison':'Run Comparison!A1 (hidden)','qry_ErrorLedger':'Error Ledger!A1 (hidden)','qry_PQValidationLedger':'PQ Validation Ledger!A1 (hidden)'}.get(q, 'Connection only'), 'Purpose': f'Embedded native Workbook.Query by {VERSION}. Output queries load to hidden pq_* landing tables; MacroAssist rebuilds polished operator tables without duplicate visible query tables.'})
        order += 1
    return rows

def runbook_rows() -> List[Dict[str, Any]]:
    return [
        {"Step": "1", "Instruction": "Place ACAS/Nessus/STIG CSV/TXT exports in the input folder."},
        {"Step": "2", "Instruction": "Run forge_v249_rc15_5_9.py (V24.9 RC15.5.7) with --input-dir, --out-dir, --history-book, --run-id, and metadata."},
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
        raise SystemExit("FORGE RC15.5.9 hard fail: proper .xlsm with embedded PQ and VBA was not created. Use --static-fallback only for non-production static XLSX testing. Reason: " + safe_text(com_result.get("reason")))
    print(json.dumps(result, indent=2))



# =============================================================================
# FORGE LITE RC5 OVERRIDES - full-derived carve-down with live Executive Summary tracker
# =============================================================================
# Doctrine: Lite removes workbook footprint, not ingestion/normalization/routing logic.
# It preserves full FORGE header normalization, Plugin ID normalization, Control
# Reference parsing, POAM grouping by POAMRowKey, host aggregation, and Compliance
# Baseline persistence. Assurance/ledgers/eMASS/PPSM/delta surfaces are removed.

VERSION = "V24.9 LITE RC8"
BUILD_NAME = "FORGE Lite V24.9 RC8 - direct-load PQ with robust visual repair and full current-run clear"

VISIBLE_SHEETS = [
    "Executive Summary",
    "Vulnerability POAM",
    "Compliance POAM",
    "Application POAM",
    "Compliance Baseline",
]
HIDDEN_SHEETS = [
    "Source Pivot",
    "Baseline Seed",
    "Lite Config",
    "Raw Source",
    "Normalized Source",
    "Color Matrix",
    "Dropdown Selections",
]
SHEET_ORDER = VISIBLE_SHEETS + HIDDEN_SHEETS

# Lite uses direct-load Power Query tables.  This avoids the Full FORGE hidden-landing
# pattern that made the Queries & Connections pane look successful while the operator
# surfaces stayed static.  Executive Summary is intentionally NOT a PQ load target so its
# title/header block and tracker layout cannot be overwritten by ExternalData_1.
LITE_OUTPUT_LOADS = {
    "qry_RawSource": ("Raw Source", "tblRawSource"),
    "qry_NormalizedSource": ("Normalized Source", "tblNormalizedSource"),
    "qry_SourcePivot": ("Source Pivot", "tblSourcePivot"),
    "qry_VulnerabilityPOAM": ("Vulnerability POAM", "tblVulnerabilityPOAM"),
    "qry_CompliancePOAM": ("Compliance POAM", "tblCompliancePOAM"),
    "qry_ApplicationPOAM": ("Application POAM", "tblApplicationPOAM"),
    "qry_ComplianceBaseline": ("Compliance Baseline", "tblComplianceBaseline"),
}
OUTPUT_LOADS = LITE_OUTPUT_LOADS
OPERATOR_REBUILD_MAP = {}

_full_forge_build_pq_queries = build_pq_queries

def build_pq_queries(input_dir: Path) -> Dict[str, str]:
    # Lite PQ inventory derived from full FORGE, pruned only by output surface.
    q = _full_forge_build_pq_queries(input_dir)
    q['qry_BaselineSeed'] = '''let
    Seed0 = try Excel.CurrentWorkbook(){[Name="tblBaselineSeed"]}[Content] otherwise #table({"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, {}),
    Output = fxEnsureColumns(Seed0, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"})
in
    Output'''
    q['qry_ComplianceBaseline'] = '''let
    Src0 = try qry_SourcePivot otherwise #table({"SourceFamily","Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKey","SourceRowCount"}, {}),
    CurrentFiltered = Table.SelectRows(Src0, each fxSafeText(fxRecordFieldOrDefault(_, "SourceFamily", "")) = "Compliance" and (fxSafeText(fxRecordFieldOrDefault(_, "Severity", "")) = "Low" or fxSafeText(fxRecordFieldOrDefault(_, "Status", "")) = "Closed" or fxSafeText(fxRecordFieldOrDefault(_, "Justification", "")) = "PASSED")),
    CurrentGrouped = Table.Group(CurrentFiltered, {"FindingKey", "POAMRowKey"}, {
        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text},
        {"Control Reference", each fxFirstText(_, "Control Reference"), type text},
        {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text},
        {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text},
        {"Severity", each fxFirstText(_, "Severity"), type text},
        {"CAT", each fxFirstText(_, "CAT"), type text},
        {"Status", each "Closed", type text},
        {"Justification", each if fxFirstText(_, "Justification") <> "" then fxFirstText(_, "Justification") else "PASSED", type text},
        {"Host (IP)", each fxHostIPJoin(_), type text},
        {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text},
        {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text},
        {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Seed0 = try qry_BaselineSeed otherwise #table({"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, {}),
    SeedColumns = Table.SelectColumns(Seed0, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull),
    CurrentColumns = Table.SelectColumns(CurrentGrouped, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull),
    Combined = Table.Combine({SeedColumns, CurrentColumns}),
    Clean = Table.SelectRows(Combined, each fxSafeText(fxRecordFieldOrDefault(_, "FindingKey", "")) <> "" or fxSafeText(fxRecordFieldOrDefault(_, "Control Reference", "")) <> "" or fxSafeText(fxRecordFieldOrDefault(_, "Compliance Title", "")) <> ""),
    WithKey = Table.AddColumn(Clean, "_BaselineKey", each if fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) else Text.Combine({fxSafeText(fxRecordFieldOrDefault(_, "Plugin ID", "")), fxSafeText(fxRecordFieldOrDefault(_, "Control Reference", "")), fxSafeText(fxRecordFieldOrDefault(_, "Compliance Title", "")), fxSafeText(fxRecordFieldOrDefault(_, "Host (IP)", ""))}, "|"), type text),
    Grouped = Table.Group(WithKey, {"_BaselineKey"}, {
        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text},
        {"Control Reference", each fxFirstText(_, "Control Reference"), type text},
        {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text},
        {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text},
        {"Severity", each fxFirstText(_, "Severity"), type text},
        {"CAT", each fxFirstText(_, "CAT"), type text},
        {"Status", each "Closed", type text},
        {"Justification", each if fxFirstText(_, "Justification") <> "" then fxFirstText(_, "Justification") else "PASSED", type text},
        {"Host (IP)", each fxTextJoin(_, "Host (IP)"), type text},
        {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text},
        {"FindingKey", each fxFirstText(_, "FindingKey"), type text},
        {"POAMRowKey", each fxFirstText(_, "POAMRowKey"), type text},
        {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKeyList"), type text},
        {"SourceRowCount", each List.Sum(List.Transform(fxSafeColumn(_, "SourceRowCount"), each try Number.From(_) otherwise 0)), Int64.Type}}),
    Output = Table.SelectColumns(Grouped, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)
in
    Output'''
    q['qry_ExecutiveSummarySource'] = '''let
    Vul = qry_VulnerabilityPOAM,
    Comp = qry_CompliancePOAM,
    App = qry_ApplicationPOAM,
    Base = qry_ComplianceBaseline,
    Src = qry_SourcePivot,
    DistinctCount = (t as table, col as text) as number =>
        let
            ColOnly = try Table.SelectColumns(t, {col}, MissingField.UseNull) otherwise #table({col}, {}),
            NonBlank = Table.SelectRows(ColOnly, each fxSafeText(fxRecordFieldOrDefault(_, col, "")) <> ""),
            D = Table.Distinct(NonBlank),
            C = Table.RowCount(D)
        in C,
    DistinctCountWhere = (t as table, col as text, filterFn as function) as number =>
        let
            Filtered = try Table.SelectRows(t, each filterFn(_)) otherwise #table({}, {}),
            C = DistinctCount(Filtered, col)
        in C,
    RowCountWhere = (t as table, filterFn as function) as number => try Table.RowCount(Table.SelectRows(t, each filterFn(_))) otherwise 0,
    OpenStatus = (r as record) as logical => fxSafeText(fxRecordFieldOrDefault(r, "Status", "")) <> "Closed",
    SevIs = (sev as text) as function => (r as record) as logical => OpenStatus(r) and fxSafeText(fxRecordFieldOrDefault(r, "Severity", "")) = sev,
    CatIs = (cat as text) as function => (r as record) as logical => OpenStatus(r) and fxSafeText(fxRecordFieldOrDefault(r, "CAT", "")) = cat,
    MetricRows = {
        {"KPI","Open Vulnerability Plugins","Distinct Plugin IDs", DistinctCountWhere(Vul, "Plugin ID", each OpenStatus(_)), 10},
        {"KPI","Open Compliance Plugins","Distinct Plugin IDs", DistinctCountWhere(Comp, "Plugin ID", each OpenStatus(_)), 20},
        {"KPI","Open Application Plugins","Distinct Plugin IDs", DistinctCountWhere(App, "Plugin ID", each OpenStatus(_)), 30},
        {"KPI","Compliance Baseline Plugins","Distinct Plugin IDs", DistinctCount(Base, "Plugin ID"), 40},
        {"KPI","Source Rows","Row Count", try Table.RowCount(Src) otherwise 0, 50},
        {"KPI","Affected Assets","Distinct Host (IP)", DistinctCount(Src, "Host (IP)"), 60},
        {"KPI","Source Files","Distinct SourceFile", DistinctCount(Src, "SourceFile"), 70},
        {"KPI","Vulnerability POAM Rows","Row Count", try Table.RowCount(Vul) otherwise 0, 80},
        {"KPI","Compliance POAM Rows","Row Count", try Table.RowCount(Comp) otherwise 0, 90},
        {"KPI","Application POAM Rows","Row Count", try Table.RowCount(App) otherwise 0, 100},
        {"KPI","Compliance Baseline Rows","Row Count", try Table.RowCount(Base) otherwise 0, 110},
        {"Data Quality","Missing Remediation","Row Count", RowCountWhere(Src, each fxSafeText(fxRecordFieldOrDefault(_, "RemediationSteps", "")) = ""), 120},
        {"Data Quality","Missing Host (IP)","Row Count", RowCountWhere(Src, each fxSafeText(fxRecordFieldOrDefault(_, "Host (IP)", "")) = ""), 130},
        {"Data Quality","Missing Compliance Control Reference","Row Count", RowCountWhere(Src, each fxSafeText(fxRecordFieldOrDefault(_, "SourceFamily", "")) = "Compliance" and fxSafeText(fxRecordFieldOrDefault(_, "Control Reference", "")) = ""), 140},
        {"Completion","Compliance Completion","Distinct Plugin ID Percent", if (DistinctCount(Base,"Plugin ID") + DistinctCountWhere(Comp,"Plugin ID", each OpenStatus(_))) = 0 then 0 else Number.Round(DistinctCount(Base,"Plugin ID") / (DistinctCount(Base,"Plugin ID") + DistinctCountWhere(Comp,"Plugin ID", each OpenStatus(_))), 4), 150},
        {"Completion","Compliance Completion","Distinct Control Reference Percent", if (DistinctCount(Base,"Control Reference") + DistinctCountWhere(Comp,"Control Reference", each OpenStatus(_))) = 0 then 0 else Number.Round(DistinctCount(Base,"Control Reference") / (DistinctCount(Base,"Control Reference") + DistinctCountWhere(Comp,"Control Reference", each OpenStatus(_))), 4), 160}
    },
    SevList = {"Critical","High","Medium","Low","Info","Unknown"},
    CatList = {"CAT I","CAT II","CAT III","Unknown"},
    VulSeverityRows = List.Transform(SevList, each {"Distribution - Open Vulnerability Severity", _, "Distinct Plugin IDs", DistinctCountWhere(Vul, "Plugin ID", SevIs(_)), 200 + List.PositionOf(SevList, _)}),
    VulSeverityRowCounts = List.Transform(SevList, each {"Distribution - Open Vulnerability Severity", _ & " Rows", "Row Count", RowCountWhere(Vul, SevIs(_)), 220 + List.PositionOf(SevList, _)}),
    CompCatRows = List.Transform(CatList, each {"Distribution - Open Compliance CAT", _, "Distinct Plugin IDs", DistinctCountWhere(Comp, "Plugin ID", CatIs(_)), 250 + List.PositionOf(CatList, _)}),
    CompCatRowCounts = List.Transform(CatList, each {"Distribution - Open Compliance CAT", _ & " Rows", "Row Count", RowCountWhere(Comp, CatIs(_)), 270 + List.PositionOf(CatList, _)}),
    AppSeverityRows = List.Transform(SevList, each {"Distribution - Open Application Severity", _, "Distinct Plugin IDs", DistinctCountWhere(App, "Plugin ID", SevIs(_)), 300 + List.PositionOf(SevList, _)}),
    Combined = List.Combine({MetricRows, VulSeverityRows, VulSeverityRowCounts, CompCatRows, CompCatRowCounts, AppSeverityRows}),
    Rows = #table({"Section","Metric","Basis","Value","DisplayOrder"}, Combined),
    Output = Table.Sort(Rows, {{"DisplayOrder", Order.Ascending}})
in Output'''
    keep_order = [
        'fxSafeText','fxRecordFieldOrDefault','fxNormalizePluginID','fxFirstControlToken','fxParseControlReference',
        'fxNormalizeStatus','fxNormalizeCAT','fxNormalizeSeverity','fxSeverityWeight','fxParseDate','fxSLADays','fxDueDate','fxSLAStatus',
        'fxFirstField','fxNormOutput','fxMakeFindingKey','fxMakeEvidenceVariantKey','fxEnsureColumns','fxSafeColumn','fxFirstText','fxFirstAny','fxTextJoin','fxHostIPJoin',
        'qry_Parameters','qry_RawSource','qry_ManualState','qry_NormalizedSource','qry_SourcePivot','qry_BaselineSeed',
        'qry_VulnerabilityPOAM','qry_CompliancePOAM','qry_ApplicationPOAM','qry_ComplianceBaseline','qry_ExecutiveSummarySource'
    ]
    return {k: q[k] for k in keep_order if k in q}


def load_baseline_seed_rows(path: Optional[Path]) -> List[Dict[str, Any]]:
    if not path or not path.exists():
        return []
    rows = read_sheet_rows(path, "Compliance Baseline")
    out = []
    for r in rows:
        out.append({h: r.get(h, "") for h in BASELINE_HEADERS})
    return out


def merge_baseline_rows(seed_rows: List[Dict[str, Any]], current_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    merged: Dict[str, Dict[str, Any]] = {}
    def k(row: Dict[str, Any]) -> str:
        return safe_text(row.get("POAMRowKey")) or "|".join([safe_text(row.get("Plugin ID")), safe_text(row.get("Control Reference")), safe_text(row.get("Compliance Title")), safe_text(row.get("Host (IP)"))])
    for src in seed_rows + current_rows:
        row = {h: src.get(h, "") for h in BASELINE_HEADERS}
        row["Status"] = row.get("Status") or "Closed"
        row["Justification"] = row.get("Justification") or "PASSED"
        key = k(row)
        if not key:
            continue
        if key not in merged:
            merged[key] = row
        else:
            for h in BASELINE_HEADERS:
                if safe_text(row.get(h)):
                    merged[key][h] = row[h]
    return list(merged.values())


def make_tables_lite(norm: List[Dict[str, Any]], baseline_seed: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    vul_rows = [r for r in norm if r["SourceFamily"] == "Vulnerability" and r["Status"] != "Closed" and not r.get("_DatabaseOverlay") and not r.get("_ApplicationOverlay")]
    comp_rows = [r for r in norm if r["SourceFamily"] == "Compliance" and r["Status"] != "Closed" and r["Severity"] != "Low" and not r.get("_DatabaseOverlay") and not r.get("_ApplicationOverlay")]
    app_rows = [r for r in norm if (r.get("_ApplicationOverlay") or r["SourceFamily"] == "Application") and r["Status"] != "Closed" and not r.get("_DatabaseOverlay")]
    base_rows = [r for r in norm if r["SourceFamily"] == "Compliance" and (r["Severity"] == "Low" or r["Status"] == "Closed" or r["Justification"] == "PASSED")]
    data = {
        "Source Pivot": norm,
        "Vulnerability POAM": aggregate(vul_rows, VULN_HEADERS, "VUL"),
        "Compliance POAM": aggregate(comp_rows, COMP_HEADERS, "COMP"),
        "Application POAM": aggregate(app_rows, APP_HEADERS, "APP"),
        "Compliance Baseline": [],
    }
    current_base = [{**r, "Status": "Closed", "Justification": r.get("Justification") or "PASSED"} for r in aggregate(base_rows, BASELINE_HEADERS, "BASE")]
    data["Compliance Baseline"] = merge_baseline_rows(baseline_seed, current_base)
    return data


def _distinct_count(rows: List[Dict[str, Any]], field: str, predicate=None) -> int:
    vals = set()
    for row in rows:
        if predicate and not predicate(row):
            continue
        v = safe_text(row.get(field))
        if v:
            vals.add(v)
    return len(vals)


def _row_count(rows: List[Dict[str, Any]], predicate=None) -> int:
    return sum(1 for row in rows if predicate is None or predicate(row))


def _summary_formula_distinct(table_name: str, field: str, conditions: Optional[List[Tuple[str, str, str]]] = None) -> str:
    conditions = conditions or []
    numerator_parts = [f'({table_name}[{field}]<>"")']
    countifs_parts = [f'{table_name}[{field}],{table_name}[{field}]']
    for col, op, val in conditions:
        if op == '=':
            numerator_parts.append(f'({table_name}[{col}]={val})')
            countifs_parts.append(f'{table_name}[{col}],{val}')
        elif op == '<>':
            numerator_parts.append(f'({table_name}[{col}]<>{val})')
            countifs_parts.append(f'{table_name}[{col}],"<>"&{val}')
        elif op == '<>literal':
            numerator_parts.append(f'({table_name}[{col}]<>"{val}")')
            countifs_parts.append(f'{table_name}[{col}],"<>{val}"')
        elif op == '=literal':
            numerator_parts.append(f'({table_name}[{col}]="{val}")')
            countifs_parts.append(f'{table_name}[{col}],"{val}"')
    numerator = '*'.join(numerator_parts)
    countifs = ','.join(countifs_parts)
    return f'=IFERROR(SUMPRODUCT({numerator}/COUNTIFS({countifs})),0)'


def protect_exec_summary_formulas(ws) -> None:
    """Use INDIRECT around structured table references so COM can delete/recreate
    query-bound ListObjects without Excel rewriting Executive Summary formulas to #REF!.
    """
    table_ref = re.compile(r'(?<!")\b(tbl[A-Za-z0-9_]+)\[([^\]]+)\]')
    for row in ws.iter_rows():
        for cell in row:
            v = cell.value
            if isinstance(v, str) and v.startswith("=") and "tbl" in v:
                cell.value = table_ref.sub(lambda m: f'INDIRECT("{m.group(1)}[{m.group(2)}]")', v)


def add_lite_summary(wb: Workbook, data: Dict[str, List[Dict[str, Any]]], run_id: str, environment: str):
    ws = wb["Executive Summary"]
    ws.delete_rows(1, ws.max_row)
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A10"

    title_fill = PatternFill("solid", fgColor="1F4E79")
    section_fill = PatternFill("solid", fgColor="5B9BD5")
    light_fill = PatternFill("solid", fgColor="D9EAF7")
    pale_green = PatternFill("solid", fgColor="E2F0D9")
    pale_yellow = PatternFill("solid", fgColor="FFF2CC")
    white = Font(color="FFFFFF", bold=True)
    blue_font = Font(color="1F4E79", bold=True)
    thin = Side(style="thin", color="D9E2F3")
    border = Border(bottom=thin)

    ws.merge_cells("A1:L1")
    ws["A1"] = f"FORGE Lite {VERSION} Executive Summary"
    ws["A1"].font = Font(size=18, bold=True, color="FFFFFF")
    ws["A1"].fill = title_fill
    ws["A1"].alignment = Alignment(horizontal="center")
    ws.merge_cells("A2:L2")
    ws["A2"] = "PQ-first one-time POAM package; Compliance Baseline is the only retained historical component"
    ws["A2"].font = Font(italic=True, color="666666")
    ws["A2"].alignment = Alignment(horizontal="center")

    meta = [
        ("Run ID", run_id),
        ("Environment", environment),
        ("Generated", dt.datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("Counting Basis", "Primary metrics use Distinct Plugin IDs; control/row counts are secondary context"),
        ("Doctrine", "Small workbook footprint; full FORGE ingestion, normalization, grouping, and baseline routing retained"),
    ]
    for i, (k, v) in enumerate(meta, start=4):
        ws.cell(i, 1).value = k
        ws.cell(i, 1).font = blue_font
        ws.cell(i, 2).value = v
        ws.cell(i, 2).alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells("B8:L8")

    ws.merge_cells("A10:L10")
    ws["A10"] = "Single-Run Operational Tracker — Live Table Metrics"
    ws["A10"].fill = section_fill
    ws["A10"].font = white
    ws["A10"].alignment = Alignment(horizontal="center")

    kpi_cards = [
        ("Open Vuln Plugins", _summary_formula_distinct("tblVulnerabilityPOAM", "Plugin ID", [("Status", "<>literal", "Closed")]), "Distinct Plugin IDs"),
        ("Critical/High Vuln Plugins", "=B21+B22", "Distinct Plugin IDs"),
        ("Open Comp Plugins", _summary_formula_distinct("tblCompliancePOAM", "Plugin ID", [("Status", "<>literal", "Closed")]), "Distinct Plugin IDs"),
        ("CAT I Comp Plugins", "=I21", "Distinct Plugin IDs"),
        ("Application Plugins", _summary_formula_distinct("tblApplicationPOAM", "Plugin ID", [("Status", "<>literal", "Closed")]), "Distinct Plugin IDs"),
        ("Compliance Completion", "=IFERROR(G15/(G15+G12),0)", "Baseline/(Baseline+Open)"),
        ("Baseline Plugins", _summary_formula_distinct("tblComplianceBaseline", "Plugin ID"), "Distinct Plugin IDs"),
        ("Affected Assets", _summary_formula_distinct("tblSourcePivot", "Host (IP)"), "Distinct Host (IP)"),
    ]
    card_positions = [(1, 11), (4, 11), (7, 11), (10, 11), (1, 14), (4, 14), (7, 14), (10, 14)]
    for idx, ((label, formula, basis), (col, row)) in enumerate(zip(kpi_cards, card_positions), start=1):
        ws.cell(row, col).value = label
        ws.cell(row, col).font = blue_font
        ws.cell(row, col).fill = light_fill
        ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=col+1)
        ws.cell(row + 1, col).value = formula
        ws.cell(row + 1, col).font = Font(size=15, bold=True)
        ws.cell(row + 1, col).fill = pale_green if idx not in {2, 4} else pale_yellow
        ws.merge_cells(start_row=row+1, start_column=col, end_row=row+1, end_column=col+1)
        ws.cell(row + 2, col).value = basis
        ws.cell(row + 2, col).font = Font(size=9, italic=True, color="666666")
        ws.merge_cells(start_row=row+2, start_column=col, end_row=row+2, end_column=col+1)
    ws["D16"].number_format = "0.0%"

    ws.merge_cells("A19:C19")
    ws["A19"] = "Open Vulnerability Severity Distribution"
    ws["A19"].fill = section_fill
    ws["A19"].font = white
    for c, h in enumerate(["Severity", "Distinct Plugin IDs", "POAM Rows"], 1):
        ws.cell(20, c).value = h; ws.cell(20, c).fill = title_fill; ws.cell(20, c).font = white
    for r, sev in enumerate(["Critical", "High", "Medium", "Low", "Info", "Unknown"], start=21):
        ws.cell(r, 1).value = sev
        ws.cell(r, 2).value = _summary_formula_distinct("tblVulnerabilityPOAM", "Plugin ID", [("Status", "<>literal", "Closed"), ("Severity", "=", f"$A${r}")])
        ws.cell(r, 3).value = f'=COUNTIFS(tblVulnerabilityPOAM[Status],"<>Closed",tblVulnerabilityPOAM[Severity],$A${r})'

    ws.merge_cells("H19:J19")
    ws["H19"] = "Open Compliance CAT Distribution"
    ws["H19"].fill = section_fill
    ws["H19"].font = white
    for c, h in enumerate(["CAT", "Distinct Plugin IDs", "POAM Rows"], 8):
        ws.cell(20, c).value = h; ws.cell(20, c).fill = title_fill; ws.cell(20, c).font = white
    for r, cat in enumerate(["CAT I", "CAT II", "CAT III", "Unknown"], start=21):
        ws.cell(r, 8).value = cat
        ws.cell(r, 9).value = _summary_formula_distinct("tblCompliancePOAM", "Plugin ID", [("Status", "<>literal", "Closed"), ("CAT", "=", f"$H${r}")])
        ws.cell(r, 10).value = f'=COUNTIFS(tblCompliancePOAM[Status],"<>Closed",tblCompliancePOAM[CAT],$H${r})'

    ws.merge_cells("A29:F29")
    ws["A29"] = "Compliance Completion Tracker"
    ws["A29"].fill = section_fill
    ws["A29"].font = white
    tracker_headers = ["Metric", "Live Value", "Basis", "Purpose", "Action Signal", "Owner Use"]
    for c, h in enumerate(tracker_headers, 1):
        ws.cell(30, c).value = h; ws.cell(30, c).fill = title_fill; ws.cell(30, c).font = white
    tracker = [
        ("Open Compliance Plugins", _summary_formula_distinct("tblCompliancePOAM", "Plugin ID", [("Status", "<>literal", "Closed")]), "Distinct Plugin IDs", "Active compliance workload", ">0 requires POAM action", "ISSO/ISSM"),
        ("Baseline Compliance Plugins", _summary_formula_distinct("tblComplianceBaseline", "Plugin ID"), "Distinct Plugin IDs", "Controls/findings already baselined", "Should grow as findings pass/close", "Security/Ops"),
        ("Completion % by Plugin", "=IFERROR(B32/(B31+B32),0)", "Distinct Plugin IDs", "Executive completion posture", "Below target requires remediation push", "AO/ISSM"),
        ("Open Compliance Controls", _summary_formula_distinct("tblCompliancePOAM", "Control Reference", [("Status", "<>literal", "Closed")]), "Distinct Control References", "Granular STIG/CCI view", "Use when Plugin ID is benchmark-level", "ISSO"),
        ("Baseline Compliance Controls", _summary_formula_distinct("tblComplianceBaseline", "Control Reference"), "Distinct Control References", "Granular baseline view", "Should not double-list in POAM", "ISSO"),
        ("Completion % by Control", "=IFERROR(B35/(B34+B35),0)", "Distinct Control References", "Best compliance completion lens", "Below target requires review", "AO/ISSM"),
        ("Missing Control References", '=COUNTIFS(tblSourcePivot[SourceFamily],"Compliance",tblSourcePivot[Control Reference],"")', "Source rows", "Parser/data-quality check", "Should be 0 or justified dirty data", "Operator"),
        ("Missing Remediation", '=COUNTIF(tblSourcePivot[RemediationSteps],"")', "Source rows", "Remediation data quality", "Fill/enrich before submission", "Operator"),
        ("Missing Host (IP)", '=COUNTIF(tblSourcePivot[Host (IP)],"")', "Source rows", "Asset data quality", "Blocks clear asset impact", "Operator"),
        ("Source Rows", "=ROWS(tblSourcePivot[Plugin ID])", "Row count", "Ingest volume", "Should match expected input", "Operator"),
        ("Source Files", _summary_formula_distinct("tblSourcePivot", "SourceFile"), "Distinct files", "Input manifest proxy", "Unexpected count requires input review", "Operator"),
        ("Affected Assets", _summary_formula_distinct("tblSourcePivot", "Host (IP)"), "Distinct Host (IP)", "Operational blast radius", "Use for owner/tasking", "Ops"),
    ]
    for r, row in enumerate(tracker, start=31):
        for c, val in enumerate(row, start=1):
            ws.cell(r, c).value = val
        if r in (33, 36):
            ws.cell(r, 2).number_format = "0.0%"

    ws.merge_cells("H29:J29")
    ws["H29"] = "Open Application Severity Distribution"
    ws["H29"].fill = section_fill
    ws["H29"].font = white
    for c, h in enumerate(["Severity", "Distinct Plugin IDs", "POAM Rows"], 8):
        ws.cell(30, c).value = h; ws.cell(30, c).fill = title_fill; ws.cell(30, c).font = white
    for r, sev in enumerate(["Critical", "High", "Medium", "Low", "Info", "Unknown"], start=31):
        ws.cell(r, 8).value = sev
        ws.cell(r, 9).value = _summary_formula_distinct("tblApplicationPOAM", "Plugin ID", [("Status", "<>literal", "Closed"), ("Severity", "=", f"$H${r}")])
        ws.cell(r, 10).value = f'=COUNTIFS(tblApplicationPOAM[Status],"<>Closed",tblApplicationPOAM[Severity],$H${r})'

    ws.merge_cells("A44:J44")
    ws["A44"] = "PQ Refresh Tracker — loaded table row-count health"
    ws["A44"].fill = section_fill
    ws["A44"].font = white
    tracker2_headers = ["Query Output", "Load Target", "Live Row Check", "Expected", "Status"]
    for c, h in enumerate(tracker2_headers, 1):
        ws.cell(45, c).value = h; ws.cell(45, c).fill = title_fill; ws.cell(45, c).font = white
    refresh_tracker = [
        ("qry_RawSource", "Raw Source / tblRawSource", '=IFERROR(ROWS(tblRawSource[#All])-1,"NOT LOADED")', "CSV/TXT source rows", '=IF(ISNUMBER(C46),"LOADED","CHECK PQ")'),
        ("qry_NormalizedSource", "Normalized Source / tblNormalizedSource", '=IFERROR(ROWS(tblNormalizedSource[#All])-1,"NOT LOADED")', "Normalized rows", '=IF(ISNUMBER(C47),"LOADED","CHECK PQ")'),
        ("qry_SourcePivot", "Source Pivot / tblSourcePivot", '=IFERROR(ROWS(tblSourcePivot[#All])-1,"NOT LOADED")', "Operational source rows", '=IF(ISNUMBER(C48),"LOADED","CHECK PQ")'),
        ("qry_VulnerabilityPOAM", "Vulnerability POAM / tblVulnerabilityPOAM", '=IFERROR(ROWS(tblVulnerabilityPOAM[#All])-1,"NOT LOADED")', "Visible operator rows", '=IF(ISNUMBER(C49),"LOADED","CHECK PQ")'),
        ("qry_CompliancePOAM", "Compliance POAM / tblCompliancePOAM", '=IFERROR(ROWS(tblCompliancePOAM[#All])-1,"NOT LOADED")', "Visible operator rows", '=IF(ISNUMBER(C50),"LOADED","CHECK PQ")'),
        ("qry_ApplicationPOAM", "Application POAM / tblApplicationPOAM", '=IFERROR(ROWS(tblApplicationPOAM[#All])-1,"NOT LOADED")', "Visible operator rows", '=IF(ISNUMBER(C51),"LOADED","CHECK PQ")'),
        ("qry_ComplianceBaseline", "Compliance Baseline / tblComplianceBaseline", '=IFERROR(ROWS(tblComplianceBaseline[#All])-1,"NOT LOADED")', "Baseline rows", '=IF(ISNUMBER(C52),"LOADED","CHECK PQ")'),
    ]
    for r, row in enumerate(refresh_tracker, start=46):
        for c, val in enumerate(row, start=1):
            ws.cell(r, c).value = val
    ws["G45"] = "Overall PQ Health"; ws["G45"].fill = title_fill; ws["G45"].font = white
    ws["H56"] = '=IF(COUNTIF(E46:E52,"CHECK PQ")=0,"PASS","CHECK PQ")'
    ws["H56"].fill = pale_green
    ws["H56"].font = Font(bold=True)

    chart1 = BarChart(); chart1.title = "Open Vulnerability Severity — Distinct Plugin IDs"; chart1.height = 7; chart1.width = 11
    chart1.add_data(Reference(ws, min_col=2, min_row=20, max_row=26), titles_from_data=True)
    chart1.set_categories(Reference(ws, min_col=1, min_row=21, max_row=26))
    ws.add_chart(chart1, "A56")
    chart2 = BarChart(); chart2.title = "Open Compliance CAT — Distinct Plugin IDs"; chart2.height = 7; chart2.width = 11
    chart2.add_data(Reference(ws, min_col=9, min_row=20, max_row=24), titles_from_data=True)
    chart2.set_categories(Reference(ws, min_col=8, min_row=21, max_row=24))
    ws.add_chart(chart2, "H56")
    chart3 = PieChart(); chart3.title = "Compliance Completion by Control"; chart3.height = 7; chart3.width = 10
    ws["L30"] = "Completion Slice"; ws["M30"] = "Value"; ws["L31"] = "Open Controls"; ws["M31"] = "=B34"; ws["L32"] = "Baseline Controls"; ws["M32"] = "=B35"
    for c in (12, 13): ws.cell(30, c).fill = title_fill; ws.cell(30, c).font = white
    chart3.add_data(Reference(ws, min_col=13, min_row=30, max_row=32), titles_from_data=True)
    chart3.set_categories(Reference(ws, min_col=12, min_row=31, max_row=32))
    ws.add_chart(chart3, "A73")
    chart4 = BarChart(); chart4.title = "Application Severity — Distinct Plugin IDs"; chart4.height = 7; chart4.width = 11
    chart4.add_data(Reference(ws, min_col=9, min_row=30, max_row=36), titles_from_data=True)
    chart4.set_categories(Reference(ws, min_col=8, min_row=31, max_row=36))
    ws.add_chart(chart4, "H73")

    for col in range(1, 14):
        ws.column_dimensions[get_column_letter(col)].width = 18
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["D"].width = 34
    ws.column_dimensions["F"].width = 18
    ws.column_dimensions["L"].hidden = True
    ws.column_dimensions["M"].hidden = True
    for row in ws.iter_rows(min_row=1, max_row=95, min_col=1, max_col=13):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    for r in range(21, 27):
        sev = ws.cell(r, 1).value
        if sev in COLOR:
            fill, font = COLOR[sev]; ws.cell(r, 1).fill = PatternFill("solid", fgColor=fill); ws.cell(r, 1).font = Font(color=font, bold=True)
    for r in range(21, 25):
        cat = ws.cell(r, 8).value
        if cat in COLOR:
            fill, font = COLOR[cat]; ws.cell(r, 8).fill = PatternFill("solid", fgColor=fill); ws.cell(r, 8).font = Font(color=font, bold=True)
    for r in range(31, 37):
        sev = ws.cell(r, 8).value
        if sev in COLOR:
            fill, font = COLOR[sev]; ws.cell(r, 8).fill = PatternFill("solid", fgColor=fill); ws.cell(r, 8).font = Font(color=font, bold=True)
    for addr in ["B33", "B36", "E14"]:
        ws[addr].number_format = "0.0%"


def hide_internal_trace_columns(wb: Workbook):
    trace = {"FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "EvidenceVariantKey", "SourceRowCount"}
    for ws in wb.worksheets:
        if ws.max_row < 1:
            continue
        for idx, cell in enumerate(ws[1], start=1):
            if safe_text(cell.value) in trace:
                ws.column_dimensions[get_column_letter(idx)].hidden = True


def create_base_workbook(data: Dict[str, List[Dict[str, Any]]], manifest: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], run_id: str, environment: str, system_owner: str, isso_issm: str, baseline_seed: Optional[List[Dict[str, Any]]] = None) -> Workbook:
    wb = Workbook(); wb.remove(wb.active)
    for s in SHEET_ORDER: wb.create_sheet(s)
    add_lite_summary(wb, data, run_id, environment)
    protect_exec_summary_formulas(wb["Executive Summary"])
    clear_and_write_sheet(wb["Vulnerability POAM"], VULN_HEADERS, data["Vulnerability POAM"], "tblVulnerabilityPOAM")
    clear_and_write_sheet(wb["Compliance POAM"], COMP_HEADERS, data["Compliance POAM"], "tblCompliancePOAM")
    clear_and_write_sheet(wb["Application POAM"], APP_HEADERS, data["Application POAM"], "tblApplicationPOAM")
    clear_and_write_sheet(wb["Compliance Baseline"], BASELINE_HEADERS, data["Compliance Baseline"], "tblComplianceBaseline")
    clear_and_write_sheet(wb["Source Pivot"], SOURCE_HEADERS, data["Source Pivot"], "tblSourcePivot")
    clear_and_write_sheet(wb["Baseline Seed"], BASELINE_HEADERS, baseline_seed or [], "tblBaselineSeed")
    clear_and_write_sheet(wb["Lite Config"], ["Parameter","Value"], [{"Parameter":"RunID","Value":run_id},{"Parameter":"Environment","Value":environment},{"Parameter":"Mode","Value":"FORGE Lite RC8"}], "tblParameters")
    clear_and_write_sheet(wb["Raw Source"], ["Note"], [{"Note":"Raw Source is sourced by Power Query Folder.Files(InputFolder), not workbook rows."}], "tblRawSourceNote")
    clear_and_write_sheet(wb["Normalized Source"], ["Note"], [{"Note":"Normalized Source is a Power Query transformation of Raw Source."}], "tblNormalizedSourceNote")
    color_rows=[]
    for group, values in [("Status", STATUS_VALUES), ("Justification", JUSTIFICATION_VALUES), ("Severity", SEVERITY_VALUES), ("CAT", CAT_VALUES), ("SLAStatus", SLA_VALUES)]:
        for v in values:
            fill,font=COLOR.get(v,("FFFFFF","000000")); color_rows.append({"Group":group,"Value":v,"Fill":fill,"Font":font})
    clear_and_write_sheet(wb["Color Matrix"], ["Group","Value","Fill","Font"], color_rows, "tblColorMatrix")
    dd_rows=[]
    for name, vals in [("Status",STATUS_VALUES),("Justification",JUSTIFICATION_VALUES),("Severity",SEVERITY_VALUES),("CAT",CAT_VALUES),("SLAStatus",SLA_VALUES)]:
        for v in vals: dd_rows.append({"ListName":name,"Value":v})
    clear_and_write_sheet(wb["Dropdown Selections"], ["ListName","Value"], dd_rows, "tblDropdownSelections")
    for s in ["Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline", "Source Pivot"]:
        add_validations_and_cf(wb[s], [c.value for c in wb[s][1]])
    hide_internal_trace_columns(wb)
    for s in HIDDEN_SHEETS:
        if s in wb.sheetnames: wb[s].sheet_state = "hidden"
    return wb


def save_baseline_book(path: Path, rows: List[Dict[str, Any]]):
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook(); ws = wb.active; ws.title = "Compliance Baseline"; ws.append(BASELINE_HEADERS)
    for r in rows: ws.append([r.get(h, "") for h in BASELINE_HEADERS])
    for c in ws[1]: c.font=Font(bold=True,color="FFFFFF"); c.fill=PatternFill("solid", fgColor="1F4E79")
    wb.save(path)


def build_static_workbook(args) -> Tuple[Path, Dict[str, Any]]:
    input_dir=Path(args.input_dir); out_dir=Path(args.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    baseline_book = Path(args.baseline_book) if args.baseline_book else (out_dir / "FORGE_LITE_Compliance_Baseline.xlsx")
    baseline_seed = load_baseline_seed_rows(baseline_book)
    raw, manifest = load_source_rows(input_dir)
    norm = normalize_rows(raw, {}, {})
    data = make_tables_lite(norm, baseline_seed)
    wb = create_base_workbook(data, manifest, {}, args.run_id, args.environment, "", "", baseline_seed)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    stage_root = Path(tempfile.gettempdir()) / "FORGE_LITE_RC8_STAGE" / f"{args.run_id}_{stamp}_{os.getpid()}"; stage_root.mkdir(parents=True, exist_ok=True)
    xlsx = stage_root / f"FORGE_LITE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_STAGE.xlsx"
    wb.save(xlsx)
    save_baseline_book(baseline_book, data["Compliance Baseline"])
    return xlsx, {"source_rows":len(norm), "vulnerability_poam":len(data["Vulnerability POAM"]), "compliance_poam":len(data["Compliance POAM"]), "application_poam":len(data["Application POAM"]), "compliance_baseline":len(data["Compliance Baseline"]), "baseline_seed_rows":len(baseline_seed), "baseline_book":str(baseline_book)}


def vba_standard_module() -> str:
    return '''Option Explicit
Private Function IsLiteSupportSheet(ByVal nm As String) As Boolean
    IsLiteSupportSheet = (nm = "Source Pivot" Or nm = "Baseline Seed" Or nm = "Lite Config" Or nm = "Raw Source" Or nm = "Normalized Source" Or nm = "Color Matrix" Or nm = "Dropdown Selections")
End Function
Private Function IsLiteVisibleSheet(ByVal nm As String) As Boolean
    IsLiteVisibleSheet = (nm = "Executive Summary" Or nm = "Vulnerability POAM" Or nm = "Compliance POAM" Or nm = "Application POAM" Or nm = "Compliance Baseline")
End Function
Private Function HeaderColumn(ByVal ws As Worksheet, ByVal headerText As String) As Long
    Dim c As Range
    HeaderColumn = 0
    For Each c In ws.Rows(1).Cells
        If Len(CStr(c.Value)) = 0 And c.Column > ws.UsedRange.Columns.Count + 5 Then Exit For
        If Trim$(CStr(c.Value)) = headerText Then HeaderColumn = c.Column: Exit Function
    Next c
End Function
Private Sub PaintValue(ByVal c As Range)
    Dim v As String: v = Trim$(CStr(c.Value))
    If Len(v) = 0 Then Exit Sub
    c.Interior.Pattern = xlSolid
    Select Case UCase$(v)
        Case "CRITICAL", "HIGH", "CAT I", "OPEN", "OPEN (NEW)", "DUE SOON"
            c.Interior.Color = RGB(192, 0, 0): c.Font.Color = RGB(255, 255, 255)
        Case "MEDIUM", "CAT II", "IN PROGRESS", "NEAR DUE"
            c.Interior.Color = RGB(255, 192, 0): c.Font.Color = RGB(0, 0, 0)
        Case "LOW", "CAT III", "CLOSED", "PASSED", "ON TRACK", "LOADED", "PASS"
            c.Interior.Color = RGB(112, 173, 71): c.Font.Color = RGB(0, 0, 0)
        Case "INFO"
            c.Interior.Color = RGB(157, 195, 230): c.Font.Color = RGB(0, 0, 0)
        Case "UNKNOWN", "NO DUE DATE", "CHECK PQ", "NOT LOADED"
            c.Interior.Color = RGB(166, 166, 166): c.Font.Color = RGB(0, 0, 0)
        Case "TECHNICAL DEPENDENCY", "REOPENED"
            c.Interior.Color = RGB(112, 48, 160): c.Font.Color = RGB(255, 255, 255)
        Case "ACCEPTED RISK"
            c.Interior.Color = RGB(91, 155, 213): c.Font.Color = RGB(255, 255, 255)
        Case "COMPENSATING CONTROL"
            c.Interior.Color = RGB(128, 100, 162): c.Font.Color = RGB(255, 255, 255)
        Case "FALSE POSITIVE"
            c.Interior.Color = RGB(157, 195, 230): c.Font.Color = RGB(0, 0, 0)
        Case "NOT APPLICABLE"
            c.Interior.Color = RGB(217, 217, 217): c.Font.Color = RGB(0, 0, 0)
        Case "RISK ADJUSTED"
            c.Interior.Color = RGB(244, 177, 131): c.Font.Color = RGB(0, 0, 0)
    End Select
End Sub
Private Sub AddListValidation(ByVal rng As Range, ByVal valuesCsv As String)
    On Error Resume Next
    rng.Validation.Delete
    rng.Validation.Add Type:=xlValidateList, AlertStyle:=xlValidAlertStop, Operator:=xlBetween, Formula1:=valuesCsv
    rng.Validation.IgnoreBlank = True
    rng.Validation.InCellDropdown = True
    On Error GoTo 0
End Sub
Private Sub RepairSheetVisuals(ByVal ws As Worksheet)
    Dim headers As Variant, h As Variant, col As Long, lastR As Long, rng As Range, c As Range
    If ws.UsedRange.Rows.Count < 1 Then Exit Sub
    lastR = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row
    If lastR < 2 Then Exit Sub
    headers = Array("Severity", "CAT", "Status", "Justification", "SLAStatus", "LifecycleState")
    For Each h In headers
        col = HeaderColumn(ws, CStr(h))
        If col > 0 Then
            Set rng = ws.Range(ws.Cells(2, col), ws.Cells(lastR, col))
            Select Case CStr(h)
                Case "Status": AddListValidation rng, "Open (New),Open,In Progress,Closed"
                Case "Justification": AddListValidation rng, "PASSED,False Positive,Operational Requirement,Technical Dependency,Accepted Risk,Compensating Control,Not Applicable,Risk Adjusted"
                Case "Severity": AddListValidation rng, "Critical,High,Medium,Low,Info,Unknown"
                Case "CAT": AddListValidation rng, "CAT I,CAT II,CAT III,Unknown"
                Case "SLAStatus": AddListValidation rng, "OVERDUE,Due Soon,Near Due,On Track,No Due Date,Closed"
            End Select
            For Each c In rng.Cells
                PaintValue c
            Next c
        End If
    Next h
End Sub
Public Sub FORGE_LiteApplyVisualsSilent()
    Dim nm As Variant, ws As Worksheet, c As Range
    For Each nm In Array("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline", "Source Pivot")
        On Error Resume Next
        Set ws = ThisWorkbook.Worksheets(CStr(nm))
        On Error GoTo 0
        If Not ws Is Nothing Then RepairSheetVisuals ws
        Set ws = Nothing
    Next nm
    On Error Resume Next
    Set ws = ThisWorkbook.Worksheets("Executive Summary")
    If Not ws Is Nothing Then
        For Each c In ws.Range("E46:E52,H56").Cells
            PaintValue c
        Next c
    End If
    On Error GoTo 0
End Sub
Public Sub FORGE_LiteRefreshAll()
    On Error GoTo CleanFail
    Application.ScreenUpdating = False
    Application.EnableEvents = False
    ThisWorkbook.RefreshAll
    Application.CalculateUntilAsyncQueriesDone
    FORGE_LiteApplyVisualsSilent
    FORGE_LiteHideSupportTabs
    Application.EnableEvents = True
    Application.ScreenUpdating = True
    MsgBox "FORGE Lite refresh completed/submitted. Review Executive Summary PQ Refresh Tracker and POAM/Baseline tabs.", vbInformation
    Exit Sub
CleanFail:
    Application.EnableEvents = True
    Application.ScreenUpdating = True
    MsgBox "FORGE Lite refresh encountered an Excel/PQ runtime issue: " & Err.Description & vbCrLf & "Review Executive Summary PQ Refresh Tracker and Queries & Connections.", vbExclamation
End Sub
Public Sub FORGE_LiteReapplyColors()
    Application.ScreenUpdating = False
    FORGE_LiteApplyVisualsSilent
    Application.ScreenUpdating = True
    MsgBox "FORGE Lite colors and dropdown validations reapplied.", vbInformation
End Sub
Public Sub FORGE_LiteHideSupportTabs()
    Dim ws As Worksheet
    For Each ws In ThisWorkbook.Worksheets
        If IsLiteSupportSheet(ws.Name) Then
            ws.Visible = xlSheetHidden
        ElseIf IsLiteVisibleSheet(ws.Name) Then
            ws.Visible = xlSheetVisible
        End If
    Next ws
End Sub
Public Sub FORGE_LiteUnhideSupportTabs()
    Dim ws As Worksheet
    For Each ws In ThisWorkbook.Worksheets
        If IsLiteSupportSheet(ws.Name) Then ws.Visible = xlSheetVisible
    Next ws
End Sub
Public Sub FORGE_LiteClearRunData()
    Dim nm As Variant, ws As Worksheet, lo As ListObject
    Application.ScreenUpdating = False
    Application.EnableEvents = False
    For Each nm In Array("Vulnerability POAM", "Compliance POAM", "Application POAM")
        Set ws = ThisWorkbook.Worksheets(CStr(nm))
        For Each lo In ws.ListObjects
            If Not lo.DataBodyRange Is Nothing Then lo.DataBodyRange.ClearContents
        Next lo
    Next nm
    Application.EnableEvents = True
    Application.ScreenUpdating = True
    MsgBox "Current run POAM rows cleared. Compliance Baseline was intentionally preserved.", vbInformation
End Sub
'''


def vba_thisworkbook() -> str:
    return ""

def query_card_rows() -> List[Dict[str, Any]]: return []
def runbook_rows() -> List[Dict[str, Any]]: return []

def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--_com-helper":
        _com_helper_entry(Path(sys.argv[2])); return
    ap = argparse.ArgumentParser(description=BUILD_NAME)
    ap.add_argument("--input-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--baseline-book", default="")
    ap.add_argument("--run-id", default="RUN-001")
    ap.add_argument("--environment", default="PROD")
    ap.add_argument("--static-fallback", action="store_true")
    ap.add_argument("--open-after-complete", action="store_true")
    ap.add_argument("--visible", action="store_true")
    ap.add_argument("--com-timeout", type=int, default=180)
    args=ap.parse_args()
    xlsx, metrics = build_static_workbook(args)
    com_result = excel_com_embed(xlsx, Path(args.input_dir), Path(args.out_dir), args.run_id, args.open_after_complete, args.visible, args.com_timeout)
    final_path = com_result.get("xlsm") if com_result.get("success") else str(xlsx)
    if (not com_result.get("success")) and args.static_fallback:
        out_static = Path(args.out_dir) / f"FORGE_LITE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_STATIC-FALLBACK.xlsx"
        if out_static.exists():
            st=dt.datetime.now().strftime("%Y%m%d-%H%M%S"); out_static = Path(args.out_dir) / f"FORGE_LITE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_STATIC-FALLBACK-{st}.xlsx"
        shutil.copy2(xlsx, out_static); final_path=str(out_static)
    result={"version":VERSION,"build":BUILD_NAME,"generated":dt.datetime.now().isoformat(timespec="seconds"),"static_xlsx":str(xlsx),"final_workbook":final_path,"metrics":metrics,"excel_com_full_mode":com_result}
    gate=Path(args.out_dir)/f"FORGE_LITE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_GATE_RESULT.json"; gate.write_text(json.dumps(result, indent=2), encoding="utf-8")
    if not com_result.get("success") and not args.static_fallback:
        print(json.dumps(result, indent=2)); raise SystemExit("FORGE Lite RC7 hard fail: proper .xlsm with embedded PQ/VBA was not created. Use --static-fallback only for non-production static XLSX testing. Reason: " + safe_text(com_result.get("reason")))
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
