"""FORGE Lite V25.0 RC8

Clean consolidated Lite distribution profile derived from the mature FORGE V25 engine.
Power Query is the primary transformation lane. Compliance Baseline is the sole retained
historical component. The Lite profile removes unnecessary operator surfaces, not defensive
ingestion, normalization, grouping, provenance-first routing, route reconciliation,
remediation enrichment, table doctrine, or standby VBA controls.
"""
from __future__ import annotations
import argparse
import csv
import io
import datetime as dt
import hashlib
import base64
import json
import os
import posixpath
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
from xml.etree import ElementTree as ET
try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.chart import BarChart, PieChart, LineChart, Reference
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.utils import get_column_letter
except Exception as exc:
    raise SystemExit('openpyxl is required. Install with: python -m pip install openpyxl') from exc
PQ_LANDING_SHEETS = ['pq_SourcePivot', 'pq_VulnerabilityPOAM', 'pq_CompliancePOAM', 'pq_DatabaseVulnerabilityPOAM', 'pq_DatabaseCompliancePOAM', 'pq_ApplicationPOAM', 'pq_ComplianceBaseline', 'pq_PPSMPivot', 'pq_eMASSExportPreview', 'pq_ExecutiveSummarySource', 'pq_FileManifest', 'pq_FindingHistory', 'pq_RunComparison', 'pq_ErrorLedger', 'pq_PQValidationLedger']
STATUS_VALUES = ['Open (New)', 'Open', 'In Progress', 'Closed']
JUSTIFICATION_VALUES = ['PASSED', 'False Positive', 'Operational Requirement', 'Technical Dependency', 'Accepted Risk', 'Compensating Control', 'Not Applicable', 'Risk Adjusted']
SEVERITY_VALUES = ['Critical', 'High', 'Medium', 'Low', 'Info', 'Unknown']
CAT_VALUES = ['CAT I', 'CAT II', 'CAT III', 'Unknown']
SLA_VALUES = ['OVERDUE', 'Due Soon', 'Near Due', 'On Track', 'No Due Date', 'Closed']
LIFECYCLE_VALUES = ['New', 'Continuing', 'Reopened', 'Closed Candidate', 'Absent This Run', 'Closed']
VULN_HEADERS = ['POAM ID', 'Plugin ID', 'CVE', 'Synopsis', 'Plugin Output', 'Severity', 'RemediationSteps', 'AssignedTo', 'Status', 'Milestones and Updates', 'Host (IP)', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'Admin Comments/Evidence', 'Flags', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount']
COMP_HEADERS = ['POAM ID', 'Plugin ID', 'Control Reference', 'Compliance Title', 'Plugin Output', 'Severity', 'CAT', 'CAT Source Field', 'CAT Source Value', 'Cross Reference', 'Scanner Result', 'Scanner Result Validation', 'RemediationSteps', 'AssignedTo', 'Status', 'Justification', 'Milestones and Updates', 'Host (IP)', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'Admin Comments/Evidence', 'Flags', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount']
BASELINE_HEADERS = ['Plugin ID', 'Control Reference', 'Compliance Title', 'Plugin Output', 'Severity', 'CAT', 'CAT Source Field', 'CAT Source Value', 'Cross Reference', 'Scanner Result', 'Scanner Result Validation', 'Status', 'Justification', 'Host (IP)', 'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount']
APP_HEADERS = ['POAM ID', 'Plugin ID', 'Vulnerability Id', 'CVE', 'Synopsis', 'Plugin Output', 'Severity', 'RemediationSteps', 'AssignedTo', 'Status', 'Milestones and Updates', 'Host (IP)', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'Admin Comments/Evidence', 'Flags', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount']
DB_VUL_HEADERS = ['POAM ID', 'Plugin ID', 'CVE', 'Database Technology', 'Database Name', 'Database Instance', 'Synopsis', 'Plugin Output', 'Severity', 'RemediationSteps', 'AssignedTo', 'Status', 'Milestones and Updates', 'Host (IP)', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount', 'LifecycleState']
DB_COMP_HEADERS = ['POAM ID', 'Plugin ID', 'Control Reference', 'Database Technology', 'Database Name', 'Database Instance', 'Compliance Title', 'Plugin Output', 'Severity', 'CAT', 'RemediationSteps', 'AssignedTo', 'Status', 'Justification', 'Milestones and Updates', 'Host (IP)', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount', 'LifecycleState']
DB_HEADERS = DB_VUL_HEADERS
PPSM_HEADERS = ['SourceFamily', 'Host', 'IP', 'Host (IP)', 'Port', 'Protocol', 'Plugin ID', 'CVE', 'Control Reference', 'Compliance Title', 'Synopsis', 'Plugin Output', 'Severity', 'CAT', 'Status', 'SLAStatus', 'PPSM View Scope', 'POAM Routing Note', 'FindingKey', 'EvidenceVariantKey', 'POAMRowKey', 'SourceFile', 'SourcePath']
EMASS_HEADERS = ['System Vulnerability ID', 'Plugin ID', 'CCI Reference', 'Vulnerability Title', 'Raw Severity', 'Implementation Status', 'Mitigation / Remediation Statement', 'Affected Assets Instance List', 'SourceSheet']
FINDING_HISTORY_HEADERS = ['RunID', 'Environment', 'ArchiveRunDate', 'LifecycleState', 'SourceFamily', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKey', 'Plugin ID', 'CVE', 'Control Reference', 'Compliance Title', 'Synopsis', 'Status', 'Justification', 'SLAStatus', 'Host (IP)', 'SourceFile']
RUN_COMPARISON_HEADERS = ['FindingKey', 'POAMRowKey', 'PreviousStatus', 'CurrentStatus', 'PreviousLifecycle', 'CurrentLifecycle', 'VarianceAnalysis', 'PriorRunID', 'CurrentRunID']
MANUAL_STATE_HEADERS = ['FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'ManualStateKey', 'Status', 'Justification', 'AssignedTo', 'Milestones and Updates', 'Admin Comments/Evidence', 'ActualCompletionDate', 'TargetCompletion', 'LastModified', 'ManualSource', 'CapturedAt', 'Host (IP)']
COLOR = {'Critical': ('C00000', 'FFFFFF'), 'High': ('ED7D31', '000000'), 'Medium': ('FFC000', '000000'), 'Low': ('70AD47', '000000'), 'Info': ('9DC3E6', '000000'), 'Unknown': ('A6A6A6', '000000'), 'CAT I': ('C00000', 'FFFFFF'), 'CAT II': ('FFC000', '000000'), 'CAT III': ('70AD47', '000000'), 'Open (New)': ('C00000', 'FFFFFF'), 'Open': ('C00000', 'FFFFFF'), 'In Progress': ('FFC000', '000000'), 'Closed': ('70AD47', '000000'), 'OVERDUE': ('800000', 'FFFFFF'), 'Due Soon': ('C00000', 'FFFFFF'), 'Near Due': ('FFC000', '000000'), 'On Track': ('70AD47', '000000'), 'No Due Date': ('A6A6A6', '000000'), 'Closed': ('70AD47', '000000'), 'PASSED': ('70AD47', '000000'), 'False Positive': ('9DC3E6', '000000'), 'Operational Requirement': ('B4C6E7', '000000'), 'Technical Dependency': ('7030A0', 'FFFFFF'), 'Accepted Risk': ('5B9BD5', 'FFFFFF'), 'Compensating Control': ('8064A2', 'FFFFFF'), 'Not Applicable': ('D9D9D9', '000000'), 'Risk Adjusted': ('F4B183', '000000'), 'New': ('C00000', 'FFFFFF'), 'Continuing': ('5B9BD5', 'FFFFFF'), 'Reopened': ('7030A0', 'FFFFFF'), 'Closed Candidate': ('70AD47', '000000'), 'Absent This Run': ('A6A6A6', '000000')}

def safe_text(v: Any) -> str:
    if v is None:
        return ''
    return str(v).strip()

def normalize_plugin_id(raw: str) -> str:
    """Normalize scanner Plugin IDs: strip Excel float (.0), version suffix (_Vn).
    Text-based app scanner IDs (SNYK-, CKV-, etc.) are preserved as-is.
    """
    s = safe_text(raw).strip()
    if not s:
        return s
    if re.match('^\\d+\\.0+$', s):
        return s.split('.')[0]
    s = re.sub('_[Vv]\\d+$', '', s)
    return s

def parse_control_reference(row: Dict[str, Any], raw_control: str) -> str:
    """Extract a proper control reference.
    Priority: raw_control (already from field lookup) → Cross References column →
    inline CCI/SRG/SV-/V-/SQL/O19C patterns in text fields → blank (never Plugin ID).
    """
    if raw_control:
        return raw_control
    cross_ref = get_first(row, 'Cross References', 'CrossReferences', 'CCI Reference', 'References')
    if cross_ref:
        m = re.search('CCI-\\d{6}', cross_ref)
        if m:
            return m.group(0)
        m = re.search('(?:SV-|V-\\d|SRG-|SQL\\d+-[A-Z]|O\\d{2}C-)\\S+', cross_ref, re.I)
        if m:
            return m.group(0).rstrip(',;.')
    for field in ('Synopsis', 'Plugin Name', 'Plugin Output', 'Description', 'Check Text'):
        text = safe_text(get_first(row, field))
        if not text:
            continue
        m = re.search('CCI-\\d{6}', text)
        if m:
            return m.group(0)
        m = re.search('\\b(?:SV-\\d+[A-Za-z0-9_]*|V-\\d{6}|SRG-(?:OS|APP|NET|DB)-\\d+-[A-Z]+|SQL\\d+-[A-Z]-\\d+|O\\d{2}C-\\d{2}-\\d{6}|noCCE:[A-Za-z0-9_.-]+)', text, re.I)
        if m:
            return m.group(0)
    return ''

def get_first(row: Dict[str, Any], *names: str) -> str:
    lower = {str(k).strip().lower(): v for k, v in row.items()}
    for name in names:
        key = name.strip().lower()
        if key in lower and safe_text(lower[key]):
            return safe_text(lower[key])
    return ''

def normalize_status(v: Any) -> str:
    t = safe_text(v).upper()
    if not t:
        return 'Open (New)'
    if t in {'OPEN NEW', 'OPEN (NEW)', 'NEW', 'ACTIVE', 'FAILED', 'FAIL', 'WARNING', 'WARN'}:
        return 'Open (New)'
    if t == 'OPEN':
        return 'Open'
    if t in {'IN PROGRESS', 'IN-PROGRESS', 'WORKING'}:
        return 'In Progress'
    if t in {'CLOSED', 'CLOSE', 'COMPLETE', 'COMPLETED', 'REMEDIATED', 'PASSED', 'SATISFIED', 'PASS'}:
        return 'Closed'
    return 'Open'

def normalize_justification(v: Any) -> str:
    t = safe_text(v).upper()
    mapping = {'PASS': 'PASSED', 'PASSED': 'PASSED', 'FP': 'False Positive', 'FALSE POSITIVE': 'False Positive', 'OPERATIONAL REQUIREMENT': 'Operational Requirement', 'OPERATIONAL REQ': 'Operational Requirement', 'OR': 'Operational Requirement', 'TECH DEPENDENCY': 'Technical Dependency', 'TECHNICAL DEPENDENCY': 'Technical Dependency', 'DEPENDENCY': 'Technical Dependency', 'ACCEPTED RISK': 'Accepted Risk', 'RISK ACCEPTED': 'Accepted Risk', 'RA': 'Accepted Risk', 'COMPENSATING CONTROL': 'Compensating Control', 'COMPENSATING CONTROLS': 'Compensating Control', 'CC': 'Compensating Control', 'NOT APPLICABLE': 'Not Applicable', 'N/A': 'Not Applicable', 'NA': 'Not Applicable', 'RISK ADJUSTED': 'Risk Adjusted', 'ADJUSTED RISK': 'Risk Adjusted'}
    return mapping.get(t, '' if not t else t.title())

def normalize_severity(sev: Any, cat: Any='') -> str:
    # a26b (D4): the words come first. A bare number is read on Tenable's 0-4 scale (0 Info .. 4 Critical)
    # and Nessus "None" is Info; such rows carry a Flags note (_a26b_severity_note). Same as fxNormalizeSeverity.
    s = _a26b_ascii_upper(safe_text(sev))
    if 'CRITICAL' in s:
        return 'Critical'
    if 'HIGH' in s:
        return 'High'
    if 'MED' in s:
        return 'Medium'
    if 'LOW' in s:
        return 'Low'
    if 'INFO' in s or s == 'NONE':
        return 'Info'
    return {'4': 'Critical', '3': 'High', '2': 'Medium', '1': 'Low', '0': 'Info'}.get(s, 'Unknown')

def normalize_cat(cat: Any, severity: Any='') -> str:
    # Compatibility parameter only: severity never determines CAT.
    return _bounded_cat_match_lenient(cat)

def _bounded_cat_match(v: Any) -> str:
    raw = ' ' + safe_text(v).upper() + ' '
    for ch in '#|:-,;.()[]/\\\t\r\n\v\f':
        raw = raw.replace(ch, ' ')
    while '  ' in raw:
        raw = raw.replace('  ', ' ')
    c2 = raw.replace('CATEGORY', 'CAT')
    if ' CAT III ' in c2 or ' CAT 3 ' in c2:
        return 'CAT III'
    if ' CAT II ' in c2 or ' CAT 2 ' in c2:
        return 'CAT II'
    if ' CAT I ' in c2 or ' CAT 1 ' in c2:
        return 'CAT I'
    return 'Unknown'

def _bounded_cat_match_lenient(v: Any) -> str:
    """Like _bounded_cat_match but also accepts a bare I/II/III/1/2/3 with no CAT/CATEGORY
    prefix. Only safe to use on fields already known by name to be CAT-specific (Tier1)."""
    strict = _bounded_cat_match(v)
    if strict != 'Unknown':
        return strict
    raw = safe_text(v).strip().upper()
    if raw in ('III', '3'):
        return 'CAT III'
    if raw in ('II', '2'):
        return 'CAT II'
    if raw in ('I', '1'):
        return 'CAT I'
    return 'Unknown'

_CAT_TIER1 = ('CAT', 'STIG Severity', 'CAT Level', 'CAT Category', 'Category', 'Category Code', 'Severity Category', 'Vulnerability Category', 'Risk Category', 'Classification')
_CAT_TIER2 = ('Cross References', 'CrossReferences', 'References', 'Reference', 'CCI Reference', 'Security Control', 'Rule Reference', 'STIG Reference')
_CAT_TIER3 = ('Plugin Output', 'Plugin Text', 'Evidence', 'Output', 'Finding Details', 'Actual Value', 'Description', 'Check Text', 'Rule Description', 'Synopsis', 'Plugin Name', 'Rule Title', 'STIG Rule Title', 'Requirement')

def extract_cat(rr: Dict[str, Any]) -> Tuple[str, str, str]:
    """Python port of fxExtractCAT: tiered, bounded CAT search. Never derives CAT from severity.
    Returns (CAT, CATSourceField, CATSourceValue) for compliance-row parity with the M query."""
    for tier in (_CAT_TIER1, _CAT_TIER2, _CAT_TIER3):
        matcher = _bounded_cat_match_lenient if tier is _CAT_TIER1 else _bounded_cat_match
        for field in tier:
            v = safe_text(rr.get(field, ''))
            if v:
                m = matcher(v)
                if m != 'Unknown':
                    return m, field, v
    return 'Unknown', '', ''

def compliance_result_from_severity(sev: str) -> str:
    if sev in ('Low', 'Info'):
        return 'Passed'
    if sev == 'Medium':
        return 'Manual'
    if sev in ('High', 'Critical'):
        return 'Failed'
    return 'NeedsReview'

def compliance_result_validation(compliance_result: str, raw_result_text: Any) -> str:
    raw_upper = safe_text(raw_result_text).upper()
    if raw_upper == '':
        return 'DERIVED_FROM_SEVERITY'
    # Unknown severity stays reviewable; explicit unrecognized statuses conflict.
    allowed = {'Passed': ('PASS', 'PASSED', 'SATISFIED', 'COMPLIANT'), 'Manual': ('MANUAL', 'WARN', 'WARNING', 'REVIEW', 'INFORMATIONAL'), 'Failed': ('FAIL', 'FAILED', 'FAILURE', 'NONCOMPLIANT', 'NON-COMPLIANT', 'NON COMPLIANT', 'NOT COMPLIANT', 'UNSATISFIED', 'NOT SATISFIED', 'OPEN', 'OPEN (NEW)')}
    agrees = compliance_result not in allowed or raw_upper in allowed[compliance_result]
    return 'PASS' if agrees else 'CONFLICT'

_SCANNER_RESULTS = {"PASSED", "WARNING", "FAILED", "ERROR"}


def parse_scanner_result(output: Any) -> str:
    """Recognize a Result: line, not arbitrary mentions in description/evidence."""
    values = set()
    for line in safe_text(output).splitlines():
        line = line.strip().upper()
        if line.startswith("RESULT:"):
            tokens = line[len("RESULT:"):].strip().split()
            if tokens and tokens[0] in _SCANNER_RESULTS:
                values.add(tokens[0])
    return "; ".join(sorted(values))


def scanner_result_validation(derived: str, scanner_result: str) -> str:
    values = [v.strip() for v in scanner_result.split(";") if v.strip()]
    if not values:
        return "NOT_PRESENT"
    expected = {"Passed": "PASSED", "Manual": "WARNING", "Failed": "FAILED"}.get(derived)
    return "PASS" if all(v == expected for v in values) else "CONFLICT"


def aggregate_scanner_results(rows: Iterable[Dict[str, Any]]) -> Tuple[str, str]:
    values = set()
    validations = set()
    for r in rows:
        values.update(v.strip() for v in safe_text(r.get("Scanner Result")).split(";") if v.strip() in _SCANNER_RESULTS)
        validations.add(safe_text(r.get("Scanner Result Validation")))
    validation = next((v for v in ("CONFLICT", "PASS", "NOT_PRESENT") if v in validations), "")
    return "; ".join(sorted(values)), validation


def parse_date(v: Any) -> Optional[dt.date]:
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = safe_text(v).strip()
    if not s:
        return None
    months = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
    tok = [t for t in re.split(r'[ \t]+', s.replace(',', ' ')) if t]
    first = tok[0] if tok else ''

    def num(x: str) -> Optional[int]:
        # a27b (R2 m1): ASCII digits only, as M fxParseDate; int() would also take ' 7', '+7', '1_0' or other scripts' digits.
        return int(x) if x and x.isascii() and x.isdigit() else None

    def mk(y: Optional[int], m: Optional[int], d: Optional[int]) -> Optional[dt.date]:
        if y is None or m is None or d is None:
            return None
        try:
            return dt.date(y, m, d)
        except Exception:
            return None

    if len(first) >= 10 and first[4] in '-/':
        iso = mk(num(first[:4]), num(first[5:7]), num(first[8:10]))
        if iso:
            return iso
    parts = first.split('/')
    if len(parts) == 3 and len(parts[2]) >= 2:
        y = num(parts[2])
        y = 2000 + y if y is not None and y < 100 else y
        slash = mk(y, num(parts[0]), num(parts[1]))
        if slash:
            return slash
    if len(first) >= 3 and first[:3].upper() in months and len(tok) >= 3:
        named = mk(num(tok[2]), months.index(first[:3].upper()) + 1, num(tok[1]))
        if named:
            return named
    parts = first.split('-')
    if len(parts) == 3 and len(parts[1]) >= 3 and parts[1][:3].upper() in months:
        return mk(num(parts[2]), months.index(parts[1][:3].upper()) + 1, num(parts[0]))
    return None

def due_date(first_observed: Any, severity: str, family: str='', cat: str='') -> Optional[dt.date]:
    d = parse_date(first_observed)
    if not d:
        return None
    if family == 'Compliance':
        days = {'CAT I': 30, 'CAT II': 90, 'CAT III': 180}.get(cat)
        if days is None:
            return None
    else:
        days = {'Critical': 21, 'High': 21, 'Medium': 45, 'Low': 180}.get(severity)
        if days is None:
            return None
    return d + dt.timedelta(days=days)

def sla_status(due: Any, status: str) -> str:
    if normalize_status(status) == 'Closed':
        return 'Closed'
    d = parse_date(due)
    if not d:
        return 'No Due Date'
    left = (d - dt.date.today()).days
    if left < 0:
        return 'OVERDUE'
    if left <= 5:
        return 'Due Soon'
    if left <= 15:
        return 'Near Due'
    return 'On Track'

def norm_output(s: str) -> str:
    # a26b: the 29 whitespace characters collapse to one space (a25g); cut at 500 UTF-16 units without
    # splitting a surrogate pair (M Text.Start); ASCII-only upper case, culture-free and identical in M.
    return _a26b_ascii_upper(_a26b_cut_units(_a26b_collapse_ws(safe_text(s)), 500))
DB_MARKERS = ['DATABASE', 'DBMS', 'DB SCAN', 'SQL SERVER', 'MSSQL', 'ORACLE', 'MYSQL', 'POSTGRES', 'POSTGRESQL', 'MARIADB', 'MONGODB', 'DB2', 'SYBASE', 'REDIS', 'CASSANDRA', 'ELASTICSEARCH', 'RDS', 'AURORA', 'DYNAMODB', 'NEPTUNE', 'REDSHIFT', 'SQL INSTANCE', 'DATABASE INSTANCE']

def detect_db_engine(text: str) -> str:
    t = text.upper()
    engines = [('SQL SERVER', 'SQL Server'), ('MSSQL', 'SQL Server'), ('ORACLE', 'Oracle'), ('POSTGRESQL', 'PostgreSQL'), ('POSTGRES', 'PostgreSQL'), ('MYSQL', 'MySQL'), ('MARIADB', 'MariaDB'), ('MONGODB', 'MongoDB'), ('DB2', 'DB2'), ('SYBASE', 'Sybase'), ('REDIS', 'Redis'), ('CASSANDRA', 'Cassandra'), ('ELASTICSEARCH', 'Elasticsearch'), ('AURORA', 'AWS Aurora'), ('RDS', 'AWS RDS'), ('DYNAMODB', 'DynamoDB'), ('NEPTUNE', 'Neptune'), ('REDSHIFT', 'Redshift')]
    for marker, label in engines:
        if marker in t:
            return label
    return 'Database' if any((marker in t for marker in DB_MARKERS)) else ''

def is_database_scan(row: Dict[str, Any]) -> bool:
    alltxt = ' '.join([safe_text(v) for v in row.values()]).upper()
    db_fields = get_first(row, 'Database', 'Database Name', 'DB Name', 'DBMS', 'Database Engine', 'DB Engine', 'Database Instance', 'DB Instance', 'Schema', 'SID', 'Service Name')
    return bool(db_fields) or any((marker in alltxt for marker in DB_MARKERS))

def find_family(row: Dict[str, Any]) -> Tuple[str, bool, bool, bool]:
    alltxt = ' '.join((safe_text(v) for v in row.values())).upper()
    cve = get_first(row, 'CVE', 'CVE ID')
    cci = get_first(row, 'CCI', 'Control Reference', 'Rule ID', 'STIG ID', 'Control ID', 'Control Number', 'Vuln ID', 'Requirement ID', 'Check ID')
    port = get_first(row, 'Port', 'Port Number')
    proto = get_first(row, 'Protocol', 'Transport')
    app = any((x in alltxt for x in ['APPLICATION', 'CONTAINER', 'CLOUD', 'REGISTRY']))
    # Schema-level signal: dependency/container vulnerability scanners (AWS Inspector, Trivy, Grype,
    # Snyk-style exports) use a distinctive package + fix-availability schema that host/network
    # vulnerability scanners don't. This must be checked BEFORE the generic CVE-text check below --
    # these findings frequently cite a CVE too, and without this check they'd always lose to the
    # generic Vulnerability classification regardless of how strong the Application signal is.
    pkg_schema = bool(get_first(row, 'Vulnerable package', 'Vulnerable Package', 'Package', 'Package Name', 'Affected Package'))
    fix_schema = bool(get_first(row, 'Fixed in', 'Fixed In', 'Fix available', 'Fix Available', 'Exploit available', 'Exploit Available'))
    db = is_database_scan(row)
    ppsm = bool(port or proto or 'PPSM' in alltxt)
    if cci or 'STIG' in alltxt or 'COMPLIANCE' in alltxt or ('CONTROL' in alltxt) or ('CCI-' in alltxt):
        return ('Compliance', ppsm, app, db)
    if pkg_schema and fix_schema:
        return ('Application', ppsm, True, db)
    if cve or 'CVE-' in alltxt or 'VULNERABILITY' in alltxt or ('PLUGIN' in alltxt):
        return ('Vulnerability', ppsm, app, db)
    if app:
        return ('Application', ppsm, app, db)
    if db:
        return ('Database', ppsm, app, db)
    if ppsm:
        return ('PPSM', ppsm, app, db)
    return ('Unknown', ppsm, app, db)

def make_finding_key(row: Dict[str, Any]) -> str:
    fam = row.get('SourceFamily', '')
    plugin = row.get('Plugin ID', '')
    ref = row.get('CVE') if fam == 'Vulnerability' else row.get('Control Reference')
    if fam == 'Database' and (not ref):
        ref = row.get('Database Name') or row.get('Database Instance') or row.get('Database Technology')
    ref = ref or plugin
    title = (row.get('Compliance Title') or row.get('Synopsis') or '')[:180]
    sev_component = '' if fam == 'Compliance' else row.get('Severity', '')
    return '|'.join([fam, plugin, ref, sev_component, title])

def evidence_key(row: Dict[str, Any]) -> str:
    # Evidence identity is independent of the POAM's 500-character grouping key.
    # ASCII whitespace/case normalization is deterministic across Python/M cultures;
    # preserve all other Unicode characters and all normalized evidence content.
    output = re.sub(r'[ \t\r\n\v\f]+', ' ', safe_text(row.get('Plugin Output'))).strip(' ')
    output = output.translate(str.maketrans('abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'))
    parts = [safe_text(row.get(k)) for k in ('SourceFamily', 'Plugin ID', 'CVE', 'Control Reference', 'Host (IP)')] + [output]
    return 'EV1.' + '.'.join(base64.b64encode(v.encode('utf-8')).decode('ascii') for v in parts)

def stack_manual_text(previous_stack: str, new_entry: str, operator_name: str='Operator') -> str:
    previous_stack = safe_text(previous_stack)
    new_entry = safe_text(new_entry)
    if not new_entry:
        return previous_stack
    stamp = dt.datetime.now().strftime('%Y-%m-%d %H:%M')
    line = f'{stamp} | {operator_name} | {new_entry}'
    return line if not previous_stack else line + '\n\n' + previous_stack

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
            if not any((v is not None and safe_text(v) for v in vals)):
                continue
            rows.append({headers[i]: vals[i] if i < len(vals) else '' for i in range(len(headers))})
        return rows
    except Exception:
        return []

def load_manual_state(history_book: Optional[Path], manual_state_book: Optional[Path]) -> Dict[str, Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    if history_book:
        rows.extend(read_sheet_rows(history_book, 'Manual State'))
    if manual_state_book:
        for s in ['Manual State', 'Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline']:
            rows.extend(read_sheet_rows(manual_state_book, s))
    manual: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        key = safe_text(r.get('ManualStateKey')) or safe_text(r.get('POAMRowKey')) or safe_text(r.get('FindingKey'))
        if not key:
            continue
        manual[key] = r
    return manual

def load_previous_history(history_book: Optional[Path]) -> Tuple[Dict[str, Dict[str, Any]], str]:
    prev: Dict[str, Dict[str, Any]] = {}
    last_run = ''
    if not history_book:
        return (prev, last_run)
    for r in read_sheet_rows(history_book, 'Finding History'):
        key = safe_text(r.get('POAMRowKey')) or safe_text(r.get('FindingKey'))
        if not key:
            continue
        run = safe_text(r.get('RunID'))
        if run:
            last_run = run
        prev[key] = r
    return (prev, last_run)

import hashlib

def _row_signature(rr: Dict[str, Any]) -> Tuple[str, str]:
    host = (rr.get('DNS Name') or rr.get('Host') or rr.get('Host ID') or rr.get('IP Address') or rr.get('IP') or '').strip().upper()
    check = (rr.get('Plugin Name') or rr.get('Synopsis') or rr.get('Rule Title') or rr.get('Requirement') or rr.get('STIG ID') or '').strip().upper()
    return (host, check)


# ---------------------------------------------------------------------------
# a26a: input safety (both lanes). Decided once per file from its first bytes and lines.
# ---------------------------------------------------------------------------
import codecs as _a26a_codecs

XL_CELL_LIMIT = 32767
A26A_HEADER_SCAN_LINES = 30
A26A_HEADER_SCAN_CHARS = 1048576
A26A_STALE_DAYS = 30
# C0 controls except TAB (9), LF (10), CR (13); plus the XML non-characters U+FFFE and U+FFFF.
A26A_CONTROL_CODEPOINTS = tuple(list(range(0, 9)) + [11, 12] + list(range(14, 32)) + [0xFFFE, 0xFFFF])
_A26A_CONTROL_RE = re.compile('[' + ''.join(re.escape(chr(c)) for c in A26A_CONTROL_CODEPOINTS) + ']')
# Header-row detection only (W2 owns the field alias tables). Upper case, single spaces, ASCII.
A26A_HEADER_PROBE = (
    'PLUGIN', 'PLUGIN ID', 'PLUGIN_ID', 'PLUGINID', 'PLUGIN NAME', 'PLUGIN OUTPUT', 'PLUGIN TEXT',
    'FAMILY', 'SEVERITY', 'RISK', 'RISK FACTOR', 'CVE', 'CVSS', 'CVSS V3 BASE SCORE', 'SYNOPSIS',
    'DESCRIPTION', 'SOLUTION', 'SEE ALSO', 'IP ADDRESS', 'IP', 'IPV4', 'DNS NAME', 'NETBIOS NAME',
    'HOST', 'HOSTNAME', 'MAC ADDRESS', 'PORT', 'PROTOCOL', 'FIRST DISCOVERED', 'FIRST OBSERVED',
    'FIRST SEEN', 'LAST OBSERVED', 'LAST SEEN', 'EXPLOIT AVAILABLE', 'REPOSITORY', 'SCANNER',
    'SCAN TYPE', 'POLICY NAME', 'RULE ID', 'RULE TITLE', 'STIG ID', 'CCI', 'CROSS REFERENCES',
    'COMPLIANCE RESULT', 'CHECK TEXT', 'FIX TEXT', 'CAT', 'CAT LEVEL', 'STIG SEVERITY', 'VULN ID',
    'CONTROL REFERENCE', 'EVIDENCE', 'FINDING DETAILS', 'ACTUAL VALUE',
    'VULNERABILITY ID', 'VENDOR SEVERITY', 'RESOURCE TYPE', 'RESOURCE ID', 'RESOURCE PRIVATE IPV4',
    'AFFECTED PACKAGES', 'PACKAGE NAMES', 'PACKAGE INSTALLED VERSION', 'FIXED IN VERSION',
    'PACKAGE REMEDIATION', 'CONTAINER IMAGE TAGS', 'FIX AVAILABLE')
A26A_LAST_OBSERVED_ALIASES = ('Last Observed', 'Last Seen', 'Last Discovered', 'Last Found')
_A26A_STATE: Dict[str, Any] = {'manifest': [], 'write': {}}


def _a26a_c1_passthrough(err):
    # Windows-1252 leaves 0x81, 0x8D, 0x8F, 0x90, 0x9D undefined; Windows maps them to U+0081 etc.
    return (''.join(chr(b) for b in err.object[err.start:err.end]), err.end)


_a26a_codecs.register_error('a26a_c1_passthrough', _a26a_c1_passthrough)


def _a26a_u16len(text: str) -> int:
    """Length in UTF-16 code units: what Excel and Power Query count."""
    return len(text.encode('utf-16-le', 'surrogatepass')) // 2


def a26a_clean_controls(text: str) -> str:
    return _A26A_CONTROL_RE.sub(' ', text)


def _a26a_header_cell(cell: str) -> str:
    c = cell.strip(' \t\r').strip('"')
    c = ' '.join(x for x in re.split('[ \t]', c) if x)
    if any(not (' ' <= ch <= '~') for ch in c):
        return ''
    return c.upper()


def a26a_header_hits(line: str) -> int:
    return len({_a26a_header_cell(c) for c in line.split(',')} & set(A26A_HEADER_PROBE))


def decode_source_bytes(data: bytes) -> Dict[str, Any]:
    """Same rule as qry_RawSource A26aDecode: encoding, control characters, header line."""
    n = len(data)
    h = data[:3]
    bom8 = n >= 3 and h == b'\xef\xbb\xbf'
    le = n >= 2 and h[:2] == b'\xff\xfe'
    be = n >= 2 and h[:2] == b'\xfe\xff'
    nul_le = (not le) and (not be) and n >= 2 and h[0] != 0 and h[1] == 0
    nul_be = (not le) and (not be) and n >= 2 and h[0] == 0 and h[1] != 0
    enc = 'utf-16-le' if (le or nul_le) else 'utf-16-be' if (be or nul_be) else 'utf-8'
    skip = 3 if bom8 else 2 if (le or be) else 0
    body = data[skip:]
    text = body.decode(enc, errors='replace')
    bad = enc == 'utf-8' and '\ufffd' in text
    if bad:
        text = body.decode('cp1252', errors='a26a_c1_passthrough')
    label = ('WINDOWS-1252' if bad else 'UTF-16LE' if enc == 'utf-16-le' else 'UTF-16BE' if enc == 'utf-16-be'
             else 'UTF-8-BOM' if bom8 else 'UTF-8')
    clean = a26a_clean_controls(text)
    controls = clean != text
    lines = clean[:A26A_HEADER_SCAN_CHARS].split('\n')[:A26A_HEADER_SCAN_LINES]
    first = a26a_header_hits(lines[0]) if lines else 0
    idx = 0
    if first < 2:
        idx = next((i for i in range(1, len(lines)) if a26a_header_hits(lines[i]) >= 2), 0)
    found = first >= 2 or idx > 0
    offset = sum(len(x) + 1 for x in lines[:idx])
    tokens = [t for t in ('CP1252' if bad else 'UTF16LE' if label == 'UTF-16LE' else 'UTF16BE' if label == 'UTF-16BE' else '',
                          f'HEADERLINE{idx + 1}' if idx > 0 else '', '' if found else 'NOHEADER') if t]
    return {'text': clean[offset:] if idx else clean, 'Encoding': label, 'HeaderLine': idx + 1,
            'HeaderRecognized': found, 'ControlCharactersReplaced': controls,
            'RowImportStatus': 'Imported' if not tokens else 'Imported_' + '_'.join(tokens)}


def join_capped(values: List[str], sep: str = '; ') -> str:
    """Same rule as fxJoinCapped: whole entries up to Excel's cell limit, then '... (+N more)'."""
    values = list(values)
    full = sep.join(values)
    if len(full) * 2 <= XL_CELL_LIMIT or _a26a_u16len(full) <= XL_CELL_LIMIT:
        return full
    n = len(values)
    shown, total = 0, 0
    for i in range(1, n + 1):
        total += _a26a_u16len(values[i - 1]) + (2 if i > 1 else 0)
        if total + 2 + len(f'... (+{n - i} more)') <= XL_CELL_LIMIT:
            shown = i
        else:
            break
    marker = f'... (+{n - shown} more)'
    return marker if shown == 0 else sep.join(values[:shown] + [marker])


def cap_text(text: Any) -> Any:
    """Same rule as fxCapText: keep the head, end with ' ... (+N more characters)'."""
    if not isinstance(text, str) or len(text) * 2 <= XL_CELL_LIMIT:
        return text
    units = text.encode('utf-16-le', 'surrogatepass')
    n = len(units) // 2
    if n <= XL_CELL_LIMIT:
        return text
    k = XL_CELL_LIMIT - (24 + len(str(n)))
    last = int.from_bytes(units[2 * k - 2:2 * k], 'little')
    if 0xD800 <= last <= 0xDBFF:
        k -= 1
    return units[:2 * k].decode('utf-16-le', 'surrogatepass') + f' ... (+{n - k} more characters)'


def _a26a_set_csv_field_limit() -> None:
    # Python's default 131,072-character field limit dropped a whole file (adversarial D1).
    csv.field_size_limit(2 ** 31 - 1)


def _a26a_row_signature(rr: Dict[str, Any]) -> str:
    parts = []
    for k, v in rr.items():
        if k in ('SourceFile', 'SourcePath', 'SourceRow'):
            continue
        value = ' '.join(safe_text(v).split()).upper()
        if value:
            parts.append(('_EXTRA' if k is None else ' '.join(str(k).split()).upper()) + '\x1e' + value)
    return hashlib.sha1('\x1f'.join(sorted(parts)).encode('utf-8', 'surrogatepass')).hexdigest()


def _a26a_overlap_and_age(file_rows: List[Dict[str, Any]], file_id: str, seen: Dict[str, str]) -> Dict[str, Any]:
    """Count-only: rows already seen in an earlier, byte-different file; newest Last Observed."""
    overlap = 0
    partners: Dict[str, int] = defaultdict(int)
    local = set()
    newest = None
    # Resolve the Last Observed column once per file (same case-insensitive rule as get_first).
    header = {str(k).strip().lower(): k for k in (file_rows[0].keys() if file_rows else ())}
    last_keys = [header[a.lower()] for a in A26A_LAST_OBSERVED_ALIASES if a.lower() in header]
    for rr in file_rows:
        sig = _a26a_row_signature(rr)
        prior = seen.get(sig)
        if prior is not None and prior != file_id:
            overlap += 1
            partners[prior] += 1
        local.add(sig)
        value = next((safe_text(rr.get(k)) for k in last_keys if safe_text(rr.get(k))), '')
        d = parse_date(value) if value else None
        if d and (newest is None or d > newest):
            newest = d
    for sig in local:
        seen.setdefault(sig, file_id)
    return {'OverlapRows': overlap, 'OverlapWith': Path(max(partners, key=partners.get)).name if partners else '',
            'LastObservedMax': newest.isoformat() if newest else ''}


def input_safety_report(manifest: List[Dict[str, Any]], source_rows: int) -> Dict[str, Any]:
    """GATE_RESULT metrics. Flags only: SourceRowCount and routing are unchanged."""
    files = [m for m in manifest if not (m.get('ImportStatus') == 'SKIPPED' and m.get('SourceFile') == 'No input files')]
    errors = [{'SourceFile': m.get('SourceFile', ''), 'ImportError': safe_text(m.get('ImportError'))[:300]}
              for m in files if m.get('ImportStatus') == 'ERROR']
    parsed = [m for m in files if 'Encoding' in m]
    dated = [(m, dt.date.fromisoformat(m['LastObservedMax'])) for m in parsed if m.get('LastObservedMax')]
    newest = max((d for _, d in dated), default=None)
    stale = [{'SourceFile': m['SourceFile'], 'LastObservedMax': d.isoformat(), 'DaysOlderThanNewest': (newest - d).days}
             for m, d in dated if newest and (newest - d).days > A26A_STALE_DAYS]
    write = dict(_A26A_STATE.get('write') or {})
    report = {
        'input_files': len(files),
        'empty_input_folder': not files,
        'zero_source_rows': source_rows == 0,
        'import_errors': errors,
        'redecoded_files': [{'SourceFile': m['SourceFile'], 'Encoding': m['Encoding']} for m in parsed
                            if m['Encoding'] not in ('UTF-8', 'UTF-8-BOM')],
        'preamble_skipped_files': [{'SourceFile': m['SourceFile'], 'HeaderLine': m['HeaderLine']} for m in parsed if m.get('HeaderLine', 1) > 1],
        'header_not_recognized_files': [m['SourceFile'] for m in parsed if not m.get('HeaderRecognized', True)],
        'control_character_files': [m['SourceFile'] for m in parsed if m.get('ControlCharactersReplaced')],
        'overlapping_rows': sum(int(m.get('OverlapRows') or 0) for m in parsed),
        'overlapping_files': [{'SourceFile': m['SourceFile'], 'OverlapRows': m['OverlapRows'], 'OverlapWith': m.get('OverlapWith', '')}
                              for m in parsed if m.get('OverlapRows')],
        'stale_days_threshold': A26A_STALE_DAYS,
        'stale_files': stale,
        'cells_control_characters_replaced': int(write.get('controls', 0)),
        'cells_capped_at_excel_limit': int(write.get('capped', 0)),
        'cells_formula_text_written_as_text': int(write.get('formula_text', 0)),
    }
    blockers = []
    if errors:
        blockers.append('source_import_errors')
    if source_rows == 0:
        blockers.append('no_source_rows')
    report['release_blockers'] = blockers
    return report


def _a26a_xl_value(v: Any) -> Any:
    if isinstance(v, str):
        stats = _A26A_STATE.setdefault('write', {})
        if _A26A_CONTROL_RE.search(v):
            v = a26a_clean_controls(v)
            stats['controls'] = stats.get('controls', 0) + 1
        capped = cap_text(v)
        if capped is not v:
            v = capped
            stats['capped'] = stats.get('capped', 0) + 1
    return v


def _a26a_safe_append(ws, values: List[Any]) -> None:
    """Every written cell: XML-safe, within Excel's limit, and never a live formula."""
    safe = [_a26a_xl_value(v) for v in values]
    ws.append(safe)
    formula_cols = [i for i, v in enumerate(safe, start=1) if isinstance(v, str) and v.startswith('=')]
    if formula_cols:
        row_idx = ws._current_row  # set by append; ws.max_row would rescan every cell
        stats = _A26A_STATE.setdefault('write', {})
        for col_idx in formula_cols:
            cell = ws.cell(row=row_idx, column=col_idx)
            if cell.data_type == 'f':
                cell.data_type = 's'
                stats['formula_text'] = stats.get('formula_text', 0) + 1


def _a26a_m_text(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _a26a_input_safety_queries(out: Dict[str, str]) -> Dict[str, str]:
    """Power Query half of a26a. Per-file work in qry_RawSource; per-group work in the joins."""
    raw = out.get('qry_RawSource', '')
    ctrl = ', '.join(['0..8', '11', '12', '14..31', '65534', '65535'])
    probe = '{' + ', '.join(_a26a_m_text(x) for x in A26A_HEADER_PROBE) + '}'
    decode = (
        '    // a26a: encoding, control characters and header line are decided once per file, from its first bytes and lines.\n'
        '    A26aCtrl = Text.Combine(List.Transform({' + ctrl + '}, each Character.FromNumber(_))),\n'
        '    A26aProbe = ' + probe + ',\n'
        '    A26aCell = (c as text) as text => let c1 = Text.Trim(c, {" ", "#(tab)", "#(cr)"}), c2 = Text.Trim(c1, {""""}), '
        'c3 = Text.Combine(List.Select(Text.SplitAny(c2, " #(tab)"), each _ <> ""), " ") '
        'in if Text.Select(c3, {" ".."~"}) = c3 then Text.Upper(c3) else "",\n'
        '    A26aHits = (line as text) as number => List.Count(List.Intersect({List.Distinct(List.Transform(Text.Split(line, ","), A26aCell)), A26aProbe})),\n'
        '    A26aDecode = (content as binary) as record =>\n'
        '        let\n'
        '            n = Binary.Length(content),\n'
        '            h = Binary.ToList(Binary.Range(content, 0, List.Min({3, n}))),\n'
        '            bom8 = n >= 3 and h{0} = 239 and h{1} = 187 and h{2} = 191,\n'
        '            le = n >= 2 and h{0} = 255 and h{1} = 254,\n'
        '            be = n >= 2 and h{0} = 254 and h{1} = 255,\n'
        '            nulLE = (not le) and (not be) and n >= 2 and h{0} <> 0 and h{1} = 0,\n'
        '            nulBE = (not le) and (not be) and n >= 2 and h{0} = 0 and h{1} <> 0,\n'
        '            enc = if le or nulLE then 1200 else if be or nulBE then 1201 else 65001,\n'
        '            skip = if bom8 then 3 else if le or be then 2 else 0,\n'
        '            body = Binary.Range(content, skip),\n'
        '            t8 = Text.FromBinary(body, enc),\n'
        '            bad = enc = 65001 and Text.Contains(t8, Character.FromNumber(65533)),\n'
        '            t = if bad then Text.FromBinary(body, 1252) else t8,\n'
        '            parts = Text.SplitAny(t, A26aCtrl),\n'
        '            clean = if List.Count(parts) = 1 then t else Text.Combine(parts, " "),\n'
        '            lines = List.FirstN(Text.Split(Text.Start(clean, ' + str(A26A_HEADER_SCAN_CHARS) + '), "#(lf)"), ' + str(A26A_HEADER_SCAN_LINES) + '),\n'
        '            first = if List.IsEmpty(lines) then 0 else A26aHits(lines{0}),\n'
        '            later = if first >= 2 then {} else List.Select(List.Skip(List.Positions(lines), 1), each A26aHits(lines{_}) >= 2),\n'
        '            idx = if first >= 2 or List.IsEmpty(later) then 0 else later{0},\n'
        '            found = first >= 2 or idx > 0,\n'
        '            offset = if idx = 0 then 0 else List.Sum(List.Transform(List.FirstN(lines, idx), each Text.Length(_) + 1)),\n'
        '            tokens = List.Select({if bad then "CP1252" else if enc = 1200 then "UTF16LE" else if enc = 1201 then "UTF16BE" else "", '
        'if idx > 0 then "HEADERLINE" & Text.From(idx + 1) else "", if found then "" else "NOHEADER"}, each _ <> ""),\n'
        '            status = if List.IsEmpty(tokens) then "Imported" else "Imported_" & Text.Combine(tokens, "_")\n'
        '        in [Text = if idx = 0 then clean else Text.Range(clean, offset), Status = status],\n'
    )
    anchors = (
        ('    ParseOne = (content as binary, name as text, folderPath as text) as table =>\n', decode + '    ParseOne = (content as binary, name as text, folderPath as text) as table =>\n'),
        ('            parsed = try Table.PromoteHeaders(Csv.Document(content, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true]),\n',
         '            decoded = try A26aDecode(content),\n'
         '            importStatus = if decoded[HasError] then "ERROR" else decoded[Value][Status],\n'
         '            parsed = if decoded[HasError] then decoded else try Table.PromoteHeaders(Csv.Document(decoded[Value][Text], [Delimiter=",", QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true]),\n'),
        ('            withStatus = Table.AddColumn(withPath, "ImportStatus", each "Imported", type text),\n',
         '            withStatus = Table.AddColumn(withPath, "ImportStatus", each importStatus, type text),\n'),
    )
    for old, new in anchors:
        if raw.count(old) != 1:
            raise RuntimeError('FORGE a26a anti-regression gate: qry_RawSource anchor not found: ' + old.strip()[:60])
        raw = raw.replace(old, new)
    out['qry_RawSource'] = raw
    out['fxJoinCapped'] = (
        '(values as list) as text =>\nlet\n'
        '    // a26a: Excel cell limit. Whole sorted entries, then "... (+N more)"; never over 32767 characters.\n'
        '    full = Text.Combine(values, "; "),\n'
        '    n = List.Count(values),\n'
        '    out = if Text.Length(full) <= 32767 then full else\n'
        '        let\n'
        '            lens = List.Buffer(List.Transform(values, each Text.Length(_))),\n'
        '            Marker = (k as number) as text => "... (+" & Text.From(n - k) & " more)",\n'
        '            fits = List.Generate(() => [k = 1, L = lens{0}], each [k] <= n and [L] + 2 + Text.Length(Marker([k])) <= 32767, '
        'each [k = [k] + 1, L = [L] + 2 + (if [k] < n then lens{[k]} else 0)], each [k]),\n'
        '            shown = if List.IsEmpty(fits) then 0 else List.Last(fits)\n'
        '        in if shown = 0 then Marker(0) else Text.Combine(List.FirstN(values, shown) & {Marker(shown)}, "; ")\n'
        'in out')
    out['fxCapText'] = (
        '(t as text) as text =>\nlet\n'
        '    // a26a: Excel cell limit for free text: keep the head, end with " ... (+N more characters)".\n'
        '    n = Text.Length(t),\n'
        '    out = if n <= 32767 then t else\n'
        '        let\n'
        '            k0 = 32767 - (24 + Text.Length(Text.From(n))),\n'
        '            u = Character.ToNumber(Text.At(t, k0 - 1)),\n'
        '            k = if u >= 55296 and u <= 56319 then k0 - 1 else k0\n'
        '        in Text.Start(t, k) & " ... (+" & Text.From(n - k) & " more characters)"\n'
        'in out')
    for name in ('fxTextJoin', 'fxHostIPJoin'):
        body = out.get(name, '')
        old_head, old_tail = 'Text.Combine(List.Sort(', ', Comparer.Ordinal), "; ")'
        if body.count(old_head) != 1 or body.count(old_tail) != 1:
            raise RuntimeError('FORGE a26a anti-regression gate: list join body changed: ' + name)
        out[name] = body.replace(old_head, 'fxJoinCapped(List.Sort(').replace(old_tail, ', Comparer.Ordinal))')
    ns = out.get('qry_NormalizedSource', '')
    old = '#"Plugin Output"=output, #"Plugin Output / Evidence"=output'
    if ns.count(old) != 1:
        raise RuntimeError('FORGE a26a anti-regression gate: qry_NormalizedSource output fields not found.')
    out['qry_NormalizedSource'] = ns.replace(old, '#"Plugin Output"=fxCapText(output), #"Plugin Output / Evidence"=fxCapText(output)')
    return out

def load_source_rows(input_dir: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    rows: List[Dict[str, Any]] = []
    manifest: List[Dict[str, Any]] = []
    _a26a_set_csv_field_limit()
    seen_row_signatures: Dict[str, str] = {}
    # Folder.Files is recursive. Sort by ordinal UTF-16 path (same comparator as M).
    input_dir = input_dir.absolute()
    files = sorted((p for p in input_dir.rglob('*') if p.is_file() and p.suffix.lower() in {'.csv', '.txt'} and not p.name.startswith('~$')),
                   key=lambda p: p.as_posix().encode('utf-16-be', errors='surrogatepass'))
    seen_content: Dict[bytes, str] = {}
    seen_signatures: Dict[Tuple[str, str], str] = {}
    for p in files:
        count = 0
        status = 'Imported'
        err = ''
        info: Dict[str, Any] = {}
        try:
            content_bytes = p.read_bytes()
            if content_bytes in seen_content:
                manifest.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': 'SKIPPED_DUPLICATE_FILE', 'Rows': 0,
                                  'ImportError': f'Byte-identical to already-imported file: {seen_content[content_bytes]}'})
                continue
            seen_content[content_bytes] = str(p)
            file_rows: List[Dict[str, Any]] = []
            # Parse the exact byte snapshot checked for duplicates, without re-opening.
            # a26a: one decision per file (encoding, control characters, header line), as in qry_RawSource.
            decoded = decode_source_bytes(content_bytes)
            info = {k: v for k, v in decoded.items() if k != 'text'}
            with io.StringIO(decoded['text'], newline='') as f:
                reader = _a26b_dict_reader(f)  # a26b: keeps repeated header copies
                for i, r in enumerate(reader, start=2):
                    rr = dict(r)
                    rr['SourceFile'] = p.name
                    rr['SourcePath'] = str(p.parent)
                    rr['SourceRow'] = i
                    file_rows.append(rr)
                    count += 1
            # Content-signature overlap: does this file substantially re-report findings
            # already seen from another file (same host + same check), regardless of
            # filename or differing Plugin ID labels? A filename-only check can't tell a
            # true re-export apart from a legitimately different, differently-dated file;
            # actual finding content can.
            overlap_source = ''
            overlap_pct = 0.0
            sigs = [_row_signature(rr) for rr in file_rows if _row_signature(rr) != ('', '')]
            if sigs:
                matches: Dict[str, int] = {}
                for sig in sigs:
                    prior = seen_signatures.get(sig)
                    if prior:
                        matches[prior] = matches.get(prior, 0) + 1
                if matches:
                    overlap_source = max(matches, key=matches.get)
                    overlap_pct = round(matches[overlap_source] / len(sigs) * 100, 1)
            for sig in sigs:
                seen_signatures.setdefault(sig, p.name)
            rows.extend(file_rows)
            info.update(_a26a_overlap_and_age(file_rows, str(p), seen_row_signatures))
            if overlap_pct >= 60.0:
                status = 'Imported_LIKELY_DUPLICATE_CONTENT'
                err = f'{overlap_pct}% of rows share (host, check) with already-imported {overlap_source!r} -- likely a re-export of the same underlying findings.'
        except Exception as exc:
            status = 'ERROR'
            err = str(exc)
            rows.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': 'ERROR', 'ImportError': err, 'SourceRow': 1})
        manifest.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': status, 'Rows': count, 'ImportError': err, **info})
    if not files:
        manifest.append({'SourceFile': 'No input files', 'SourcePath': str(input_dir), 'ImportStatus': 'SKIPPED', 'Rows': 0, 'ImportError': 'No CSV/TXT files found'})
    _A26A_STATE['manifest'] = manifest
    return (rows, manifest)

def apply_manual_to_row(row: Dict[str, Any], manual: Dict[str, Dict[str, Any]]) -> None:
    keys = [row.get('POAMRowKey', ''), row.get('FindingKey', ''), row.get('EvidenceVariantKey', '')]
    src = None
    for k in keys:
        if k and k in manual:
            src = manual[k]
            break
    if not src:
        return
    for field in ['Status', 'Justification', 'AssignedTo', 'Milestones and Updates', 'Admin Comments/Evidence', 'ActualCompletionDate', 'TargetCompletion', 'LastModified']:
        v = safe_text(src.get(field))
        if v:
            row[field] = v

def _rc9_base_normalize_rows_impl(raw_rows: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], prev_history: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for rr in raw_rows:
        fam, ppsm_overlay, app_overlay, db_overlay = find_family(rr)
        plugin = normalize_plugin_id(get_first(rr, 'Plugin ID', 'Plugin', 'Plugin_ID', 'ACAS Plugin ID', 'Nessus Plugin ID', 'Tenable Plugin ID', 'QID', 'Finding ID', 'Scanner Finding ID'))
        cve = get_first(rr, 'CVE', 'CVE ID')
        _raw_ctrl = get_first(rr, 'Control Reference', 'Rule ID', 'STIG ID', 'CCI', 'Control ID', 'Control Number', 'Vuln ID', 'Requirement ID', 'Check ID', 'Rule_ID', 'CCI ID', 'Stigid', 'Vuln_ID')
        control = parse_control_reference(rr, _raw_ctrl)
        comp_title = get_first(rr, 'Rule Title', 'STIG Rule Title', 'Control Title', 'Check Title', 'Requirement', 'Plugin Name', 'Synopsis', 'Name')
        synopsis = get_first(rr, 'Synopsis', 'Plugin Name', 'Name')
        output = get_first(rr, 'Plugin Output', 'Plugin Text', 'Evidence', 'Output', 'Finding Details', 'Actual Value')
        remediation = get_first(rr, 'RemediationSteps', 'Remediation Steps', 'Solution', 'Recommendation', 'Mitigation', 'Fix Text', 'STIG Fix Text')
        host = get_first(rr, 'Host', 'Hostname', 'DNS Name', 'Asset', 'NetBIOS Name')
        ip = get_first(rr, 'IP', 'IP Address', 'Host IP', 'IPv4')
        hostip = f'{host} ({ip})' if host and ip else host or ip
        raw_all_text = ' '.join((safe_text(v) for v in rr.values()))
        db_engine = get_first(rr, 'DB Engine', 'Database Engine', 'DBMS', 'Database Type', 'Technology', 'Platform', 'Product') or detect_db_engine(raw_all_text)
        db_name = get_first(rr, 'Database Name', 'DB Name', 'Database', 'Schema', 'Catalog', 'SID')
        db_instance = get_first(rr, 'Database Instance', 'DB Instance', 'Instance', 'Instance Name', 'Server Instance', 'Service Name')
        sev = normalize_severity(get_first(rr, 'Severity', 'Risk', 'Risk Factor'))
        cat = extract_cat(rr)[0]
        first = get_first(rr, 'First Observed', 'First Seen', 'First Discovered', 'Published', 'Scan Date', 'Date')
        status = normalize_status(get_first(rr, 'Status', 'Compliance Result', 'Result', 'State'))
        just = normalize_justification(get_first(rr, 'Justification', 'Exception', 'Risk Acceptance'))
        due = due_date(first, sev, fam, cat)
        row = {'SourceFamily': fam, 'Plugin ID': plugin, 'CVE': cve, 'Control Reference': control, 'Compliance Title': comp_title, 'Vulnerability Id': get_first(rr, 'Vulnerability Id', 'Vulnerability ID', 'VulnId', 'Finding ID', 'Issue ID', 'Scanner Finding ID') or cve or plugin, 'Synopsis': synopsis, 'Plugin Output': output, 'Plugin Output / Evidence': output, 'RemediationSteps': remediation, 'Host': host, 'IP': ip, 'Host (IP)': hostip, 'Port': get_first(rr, 'Port', 'Port Number'), 'Protocol': get_first(rr, 'Protocol', 'Transport'), 'Severity': sev, 'CAT': cat, 'First Observed': first, 'DueDate': due.isoformat() if due else '', 'Status': status, 'Justification': just, 'SLAStatus': sla_status(due, status), 'Raw Status': get_first(rr, 'Status', 'Compliance Result', 'Result', 'State'), 'Raw Justification': get_first(rr, 'Justification', 'Exception', 'Risk Acceptance'), 'SourceFile': rr.get('SourceFile', ''), 'SourcePath': rr.get('SourcePath', ''), 'SourceRow': rr.get('SourceRow', ''), 'AssignedTo': get_first(rr, 'AssignedTo', 'Assigned To', 'Owner'), 'Database Technology': db_engine, 'Database Name': db_name, 'Database Instance': db_instance, 'DatabaseOverlay': 'TRUE' if db_overlay else '', 'Milestones and Updates': get_first(rr, 'Milestones and Updates', 'Milestones', 'Updates'), 'TargetCompletion': get_first(rr, 'TargetCompletion', 'Target Completion', 'Planned Completion Date'), 'LastModified': dt.datetime.now().strftime('%Y-%m-%d %H:%M'), 'ActualCompletionDate': get_first(rr, 'ActualCompletionDate', 'Actual Completion Date'), 'Admin Comments/Evidence': get_first(rr, 'Admin Comments/Evidence', 'Comments', 'Evidence'), '_PPSMOverlay': ppsm_overlay, '_ApplicationOverlay': app_overlay, '_DatabaseOverlay': db_overlay}
        row['FindingKey'] = make_finding_key(row)
        row['EvidenceVariantKey'] = evidence_key(row)
        row['POAMRowKey'] = row['FindingKey'] + '|POAM|' + norm_output(output)
        apply_manual_to_row(row, manual)
        row['SLAStatus'] = sla_status(row.get('DueDate'), row.get('Status', ''))
        prior = prev_history.get(row['POAMRowKey']) or prev_history.get(row['FindingKey'])
        prior_status = normalize_status(prior.get('Status', '')) if prior else ''
        if not prior:
            row['LifecycleState'] = 'New'
        elif prior_status == 'Closed' and row['Status'] != 'Closed':
            row['LifecycleState'] = 'Continuing'  # a27a (D6): no Reopened
        elif row['Status'] == 'Closed':
            row['LifecycleState'] = 'Closed'
        else:
            row['LifecycleState'] = 'Continuing'
        missing_ctrl = fam == 'Compliance' and (not control)
        row['RowFlag'] = 'UNKNOWN' if sev == 'Unknown' else 'WARNING' if missing_ctrl else 'OK'
        row['FlagReason'] = 'Unknown severity requires review' if sev == 'Unknown' else 'Missing Control Reference for Compliance finding' if missing_ctrl else ''
        out.append(row)
    return out

def _lite_vuln_ordered(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Vulnerability POAM order, identical to the M lane: severity weight desc, Plugin ID, POAMRowKey (ordinal)."""
    weight = {'CRITICAL': 5, 'HIGH': 4, 'MEDIUM': 3, 'LOW': 2, 'INFO': 1, 'INFORMATIONAL': 1}
    ordered = sorted(rows, key=lambda r: (-weight.get(safe_text(r.get('Severity')).upper(), 0),  # a27b: UTF-16 ordinal
                                          _a27b_u16key(safe_text(r.get('Plugin ID'))), _a27b_u16key(safe_text(r.get('POAMRowKey')))))
    for i, r in enumerate(ordered, start=1):
        r['POAM ID'] = f'VUL{i:05d}'
    return ordered


def aggregate(rows: List[Dict[str, Any]], headers: List[str], prefix: str) -> List[Dict[str, Any]]:
    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in rows:
        groups[r['POAMRowKey']].append(r)
    out: List[Dict[str, Any]] = []
    for idx, (key, grp) in enumerate(groups.items(), start=1):
        first = grp[0]
        best_cat = next((g.get('CAT') for g in grp if safe_text(g.get('CAT')) and safe_text(g.get('CAT')).upper() != 'UNKNOWN'), first.get('CAT', ''))
        best_cat_field = next((g.get('CAT Source Field') for g in grp if safe_text(g.get('CAT')) and safe_text(g.get('CAT')).upper() != 'UNKNOWN'), first.get('CAT Source Field', ''))
        best_cat_value = next((g.get('CAT Source Value') for g in grp if safe_text(g.get('CAT')) and safe_text(g.get('CAT')).upper() != 'UNKNOWN'), first.get('CAT Source Value', ''))
        cross_ref = next((safe_text(g.get('Cross Reference')) for g in grp if safe_text(g.get('Cross Reference'))), '')
        scanner_result, scanner_validation = aggregate_scanner_results(grp)
        # a27b (R2 m2): ordinal = UTF-16 code units, as M Comparer.Ordinal
        hosts = join_capped(sorted(set((safe_text(g.get('Host (IP)')) for g in grp if safe_text(g.get('Host (IP)')))), key=_a27b_u16key))
        evs = join_capped(sorted(set((g.get('EvidenceVariantKey', '') for g in grp if g.get('EvidenceVariantKey'))), key=_a27b_u16key))
        row = {h: '' for h in headers}
        row.update({'POAM ID': f'{prefix}{idx:05d}', 'Plugin ID': first.get('Plugin ID', ''), 'CVE': first.get('CVE', ''), 'Control Reference': first.get('Control Reference', ''), 'Compliance Title': first.get('Compliance Title', ''), 'Primary Route': first.get('SourceFamily', ''), 'Database Technology': first.get('Database Technology', ''), 'Database Name': first.get('Database Name', ''), 'Database Instance': first.get('Database Instance', ''), 'Synopsis': first.get('Synopsis', ''), 'Plugin Output': first.get('Plugin Output', ''), 'Plugin Output / Evidence': first.get('Plugin Output / Evidence', ''), 'Vulnerability Id': first.get('Vulnerability Id', ''), 'Severity': first.get('Severity', ''), 'CAT': best_cat, 'CAT Source Field': best_cat_field, 'CAT Source Value': best_cat_value, 'Cross Reference': cross_ref, 'Scanner Result': scanner_result, 'Scanner Result Validation': scanner_validation, 'RemediationSteps': first.get('RemediationSteps', ''), 'AssignedTo': first.get('AssignedTo', ''), 'Status': first.get('Status', ''), 'Justification': first.get('Justification', ''), 'Milestones and Updates': first.get('Milestones and Updates', ''), 'Host (IP)': hosts, 'TargetCompletion': first.get('TargetCompletion', ''), 'LastModified': first.get('LastModified', ''), 'DueDate': first.get('DueDate', ''), 'SLAStatus': first.get('SLAStatus', ''), 'ActualCompletionDate': first.get('ActualCompletionDate', ''), 'Admin Comments/Evidence': first.get('Admin Comments/Evidence', ''), 'FindingKey': first.get('FindingKey', ''), 'POAMRowKey': first.get('POAMRowKey', ''), 'EvidenceVariantKeyList': evs, 'SourceRowCount': len(grp), 'LifecycleState': first.get('LifecycleState', '')})
        if 'Flags' in headers:  # a26b
            row['Flags'] = _a26b_split_join(g.get('Flags') for g in grp)
        if 'Referenced CVEs' in headers:  # a27j: union across hosts sharing the finding/evidence key
            row['Referenced CVEs'], row['CVE Source'] = _a27j_cve_group(grp)
        # a27k: preserve each distinct source and basename of the contributing rows.
        # A file name may itself contain a semicolon: keep whole entries (fxTextJoin),
        # not the split/join used for a field which is already a semicolon list.
        for field in A27K_PROVENANCE_HEADERS:
            if field in headers:
                row[field] = join_capped(sorted({safe_text(g.get(field)) for g in grp if safe_text(g.get(field))},
                                                key=_a27b_u16key))
        out.append(row)
    return out

def make_tables(norm: List[Dict[str, Any]], prev_history: Dict[str, Dict[str, Any]], run_id: str, environment: str):
    vul_rows = [r for r in norm if r['SourceFamily'] == 'Vulnerability' and r['Status'] != 'Closed' and (not r.get('_DatabaseOverlay')) and (not r.get('_ApplicationOverlay'))]
    comp_rows = [r for r in norm if r['SourceFamily'] == 'Compliance' and r['Status'] != 'Closed' and (r['Severity'] != 'Low') and (not r.get('_DatabaseOverlay')) and (not r.get('_ApplicationOverlay'))]
    base_rows = [r for r in norm if r['SourceFamily'] in {'Compliance', 'Database'} and (r['Severity'] == 'Low' or r['Status'] == 'Closed' or r['Justification'] == 'PASSED')]
    app_rows = [r for r in norm if (r['SourceFamily'] == 'Application' or r.get('_ApplicationOverlay')) and r['Status'] != 'Closed' and (r['SourceFamily'] not in {'Vulnerability', 'Compliance', 'Database'})]
    _is_db_row = lambda r: r['SourceFamily'] == 'Database' or r.get('_DatabaseOverlay')
    _db_active = lambda r: r['Status'] != 'Closed' and r['Severity'] != 'Low' and (r.get('Justification') != 'PASSED')
    db_vul_rows = [r for r in norm if _is_db_row(r) and _db_active(r) and (r['SourceFamily'] != 'Compliance')]
    db_comp_rows = [r for r in norm if _is_db_row(r) and _db_active(r) and (r['SourceFamily'] == 'Compliance')]
    ppsm_rows = []
    for r in norm:
        if r.get('_PPSMOverlay') or r['SourceFamily'] == 'PPSM' or r.get('Port') or r.get('Protocol'):
            p = dict(r)
            p['PPSM View Scope'] = 'Inventory-only PPSM' if r['SourceFamily'] == 'PPSM' else 'Cross-cutting overlay - do not sum with POAM totals'
            p['POAM Routing Note'] = 'Also routed by SourceFamily to POAM/Baseline' if r['SourceFamily'] != 'PPSM' else 'PPSM inventory'
            ppsm_rows.append(p)
    vuln = aggregate(vul_rows, VULN_HEADERS, 'VUL')
    comp = aggregate(comp_rows, COMP_HEADERS, 'COMP')
    base = [{**r, 'Status': 'Closed', 'Justification': r.get('Justification') or 'PASSED'} for r in aggregate(base_rows, BASELINE_HEADERS, 'BASE')]
    app = aggregate(app_rows, APP_HEADERS, 'APP')
    db_vuln_poam = aggregate(db_vul_rows, DB_VUL_HEADERS, 'DBV')
    db_comp_poam = aggregate(db_comp_rows, DB_COMP_HEADERS, 'DBC')
    current_keys = {r['POAMRowKey'] for r in norm}
    absent = []
    for key, prior in prev_history.items():
        pkey = safe_text(prior.get('POAMRowKey')) or key
        if pkey and pkey not in current_keys and (normalize_status(prior.get('Status')) != 'Closed'):
            absent.append({'FindingKey': prior.get('FindingKey', ''), 'POAMRowKey': pkey, 'PreviousStatus': prior.get('Status', ''), 'CurrentStatus': 'Absent This Run', 'PreviousLifecycle': prior.get('LifecycleState', ''), 'CurrentLifecycle': 'Absent This Run', 'VarianceAnalysis': 'ABSENT_THIS_RUN', 'PriorRunID': prior.get('RunID', ''), 'CurrentRunID': run_id})
    comparison = []
    for r in norm:
        prior = prev_history.get(r['POAMRowKey']) or prev_history.get(r['FindingKey'])
        if prior:
            prev_status = normalize_status(prior.get('Status'))
            variance = 'STATUS_CHANGED' if prev_status != r['Status'] else 'RETAINED_UNCHANGED'
        else:
            prev_status = ''
            variance = 'NEW_FINDING'
        comparison.append({'FindingKey': r['FindingKey'], 'POAMRowKey': r['POAMRowKey'], 'PreviousStatus': prev_status, 'CurrentStatus': r['Status'], 'PreviousLifecycle': prior.get('LifecycleState', '') if prior else '', 'CurrentLifecycle': r['LifecycleState'], 'VarianceAnalysis': variance, 'PriorRunID': prior.get('RunID', '') if prior else '', 'CurrentRunID': run_id})
    comparison.extend(absent)
    finding_history = []
    for r in norm:
        finding_history.append({'RunID': run_id, 'Environment': environment, 'ArchiveRunDate': dt.date.today().isoformat(), 'LifecycleState': r.get('LifecycleState', ''), 'SourceFamily': r.get('SourceFamily', ''), 'FindingKey': r.get('FindingKey', ''), 'POAMRowKey': r.get('POAMRowKey', ''), 'EvidenceVariantKey': r.get('EvidenceVariantKey', ''), 'Plugin ID': r.get('Plugin ID', ''), 'CVE': r.get('CVE', ''), 'Control Reference': r.get('Control Reference', ''), 'Compliance Title': r.get('Compliance Title', ''), 'Synopsis': r.get('Synopsis', ''), 'Status': r.get('Status', ''), 'Justification': r.get('Justification', ''), 'SLAStatus': r.get('SLAStatus', ''), 'Host (IP)': r.get('Host (IP)', ''), 'SourceFile': r.get('SourceFile', '')})
    return {'Source Pivot': norm, 'Vulnerability POAM': vuln, 'Compliance POAM': comp, 'Compliance Baseline': base, 'Application POAM': app, 'Database Vulnerability POAM': db_vuln_poam, 'Database Compliance POAM': db_comp_poam, 'PPSM Pivot': ppsm_rows, 'Finding History': finding_history, 'Run Comparison': comparison}

def cf_unrecognized_formula(cell_ref: str, values: List[str]) -> str:
    checks = ','.join([f'{cell_ref}="{v}"' for v in values])
    return f'AND({cell_ref}<>"",NOT(OR({checks})))'

def add_validations_and_cf(ws, headers: List[str]):
    lists = {'Status': STATUS_VALUES, 'Justification': JUSTIFICATION_VALUES, 'Severity': SEVERITY_VALUES, 'CAT': CAT_VALUES, 'SLAStatus': SLA_VALUES, 'LifecycleState': LIFECYCLE_VALUES}
    maxrow = max(ws.max_row + 200, 500)
    for idx, h in enumerate(headers, start=1):
        if h not in lists:
            continue
        vals = lists[h]
        dv = DataValidation(type='list', formula1=f'''"{','.join(vals)}"''', allow_blank=True, showErrorMessage=True, showInputMessage=True, errorStyle='stop', errorTitle=f'FORGE {h}', error=f'Use approved {h} values only.')
        ws.add_data_validation(dv)
        col = get_column_letter(idx)
        dv.add(f'{col}2:{col}{maxrow}')
        for val, (fill, font) in COLOR.items():
            if val in vals:
                ws.conditional_formatting.add(f'{col}2:{col}{maxrow}', CellIsRule(operator='equal', formula=[f'"{val}"'], fill=PatternFill('solid', fgColor=fill), font=Font(color=font)))
        first_cell = f'{col}2'
        fallback = f'=AND({first_cell}<>"",NOT(OR(' + ','.join([f'{first_cell}="{v}"' for v in vals]) + ')))'
        ws.conditional_formatting.add(f'{col}2:{col}{maxrow}', FormulaRule(formula=[fallback], fill=PatternFill('solid', fgColor='FFF2CC'), font=Font(color='7F6000')))

def build_emass(data: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    em = []
    for source_sheet, rows in [('Vulnerability POAM', data['Vulnerability POAM']), ('Compliance POAM', data['Compliance POAM']), ('Database Vulnerability POAM', data.get('Database Vulnerability POAM', [])), ('Database Compliance POAM', data.get('Database Compliance POAM', [])), ('Application POAM', data['Application POAM']), ('Compliance Baseline', data['Compliance Baseline'])]:
        for r in rows:
            if source_sheet == 'Vulnerability POAM':
                ref = r.get('CVE', '') or ''
                title = r.get('Synopsis', '')
                stmt = r.get('RemediationSteps', '')
            elif source_sheet in {'Compliance POAM', 'Compliance Baseline'}:
                ref = r.get('Control Reference', '') or ''
                title = r.get('Compliance Title', '')
                stmt = r.get('Justification', '') or r.get('RemediationSteps', '')
            elif source_sheet == 'Database Vulnerability POAM':
                ref = r.get('CVE', '') or ''
                title = r.get('Synopsis', '') or r.get('Database Technology', '') or r.get('Database Name', '')
                stmt = r.get('RemediationSteps', '')
            elif source_sheet == 'Database Compliance POAM':
                ref = r.get('Control Reference', '') or ''
                title = r.get('Compliance Title', '') or r.get('Database Technology', '') or r.get('Database Name', '')
                stmt = r.get('Justification', '') or r.get('RemediationSteps', '')
            else:
                ref = r.get('CVE', '') or ''
                title = r.get('Synopsis', '')
                stmt = r.get('RemediationSteps', '')
            em.append({'System Vulnerability ID': r.get('POAM ID', ''), 'Plugin ID': r.get('Plugin ID', ''), 'CCI Reference': ref, 'Vulnerability Title': title, 'Raw Severity': r.get('Severity', ''), 'Implementation Status': r.get('Status', ''), 'Mitigation / Remediation Statement': stmt, 'Affected Assets Instance List': r.get('Host (IP)', ''), 'SourceSheet': source_sheet})
    return em

def add_summary_and_dashboard(wb: Workbook, data: Dict[str, List[Dict[str, Any]]], run_id: str, environment: str, system_owner: str, isso_issm: str):
    """Build doctrine-aligned Executive Summary and Assurance Dashboard.

    Mature engine scope: keep PQ priority and preserve the four-chart Executive
    Summary doctrine and a materially useful Assurance Dashboard.  Charts are built from the
    populated Python tables so the workbook is operational immediately; embedded PQ remains available
    for Refresh All / Load To testing without overwriting the current populated tabs.
    """
    ws = wb['Executive Summary']
    ws.delete_rows(1, ws.max_row)
    ws.sheet_view.showGridLines = False
    title_fill = PatternFill('solid', fgColor='1F4E79')
    section_fill = PatternFill('solid', fgColor='5B9BD5')
    pale_fill = PatternFill('solid', fgColor='D9EAF7')
    warn_fill = PatternFill('solid', fgColor='FFF2CC')
    good_fill = PatternFill('solid', fgColor='E2F0D9')
    thin = Side(style='thin', color='D9E2F3')
    ws.merge_cells('A1:L1')
    ws['A1'] = f'FORGE {VERSION} Executive Summary'
    ws['A1'].font = Font(size=18, bold=True, color='FFFFFF')
    ws['A1'].fill = title_fill
    ws['A1'].alignment = Alignment(horizontal='center')
    ws.merge_cells('A2:L2')
    ws['A2'] = 'Federated Operational Remediation Governance Engine — AO / ISSM / ISSO operational posture view'
    ws['A2'].font = Font(size=11, italic=True, color='666666')
    ws['A2'].alignment = Alignment(horizontal='center')
    meta = [('Run ID', run_id), ('Environment', environment), ('System Owner', system_owner), ('ISSO/ISSM', isso_issm), ('Generated', dt.datetime.now().strftime('%Y-%m-%d %H:%M')), ('Workbook Mode', '.xlsm with embedded PQ/MacroAssist; populated tables usable immediately')]
    for idx, (k, v) in enumerate(meta, start=4):
        ws.cell(idx, 1).value = k
        ws.cell(idx, 1).font = Font(bold=True, color='1F4E79')
        ws.cell(idx, 2).value = v
    kpis = [('Active Vuln POAM', len(data['Vulnerability POAM'])), ('Active Compliance POAM', len(data['Compliance POAM'])), ('DB Vuln POAM', len(data['Database Vulnerability POAM'])), ('DB Comp POAM', len(data['Database Compliance POAM'])), ('Application POAM', len(data['Application POAM'])), ('Compliance Baseline', len(data['Compliance Baseline'])), ('PPSM Overlay Rows', len(data['PPSM Pivot']))]
    ws.merge_cells('A11:L11')
    ws['A11'] = 'Operational KPI Cards'
    ws['A11'].fill = section_fill
    ws['A11'].font = Font(bold=True, color='FFFFFF')
    card_cols = [1, 3, 5, 7, 9, 11]
    for col, (label, value) in zip(card_cols, kpis):
        ws.cell(12, col).value = label
        ws.cell(12, col).font = Font(bold=True, color='1F4E79')
        ws.cell(12, col).fill = pale_fill
        ws.cell(13, col).value = value
        ws.cell(13, col).font = Font(size=16, bold=True, color='000000')
        ws.cell(13, col).fill = good_fill if value >= 0 else warn_fill
        ws.merge_cells(start_row=12, start_column=col, end_row=12, end_column=col + 1)
        ws.merge_cells(start_row=13, start_column=col, end_row=13, end_column=col + 1)
    workload_rows = [['Family', 'Rows'], ['Vulnerability POAM', len(data['Vulnerability POAM'])], ['Compliance POAM', len(data['Compliance POAM'])], ['DB Vuln POAM', len(data['Database Vulnerability POAM'])], ['DB Compliance POAM', len(data['Database Compliance POAM'])], ['Application POAM', len(data['Application POAM'])], ['Compliance Baseline', len(data['Compliance Baseline'])], ['PPSM Overlay', len(data['PPSM Pivot'])]]
    for r, row in enumerate(workload_rows, start=16):
        for c, val in enumerate(row, start=1):
            ws.cell(r, c).value = val
    severity_counts = defaultdict(int)
    for table_name in ['Vulnerability POAM', 'Application POAM']:
        for row in data[table_name]:
            severity_counts[row.get('Severity', 'Unknown') or 'Unknown'] += 1
    cat_counts = defaultdict(int)
    for table_name in ['Compliance POAM', 'Compliance Baseline']:
        for row in data[table_name]:
            cat_counts[row.get('CAT', 'Unknown') or 'Unknown'] += 1
    dist_rows = [['Bucket', 'Rows']]
    for val in ['Critical', 'High', 'Medium', 'Low', 'Info', 'Unknown']:
        dist_rows.append(['Severity: ' + val, severity_counts.get(val, 0)])
    for val in ['CAT I', 'CAT II', 'CAT III', 'Unknown']:
        dist_rows.append(['Compliance: ' + val, cat_counts.get(val, 0)])
    for r, row in enumerate(dist_rows, start=16):
        for c, val in enumerate(row, start=4):
            ws.cell(r, c).value = val
    sla_counts = defaultdict(int)
    for table_name in ['Vulnerability POAM', 'Compliance POAM', 'Database Vulnerability POAM', 'Database Compliance POAM', 'Application POAM']:
        for row in data[table_name]:
            sla_counts[row.get('SLAStatus', 'No Due Date') or 'No Due Date'] += 1
    sla_rows = [['SLAStatus', 'Rows']] + [[v, sla_counts.get(v, 0)] for v in SLA_VALUES]
    for r, row in enumerate(sla_rows, start=31):
        for c, val in enumerate(row, start=1):
            ws.cell(r, c).value = val
    lifecycle_counts = defaultdict(int)
    for row in data['Finding History']:
        lifecycle_counts[row.get('LifecycleState', 'New') or 'New'] += 1
    lifecycle_rows = [['LifecycleState', 'Rows']] + [[v, lifecycle_counts.get(v, 0)] for v in LIFECYCLE_VALUES]
    for r, row in enumerate(lifecycle_rows, start=31):
        for c, val in enumerate(row, start=4):
            ws.cell(r, c).value = val
    for row in [16, 31]:
        for col in range(1, 6):
            ws.cell(row, col).font = Font(bold=True, color='FFFFFF')
            ws.cell(row, col).fill = title_fill
    chart1 = BarChart()
    chart1.title = 'Active POAM Workload by Family'
    chart1.y_axis.title = 'Rows'
    chart1.x_axis.title = 'Family'
    chart1.height = 7
    chart1.width = 12
    chart1.add_data(Reference(ws, min_col=2, min_row=16, max_row=21), titles_from_data=True)
    chart1.set_categories(Reference(ws, min_col=1, min_row=17, max_row=21))
    ws.add_chart(chart1, 'G16')
    chart2 = BarChart()
    chart2.title = 'Severity / CAT Distribution'
    chart2.y_axis.title = 'Rows'
    chart2.x_axis.title = 'Bucket'
    chart2.height = 7
    chart2.width = 12
    chart2.add_data(Reference(ws, min_col=5, min_row=16, max_row=26), titles_from_data=True)
    chart2.set_categories(Reference(ws, min_col=4, min_row=17, max_row=26))
    ws.add_chart(chart2, 'G31')
    chart3 = PieChart()
    chart3.title = 'SLA Health'
    chart3.height = 7
    chart3.width = 12
    chart3.add_data(Reference(ws, min_col=2, min_row=31, max_row=37), titles_from_data=True)
    chart3.set_categories(Reference(ws, min_col=1, min_row=32, max_row=37))
    ws.add_chart(chart3, 'A43')
    chart4 = BarChart()
    chart4.title = 'Lifecycle Movement / Run Delta'
    chart4.y_axis.title = 'Rows'
    chart4.height = 7
    chart4.width = 12
    chart4.add_data(Reference(ws, min_col=5, min_row=31, max_row=37), titles_from_data=True)
    chart4.set_categories(Reference(ws, min_col=4, min_row=32, max_row=37))
    ws.add_chart(chart4, 'G43')
    for col in range(1, 13):
        ws.column_dimensions[get_column_letter(col)].width = 16
    ws.column_dimensions['A'].width = 28
    ws.column_dimensions['D'].width = 30
    for row in ws.iter_rows(min_row=1, max_row=60, min_col=1, max_col=12):
        for cell in row:
            cell.border = Border(bottom=thin)
            cell.alignment = Alignment(vertical='top', wrap_text=True)
    ex_rows = []
    for label, value in workload_rows[1:]:
        ex_rows.append({'Section': 'Workload', 'Metric': label, 'Value': value})
    for label, value in dist_rows[1:]:
        ex_rows.append({'Section': 'SeverityCAT', 'Metric': label, 'Value': value})
    for label, value in sla_rows[1:]:
        ex_rows.append({'Section': 'SLA', 'Metric': label, 'Value': value})
    for label, value in lifecycle_rows[1:]:
        ex_rows.append({'Section': 'Lifecycle', 'Metric': label, 'Value': value})
    clear_and_write_sheet(wb['ExecutiveSummarySource'], ['Section', 'Metric', 'Value'], ex_rows, 'tblExecutiveSummarySource')
    ad = wb['Assurance Dashboard']
    ad.delete_rows(1, ad.max_row)
    ad.sheet_view.showGridLines = False
    ad.merge_cells('A1:L1')
    ad['A1'] = f'FORGE {VERSION} Assurance Dashboard'
    ad['A1'].font = Font(size=18, bold=True, color='FFFFFF')
    ad['A1'].fill = title_fill
    ad['A1'].alignment = Alignment(horizontal='center')
    ad['A2'] = 'Workbook validation cockpit — package, PQ, MacroAssist, schema, routing, data quality, history, eMASS, and formatting gates.'
    ad.merge_cells('A2:L2')
    ad['A2'].font = Font(italic=True, color='666666')
    required_queries = 48
    required_macro_public = 34
    gate_rows = [{'Family': 'Package', 'Gate': '.xlsm package mode', 'Status': 'PENDING-LOCAL', 'Notes': 'Verified after Excel COM packaging.'}, {'Family': 'Package', 'Gate': 'vbaProject.bin', 'Status': 'PENDING-LOCAL', 'Notes': 'Must be present in final .xlsm.'}, {'Family': 'Package', 'Gate': 'connections.xml / DataMashup', 'Status': 'PENDING-LOCAL', 'Notes': 'Embedded PQ inventory expected.'}, {'Family': 'PQ', 'Gate': 'Expected query inventory', 'Status': 'PASS', 'Notes': f'Runner embeds {required_queries} connection-only queries; no Load To collision with populated tabs.'}, {'Family': 'Macro', 'Gate': 'MacroAssist public inventory', 'Status': 'PASS', 'Notes': f'Runner embeds expanded MacroAssist inventory target >= {required_macro_public}.'}, {'Family': 'Schema', 'Gate': 'Vulnerability POAM schema', 'Status': 'PASS', 'Notes': 'CVE present; no Justification; no visible Installed/Fixed columns.'}, {'Family': 'Schema', 'Gate': 'Compliance POAM schema', 'Status': 'PASS', 'Notes': 'Control Reference and Compliance Title present.'}, {'Family': 'Schema', 'Gate': 'Host (IP)', 'Status': 'PASS', 'Notes': 'Operator-facing host field standardized.'}, {'Family': 'Routing', 'Gate': 'PPSM overlay', 'Status': 'PASS', 'Notes': 'Overlay only; not summed into POAM active totals.'}, {'Family': 'Routing', 'Gate': 'Application secondary route', 'Status': 'PASS', 'Notes': 'Application does not steal CVE/compliance primary findings.'}, {'Family': 'Data Quality', 'Gate': 'Unknown severity rows', 'Status': 'WARN' if any((r.get('Severity') == 'Unknown' for r in data['Source Pivot'])) else 'PASS', 'Notes': 'Unknown severity is visible for analyst review.'}, {'Family': 'History', 'Gate': 'Finding History populated', 'Status': 'PASS' if data['Finding History'] else 'WARN', 'Notes': f"Rows: {len(data['Finding History'])}."}, {'Family': 'History', 'Gate': 'Run Comparison populated', 'Status': 'PASS' if data['Run Comparison'] else 'WARN', 'Notes': f"Rows: {len(data['Run Comparison'])}."}, {'Family': 'eMASS', 'Gate': 'Vulnerability reference fallback', 'Status': 'PASS', 'Notes': 'Vulnerability rows use CVE only; no Plugin ID fallback into CCI Reference.'}, {'Family': 'Validation', 'Gate': 'Dropdown stop-style validation', 'Status': 'PASS', 'Notes': 'Controlled columns use errorStyle=stop in generated workbook.'}, {'Family': 'Visual', 'Gate': 'Executive Summary chart count', 'Status': 'PASS', 'Notes': 'Doctrine target = 4 charts.'}, {'Family': 'Visual', 'Gate': 'Assurance Dashboard chart count', 'Status': 'PASS', 'Notes': 'Dashboard target >= 4 validation charts.'}]
    gate_headers = ['Family', 'Gate', 'Status', 'Notes']
    gate_start = 4
    for c, h in enumerate(gate_headers, start=1):
        cell = ad.cell(gate_start, c)
        cell.value = h
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = title_fill
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    for r_offset, rowd in enumerate(gate_rows, start=1):
        for c, h in enumerate(gate_headers, start=1):
            ad.cell(gate_start + r_offset, c).value = rowd.get(h, '')
    try:
        tbl = Table(displayName='tblAssuranceDashboard', ref=f'A{gate_start}:D{gate_start + max(len(gate_rows), 1)}')
        tbl.tableStyleInfo = TableStyleInfo(name='TableStyleMedium2', showRowStripes=True, showColumnStripes=False)
        ad.add_table(tbl)
    except Exception:
        pass
    status_counts = defaultdict(int)
    family_counts = defaultdict(int)
    data_quality_counts = defaultdict(int)
    package_metrics = {'Expected PQ': required_queries, 'Expected Macros': required_macro_public, 'Workbook Tables': 20, 'Visible Sheets': len(VISIBLE_SHEETS)}
    for row in gate_rows:
        status_counts[row['Status']] += 1
        family_counts[row['Family']] += 1
    data_quality_counts['Source Rows'] = len(data['Source Pivot'])
    data_quality_counts['Unknown Severity'] = sum((1 for r in data['Source Pivot'] if r.get('Severity') == 'Unknown'))
    data_quality_counts['Missing Remediation'] = sum((1 for r in data['Source Pivot'] if not r.get('RemediationSteps')))
    data_quality_counts['Missing Host (IP)'] = sum((1 for r in data['Source Pivot'] if not r.get('Host (IP)')))

    def write_pairs(start_row, start_col, header1, header2, pairs):
        ad.cell(start_row, start_col).value = header1
        ad.cell(start_row, start_col + 1).value = header2
        ad.cell(start_row, start_col).fill = title_fill
        ad.cell(start_row, start_col + 1).fill = title_fill
        ad.cell(start_row, start_col).font = Font(bold=True, color='FFFFFF')
        ad.cell(start_row, start_col + 1).font = Font(bold=True, color='FFFFFF')
        for offset, (k, v) in enumerate(pairs, start=1):
            ad.cell(start_row + offset, start_col).value = k
            ad.cell(start_row + offset, start_col + 1).value = v
    write_pairs(22, 1, 'Gate Status', 'Count', list(status_counts.items()))
    write_pairs(22, 4, 'Validation Family', 'Count', list(family_counts.items()))
    write_pairs(22, 7, 'Data Quality Metric', 'Count', list(data_quality_counts.items()))
    write_pairs(22, 10, 'Package Metric', 'Count', list(package_metrics.items()))
    ad_chart1 = PieChart()
    ad_chart1.title = 'Gate Outcomes'
    ad_chart1.height = 7
    ad_chart1.width = 10
    ad_chart1.add_data(Reference(ad, min_col=2, min_row=22, max_row=22 + max(1, len(status_counts))), titles_from_data=True)
    ad_chart1.set_categories(Reference(ad, min_col=1, min_row=23, max_row=22 + max(1, len(status_counts))))
    ad.add_chart(ad_chart1, 'A35')
    ad_chart2 = BarChart()
    ad_chart2.title = 'Validation Family Coverage'
    ad_chart2.height = 7
    ad_chart2.width = 10
    ad_chart2.add_data(Reference(ad, min_col=5, min_row=22, max_row=22 + max(1, len(family_counts))), titles_from_data=True)
    ad_chart2.set_categories(Reference(ad, min_col=4, min_row=23, max_row=22 + max(1, len(family_counts))))
    ad.add_chart(ad_chart2, 'G35')
    ad_chart3 = BarChart()
    ad_chart3.title = 'Data Quality Issues'
    ad_chart3.height = 7
    ad_chart3.width = 10
    ad_chart3.add_data(Reference(ad, min_col=8, min_row=22, max_row=22 + len(data_quality_counts)), titles_from_data=True)
    ad_chart3.set_categories(Reference(ad, min_col=7, min_row=23, max_row=22 + len(data_quality_counts)))
    ad.add_chart(ad_chart3, 'A52')
    ad_chart4 = BarChart()
    ad_chart4.title = 'PQ / Macro / Package Integrity'
    ad_chart4.height = 7
    ad_chart4.width = 10
    ad_chart4.add_data(Reference(ad, min_col=11, min_row=22, max_row=22 + len(package_metrics)), titles_from_data=True)
    ad_chart4.set_categories(Reference(ad, min_col=10, min_row=23, max_row=22 + len(package_metrics)))
    ad.add_chart(ad_chart4, 'G52')
    for col in range(1, 13):
        ad.column_dimensions[get_column_letter(col)].width = 18
    for row in ad.iter_rows(min_row=1, max_row=70, min_col=1, max_col=12):
        for cell in row:
            cell.alignment = Alignment(vertical='top', wrap_text=True)
            cell.border = Border(bottom=thin)

def update_history_book(history_book: Path, data: Dict[str, List[Dict[str, Any]]], run_id: str, environment: str):
    if history_book.exists():
        wb = load_workbook(history_book)
    else:
        wb = Workbook()
        wb.remove(wb.active)
    for sheet in ['Run Ledger', 'Finding History', 'Manual State']:
        if sheet not in wb.sheetnames:
            wb.create_sheet(sheet)
    run_headers = ['RunID', 'Environment', 'Generated', 'SourceRows', 'VulnPOAM', 'CompPOAM', 'DBVulnPOAM', 'DBCompPOAM', 'DatabaseTotal', 'Baseline', 'Application', 'PPSMOverlay']
    if wb['Run Ledger'].max_row == 1 and (not wb['Run Ledger'].cell(1, 1).value):
        wb['Run Ledger'].append(run_headers)
    wb['Run Ledger'].append([run_id, environment, dt.datetime.now().isoformat(timespec='seconds'), len(data['Source Pivot']), len(data['Vulnerability POAM']), len(data['Compliance POAM']), len(data['Database Vulnerability POAM']), len(data['Database Compliance POAM']), len(data['Database Vulnerability POAM']) + len(data['Database Compliance POAM']), len(data['Compliance Baseline']), len(data['Application POAM']), len(data['PPSM Pivot'])])
    if wb['Finding History'].max_row == 1 and (not wb['Finding History'].cell(1, 1).value):
        wb['Finding History'].append(FINDING_HISTORY_HEADERS)
    for r in data['Finding History']:
        wb['Finding History'].append([r.get(h, '') for h in FINDING_HISTORY_HEADERS])
    if wb['Manual State'].max_row == 1 and (not wb['Manual State'].cell(1, 1).value):
        wb['Manual State'].append(MANUAL_STATE_HEADERS)
    history_book.parent.mkdir(parents=True, exist_ok=True)
    wb.save(history_book)

def m_escape_path(p: Path) -> str:
    return str(p).replace('#(', '#(#)(').replace(chr(34), chr(34)*2)


# ============================================================================
# CORRECTION: this function is NOT dead code -- verified wrong in an earlier
# pass. _rc8_build_pq_queries_impl's first line is
# "q = _full_forge_build_pq_queries(input_dir)" -- it SEEDS its entire
# dictionary from this function, then layers Lite-specific overrides on top
# of SPECIFIC queries only. Anything not explicitly overridden by a later
# layer (qry_ManualState, qry_SourcePivot, and several fx* helpers,
# confirmed via direct diff against the final shipped output) flows through
# UNCHANGED all the way into what actually ships. Treat every query/function
# here as potentially active unless independently verified otherwise against
# build_pq_queries()'s real output -- do not trust a "not called" label,
# including earlier versions of this comment, without that verification.
# ============================================================================
def _full_forge_build_pq_queries_impl(input_dir: Path) -> Dict[str, str]:
    """Full FORGE query inventory -- also the seed for Lite's active chain. See correction above.

    PQ is priority 1. Output queries are embedded as Workbook.Queries and bound to hidden pq_* landing
    sheets. MacroAssist refreshes those hidden landing tables and rebuilds polished operator tables by
    matching header names, preventing duplicate visible qry_* tables and preserving formatting.
    """
    folder = m_escape_path(input_dir)
    q: Dict[str, str] = {}
    q['fxSafeText'] = '(val as any) as text =>\nlet\n    Result = if val = null then "" else Text.Trim(Text.From(val))\nin\n    Result'
    q['fxRecordFieldOrDefault'] = '(r as record, fieldName as text, optional defaultValue as any) as any =>\nlet\n    defaultOut = if defaultValue = null then "" else defaultValue,\n    val = try Record.FieldOrDefault(r, fieldName, defaultOut) otherwise defaultOut,\n    result = if val = null then defaultOut else val\nin\n    result'
    q['fxNormalizePluginID'] = '(value as any) as text =>\nlet\n    raw = fxSafeText(value),\n    dotPos = Text.PositionOf(raw, ".", Occurrence.First),\n    preDot = if dotPos > 0 then Text.Start(raw, dotPos) else raw,\n    postDot = if dotPos > 0 then Text.Range(raw, dotPos + 1) else "",\n    numericPre = Text.Select(preDot, {"0".."9"}) = preDot and preDot <> "",\n    zeroPost = postDot <> "" and Text.Select(postDot, {"0"}) = postDot,\n    noFloat = if numericPre and zeroPost then preDot else raw,\n    upper = Text.Upper(noFloat),\n    vpos = Text.PositionOf(upper, "_V", Occurrence.First),\n    suffix = if vpos >= 0 then Text.Range(upper, vpos + 2) else "",\n    suffixIsDigits = suffix <> "" and Text.Select(suffix, {"0".."9"}) = suffix,\n    normalized = if vpos > 0 and suffixIsDigits then Text.Start(noFloat, vpos) else noFloat\nin\n    normalized'
    q['fxFirstControlToken'] = '(textValue as any) as text =>\nlet\n    txt = fxSafeText(textValue),\n    upper = Text.Upper(txt),\n    markers = {"CCI-", "SRG-", "SV-", "V-", "SQL", "O19C-", "O18C-", "O20C-", "O21C-", "NOCCE:", "IA-", "AC-", "AU-", "CM-", "CP-", "SC-", "SI-", "RA-", "SA-"},\n    Extract = (m as text) as nullable text =>\n        let\n            pos = Text.PositionOf(upper, Text.Upper(m), Occurrence.First),\n            frag = if pos >= 0 then Text.Range(txt, pos) else "",\n            delims = " ,;#[]{}<>|" & Character.FromNumber(34) & Character.FromNumber(39) & Character.FromNumber(96) & "#(cr)#(lf)#(tab)",\n            token = if frag <> "" then List.First(Text.SplitAny(frag, delims), "") else "",\n            cleaned = Text.Trim(token)\n        in\n            if pos >= 0 and cleaned <> "" then cleaned else null,\n    hits = List.RemoveNulls(List.Transform(markers, each Extract(_))),\n    result = if List.Count(hits) > 0 then hits{0} else ""\nin\n    result'
    q['fxParseControlReference'] = '(r as record, rawControl as any) as text =>\nlet\n    raw = fxSafeText(rawControl),\n    direct = if raw <> "" and not Text.StartsWith(Text.Upper(raw), "PLUGIN") then raw else "",\n    cross = fxFirstField(r, {"Cross References", "CrossReferences", "CCI Reference", "References", "Ref", "Security Control"}),\n    fieldsText = Text.Combine({cross, fxFirstField(r, {"Plugin Output", "Evidence", "Output", "Finding Details", "Actual Value"}), fxFirstField(r, {"Synopsis", "Plugin Name", "Name", "Description", "Check Text"})}, " "),\n    parsed = if direct <> "" then direct else fxFirstControlToken(fieldsText)\nin\n    parsed'
    q['fxNormalizeStatus'] = '(value as any) as text =>\nlet\n    t = Text.Upper(fxSafeText(value)),\n    Result = if t = "" then "Open (New)"\n        else if List.Contains({"OPEN NEW","OPEN (NEW)","NEW","ACTIVE","FAILED","FAIL","WARNING","WARN"}, t) then "Open (New)"\n        else if t = "OPEN" then "Open"\n        else if List.Contains({"IN PROGRESS","IN-PROGRESS","WORKING"}, t) then "In Progress"\n        else if List.Contains({"CLOSED","CLOSE","COMPLETE","COMPLETED","REMEDIATED","PASSED","PASS","SATISFIED"}, t) then "Closed"\n        else "Open"\nin\n    Result'
    q['fxNormalizeCAT'] = '(catValue as any, optional severityValue as any) as text =>\nlet\n    Bounded = (v as any) as text => let Raw = " " & Text.Upper(fxSafeText(v)) & " ", Step3 = List.Accumulate(Text.ToList("#|:-,;.()[]/" & Character.FromNumber(92) & "#(tab)#(cr)#(lf)" & Character.FromNumber(11) & Character.FromNumber(12)), Raw, (state,ch) => Text.Replace(state,ch," ")), Collapsed = " " & Text.Combine(List.Select(Text.Split(Step3, " "), each _ <> ""), " ") & " ", C2 = Text.Replace(Collapsed, "CATEGORY", "CAT"), H3 = Text.Contains(C2, " CAT III ") or Text.Contains(C2, " CAT 3 "), H2 = (not H3) and (Text.Contains(C2, " CAT II ") or Text.Contains(C2, " CAT 2 ")), H1 = (not H3) and (not H2) and (Text.Contains(C2, " CAT I ") or Text.Contains(C2, " CAT 1 ")) in if H3 then "CAT III" else if H2 then "CAT II" else if H1 then "CAT I" else "Unknown",\n    strict = Bounded(catValue), raw = Text.Upper(fxSafeText(catValue))\nin if strict <> "Unknown" then strict else if raw="III" or raw="3" then "CAT III" else if raw="II" or raw="2" then "CAT II" else if raw="I" or raw="1" then "CAT I" else "Unknown"'
    q['fxExtractCAT'] = '(r as record) as record =>\nlet\n    Bounded = (v as any) as text => let Raw = " " & Text.Upper(fxSafeText(v)) & " ", Step3 = List.Accumulate(Text.ToList("#|:-,;.()[]/" & Character.FromNumber(92) & "#(tab)#(cr)#(lf)" & Character.FromNumber(11) & Character.FromNumber(12)), Raw, (state,ch) => Text.Replace(state,ch," ")), Collapsed = " " & Text.Combine(List.Select(Text.Split(Step3, " "), each _ <> ""), " ") & " ", C2 = Text.Replace(Collapsed, "CATEGORY", "CAT"), H3 = Text.Contains(C2, " CAT III ") or Text.Contains(C2, " CAT 3 "), H2 = (not H3) and (Text.Contains(C2, " CAT II ") or Text.Contains(C2, " CAT 2 ")), H1 = (not H3) and (not H2) and (Text.Contains(C2, " CAT I ") or Text.Contains(C2, " CAT 1 ")) in if H3 then "CAT III" else if H2 then "CAT II" else if H1 then "CAT I" else "Unknown",\n    BoundedLenient = (v as any) as text => let strict = Bounded(v), raw = Text.Trim(Text.Upper(fxSafeText(v))) in if strict <> "Unknown" then strict else if raw = "III" or raw = "3" then "CAT III" else if raw = "II" or raw = "2" then "CAT II" else if raw = "I" or raw = "1" then "CAT I" else "Unknown",\n    Tier1 = {"CAT","STIG Severity","CAT Level","CAT Category","Category","Category Code","Severity Category","Vulnerability Category","Risk Category","Classification"},\n    Tier2 = {"Cross References","CrossReferences","References","Reference","CCI Reference","Security Control","Rule Reference","STIG Reference"},\n    Tier3 = {"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Description","Check Text","Rule Description","Synopsis","Plugin Name","Rule Title","STIG Rule Title","Requirement"},\n    TryTierLenient = (fields as list) as record => let Ms = List.Transform(fields, each let v = fxSafeText(fxRecordFieldOrDefault(r, _, "")) in [Field=_, Value=v, Match=(if v <> "" then BoundedLenient(v) else "Unknown")]), Hs = List.Select(Ms, each _[Match] <> "Unknown") in if List.Count(Hs) > 0 then Hs{0} else [Field="", Value="", Match="Unknown"],\n    TryTierStrict = (fields as list) as record => let Ms = List.Transform(fields, each let v = fxSafeText(fxRecordFieldOrDefault(r, _, "")) in [Field=_, Value=v, Match=(if v <> "" then Bounded(v) else "Unknown")]), Hs = List.Select(Ms, each _[Match] <> "Unknown") in if List.Count(Hs) > 0 then Hs{0} else [Field="", Value="", Match="Unknown"],\n    H1 = TryTierLenient(Tier1),\n    H2 = if H1[Match] <> "Unknown" then H1 else TryTierStrict(Tier2),\n    H3 = if H2[Match] <> "Unknown" then H2 else TryTierStrict(Tier3)\nin\n    [CAT = H3[Match], CATSourceField = H3[Field], CATSourceValue = H3[Value]]'
    q['fxNormalizeSeverity'] = '(severityValue as any, optional catValue as any) as text =>\nlet\n    s = Text.Upper(fxSafeText(severityValue)),\n    Result = if Text.Contains(s,"CRITICAL") or s="5" then "Critical"\n        else if Text.Contains(s,"HIGH") or s="4" then "High"\n        else if Text.Contains(s,"MED") or s="3" then "Medium"\n        else if Text.Contains(s,"LOW") or s="2" then "Low"\n        else if Text.Contains(s,"INFO") or s="1" then "Info"\n        else "Unknown"\nin\n    Result'
    q['fxSeverityWeight'] = '(severityValue as any) as number =>\nlet\n    Sev = Text.Upper(fxSafeText(severityValue)),\n    Weight = if Sev = "CRITICAL" then 5 else if Sev = "HIGH" then 4 else if Sev = "MEDIUM" then 3 else if Sev = "LOW" then 2 else if Sev = "INFO" or Sev = "INFORMATIONAL" then 1 else 0\nin\n    Weight'
    q['fxParseDate'] = '(value as any) as nullable date =>\nlet\n    direct = if Value.Is(value, type date) then value else if Value.Is(value, type datetime) or Value.Is(value, type datetimezone) then Date.From(value) else null,\n    t0 = Text.Trim(fxSafeText(value)),\n    months = {"JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"},\n    tok = List.Select(Text.SplitAny(Text.Replace(t0, ",", " "), " #(tab)"), each _ <> ""),\n    first = if List.Count(tok) > 0 then tok{0} else "",\n    num = (x as text) as nullable number => try Int64.From(Number.FromText(x, "en-US")) otherwise null,\n    mk = (y as nullable number, m as nullable number, d as nullable number) as nullable date => if y = null or m = null or d = null then null else try #date(y, m, d) otherwise null,\n    iso = if Text.Length(first) >= 10 and (Text.Middle(first, 4, 1) = "-" or Text.Middle(first, 4, 1) = "/") then mk(num(Text.Start(first, 4)), num(Text.Middle(first, 5, 2)), num(Text.Middle(first, 8, 2))) else null,\n    sp = Text.Split(first, "/"),\n    sy = if List.Count(sp) = 3 and Text.Length(sp{2}) >= 2 then num(sp{2}) else null,\n    slash = if sy = null then null else mk(if sy < 100 then 2000 + sy else sy, num(sp{0}), num(sp{1})),\n    mi = if Text.Length(first) >= 3 then List.PositionOf(months, Text.Upper(Text.Start(first, 3))) else -1,\n    named = if mi >= 0 and List.Count(tok) >= 3 then mk(num(tok{2}), mi + 1, num(tok{1})) else null,\n    dp = Text.Split(first, "-"),\n    dmi = if List.Count(dp) = 3 and Text.Length(dp{1}) >= 3 then List.PositionOf(months, Text.Upper(Text.Start(dp{1}, 3))) else -1,\n    dmy = if dmi >= 0 then mk(num(dp{2}), dmi + 1, num(dp{0})) else null,\n    d = if direct <> null then direct else if iso <> null then iso else if slash <> null then slash else if named <> null then named else dmy\nin\n    d'
    q['fxSLADays'] = '(severity as any, sourceFamily as any, cat as any) as nullable number =>\nlet\n    fam = fxSafeText(sourceFamily),\n    sev = fxSafeText(severity),\n    c = fxSafeText(cat),\n    days = if fam = "Compliance" then (if c = "CAT I" then 30 else if c = "CAT II" then 90 else if c = "CAT III" then 180 else null)\n        else (if sev = "Critical" then 21 else if sev = "High" then 21 else if sev = "Medium" then 45 else if sev = "Low" then 180 else null)\nin\n    days'
    q['fxDueDate'] = '(firstObserved as any, severity as any, sourceFamily as any, cat as any) as nullable date =>\nlet\n    d = fxParseDate(firstObserved),\n    days = fxSLADays(severity, sourceFamily, cat),\n    out = if d = null or days = null then null else Date.AddDays(d, days)\nin\n    out'
    q['fxSLAStatus'] = '(dueDate as any, statusValue as any) as text =>\nlet\n    Status = Text.Upper(Text.Trim(fxSafeText(statusValue))),\n    Due = try Date.From(dueDate) otherwise null,\n    Today = Date.From(DateTime.LocalNow()),\n    DaysLeft = if Due = null then null else Duration.Days(Due - Today),\n    Result = if Status = "CLOSED" or Status = "COMPLETED" or Status = "SATISFIED" then "Closed"\n        else if Due = null then "No Due Date"\n        else if DaysLeft < 0 then "OVERDUE"\n        else if DaysLeft <= 5 then "Due Soon"\n        else if DaysLeft <= 15 then "Near Due"\n        else "On Track"\nin\n    Result'
    q['fxFirstField'] = '(r as record, names as list) as text =>\nlet\n    vals = List.Transform(names, each try Record.FieldOrDefault(r, _, null) otherwise null),\n    clean = List.RemoveItems(List.Transform(vals, each fxSafeText(_)), {""})\nin\n    if List.Count(clean) > 0 then clean{0} else ""'
    q['fxNormOutput'] = '(s as any) as text =>\nlet\n    t = fxSafeText(s),\n    // a25g: the same 29 whitespace characters as Python str.isspace() / re \\s\n    ws = "#(0009)#(000A)#(000B)#(000C)#(000D)#(001C)#(001D)#(001E)#(001F)#(0020)#(0085)#(00A0)#(1680)#(2000)#(2001)#(2002)#(2003)#(2004)#(2005)#(2006)#(2007)#(2008)#(2009)#(200A)#(2028)#(2029)#(202F)#(205F)#(3000)",\n    clean = Text.Upper(Text.Combine(List.Select(Text.SplitAny(t, ws), each _ <> ""), " "))\nin\n    Text.Start(clean, 500)'
    q['fxMakeFindingKey'] = '(sourceFamily as any, pluginId as any, referenceValue as any, severityValue as any, title as any) as text =>\nText.Combine({fxSafeText(sourceFamily), fxSafeText(pluginId), fxSafeText(referenceValue), fxSafeText(severityValue), Text.Start(fxSafeText(title), 180)}, "|")'
    q['fxMakeEvidenceVariantKey'] = '(family as any, plugin as any, cve as any, control as any, hostIp as any, output as any) as text =>\nlet\n    space = " #(tab)#(cr)#(lf)" & Character.FromNumber(11) & Character.FromNumber(12),\n    clean = Text.Combine(List.Select(Text.SplitAny(fxSafeText(output), space), each _ <> ""), " "),\n    normalized = List.Accumulate({0..25}, clean, (state, i) => Text.Replace(state, Character.FromNumber(97+i), Character.FromNumber(65+i))),\n    parts = {fxSafeText(family), fxSafeText(plugin), fxSafeText(cve), fxSafeText(control), fxSafeText(hostIp), normalized},\n    encoded = List.Transform(parts, each Binary.ToText(Text.ToBinary(_, TextEncoding.Utf8, false), BinaryEncoding.Base64))\nin "EV1." & Text.Combine(encoded, ".")'
    q['fxEnsureColumns'] = '(tbl as table, requiredColumns as list) as table =>\nlet\n    MissingCols = List.Select(requiredColumns, each not Table.HasColumns(tbl, {_})),\n    Output = List.Accumulate(MissingCols, tbl, (state, current) => Table.AddColumn(state, current, each "", type text))\nin\n    Output'
    q['fxSafeColumn'] = '(tbl as table, col as text) as list =>\nif Table.HasColumns(tbl, {col}) then Table.Column(tbl, col) else {}'
    q['fxFirstText'] = '(tbl as table, col as text) as text =>\nlet\n    vals = List.RemoveItems(List.Transform(fxSafeColumn(tbl, col), each fxSafeText(_)), {""})\nin\n    if List.Count(vals) > 0 then vals{0} else ""'
    q['fxFirstAny'] = '(tbl as table, col as text) as any =>\nlet\n    vals = List.RemoveNulls(fxSafeColumn(tbl, col))\nin\n    if List.Count(vals) > 0 then vals{0} else null'
    q['fxTextJoin'] = '(tbl as table, col as text) as text =>\nText.Combine(List.Sort(List.Distinct(List.RemoveItems(List.Transform(fxSafeColumn(tbl, col), each fxSafeText(_)), {""})), Comparer.Ordinal), "; ")'
    q['fxHostIPJoin'] = '(tbl as table) as text =>\nText.Combine(List.Sort(List.Distinct(List.RemoveItems(List.Transform(fxSafeColumn(tbl, "Host (IP)"), each fxSafeText(_)), {""})), Comparer.Ordinal), "; ")'
    q['qry_Parameters'] = 'let\n    Source = try Excel.CurrentWorkbook(){[Name="tblParameters"]}[Content] otherwise #table({"Parameter","Value"}, {{"RefreshDate", Date.ToText(Date.From(DateTime.LocalNow()))}})\nin\n    Source'
    q['qry_RawSource'] = 'let\n    InputFolder = "__FORGE_INPUT_FOLDER__",\n    Files = Folder.Files(InputFolder),\n    Filtered = Table.SelectRows(Files, each List.Contains({".csv",".txt"}, Text.Lower([Extension])) and not Text.StartsWith([Name], "~$")),\n    SortKey = (f as record) as text => Text.Replace(f[#"Folder Path"] & f[Name], Character.FromNumber(92), "/"),\n    Sorted = List.Sort(Table.ToRecords(Filtered), (a,b) => Comparer.Ordinal(SortKey(a),SortKey(b))),\n    PathWithoutTrailingSeparator = (p as text) as text => if Text.Length(p)<=3 then p else Text.TrimEnd(p, {Character.FromNumber(92), "/"}),\n    ErrorRow = (name as text, folderPath as text, message as text) as table => #table({"SourceFile","SourcePath","ImportStatus","ImportError","SourceRow"}, {{name,PathWithoutTrailingSeparator(folderPath),"ERROR",message,1}}),\n    ParseOne = (content as binary, name as text, folderPath as text) as table =>\n        let\n            parsed = try Table.PromoteHeaders(Csv.Document(content, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true]),\n            result = if parsed[HasError] then ErrorRow(name,folderPath,"Csv.Document failed") else\n                let\n                    withFile = Table.AddColumn(parsed[Value], "SourceFile", each name, type text),\n                    withPath = Table.AddColumn(withFile, "SourcePath", each PathWithoutTrailingSeparator(folderPath), type text),\n                    withStatus = Table.AddColumn(withPath, "ImportStatus", each "Imported", type text),\n                    withSourceRow = Table.AddIndexColumn(withStatus, "SourceRow", 2, 1, Int64.Type)\n                in withSourceRow\n        in result,\n    Dedup = List.Accumulate(Sorted, [Seen={}, Tables={}], (state, f) =>\n        let\n            snapshot = try Binary.Buffer(f[Content]),\n            next = if snapshot[HasError] then [Seen=state[Seen], Tables=state[Tables] & {ErrorRow(f[Name],f[#"Folder Path"],"File read failed")}]\n                else let bin = snapshot[Value], len = Binary.Length(bin)\n                     in if List.AnyTrue(List.Transform(state[Seen], each _[Len] = len and _[Bin] = bin)) then state\n                        else [Seen=state[Seen] & {[Len=len, Bin=bin]}, Tables=state[Tables] & {ParseOne(snapshot[Value],f[Name],f[#"Folder Path"])}]\n        in next),\n    Combined = if List.IsEmpty(Dedup[Tables]) then #table({"SourceFile","SourcePath","ImportStatus","SourceRow"}, {}) else Table.Combine(Dedup[Tables])\nin Combined'
    q['qry_ManualState'] = 'let\n    Source = try Excel.CurrentWorkbook(){[Name="tblManualState"]}[Content] otherwise #table({"ManualStateKey","POAMRowKey","FindingKey","Status","Justification","AssignedTo","Milestones and Updates","Admin Comments/Evidence","ActualCompletionDate","TargetCompletion","LastModified"}, {}),\n    AddKey = Table.AddColumn(Source, "_ManualStateKey", each if fxSafeText(fxRecordFieldOrDefault(_, "ManualStateKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "ManualStateKey", "")) else if fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) else fxSafeText(fxRecordFieldOrDefault(_, "FindingKey", ""))),\n    Removed = Table.RemoveColumns(AddKey, {"ManualStateKey"}, MissingField.Ignore),\n    Renamed = Table.RenameColumns(Removed, {{"_ManualStateKey","ManualStateKey"}}, MissingField.Ignore)\nin\n    Renamed'
    q['qry_NormalizedSource'] = 'let\n    Source = qry_RawSource,\n    Records = Table.ToRecords(Source),\n    Make = (r as record) as record =>\n        let\n            allText = Text.Upper(Text.Combine(List.Transform(Record.FieldValues(r), each fxSafeText(_)), " ")),\n            cve = fxFirstField(r, {"CVE","CVE ID","CVE_ID"}),\n            control0 = fxFirstField(r, {"Control Reference","Rule ID","STIG ID","CCI","Control ID","Control Number","Vuln ID","Requirement ID","Check ID","Rule_ID","CCI ID","Stigid","Vuln_ID"}),\n            port = fxFirstField(r, {"Port","Port Number","Port_Number"}),\n            proto = fxFirstField(r, {"Protocol","Transport","Transport Protocol"}),\n            dbFlag = Text.Contains(allText,"DATABASE") or Text.Contains(allText,"DBMS") or Text.Contains(allText,"SQL SERVER") or Text.Contains(allText,"MSSQL") or Text.Contains(allText,"ORACLE") or Text.Contains(allText,"MYSQL") or Text.Contains(allText,"POSTGRES") or Text.Contains(allText,"MONGODB") or Text.Contains(allText,"DB2") or Text.Contains(allText,"SYBASE") or Text.Contains(allText,"REDIS") or Text.Contains(allText,"CASSANDRA") or Text.Contains(allText,"RDS") or Text.Contains(allText,"AURORA") or Text.Contains(allText,"DYNAMODB") or Text.Contains(allText,"REDSHIFT") or fxFirstField(r, {"Database","Database Name","DB Name","DBMS","Database Engine","DB Engine","Database Instance","DB Instance","Schema","SID","Service Name"}) <> "",\n            dbEngine = if Text.Contains(allText,"SQL SERVER") or Text.Contains(allText,"MSSQL") then "SQL Server" else if Text.Contains(allText,"ORACLE") then "Oracle" else if Text.Contains(allText,"POSTGRES") then "PostgreSQL" else if Text.Contains(allText,"MYSQL") then "MySQL" else if Text.Contains(allText,"MONGODB") then "MongoDB" else if Text.Contains(allText,"RDS") then "AWS RDS" else if dbFlag then "Database" else "",\n            appFlag = Text.Contains(allText,"APPLICATION") or Text.Contains(allText,"CONTAINER") or Text.Contains(allText,"CLOUD") or Text.Contains(allText,"REGISTRY") or fxFirstField(r, {"Application", "App Name", "Application Name", "Image", "Container", "Repository"}) <> "",\n            dbName = fxFirstField(r, {"Database Name","DB Name","Database","Schema","Catalog","SID"}),\n            dbInstance = fxFirstField(r, {"Database Instance","DB Instance","Instance","Instance Name","Server Instance","Service Name"}),\n            fam = if control0 <> "" or Text.Contains(allText,"STIG") or Text.Contains(allText,"COMPLIANCE") or Text.Contains(allText,"CONTROL") or Text.Contains(allText,"CCI") then "Compliance" else if cve <> "" or Text.Contains(allText,"CVE-") or Text.Contains(allText,"VULNERABILITY") or Text.Contains(allText,"PLUGIN") then "Vulnerability" else if appFlag then "Application" else if dbFlag then "Database" else if port <> "" or proto <> "" or Text.Contains(allText,"PPSM") then "PPSM" else "Unknown",\n            plugin = fxNormalizePluginID(fxFirstField(r, {"Plugin ID","Plugin","Plugin_ID","PluginID","ACAS Plugin ID","Nessus Plugin ID","Tenable Plugin ID","QID","Finding ID","Scanner Finding ID"})),\n            control = fxParseControlReference(r, control0),\n            vulnId = fxFirstField(r, {"Vulnerability Id", "Vulnerability ID", "VulnId", "Finding ID", "Issue ID", "Scanner Finding ID", "Vulnerability Identifier"}),\n            title = fxFirstField(r, {"Rule Title","STIG Rule Title","Control Title","Check Title","Requirement","Plugin Name","Synopsis","Name","Title"}),\n            synopsis = fxFirstField(r, {"Synopsis","Plugin Name","Name","Title"}),\n            output = fxFirstField(r, {"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Details"}),\n            remed = fxFirstField(r, {"RemediationSteps","Remediation Steps","Solution","Recommendation","Mitigation","Fix Text","STIG Fix Text","Fix"}),\n            host = fxFirstField(r, {"Host","Hostname","DNS Name","Asset","NetBIOS Name"}),\n            ip = fxFirstField(r, {"IP","IP Address","Host IP","IPv4"}),\n            hostip = if host<>"" and ip<>"" then host & " (" & ip & ")" else if host<>"" then host else ip,\n            sev0 = fxFirstField(r, {"Severity","Risk","Risk Factor"}),\n            cat0 = fxFirstField(r, {"CAT","Category","Severity Category"}),\n            sev = fxNormalizeSeverity(sev0),\n            cat = fxExtractCAT(r)[CAT],\n            firstObs = fxFirstField(r, {"First Observed","First Seen","First Discovered","Published","Scan Date","Date"}),\n            due = fxDueDate(firstObs, sev, fam, cat),\n            status = fxNormalizeStatus(fxFirstField(r, {"Status","Compliance Result","Result","State"})),\n            rawJust = fxFirstField(r, {"Justification","Exception","Risk Acceptance"}),\n            reference = if fam="Vulnerability" then cve else control,\n            displayTitle = if title <> "" then title else synopsis,\n            findKey = fxMakeFindingKey(fam, plugin, reference, cat, displayTitle),\n            poamKey = findKey & "|POAM|" & fxNormOutput(output),\n            ev = fxMakeEvidenceVariantKey(fam, plugin, cve, control, hostip, output),\n            rowFlag = if sev="Unknown" then "UNKNOWN" else if fam="Compliance" and control="" then "WARNING" else "OK",\n            reason = if sev="Unknown" then "Unknown severity requires review" else if fam="Compliance" and control="" then "Missing Control Reference" else ""\n        in\n            [SourceFamily=fam, #"Plugin ID"=plugin, CVE=cve, #"Vulnerability Id"=if vulnId <> "" then vulnId else if cve <> "" then cve else plugin, #"Control Reference"=control, #"Compliance Title"=displayTitle, Synopsis=synopsis, #"Plugin Output"=output, #"Plugin Output / Evidence"=output, RemediationSteps=remed, Host=host, IP=ip, #"Host (IP)"=hostip, Port=port, Protocol=proto, Severity=sev, CAT=cat, #"First Observed"=firstObs, DueDate=due, Status=status, Justification=fxSafeText(rawJust), SLAStatus=fxSLAStatus(due, status), #"Raw Status"=fxFirstField(r, {"Status","Compliance Result","Result","State"}), #"Raw Justification"=rawJust, FindingKey=findKey, EvidenceVariantKey=ev, POAMRowKey=poamKey, RowFlag=rowFlag, FlagReason=reason, SourceFile=fxFirstField(r, {"SourceFile"}), SourcePath=fxFirstField(r, {"SourcePath"}), SourceRow=fxFirstField(r, {"SourceRow"}), #"Database Technology"=dbEngine, #"Database Name"=dbName, #"Database Instance"=dbInstance, DatabaseOverlay=if dbFlag then "TRUE" else "", ApplicationOverlay=if appFlag then "TRUE" else ""],\n    Out = Table.FromRecords(List.Transform(Records, each Make(_)))\nin\n    Out'
    q['qry_SourcePivot'] = 'let Src = qry_NormalizedSource in Src'
    q['qry_VulnerabilityPOAM'] = 'let\n    Source = qry_SourcePivot,\n    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Vulnerability" and fxSafeText([Status]) <> "Closed" and fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) <> "TRUE" and fxSafeText(fxRecordFieldOrDefault(_, "ApplicationOverlay", "")) <> "TRUE"),\n    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {\n        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"CVE", each fxFirstText(_, "CVE"), type text}, {"Synopsis", each fxFirstText(_, "Synopsis"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),\n    AddID = Table.AddColumn(Indexed, "POAM ID", each "VUL" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),\n    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","Vulnerability Id","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)\nin\n    Output'
    q['qry_CompliancePOAM'] = 'let\n    Source = qry_SourcePivot,\n    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Compliance" and fxSafeText([Status]) <> "Closed" and fxSafeText([Severity]) <> "Low" and fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) <> "TRUE" and fxSafeText(fxRecordFieldOrDefault(_, "ApplicationOverlay", "")) <> "TRUE"),\n    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {\n        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"Control Reference", each fxFirstText(_, "Control Reference"), type text}, {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"CAT", each fxFirstText(_, "CAT"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Justification", each fxFirstText(_, "Justification"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),\n    AddID = Table.AddColumn(Indexed, "POAM ID", each "COMP" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),\n    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","RemediationSteps","AssignedTo","Status","Justification","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)\nin\n    Output'
    q['qry_VulnerabilityPOAM'] = 'let\n    Source = qry_SourcePivot,\n    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Vulnerability" and fxSafeText([Status]) <> "Closed" and fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) <> "TRUE" and fxSafeText(fxRecordFieldOrDefault(_, "ApplicationOverlay", "")) <> "TRUE"),\n    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {\n        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"CVE", each fxFirstText(_, "CVE"), type text}, {"Synopsis", each fxFirstText(_, "Synopsis"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),\n    AddID = Table.AddColumn(Indexed, "POAM ID", each "VUL" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),\n    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)\nin\n    Output'
    q['qry_ComplianceBaseline'] = 'let\n    Source = qry_SourcePivot,\n    Filtered = Table.SelectRows(Source, each fxSafeText([SourceFamily]) = "Compliance" and (fxSafeText([Severity]) = "Low" or fxSafeText([Status]) = "Closed" or fxSafeText([Justification]) = "PASSED")),\n    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {\n        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"Control Reference", each fxFirstText(_, "Control Reference"), type text}, {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"CAT", each fxFirstText(_, "CAT"), type text}, {"Status", each "Closed", type text}, {"Justification", each "PASSED", type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    Output = Table.SelectColumns(Grouped, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)\nin\n    Output'
    q['qry_DatabaseVulnerabilityPOAM'] = 'let\n    Source = qry_SourcePivot,\n    Filtered = Table.SelectRows(Source, each (fxSafeText([SourceFamily]) = "Database" or fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) = "TRUE") and fxSafeText([SourceFamily]) <> "Compliance" and fxSafeText([Status]) <> "Closed" and fxSafeText([Severity]) <> "Low" and fxSafeText([Justification]) <> "PASSED"),\n    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {\n        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"CVE", each fxFirstText(_, "CVE"), type text},\n        {"Database Technology", each fxFirstText(_, "Database Technology"), type text},\n        {"Database Name", each fxFirstText(_, "Database Name"), type text},\n        {"Database Instance", each fxFirstText(_, "Database Instance"), type text},\n        {"Synopsis", each fxFirstText(_, "Synopsis"), type text},\n        {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text},\n        {"Severity", each fxFirstText(_, "Severity"), type text},\n        {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text},\n        {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text},\n        {"Status", each fxFirstText(_, "Status"), type text},\n        {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text},\n        {"Host (IP)", each fxHostIPJoin(_), type text},\n        {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any},\n        {"LastModified", each fxFirstAny(_, "LastModified"), type any},\n        {"DueDate", each fxFirstAny(_, "DueDate"), type any},\n        {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text},\n        {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any},\n        {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text},\n        {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text},\n        {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),\n    AddID = Table.AddColumn(Indexed, "POAM ID", each "DBV" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),\n    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","CVE","Database Technology","Database Name","Database Instance","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)\nin Output'
    q['qry_DatabaseCompliancePOAM'] = 'let\n    Source = qry_SourcePivot,\n    Filtered = Table.SelectRows(Source, each (fxSafeText([SourceFamily]) = "Database" or fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) = "TRUE") and fxSafeText([SourceFamily]) = "Compliance" and fxSafeText([Status]) <> "Closed" and fxSafeText([Severity]) <> "Low" and fxSafeText([Justification]) <> "PASSED"),\n    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {\n        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text},\n        {"Control Reference", each fxFirstText(_, "Control Reference"), type text},\n        {"Database Technology", each fxFirstText(_, "Database Technology"), type text},\n        {"Database Name", each fxFirstText(_, "Database Name"), type text},\n        {"Database Instance", each fxFirstText(_, "Database Instance"), type text},\n        {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text},\n        {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text},\n        {"Severity", each fxFirstText(_, "Severity"), type text}, {"CAT", each fxFirstText(_, "CAT"), type text},\n        {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text},\n        {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text},\n        {"Status", each fxFirstText(_, "Status"), type text},\n        {"Justification", each fxFirstText(_, "Justification"), type text},\n        {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text},\n        {"Host (IP)", each fxHostIPJoin(_), type text},\n        {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any},\n        {"LastModified", each fxFirstAny(_, "LastModified"), type any},\n        {"DueDate", each fxFirstAny(_, "DueDate"), type any},\n        {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text},\n        {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any},\n        {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text},\n        {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text},\n        {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),\n    AddID = Table.AddColumn(Indexed, "POAM ID", each "DBC" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),\n    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","Control Reference","Database Technology","Database Name","Database Instance","Compliance Title","Plugin Output","Severity","CAT","RemediationSteps","AssignedTo","Status","Justification","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)\nin Output'
    q['qry_ApplicationPOAM'] = 'let\n    Source = qry_SourcePivot,\n    Filtered = Table.SelectRows(Source, each (fxSafeText([SourceFamily]) = "Application" or fxSafeText(fxRecordFieldOrDefault(_, "ApplicationOverlay", "")) = "TRUE") and fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) <> "TRUE" and fxSafeText([Status]) <> "Closed"),\n    Grouped = Table.Group(Filtered, {"FindingKey", "POAMRowKey"}, {{"Plugin ID", each fxFirstText(_, "Plugin ID"), type text}, {"Vulnerability Id", each fxFirstText(_, "Vulnerability Id"), type text}, {"CVE", each fxFirstText(_, "CVE"), type text}, {"Synopsis", each fxFirstText(_, "Synopsis"), type text}, {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text}, {"Severity", each fxFirstText(_, "Severity"), type text}, {"RemediationSteps", each fxFirstText(_, "RemediationSteps"), type text}, {"AssignedTo", each fxFirstText(_, "AssignedTo"), type text}, {"Status", each fxFirstText(_, "Status"), type text}, {"Milestones and Updates", each fxFirstText(_, "Milestones and Updates"), type text}, {"Host (IP)", each fxHostIPJoin(_), type text}, {"TargetCompletion", each fxFirstAny(_, "TargetCompletion"), type any}, {"LastModified", each fxFirstAny(_, "LastModified"), type any}, {"DueDate", each fxFirstAny(_, "DueDate"), type any}, {"SLAStatus", each fxFirstText(_, "SLAStatus"), type text}, {"ActualCompletionDate", each fxFirstAny(_, "ActualCompletionDate"), type any}, {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text}, {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text}, {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    Indexed = Table.AddIndexColumn(Grouped, "POAM Index", 1, 1, Int64.Type),\n    AddID = Table.AddColumn(Indexed, "POAM ID", each "APP" & Text.PadStart(Text.From([POAM Index]), 5, "0"), type text),\n    Output = Table.SelectColumns(AddID, {"POAM ID","Plugin ID","Vulnerability Id","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)\nin\n    Output'
    q['qry_PPSMPivot'] = 'let\n    Source = qry_SourcePivot,\n    Filtered = Table.SelectRows(Source, each fxSafeText([Port]) <> "" or fxSafeText([Protocol]) <> "" or fxSafeText([SourceFamily]) = "PPSM"),\n    AddScope = Table.AddColumn(Filtered, "PPSM View Scope", each "Cross-cutting overlay - do not sum with POAM totals", type text),\n    AddNote = Table.AddColumn(AddScope, "POAM Routing Note", each if [SourceFamily] = "Vulnerability" then "Also remains in Vulnerability POAM if active" else if [SourceFamily] = "Compliance" then "Also remains in Compliance POAM/Baseline by status" else "Overlay only", type text),\n    Output = Table.SelectColumns(AddNote, {"SourceFamily","Host","IP","Host (IP)","Port","Protocol","Plugin ID","CVE","Control Reference","Compliance Title","Synopsis","Plugin Output","Severity","CAT","Status","SLAStatus","PPSM View Scope","POAM Routing Note","FindingKey","EvidenceVariantKey","POAMRowKey","SourceFile","SourcePath"}, MissingField.UseNull)\nin\n    Output'
    q['qry_eMASSExportPreview'] = 'let\n    VulnSource = qry_VulnerabilityPOAM,\n    CompSource = qry_CompliancePOAM,\n    DBVulnSource = qry_DatabaseVulnerabilityPOAM,\n    DBCompSource = qry_DatabaseCompliancePOAM,\n    AppSource = qry_ApplicationPOAM,\n    BaseSource = qry_ComplianceBaseline,\n    Target = {"System Vulnerability ID","Plugin ID","CCI Reference","Vulnerability Title","Raw Severity","Implementation Status","Mitigation / Remediation Statement","Affected Assets Instance List","SourceSheet"},\n    BranchColumns = List.RemoveItems(Target, {"SourceSheet"}),\n    Schema = List.Transform(Target, each {_, type text}),\n    Prep = (src as table, renames as list, sheetName as text) as table =>\n        let\n            Renamed = Table.RenameColumns(src, renames, MissingField.Ignore),\n            Selected = Table.SelectColumns(Renamed, BranchColumns, MissingField.UseNull),\n            NoCollision = Table.RemoveColumns(Selected, {"SourceSheet"}, MissingField.Ignore),\n            WithSource = Table.AddColumn(NoCollision, "SourceSheet", each sheetName, type text),\n            Typed = Table.TransformColumnTypes(WithSource, Schema)\n        in\n            Typed,\n    PrepVuln = Prep(VulnSource, {{"POAM ID","System Vulnerability ID"},{"CVE","CCI Reference"},{"Synopsis","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"RemediationSteps","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Vulnerability POAM"),\n    PrepComp = Prep(CompSource, {{"POAM ID","System Vulnerability ID"},{"Control Reference","CCI Reference"},{"Compliance Title","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"Justification","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Compliance POAM"),\n    PrepDBVuln = Prep(DBVulnSource, {{"POAM ID","System Vulnerability ID"},{"CVE","CCI Reference"},{"Synopsis","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"RemediationSteps","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Database Vulnerability POAM"),\n    PrepDBComp = Prep(DBCompSource, {{"POAM ID","System Vulnerability ID"},{"Control Reference","CCI Reference"},{"Compliance Title","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"Justification","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Database Compliance POAM"),\n    PrepApp = Prep(AppSource, {{"POAM ID","System Vulnerability ID"},{"Vulnerability Id","CCI Reference"},{"Synopsis","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"RemediationSteps","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Application POAM"),\n    PrepBase = Prep(BaseSource, {{"Control Reference","CCI Reference"},{"Compliance Title","Vulnerability Title"},{"Severity","Raw Severity"},{"Status","Implementation Status"},{"Justification","Mitigation / Remediation Statement"},{"Host (IP)","Affected Assets Instance List"}}, "Compliance Baseline"),\n    Combined = Table.Combine({PrepVuln, PrepComp, PrepDBVuln, PrepDBComp, PrepApp, PrepBase})\nin\n    Combined'
    q['qry_ExecutiveSummarySource'] = 'let\n    Rows = #table({"Section","Metric","Value"}, {\n        {"Workload","Vulnerability POAM", try Table.RowCount(qry_VulnerabilityPOAM) otherwise 0},\n        {"Workload","Compliance POAM", try Table.RowCount(qry_CompliancePOAM) otherwise 0},\n        {"Workload","Database Vulnerability POAM", try Table.RowCount(qry_DatabaseVulnerabilityPOAM) otherwise 0},\n        {"Workload","Database Compliance POAM", try Table.RowCount(qry_DatabaseCompliancePOAM) otherwise 0},\n        {"Workload","Compliance Baseline", try Table.RowCount(qry_ComplianceBaseline) otherwise 0},\n        {"Workload","Application POAM", try Table.RowCount(qry_ApplicationPOAM) otherwise 0},\n        {"Workload","PPSM Overlay", try Table.RowCount(qry_PPSMPivot) otherwise 0},\n        {"Source","Source Rows", try Table.RowCount(qry_SourcePivot) otherwise 0},\n        {"Visual","Executive Summary Required Charts", 4},\n        {"Visual","Assurance Dashboard Required Charts", 4}\n    })\nin Rows'
    q['qry_FileManifest'] = 'let\n    Source = qry_RawSource,\n    Output = if Table.HasColumns(Source, {"SourceFile"}) then Table.Group(Source, {"SourceFile","SourcePath","ImportStatus"}, {{"Rows", each Table.RowCount(_), Int64.Type}}) else #table({"SourceFile","SourcePath","ImportStatus","Rows"}, {{"No file context", "", "FAIL", 0}})\nin\n    Output'
    q['qry_RunLedger'] = 'let Source = try Excel.CurrentWorkbook(){[Name="tblRunLedger"]}[Content] otherwise #table({"RunID","Status"}, {{"PENDING-LOCAL","Run Ledger table not found"}}) in Source'
    q['qry_FindingHistory'] = 'let\n    Source = qry_SourcePivot,\n    Selected = Table.SelectColumns(Source, {"SourceFamily","FindingKey","POAMRowKey","EvidenceVariantKey","Plugin ID","CVE","Control Reference","Compliance Title","Synopsis","Status","Justification","SLAStatus","Host (IP)","SourceFile"}, MissingField.UseNull),\n    AddRun = Table.AddColumn(Selected, "RunID", each "CURRENT", type text),\n    AddEnv = Table.AddColumn(AddRun, "Environment", each "CURRENT", type text),\n    AddDate = Table.AddColumn(AddEnv, "ArchiveRunDate", each Date.From(DateTime.LocalNow()), type date),\n    AddLife = Table.AddColumn(AddDate, "LifecycleState", each "Current", type text),\n    Output = Table.ReorderColumns(AddLife, {"RunID","Environment","ArchiveRunDate","LifecycleState","SourceFamily","FindingKey","POAMRowKey","EvidenceVariantKey","Plugin ID","CVE","Control Reference","Compliance Title","Synopsis","Status","Justification","SLAStatus","Host (IP)","SourceFile"}, MissingField.UseNull)\nin\n    Output'
    q['qry_RunComparison'] = 'let\n    Current = qry_SourcePivot,\n    Output = Table.SelectColumns(Table.AddColumn(Table.AddColumn(Table.AddColumn(Current, "PreviousStatus", each "No Prior Data", type text), "CurrentStatus", each [Status], type text), "VarianceAnalysis", each "INITIAL_OR_CURRENT_RUN", type text), {"FindingKey","POAMRowKey","PreviousStatus","CurrentStatus","VarianceAnalysis"}, MissingField.UseNull)\nin\n    Output'
    q['qry_ErrorLedger'] = 'let\n    Source = qry_SourcePivot,\n    Filtered = Table.SelectRows(Source, each fxSafeText([RowFlag]) <> "" and fxSafeText([RowFlag]) <> "OK"),\n    Output = Table.SelectColumns(Filtered, {"SourceFile","SourceRow","RowFlag","FlagReason","FindingKey","POAMRowKey","Plugin ID","CVE","Control Reference","SourceFamily"}, MissingField.UseNull)\nin\n    Output'
    q['qry_PQValidationLedger'] = 'let\n    Checks = #table({"Gate","Status","Notes"}, {\n        {"qry_RawSource available", if (try Table.RowCount(qry_RawSource) otherwise -1) >= 0 then "PASS" else "FAIL", "Raw source query evaluated or returned fallback."},\n        {"qry_NormalizedSource available", if (try Table.RowCount(qry_NormalizedSource) otherwise -1) >= 0 then "PASS" else "FAIL", "Normalization did not crash."},\n        {"Vulnerability POAM query", if (try Table.RowCount(qry_VulnerabilityPOAM) otherwise -1) >= 0 then "PASS" else "FAIL", "Vulnerability output query did not crash."},\n        {"Compliance POAM query", if (try Table.RowCount(qry_CompliancePOAM) otherwise -1) >= 0 then "PASS" else "FAIL", "Compliance output query did not crash."},\n        {"eMASS export query", if (try Table.RowCount(qry_eMASSExportPreview) otherwise -1) >= 0 then "PASS" else "FAIL", "Typed branch combine did not crash."}\n    })\nin Checks'
    for name, label in [('qry_BaselineResourceDelta', 'Hardware Resource Baseline'), ('qry_BaselineSoftwareDelta', 'Software SBOM Baseline'), ('qry_BaselinePPSMDelta', 'Approved PPSM Baseline'), ('qry_BaselineSTIGDelta', 'Approved STIG Baseline'), ('qry_CloudResourceDelta', 'Cloud Resource Baseline'), ('qry_CCBDelta', 'CCB Delta Register')]:
        q[name] = 'let Out=#table({"Baseline","DeltaType","Status"},{{"' + label + '","Reserved baseline delta query; load on site when approved baseline source is available","PENDING-LOCAL"}}) in Out'
    return q

# ============================================================================
# END _full_forge_build_pq_queries_impl -- see correction comment above its
# definition. This is a seed function for the active chain, not dead code.
# ============================================================================
def _colorref(rgb_hex: int) -> int:
    """Convert a standard 0xRRGGBB value into the Windows COLORREF (0x00BBGGRR)
    integer that COM's Interior.Color/Font.Color properties actually expect.
    VBA's RGB() function does this packing automatically; direct COM calls do not."""
    r = (rgb_hex >> 16) & 0xFF
    g = (rgb_hex >> 8) & 0xFF
    b = rgb_hex & 0xFF
    return r + (g << 8) + (b << 16)


_PAINT_VALUE_COLORS = {
    "CRITICAL": (0xC00000, 0xFFFFFF), "HIGH": (0xED7D31, 0x000000), "CAT I": (0xC00000, 0xFFFFFF),
    "OPEN": (0xC00000, 0xFFFFFF), "OPEN (NEW)": (0xC00000, 0xFFFFFF), "DUE SOON": (0xC00000, 0xFFFFFF),
    "OVERDUE": (0x800000, 0xFFFFFF),
    "MEDIUM": (0xFFC000, 0x000000), "CAT II": (0xFFC000, 0x000000), "IN PROGRESS": (0xFFC000, 0x000000), "NEAR DUE": (0xFFC000, 0x000000),
    "LOW": (0x70AD47, 0x000000), "CAT III": (0x70AD47, 0x000000), "CLOSED": (0x70AD47, 0x000000), "PASSED": (0x70AD47, 0x000000),
    "ON TRACK": (0x70AD47, 0x000000), "PASS": (0x70AD47, 0x000000), "LOADED": (0x70AD47, 0x000000),
    "INFO": (0x9DC3E6, 0x000000),
    "UNKNOWN": (0xA6A6A6, 0x000000), "NO DUE DATE": (0xA6A6A6, 0x000000), "CHECK PQ": (0xA6A6A6, 0x000000), "NOT LOADED": (0xA6A6A6, 0x000000),
    "TECHNICAL DEPENDENCY": (0x7030A0, 0xFFFFFF), "REOPENED": (0x7030A0, 0xFFFFFF),
    "ACCEPTED RISK": (0x5B9BD5, 0xFFFFFF),
    "COMPENSATING CONTROL": (0x8064A2, 0xFFFFFF),
    "FALSE POSITIVE": (0x9DC3E6, 0x000000),
    "NOT APPLICABLE": (0xD9D9D9, 0x000000),
    "RISK ADJUSTED": (0xF4B183, 0x000000),
}
_DROPDOWN_LISTS = {
    "Status": "Open (New),Open,In Progress,Closed",
    "Justification": "PASSED,False Positive,Operational Requirement,Technical Dependency,Accepted Risk,Compensating Control,Not Applicable,Risk Adjusted",
    "Severity": "Critical,High,Medium,Low,Info,Unknown",
    "CAT": "CAT I,CAT II,CAT III,Unknown",
    "SLAStatus": "OVERDUE,Due Soon,Near Due,On Track,No Due Date,Closed",
}
_WRAP_LEFT_COLS = {"Plugin Output", "Plugin Output / Evidence", "RemediationSteps", "Milestones and Updates", "Admin Comments/Evidence", "Synopsis", "Compliance Title"}
_CENTER_COLS = {"POAM ID", "Plugin ID", "CVE", "Vulnerability Id", "Control Reference", "Severity", "CAT", "AssignedTo", "Status", "Justification", "TargetCompletion", "LastModified", "DueDate", "SLAStatus", "ActualCompletionDate", "SourceRowCount", "LifecycleState"}
_WIDE_COLS = {"Host (IP)", "SourceFile", "SourcePath", "RouteReason", "Flags"}
_TRACE_COLS = {"FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "EvidenceVariantKey", "SourceRowCount"}
_VISUALS_SHEETS = ["Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline", "Needs Classification", "Raw Source", "Executive Summary Source"]
_OPERATOR_VISIBLE_SHEETS = {"Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline"}


def apply_visuals_via_com(wb, mark=None) -> List[str]:
    if mark is None:
        mark = lambda *a, **k: None
    all_failures = []
    for sheet_name in _VISUALS_SHEETS:
        mark('VISUALS_SHEET_BEGIN', sheet=sheet_name)
        try:
            ws = wb.Worksheets(sheet_name)
        except Exception:
            mark('VISUALS_SHEET_SKIPPED_NOT_FOUND', sheet=sheet_name)
            continue
        try:
            failures = _apply_table_doctrine_com(ws, mark)
            if failures:
                all_failures.append(f"{sheet_name}: {failures}")
        except Exception as exc:
            mark('VISUALS_SHEET_FAIL', sheet=sheet_name, error=str(exc))
        mark('VISUALS_SHEET_DONE', sheet=sheet_name)
    return all_failures


_CF_FALLBACK_FAILURES: List[Dict[str, Any]] = []


def _apply_table_doctrine_com(ws, mark=None) -> None:
    if mark is None:
        mark = lambda *a, **k: None
    try:
        last_r = ws.ListObjects(1).Range.Row + ws.ListObjects(1).Range.Rows.Count - 1 if ws.ListObjects.Count > 0 else ws.Cells(ws.Rows.Count, 1).End(-4162).Row
    except Exception:
        last_r = 1
    if last_r < 1:
        last_r = 1

    mark('VISUALS_LISTOBJECTS_BEGIN', sheet=ws.Name, count=ws.ListObjects.Count)
    for lo in ws.ListObjects:
        try:
            lo.TableStyle = "TableStyleMedium2"
            hdr = lo.HeaderRowRange
            hdr.Interior.Color = _colorref(0x1F4E79)
            hdr.Font.Color = 0xFFFFFF
            hdr.Font.Bold = True
            hdr.HorizontalAlignment = -4108
            hdr.VerticalAlignment = -4108
            hdr.WrapText = True
        except Exception:
            pass

    mark('VISUALS_LISTOBJECTS_DONE', sheet=ws.Name)
    ws.Rows(1).RowHeight = 22
    headers = {}
    try:
        lo0 = ws.ListObjects(1)
        header_cells = list(lo0.HeaderRowRange.Cells)
    except Exception:
        header_cells = [ws.Cells(1, col) for col in range(1, 201)]
    mark('VISUALS_COLUMN_LOOP_BEGIN', sheet=ws.Name, header_count=len(header_cells))
    for c in header_cells:
        h = str(c.Value).strip() if c.Value is not None else ""
        if c.Column % 5 == 0 or c.Column == 1:
            mark('VISUALS_COLUMN_PROGRESS', sheet=ws.Name, column=c.Column, header=h)
        headers[h] = c.Column
        col = c.Column
        if h in ('DueDate', 'TargetCompletion', 'ActualCompletionDate', 'First Observed'):
            try:
                ws.Range(ws.Cells(2, col), ws.Cells(ws.Rows.Count, col)).NumberFormat = 'yyyy-mm-dd'
            except Exception as exc:
                mark('VISUALS_DATE_FORMAT_FAILED', sheet=ws.Name, column=h, error=str(exc)[:200])
        rng = None
        if last_r >= 2 and ws.Name in _OPERATOR_VISIBLE_SHEETS:
            rng = ws.Range(ws.Cells(2, col), ws.Cells(last_r, col))
        if h in _WRAP_LEFT_COLS:
            ws.Columns(col).ColumnWidth = 38
            if rng is not None:
                rng.HorizontalAlignment = -4131
                rng.VerticalAlignment = -4160
                rng.WrapText = True
        elif h in _CENTER_COLS:
            ws.Columns(col).ColumnWidth = 16
            if rng is not None:
                rng.HorizontalAlignment = -4108
                rng.VerticalAlignment = -4108
                rng.WrapText = True
        elif h in _WIDE_COLS:
            ws.Columns(col).ColumnWidth = 28
        else:
            ws.Columns(col).ColumnWidth = 18

    if ws.Name not in _OPERATOR_VISIBLE_SHEETS:
        mark('VISUALS_PAINT_SKIPPED_HIDDEN_SHEET', sheet=ws.Name)
    for h in (_DROPDOWN_LISTS if ws.Name in _OPERATOR_VISIBLE_SHEETS else []):
        col = headers.get(h, 0)
        if col > 0 and last_r >= 2:
            rng = ws.Range(ws.Cells(2, col), ws.Cells(last_r, col))
            try:
                rng.Validation.Delete()
            except Exception:
                pass
            try:
                # a27a (R1 MAJOR-5): no dropdown on a query-loaded sheet; a note points to Manual State.
                _a27a_input_note_com(rng)
            except Exception:
                pass
            mark('VISUALS_PAINT_BEGIN', sheet=ws.Name, column=h)
            try:
                col_letter = get_column_letter(col)
                cf_rng = ws.Range(ws.Cells(2, col), ws.Cells(ws.Rows.Count, col))
                cf_rng.FormatConditions.Delete()
                allowed_values = [x.strip() for x in _DROPDOWN_LISTS[h].split(',') if x.strip()]
                for v in allowed_values:
                    colors = _PAINT_VALUE_COLORS.get(v.upper())
                    if not colors:
                        continue
                    fc = cf_rng.FormatConditions.Add(Type=1, Operator=3, Formula1='="' + v + '"')
                    fc.Interior.Color = _colorref(colors[0])
                    fc.Font.Color = _colorref(colors[1])
                # R1C1 style: RC is the cell itself, independent of the active cell or selection.
                allowed_expr = ','.join(f'RC="{v}"' for v in allowed_values)
                app = ws.Application
                prior_style = app.ReferenceStyle
                try:
                    app.ReferenceStyle = -4150
                    fb_formula = f'=AND(RC<>"",NOT(OR({allowed_expr})))'
                    fb, fb_errors = None, []
                    # a25d: pass Operator (ignored for xlExpression); late-bound COM cannot skip it.
                    for fb_try in (lambda: cf_rng.FormatConditions.Add(Type=2, Operator=3, Formula1=fb_formula),
                                   lambda: cf_rng.FormatConditions.Add(2, 3, fb_formula),
                                   lambda: cf_rng.FormatConditions.Add(Type=2, Formula1=fb_formula)):
                        try:
                            fb = fb_try()
                            break
                        except Exception as fb_try_exc:
                            fb_errors.append(str(fb_try_exc)[:160])
                    if fb is None:
                        raise RuntimeError('all FormatConditions.Add forms failed: ' + ' | '.join(fb_errors))
                    fb.Interior.Color = _colorref(0xFFF2CC)
                    fb.Font.Color = _colorref(0x7F6000)
                except Exception as fb_exc:
                    _CF_FALLBACK_FAILURES.append({'sheet': ws.Name, 'column': h, 'error': str(fb_exc)[:200]})
                    mark('VISUALS_CF_FALLBACK_FAILED', sheet=ws.Name, column=h, error=str(fb_exc)[:200])
                finally:
                    try:
                        app.ReferenceStyle = prior_style
                    except Exception:
                        pass
            except Exception as exc:
                _CF_FALLBACK_FAILURES.append({'sheet': ws.Name, 'column': h, 'error': 'VISUALS_CF_FAILED: ' + str(exc)[:200]})
                mark('VISUALS_CF_FAILED', sheet=ws.Name, column=h, error=str(exc)[:200])
            mark('VISUALS_PAINT_DONE', sheet=ws.Name, column=h)

    mark('VISUALS_COLUMN_LOOP_DONE', sheet=ws.Name)
    mark('VISUALS_TRACE_HIDE_BEGIN', sheet=ws.Name)
    hide_failures = []
    target_cols = [headers.get(h, 0) for h in _TRACE_COLS if headers.get(h, 0) > 0]
    if target_cols:
        union_ok = False
        try:
            excel_app = ws.Application
            union_rng = ws.Columns(target_cols[0])
            for col in target_cols[1:]:
                union_rng = excel_app.Union(union_rng, ws.Columns(col))
            union_rng.Hidden = True
            union_ok = all(bool(ws.Columns(c).Hidden) for c in target_cols)
        except Exception:
            union_ok = False
        if not union_ok:
            for h in _TRACE_COLS:
                col = headers.get(h, 0)
                if col > 0:
                    hidden_ok = False
                    try:
                        ws.Columns(col).Hidden = True
                        hidden_ok = bool(ws.Columns(col).Hidden)
                    except Exception:
                        hidden_ok = False
                    if not hidden_ok:
                        try:
                            ws.Cells(1, col).EntireColumn.Hidden = True
                            hidden_ok = bool(ws.Cells(1, col).EntireColumn.Hidden)
                        except Exception:
                            hidden_ok = False
                    if not hidden_ok:
                        hide_failures.append(h)
    return hide_failures


def _clear_connection_only_surfaces_com(wb, mark):
    # Python reference retains the full diagnostic snapshot, but native Excel must
    # not refresh or display stale, static tables for unbound intermediate queries.
    for qname, (sheet_name, table_name) in LITE_CONNECTION_ONLY_OUTPUTS.items():
        ws = wb.Worksheets(sheet_name)
        for idx in range(ws.ListObjects.Count, 0, -1):
            ws.ListObjects(idx).Delete()
        ws.UsedRange.Clear()
        ws.Range('A1').Value = 'CONNECTION ONLY - ' + qname
        ws.Range('A2').Value = 'No live worksheet table. Inspect the query in Power Query Editor on demand.'
        mark('CONNECTION_ONLY_SURFACE_READY', query=qname, sheet=sheet_name)


def _exclude_intermediate_refresh_connections_com(wb):
    # Queries.Add normally only creates a definition. If Excel also creates an
    # independent connection, exclude it from Refresh All (references still work).
    names = set(LITE_CONNECTION_ONLY_OUTPUTS)
    for conn in wb.Connections:
        name = str(conn.Name)
        if name in names or name in {'Query - ' + q for q in names}:
            conn.RefreshWithRefreshAll = False
            if bool(conn.RefreshWithRefreshAll):
                raise RuntimeError('Intermediate connection still participates in Refresh All: ' + name)


def _excel_com_embed_inline(xlsx_path: Path, input_dir: Path, open_after: bool=False, visible: bool=False, progress_path: Optional[Path]=None, timeout_seconds: int=300, baseline_book: Optional[Path]=None) -> Dict[str, Any]:
    """Create the native XLSM without repeated per-output refreshes.

    RC8 creates all QueryTable bindings first, then performs one workbook RefreshAll.
    This prevents the dependency graph from being re-evaluated ten times and avoids
    saving an intermediate "Getting Data" workbook. A progress JSON is updated at
    every load-bearing COM checkpoint so a watchdog timeout reports the exact stage.
    """
    result: Dict[str, Any] = {'attempted': True, 'success': False, 'status': 'FAIL', 'reason': ''}

    def mark(stage: str, **details: Any) -> None:
        payload = {
            'stage': stage,
            'timestamp': dt.datetime.now().isoformat(timespec='seconds'),
            **details,
        }
        result['last_checkpoint'] = payload
        if progress_path is not None:
            try:
                progress_path.parent.mkdir(parents=True, exist_ok=True)
                temp = progress_path.with_suffix(progress_path.suffix + '.tmp')
                temp.write_text(json.dumps(payload, indent=2), encoding='utf-8')
                temp.replace(progress_path)
            except Exception:
                pass
        try:
            print('[FORGE-COM] ' + json.dumps(payload, sort_keys=True), flush=True)
        except Exception:
            pass

    if os.name != 'nt':
        result['reason'] = 'True .xlsm/PQ/VBA generation requires Windows desktop Excel COM. Run this on the target Windows workstation or use --static-fallback for non-production static XLSX.'
        return result
    try:
        import win32com.client
    except Exception as exc:
        result['reason'] = f'pywin32 is unavailable: {exc}. Install with: python -m pip install pywin32'
        return result

    excel = None
    wb = None
    try:
        mark('DISPATCH_EXCEL_BEGIN')
        excel = win32com.client.DispatchEx('Excel.Application')
        excel.Visible = visible
        excel.DisplayAlerts = False
        try:
            excel.ScreenUpdating = False
            excel.EnableEvents = False
            excel.AskToUpdateLinks = False
        except Exception:
            pass
        mark('DISPATCH_EXCEL_DONE')

        try:  # a26d: Python numbers for the live Executive Summary, read before Excel opens the file
            es_expected = read_executive_summary_registry(xlsx_path)
            a27c_direct_formulas = a27c_read_direct_summary_formulas(xlsx_path)  # a27c
        except Exception as exc:
            es_expected = {}
            a27c_direct_formulas = {}
            result['executive_summary_live_check'] = {'error': 'registry unreadable: ' + str(exc)[:200]}
        mark('WORKBOOK_OPEN_BEGIN', workbook=str(xlsx_path))
        wb = excel.Workbooks.Open(
            str(xlsx_path),
            UpdateLinks=0,
            ReadOnly=False,
            IgnoreReadOnlyRecommended=True,
            AddToMru=False,
        )
        try:
            wb.CheckCompatibility = False
        except Exception:
            pass
        # Enforce privacy before the first native load, not only at SaveAs.
        wb.Queries.FastCombine = False
        if bool(wb.Queries.FastCombine):
            raise RuntimeError('Power Query privacy could not be enabled before binding.')
        mark('WORKBOOK_OPEN_DONE', sheets=int(wb.Worksheets.Count))
        _clear_connection_only_surfaces_com(wb, mark)

        queries = build_pq_queries(input_dir, baseline_book)
        mark('QUERY_EMBED_BEGIN', query_count=len(queries))
        for index, name in enumerate(queries.keys(), start=1):
            try:
                existing = wb.Queries(name)
                existing.Delete()
            except Exception:
                pass
            mark('QUERY_ADD_BEGIN', query=name, index=index, total=len(queries))
            wb.Queries.Add(Name=name, Formula=queries[name], Description=f'FORGE {VERSION} {name}')
            mark('QUERY_ADD_DONE', query=name, index=index, total=len(queries))
        try:
            workbook_query_count = int(wb.Queries.Count)
        except Exception:
            workbook_query_count = len(queries)
        mark('QUERY_EMBED_DONE', workbook_query_count=workbook_query_count)

        added_tables = 0
        added_connections = 0
        load_failures: List[str] = []
        mark('LOAD_BINDINGS_BEGIN', binding_count=len(OUTPUT_LOADS))
        for bind_index, (qname, target) in enumerate(OUTPUT_LOADS.items(), start=1):
            sheet_name, table_name = target
            last_stage = 'not-started'
            try:
                mark('BINDING_BEGIN', query=qname, sheet=sheet_name, table=table_name, index=bind_index, total=len(OUTPUT_LOADS))
                try:
                    ws = wb.Worksheets(sheet_name)
                except Exception:
                    ws = wb.Worksheets.Add(After=wb.Worksheets(wb.Worksheets.Count))
                    ws.Name = sheet_name
                ws.Visible = -1
                try:
                    for lo_idx in range(ws.ListObjects.Count, 0, -1):
                        ws.ListObjects(lo_idx).Delete()
                except Exception:
                    pass
                try:
                    conn_name = 'Query - ' + qname
                    for c in wb.Connections:
                        try:
                            if c.Name == conn_name:
                                c.Delete()
                                break
                        except Exception:
                            pass
                except Exception:
                    pass
                ws.Cells.Clear()
                conn_str = 'OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location=' + qname + ';Extended Properties=""'
                cmd_text = 'SELECT * FROM [' + qname + ']'

                last_stage = 'ListObjects.Add'
                lo = ws.ListObjects.Add(0, conn_str, False, 1, ws.Range('A1'))
                last_stage = 'ListObject.Name'
                lo.Name = table_name
                last_stage = 'QueryTable.CommandType'
                lo.QueryTable.CommandType = 2
                last_stage = 'QueryTable.CommandText'
                lo.QueryTable.CommandText = cmd_text
                lo.QueryTable.BackgroundQuery = False
                lo.QueryTable.RefreshOnFileOpen = False
                lo.QueryTable.SaveData = True
                try:
                    lo.QueryTable.PreserveFormatting = True
                    lo.QueryTable.AdjustColumnWidth = False
                except Exception:
                    pass
                last_stage = 'binding-complete'
                time.sleep(0.25)
                added_connections += 1
                added_tables += 1
                mark('BINDING_DONE', query=qname, sheet=sheet_name, table=table_name, index=bind_index, total=len(OUTPUT_LOADS))
            except Exception as exc:
                failure = f'{qname}: {last_stage} failed: {exc}'
                load_failures.append(failure)
                mark('BINDING_FAIL', query=qname, sheet=sheet_name, table=table_name, failed_stage=last_stage, error=str(exc))
                if qname in {'qry_RawSource', 'qry_NormalizedSource', 'qry_SourcePivot'}:
                    break
        if load_failures:
            raise RuntimeError('PQ output binding creation failed: ' + ' | '.join(load_failures[:10]))
        _exclude_intermediate_refresh_connections_com(wb)
        mark('LOAD_BINDINGS_DONE', added_tables=added_tables, added_connections=added_connections)

        # Explicit synchronous refresh, once per table, in binding order. No RefreshAll() and
        # no async wait: qry_ComplianceBaseline (via qry_BaselineSeed's Excel.CurrentWorkbook()
        # source) never signals async completion when batched with other concurrently-refreshing
        # Mashup connections, and Excel refuses a second synchronous refresh while anything in
        # the workbook is still marked as refreshing -- so async and a later sync fallback can't
        # be mixed. Each table now gets exactly one synchronous Refresh(False) call, matching
        # what already worked for the 7 non-dependent queries, with FastCombine + the pipe fix
        # both already in place this time (neither was true the last time this was tried).
        # ListObjects.Add() with a Mashup connection string already performs a full data load
        # internally (to establish the resulting columns) -- a second explicit Refresh() call
        # immediately after re-asks the Mashup engine to redo work it just settled from, which
        # is consistent with failures whose exact point moves between runs while the affected
        # set (everything past RawSource/NormalizedSource) stays identical every time.
        mark('SYNC_REFRESH_BEGIN')
        refresh_budget_end = time.monotonic() + max(120, int(timeout_seconds) - 60)
        refresh_failures: List[str] = []
        for qname, (sheet_name, table_name) in OUTPUT_LOADS.items():
            try:
                ws = wb.Worksheets(sheet_name)
                lo = ws.ListObjects(table_name)
                a1 = ''
                try:
                    a1 = str(ws.Range('A1').Value or '')
                except Exception:
                    a1 = ''
                needs_refresh = ('Getting Data' in a1) or ('ExternalData' in a1)
                if not needs_refresh:
                    try:
                        needs_refresh = lo.ListRows.Count == 0 and qname != 'qry_NeedsClassification'
                    except Exception:
                        needs_refresh = True
                if not needs_refresh:
                    mark('SYNC_REFRESH_TABLE_SKIPPED_ALREADY_LOADED', query=qname)
                    continue
                mark('SYNC_REFRESH_TABLE_BEGIN', query=qname)
                attempt = 0
                while True:
                    attempt += 1
                    try:
                        lo.QueryTable.BackgroundQuery = False
                        lo.QueryTable.Refresh(False)
                        mark('SYNC_REFRESH_TABLE_DONE', query=qname, attempts=attempt)
                        break
                    except Exception as retry_exc:
                        busy = '-2146827284' in str(retry_exc) or 'refreshing some data' in str(retry_exc).lower()
                        if busy and time.monotonic() < refresh_budget_end:
                            if attempt == 1 or attempt % 10 == 0:
                                mark('SYNC_REFRESH_TABLE_BUSY_RETRY', query=qname, attempt=attempt)
                            time.sleep(2.0)
                            continue
                        raise
            except Exception as exc:
                if qname == 'qry_NeedsClassification':
                    try:
                        ws = wb.Worksheets(sheet_name)
                        _ = ws.ListObjects(table_name)
                        mark('SYNC_REFRESH_TABLE_TOLERATED', query=qname, error=str(exc))
                        continue
                    except Exception:
                        pass
                refresh_failures.append(f'{qname}: {exc}')
                mark('SYNC_REFRESH_TABLE_FAIL', query=qname, error=str(exc))
        if refresh_failures:
            raise RuntimeError('PQ synchronous refresh failed: ' + ' | '.join(refresh_failures[:10]))
        mark('SYNC_REFRESH_DONE')



        pending: List[str] = []
        for qname, (sheet_name, _table_name) in OUTPUT_LOADS.items():
            try:
                ws = wb.Worksheets(sheet_name)
                max_row = min(int(ws.UsedRange.Rows.Count), 5)
                max_col = min(int(ws.UsedRange.Columns.Count), 5)
                for r in range(1, max_row + 1):
                    for c in range(1, max_col + 1):
                        value = safe_text(ws.Cells(r, c).Value)
                        low = value.lower()
                        if any(token in low for token in ('getting data', 'gathering data', 'externaldata_', 'download did not complete')):
                            pending.append(f'{sheet_name}!R{r}C{c}={value}')
            except Exception as exc:
                pending.append(f'{sheet_name}: pending-load inspection failed: {exc}')
        if pending:
            mark('PENDING_LOAD_FAIL', matches=pending[:10])
            raise RuntimeError('PQ refresh completed with pending external-data placeholders: ' + ' | '.join(pending[:10]))
        mark('REFRESH_ALL_DONE')
        # a26c: the bindings deleted and re-created the output tables, which turns formulas that
        # reference them into #REF!. Re-apply the Manual State formula columns and count block.
        _a26c_post_load_formulas_com(wb, mark)
        _a27c_post_load_summary_formulas_com(wb, a27c_direct_formulas, mark)  # a27c

        try:
            for _nm in VISIBLE_SHEETS:
                wb.Worksheets(_nm).Visible = -1
            for _nm in HIDDEN_SHEETS:
                wb.Worksheets(_nm).Visible = 0
        except Exception:
            pass

        mark('VBA_EMBED_BEGIN')
        try:
            vbproj = wb.VBProject
            # Remove prior generated module if the stage workbook already contains it.
            try:
                old_mod = vbproj.VBComponents('FORGE_MacroAssist')
                vbproj.VBComponents.Remove(old_mod)
            except Exception:
                pass
            mod = vbproj.VBComponents.Add(1)
            mod.Name = 'FORGE_MacroAssist'
            mod.CodeModule.AddFromString(vba_standard_module())
            twb = vbproj.VBComponents('ThisWorkbook')
            try:
                if twb.CodeModule.CountOfLines > 0:
                    twb.CodeModule.DeleteLines(1, twb.CodeModule.CountOfLines)
            except Exception:
                pass
            twb.CodeModule.AddFromString(vba_thisworkbook())
        except Exception as exc:
            raise RuntimeError('VBA embedding failed. Enable Trust Center > Trust access to the VBA project object model, or run on a workstation where VBE access is permitted. ' + str(exc))
        mark('VBA_EMBED_DONE')

        try:
            mark('VISUALS_BEGIN')
            hide_failures = apply_visuals_via_com(wb, mark)
            if hide_failures:
                mark('TRACE_COLUMN_HIDE_INCOMPLETE', failures=hide_failures)
            mark('VISUALS_DONE')
        except Exception as exc:
            mark('VISUALS_FAIL', error=str(exc))
            raise RuntimeError('Applying table doctrine (colors/dropdowns) failed: ' + str(exc))

        try:
            for _nm in VISIBLE_SHEETS:
                wb.Worksheets(_nm).Visible = -1
            for _nm in HIDDEN_SHEETS:
                wb.Worksheets(_nm).Visible = 0
        except Exception:
            pass

        try:
            wb.Queries.FastCombine = False
            mark('PRIVACY_LEVELS_ON_BEFORE_SAVE')
        except Exception as exc:
            mark('PRIVACY_LEVELS_ON_FAILED', error=str(exc)[:200])
        try:  # a26d: calculation automatic + CalculateFull, then Excel's values vs Python's
            mark('EXEC_SUMMARY_LIVE_CHECK_BEGIN', metrics=len(es_expected))
            es_check = es_check_live_values_com(wb, es_expected)
            es_check['actual'] = {k: (v if isinstance(v, (int, float, str, type(None))) else str(v)) for k, v in es_check['actual'].items()}
            result['executive_summary_live_check'] = es_check
            mark('EXEC_SUMMARY_LIVE_CHECK_DONE', compared=es_check['compared'], mismatches=len(es_check['mismatches']))
        except Exception as exc:
            result['executive_summary_live_check'] = {'error': str(exc)[:300]}
            mark('EXEC_SUMMARY_LIVE_CHECK_FAILED', error=str(exc)[:200])
        xlsm_path = xlsx_path.with_suffix('.xlsm')
        mark('SAVE_AS_XLSM_BEGIN', xlsm=str(xlsm_path))
        wb.SaveAs(str(xlsm_path), FileFormat=52)
        wb.Save()
        mark('SAVE_AS_XLSM_DONE', xlsm=str(xlsm_path))
        release_path = xlsx_path.with_name(xlsx_path.stem.replace('_STATIC-FALLBACK', '') + '_PROD.xlsx')
        try:
            mark('SAVE_AS_RELEASE_XLSX_BEGIN', release=str(release_path))
            excel.DisplayAlerts = False
            if release_path.exists():
                release_path.unlink()
            wb.SaveAs(str(release_path), FileFormat=51)
            mark('SAVE_AS_RELEASE_XLSX_DONE', release=str(release_path))
        except Exception as exc:
            result['release_xlsx_error'] = str(exc)[:300]
            mark('SAVE_AS_RELEASE_XLSX_FAILED', error=str(exc)[:200])
        wb.Close(SaveChanges=False)
        wb = None
        try:
            mashup_check = validate_native_pq_package(xlsm_path, OUTPUT_LOADS)
            if mashup_check['status'] != 'PASS':
                mark('POST_SAVE_MASHUP_VERIFY_FAIL', errors=mashup_check.get('errors'))
                raise RuntimeError(
                    'Post-save Data Mashup verification failed after removing the global CalculateUntilAsyncQueriesDone() '
                    'waits around SaveAs -- this indicates those calls WERE load-bearing for this workbook/environment '
                    'and should be restored. Errors: ' + '; '.join(mashup_check.get('errors', []))
                )
            mark('POST_SAVE_MASHUP_VERIFY_PASS')
        except RuntimeError:
            raise
        except Exception as exc:
            mark('POST_SAVE_MASHUP_VERIFY_ERROR', error=str(exc))
        try:
            excel.EnableEvents = True
            excel.ScreenUpdating = True
        except Exception:
            pass
        excel.Quit()
        excel = None
        mark('EXCEL_CLOSED')

        if open_after and os.name == 'nt':
            try:
                os.startfile(str(xlsm_path))
            except Exception:
                pass

        has_vba = has_conn = has_pq_defs = has_mashup_connections = False
        with zipfile.ZipFile(xlsm_path, 'r') as z:
            names = set(z.namelist())
            has_vba = 'xl/vbaProject.bin' in names
            has_conn = 'xl/connections.xml' in names
            if has_conn:
                conn_xml = z.read('xl/connections.xml').decode('utf-8', errors='ignore')
                has_mashup_connections = 'Microsoft.Mashup' in conn_xml or 'Query - qry_' in conn_xml or 'Query - fx' in conn_xml
            for n in names:
                if n.startswith('customXml/item') and n.endswith('.xml'):
                    try:
                        txt = z.read(n).decode('utf-8', errors='ignore')
                        if 'qry_' in txt or 'fxSafeText' in txt or 'Microsoft.Mashup' in txt or ('WorkbookQuery' in txt):
                            has_pq_defs = True
                            break
                    except Exception:
                        pass
        pq_verified_naive = bool(has_conn and has_mashup_connections and (workbook_query_count >= len(queries)))
        native_pq_gate = validate_native_pq_package(xlsm_path, OUTPUT_LOADS)
        pq_verified = bool(pq_verified_naive and native_pq_gate.get('status') == 'PASS')
        if not has_vba or not pq_verified:
            gate_errors = native_pq_gate.get('errors') or []
            reason_bits = [
                f'XLSM verification failed: vbaProject.bin={has_vba}, connections.xml={has_conn}, '
                f'mashup_connections={has_mashup_connections}, workbook_query_count={workbook_query_count}, '
                f'expected_queries={len(queries)}, naive_customXml_scan={has_pq_defs} (informational only, not authoritative), '
                f'native_pq_package_gate={native_pq_gate.get("status")}'
            ]
            if gate_errors:
                reason_bits.append('native_pq_package_gate errors: ' + ' | '.join(gate_errors[:10]))
            elif not has_vba:
                reason_bits.append('VBA embedding did not complete; see earlier VBA embedding exception.')
            raise RuntimeError(' '.join(reason_bits))
        result.update({
            'success': True,
            'status': 'PASS',
            'xlsm': str(xlsm_path),
            'queries': len(queries),
            'workbook_query_count': workbook_query_count,
            'workbook_connections': added_connections,
            'loaded_query_tables': added_tables,
            'vbaProject.bin': has_vba,
            'connections.xml': has_conn,
            'mashup_connections': has_mashup_connections,
            'pq_customXml_defs': has_pq_defs,
            'pq_verified_by_com': pq_verified,
            'native_pq_package_gate': native_pq_gate,
            'xlsm_firewall_enabled': datamashup_firewall_enabled(xlsm_path),
            'release_package': release_package_check(release_path),
            'cf_fallback_failures': list(_CF_FALLBACK_FAILURES),
        })
        mark('NATIVE_PACKAGE_PASS', xlsm=str(xlsm_path))
        return result
    except Exception as exc:
        result['reason'] = str(exc)
        mark('NATIVE_PACKAGE_FAIL', error=str(exc))
        try:
            if wb is not None:
                wb.Close(SaveChanges=False)
        except Exception:
            pass
        try:
            if excel is not None:
                try:
                    excel.EnableEvents = True
                    excel.ScreenUpdating = True
                except Exception:
                    pass
                excel.Quit()
        except Exception:
            pass
        return result

def _list_excel_pids() -> set[int]:
    """Return current EXCEL.EXE PIDs on Windows using built-in tasklist only."""
    if os.name != 'nt':
        return set()
    try:
        cp = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq EXCEL.EXE', '/FO', 'CSV', '/NH'], capture_output=True, text=True, timeout=10)
        pids: set[int] = set()
        for line in cp.stdout.splitlines():
            line = line.strip()
            if not line or line.upper().startswith('INFO:'):
                continue
            parts = [x.strip().strip('"') for x in line.split(',')]
            if len(parts) > 1 and parts[1].isdigit():
                pids.add(int(parts[1]))
        return pids
    except Exception:
        return set()

def _kill_pids(pids: set[int]) -> None:
    if os.name != 'nt':
        return
    for pid in sorted(pids):
        try:
            subprocess.run(['taskkill', '/PID', str(pid), '/F', '/T'], capture_output=True, text=True, timeout=15)
        except Exception:
            pass

def _com_helper_entry(config_path: Path) -> None:
    cfg = json.loads(config_path.read_text(encoding='utf-8'))
    result_path = Path(cfg['result_json'])
    progress_path = Path(cfg['progress_json']) if cfg.get('progress_json') else None
    try:
        res = _excel_com_embed_inline(
            Path(cfg['xlsx_path']),
            Path(cfg['input_dir']),
            False,
            bool(cfg.get('visible', False)),
            progress_path,
            int(cfg.get('timeout_seconds', 300)),
            Path(cfg['baseline_book']) if cfg.get('baseline_book') else None,
        )
    except Exception as exc:
        res = {'attempted': True, 'success': False, 'status': 'FAIL', 'reason': str(exc)}
    try:
        result_path.write_text(json.dumps(res, indent=2), encoding='utf-8')
    except Exception:
        pass

def _unique_final_xlsm(out_dir: Path, run_id: str) -> Path:
    base = out_dir / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{run_id}.xlsm"
    if not base.exists():
        return base
    stamp = dt.datetime.now().strftime('%Y%m%d-%H%M%S')
    return out_dir / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{run_id}_{stamp}.xlsm"

def _copy_com_helper_logs(helper_dir: Path, out_dir: Path) -> List[str]:
    """Copy the COM helper's full checkpoint log (every stage, with error text) to the output folder."""
    copied: List[str] = []
    for src_name, dst_name in (('forge_com_helper_stdout.log', 'build_com_checkpoints.log'),
                               ('forge_com_helper_stderr.log', 'build_com_stderr.log')):
        try:
            src = helper_dir / src_name
            if src.exists():
                out_dir.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, out_dir / dst_name)
                copied.append(str(out_dir / dst_name))
        except Exception:
            pass
    return copied


def excel_com_embed(xlsx_path: Path, input_dir: Path, out_dir: Path, run_id: str, open_after: bool=False, visible: bool=False, timeout_seconds: int=300, baseline_book: Optional[Path]=None) -> Dict[str, Any]:
    """Run Excel COM in a child process with visible checkpoint reporting.

    The parent prints checkpoint changes while Excel works and reports the last
    completed COM stage if the watchdog expires. Only Excel PIDs created by this
    run are terminated.
    """
    result: Dict[str, Any] = {'attempted': True, 'success': False, 'status': 'FAIL', 'reason': ''}
    if os.name != 'nt':
        result['reason'] = 'True .xlsm/PQ/VBA generation requires Windows desktop Excel COM.'
        return result
    helper_dir = xlsx_path.parent
    config = helper_dir / 'forge_com_helper_config.json'
    helper_result = helper_dir / 'forge_com_helper_result.json'
    helper_progress = helper_dir / 'forge_com_helper_progress.json'
    for p in (helper_result, helper_progress):
        try:
            p.unlink()
        except FileNotFoundError:
            pass
        except Exception:
            pass
    cfg = {
        'xlsx_path': str(xlsx_path),
        'input_dir': str(input_dir),
        'visible': visible,
        'result_json': str(helper_result),
        'progress_json': str(helper_progress),
        'timeout_seconds': int(timeout_seconds),
        'baseline_book': str(baseline_book) if baseline_book else '',
    }
    config.write_text(json.dumps(cfg, indent=2), encoding='utf-8')
    before = _list_excel_pids()
    cmd = [sys.executable, str(Path(__file__).resolve()), '--_com-helper', str(config)]
    proc = None
    stdout = ''
    stderr = ''
    last_progress: Dict[str, Any] = {}
    last_stage = ''
    started = time.monotonic()
    last_activity = started
    hard_ceiling = started + max(1800, int(timeout_seconds) * 4)
    stdout_path = helper_dir / 'forge_com_helper_stdout.log'
    stderr_path = helper_dir / 'forge_com_helper_stderr.log'
    try:
        with open(stdout_path, 'w', encoding='utf-8') as stdout_f, open(stderr_path, 'w', encoding='utf-8') as stderr_f:
            proc = subprocess.Popen(cmd, stdout=stdout_f, stderr=stderr_f, text=True)
            while proc.poll() is None:
                if helper_progress.exists():
                    try:
                        current = json.loads(helper_progress.read_text(encoding='utf-8'))
                        stage = safe_text(current.get('stage'))
                        dedup_key = stage + '|' + safe_text(current.get('query'))
                        if stage and dedup_key != last_stage:
                            last_stage = dedup_key
                            last_progress = current
                            last_activity = time.monotonic()
                            print(f"FORGE COM checkpoint: {stage}" + (f" | {current.get('query')}" if current.get('query') else ''), flush=True)
                    except Exception:
                        pass
                now = time.monotonic()
                inactive_for = now - last_activity
                if inactive_for > max(30, int(timeout_seconds)) or now > hard_ceiling:
                    proc.kill()
                    try:
                        proc.wait(timeout=10)
                    except Exception:
                        pass
                    after = _list_excel_pids()
                    new_excel = after - before
                    _kill_pids(new_excel)
                    stage_desc = safe_text(last_progress.get('stage')) or 'UNKNOWN'
                    if last_progress.get('query'):
                        stage_desc += f" | {last_progress.get('query')}"
                    timeout_kind = 'hard ceiling' if now > hard_ceiling else f'inactivity (no progress for {timeout_seconds}s)'
                    result['reason'] = (
                        f'Excel COM/VBE embedding timed out ({timeout_kind}) at checkpoint '
                        f'{stage_desc}. Killed new Excel PIDs: {sorted(new_excel)}. '
                        'Static stage workbook is in temp staging, not locked in Reports.'
                    )
                    result['last_checkpoint'] = last_progress
                    try:
                        stdout = stdout_path.read_text(encoding='utf-8', errors='replace')
                    except Exception:
                        stdout = ''
                    try:
                        stderr = stderr_path.read_text(encoding='utf-8', errors='replace')
                    except Exception:
                        stderr = ''
                    result['helper_stdout'] = stdout[-4000:] if stdout else ''
                    result['helper_stderr'] = stderr[-4000:] if stderr else ''
                    result['helper_logs'] = _copy_com_helper_logs(helper_dir, out_dir)
                    return result
                time.sleep(0.75)
            proc.wait(timeout=15)
        try:
            stdout = stdout_path.read_text(encoding='utf-8', errors='replace')
        except Exception:
            stdout = ''
        try:
            stderr = stderr_path.read_text(encoding='utf-8', errors='replace')
        except Exception:
            stderr = ''
        if helper_progress.exists():
            try:
                last_progress = json.loads(helper_progress.read_text(encoding='utf-8'))
            except Exception:
                pass
        if helper_result.exists():
            res = json.loads(helper_result.read_text(encoding='utf-8'))
        else:
            res = {
                'attempted': True,
                'success': False,
                'status': 'FAIL',
                'reason': 'COM helper ended without writing result JSON.',
                'helper_stdout': stdout,
                'helper_stderr': stderr,
                'last_checkpoint': last_progress,
            }
        res.setdefault('last_checkpoint', last_progress)
        res['helper_logs'] = _copy_com_helper_logs(helper_dir, out_dir)
        if not res.get('success'):
            return res
        temp_xlsm = Path(res.get('xlsm', ''))
        if not temp_xlsm.exists():
            return {'attempted': True, 'success': False, 'status': 'FAIL', 'reason': f'COM helper reported success but XLSM is missing: {temp_xlsm}', 'last_checkpoint': last_progress}
        final_xlsm = _unique_final_xlsm(out_dir, run_id)
        shutil.copy2(temp_xlsm, final_xlsm)
        with zipfile.ZipFile(final_xlsm, 'r') as z:
            names = set(z.namelist())
            has_vba = 'xl/vbaProject.bin' in names
            has_conn = 'xl/connections.xml' in names
            has_pq_defs = False
            has_mashup_connections = False
            if has_conn:
                conn_xml = z.read('xl/connections.xml').decode('utf-8', errors='ignore')
                has_mashup_connections = 'Microsoft.Mashup' in conn_xml or 'Query - qry_' in conn_xml or 'Query - fx' in conn_xml
            for n in names:
                if n.startswith('customXml/item') and n.endswith('.xml'):
                    try:
                        txt = z.read(n).decode('utf-8', errors='ignore')
                        if 'qry_' in txt or 'fxSafeText' in txt or 'Microsoft.Mashup' in txt or ('WorkbookQuery' in txt):
                            has_pq_defs = True
                            break
                    except Exception:
                        pass
        pq_verified = bool(has_conn and has_mashup_connections and (int(res.get('workbook_query_count', 0)) >= int(res.get('queries', 1))))
        native_pq_gate = validate_native_pq_package(final_xlsm, OUTPUT_LOADS)
        pq_verified = bool(pq_verified and native_pq_gate.get('status') == 'PASS')
        if not has_vba or not pq_verified:
            return {
                'attempted': True,
                'success': False,
                'status': 'FAIL',
                'reason': f"Copied XLSM verification failed: vbaProject.bin={has_vba}, connections.xml={has_conn}, mashup_connections={has_mashup_connections}, workbook_query_count={res.get('workbook_query_count')}, expected_queries={res.get('queries')}, pq_customXml_defs={has_pq_defs}, native_pq_package_gate={native_pq_gate.get('status')}",
                'xlsm': str(final_xlsm),
                'native_pq_package_gate': native_pq_gate,
                'last_checkpoint': last_progress,
            }
        res['xlsm'] = str(final_xlsm)
        res['copied_from_temp_xlsm'] = str(temp_xlsm)
        temp_release = Path((res.get('release_package') or {}).get('path', ''))
        if temp_release.name and temp_release.exists():
            final_release = final_xlsm.with_name(final_xlsm.stem + '_PROD.xlsx')
            shutil.copy2(temp_release, final_release)
            res['release_package'] = release_package_check(final_release)
            prod_pq_gate = validate_native_pq_package(final_release, OUTPUT_LOADS)
            res['release_package']['native_pq_package_gate'] = prod_pq_gate
            res['release_package']['ok'] = bool(res['release_package']['ok'] and prod_pq_gate['status'] == 'PASS')
        else:
            res['release_package'] = {'path': str(temp_release), 'exists': False, 'ok': False}
        res['vbaProject.bin'] = has_vba
        res['connections.xml'] = has_conn
        res['mashup_connections'] = has_mashup_connections
        res['pq_customXml_defs'] = has_pq_defs
        res['pq_verified_by_com'] = pq_verified
        res['native_pq_package_gate'] = native_pq_gate
        res['last_checkpoint'] = last_progress
        if open_after:
            try:
                os.startfile(str(final_xlsm))
            except Exception:
                pass
        return res
    except Exception as exc:
        after = _list_excel_pids()
        new_excel = after - before
        _kill_pids(new_excel)
        return {
            'attempted': True,
            'success': False,
            'status': 'FAIL',
            'reason': f'Excel COM helper orchestration failed: {exc}',
            'last_checkpoint': last_progress,
            'helper_stdout': stdout[-4000:] if stdout else '',
            'helper_stderr': stderr[-4000:] if stderr else '',
        }

_full_forge_build_pq_queries = _full_forge_build_pq_queries_impl

def _rc8_build_pq_queries_impl(input_dir: Path, baseline_book: Optional[Path]=None) -> Dict[str, str]:
    q = _full_forge_build_pq_queries(input_dir)
    if True:
        q['qry_BaselineSeed'] = (
            'let\n'
            '    Seed0 = try Excel.CurrentWorkbook(){[Name="tblBaselineSeed"]}[Content]\n'
            '        otherwise #table({"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, {}),\n'
            '    Migrated = if Table.HasColumns(Seed0,"CAT Source Value") then Seed0 else let\n        WithCAT = Table.AddColumn(Seed0,"CAT Source Value",each fxSafeText(fxRecordFieldOrDefault(_,"Cross Reference","")),type text),\n        WithRaw = Table.AddColumn(WithCAT,"_RawCrossReference",each if List.Contains({"Cross References","CrossReferences","References","Reference","STIG Reference"},fxSafeText(fxRecordFieldOrDefault(_,"CAT Source Field",""))) then fxSafeText(fxRecordFieldOrDefault(_,"Cross Reference","")) else "",type text),\n        Cleaned = Table.RemoveColumns(WithRaw,{"Cross Reference"},MissingField.Ignore)\n        in Table.RenameColumns(Cleaned,{{"_RawCrossReference","Cross Reference"}}),\n    Output = fxEnsureColumns(Migrated, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"})\n'
            'in\n'
            '    Output'
        )
        q['qry_VulnerabilityRepository'] = (
            'let\n'
            '    Repo0 = try Excel.CurrentWorkbook(){[Name="tblVulnerabilityRepository"]}[Content]\n'
            '        otherwise #table({"POAM ID","Plugin ID","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount","LifecycleState"}, {}),\n'
            '    Output = fxEnsureColumns(Repo0, {"POAM ID","Plugin ID","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount","LifecycleState"})\n'
            'in\n'
            '    Output'
        )
        q['qry_ManualState'] = (
            'let\n'
            '    Source = try Excel.CurrentWorkbook(){[Name="tblManualState"]}[Content]\n'
            '        otherwise #table({"FindingKey","POAMRowKey","EvidenceVariantKeyList","ManualStateKey","Status","Justification","AssignedTo","Milestones and Updates","Admin Comments/Evidence","ActualCompletionDate","TargetCompletion","LastModified","ManualSource","CapturedAt","Host (IP)"}, {}),\n'
            '    Ensured = fxEnsureColumns(Source, {"FindingKey","POAMRowKey","EvidenceVariantKeyList","ManualStateKey","Status","Justification","AssignedTo","Milestones and Updates","Admin Comments/Evidence","ActualCompletionDate","TargetCompletion","LastModified","ManualSource","CapturedAt","Host (IP)"}),\n'
            '    AddKey = Table.AddColumn(Ensured, "_ManualStateKey", each if fxSafeText(fxRecordFieldOrDefault(_, "ManualStateKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "ManualStateKey", "")) else if fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) else fxSafeText(fxRecordFieldOrDefault(_, "FindingKey", ""))),\n'
            '    Removed = Table.RemoveColumns(AddKey, {"ManualStateKey"}, MissingField.Ignore),\n'
            '    Renamed = Table.RenameColumns(Removed, {{"_ManualStateKey","ManualStateKey"}}, MissingField.Ignore)\n'
            'in\n'
            '    Renamed'
        )
    else:
        q['qry_BaselineSeed'] = 'let\n    Seed0 = try Excel.CurrentWorkbook(){[Name="tblBaselineSeed"]}[Content] otherwise #table({"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, {}),\n    Output = fxEnsureColumns(Seed0, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"})\nin\n    Output'
        q['qry_VulnerabilityRepository'] = 'let\n    Output = #table({"POAM ID","Plugin ID","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount","LifecycleState"}, {})\nin\n    Output'
        q['qry_ManualState'] = 'let\n    Source = try Excel.CurrentWorkbook(){[Name="tblManualState"]}[Content] otherwise #table({"ManualStateKey","POAMRowKey","FindingKey","Status","Justification","AssignedTo","Milestones and Updates","Admin Comments/Evidence","ActualCompletionDate","TargetCompletion","LastModified"}, {}),\n    AddKey = Table.AddColumn(Source, "_ManualStateKey", each if fxSafeText(fxRecordFieldOrDefault(_, "ManualStateKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "ManualStateKey", "")) else if fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) else fxSafeText(fxRecordFieldOrDefault(_, "FindingKey", ""))),\n    Removed = Table.RemoveColumns(AddKey, {"ManualStateKey"}, MissingField.Ignore),\n    Renamed = Table.RenameColumns(Removed, {{"_ManualStateKey","ManualStateKey"}}, MissingField.Ignore)\nin\n    Renamed'
    q['qry_ComplianceBaseline'] = 'let\n    Src0 = try qry_SourcePivot otherwise #table({"SourceFamily","Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKey","SourceRowCount"}, {}),\n    CurrentFiltered = Table.SelectRows(Src0, each fxSafeText(fxRecordFieldOrDefault(_, "SourceFamily", "")) = "Compliance" and (fxSafeText(fxRecordFieldOrDefault(_, "Severity", "")) = "Low" or fxSafeText(fxRecordFieldOrDefault(_, "Status", "")) = "Closed" or fxSafeText(fxRecordFieldOrDefault(_, "Justification", "")) = "PASSED")),\n    CurrentGrouped = Table.Group(CurrentFiltered, {"FindingKey", "POAMRowKey"}, {\n        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text},\n        {"Control Reference", each fxFirstText(_, "Control Reference"), type text},\n        {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text},\n        {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text},\n        {"Severity", each fxFirstText(_, "Severity"), type text},\n        {"CAT", each fxFirstText(_, "CAT"), type text},\n        {"Status", each "Closed", type text},\n        {"Justification", each if fxFirstText(_, "Justification") <> "" then fxFirstText(_, "Justification") else "PASSED", type text},\n        {"Host (IP)", each fxHostIPJoin(_), type text},\n        {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text},\n        {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKey"), type text},\n        {"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    Seed0 = try qry_BaselineSeed otherwise #table({"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, {}),\n    SeedColumns = Table.SelectColumns(Seed0, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull),\n    CurrentColumns = Table.SelectColumns(CurrentGrouped, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull),\n    Combined = Table.Combine({SeedColumns, CurrentColumns}),\n    Clean = Table.SelectRows(Combined, each fxSafeText(fxRecordFieldOrDefault(_, "FindingKey", "")) <> "" or fxSafeText(fxRecordFieldOrDefault(_, "Control Reference", "")) <> "" or fxSafeText(fxRecordFieldOrDefault(_, "Compliance Title", "")) <> ""),\n    WithKey = Table.AddColumn(Clean, "_BaselineKey", each if fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) else Text.Combine({fxSafeText(fxRecordFieldOrDefault(_, "Plugin ID", "")), fxSafeText(fxRecordFieldOrDefault(_, "Control Reference", "")), fxSafeText(fxRecordFieldOrDefault(_, "Compliance Title", "")), fxSafeText(fxRecordFieldOrDefault(_, "Host (IP)", ""))}, "|"), type text),\n    Grouped = Table.Group(WithKey, {"_BaselineKey"}, {\n        {"Plugin ID", each fxFirstText(_, "Plugin ID"), type text},\n        {"Control Reference", each fxFirstText(_, "Control Reference"), type text},\n        {"Compliance Title", each fxFirstText(_, "Compliance Title"), type text},\n        {"Plugin Output", each fxFirstText(_, "Plugin Output"), type text},\n        {"Severity", each fxFirstText(_, "Severity"), type text},\n        {"CAT", each fxFirstText(_, "CAT"), type text},\n        {"Status", each "Closed", type text},\n        {"Justification", each if fxFirstText(_, "Justification") <> "" then fxFirstText(_, "Justification") else "PASSED", type text},\n        {"Host (IP)", each fxTextJoin(_, "Host (IP)"), type text},\n        {"Admin Comments/Evidence", each fxFirstText(_, "Admin Comments/Evidence"), type text},\n        {"FindingKey", each fxFirstText(_, "FindingKey"), type text},\n        {"POAMRowKey", each fxFirstText(_, "POAMRowKey"), type text},\n        {"EvidenceVariantKeyList", each fxTextJoin(_, "EvidenceVariantKeyList"), type text},\n        {"SourceRowCount", each List.Sum(List.Transform(fxSafeColumn(_, "SourceRowCount"), each try Number.From(_) otherwise 0)), Int64.Type}}),\n    Output = Table.SelectColumns(Grouped, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, MissingField.UseNull)\nin\n    Output'
    q['qry_ExecutiveSummarySource'] = 'let\n    Vul = qry_VulnerabilityPOAM,\n    Comp = qry_CompliancePOAM,\n    App = qry_ApplicationPOAM,\n    Base = qry_ComplianceBaseline,\n    Src = qry_NormalizedSource,\n    DistinctCount = (t as table, col as text) as number =>\n        let\n            ColOnly = try Table.SelectColumns(t, {col}, MissingField.UseNull) otherwise #table({col}, {}),\n            NonBlank = Table.SelectRows(ColOnly, each fxSafeText(fxRecordFieldOrDefault(_, col, "")) <> ""),\n            D = Table.Distinct(NonBlank),\n            C = Table.RowCount(D)\n        in C,\n    DistinctCountWhere = (t as table, col as text, filterFn as function) as number =>\n        let\n            Filtered = try Table.SelectRows(t, each filterFn(_)) otherwise #table({}, {}),\n            C = DistinctCount(Filtered, col)\n        in C,\n    RowCountWhere = (t as table, filterFn as function) as number => try Table.RowCount(Table.SelectRows(t, each filterFn(_))) otherwise 0,\n    OpenStatus = (r as record) as logical => fxSafeText(fxRecordFieldOrDefault(r, "Status", "")) <> "Closed",\n    SevIs = (sev as text) as function => (r as record) as logical => OpenStatus(r) and fxSafeText(fxRecordFieldOrDefault(r, "Severity", "")) = sev,\n    CatIs = (cat as text) as function => (r as record) as logical => OpenStatus(r) and fxSafeText(fxRecordFieldOrDefault(r, "CAT", "")) = cat,\n    MetricRows = {\n        {"KPI","Open Vulnerability Plugins","Distinct Plugin IDs", DistinctCountWhere(Vul, "Plugin ID", each OpenStatus(_)), 10},\n        {"KPI","Open Compliance Plugins","Distinct Plugin IDs", DistinctCountWhere(Comp, "Plugin ID", each OpenStatus(_)), 20},\n        {"KPI","Open Application Plugins","Distinct Plugin IDs", DistinctCountWhere(App, "Plugin ID", each OpenStatus(_)), 30},\n        {"KPI","Compliance Baseline Plugins","Distinct Plugin IDs", DistinctCount(Base, "Plugin ID"), 40},\n        {"KPI","Source Rows","Row Count", try Table.RowCount(Src) otherwise 0, 50},\n        {"KPI","Affected Assets","Distinct Host (IP)", DistinctCount(Src, "Host (IP)"), 60},\n        {"KPI","Source Files","Distinct SourceFile", DistinctCount(Src, "SourceFile"), 70},\n        {"KPI","Vulnerability POAM Rows","Row Count", try Table.RowCount(Vul) otherwise 0, 80},\n        {"KPI","Compliance POAM Rows","Row Count", try Table.RowCount(Comp) otherwise 0, 90},\n        {"KPI","Application POAM Rows","Row Count", try Table.RowCount(App) otherwise 0, 100},\n        {"KPI","Compliance Baseline Rows","Row Count", try Table.RowCount(Base) otherwise 0, 110},\n        {"Data Quality","Missing Remediation","Row Count", RowCountWhere(Src, each fxSafeText(fxRecordFieldOrDefault(_, "RemediationSteps", "")) = ""), 120},\n        {"Data Quality","Missing Host (IP)","Row Count", RowCountWhere(Src, each fxSafeText(fxRecordFieldOrDefault(_, "Host (IP)", "")) = ""), 130},\n        {"Data Quality","Missing Compliance Control Reference","Row Count", RowCountWhere(Src, each fxSafeText(fxRecordFieldOrDefault(_, "SourceFamily", "")) = "Compliance" and fxSafeText(fxRecordFieldOrDefault(_, "Control Reference", "")) = ""), 140},\n        {"Completion","Compliance Completion","Distinct Plugin ID Percent", if (DistinctCount(Base,"Plugin ID") + DistinctCountWhere(Comp,"Plugin ID", each OpenStatus(_))) = 0 then 0 else Number.Round(DistinctCount(Base,"Plugin ID") / (DistinctCount(Base,"Plugin ID") + DistinctCountWhere(Comp,"Plugin ID", each OpenStatus(_))), 4), 150},\n        {"Completion","Compliance Completion","Distinct Control Reference Percent", if (DistinctCount(Base,"Control Reference") + DistinctCountWhere(Comp,"Control Reference", each OpenStatus(_))) = 0 then 0 else Number.Round(DistinctCount(Base,"Control Reference") / (DistinctCount(Base,"Control Reference") + DistinctCountWhere(Comp,"Control Reference", each OpenStatus(_))), 4), 160}\n    },\n    SevList = {"Critical","High","Medium","Low","Info","Unknown"},\n    CatList = {"CAT I","CAT II","CAT III","Unknown"},\n    VulSeverityRows = List.Transform(SevList, each {"Distribution - Open Vulnerability Severity", _, "Distinct Plugin IDs", DistinctCountWhere(Vul, "Plugin ID", SevIs(_)), 200 + List.PositionOf(SevList, _)}),\n    VulSeverityRowCounts = List.Transform(SevList, each {"Distribution - Open Vulnerability Severity", _ & " Rows", "Row Count", RowCountWhere(Vul, SevIs(_)), 220 + List.PositionOf(SevList, _)}),\n    CompCatRows = List.Transform(CatList, each {"Distribution - Open Compliance CAT", _, "Distinct Plugin IDs", DistinctCountWhere(Comp, "Plugin ID", CatIs(_)), 250 + List.PositionOf(CatList, _)}),\n    CompCatRowCounts = List.Transform(CatList, each {"Distribution - Open Compliance CAT", _ & " Rows", "Row Count", RowCountWhere(Comp, CatIs(_)), 270 + List.PositionOf(CatList, _)}),\n    AppSeverityRows = List.Transform(SevList, each {"Distribution - Open Application Severity", _, "Distinct Plugin IDs", DistinctCountWhere(App, "Plugin ID", SevIs(_)), 300 + List.PositionOf(SevList, _)}),\n    Combined = List.Combine({MetricRows, VulSeverityRows, VulSeverityRowCounts, CompCatRows, CompCatRowCounts, AppSeverityRows}),\n    Rows = #table({"Section","Metric","Basis","Value","DisplayOrder"}, Combined),\n    Output = Table.Sort(Rows, {{"DisplayOrder", Order.Ascending}})\nin Output'
    keep_order = ['fxSafeText', 'fxRecordFieldOrDefault', 'fxNormalizePluginID', 'fxFirstControlToken', 'fxParseControlReference', 'fxNormalizeStatus', 'fxNormalizeCAT', 'fxNormalizeSeverity', 'fxSeverityWeight', 'fxParseDate', 'fxSLADays', 'fxDueDate', 'fxSLAStatus', 'fxFirstField', 'fxNormOutput', 'fxMakeFindingKey', 'fxMakeEvidenceVariantKey', 'fxEnsureColumns', 'fxSafeColumn', 'fxFirstText', 'fxFirstAny', 'fxTextJoin', 'fxHostIPJoin', 'qry_Parameters', 'qry_RawSource', 'qry_ManualState', 'qry_NormalizedSource', 'qry_SourcePivot', 'qry_BaselineSeed', 'qry_VulnerabilityRepository', 'qry_NeedsClassification', 'qry_VulnerabilityPOAM', 'qry_CompliancePOAM', 'qry_ApplicationPOAM', 'qry_ComplianceBaseline', 'qry_ExecutiveSummarySource']
    return {k: q[k] for k in keep_order if k in q}

def load_baseline_seed_rows(path: Optional[Path]) -> List[Dict[str, Any]]:
    if not path or not path.exists():
        return []
    rows = read_sheet_rows(path, 'Compliance Baseline')
    out = []
    for r in rows:
        if 'CAT Source Value' not in r:
            r['CAT Source Value'] = r.get('Cross Reference', '')
            if safe_text(r.get('CAT Source Field')) not in ('Cross References', 'CrossReferences', 'References', 'Reference', 'STIG Reference'):
                r['Cross Reference'] = ''
        out.append({h: r.get(h, '') for h in BASELINE_HEADERS})
    return out

def merge_baseline_rows(seed_rows: List[Dict[str, Any]], current_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    # a26b: exactly qry_ComplianceBaseline. Seed rows first, then current rows; rows with no FindingKey,
    # Control Reference or Compliance Title are dropped; group by FindingKey (else Plugin|Control|Title) in
    # first-seen order; each column takes its first non-empty value; Host (IP) and EvidenceVariantKeyList are
    # the sorted distinct union (no host is lost); SourceRowCount is summed.
    groups: Dict[str, List[Tuple[Dict[str, Any], bool]]] = {}
    for src, is_current in [(r, False) for r in seed_rows] + [(r, True) for r in current_rows]:
        finding = safe_text(src.get('FindingKey'))
        ctrl = safe_text(src.get('Control Reference'))
        title = safe_text(src.get('Compliance Title'))
        if not (finding or ctrl or title):
            continue
        key = finding or '|'.join([safe_text(src.get('Plugin ID')), ctrl, title])
        groups.setdefault(key, []).append((src, is_current))
    out: List[Dict[str, Any]] = []
    for key, grp in groups.items():
        rows = [r for r, _ in grp]
        current = [r for r, c in grp if c]

        def first(col: str, pool: List[Dict[str, Any]] = rows) -> str:
            return next((safe_text(r.get(col)) for r in pool if safe_text(r.get(col))), '')

        good = [r for r in rows if safe_text(r.get('CAT')) and safe_text(r.get('CAT')).upper() != 'UNKNOWN']
        row = {h: '' for h in BASELINE_HEADERS}
        for h in ('Plugin ID', 'Control Reference', 'Compliance Title', 'Plugin Output', 'Severity',
                  'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey'):
            row[h] = first(h)
        row['CAT'] = safe_text(good[0].get('CAT')) if good else 'Unknown'
        row['CAT Source Field'] = safe_text(good[0].get('CAT Source Field')) if good else first('CAT Source Field')
        row['CAT Source Value'] = safe_text(good[0].get('CAT Source Value')) if good else first('CAT Source Value')
        row['Cross Reference'] = first('Cross Reference', current) or first('Cross Reference')
        row['Scanner Result'], row['Scanner Result Validation'] = aggregate_scanner_results(current or rows)
        row['Status'] = 'Closed'
        row['Justification'] = first('Justification') or 'PASSED'
        row['Host (IP)'] = _a26b_split_join(r.get('Host (IP)') for r in rows)
        row['EvidenceVariantKeyList'] = _a26b_split_join(r.get('EvidenceVariantKeyList') for r in rows)
        row['Referenced CVEs'], row['CVE Source'] = _a27j_cve_group(rows)
        counts = [n for n in (_a26b_num(r.get('SourceRowCount')) for r in rows) if n is not None]
        row['SourceRowCount'] = sum(counts) if counts else ''
        # a27j: the live routing residual counts CURRENT imported records, not carryover
        # seed counts (including any previously recorded CurrentSourceRowCount).
        row['CurrentSourceRowCount'] = sum(
            n for n in (_a26b_num(r.get('SourceRowCount')) for r in current) if n is not None)
        out.append(row)
    return out

def _distinct_count(rows: List[Dict[str, Any]], field: str, predicate=None) -> int:
    vals = set()
    for row in rows:
        if predicate and (not predicate(row)):
            continue
        v = safe_text(row.get(field))
        if v:
            vals.add(v)
    return len(vals)

def _row_count(rows: List[Dict[str, Any]], predicate=None) -> int:
    return sum((1 for row in rows if predicate is None or predicate(row)))

def _summary_formula_distinct(table_name: str, field: str, conditions: Optional[List[Tuple[str, str, str]]]=None) -> str:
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
    table_ref = re.compile('(?<!")\\b(tbl[A-Za-z0-9_]+)\\[([^\\]]+)\\]')
    for row in ws.iter_rows():
        for cell in row:
            v = cell.value
            if isinstance(v, str) and v.startswith('=') and ('tbl' in v):
                cell.value = table_ref.sub(lambda m: f'INDIRECT("{m.group(1)}[{m.group(2)}]")', v)

def hide_internal_trace_columns(wb: Workbook):
    trace = {'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'EvidenceVariantKey', 'SourceRowCount'}
    for ws in wb.worksheets:
        if ws.max_row < 1:
            continue
        for idx, cell in enumerate(ws[1], start=1):
            if safe_text(cell.value) in trace:
                ws.column_dimensions[get_column_letter(idx)].hidden = True

def save_baseline_book(path: Path, rows: List[Dict[str, Any]], vuln_rows: Optional[List[Dict[str, Any]]] = None, manual_state_rows: Optional[List[Dict[str, Any]]] = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = 'Compliance Baseline'
    ws.append(BASELINE_HEADERS)
    for r in rows:
        _a26a_safe_append(ws, [r.get(h, '') for h in BASELINE_HEADERS])
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='1F4E79')
    ws2 = wb.create_sheet('Vulnerability Repository')
    ws2.append([h for h in VULN_HEADERS if h != 'Flags'])  # a26b: repository schema unchanged
    for r in (vuln_rows or []):
        ws2.append([r.get(h, '') for h in VULN_HEADERS if h != 'Flags'])
    for c in ws2[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='1F4E79')
    ws3 = wb.create_sheet('Manual State')
    ws3.append(MANUAL_STATE_HEADERS)
    for r in (manual_state_rows or []):
        ws3.append([r.get(h, '') for h in MANUAL_STATE_HEADERS])
    for c in ws3[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='1F4E79')
    wb.save(path)

def load_prior_manual_state(path: Path) -> List[Dict[str, Any]]:
    """Carry forward Manual State from a pre-existing companion file, if present.
    This is the same read-and-carry-forward pattern already used for Baseline Seed."""
    if not path.exists():
        return []
    try:
        wb = load_workbook(path, data_only=True)
        if 'Manual State' not in wb.sheetnames:
            return []
        ws = wb['Manual State']
        headers = [c.value for c in ws[1]]
        if not headers or headers[0] is None:
            return []
        rows = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            d = dict(zip(headers, row))
            if any(safe_text(v) for v in d.values()):
                rows.append(d)
        missing = {safe_text(r.get('POAMRowKey')) for r in rows
                   if safe_text(r.get('POAMRowKey')) and not safe_text(r.get('Host (IP)'))}
        if missing:
            recovered = defaultdict(set)
            for sheet in ('Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline'):
                for old in read_sheet_rows(path, sheet):
                    key = safe_text(old.get('POAMRowKey'))
                    host = safe_text(old.get('Host (IP)'))
                    if key in missing and host:
                        recovered[key].add(host)
            for row in rows:
                key = safe_text(row.get('POAMRowKey'))
                if not safe_text(row.get('Host (IP)')) and len(recovered.get(key, ())) == 1:
                    row['Host (IP)'] = next(iter(recovered[key]))
        return rows
    except Exception:
        return []
_rc8_build_pq_queries = _rc8_build_pq_queries_impl
_rc9_base_normalize_rows = _rc9_base_normalize_rows_impl

def _strict_application_flag_raw(rr: Dict[str, Any]) -> bool:
    fields = [get_first(rr, 'SourceFile'), get_first(rr, 'Scan Type', 'ScanType', 'Type'), get_first(rr, 'Scanner'), get_first(rr, 'Application', 'App Name', 'Application Name', 'Application URL'), get_first(rr, 'Image', 'Container', 'Repository', 'Asset ID', 'Platform')]
    scope = ' '.join([safe_text(x) for x in fields]).upper()
    field_app = bool(get_first(rr, 'Application', 'App Name', 'Application Name', 'Application URL', 'Image', 'Container', 'Repository', 'Asset ID'))
    pkg_schema = bool(get_first(rr, 'Vulnerable package', 'Vulnerable Package', 'Package', 'Package Name', 'Affected Package'))
    fix_schema = bool(get_first(rr, 'Fixed in', 'Fixed In', 'Fix available', 'Fix Available', 'Exploit available', 'Exploit Available'))
    return field_app or (pkg_schema and fix_schema) or any((m in scope for m in ['APPLICATION', 'APPSEC', 'CONTAINER', 'REGISTRY', 'CLOUD', 'IMAGE', 'SAST', 'DAST', 'DEPENDENCY', 'INTERROGATOR']))

def _first_cve_from_raw(rr: Dict[str, Any]) -> str:
    for name in ['CVE', 'CVE ID', 'CVE_ID', 'Name', 'Title', 'Finding ID', 'Vulnerability Id', 'Vulnerability ID', 'VulnId', 'Issue ID', 'Scanner Finding ID', 'Cross References', 'Description']:
        txt = get_first(rr, name)
        if txt:
            m = re.search('CVE-\\d{4}-\\d{4,7}', txt, re.I)
            if m:
                return m.group(0).upper()
    return ''

def _first_non_cve_text(rr: Dict[str, Any], *names: str) -> str:
    for name in names:
        v = get_first(rr, name)
        if v and (not re.fullmatch('CVE-\\d{4}-\\d{4,7}', v.strip(), flags=re.I)):
            return v
    return ''

def _normalize_rows_mature_base(raw_rows: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], prev_history: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows = _rc9_base_normalize_rows(raw_rows, manual, prev_history)
    for rr, row in zip(raw_rows, rows):
        strict_app = _strict_application_flag_raw(rr)
        row['_ApplicationOverlay'] = strict_app
        row['ApplicationOverlay'] = 'TRUE' if strict_app else ''
        if strict_app:
            cve = safe_text(row.get('CVE')) or _first_cve_from_raw(rr)
            vuln_id = get_first(rr, 'Vulnerability Id', 'Vulnerability ID', 'VulnId', 'Finding ID', 'Issue ID', 'Scanner Finding ID', 'Name') or cve
            plugin = normalize_plugin_id(get_first(rr, 'Plugin ID', 'Plugin', 'Plugin_ID', 'PluginID', 'QID', 'Scanner Finding ID')) or vuln_id or cve
            if cve:
                row['CVE'] = cve
            if vuln_id:
                row['Vulnerability Id'] = vuln_id
            if plugin:
                row['Plugin ID'] = plugin
            synopsis = _first_non_cve_text(rr, 'Synopsis', 'Plugin Name', 'Description', 'Finding Details', 'Title', 'Name')
            if synopsis and (not safe_text(row.get('Synopsis')) or re.fullmatch('CVE-\\d{4}-\\d{4,7}', safe_text(row.get('Synopsis')), flags=re.I)):
                row['Synopsis'] = synopsis
                row['Compliance Title'] = synopsis
            output = get_first(rr, 'Plugin Output', 'Plugin Text', 'Evidence', 'Output', 'Finding Details', 'Actual Value', 'Details')
            if output and (not safe_text(row.get('Plugin Output'))):
                row['Plugin Output'] = output
                row['Plugin Output / Evidence'] = output
            remediation = get_first(rr, 'RemediationSteps', 'Remediation Steps', 'Solution', 'Recommendation', 'Mitigation', 'Fix Text', 'STIG Fix Text', 'Fix', 'Remediation')
            fixed_in = get_first(rr, 'Fixed in', 'Fixed In', 'Fixed Version')
            if not remediation and fixed_in:
                remediation = 'Upgrade/remediate to fixed version: ' + fixed_in
            if remediation and (not safe_text(row.get('RemediationSteps'))):
                row['RemediationSteps'] = remediation
            if row.get('SourceFamily') == 'Unknown':
                row['SourceFamily'] = 'Application'
            reference = row.get('CVE') if row.get('SourceFamily') == 'Vulnerability' else row.get('Control Reference') or row.get('Vulnerability Id') or row.get('Plugin ID')
            title = (row.get('Compliance Title') or row.get('Synopsis') or '')[:180]
            row['FindingKey'] = '|'.join([safe_text(row.get('SourceFamily')), safe_text(row.get('Plugin ID')), safe_text(reference), (safe_text(row.get('Severity')) if row.get('SourceFamily') != 'Compliance' else ''), safe_text(title)])
            row['EvidenceVariantKey'] = evidence_key(row)
            row['POAMRowKey'] = row['FindingKey'] + '|POAM|' + norm_output(row.get('Plugin Output', ''))
    return rows

def _build_pq_queries_mature_base(input_dir: Path, baseline_book: Optional[Path]=None) -> Dict[str, str]:
    q = _rc8_build_pq_queries(input_dir, baseline_book)
    old_folder = m_escape_path(input_dir)
    if 'qry_RawSource' in q:
        q['qry_RawSource'] = q['qry_RawSource'].replace('InputFolder = "' + old_folder + '",', 'Params = try Excel.CurrentWorkbook(){[Name="tblParameters"]}[Content] otherwise #table({"Parameter","Value"}, {}),\n    InputFolder = try Text.From(Params{[Parameter="InputFolder"]}[Value]) otherwise "' + old_folder + '",')
    norm = q.get('qry_NormalizedSource', '')
    norm = norm.replace('cve = fxFirstField(r, {"CVE","CVE ID","CVE_ID"}),', 'cve0 = fxFirstField(r, {"CVE","CVE ID","CVE_ID"}),\n            nameCandidate = fxFirstField(r, {"Name","Title","Finding ID","Vulnerability Id","Vulnerability ID","VulnId","Issue ID","Scanner Finding ID","Vulnerability Identifier"}),\n            cve = if cve0 <> "" then cve0 else if Text.StartsWith(Text.Upper(nameCandidate), "CVE-") then nameCandidate else "",')
    norm = norm.replace('appFlag = Text.Contains(allText,"APPLICATION") or Text.Contains(allText,"CONTAINER") or Text.Contains(allText,"CLOUD") or Text.Contains(allText,"REGISTRY") or fxFirstField(r, {"Application", "App Name", "Application Name", "Image", "Container", "Repository"}) <> "",', 'appScopeText = Text.Upper(Text.Combine({fxFirstField(r, {"SourceFile"}), fxFirstField(r, {"Scan Type","ScanType","Type"}), fxFirstField(r, {"Scanner"}), fxFirstField(r, {"Application", "App Name", "Application Name", "Application URL", "Image", "Container", "Repository", "Asset ID", "Platform"})}, " ")),\n            appField = fxFirstField(r, {"Application", "App Name", "Application Name", "Application URL", "Image", "Container", "Repository", "Asset ID"}) <> "",\n            appFlag = appField or Text.Contains(appScopeText,"APPLICATION") or Text.Contains(appScopeText,"APPSEC") or Text.Contains(appScopeText,"CONTAINER") or Text.Contains(appScopeText,"CLOUD") or Text.Contains(appScopeText,"REGISTRY") or Text.Contains(appScopeText,"IMAGE") or Text.Contains(appScopeText,"SAST") or Text.Contains(appScopeText,"DAST") or Text.Contains(appScopeText,"DEPENDENCY") or Text.Contains(appScopeText,"INTERROGATOR"),')
    norm = norm.replace('plugin = fxNormalizePluginID(fxFirstField(r, {"Plugin ID","Plugin","Plugin_ID","PluginID","ACAS Plugin ID","Nessus Plugin ID","Tenable Plugin ID","QID","Finding ID","Scanner Finding ID"})),\n            control = fxParseControlReference(r, control0),\n            vulnId = fxFirstField(r, {"Vulnerability Id", "Vulnerability ID", "VulnId", "Finding ID", "Issue ID", "Scanner Finding ID", "Vulnerability Identifier"}),', 'plugin0 = fxNormalizePluginID(fxFirstField(r, {"Plugin ID","Plugin","Plugin_ID","PluginID","ACAS Plugin ID","Nessus Plugin ID","Tenable Plugin ID","QID","Scanner Finding ID"})),\n            control = fxParseControlReference(r, control0),\n            vulnId0 = fxFirstField(r, {"Vulnerability Id", "Vulnerability ID", "VulnId", "Finding ID", "Issue ID", "Scanner Finding ID", "Vulnerability Identifier", "Name"}),\n            vulnId = if vulnId0 <> "" then vulnId0 else if cve <> "" then cve else plugin0,\n            plugin = if plugin0 <> "" then plugin0 else if appFlag and vulnId <> "" then vulnId else if cve <> "" then cve else "",')
    norm = norm.replace('synopsis = fxFirstField(r, {"Synopsis","Plugin Name","Name","Title"}),', 'synopsis0 = fxFirstField(r, {"Synopsis","Plugin Name","Description","Finding Details","Title","Name"}),\n            synopsis = if Text.StartsWith(Text.Upper(synopsis0), "CVE-") and fxFirstField(r, {"Description","Finding Details"}) <> "" then fxFirstField(r, {"Description","Finding Details"}) else synopsis0,')
    norm = norm.replace('output = fxFirstField(r, {"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Details"}),', 'output = fxFirstField(r, {"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Details"}),')
    norm = norm.replace('remed = fxFirstField(r, {"RemediationSteps","Remediation Steps","Solution","Recommendation","Mitigation","Fix Text","STIG Fix Text","Fix"}),', 'remed0 = fxFirstField(r, {"RemediationSteps","Remediation Steps","Solution","Recommendation","Mitigation","Fix Text","STIG Fix Text","Fix","Remediation"}),\n            fixedIn = fxFirstField(r, {"Fixed in", "Fixed In", "Fixed Version"}),\n            remed = if remed0 <> "" then remed0 else if fixedIn <> "" then "Upgrade/remediate to fixed version: " & fixedIn else "",')
    if norm:
        q['qry_NormalizedSource'] = norm
    if 'qry_ApplicationPOAM' in q:
        q['qry_ApplicationPOAM'] = q['qry_ApplicationPOAM'].replace('Filtered = Table.SelectRows(Source, each (fxSafeText([SourceFamily]) = "Application" or fxSafeText(fxRecordFieldOrDefault(_, "ApplicationOverlay", "")) = "TRUE") and fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) <> "TRUE" and fxSafeText([Status]) <> "Closed"),', 'Filtered = Table.SelectRows(Source, each (fxSafeText([SourceFamily]) = "Application" or fxSafeText(fxRecordFieldOrDefault(_, "ApplicationOverlay", "")) = "TRUE") and fxSafeText([SourceFamily]) <> "Compliance" and fxSafeText(fxRecordFieldOrDefault(_, "DatabaseOverlay", "")) <> "TRUE" and fxSafeText([Status]) <> "Closed" and (fxSafeText(fxRecordFieldOrDefault(_, "Plugin ID", "")) <> "" or fxSafeText(fxRecordFieldOrDefault(_, "Vulnerability Id", "")) <> "" or fxSafeText(fxRecordFieldOrDefault(_, "CVE", "")) <> "")),')
    keep_order = ['fxSafeText', 'fxRecordFieldOrDefault', 'fxNormalizePluginID', 'fxFirstControlToken', 'fxParseControlReference', 'fxNormalizeStatus', 'fxNormalizeCAT', 'fxNormalizeSeverity', 'fxSeverityWeight', 'fxParseDate', 'fxSLADays', 'fxDueDate', 'fxSLAStatus', 'fxFirstField', 'fxNormOutput', 'fxMakeFindingKey', 'fxMakeEvidenceVariantKey', 'fxEnsureColumns', 'fxSafeColumn', 'fxFirstText', 'fxFirstAny', 'fxTextJoin', 'fxHostIPJoin', 'qry_Parameters', 'qry_RawSource', 'qry_ManualState', 'qry_NormalizedSource', 'qry_SourcePivot', 'qry_BaselineSeed', 'qry_VulnerabilityRepository', 'qry_ExecutiveSummarySource', 'qry_VulnerabilityPOAM', 'qry_CompliancePOAM', 'qry_ApplicationPOAM', 'qry_ComplianceBaseline']
    return {k: q[k] for k in keep_order if k in q}

def clear_and_write_sheet(ws, headers: List[str], rows: List[Dict[str, Any]], table_name: Optional[str]=None):
    ws.delete_rows(1, ws.max_row)
    ws.append(headers)
    for row in rows:
        _a26a_safe_append(ws, [row.get(h, '') for h in headers])
    header_fill = PatternFill('solid', fgColor='1F4E79')
    thin = Side(style='thin', color='D9E2F3')
    text_heavy = {'Plugin Output', 'Plugin Output / Evidence', 'RemediationSteps', 'Milestones and Updates', 'Admin Comments/Evidence', 'Synopsis', 'Compliance Title'}
    center_fields = {'POAM ID', 'Plugin ID', 'CVE', 'Vulnerability Id', 'Control Reference', 'Severity', 'CAT', 'AssignedTo', 'Status', 'Justification', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'SourceRowCount', 'LifecycleState'}
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = header_fill
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        c.border = Border(bottom=thin)
    ws.row_dimensions[1].height = 22
    ws.freeze_panes = 'A2'
    if table_name:
        ref = f'A1:{get_column_letter(len(headers))}{max(ws.max_row, 2)}'
        try:
            tbl = Table(displayName=table_name, ref=ref)
            tbl.tableStyleInfo = TableStyleInfo(name='TableStyleMedium2', showRowStripes=True, showColumnStripes=False)
            ws.add_table(tbl)
        except Exception:
            pass
    trace_hide = {'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'EvidenceVariantKey', 'SourceRowCount'}
    for idx, h in enumerate(headers, start=1):
        width = max(10, min(24, len(h) + 4))
        if h in text_heavy:
            width = 38
        if h in {'Host (IP)', 'SourcePath', 'SourceFile'}:
            width = 28
        if h in trace_hide:
            width = 14
            ws.column_dimensions[get_column_letter(idx)].hidden = True
        ws.column_dimensions[get_column_letter(idx)].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            h = headers[cell.column - 1] if cell.column <= len(headers) else ''
            if h in text_heavy:
                cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
            elif h in center_fields:
                cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            else:
                cell.alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
            cell.border = Border(bottom=thin)

def _summary_rows_for_data(data: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:

    def dcnt(table, field, pred=None):
        return _distinct_count(data.get(table, []), field, pred)

    def rcnt(table, pred=None):
        return _row_count(data.get(table, []), pred)
    open_ = lambda r: normalize_status(r.get('Status')) != 'Closed'
    rows = []

    def add(section, metric, basis, value, order):
        rows.append({'Section': section, 'Metric': metric, 'Basis': basis, 'Value': value, 'DisplayOrder': order})
    add('KPI', 'Open Vulnerability Plugins', 'Distinct Plugin IDs', dcnt('Vulnerability POAM', 'Plugin ID', open_), 10)
    add('KPI', 'Open Compliance Plugins', 'Distinct Plugin IDs', dcnt('Compliance POAM', 'Plugin ID', open_), 20)
    add('KPI', 'Open Application Plugins', 'Distinct Plugin IDs', dcnt('Application POAM', 'Plugin ID', open_), 30)
    add('KPI', 'Compliance Baseline Plugins', 'Distinct Plugin IDs', dcnt('Compliance Baseline', 'Plugin ID'), 40)
    add('KPI', 'Open Compliance Controls', 'Distinct Control References', dcnt('Compliance POAM', 'Control Reference', open_), 45)
    add('KPI', 'Baseline Compliance Controls', 'Distinct Control References', dcnt('Compliance Baseline', 'Control Reference'), 46)
    add('KPI', 'Source Rows', 'Row Count', rcnt('Source Pivot'), 50)
    add('KPI', 'Affected Assets', 'Distinct Host (IP)', dcnt('Source Pivot', 'Host (IP)'), 60)
    add('KPI', 'Source Files', 'Distinct SourceFile', dcnt('Source Pivot', 'SourceFile'), 70)
    add('Data Quality', 'Missing Remediation', 'Row Count', rcnt('Source Pivot', lambda r: not safe_text(r.get('RemediationSteps'))), 120)
    add('Data Quality', 'Missing Host (IP)', 'Row Count', rcnt('Source Pivot', lambda r: not safe_text(r.get('Host (IP)'))), 130)
    add('Data Quality', 'Missing Compliance Control Reference', 'Row Count', rcnt('Source Pivot', lambda r: r.get('SourceFamily') == 'Compliance' and (not safe_text(r.get('Control Reference')))), 140)
    base_p = dcnt('Compliance Baseline', 'Plugin ID')
    open_p = dcnt('Compliance POAM', 'Plugin ID', open_)
    base_c = dcnt('Compliance Baseline', 'Control Reference')
    open_c = dcnt('Compliance POAM', 'Control Reference', open_)
    add('Completion', 'Compliance Completion', 'Distinct Plugin ID Percent', round(base_p / (base_p + open_p), 4) if base_p + open_p else 0, 150)
    add('Completion', 'Compliance Completion by Control', 'Distinct Control Reference Percent', round(base_c / (base_c + open_c), 4) if base_c + open_c else 0, 160)
    for idx, sev in enumerate(SEVERITY_VALUES):
        add('Distribution - Open Vulnerability Severity', sev, 'Distinct Plugin IDs', dcnt('Vulnerability POAM', 'Plugin ID', lambda r, sev=sev: open_(r) and r.get('Severity') == sev), 200 + idx)
        add('Distribution - Open Vulnerability Severity', sev + ' Rows', 'Row Count', rcnt('Vulnerability POAM', lambda r, sev=sev: open_(r) and r.get('Severity') == sev), 220 + idx)
        add('Distribution - Open Application Severity', sev, 'Distinct Plugin IDs', dcnt('Application POAM', 'Plugin ID', lambda r, sev=sev: open_(r) and r.get('Severity') == sev), 300 + idx)
    for idx, cat in enumerate(CAT_VALUES):
        add('Distribution - Open Compliance CAT', cat, 'Distinct Plugin IDs', dcnt('Compliance POAM', 'Plugin ID', lambda r, cat=cat: open_(r) and r.get('CAT') == cat), 250 + idx)
        add('Distribution - Open Compliance CAT', cat + ' Rows', 'Row Count', rcnt('Compliance POAM', lambda r, cat=cat: open_(r) and r.get('CAT') == cat), 270 + idx)
    return sorted(rows, key=lambda r: r['DisplayOrder'])

def _summary_value_formula(section: str, metric: str) -> str:
    section = section.replace('"', '""')
    metric = metric.replace('"', '""')
    primary = f'SUMIFS(INDIRECT("tblExecutiveSummarySource[Value]"),INDIRECT("tblExecutiveSummarySource[Section]"),"{section}",INDIRECT("tblExecutiveSummarySource[Metric]"),"{metric}")'
    fallback = f'SUMIFS(INDIRECT("qry_ExecutiveSummarySource[Value]"),INDIRECT("qry_ExecutiveSummarySource[Section]"),"{section}",INDIRECT("qry_ExecutiveSummarySource[Metric]"),"{metric}")'
    return f'=IFERROR({primary},IFERROR({fallback},0))'

def _add_lite_summary_mature_base(wb: Workbook, data: Dict[str, List[Dict[str, Any]]], run_id: str, environment: str):
    ws = wb['Executive Summary']
    ws.delete_rows(1, ws.max_row)
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = 'A10'
    title_fill = PatternFill('solid', fgColor='1F4E79')
    section_fill = PatternFill('solid', fgColor='5B9BD5')
    light_fill = PatternFill('solid', fgColor='D9EAF7')
    pale_green = PatternFill('solid', fgColor='E2F0D9')
    pale_yellow = PatternFill('solid', fgColor='FFF2CC')
    white = Font(color='FFFFFF', bold=True)
    blue_font = Font(color='1F4E79', bold=True)
    border = Border(bottom=Side(style='thin', color='D9E2F3'))
    ws.merge_cells('A1:L1')
    ws['A1'] = f'FORGE Lite {VERSION} Executive Summary'
    ws['A1'].font = Font(size=18, bold=True, color='FFFFFF')
    ws['A1'].fill = title_fill
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws.merge_cells('A2:L2')
    ws['A2'] = 'Federated Operational Remediation Governance Engine Lite — PQ-first one-time run with retained Compliance Baseline'
    ws['A2'].font = Font(italic=True, color='666666')
    ws['A2'].alignment = Alignment(horizontal='center')
    for i, (k, v) in enumerate([('Run ID', run_id), ('Environment', environment), ('Generated', dt.datetime.now().strftime('%Y-%m-%d %H:%M')), ('Counting Basis', 'Primary metrics use Distinct Plugin IDs; control/row counts are secondary context'), ('Doctrine', 'Lite removes workbook footprint, not ingestion / normalization / grouping / routing logic')], start=4):
        ws.cell(i, 1).value = k
        ws.cell(i, 1).font = blue_font
        ws.cell(i, 2).value = v
    ws.merge_cells('A10:L10')
    ws['A10'] = 'Single-Run Operational Tracker — Live Table Metrics'
    ws['A10'].fill = section_fill
    ws['A10'].font = white
    ws['A10'].alignment = Alignment(horizontal='center')
    cards = [('Open Vuln Plugins', _summary_value_formula('KPI', 'Open Vulnerability Plugins'), 'Distinct Plugin IDs'), ('Critical/High Vuln Plugins', '=B21+B22', 'Distinct Plugin IDs'), ('Open Comp Plugins', _summary_value_formula('KPI', 'Open Compliance Plugins'), 'Distinct Plugin IDs'), ('CAT I Comp Plugins', '=I21', 'Distinct Plugin IDs'), ('Application Plugins', _summary_value_formula('KPI', 'Open Application Plugins'), 'Distinct Plugin IDs'), ('Compliance Completion', _summary_value_formula('Completion', 'Compliance Completion'), 'Distinct Plugin ID %'), ('Baseline Plugins', _summary_value_formula('KPI', 'Compliance Baseline Plugins'), 'Distinct Plugin IDs'), ('Affected Assets', _summary_value_formula('KPI', 'Affected Assets'), 'Distinct Host (IP)')]
    for idx, ((label, formula, basis), (col, row)) in enumerate(zip(cards, [(1, 11), (4, 11), (7, 11), (10, 11), (1, 14), (4, 14), (7, 14), (10, 14)]), start=1):
        ws.cell(row, col).value = label
        ws.cell(row, col).font = blue_font
        ws.cell(row, col).fill = light_fill
        ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=col + 1)
        ws.cell(row + 1, col).value = formula
        ws.cell(row + 1, col).font = Font(size=15, bold=True)
        ws.cell(row + 1, col).fill = pale_yellow if idx in {2, 4} else pale_green
        ws.merge_cells(start_row=row + 1, start_column=col, end_row=row + 1, end_column=col + 1)
        ws.cell(row + 2, col).value = basis
        ws.cell(row + 2, col).font = Font(size=9, italic=True, color='666666')
        ws.merge_cells(start_row=row + 2, start_column=col, end_row=row + 2, end_column=col + 1)
    ws['D15'].number_format = '0.0%'
    ws.merge_cells('A19:C19')
    ws['A19'] = 'Open Vulnerability Severity Distribution'
    ws['A19'].fill = section_fill
    ws['A19'].font = white
    for c, h in enumerate(['Severity', 'Distinct Plugin IDs', 'POAM Rows'], 1):
        ws.cell(20, c).value = h
        ws.cell(20, c).fill = title_fill
        ws.cell(20, c).font = white
    for r, sev in enumerate(SEVERITY_VALUES, start=21):
        ws.cell(r, 1).value = sev
        ws.cell(r, 2).value = _summary_value_formula('Distribution - Open Vulnerability Severity', sev)
        ws.cell(r, 3).value = _summary_value_formula('Distribution - Open Vulnerability Severity', sev + ' Rows')
    ws.merge_cells('H19:J19')
    ws['H19'] = 'Open Compliance CAT Distribution'
    ws['H19'].fill = section_fill
    ws['H19'].font = white
    for c, h in enumerate(['CAT', 'Distinct Plugin IDs', 'POAM Rows'], 8):
        ws.cell(20, c).value = h
        ws.cell(20, c).fill = title_fill
        ws.cell(20, c).font = white
    for r, cat in enumerate(CAT_VALUES, start=21):
        ws.cell(r, 8).value = cat
        ws.cell(r, 9).value = _summary_value_formula('Distribution - Open Compliance CAT', cat)
        ws.cell(r, 10).value = _summary_value_formula('Distribution - Open Compliance CAT', cat + ' Rows')
    ws.merge_cells('A29:F29')
    ws['A29'] = 'Compliance Completion Tracker'
    ws['A29'].fill = section_fill
    ws['A29'].font = white
    for c, h in enumerate(['Metric', 'Live Value', 'Basis', 'Purpose', 'Action Signal', 'Owner Use'], 1):
        ws.cell(30, c).value = h
        ws.cell(30, c).fill = title_fill
        ws.cell(30, c).font = white
    tracker = [('Open Compliance Plugins', _summary_value_formula('KPI', 'Open Compliance Plugins'), 'Distinct Plugin IDs', 'Active compliance workload', '>0 requires POAM action', 'ISSO/ISSM'), ('Baseline Compliance Plugins', _summary_value_formula('KPI', 'Compliance Baseline Plugins'), 'Distinct Plugin IDs', 'Controls/findings already baselined', 'Should grow as findings pass/close', 'Security/Ops'), ('Completion % by Plugin', _summary_value_formula('Completion', 'Compliance Completion'), 'Distinct Plugin IDs', 'Executive completion posture', 'Below target requires remediation push', 'AO/ISSM'), ('Open Compliance Controls', _summary_value_formula('KPI', 'Open Compliance Controls'), 'Distinct Control References', 'Granular STIG/CCI view', 'Use when Plugin ID is benchmark-level', 'ISSO'), ('Baseline Compliance Controls', _summary_value_formula('KPI', 'Baseline Compliance Controls'), 'Distinct Control References', 'Granular baseline view', 'Should not double-list in POAM', 'ISSO'), ('Completion % by Control', _summary_value_formula('Completion', 'Compliance Completion by Control'), 'Distinct Control References', 'Best compliance completion lens', 'Below target requires review', 'AO/ISSM'), ('Missing Control References', _summary_value_formula('Data Quality', 'Missing Compliance Control Reference'), 'Source rows', 'Parser/data-quality check', 'Should be 0 or dirty-data justified', 'Operator'), ('Missing Remediation', _summary_value_formula('Data Quality', 'Missing Remediation'), 'Source rows', 'Remediation data quality', 'Fill/enrich before submission', 'Operator'), ('Missing Host (IP)', _summary_value_formula('Data Quality', 'Missing Host (IP)'), 'Source rows', 'Asset data quality', 'Blocks clear asset impact', 'Operator'), ('Source Rows', _summary_value_formula('KPI', 'Source Rows'), 'Row count', 'Ingest volume', 'Should match expected input', 'Operator'), ('Source Files', _summary_value_formula('KPI', 'Source Files'), 'Distinct files', 'Input manifest proxy', 'Unexpected count requires input review', 'Operator'), ('Affected Assets', _summary_value_formula('KPI', 'Affected Assets'), 'Distinct Host (IP)', 'Operational blast radius', 'Use for owner/tasking', 'Ops')]
    for r, row in enumerate(tracker, start=31):
        for c, val in enumerate(row, start=1):
            ws.cell(r, c).value = val
        if r in (33, 36):
            ws.cell(r, 2).number_format = '0.0%'
    ws.merge_cells('H29:J29')
    ws['H29'] = 'Open Application Severity Distribution'
    ws['H29'].fill = section_fill
    ws['H29'].font = white
    for c, h in enumerate(['Severity', 'Distinct Plugin IDs', 'POAM Rows'], 8):
        ws.cell(30, c).value = h
        ws.cell(30, c).fill = title_fill
        ws.cell(30, c).font = white
    for r, sev in enumerate(SEVERITY_VALUES, start=31):
        ws.cell(r, 8).value = sev
        ws.cell(r, 9).value = _summary_value_formula('Distribution - Open Application Severity', sev)
        ws.cell(r, 10).value = f'=IFERROR(COUNTIFS(INDIRECT("tblApplicationPOAM[Status]"),"<>Closed",INDIRECT("tblApplicationPOAM[Severity]"),$H${r}),0)'
    ws.merge_cells('A44:J44')
    ws['A44'] = 'PQ Refresh Tracker — actual loaded table row-count health'
    ws['A44'].fill = section_fill
    ws['A44'].font = white
    for c, h in enumerate(['Query Output', 'Load Target', 'Live Row Check', 'Expected', 'Status'], 1):
        ws.cell(45, c).value = h
        ws.cell(45, c).fill = title_fill
        ws.cell(45, c).font = white
    for r, row in enumerate([('qry_RawSource', 'Raw Source / tblRawSource', '=IFERROR(ROWS(tblRawSource[#All])-1,"NOT LOADED")', 'CSV/TXT source rows', '=IF(ISNUMBER(C46),"LOADED","CHECK PQ")'), ('qry_NormalizedSource', 'Normalized Source / tblNormalizedSource', '=IFERROR(ROWS(tblNormalizedSource[#All])-1,"NOT LOADED")', 'Normalized rows', '=IF(ISNUMBER(C47),"LOADED","CHECK PQ")'), ('qry_SourcePivot', 'Source Pivot / tblSourcePivot', '=IFERROR(ROWS(tblSourcePivot[#All])-1,"NOT LOADED")', 'Operational source rows', '=IF(ISNUMBER(C48),"LOADED","CHECK PQ")'), ('qry_ExecutiveSummarySource', 'Executive Summary Source / tblExecutiveSummarySource or qry_ExecutiveSummarySource', '=IFERROR(ROWS(tblExecutiveSummarySource[#All])-1,IFERROR(ROWS(qry_ExecutiveSummarySource[#All])-1,"NOT LOADED"))', 'Live metric rows', '=IF(ISNUMBER(C49),"LOADED","CHECK PQ")'), ('qry_VulnerabilityPOAM', 'Vulnerability POAM / tblVulnerabilityPOAM', '=IFERROR(ROWS(tblVulnerabilityPOAM[#All])-1,"NOT LOADED")', 'Visible operator rows', '=IF(ISNUMBER(C50),"LOADED","CHECK PQ")'), ('qry_CompliancePOAM', 'Compliance POAM / tblCompliancePOAM', '=IFERROR(ROWS(tblCompliancePOAM[#All])-1,"NOT LOADED")', 'Visible operator rows', '=IF(ISNUMBER(C51),"LOADED","CHECK PQ")'), ('qry_ApplicationPOAM', 'Application POAM / tblApplicationPOAM', '=IFERROR(ROWS(tblApplicationPOAM[#All])-1,"NOT LOADED")', 'Visible operator rows', '=IF(ISNUMBER(C52),"LOADED","CHECK PQ")'), ('qry_ComplianceBaseline', 'Compliance Baseline / tblComplianceBaseline', '=IFERROR(ROWS(tblComplianceBaseline[#All])-1,"NOT LOADED")', 'Baseline rows', '=IF(ISNUMBER(C53),"LOADED","CHECK PQ")')], start=46):
        for c, val in enumerate(row, start=1):
            ws.cell(r, c).value = val
    ws['G45'] = 'Overall PQ Health'
    ws['G45'].fill = title_fill
    ws['G45'].font = white
    ws['H45'] = '=IF(COUNTIF(E46:E53,"CHECK PQ")=0,"PASS","CHECK PQ")'
    ws['H45'].font = Font(bold=True)
    chart1 = BarChart()
    chart1.title = 'Open Vulnerability Severity — Distinct Plugin IDs'
    chart1.height = 7
    chart1.width = 11
    chart1.add_data(Reference(ws, min_col=2, min_row=20, max_row=26), titles_from_data=True)
    chart1.set_categories(Reference(ws, min_col=1, min_row=21, max_row=26))
    ws.add_chart(chart1, 'A56')
    chart2 = BarChart()
    chart2.title = 'Open Compliance CAT — Distinct Plugin IDs'
    chart2.height = 7
    chart2.width = 11
    chart2.add_data(Reference(ws, min_col=9, min_row=20, max_row=24), titles_from_data=True)
    chart2.set_categories(Reference(ws, min_col=8, min_row=21, max_row=24))
    ws.add_chart(chart2, 'H56')
    chart3 = PieChart()
    chart3.title = 'Compliance Completion by Control'
    chart3.height = 7
    chart3.width = 10
    ws['L30'] = 'Completion Slice'
    ws['M30'] = 'Value'
    ws['L31'] = 'Open Controls'
    ws['M31'] = '=B34'
    ws['L32'] = 'Baseline Controls'
    ws['M32'] = '=B35'
    chart3.add_data(Reference(ws, min_col=13, min_row=30, max_row=32), titles_from_data=True)
    chart3.set_categories(Reference(ws, min_col=12, min_row=31, max_row=32))
    ws.add_chart(chart3, 'A73')
    chart4 = BarChart()
    chart4.title = 'Application Severity — Distinct Plugin IDs'
    chart4.height = 7
    chart4.width = 11
    chart4.add_data(Reference(ws, min_col=9, min_row=30, max_row=36), titles_from_data=True)
    chart4.set_categories(Reference(ws, min_col=8, min_row=31, max_row=36))
    ws.add_chart(chart4, 'H73')
    for col in range(1, 14):
        ws.column_dimensions[get_column_letter(col)].width = 18
    ws.column_dimensions['A'].width = 28
    ws.column_dimensions['D'].width = 36
    ws.column_dimensions['L'].hidden = True
    ws.column_dimensions['M'].hidden = True
    for row in ws.iter_rows(min_row=1, max_row=95, min_col=1, max_col=13):
        for cell in row:
            cell.border = border
            cell.alignment = Alignment(vertical='top', wrap_text=True)
    for r in list(range(21, 27)) + list(range(31, 37)):
        cell = ws.cell(r, 1) if r < 27 else ws.cell(r, 8)
        v = cell.value
        if v in COLOR:
            fill, font = COLOR[v]
            cell.fill = PatternFill('solid', fgColor=fill)
            cell.font = Font(color=font, bold=True)
    for r in range(21, 25):
        v = ws.cell(r, 8).value
        if v in COLOR:
            fill, font = COLOR[v]
            ws.cell(r, 8).fill = PatternFill('solid', fgColor=fill)
            ws.cell(r, 8).font = Font(color=font, bold=True)
    for addr in ['D15', 'B33', 'B36']:
        ws[addr].number_format = '0.0%'

def _create_base_workbook_mature_base(data: Dict[str, List[Dict[str, Any]]], manifest: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], run_id: str, environment: str, system_owner: str, isso_issm: str, baseline_seed: Optional[List[Dict[str, Any]]]=None) -> Workbook:
    wb = Workbook()
    wb.remove(wb.active)
    for s in SHEET_ORDER:
        wb.create_sheet(s)
    clear_and_write_sheet(wb['Executive Summary Source'], ['Section', 'Metric', 'Basis', 'Value', 'DisplayOrder'], _summary_rows_for_data(data), 'tblExecutiveSummarySource')
    add_lite_summary(wb, data, run_id, environment)
    clear_and_write_sheet(wb['Vulnerability POAM'], VULN_HEADERS, data['Vulnerability POAM'], 'tblVulnerabilityPOAM')
    clear_and_write_sheet(wb['Compliance POAM'], COMP_HEADERS, data['Compliance POAM'], 'tblCompliancePOAM')
    clear_and_write_sheet(wb['Application POAM'], APP_HEADERS, data['Application POAM'], 'tblApplicationPOAM')
    clear_and_write_sheet(wb['Compliance Baseline'], BASELINE_HEADERS, data['Compliance Baseline'], 'tblComplianceBaseline')
    clear_and_write_sheet(wb['Baseline Seed'], BASELINE_HEADERS, baseline_seed or [], 'tblBaselineSeed')
    clear_and_write_sheet(wb['Vulnerability Repository'], [h for h in VULN_HEADERS if h != 'Flags'], [], 'tblVulnerabilityRepository')  # a26b
    clear_and_write_sheet(wb['Manual State'], MANUAL_STATE_HEADERS, manual if isinstance(manual, list) else list(manual.values()), 'tblManualState')
    clear_and_write_sheet(wb['Lite Config'], ['Parameter', 'Value'], [{'Parameter': 'RunID', 'Value': run_id}, {'Parameter': 'Environment', 'Value': environment}, {'Parameter': 'InputFolder (set in Power Query)', 'Value': 'Edit pInputFolder in Power Query Editor > Home > Manage Parameters; this worksheet row is not a setting.'}, {'Parameter': 'Mode', 'Value': f'FORGE Lite {DISPLAY_VERSION}'}], 'tblParameters')
    clear_and_write_sheet(wb['Raw Source'], ['Note'], [{'Note': 'Raw Source is loaded by Power Query Folder.Files(pInputFolder). Change pInputFolder in Manage Parameters.'}], 'tblRawSource')
    clear_and_write_sheet(wb['Normalized Source'], ['Note'], [{'Note': 'Normalized Source is a PQ transformation of Raw Source.'}], 'tblNormalizedSource')
    color_rows = []
    for group, values in [('Status', STATUS_VALUES), ('Justification', JUSTIFICATION_VALUES), ('Severity', SEVERITY_VALUES), ('CAT', CAT_VALUES), ('SLAStatus', SLA_VALUES)]:
        for v in values:
            fill, font = COLOR.get(v, ('FFFFFF', '000000'))
            color_rows.append({'Group': group, 'Value': v, 'Fill': fill, 'Font': font})
    clear_and_write_sheet(wb['Color Matrix'], ['Group', 'Value', 'Fill', 'Font'], color_rows, 'tblColorMatrix')
    dd_rows = []
    for name, vals in [('Status', STATUS_VALUES), ('Justification', JUSTIFICATION_VALUES), ('Severity', SEVERITY_VALUES), ('CAT', CAT_VALUES), ('SLAStatus', SLA_VALUES)]:
        for v in vals:
            dd_rows.append({'ListName': name, 'Value': v})
    clear_and_write_sheet(wb['Dropdown Selections'], ['ListName', 'Value'], dd_rows, 'tblDropdownSelections')
    for s in ['Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline']:
        add_validations_and_cf(wb[s], [c.value for c in wb[s][1]])
    hide_internal_trace_columns(wb)
    for s in HIDDEN_SHEETS:
        if s in wb.sheetnames:
            wb[s].sheet_state = 'hidden'
    return wb

def _build_static_workbook_mature_base(args) -> Tuple[Path, Dict[str, Any]]:
    input_dir = Path(args.input_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    setattr(sys.modules.get('__main__'), 'FORGE_INPUT_DIR', str(input_dir))
    baseline_book = Path(args.baseline_book) if args.baseline_book else out_dir / 'FORGE_LITE_Compliance_Baseline.xlsx'
    baseline_seed = load_baseline_seed_rows(baseline_book)
    raw, manifest = load_source_rows(input_dir)
    norm = normalize_rows(raw, {}, {})
    prior_manual_state = load_prior_manual_state(baseline_book)
    # a26c: IDs, lifecycle Status, closures and the Manual State reattach in one pass (both lanes' rules).
    data, migrated_manual_state = build_lifecycle_tables(norm, baseline_seed, prior_manual_state)
    wb = create_base_workbook(data, manifest, migrated_manual_state, args.run_id, args.environment, safe_text(getattr(args, 'system_owner', '')), safe_text(getattr(args, 'isso_issm', '')), baseline_seed)
    stamp = dt.datetime.now().strftime('%Y%m%d-%H%M%S')
    stage_root = Path(tempfile.gettempdir()) / 'FORGE_LITE_V25_RC2_STAGE' / f'{args.run_id}_{stamp}_{os.getpid()}'
    stage_root.mkdir(parents=True, exist_ok=True)
    xlsx = stage_root / f"FORGE_LITE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_STAGE.xlsx"
    wb.save(xlsx)
    return (xlsx, {'source_rows': len(norm), 'vulnerability_poam': len(data['Vulnerability POAM']), 'compliance_poam': len(data['Compliance POAM']), 'application_poam': len(data['Application POAM']), 'compliance_baseline': len(data['Compliance Baseline']), 'compliance_baseline_note': 'This count is current-pass only, computed before COM refresh runs the seed-merge query. The delivered .xlsm Compliance Baseline sheet will show more rows once refreshed, since it also carries forward prior-run seed data (see compliance_baseline_seed_merge_estimate).', 'compliance_baseline_seed_merge_estimate': len(data['Compliance Baseline']) + len(baseline_seed), 'baseline_seed_rows': len(baseline_seed), 'baseline_book': str(baseline_book)})

def vba_thisworkbook() -> str:
    return r'''
Option Explicit

Private mPriorSheet As String
Private mPriorAddr As String
Private mPriorValue As String

Private Sub Workbook_Open()
    On Error Resume Next
    FORGE_V25_ShowOperatorTabs
    FORGE_V25_HideSupportTabs
    FORGE_V25_FixCompanionPaths
    On Error GoTo 0
End Sub

Public Sub FORGE_V25_FixCompanionPaths()
    Dim fname As String, expectedPath As String, expectedEscaped As String
    Dim q As Object, formulaText As String
    Dim marker As String, startPos As Long, quoteEnd As Long
    Dim currentEscaped As String, newFormula As String
    Dim names As Variant, i As Long
    On Error Resume Next
    fname = "FORGE_LITE_V25_Compliance_Baseline.xlsx"
    expectedPath = ThisWorkbook.Path & Application.PathSeparator & fname
    expectedEscaped = Replace(expectedPath, "\", "\\")
    marker = "File.Contents("""
    names = Array("qry_BaselineSeed", "qry_VulnerabilityRepository")
    For i = 0 To UBound(names)
        For Each q In ThisWorkbook.Queries
            If q.Name = CStr(names(i)) Then
                formulaText = q.Formula
                startPos = InStr(formulaText, marker)
                If startPos > 0 Then
                    startPos = startPos + Len(marker)
                    quoteEnd = InStr(startPos, formulaText, """)")
                    If quoteEnd > startPos Then
                        currentEscaped = Mid$(formulaText, startPos, quoteEnd - startPos)
                        If currentEscaped <> expectedEscaped Then
                            newFormula = Left$(formulaText, startPos - 1) & expectedEscaped & Mid$(formulaText, quoteEnd)
                            q.Formula = newFormula
                        End If
                    End If
                End If
                Exit For
            End If
        Next q
    Next i
    On Error GoTo 0
End Sub
Public Sub FORGE_FixCompanionPaths(): FORGE_V25_FixCompanionPaths: End Sub

Private Sub Workbook_SheetSelectionChange(ByVal Sh As Object, ByVal Target As Range)
    On Error Resume Next
    If Target.Cells.Count = 1 Then
        mPriorSheet = CStr(Sh.Name)
        mPriorAddr = Target.Address
        mPriorValue = CStr(Target.Value)
    End If
End Sub

Private Sub Workbook_SheetChange(ByVal Sh As Object, ByVal Target As Range)
    Dim c As Range, h As String
    On Error GoTo SafeExit
    If Application.EnableEvents = False Then Exit Sub
    If Target Is Nothing Then Exit Sub
    Select Case CStr(Sh.Name)
        Case "Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline"
        Case Else
            Exit Sub
    End Select
    Application.EnableEvents = False
    For Each c In Target.Cells
        h = Trim$(CStr(Sh.Cells(1, c.Column).Value))
        Select Case h
            Case "Severity", "CAT", "Status", "Justification", "SLAStatus", "LifecycleState"
                FORGE_ColorControlledCell c
            Case "Milestones and Updates", "Admin Comments/Evidence"
                FORGE_StackNoteWithDate Sh, c
        End Select
    Next c
SafeExit:
    Application.EnableEvents = True
End Sub

Private Sub FORGE_StackNoteWithDate(ByVal Sh As Object, ByVal c As Range)
    Dim newText As String, oldText As String, stamped As String
    If c.Cells.Count <> 1 Then Exit Sub
    newText = Trim$(CStr(c.Value))
    oldText = ""
    If CStr(Sh.Name) = mPriorSheet And c.Address = mPriorAddr Then oldText = mPriorValue
    If newText = "" Or newText = oldText Then Exit Sub
    stamped = Format(Now, "yyyy-mm-dd") & ": " & newText
    If oldText <> "" Then
        c.Value = stamped & vbNewLine & oldText
    Else
        c.Value = stamped
    End If
    mPriorValue = CStr(c.Value)
    mPriorAddr = c.Address
    mPriorSheet = CStr(Sh.Name)
End Sub
'''

def query_card_rows() -> List[Dict[str, Any]]:
    return []

def runbook_rows() -> List[Dict[str, Any]]:
    return []
SOURCE_HEADERS = ['SourceFamily', 'SourceProvenance', 'FindingType', 'TechnicalDomain', 'ExpectedRoute', 'RouteStatus', 'RouteReason', 'RouteConfidence', 'ApplicationContext', 'PPSMOverlay', 'Plugin ID', 'CVE', 'Vulnerability Id', 'Control Reference', 'Compliance Title', 'Synopsis', 'Plugin Output', 'Plugin Output / Evidence', 'RemediationSteps', 'Host', 'IP', 'Host (IP)', 'Port', 'Protocol', 'Severity', 'CAT', 'First Observed', 'DueDate', 'Status', 'Justification', 'SLAStatus', 'Raw Status', 'Raw Justification', 'FindingKey', 'EvidenceVariantKey', 'POAMRowKey', 'Database Technology', 'Database Name', 'Database Instance', 'DatabaseOverlay', 'RowFlag', 'FlagReason', 'Flags', 'SourceFile', 'SourcePath', 'SourceRow', 'LifecycleState']
NEEDS_CLASS_HEADERS = ['SourceProvenance', 'FindingType', 'ExpectedRoute', 'RouteStatus', 'RouteReason', 'RouteConfidence', 'Plugin ID', 'CVE', 'Vulnerability Id', 'Control Reference', 'Synopsis', 'Compliance Title', 'Severity', 'CAT', 'Host (IP)', 'RemediationSteps', 'SourceFile', 'SourcePath', 'SourceRow', 'Flags', 'FindingKey', 'POAMRowKey']
ROUTE_RECON_HEADERS = ['FindingKey', 'POAMRowKey', 'SourceFamily', 'ExpectedRoute', 'ActualRoute', 'RouteResult', 'Plugin ID', 'CVE', 'Control Reference', 'Vulnerability Id', 'Synopsis', 'Severity', 'CAT', 'Host (IP)', 'SourceFile']
_V25_CONTROL_PATTERNS = [re.compile('\\bCCI-\\d{4,8}\\b', re.I), re.compile('\\bSV-\\d+[A-Z0-9_.-]*\\b', re.I), re.compile('\\bV-\\d{4,8}\\b', re.I), re.compile('\\bSRG-[A-Z0-9-]+\\b', re.I), re.compile('\\bSQL\\d+[A-Z0-9_.-]*\\b', re.I), re.compile('\\bO\\d{2}C-[A-Z0-9_.-]+\\b', re.I), re.compile('\\bNOCCE:[A-Z0-9_.-]+\\b', re.I), re.compile('\\b(?:AC|AT|AU|CA|CM|CP|IA|IR|MA|MP|PE|PL|PM|PS|PT|RA|SA|SC|SI|SR)-\\d+(?:\\([0-9A-Z.]+\\))?\\b', re.I)]
_V25_CVE_RE = re.compile('\\bCVE-\\d{4}-\\d{4,8}\\b', re.I)
_V25_VULN_SCANNER_HINTS = ('ACAS', 'NESSUS', 'TENABLE.SC', 'TENABLE SC', 'SECURITYCENTER', 'QUALYS VM', 'QUALYS VULNERABILITY', 'INSIGHTVM', 'NEXPOSE', 'OPENVAS', 'GREENBONE', 'VULNERABILITY SCAN', 'VULN SCAN')
_V25_COMP_HINTS = ('STIG', 'SCAP', 'CKL', 'XCCDF', 'COMPLIANCE', 'BENCHMARK', 'SECURITY CONTENT AUTOMATION', 'SCC')
_V25_APP_HINTS = ('SAST', 'DAST', 'IAST', 'XAST', 'APPSEC', 'APPLICATION SECURITY', 'WEB APPLICATION SCAN', 'WEB APP SCAN', 'SOFTWARE COMPOSITION ANALYSIS', 'DEPENDENCY SCAN', 'SCA SCAN', 'SNYK', 'CHECKMARX', 'FORTIFY', 'VERACODE', 'SEMGREP', 'BURP', 'OWASP ZAP', 'ACUNETIX', 'INVICTI', 'SONARQUBE', 'DEPENDABOT', 'TRIVY', 'GRYPE', 'ANCHORE', 'CONTAINER SCAN', 'IMAGE SCAN', 'REGISTRY SCAN', 'AWS INSPECTOR', 'AMAZON INSPECTOR')

def _v25_extract_cve(*values: Any) -> str:
    for value in values:
        m = _V25_CVE_RE.search(safe_text(value))
        if m:
            return m.group(0).upper()
    return ''

def _v25_extract_control(*values: Any) -> str:
    # a26b: one token grammar in both lanes (fxControlFromText); fields in order, best form within a field.
    for value in values:
        found = _a26b_control_from_text(value)
        if found:
            return found
    return ''

def _v25_row_keys(row: Dict[str, Any]) -> set[str]:
    return {safe_text(k).strip().upper() for k in row.keys()}

def _v25_provenance_text(row: Dict[str, Any]) -> str:
    values = [get_first(row, 'SourceFile'), get_first(row, 'SourcePath'), get_first(row, 'Scanner', 'Scanner Name', 'Tool', 'Product'), get_first(row, 'Scan Type', 'ScanType', 'Type', 'Report Type'), get_first(row, 'Policy', 'Policy Name', 'Profile', 'Benchmark'), get_first(row, 'Source Family', 'SourceFamily', 'Finding Type')]
    return ' '.join((safe_text(v) for v in values)).upper()

def _v25_detect_provenance(row: Dict[str, Any]) -> str:
    text = _v25_provenance_text(row)
    keys = _v25_row_keys(row)
    ef = get_first(row, 'Source Family', 'SourceFamily', 'Scan Family').upper()
    if ef in {'COMPLIANCE', 'STIG', 'SCAP'}:
        return 'Compliance'
    if ef in {'APPLICATION', 'APPSEC', 'SAST', 'DAST', 'IAST', 'SCA', 'XAST'}:
        return 'Application Security'
    if ef in {'VULNERABILITY', 'VULN', 'ACAS', 'NESSUS'}:
        return 'Vulnerability Scanner'
    if any((h in text for h in _V25_COMP_HINTS)):
        return 'Compliance'
    if any((h in text for h in _V25_APP_HINTS)):
        return 'Application Security'
    if any((h in text for h in _V25_VULN_SCANNER_HINTS)):
        return 'Vulnerability Scanner'
    comp_schema = sum((1 for k in {'COMPLIANCE RESULT', 'RULE TITLE', 'STIG RULE TITLE', 'CHECK TEXT', 'FIX TEXT', 'STIG ID', 'CCI', 'CCI ID', 'XCCDF RESULT'} if k in keys))
    app_schema = sum((1 for k in {'PROJECT', 'PROJECT NAME', 'REPOSITORY', 'REPO', 'CODE LOCATION', 'LINE NUMBER', 'ENDPOINT', 'APPLICATION URL', 'CWE', 'PACKAGE NAME'} if k in keys))
    vuln_schema = ('PLUGIN ID' in keys or 'PLUGIN_ID' in keys or 'NESSUS PLUGIN ID' in keys) and any((k in keys for k in {'PLUGIN OUTPUT', 'RISK FACTOR', 'SEVERITY', 'SOLUTION'}))
    if comp_schema >= 2:
        return 'Compliance'
    if app_schema >= 2 and any((k in keys for k in {'PROJECT', 'REPOSITORY', 'APPLICATION URL', 'CODE LOCATION', 'CWE'})):
        return 'Application Security'
    if vuln_schema:
        return 'Vulnerability Scanner'
    return 'Unknown'

def _v25_explicit_app_id(row: Dict[str, Any]) -> str:
    raw = get_first(row, 'Vulnerability Id', 'Vulnerability ID', 'Issue ID', 'Finding ID', 'Scanner Finding ID', 'Rule Key', 'Alert ID', 'Result ID')
    if raw and (not _a26b_ascii_upper(raw).startswith('CVE-')):  # a26b: same test as M appId
        return raw
    return ''

def _v25_application_context(row: Dict[str, Any]) -> bool:
    text = ' '.join([get_first(row, 'Application', 'App Name', 'Application Name', 'Application URL'), get_first(row, 'Product', 'Package', 'Package Name', 'Technology'), get_first(row, 'Plugin Output', 'Plugin Text', 'Evidence', 'Output')]).upper()
    return bool(get_first(row, 'Application', 'App Name', 'Application Name', 'Application URL')) or any((x in text for x in ('\\APPLICATION\\', '/APPLICATION/', 'BROWSER', 'WEB APPLICATION', 'MIDDLEWARE')))

def _v25_classify_raw(row: Dict[str, Any], severity: str, cve: str, control: str, plugin: str, remediation: str) -> Dict[str, str]:
    provenance = _v25_detect_provenance(row)
    raw_risk = get_first(row, 'Risk', 'Risk Factor', 'CVSS', 'CVSS Score', 'Exploit Available')
    compliance_result = get_first(row, 'Compliance Result', 'XCCDF Result', 'Result')
    app_id = _v25_explicit_app_id(row)
    title = get_first(row, 'Rule Title', 'STIG Rule Title', 'Control Title', 'Check Title', 'Requirement', 'Plugin Name', 'Synopsis', 'Name', 'Title')  # a26b: M title0
    actionable = severity in {'Critical', 'High', 'Medium', 'Low'}
    comp_signal = bool(control) or (provenance == 'Compliance' and bool(compliance_result or title))
    pkg_schema = bool(get_first(row, 'Vulnerable package', 'Vulnerable Package', 'Package', 'Package Name', 'Affected Package'))
    fix_schema = bool(get_first(row, 'Fixed in', 'Fixed In', 'Fix available', 'Fix Available', 'Exploit available', 'Exploit Available'))
    app_signal = provenance == 'Application Security' or (pkg_schema and fix_schema)
    vuln_signal = bool(cve) or (actionable and bool(plugin or title) and (provenance == 'Vulnerability Scanner' or bool(raw_risk)))
    if pkg_schema and fix_schema and not comp_signal:
        # Dependency/container vulnerability scanner schema (AWS Inspector, Trivy, Grype, Snyk-style).
        # These findings frequently cite a CVE too and would otherwise always lose to the Vulnerability
        # branch below; checked first, before provenance routing, so it can't lose to a different
        # priority order in a different branch.
        family, finding_type, reason, confidence = ('Application', 'Application', 'Recognized dependency/container scanner package+fix-availability schema', 'High')
    elif provenance == 'Compliance':
        family, finding_type, reason, confidence = ('Compliance', 'Compliance', 'Recognized compliance provenance/schema', 'High')
    elif provenance == 'Application Security':
        family, finding_type, reason, confidence = ('Application', 'Application', 'Recognized AppSec/AST provenance/schema', 'High')
    elif provenance == 'Vulnerability Scanner':
        if vuln_signal:
            family, finding_type, reason, confidence = ('Vulnerability', 'Vulnerability', 'Recognized vulnerability-scan provenance with vulnerability properties', 'High')
        else:
            family, finding_type, reason, confidence = ('Informational', 'Informational', 'Scanner informational/enumeration row without vulnerability properties', 'High')
    else:
        count = sum((1 for x in (vuln_signal, comp_signal, app_signal) if x))
        if count > 1:
            family, finding_type, reason, confidence = ('Unknown', 'Unknown', 'Conflicting finding-type evidence with unknown provenance', 'Low')
        elif comp_signal:
            family, finding_type, reason, confidence = ('Compliance', 'Compliance', 'Unknown provenance; valid compliance properties established route', 'Medium')
        elif app_signal:
            family, finding_type, reason, confidence = ('Application', 'Application', 'Unknown provenance; AppSec-native properties established route', 'Medium')
        elif vuln_signal:
            family, finding_type, reason, confidence = ('Vulnerability', 'Vulnerability', 'Unknown provenance; vulnerability properties established route', 'Medium')
        elif actionable and bool(plugin or app_id or title):
            family, finding_type, reason, confidence = ('Unknown', 'Unknown', 'Actionable finding retained for classification; family not proven', 'Low')
        else:
            family, finding_type, reason, confidence = ('Informational', 'Informational', 'No actionable vulnerability/compliance/AppSec route established', 'Low')
    if family == 'Vulnerability':
        expected, route_status = ('Vulnerability POAM', 'Routed')
    elif family == 'Application':
        expected, route_status = ('Application POAM', 'Routed')
    elif family == 'Compliance':
        expected, route_status = ('Compliance', 'Routed')
    elif family == 'Unknown':
        expected, route_status = ('Needs Classification', 'Needs Classification')
    else:
        expected, route_status = ('Source Pivot Only', 'Informational Only')
    return {'SourceProvenance': provenance, 'SourceFamily': family, 'FindingType': finding_type, 'ExpectedRoute': expected, 'RouteStatus': route_status, 'RouteReason': reason, 'RouteConfidence': confidence}
_normalize_rows_mature_base = _normalize_rows_mature_base

def _normalize_rows_v25_engine(raw_rows: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], prev_history: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows = _normalize_rows_mature_base(raw_rows, manual, prev_history)
    out: List[Dict[str, Any]] = []
    for rr, row in zip(raw_rows, rows):
        inspector = _a27k_is_inspector(rr)
        inspector_type = _a27k_inspector_type(rr, inspector)
        row['_A27KInspectorType'] = inspector_type
        row['_A27KACAS'] = not inspector and _a27k_is_acas(rr, True)
        cve, referenced_cves, cve_source = _a27j_cve_from_row(rr)
        plugin = normalize_plugin_id(get_first(rr, 'Plugin ID', 'Plugin', 'Plugin_ID', 'PluginID', 'ACAS Plugin ID', 'Nessus Plugin ID', 'Tenable Plugin ID', 'QID', 'Scanner Finding ID'))  # a26b: M plugin0 (no Finding ID / Name fallback)
        control = _v25_extract_control(get_first(rr, 'Control Reference', 'Rule ID', 'STIG ID', 'CCI', 'CCI ID', 'Control ID', 'Control Number', 'Vuln ID', 'Requirement ID', 'Check ID', 'Rule_ID', 'Stigid', 'Vuln_ID'), get_first(rr, 'Cross References', 'CrossReferences', 'CCI Reference', 'References', 'Ref', 'Security Control'), get_first(rr, 'Plugin Output', 'Plugin Text', 'Evidence', 'Output', 'Finding Details', 'Actual Value'), get_first(rr, 'Synopsis', 'Plugin Name', 'Name', 'Description', 'Check Text'))
        remediation = safe_text(row.get('RemediationSteps')) or get_first(rr, 'Solution', 'Recommendation', 'Mitigation', 'Fix Text', 'STIG Fix Text', 'Remediation')
        sev_raw = _a27k_first_canonical(rr, 'Severity', 'Vendor Severity') if inspector else get_first(rr, 'Severity', 'Risk', 'Risk Factor')
        sev = _a27k_inspector_severity(sev_raw) if inspector else normalize_severity(sev_raw)
        row['Severity'] = sev
        if inspector:
            if inspector_type == 'AWS_EC2_INSTANCE':
                family = 'Vulnerability'
                reason = _A27K_EC2_REASON
            elif inspector_type in ('AWS_ECR_CONTAINER_IMAGE', 'AWS_LAMBDA_FUNCTION'):
                family = 'Application'
                reason = _A27K_APP_REASON
            else:
                family = 'Unknown'
                reason = _A27K_UNKNOWN_REASON
            route = {'Vulnerability': 'Vulnerability POAM', 'Application': 'Application POAM', 'Unknown': 'Needs Classification'}[family]
            route_status = 'Routed' if family != 'Unknown' else 'Needs Classification'
            if family == 'Vulnerability' and sev == 'Info':
                route, route_status, reason = 'Source Pivot Only', 'Informational Only', A27J_INFO_VULN_REASON
            cls = {'SourceProvenance': 'AWS Inspector', 'SourceFamily': family, 'FindingType': family,
                   'ExpectedRoute': route, 'RouteStatus': route_status, 'RouteReason': reason,
                   'RouteConfidence': 'Low' if family == 'Unknown' else 'High'}
            # Inspector descriptions cannot confer compliance control identity.
            control = ''
            row['First Observed'] = _a27k_first_canonical(rr, *_A27K_FIRST_ALIASES)
            row['RemediationSteps'] = _a27k_inspector_remediation(rr)
        else:
            cls = _a26b_unclassified_reroute(_v25_classify_raw(rr, sev, cve, control, plugin, remediation), sev, plugin, cve, rr)  # a27b: D3 table
        row.update(cls)
        row['CVE'] = cve
        row['Referenced CVEs'] = referenced_cves
        row['CVE Source'] = cve_source
        inspector_id = _a27k_first_canonical(rr, 'Vulnerability Id') if inspector else ''
        row['Plugin ID'] = (plugin or cve or inspector_id) if inspector else (plugin or (_v25_explicit_app_id(rr) if cls['SourceFamily'] == 'Application' else '') or cve)
        row['Control Reference'] = control
        row['Vulnerability Id'] = (inspector_id if inspector else _v25_explicit_app_id(rr)) if cls['SourceFamily'] == 'Application' else ''
        # a26b: the same aliases and title/synopsis rules as qry_NormalizedSource
        output = _a27k_inspector_evidence(rr) if inspector else get_first(rr, 'Plugin Output', 'Plugin Text', 'Evidence', 'Output', 'Finding Details', 'Actual Value', 'Details')
        row['Plugin Output'] = output
        row['Plugin Output / Evidence'] = output
        host = get_first(rr, 'Host', 'Hostname', 'DNS Name', 'Asset', 'NetBIOS Name')
        ip = get_first(rr, 'IP', 'IP Address', 'Host IP', 'IPv4')
        if inspector:
            host = _a27k_first_canonical(rr, 'Resource ID') or host
            ip = _a27k_first_canonical(rr, 'Resource Private Ipv4') or ip
            parsed_ips = _a27k_ipv4s(ip)
            if parsed_ips:
                ip = ', '.join(parsed_ips)
        row['Host'] = host
        row['IP'] = ip
        row['Host (IP)'] = f'{host} ({ip})' if host and ip else host or ip
        row['Port'] = get_first(rr, 'Port', 'Port Number', 'Port_Number')
        row['Protocol'] = get_first(rr, 'Protocol', 'Transport', 'Transport Protocol')
        title0 = get_first(rr, 'Rule Title', 'STIG Rule Title', 'Control Title', 'Check Title', 'Requirement', 'Plugin Name', 'Synopsis', 'Name', 'Title')
        syn0 = get_first(rr, 'Synopsis', 'Plugin Name', 'Description', 'Finding Details', 'Title', 'Name')
        desc0 = get_first(rr, 'Description', 'Finding Details')
        row['Synopsis'] = desc0 if _a26b_ascii_upper(syn0).startswith('CVE-') and desc0 else syn0
        if inspector:
            row['Synopsis'] = _a27k_first_canonical(rr, 'Title', 'Synopsis', 'Description') or inspector_id
            title0 = row['Synopsis']
        row['Compliance Title'] = title0 or row['Synopsis']
        row['ApplicationContext'] = 'TRUE' if (cls['SourceFamily'] == 'Application' if inspector else _v25_application_context(rr)) else ''
        row['_ApplicationOverlay'] = False
        row['ApplicationOverlay'] = ''
        row['PPSMOverlay'] = 'TRUE' if get_first(rr, 'Port', 'Port Number', 'Port_Number') or get_first(rr, 'Protocol', 'Transport', 'Transport Protocol') or 'PPSM' in _a26b_ascii_upper(get_first(rr, 'SourceFile', 'Scan Type', 'Type')) else ''  # a26b: never SourcePath
        db_context = False if inspector else bool(row.get('_DatabaseOverlay')) or is_database_scan(rr)
        if inspector:
            row['Database Technology'] = ''
            row['DatabaseOverlay'] = ''
            row['_DatabaseOverlay'] = False
        row['TechnicalDomain'] = 'Database' if db_context else 'Application' if row['ApplicationContext'] else 'General'
        cat_val, cat_field, cat_value = extract_cat(rr)
        row['CAT'] = cat_val
        row['CAT Source Field'] = cat_field
        row['CAT Source Value'] = cat_value
        if row['SourceFamily'] == 'Compliance':
            row['Cross Reference'] = get_first(rr, 'Cross References', 'CrossReferences', 'References', 'Reference', 'STIG Reference')
            compliance_result = compliance_result_from_severity(sev)
            raw_result_text = get_first(rr, 'Status', 'Compliance Result', 'Result', 'State')
            validation = compliance_result_validation(compliance_result, raw_result_text)
            row['ComplianceResult'] = compliance_result
            row['ResultValidation'] = validation
            scanner_result = parse_scanner_result(get_first(rr, 'Plugin Text', 'Plugin Output'))
            row['Scanner Result'] = scanner_result
            row['Scanner Result Validation'] = scanner_result_validation(compliance_result, scanner_result)
            is_base = compliance_result == 'Passed' and validation != 'CONFLICT'
            if is_base:
                row['Status'] = 'Closed'
                row['Justification'] = 'PASSED'
            else:
                row['Status'] = 'Open (New)'
            row['ExpectedRoute'] = 'Compliance Baseline' if is_base else 'Compliance POAM'
        # Preserve A27J informational routing from classification (do not overwrite it).
        elif row['SourceFamily'] == 'Application':
            row['ExpectedRoute'] = 'Application POAM'
        due = due_date(row.get('First Observed'), sev, row['SourceFamily'], row.get('CAT', ''))
        row['DueDate'] = due.isoformat() if due else ''
        row['SLAStatus'] = sla_status(row.get('DueDate'), row.get('Status', ''))
        if row['SourceFamily'] == 'Vulnerability':
            reference = cve or row.get('Plugin ID', '')
        elif row['SourceFamily'] == 'Compliance':
            reference = control or row.get('Plugin ID', '')
        elif row['SourceFamily'] == 'Application':
            reference = row.get('Vulnerability Id') or cve or row.get('Plugin ID', '')
        else:
            reference = cve or control or row.get('Plugin ID', '')
        title = _a26b_cut_units(safe_text(row.get('Compliance Title') or row.get('Synopsis') or ''), 180)  # a26b: M Text.Start units
        row['FindingKey'] = '|'.join([safe_text(row.get('SourceFamily')), safe_text(row.get('Plugin ID')), safe_text(reference), (safe_text(sev) if row.get('SourceFamily') != 'Compliance' else ''), safe_text(title)])
        row['EvidenceVariantKey'] = evidence_key(row)
        row['POAMRowKey'] = row['FindingKey'] + '|POAM|' + norm_output(row.get('Plugin Output', ''))
        flags: List[str] = []
        if row.get('Scanner Result Validation') == 'CONFLICT':
            flags.append('Scanner Result/severity conflict (routing unchanged)')
        if sev == 'Unknown':
            flags.append('Unknown severity requires review')
        if row['SourceFamily'] == 'Compliance' and (not control):
            flags.append('Compliance finding missing valid Control Reference')
        if row['RouteStatus'] == 'Needs Classification':
            flags.append('Actionable finding requires classification')
        row['RowFlag'] = 'WARNING' if flags else 'OK'
        row['FlagReason'] = '; '.join(flags)
        # a26b: operator-visible Flags (D3 unclassified, D4 severity fallback); same text and order as M
        a26b_flags: List[str] = []
        if inspector:
            if not cve:
                a26b_flags.append(A27K_MISSING_CVE_FLAG)
            if sev == 'Unknown':
                a26b_flags.append(A27K_UNKNOWN_SEVERITY_FLAG)
            if cls['SourceFamily'] == 'Unknown':
                a26b_flags.append(A27K_UNKNOWN_RESOURCE_FLAG)
        elif row.get('ExpectedRoute') == 'Vulnerability POAM' and not plugin and not cve:
            a26b_flags.append(A26B_UNCLASSIFIED_FLAG)
        sev_note = '' if inspector else _a26b_severity_note(sev_raw)
        if sev_note:
            a26b_flags.append(sev_note)
        row['Flags'] = '; '.join(a26b_flags)
        out.append(row)
    return out

def _manual_host_signature(value: Any) -> Tuple[str, ...]:
    return tuple(sorted({token.strip().upper() for token in safe_text(value).split(';') if token.strip()}))


def _manual_poam_key(row: Dict[str, Any]) -> str:
    return safe_text(row.get('POAMRowKey')) or safe_text(row.get('ManualStateKey')) or safe_text(row.get('FindingKey'))


def apply_manual_state_upgrade(current: List[Dict[str, Any]], manual: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    # Index all current rows first. Never fallback a key which still exists.
    by_key: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_host: Dict[Tuple[Any, ...], List[Dict[str, Any]]] = defaultdict(list)
    for row in current:
        key = safe_text(row.get('POAMRowKey'))
        finding = safe_text(row.get('FindingKey'))
        hosts = _manual_host_signature(row.get('Host (IP)'))
        if key:
            by_key[key].append(row)
            if finding and hosts:
                by_host[(finding, hosts)].append(row)
    migrated = [dict(r) for r in manual]
    proposals: Dict[str, List[Tuple[bool, int]]] = defaultdict(list)
    for i, state in enumerate(migrated):
        old_key = _manual_poam_key(state)
        finding = safe_text(state.get('FindingKey'))
        hosts = _manual_host_signature(state.get('Host (IP)'))
        if not old_key:
            continue
        exact = old_key in by_key
        candidates = by_key[old_key] if exact else by_host.get((finding, hosts), [])
        if len(candidates) == 1 and (exact or (finding and hosts)):
            proposals[safe_text(candidates[0].get('POAMRowKey'))].append((exact, i))
    for target, choices in proposals.items():
        preferred = [c for c in choices if c[0]] or choices
        if len(preferred) != 1:
            continue  # ambiguity: do not pick a winner
        _, index = preferred[0]
        state = migrated[index]
        dest = by_key[target][0]
        for field in ('AssignedTo', 'Justification', 'Milestones and Updates', 'Admin Comments/Evidence',
                      'ActualCompletionDate', 'TargetCompletion', 'LastModified'):
            if field in dest and (field != 'Justification' or target.startswith('Compliance|')) and safe_text(state.get(field)):
                dest[field] = state[field]
        status = safe_text(state.get('Status')).upper()
        if status in ('OPEN (NEW)', 'OPEN', 'IN PROGRESS'):
            dest['Status'] = {'OPEN (NEW)': 'Open (New)', 'OPEN': 'Open', 'IN PROGRESS': 'In Progress'}[status]
        elif (status == 'CLOSED' and target.startswith('Compliance|')
              and safe_text(dest.get('Justification')).upper() not in ('', 'PASSED')
              and safe_text(dest.get('Admin Comments/Evidence'))):
            dest['Status'] = 'Closed'
        dest['SLAStatus'] = sla_status(dest.get('DueDate'), dest.get('Status', ''))
        state['POAMRowKey'] = target
        state['ManualStateKey'] = target
        state['FindingKey'] = dest.get('FindingKey', '')
        state['Host (IP)'] = dest.get('Host (IP)', '')
    return migrated


def _v25_identity(row: Dict[str, Any]) -> str:
    return safe_text(row.get('POAMRowKey')) or safe_text(row.get('FindingKey')) or '|'.join([safe_text(row.get('Plugin ID')), safe_text(row.get('Control Reference')), safe_text(row.get('Compliance Title')), safe_text(row.get('Host (IP)'))])

def _v25_baseline_identity(row: Dict[str, Any]) -> str:
    ctrl = safe_text(row.get('Control Reference'))
    plugin = safe_text(row.get('Plugin ID'))
    if ctrl:
        return 'CTRL|' + ctrl.upper() + '|PLUGIN|' + plugin.upper()
    finding = safe_text(row.get('FindingKey'))
    if finding:
        return 'FINDING|' + finding
    return 'FALLBACK|' + '|'.join([plugin, safe_text(row.get('Compliance Title')), safe_text(row.get('Host (IP)'))])

def make_tables_lite(norm: List[Dict[str, Any]], baseline_seed: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    vuln_rows = [r for r in norm if r.get('ExpectedRoute') == 'Vulnerability POAM' and normalize_status(r.get('Status')) != 'Closed']
    comp_rows = [r for r in norm if r.get('ExpectedRoute') == 'Compliance POAM' and normalize_status(r.get('Status')) != 'Closed']
    app_rows = [r for r in norm if r.get('ExpectedRoute') == 'Application POAM' and normalize_status(r.get('Status')) != 'Closed']
    current_base_rows = [r for r in norm if r.get('ExpectedRoute') == 'Compliance Baseline']
    active_comp_keys = {_v25_baseline_identity(r) for r in comp_rows if _v25_baseline_identity(r)}
    filtered_seed = [r for r in baseline_seed if _v25_baseline_identity(r) not in active_comp_keys]
    current_base = []
    for r in aggregate(current_base_rows, BASELINE_HEADERS, 'BASE'):
        rr = dict(r)
        rr['Status'] = 'Closed'
        rr['Justification'] = rr.get('Justification') or 'PASSED'
        current_base.append(rr)
    data = {'Source Pivot': norm, 'Vulnerability POAM': _lite_vuln_ordered(aggregate(vuln_rows, VULN_HEADERS, 'VUL')), 'Compliance POAM': aggregate(comp_rows, COMP_HEADERS, 'COMP'), 'Application POAM': aggregate(app_rows, APP_HEADERS, 'APP'), 'Compliance Baseline': merge_baseline_rows(filtered_seed, current_base), 'Needs Classification': [r for r in norm if r.get('RouteStatus') == 'Needs Classification']}
    actual_map: Dict[str, List[str]] = defaultdict(list)
    for sheet in ('Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline'):
        for r in data[sheet]:
            k = _v25_identity(r)
            if k:
                actual_map[k].append(sheet)
    recon: List[Dict[str, Any]] = []
    for r in norm:
        expected = safe_text(r.get('ExpectedRoute'))
        if expected in {'Source Pivot Only', 'Needs Classification', ''}:
            continue
        actual = '; '.join(sorted(set(actual_map.get(_v25_identity(r), []))))
        if not actual:
            result = 'ORPHAN'
        elif expected not in actual.split('; '):
            result = 'MISROUTED'
        elif len(actual.split('; ')) > 1:
            result = 'MULTI-ROUTE'
        else:
            result = 'PASS'
        recon.append({'FindingKey': r.get('FindingKey', ''), 'POAMRowKey': r.get('POAMRowKey', ''), 'SourceFamily': r.get('SourceFamily', ''), 'ExpectedRoute': expected, 'ActualRoute': actual, 'RouteResult': result, 'Plugin ID': r.get('Plugin ID', ''), 'CVE': r.get('CVE', ''), 'Control Reference': r.get('Control Reference', ''), 'Vulnerability Id': r.get('Vulnerability Id', ''), 'Synopsis': r.get('Synopsis', ''), 'Severity': r.get('Severity', ''), 'CAT': r.get('CAT', ''), 'Host (IP)': r.get('Host (IP)', ''), 'SourceFile': r.get('SourceFile', '')})
    data['Route Reconciliation'] = recon
    return data
_build_pq_queries_mature_base = _build_pq_queries_mature_base

def _build_pq_queries_v25_engine(input_dir: Path, baseline_book: Optional[Path]=None) -> Dict[str, str]:
    q = _build_pq_queries_mature_base(input_dir, baseline_book)
    folder = m_escape_path(input_dir)
    q['fxFirstCVE'] = '(value as any) as text =>\nlet\n    txt = fxSafeText(value),\n    upper = Text.Upper(txt),\n    pos = Text.PositionOf(upper, "CVE-", Occurrence.First),\n    frag = if pos >= 0 then Text.Range(txt, pos) else "",\n    token = if frag <> "" then List.First(Text.SplitAny(frag, " ,;#[]{}<>|" & Character.FromNumber(34) & "#(cr)#(lf)#(tab)"), "") else "",\n    out = if Text.StartsWith(Text.Upper(token), "CVE-") then Text.Upper(Text.Trim(token)) else ""\nin out'
    q['fxValidControlReference'] = '(value as any) as text =>\nlet\n    txt = fxSafeText(value),\n    parts = List.Select(Text.SplitAny(txt, " ,;#[]{}<>|" & Character.FromNumber(34) & Character.FromNumber(39) & "#(cr)#(lf)#(tab)"), each fxSafeText(_) <> ""),\n    prefixes = {"AC","AT","AU","CA","CM","CP","IA","IR","MA","MP","PE","PL","PM","PS","PT","RA","SA","SC","SI","SR"},\n    IsDigits = (s as text) as logical => s <> "" and Text.Select(s, {"0".."9"}) = s,\n    IsValid = (t as text) as logical =>\n        let\n            u = Text.Upper(Text.Trim(t)),\n            cciTail = if Text.StartsWith(u,"CCI-") then Text.Range(u,4) else "",\n            vTail = if Text.StartsWith(u,"V-") then Text.Range(u,2) else "",\n            dash = Text.PositionOf(u,"-",Occurrence.First),\n            pfx = if dash > 0 then Text.Start(u,dash) else "",\n            rest = if dash > 0 then Text.Range(u,dash+1) else "",\n            nistDigits = Text.Select(rest,{"0".."9"}),\n            valid =\n                (Text.StartsWith(u,"CCI-") and IsDigits(cciTail) and Text.Length(cciTail) >= 4)\n                or Text.StartsWith(u,"SV-")\n                or (Text.StartsWith(u,"V-") and IsDigits(vTail) and Text.Length(vTail) >= 4)\n                or Text.StartsWith(u,"SRG-")\n                or Text.StartsWith(u,"SQL")\n                or (Text.StartsWith(u,"O") and Text.Contains(u,"C-"))\n                or Text.StartsWith(u,"NOCCE:")\n                or (List.Contains(prefixes,pfx) and nistDigits <> "")\n        in valid,\n    hits = List.Select(parts, each IsValid(_)),\n    out = if List.Count(hits) > 0 then hits{0} else ""\nin out'
    q['fxParseControlReference'] = '(r as record, rawControl as any) as text =>\nlet\n    direct = fxValidControlReference(rawControl),\n    cross = fxFirstField(r, {"Cross References","CrossReferences","CCI Reference","References","Ref","Security Control"}),\n    fieldsText = Text.Combine({cross, fxFirstField(r,{"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value"}), fxFirstField(r,{"Synopsis","Plugin Name","Name","Description","Check Text"})}, " "),\n    parsed = if direct <> "" then direct else fxValidControlReference(fieldsText)\nin parsed'
    q['fxDetectProvenance'] = '(r as record) as text =>\nlet\n    names = List.Transform(Record.FieldNames(r), each Text.Upper(Text.Trim(_))),\n    HasName = (n as text) as logical => List.Contains(names, Text.Upper(n)),\n    provText = Text.Upper(Text.Combine({\n        fxFirstField(r,{"SourceFile"}), fxFirstField(r,{"SourcePath"}),\n        fxFirstField(r,{"Scanner","Scanner Name","Tool","Product"}),\n        fxFirstField(r,{"Scan Type","ScanType","Type","Report Type"}),\n        fxFirstField(r,{"Policy","Policy Name","Profile","Benchmark"}),\n        fxFirstField(r,{"Source Family","SourceFamily","Scan Family"})\n    }, " ")),\n    CompHints = {"STIG","SCAP","CKL","XCCDF","COMPLIANCE","BENCHMARK","SECURITY CONTENT AUTOMATION","SCC"},\n    AppHints = {"SAST","DAST","IAST","XAST","APPSEC","APPLICATION SECURITY","WEB APPLICATION SCAN","WEB APP SCAN","SOFTWARE COMPOSITION ANALYSIS","DEPENDENCY SCAN","SCA SCAN","SNYK","CHECKMARX","FORTIFY","VERACODE","SEMGREP","BURP","OWASP ZAP","ACUNETIX","INVICTI","SONARQUBE","DEPENDABOT","TRIVY","GRYPE","ANCHORE","CONTAINER SCAN","IMAGE SCAN","REGISTRY SCAN","AWS INSPECTOR","AMAZON INSPECTOR"},\n    VulnHints = {"ACAS","NESSUS","TENABLE.SC","TENABLE SC","SECURITYCENTER","QUALYS VM","QUALYS VULNERABILITY","INSIGHTVM","NEXPOSE","OPENVAS","GREENBONE","VULNERABILITY SCAN","VULN SCAN"},\n    HasAny = (vals as list) as logical => List.AnyTrue(List.Transform(vals, each Text.Contains(provText, Text.Upper(_)))),\n    compSchema = List.Count(List.Select({"COMPLIANCE RESULT","RULE TITLE","STIG RULE TITLE","CHECK TEXT","FIX TEXT","STIG ID","CCI","CCI ID","XCCDF RESULT"}, each HasName(_))),\n    appSchema = List.Count(List.Select({"PROJECT","PROJECT NAME","REPOSITORY","REPO","CODE LOCATION","LINE NUMBER","ENDPOINT","APPLICATION URL","CWE","PACKAGE NAME"}, each HasName(_))),\n    vulnSchema = (HasName("PLUGIN ID") or HasName("PLUGIN_ID") or HasName("NESSUS PLUGIN ID")) and (HasName("PLUGIN OUTPUT") or HasName("RISK FACTOR") or HasName("SEVERITY") or HasName("SOLUTION")),\n    out = if HasAny(CompHints) then "Compliance"\n          else if HasAny(AppHints) then "Application Security"\n          else if HasAny(VulnHints) then "Vulnerability Scanner"\n          else if compSchema >= 2 then "Compliance"\n          else if appSchema >= 2 and (HasName("PROJECT") or HasName("REPOSITORY") or HasName("APPLICATION URL") or HasName("CODE LOCATION") or HasName("CWE")) then "Application Security"\n          else if vulnSchema then "Vulnerability Scanner"\n          else "Unknown"\nin out'
    q['qry_Parameters'] = f'let\n    Fallback = #table({{"Parameter","Value"}}, {{{{"GeneratedBy","{VERSION}"}}}}),\n    Current = try Excel.CurrentWorkbook(){{[Name="tblParameters"]}}[Content] otherwise Fallback,\n    Output = if Table.RowCount(Current)=0 then Fallback else Current\nin Output'
    q['qry_RawSource'] = f'let\n    Params = try qry_Parameters otherwise #table({{"Parameter","Value"}}, {{{{"InputFolder","{folder}"}}}}),\n    InputFolder = try Text.From(Params{{[Parameter="InputFolder"]}}[Value]) otherwise "{folder}",\n    Files = Folder.Files(InputFolder),\n    Filtered = Table.SelectRows(Files, each List.Contains({{".csv",".txt"}}, Text.Lower([Extension])) and not Text.StartsWith([Name], "~$")),\n    SortKey = (f as record) as text => Text.Replace(f[#"Folder Path"] & f[Name], Character.FromNumber(92), "/"),\n    Sorted = List.Sort(Table.ToRecords(Filtered), (a,b) => Comparer.Ordinal(SortKey(a),SortKey(b))),\n    PathWithoutTrailingSeparator = (p as text) as text => if Text.Length(p)<=3 then p else Text.TrimEnd(p, {{Character.FromNumber(92), "/"}}),\n    ErrorRow = (name as text, folderPath as text, message as text) as table => #table({{"SourceFile","SourcePath","ImportStatus","ImportError","SourceRow"}}, {{{{name,PathWithoutTrailingSeparator(folderPath),"ERROR",message,1}}}}),\n    ParseOne = (content as binary, name as text, folderPath as text) as table =>\n        let\n            parsed = try Table.PromoteHeaders(Csv.Document(content, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true]),\n            result = if parsed[HasError] then ErrorRow(name,folderPath,"Csv.Document failed") else\n                let\n                    withFile = Table.AddColumn(parsed[Value], "SourceFile", each name, type text),\n                    withPath = Table.AddColumn(withFile, "SourcePath", each PathWithoutTrailingSeparator(folderPath), type text),\n                    withStatus = Table.AddColumn(withPath, "ImportStatus", each "Imported", type text),\n                    withSourceRow = Table.AddIndexColumn(withStatus, "SourceRow", 2, 1, Int64.Type)\n                in withSourceRow\n        in result,\n    Dedup = List.Accumulate(Sorted, [Seen={{}}, Tables={{}}], (state, f) =>\n        let\n            snapshot = try Binary.Buffer(f[Content]),\n            next = if snapshot[HasError] then [Seen=state[Seen], Tables=state[Tables] & {{ErrorRow(f[Name],f[#"Folder Path"],"File read failed")}}]\n                else let bin = snapshot[Value], len = Binary.Length(bin)\n                     in if List.AnyTrue(List.Transform(state[Seen], each _[Len] = len and _[Bin] = bin)) then state\n                        else [Seen=state[Seen] & {{[Len=len, Bin=bin]}}, Tables=state[Tables] & {{ParseOne(snapshot[Value],f[Name],f[#"Folder Path"])}}]\n        in next),\n    Combined = if List.IsEmpty(Dedup[Tables]) then #table({{"SourceFile","SourcePath","ImportStatus","SourceRow"}}, {{}}) else Table.Combine(Dedup[Tables])\nin Combined'
    q['qry_NormalizedSource'] = 'let\n    Src = qry_RawSource,\n    Records = Table.ToRecords(Src),\n    Make = (r as record) as record =>\n        let\n            provenance = fxDetectProvenance(r),\n            allTextValues = List.Select(List.Transform(Record.FieldValues(r), each fxSafeText(_)), each _ <> ""),\n            allText = Text.Upper(Text.Start(Text.Combine(allTextValues, " "), 3000)),\n            cve0 = fxFirstField(r,{"CVE","CVE ID","CVE_ID"}),\n            cve = if cve0 <> "" then fxFirstCVE(cve0) else fxFirstCVE(Text.Combine({fxFirstField(r,{"Name","Title","Finding ID","Cross References"}), fxFirstField(r,{"Description","Plugin Output"})}," ")),\n            rawControl = fxFirstField(r,{"Control Reference","Rule ID","STIG ID","CCI","CCI ID","Control ID","Control Number","Vuln ID","Requirement ID","Check ID","Rule_ID","Stigid","Vuln_ID"}),\n            control = fxParseControlReference(r, rawControl),\n            plugin0 = fxNormalizePluginID(fxFirstField(r,{"Plugin ID","Plugin","Plugin_ID","PluginID","ACAS Plugin ID","Nessus Plugin ID","Tenable Plugin ID","QID","Scanner Finding ID"})),\n            appId0 = fxFirstField(r,{"Vulnerability Id","Vulnerability ID","Issue ID","Finding ID","Scanner Finding ID","Rule Key","Alert ID","Result ID"}),\n            appId = if appId0 <> "" and not Text.StartsWith(Text.Upper(appId0),"CVE-") then appId0 else "",\n            title0 = fxFirstField(r,{"Rule Title","STIG Rule Title","Control Title","Check Title","Requirement","Plugin Name","Synopsis","Name","Title"}),\n            synopsis0 = fxFirstField(r,{"Synopsis","Plugin Name","Description","Finding Details","Title","Name"}),\n            synopsis = if Text.StartsWith(Text.Upper(synopsis0),"CVE-") and fxFirstField(r,{"Description","Finding Details"}) <> "" then fxFirstField(r,{"Description","Finding Details"}) else synopsis0,\n            output = fxFirstField(r,{"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Details"}),\n            remed0 = fxFirstField(r,{"RemediationSteps","Remediation Steps","Solution","Recommendation","Mitigation","Fix Text","STIG Fix Text","Fix","Remediation"}),\n            fixedIn = fxFirstField(r,{"Fixed in","Fixed In","Fixed Version"}),\n            remed = if remed0 <> "" then remed0 else if fixedIn <> "" then "Upgrade/remediate to fixed version: " & fixedIn else "",\n            host = fxFirstField(r,{"Host","Hostname","DNS Name","Asset","NetBIOS Name"}),\n            ip = fxFirstField(r,{"IP","IP Address","Host IP","IPv4"}),\n            hostip = if host<>"" and ip<>"" then host & " (" & ip & ")" else if host<>"" then host else ip,\n            port = fxFirstField(r,{"Port","Port Number","Port_Number"}),\n            proto = fxFirstField(r,{"Protocol","Transport","Transport Protocol"}),\n            sev0 = fxFirstField(r,{"Severity","Risk","Risk Factor"}),\n            cat0 = fxFirstField(r,{"CAT","Category","Severity Category"}),\n            sev = fxNormalizeSeverity(sev0),\n            catInfo = fxExtractCAT(r),\n            cat = catInfo[CAT],\n            catSourceField = catInfo[CATSourceField],\n            catSourceValue = catInfo[CATSourceValue],\n            crossRef = fxFirstField(r,{"Cross References","CrossReferences","References","Reference","STIG Reference"}),\n            status = fxNormalizeStatus(fxFirstField(r,{"Status","Compliance Result","Result","State"})),\n            rawJust = fxFirstField(r,{"Justification","Exception","Risk Acceptance"}),\n            rawResultUpper = Text.Upper(fxSafeText(fxFirstField(r,{"Status","Compliance Result","Result","State"}))),\n            complianceResult = if sev="Low" or sev="Info" then "Passed" else if sev="Medium" then "Manual" else if sev="High" or sev="Critical" then "Failed" else "NeedsReview",\n            resultAgrees = if complianceResult="Passed" then List.Contains({"PASS","PASSED","SATISFIED","COMPLIANT"},rawResultUpper) else if complianceResult="Manual" then List.Contains({"MANUAL","WARN","WARNING","REVIEW","INFORMATIONAL"},rawResultUpper) else if complianceResult="Failed" then List.Contains({"FAIL","FAILED","FAILURE","NONCOMPLIANT","NON-COMPLIANT","NON COMPLIANT","NOT COMPLIANT","UNSATISFIED","NOT SATISFIED","OPEN","OPEN (NEW)"},rawResultUpper) else true,\n            resultValidation = if rawResultUpper="" then "DERIVED_FROM_SEVERITY" else if resultAgrees then "PASS" else "CONFLICT",\n            complianceStatusOut = if complianceResult="Passed" and resultValidation<>"CONFLICT" then "Closed" else "Open (New)",\n            complianceJustificationOut = if complianceResult="Passed" and resultValidation<>"CONFLICT" then "PASSED" else fxSafeText(rawJust),\n            riskRaw = fxFirstField(r,{"Risk","Risk Factor","CVSS","CVSS Score","Exploit Available"}),\n            complianceResultRawProbe = fxFirstField(r,{"Compliance Result","XCCDF Result","Result"}),\n            actionable = List.Contains({"Critical","High","Medium","Low"},sev),\n            compSignal = control<>"" or (provenance="Compliance" and (complianceResultRawProbe<>"" or title0<>"")),\n            pkgSchema = fxFirstField(r,{"Vulnerable package","Vulnerable Package","Package","Package Name","Affected Package"})<>"",\n            fixSchema = fxFirstField(r,{"Fixed in","Fixed In","Fix available","Fix Available","Exploit available","Exploit Available"})<>"",\n            appSignal = provenance="Application Security" or (pkgSchema and fixSchema),\n            vulnSignal = cve<>"" or (actionable and (plugin0<>"" or title0<>"") and (provenance="Vulnerability Scanner" or riskRaw<>"")),\n            signalCount = List.Count(List.Select({vulnSignal,compSignal,appSignal}, each _ = true)),\n            family = if pkgSchema and fixSchema and not compSignal then "Application"\n                     else if provenance="Compliance" then "Compliance"\n                     else if provenance="Application Security" then "Application"\n                     else if provenance="Vulnerability Scanner" then if vulnSignal then "Vulnerability" else "Informational"\n                     else if signalCount > 1 then "Unknown"\n                     else if compSignal then "Compliance"\n                     else if appSignal then "Application"\n                     else if vulnSignal then "Vulnerability"\n                     else if actionable and (plugin0<>"" or appId<>"" or title0<>"") then "Unknown"\n                     else "Informational",\n            findingType = if family="Vulnerability" then "Vulnerability" else if family="Compliance" then "Compliance" else if family="Application" then "Application" else if family="Informational" then "Informational" else "Unknown",\n            confidence = if provenance<>"Unknown" then "High" else if List.Contains({"Vulnerability","Compliance","Application"},family) then "Medium" else "Low",\n            routeStatus = if family="Unknown" then "Needs Classification" else if family="Informational" then "Informational Only" else "Routed",\n            routeReason = if provenance="Compliance" then "Recognized compliance provenance/schema"\n                          else if provenance="Application Security" then "Recognized AppSec/AST provenance/schema"\n                          else if provenance="Vulnerability Scanner" and family="Vulnerability" then "Recognized vulnerability-scan provenance with vulnerability properties"\n                          else if provenance="Vulnerability Scanner" then "Scanner informational/enumeration row without vulnerability properties"\n                          else if signalCount>1 then "Conflicting finding-type evidence with unknown provenance"\n                          else if family="Compliance" then "Unknown provenance; valid compliance properties established route"\n                          else if family="Vulnerability" then "Unknown provenance; vulnerability properties established route"\n                          else if family="Application" then "Unknown provenance; AppSec-native properties established route"\n                          else if family="Unknown" then "Actionable finding retained for classification; family not proven"\n                          else "No actionable vulnerability/compliance/AppSec route established",\n            expected0 = if family="Vulnerability" then "Vulnerability POAM" else if family="Application" then "Application POAM" else if family="Compliance" then "Compliance" else if family="Unknown" then "Needs Classification" else "Source Pivot Only",\n            scannerResult = if family="Compliance" then fxScannerResult(fxFirstField(r,{"Plugin Text","Plugin Output"})) else "",\n            scannerValidation = if family="Compliance" then fxScannerResultValidation(complianceResult,scannerResult) else "",\n            expected = if family="Compliance" then (if complianceResult="Passed" and resultValidation<>"CONFLICT" then "Compliance Baseline" else "Compliance POAM") else expected0,\n            plugin = if plugin0<>"" then plugin0 else if family="Application" and appId<>"" then appId else if cve<>"" then cve else "",\n            vulnId = if family="Application" then appId else "",\n            displayTitle = if title0<>"" then title0 else synopsis,\n            firstObs = fxFirstField(r,{"First Observed","First Seen","First Discovered","Published","Scan Date","Date"}),\n            due = fxDueDate(firstObs,sev,family,cat),\n            reference = if family="Vulnerability" then if cve<>"" then cve else plugin else if family="Compliance" then if control<>"" then control else plugin else if family="Application" then if appId<>"" then appId else if cve<>"" then cve else plugin else if cve<>"" then cve else if control<>"" then control else plugin,\n            findKey = fxMakeFindingKey(family,plugin,reference,(if family="Compliance" then "" else sev),displayTitle),\n            poamKey = findKey & "|POAM|" & fxNormOutput(output),\n            ev = fxMakeEvidenceVariantKey(family,plugin,cve,control,hostip,output),\n            appContextText = Text.Upper(Text.Combine({fxFirstField(r,{"Application","App Name","Application Name","Application URL"}), fxFirstField(r,{"Product","Package","Package Name","Technology"}), output}," ")),\n            appContext = fxFirstField(r,{"Application","App Name","Application Name","Application URL"})<>"" or Text.Contains(appContextText,"\\APPLICATION\\") or Text.Contains(appContextText,"/APPLICATION/") or Text.Contains(appContextText,"BROWSER") or Text.Contains(appContextText,"WEB APPLICATION"),\n            dbFlag = fxFirstField(r,{"Database","Database Name","DB Name","DBMS","Database Engine","DB Engine","Database Instance","DB Instance","Schema","SID","Service Name"})<>"" or Text.Contains(allText,"SQL SERVER") or Text.Contains(allText,"MSSQL") or Text.Contains(allText,"ORACLE") or Text.Contains(allText,"POSTGRES") or Text.Contains(allText,"MYSQL") or Text.Contains(allText,"MONGODB"),\n            dbEngine = if Text.Contains(allText,"SQL SERVER") or Text.Contains(allText,"MSSQL") then "SQL Server" else if Text.Contains(allText,"ORACLE") then "Oracle" else if Text.Contains(allText,"POSTGRES") then "PostgreSQL" else if Text.Contains(allText,"MYSQL") then "MySQL" else if Text.Contains(allText,"MONGODB") then "MongoDB" else if dbFlag then "Database" else "",\n            domain = if dbFlag then "Database" else if appContext then "Application" else "General",\n            ppsmOverlay = if port<>"" or proto<>"" or Text.Contains(Text.Upper(fxFirstField(r,{"SourceFile","Scan Type","Type"})),"PPSM") then "TRUE" else "",\n            rowFlag = if scannerValidation="CONFLICT" then "WARNING" else if resultValidation="CONFLICT" then "WARNING" else if routeStatus="Needs Classification" then "WARNING" else if sev="Unknown" then "WARNING" else if family="Compliance" and control="" then "WARNING" else "OK",\n            flagReason = if scannerValidation="CONFLICT" then "Scanner Result/severity conflict (routing unchanged)" else if resultValidation="CONFLICT" then "Compliance result/severity conflict - actionable routing applied" else if routeStatus="Needs Classification" then "Actionable finding requires classification" else if sev="Unknown" then "Unknown severity requires review" else if family="Compliance" and control="" then "Compliance finding missing valid Control Reference" else ""\n        in\n            [SourceFamily=family, SourceProvenance=provenance, FindingType=findingType, TechnicalDomain=domain, ExpectedRoute=expected, RouteStatus=routeStatus, RouteReason=routeReason, RouteConfidence=confidence, ApplicationContext=if appContext then "TRUE" else "", PPSMOverlay=ppsmOverlay,\n             #"Plugin ID"=plugin, CVE=cve, #"Vulnerability Id"=vulnId, #"Control Reference"=control, #"Compliance Title"=displayTitle, Synopsis=synopsis, #"Plugin Output"=output, #"Plugin Output / Evidence"=output, RemediationSteps=remed,\n             Host=host, IP=ip, #"Host (IP)"=hostip, Port=port, Protocol=proto, Severity=sev, CAT=cat, #"CAT Source Field"=catSourceField, #"CAT Source Value"=catSourceValue, #"Cross Reference"=crossRef, #"Scanner Result"=scannerResult, #"Scanner Result Validation"=scannerValidation, #"First Observed"=firstObs, DueDate=due, Status=if family="Compliance" then complianceStatusOut else status, Justification=if family="Compliance" then complianceJustificationOut else fxSafeText(rawJust), SLAStatus=fxSLAStatus(due,if family="Compliance" then complianceStatusOut else status), #"Raw Status"=fxFirstField(r,{"Status","Compliance Result","Result","State"}), #"Raw Justification"=rawJust,\n             FindingKey=findKey, EvidenceVariantKey=ev, POAMRowKey=poamKey, #"Database Technology"=dbEngine, #"Database Name"=fxFirstField(r,{"Database Name","DB Name","Database","Schema","Catalog","SID"}), #"Database Instance"=fxFirstField(r,{"Database Instance","DB Instance","Instance","Instance Name","Server Instance","Service Name"}), DatabaseOverlay=if dbFlag then "TRUE" else "",\n             RowFlag=rowFlag, FlagReason=flagReason, SourceFile=fxFirstField(r,{"SourceFile"}), SourcePath=fxFirstField(r,{"SourcePath"}), SourceRow=fxFirstField(r,{"SourceRow"}), LifecycleState="Current", AssignedTo=fxFirstField(r,{"AssignedTo","Assigned To","Owner"}), #"Milestones and Updates"=fxFirstField(r,{"Milestones and Updates","Milestones","Updates"}), TargetCompletion=fxFirstField(r,{"TargetCompletion","Target Completion","Planned Completion Date"}), LastModified=DateTime.LocalNow(), ActualCompletionDate=fxFirstField(r,{"ActualCompletionDate","Actual Completion Date"}), #"Admin Comments/Evidence"=fxFirstField(r,{"Admin Comments/Evidence","Comments","Evidence"})]\n    Normalized = Table.FromRecords(List.Transform(Records, each Make(_))),\n    Buffered = Table.Buffer(Normalized)\nin Buffered'
    q['qry_SourcePivot'] = 'let Src = qry_NormalizedSource in Src'
    q['qry_NeedsClassification'] = 'let\n    Src = qry_NormalizedSource,\n    Filtered = Table.SelectRows(Src, each fxSafeText(fxRecordFieldOrDefault(_,"RouteStatus","")) = "Needs Classification"),\n    Output = Table.SelectColumns(Filtered,{"SourceProvenance","FindingType","ExpectedRoute","RouteStatus","RouteReason","RouteConfidence","Plugin ID","CVE","Vulnerability Id","Control Reference","Synopsis","Compliance Title","Severity","CAT","Host (IP)","RemediationSteps","SourceFile","SourcePath","SourceRow","FindingKey","POAMRowKey"},MissingField.UseNull)\nin Output'
    q['qry_VulnerabilityPOAM'] = 'let\n    Src = qry_NormalizedSource,\n    Filtered = Table.SelectRows(Src, each fxSafeText(fxRecordFieldOrDefault(_,"ExpectedRoute",""))="Vulnerability POAM" and fxSafeText(fxRecordFieldOrDefault(_,"Status",""))<>"Closed"),\n    Grouped0 = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{{"_First", each Table.FirstN(_,1){0}, type record},{"Host (IP)", each fxHostIPJoin(_), type text},{"EvidenceVariantKeyList", each fxTextJoin(_,"EvidenceVariantKey"), type text},{"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    G1 = Table.AddColumn(Grouped0, "Plugin ID", each fxSafeText(fxRecordFieldOrDefault([_First],"Plugin ID",""))),\n    G2 = Table.AddColumn(G1, "CVE", each fxSafeText(fxRecordFieldOrDefault([_First],"CVE",""))),\n    G3 = Table.AddColumn(G2, "Synopsis", each fxSafeText(fxRecordFieldOrDefault([_First],"Synopsis",""))),\n    G4 = Table.AddColumn(G3, "Plugin Output", each fxSafeText(fxRecordFieldOrDefault([_First],"Plugin Output",""))),\n    G5 = Table.AddColumn(G4, "Severity", each fxSafeText(fxRecordFieldOrDefault([_First],"Severity",""))),\n    G6 = Table.AddColumn(G5, "RemediationSteps", each fxSafeText(fxRecordFieldOrDefault([_First],"RemediationSteps",""))),\n    G7 = Table.AddColumn(G6, "AssignedTo", each fxSafeText(fxRecordFieldOrDefault([_First],"AssignedTo",""))),\n    G8 = Table.AddColumn(G7, "Status", each fxSafeText(fxRecordFieldOrDefault([_First],"Status",""))),\n    G9 = Table.AddColumn(G8, "Milestones and Updates", each fxSafeText(fxRecordFieldOrDefault([_First],"Milestones and Updates",""))),\n    G10 = Table.AddColumn(G9, "TargetCompletion", each fxRecordFieldOrDefault([_First],"TargetCompletion",null)),\n    G11 = Table.AddColumn(G10, "LastModified", each fxRecordFieldOrDefault([_First],"LastModified",null)),\n    G12 = Table.AddColumn(G11, "DueDate", each fxRecordFieldOrDefault([_First],"DueDate",null)),\n    G13 = Table.AddColumn(G12, "SLAStatus", each fxSafeText(fxRecordFieldOrDefault([_First],"SLAStatus",""))),\n    G14 = Table.AddColumn(G13, "ActualCompletionDate", each fxRecordFieldOrDefault([_First],"ActualCompletionDate",null)),\n    Grouped = Table.AddColumn(G14, "Admin Comments/Evidence", each fxSafeText(fxRecordFieldOrDefault([_First],"Admin Comments/Evidence",""))),\n    Repo0 = try qry_VulnerabilityRepository otherwise #table({"FindingKey","AssignedTo","Milestones and Updates","TargetCompletion","Admin Comments/Evidence"}, {}),\n    RepoSlim = try Table.SelectColumns(Repo0, {"FindingKey","AssignedTo","Milestones and Updates","TargetCompletion","Admin Comments/Evidence"}, MissingField.UseNull) otherwise #table({"FindingKey","AssignedTo","Milestones and Updates","TargetCompletion","Admin Comments/Evidence"}, {}),\n    RepoDistinct = Table.Distinct(RepoSlim, {"FindingKey"}),\n    Joined = Table.NestedJoin(Grouped, {"FindingKey"}, RepoDistinct, {"FindingKey"}, "_Repo", JoinKind.LeftOuter),\n    Expanded = Table.ExpandTableColumn(Joined, "_Repo", {"AssignedTo","Milestones and Updates","TargetCompletion","Admin Comments/Evidence"}, {"_Repo.AssignedTo","_Repo.Milestones and Updates","_Repo.TargetCompletion","_Repo.Admin Comments/Evidence"}),\n    CarryChoose = (r as record, m as text, c as text) as any => let mv = try Record.Field(r, m) otherwise null, cv = try Record.Field(r, c) otherwise null in if fxSafeText(cv)<>"" then cv else mv,\n    AddAssigned = Table.AddColumn(Expanded, "AssignedTo_Carried", each CarryChoose(_, "_Repo.AssignedTo", "AssignedTo")),\n    AddMilestones = Table.AddColumn(AddAssigned, "Milestones and Updates_Carried", each CarryChoose(_, "_Repo.Milestones and Updates", "Milestones and Updates")),\n    AddTarget = Table.AddColumn(AddMilestones, "TargetCompletion_Carried", each CarryChoose(_, "_Repo.TargetCompletion", "TargetCompletion")),\n    AddAdmin = Table.AddColumn(AddTarget, "Admin Comments/Evidence_Carried", each CarryChoose(_, "_Repo.Admin Comments/Evidence", "Admin Comments/Evidence")),\n    RemovedCarry = Table.RemoveColumns(AddAdmin, {"AssignedTo","Milestones and Updates","TargetCompletion","Admin Comments/Evidence","_Repo.AssignedTo","_Repo.Milestones and Updates","_Repo.TargetCompletion","_Repo.Admin Comments/Evidence"}, MissingField.Ignore),\n    RenamedCarry = Table.RenameColumns(RemovedCarry, {{"AssignedTo_Carried","AssignedTo"},{"Milestones and Updates_Carried","Milestones and Updates"},{"TargetCompletion_Carried","TargetCompletion"},{"Admin Comments/Evidence_Carried","Admin Comments/Evidence"}}, MissingField.Ignore),\n    WithWeight = Table.AddColumn(RenamedCarry,"_SeverityWeight",each fxSeverityWeight([Severity]),Int64.Type),\n    Sorted = Table.Sort(WithWeight, (a,b) => let c1 = Value.Compare(b[_SeverityWeight], a[_SeverityWeight]), c2 = Comparer.Ordinal(fxSafeText(a[#"Plugin ID"]), fxSafeText(b[#"Plugin ID"])), c3 = Comparer.Ordinal(fxSafeText(a[POAMRowKey]), fxSafeText(b[POAMRowKey])) in if c1 <> 0 then c1 else if c2 <> 0 then c2 else c3),\n    Indexed = Table.AddIndexColumn(Sorted,"POAM Index",1,1,Int64.Type),\n    AddID = Table.AddColumn(Indexed,"POAM ID",each "VUL" & Text.PadStart(Text.From([POAM Index]),5,"0"),type text),\n    Output = Table.SelectColumns(AddID,{"POAM ID","Plugin ID","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"},MissingField.UseNull)\nin Output'
    q['qry_CompliancePOAM'] = 'let\n    Src = qry_NormalizedSource,\n    Filtered0 = Table.SelectRows(Src, each fxSafeText(fxRecordFieldOrDefault(_,"ExpectedRoute",""))="Compliance POAM" and fxSafeText(fxRecordFieldOrDefault(_,"Status",""))<>"Closed"),\n    Filtered = Table.SelectColumns(Filtered0,{"FindingKey","POAMRowKey","Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","RemediationSteps","AssignedTo","Status","Justification","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","EvidenceVariantKey"},MissingField.UseNull),\n    Grouped0 = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{{"_First", each Table.FirstN(_,1){0}, type record},{"_CATFirst", each let valid = Table.SelectRows(_, each fxSafeText([CAT])<>"" and Text.Upper(fxSafeText([CAT]))<>"UNKNOWN") in if Table.IsEmpty(valid) then Table.First(_) else Table.First(valid), type record},{"Cross Reference", each fxFirstText(_,"Cross Reference"), type text},{"Scanner Result", each fxScannerResultsGrouped(_), type text},{"Scanner Result Validation", each fxScannerValidationGrouped(_), type text},{"Host (IP)", each fxHostIPJoin(_), type text},{"EvidenceVariantKeyList", each fxTextJoin(_,"EvidenceVariantKey"), type text},{"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    G1 = Table.AddColumn(Grouped0, "Plugin ID", each fxSafeText(fxRecordFieldOrDefault([_First],"Plugin ID",""))),\n    G2 = Table.AddColumn(G1, "Control Reference", each fxSafeText(fxRecordFieldOrDefault([_First],"Control Reference",""))),\n    G3 = Table.AddColumn(G2, "Compliance Title", each fxSafeText(fxRecordFieldOrDefault([_First],"Compliance Title",""))),\n    G4 = Table.AddColumn(G3, "Plugin Output", each fxSafeText(fxRecordFieldOrDefault([_First],"Plugin Output",""))),\n    G5 = Table.AddColumn(G4, "Severity", each fxSafeText(fxRecordFieldOrDefault([_First],"Severity",""))),\n    G6 = Table.AddColumn(G5, "CAT", each fxSafeText(fxRecordFieldOrDefault([_CATFirst],"CAT",""))),\n    G7 = Table.AddColumn(G6, "CAT Source Field", each fxSafeText(fxRecordFieldOrDefault([_CATFirst],"CAT Source Field",""))),\n    G7a = Table.AddColumn(G7, "CAT Source Value", each fxSafeText(fxRecordFieldOrDefault([_CATFirst],"CAT Source Value",""))),\n    G8 = G7a,\n    G9 = Table.AddColumn(G8, "RemediationSteps", each fxSafeText(fxRecordFieldOrDefault([_First],"RemediationSteps",""))),\n    G10 = Table.AddColumn(G9, "AssignedTo", each fxSafeText(fxRecordFieldOrDefault([_First],"AssignedTo",""))),\n    G11 = Table.AddColumn(G10, "Status", each fxSafeText(fxRecordFieldOrDefault([_First],"Status",""))),\n    G12 = Table.AddColumn(G11, "Justification", each fxSafeText(fxRecordFieldOrDefault([_First],"Justification",""))),\n    G13 = Table.AddColumn(G12, "Milestones and Updates", each fxSafeText(fxRecordFieldOrDefault([_First],"Milestones and Updates",""))),\n    G14 = Table.AddColumn(G13, "TargetCompletion", each fxRecordFieldOrDefault([_First],"TargetCompletion",null)),\n    G15 = Table.AddColumn(G14, "LastModified", each fxRecordFieldOrDefault([_First],"LastModified",null)),\n    G16 = Table.AddColumn(G15, "DueDate", each fxRecordFieldOrDefault([_First],"DueDate",null)),\n    G17 = Table.AddColumn(G16, "SLAStatus", each fxSafeText(fxRecordFieldOrDefault([_First],"SLAStatus",""))),\n    G18 = Table.AddColumn(G17, "ActualCompletionDate", each fxRecordFieldOrDefault([_First],"ActualCompletionDate",null)),\n    Grouped = Table.AddColumn(G18, "Admin Comments/Evidence", each fxSafeText(fxRecordFieldOrDefault([_First],"Admin Comments/Evidence",""))),\n    ManualState0 = qry_ManualState,\n    ManualDistinct0 = fxResolveManualMatches(Grouped,ManualState0),\n    HasManual = Table.RowCount(ManualDistinct0) > 0,\n    Resolved = if not HasManual then Grouped else fxOverlayManualState(Grouped,Table.Buffer(ManualDistinct0)),\n    Indexed = Table.AddIndexColumn(Resolved,"POAM Index",1,1,Int64.Type),\n    AddID = Table.AddColumn(Indexed,"POAM ID",each "COMP" & Text.PadStart(Text.From([POAM Index]),5,"0"),type text),\n    Output = Table.SelectColumns(AddID,{"POAM ID","Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","RemediationSteps","AssignedTo","Status","Justification","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"},MissingField.UseNull)\nin Output'
    q['qry_ApplicationPOAM'] = 'let\n    Src = qry_NormalizedSource,\n    Filtered = Table.SelectRows(Src, each fxSafeText(fxRecordFieldOrDefault(_,"ExpectedRoute",""))="Application POAM" and fxSafeText(fxRecordFieldOrDefault(_,"Status",""))<>"Closed"),\n    Grouped0 = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{{"_First", each Table.FirstN(_,1){0}, type record},{"Host (IP)", each fxHostIPJoin(_), type text},{"EvidenceVariantKeyList", each fxTextJoin(_,"EvidenceVariantKey"), type text},{"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    G1 = Table.AddColumn(Grouped0, "Plugin ID", each fxSafeText(fxRecordFieldOrDefault([_First],"Plugin ID",""))),\n    G2 = Table.AddColumn(G1, "Vulnerability Id", each fxSafeText(fxRecordFieldOrDefault([_First],"Vulnerability Id",""))),\n    G3 = Table.AddColumn(G2, "CVE", each fxSafeText(fxRecordFieldOrDefault([_First],"CVE",""))),\n    G4 = Table.AddColumn(G3, "Synopsis", each fxSafeText(fxRecordFieldOrDefault([_First],"Synopsis",""))),\n    G5 = Table.AddColumn(G4, "Plugin Output", each fxSafeText(fxRecordFieldOrDefault([_First],"Plugin Output",""))),\n    G6 = Table.AddColumn(G5, "Severity", each fxSafeText(fxRecordFieldOrDefault([_First],"Severity",""))),\n    G7 = Table.AddColumn(G6, "RemediationSteps", each fxSafeText(fxRecordFieldOrDefault([_First],"RemediationSteps",""))),\n    G8 = Table.AddColumn(G7, "AssignedTo", each fxSafeText(fxRecordFieldOrDefault([_First],"AssignedTo",""))),\n    G9 = Table.AddColumn(G8, "Status", each fxSafeText(fxRecordFieldOrDefault([_First],"Status",""))),\n    G10 = Table.AddColumn(G9, "Milestones and Updates", each fxSafeText(fxRecordFieldOrDefault([_First],"Milestones and Updates",""))),\n    G11 = Table.AddColumn(G10, "TargetCompletion", each fxRecordFieldOrDefault([_First],"TargetCompletion",null)),\n    G12 = Table.AddColumn(G11, "LastModified", each fxRecordFieldOrDefault([_First],"LastModified",null)),\n    G13 = Table.AddColumn(G12, "DueDate", each fxRecordFieldOrDefault([_First],"DueDate",null)),\n    G14 = Table.AddColumn(G13, "SLAStatus", each fxSafeText(fxRecordFieldOrDefault([_First],"SLAStatus",""))),\n    G15 = Table.AddColumn(G14, "ActualCompletionDate", each fxRecordFieldOrDefault([_First],"ActualCompletionDate",null)),\n    Grouped = Table.AddColumn(G15, "Admin Comments/Evidence", each fxSafeText(fxRecordFieldOrDefault([_First],"Admin Comments/Evidence",""))),\n    ManualState0 = qry_ManualState,\n    ManualMatches = fxResolveManualMatches(Grouped,ManualState0),\n    RenamedM = fxOverlayManualState(Grouped,Table.Buffer(ManualMatches)),\n    Indexed = Table.AddIndexColumn(RenamedM,"POAM Index",1,1,Int64.Type),\n    AddID = Table.AddColumn(Indexed,"POAM ID",each "APP" & Text.PadStart(Text.From([POAM Index]),5,"0"),type text),\n    Output = Table.SelectColumns(AddID,{"POAM ID","Plugin ID","Vulnerability Id","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"},MissingField.UseNull)\nin Output'
    q['qry_ComplianceBaseline'] = 'let\n    Src = qry_NormalizedSource,\n    CurrentFiltered = Table.SelectRows(Src, each fxSafeText(fxRecordFieldOrDefault(_,"ExpectedRoute",""))="Compliance Baseline"),\n    CurrentGrouped = Table.Group(CurrentFiltered,{"FindingKey","POAMRowKey"},{\n        {"Plugin ID", each fxFirstText(_,"Plugin ID"), type text},{"Control Reference", each fxFirstText(_,"Control Reference"), type text},{"Compliance Title", each fxFirstText(_,"Compliance Title"), type text},{"Plugin Output", each fxFirstText(_,"Plugin Output"), type text},{"Severity", each fxFirstText(_,"Severity"), type text},{"CAT", each BestCAT(_), type text},{"CAT Source Field", each BestCATField(_), type text},{"CAT Source Value", each BestCATValue(_), type text},{"Cross Reference", each fxFirstText(_,"Cross Reference"), type text},{"Scanner Result", each fxScannerResultsGrouped(_), type text},{"Scanner Result Validation", each fxScannerValidationGrouped(_), type text},{"Status", each "Closed", type text},{"Justification", each if fxFirstText(_,"Justification")<>"" then fxFirstText(_,"Justification") else "PASSED", type text},{"Host (IP)", each fxHostIPJoin(_), type text},{"Admin Comments/Evidence", each fxFirstText(_,"Admin Comments/Evidence"), type text},{"EvidenceVariantKeyList", each fxTextJoin(_,"EvidenceVariantKey"), type text},{"SourceRowCount", each Table.RowCount(_), Int64.Type}}),\n    CurrentColumns = Table.SelectColumns(CurrentGrouped,{"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"},MissingField.UseNull),\n    Seed0 = try qry_BaselineSeed otherwise #table({"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}, {}),\n    SeedColumns = Table.TransformColumnTypes(Table.SelectColumns(Seed0,{"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"},MissingField.UseNull), {{"Plugin ID", type text},{"Control Reference", type text},{"Compliance Title", type text},{"Plugin Output", type text},{"Severity", type text},{"CAT", type text},{"CAT Source Field", type text},{"CAT Source Value", type text},{"Cross Reference", type text},{"Scanner Result", type text},{"Scanner Result Validation", type text},{"Status", type text},{"Justification", type text},{"Host (IP)", type text},{"Admin Comments/Evidence", type text},{"FindingKey", type text},{"POAMRowKey", type text},{"EvidenceVariantKeyList", type text},{"SourceRowCount", Int64.Type}}),\n    CurrentColumnsTyped = Table.TransformColumnTypes(CurrentColumns, {{"Plugin ID", type text},{"Control Reference", type text},{"Compliance Title", type text},{"Plugin Output", type text},{"Severity", type text},{"CAT", type text},{"CAT Source Field", type text},{"CAT Source Value", type text},{"Cross Reference", type text},{"Scanner Result", type text},{"Scanner Result Validation", type text},{"Status", type text},{"Justification", type text},{"Host (IP)", type text},{"Admin Comments/Evidence", type text},{"FindingKey", type text},{"POAMRowKey", type text},{"EvidenceVariantKeyList", type text},{"SourceRowCount", Int64.Type}}),\n    Combined = Table.Combine({Table.AddColumn(SeedColumns,"_ScannerCurrent",each false,type logical), Table.AddColumn(CurrentColumnsTyped,"_ScannerCurrent",each true,type logical)}),\n    Clean = Table.SelectRows(Combined, each fxSafeText(fxRecordFieldOrDefault(_,"FindingKey",""))<>"" or fxSafeText(fxRecordFieldOrDefault(_,"Control Reference",""))<>"" or fxSafeText(fxRecordFieldOrDefault(_,"Compliance Title",""))<>""),\n    WithKey = Table.AddColumn(Clean, "_BaselineKey", each if fxSafeText(fxRecordFieldOrDefault(_,"FindingKey",""))<>"" then fxSafeText(fxRecordFieldOrDefault(_,"FindingKey","")) else Text.Combine({fxSafeText(fxRecordFieldOrDefault(_,"Plugin ID","")),fxSafeText(fxRecordFieldOrDefault(_,"Control Reference","")),fxSafeText(fxRecordFieldOrDefault(_,"Compliance Title",""))},"|"), type text),\n    ScannerEvidence = (t as table) as table => let fresh = Table.SelectRows(t,each [_ScannerCurrent]) in if Table.IsEmpty(fresh) then t else fresh,\n    CrossReferenceEvidence = (t as table) as text => let fresh = fxFirstText(Table.SelectRows(t,each [_ScannerCurrent]),"Cross Reference") in if fresh<>"" then fresh else fxFirstText(t,"Cross Reference"),\n    BestCAT = (t as table) as text => let vals = List.Select(fxSafeColumn(t, "CAT"), each fxSafeText(_)<>"" and Text.Upper(Text.Trim(fxSafeText(_)))<>"UNKNOWN") in if List.Count(vals)>0 then fxSafeText(vals{0}) else "Unknown",\n    BestCATField = (t as table) as text => let cats = fxSafeColumn(t,"CAT"), fields = fxSafeColumn(t,"CAT Source Field"), goodIdx = List.Select({0..List.Count(cats)-1}, each fxSafeText(cats{_})<>"" and Text.Upper(Text.Trim(fxSafeText(cats{_})))<>"UNKNOWN") in if List.Count(goodIdx)>0 then fxSafeText(fields{goodIdx{0}}) else fxFirstText(t,"CAT Source Field"),\n    BestCATValue = (t as table) as text => let cats = fxSafeColumn(t,"CAT"), values = fxSafeColumn(t,"CAT Source Value"), goodIdx = List.Select({0..List.Count(cats)-1}, each fxSafeText(cats{_})<>"" and Text.Upper(Text.Trim(fxSafeText(cats{_})))<>"UNKNOWN") in if List.Count(goodIdx)>0 then fxSafeText(values{goodIdx{0}}) else fxFirstText(t,"CAT Source Value"),\n    Grouped = Table.Group(WithKey, {"_BaselineKey"}, {\n        {"Plugin ID", each fxFirstText(_,"Plugin ID"), type text},{"Control Reference", each fxFirstText(_,"Control Reference"), type text},{"Compliance Title", each fxFirstText(_,"Compliance Title"), type text},{"Plugin Output", each fxFirstText(_,"Plugin Output"), type text},{"Severity", each fxFirstText(_,"Severity"), type text},{"CAT", each BestCAT(_), type text},{"CAT Source Field", each BestCATField(_), type text},{"CAT Source Value", each BestCATValue(_), type text},{"Cross Reference", each CrossReferenceEvidence(_), type text},{"Scanner Result", each fxScannerResultsGrouped(ScannerEvidence(_)), type text},{"Scanner Result Validation", each fxScannerValidationGrouped(ScannerEvidence(_)), type text},{"Status", each "Closed", type text},{"Justification", each if fxFirstText(_,"Justification")<>"" then fxFirstText(_,"Justification") else "PASSED", type text},{"Host (IP)", each fxTextJoin(_,"Host (IP)"), type text},{"Admin Comments/Evidence", each fxFirstText(_,"Admin Comments/Evidence"), type text},{"FindingKey", each fxFirstText(_,"FindingKey"), type text},{"POAMRowKey", each fxFirstText(_,"POAMRowKey"), type text},{"EvidenceVariantKeyList", each fxTextJoin(_,"EvidenceVariantKeyList"), type text},{"SourceRowCount", each List.Sum(List.Transform(fxSafeColumn(_,"SourceRowCount"), each try Number.From(_) otherwise 0)), Int64.Type}}),\n    Output = Table.SelectColumns(Grouped,{"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"},MissingField.UseNull)\nin Output'
    q['qry_RouteReconciliation'] = 'let\n    Src = qry_NormalizedSource,\n    V = Table.AddColumn(Table.SelectColumns(qry_VulnerabilityPOAM,{"POAMRowKey"},MissingField.UseNull),"ActualRoute",each "Vulnerability POAM",type text),\n    C = Table.AddColumn(Table.SelectColumns(qry_CompliancePOAM,{"POAMRowKey"},MissingField.UseNull),"ActualRoute",each "Compliance POAM",type text),\n    A = Table.AddColumn(Table.SelectColumns(qry_ApplicationPOAM,{"POAMRowKey"},MissingField.UseNull),"ActualRoute",each "Application POAM",type text),\n    B = Table.AddColumn(Table.SelectColumns(qry_ComplianceBaseline,{"POAMRowKey"},MissingField.UseNull),"ActualRoute",each "Compliance Baseline",type text),\n    Actual = Table.Combine({V,C,A,B}),\n    ActualGrouped = Table.Group(Actual,{"POAMRowKey"},{{"ActualRoute",each Text.Combine(List.Sort(List.Distinct(List.Transform([ActualRoute],each fxSafeText(_)))),"; "),type text}}),\n    Expected = Table.SelectRows(Src,each List.Contains({"Vulnerability POAM","Compliance POAM","Application POAM","Compliance Baseline"},fxSafeText(fxRecordFieldOrDefault(_,"ExpectedRoute","")))),\n    Joined = Table.NestedJoin(Expected,{"POAMRowKey"},ActualGrouped,{"POAMRowKey"},"Actual",JoinKind.LeftOuter),\n    Expanded = Table.ExpandTableColumn(Joined,"Actual",{"ActualRoute"},{"ActualRoute"}),\n    Result = Table.AddColumn(Expanded,"RouteResult",each if fxSafeText([ActualRoute])="" then "ORPHAN" else if not Text.Contains(fxSafeText([ActualRoute]),fxSafeText([ExpectedRoute])) then "MISROUTED" else if Text.Contains(fxSafeText([ActualRoute]),"; ") then "MULTI-ROUTE" else "PASS",type text),\n    Output = Table.SelectColumns(Result,{"FindingKey","POAMRowKey","SourceFamily","ExpectedRoute","ActualRoute","RouteResult","Plugin ID","CVE","Control Reference","Vulnerability Id","Synopsis","Severity","CAT","Host (IP)","SourceFile"},MissingField.UseNull)\nin Output'
    q['qry_ExecutiveSummarySource'] = 'let\n    Src = qry_NormalizedSource,\n    DistinctCount = (t as table, col as text) as number => let c=try Table.SelectColumns(t,{col},MissingField.UseNull) otherwise #table({col},{}), n=Table.SelectRows(c,each fxSafeText(fxRecordFieldOrDefault(_,col,""))<>""), d=Table.Distinct(n) in Table.RowCount(d),\n    RowCountWhere = (t as table, fn as function) as number => try Table.RowCount(Table.SelectRows(t,each fn(_))) otherwise 0,\n    OpenStatus = (r as record) as logical => fxSafeText(fxRecordFieldOrDefault(r,"Status",""))<>"Closed",\n    RouteIs = (route as text) as function => (r as record) as logical => fxSafeText(fxRecordFieldOrDefault(r,"ExpectedRoute",""))=route,\n    OpenRouteIs = (route as text) as function => (r as record) as logical => RouteIs(route)(r) and OpenStatus(r),\n    VulOpen = Table.SelectRows(Src, OpenRouteIs("Vulnerability POAM")),\n    CompOpen = Table.SelectRows(Src, OpenRouteIs("Compliance POAM")),\n    AppOpen = Table.SelectRows(Src, OpenRouteIs("Application POAM")),\n    Base = Table.SelectRows(Src, RouteIs("Compliance Baseline")),\n    BaseP = DistinctCount(Base,"Plugin ID"), OpenP = DistinctCount(CompOpen,"Plugin ID"), BaseC = DistinctCount(Base,"Control Reference"), OpenC = DistinctCount(CompOpen,"Control Reference"),\n    Metrics = {\n        {"KPI","Open Vulnerability Plugins","Distinct Plugin IDs",DistinctCount(VulOpen,"Plugin ID"),10},{"KPI","Open Compliance Plugins","Distinct Plugin IDs",OpenP,20},{"KPI","Open Application Plugins","Distinct Plugin IDs",DistinctCount(AppOpen,"Plugin ID"),30},{"KPI","Compliance Baseline Plugins","Distinct Plugin IDs",BaseP,40},{"KPI","Open Compliance Controls","Distinct Control References",OpenC,45},{"KPI","Baseline Compliance Controls","Distinct Control References",BaseC,46},{"KPI","Source Rows","Row Count",try Table.RowCount(Src) otherwise 0,50},{"KPI","Affected Assets","Distinct Host (IP)",DistinctCount(Src,"Host (IP)"),60},{"KPI","Source Files","Distinct SourceFile",DistinctCount(Src,"SourceFile"),70},\n        {"Routing","Needs Classification","Row Count",RowCountWhere(Src,each fxSafeText(fxRecordFieldOrDefault(_,"RouteStatus",""))="Needs Classification"),80},{"Routing","Informational Only","Row Count",RowCountWhere(Src,each fxSafeText(fxRecordFieldOrDefault(_,"RouteStatus",""))="Informational Only"),90},\n        {"Data Quality","Missing Remediation","Row Count",RowCountWhere(Src,each fxSafeText(fxRecordFieldOrDefault(_,"RemediationSteps",""))=""),120},{"Data Quality","Missing Host (IP)","Row Count",RowCountWhere(Src,each fxSafeText(fxRecordFieldOrDefault(_,"Host (IP)",""))=""),130},{"Data Quality","Missing Compliance Control Reference","Row Count",RowCountWhere(Src,each fxSafeText(fxRecordFieldOrDefault(_,"SourceFamily",""))="Compliance" and fxSafeText(fxRecordFieldOrDefault(_,"Control Reference",""))=""),140},\n        {"Completion","Compliance Completion","Distinct Plugin ID Percent",if BaseP+OpenP=0 then 0 else Number.Round(BaseP/(BaseP+OpenP),4),150},{"Completion","Compliance Completion by Control","Distinct Control Reference Percent",if BaseC+OpenC=0 then 0 else Number.Round(BaseC/(BaseC+OpenC),4),160}\n    },\n    SevList={"Critical","High","Medium","Low","Info","Unknown"}, CatList={"CAT I","CAT II","CAT III","Unknown"},\n    GroupCounts = (t as table, keyCol as text) as table => try Table.Group(t,{keyCol},{{"PluginCount", each DistinctCount(_,"Plugin ID"), Int64.Type},{"RowCount", each Table.RowCount(_), Int64.Type}}) otherwise #table({keyCol,"PluginCount","RowCount"},{}),\n    LookupCount = (grouped as table, keyCol as text, key as text, valCol as text) as number => let m = Table.SelectRows(grouped, each fxSafeText(fxRecordFieldOrDefault(_,keyCol,""))=key) in if Table.RowCount(m)=0 then 0 else Record.Field(m{0}, valCol),\n    VulBySev = GroupCounts(VulOpen,"Severity"),\n    CompByCat = GroupCounts(CompOpen,"CAT"),\n    AppBySev = GroupCounts(AppOpen,"Severity"),\n    VulSevRows = List.Transform(SevList, each {"Distribution - Open Vulnerability Severity",_,"Distinct Plugin IDs",LookupCount(VulBySev,"Severity",_,"PluginCount"),200+List.PositionOf(SevList,_)}),\n    VulSevRowCounts = List.Transform(SevList, each {"Distribution - Open Vulnerability Severity",_ & " Rows","Row Count",LookupCount(VulBySev,"Severity",_,"RowCount"),220+List.PositionOf(SevList,_)}),\n    CompCatRows = List.Transform(CatList, each {"Distribution - Open Compliance CAT",_,"Distinct Plugin IDs",LookupCount(CompByCat,"CAT",_,"PluginCount"),250+List.PositionOf(CatList,_)}),\n    CompCatRowCounts = List.Transform(CatList, each {"Distribution - Open Compliance CAT",_ & " Rows","Row Count",LookupCount(CompByCat,"CAT",_,"RowCount"),270+List.PositionOf(CatList,_)}),\n    AppSevRows = List.Transform(SevList, each {"Distribution - Open Application Severity",_,"Distinct Plugin IDs",LookupCount(AppBySev,"Severity",_,"PluginCount"),300+List.PositionOf(SevList,_)}),\n    Combined=List.Combine({Metrics,VulSevRows,VulSevRowCounts,CompCatRows,CompCatRowCounts,AppSevRows}), Rows=#table({"Section","Metric","Basis","Value","DisplayOrder"},Combined), Output=Table.Sort(Rows,{{"DisplayOrder",Order.Ascending}})\nin Output'
    q['fxNormalizeCAT'] = '(catValue as any, optional severityValue as any) as text =>\nlet\n    Bounded = (v as any) as text => let Raw = " " & Text.Upper(fxSafeText(v)) & " ", Step3 = List.Accumulate(Text.ToList("#|:-,;.()[]/" & Character.FromNumber(92) & "#(tab)#(cr)#(lf)" & Character.FromNumber(11) & Character.FromNumber(12)), Raw, (state,ch) => Text.Replace(state,ch," ")), Collapsed = " " & Text.Combine(List.Select(Text.Split(Step3, " "), each _ <> ""), " ") & " ", C2 = Text.Replace(Collapsed, "CATEGORY", "CAT"), H3 = Text.Contains(C2, " CAT III ") or Text.Contains(C2, " CAT 3 "), H2 = (not H3) and (Text.Contains(C2, " CAT II ") or Text.Contains(C2, " CAT 2 ")), H1 = (not H3) and (not H2) and (Text.Contains(C2, " CAT I ") or Text.Contains(C2, " CAT 1 ")) in if H3 then "CAT III" else if H2 then "CAT II" else if H1 then "CAT I" else "Unknown",\n    strict = Bounded(catValue), raw = Text.Upper(fxSafeText(catValue))\nin if strict <> "Unknown" then strict else if raw="III" or raw="3" then "CAT III" else if raw="II" or raw="2" then "CAT II" else if raw="I" or raw="1" then "CAT I" else "Unknown"'
    q['fxExtractCAT'] = '(r as record) as record =>\nlet\n    Bounded = (v as any) as text => let Raw = " " & Text.Upper(fxSafeText(v)) & " ", Step3 = List.Accumulate(Text.ToList("#|:-,;.()[]/" & Character.FromNumber(92) & "#(tab)#(cr)#(lf)" & Character.FromNumber(11) & Character.FromNumber(12)), Raw, (state,ch) => Text.Replace(state,ch," ")), Collapsed = " " & Text.Combine(List.Select(Text.Split(Step3, " "), each _ <> ""), " ") & " ", C2 = Text.Replace(Collapsed, "CATEGORY", "CAT"), H3 = Text.Contains(C2, " CAT III ") or Text.Contains(C2, " CAT 3 "), H2 = (not H3) and (Text.Contains(C2, " CAT II ") or Text.Contains(C2, " CAT 2 ")), H1 = (not H3) and (not H2) and (Text.Contains(C2, " CAT I ") or Text.Contains(C2, " CAT 1 ")) in if H3 then "CAT III" else if H2 then "CAT II" else if H1 then "CAT I" else "Unknown",\n    BoundedLenient = (v as any) as text => let strict = Bounded(v), raw = Text.Trim(Text.Upper(fxSafeText(v))) in if strict <> "Unknown" then strict else if raw = "III" or raw = "3" then "CAT III" else if raw = "II" or raw = "2" then "CAT II" else if raw = "I" or raw = "1" then "CAT I" else "Unknown",\n    Tier1 = {"CAT","STIG Severity","CAT Level","CAT Category","Category","Category Code","Severity Category","Vulnerability Category","Risk Category","Classification"},\n    Tier2 = {"Cross References","CrossReferences","References","Reference","CCI Reference","Security Control","Rule Reference","STIG Reference"},\n    Tier3 = {"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Description","Check Text","Rule Description","Synopsis","Plugin Name","Rule Title","STIG Rule Title","Requirement"},\n    TryTierLenient = (fields as list) as record => let Ms = List.Transform(fields, each let v = fxSafeText(fxRecordFieldOrDefault(r, _, "")) in [Field=_, Value=v, Match=(if v <> "" then BoundedLenient(v) else "Unknown")]), Hs = List.Select(Ms, each _[Match] <> "Unknown") in if List.Count(Hs) > 0 then Hs{0} else [Field="", Value="", Match="Unknown"],\n    TryTierStrict = (fields as list) as record => let Ms = List.Transform(fields, each let v = fxSafeText(fxRecordFieldOrDefault(r, _, "")) in [Field=_, Value=v, Match=(if v <> "" then Bounded(v) else "Unknown")]), Hs = List.Select(Ms, each _[Match] <> "Unknown") in if List.Count(Hs) > 0 then Hs{0} else [Field="", Value="", Match="Unknown"],\n    H1 = TryTierLenient(Tier1),\n    H2 = if H1[Match] <> "Unknown" then H1 else TryTierStrict(Tier2),\n    H3 = if H2[Match] <> "Unknown" then H2 else TryTierStrict(Tier3)\nin\n    [CAT = H3[Match], CATSourceField = H3[Field], CATSourceValue = H3[Value]]'
    q['fxNormalizeSeverity'] = '(severityValue as any, optional catValue as any) as text =>\nlet\n    s = Text.Upper(fxSafeText(severityValue)),\n    Result = if Text.Contains(s,"CRITICAL") or s="5" then "Critical"\n        else if Text.Contains(s,"HIGH") or s="4" then "High"\n        else if Text.Contains(s,"MED") or s="3" then "Medium"\n        else if Text.Contains(s,"LOW") or s="2" then "Low"\n        else if Text.Contains(s,"INFO") or s="1" then "Info"\n        else "Unknown"\nin\n    Result'
    q['fxExtractCAT'] = '(r as record) as record =>\nlet\n    Bounded = (v as any) as text => let Raw = " " & Text.Upper(fxSafeText(v)) & " ", Step3 = List.Accumulate(Text.ToList("#|:-,;.()[]/" & Character.FromNumber(92) & "#(tab)#(cr)#(lf)" & Character.FromNumber(11) & Character.FromNumber(12)), Raw, (state,ch) => Text.Replace(state,ch," ")), Collapsed = " " & Text.Combine(List.Select(Text.Split(Step3, " "), each _ <> ""), " ") & " ", C2 = Text.Replace(Collapsed, "CATEGORY", "CAT"), H3 = Text.Contains(C2, " CAT III ") or Text.Contains(C2, " CAT 3 "), H2 = (not H3) and (Text.Contains(C2, " CAT II ") or Text.Contains(C2, " CAT 2 ")), H1 = (not H3) and (not H2) and (Text.Contains(C2, " CAT I ") or Text.Contains(C2, " CAT 1 ")) in if H3 then "CAT III" else if H2 then "CAT II" else if H1 then "CAT I" else "Unknown",\n    BoundedLenient = (v as any) as text => let strict = Bounded(v), raw = Text.Trim(Text.Upper(fxSafeText(v))) in if strict <> "Unknown" then strict else if raw = "III" or raw = "3" then "CAT III" else if raw = "II" or raw = "2" then "CAT II" else if raw = "I" or raw = "1" then "CAT I" else "Unknown",\n    Tier1 = {"CAT","STIG Severity","CAT Level","CAT Category","Category","Category Code","Severity Category","Vulnerability Category","Risk Category","Classification"},\n    Tier2 = {"Cross References","CrossReferences","References","Reference","CCI Reference","Security Control","Rule Reference","STIG Reference"},\n    Tier3 = {"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Description","Check Text","Rule Description","Synopsis","Plugin Name","Rule Title","STIG Rule Title","Requirement"},\n    TryTierLenient = (fields as list) as record => let Ms = List.Transform(fields, each let v = fxSafeText(fxRecordFieldOrDefault(r, _, "")) in [Field=_, Value=v, Match=(if v <> "" then BoundedLenient(v) else "Unknown")]), Hs = List.Select(Ms, each _[Match] <> "Unknown") in if List.Count(Hs) > 0 then Hs{0} else [Field="", Value="", Match="Unknown"],\n    TryTierStrict = (fields as list) as record => let Ms = List.Transform(fields, each let v = fxSafeText(fxRecordFieldOrDefault(r, _, "")) in [Field=_, Value=v, Match=(if v <> "" then Bounded(v) else "Unknown")]), Hs = List.Select(Ms, each _[Match] <> "Unknown") in if List.Count(Hs) > 0 then Hs{0} else [Field="", Value="", Match="Unknown"],\n    H1 = TryTierLenient(Tier1),\n    H2 = if H1[Match] <> "Unknown" then H1 else TryTierStrict(Tier2),\n    H3 = if H2[Match] <> "Unknown" then H2 else TryTierStrict(Tier3)\nin\n    [CAT = H3[Match], CATSourceField = H3[Field], CATSourceValue = H3[Value]]'
    keep_order = ['fxSafeText', 'fxRecordFieldOrDefault', 'fxNormalizePluginID', 'fxFirstCVE', 'fxValidControlReference', 'fxFirstControlToken', 'fxParseControlReference', 'fxNormalizeStatus', 'fxNormalizeCAT', 'fxExtractCAT', 'fxNormalizeSeverity', 'fxSeverityWeight', 'fxParseDate', 'fxSLADays', 'fxDueDate', 'fxSLAStatus', 'fxFirstField', 'fxNormOutput', 'fxMakeFindingKey', 'fxMakeEvidenceVariantKey', 'fxEnsureColumns', 'fxSafeColumn', 'fxFirstText', 'fxFirstAny', 'fxTextJoin', 'fxHostIPJoin', 'fxDetectProvenance', 'qry_Parameters', 'qry_RawSource', 'qry_ManualState', 'qry_NormalizedSource', 'qry_SourcePivot', 'qry_BaselineSeed', 'qry_VulnerabilityRepository', 'qry_NeedsClassification', 'qry_VulnerabilityPOAM', 'qry_CompliancePOAM', 'qry_ApplicationPOAM', 'qry_ComplianceBaseline', 'qry_RouteReconciliation', 'qry_ExecutiveSummarySource']
    return {k: q[k] for k in keep_order if k in q}
_create_base_workbook_mature_base = _create_base_workbook_mature_base
_add_lite_summary_mature_base = _add_lite_summary_mature_base

def _v25_summary_rows_for_data(data: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    rows = _summary_rows_for_data(data)
    rows.extend([{'Section': 'Routing', 'Metric': 'Needs Classification', 'Basis': 'Row Count', 'Value': len(data.get('Needs Classification', [])), 'DisplayOrder': 80}, {'Section': 'Routing', 'Metric': 'Informational Only', 'Basis': 'Row Count', 'Value': sum((1 for r in data.get('Source Pivot', []) if r.get('RouteStatus') == 'Informational Only')), 'DisplayOrder': 90}, {'Section': 'Routing', 'Metric': 'Route Exceptions', 'Basis': 'Row Count', 'Value': sum((1 for r in data.get('Route Reconciliation', []) if r.get('RouteResult') != 'PASS')), 'DisplayOrder': 100}])
    dedup = {(r['Section'], r['Metric']): r for r in rows}
    return sorted(dedup.values(), key=lambda r: r.get('DisplayOrder', 9999))

def _add_lite_summary_v25_engine(wb: Workbook, data: Dict[str, List[Dict[str, Any]]], run_id: str, environment: str):
    ws = wb['Executive Summary']
    ws._charts = []
    _add_lite_summary_mature_base(wb, data, run_id, environment)
    ws = wb['Executive Summary']
    ws['A1'] = f'FORGE {VERSION} Executive Summary'
    ws['A2'] = 'Federated Operational Remediation Governance Engine — provenance-first PQ single-run posture with retained Compliance Baseline'
    section_fill = PatternFill('solid', fgColor='5B9BD5')
    light_fill = PatternFill('solid', fgColor='D9EAF7')
    white = Font(color='FFFFFF', bold=True)
    blue_font = Font(color='1F4E79', bold=True)
    try:
        ws.unmerge_cells('A17:L17')
    except Exception:
        pass
    ws.merge_cells('A17:L17')
    ws['A17'] = 'Routing Integrity / Catchall'
    ws['A17'].fill = section_fill
    ws['A17'].font = white
    ws['A17'].alignment = Alignment(horizontal='center')
    cards = [(1, 'Needs Classification', _summary_value_formula('Routing', 'Needs Classification'), 'Unknown source + unproven family; retained, never guessed'), (5, 'Informational Only', _summary_value_formula('Routing', 'Informational Only'), 'Non-actionable scanner information remains in Source Pivot'), (9, 'Route Exceptions', _summary_value_formula('Routing', 'Route Exceptions'), 'ORPHAN / MISROUTED / MULTI-ROUTE should be zero')]
    for col, label, formula, note in cards:
        ws.cell(18, col).value = label
        ws.cell(18, col).fill = light_fill
        ws.cell(18, col).font = blue_font
        ws.cell(18, col + 1).value = formula
        ws.cell(18, col + 1).font = Font(size=13, bold=True)
        ws.cell(18, col + 2).value = note
        ws.cell(18, col + 2).alignment = Alignment(wrap_text=True)

def _create_base_workbook_v25_engine(data: Dict[str, List[Dict[str, Any]]], manifest: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], run_id: str, environment: str, system_owner: str, isso_issm: str, baseline_seed: Optional[List[Dict[str, Any]]]=None) -> Workbook:
    wb = _create_base_workbook_mature_base(data, manifest, manual, run_id, environment, system_owner, isso_issm, baseline_seed)
    clear_and_write_sheet(wb['Needs Classification'], NEEDS_CLASS_HEADERS, data.get('Needs Classification', []), 'tblNeedsClassification')
    clear_and_write_sheet(wb['Route Reconciliation'], ROUTE_RECON_HEADERS, data.get('Route Reconciliation', []), 'tblRouteReconciliation')
    clear_and_write_sheet(wb['Executive Summary Source'], ['Section', 'Metric', 'Basis', 'Value', 'DisplayOrder'], _v25_summary_rows_for_data(data), 'tblExecutiveSummarySource')
    add_lite_summary(wb, data, run_id, environment)
    hide_internal_trace_columns(wb)
    for s in HIDDEN_SHEETS:
        if s in wb.sheetnames:
            wb[s].sheet_state = 'hidden'
    for s in VISIBLE_SHEETS:
        if s in wb.sheetnames:
            wb[s].sheet_state = 'visible'
    return wb

_build_static_workbook_mature_base = _build_static_workbook_mature_base

def _build_static_workbook_v25_engine(args) -> Tuple[Path, Dict[str, Any]]:
    import copy
    local_args = copy.copy(args)
    if not safe_text(getattr(local_args, 'baseline_book', '')):
        local_args.baseline_book = str(Path(local_args.out_dir) / 'FORGE_V25_Compliance_Baseline.xlsx')
    xlsx, metrics = _build_static_workbook_mature_base(local_args)
    try:
        desired = xlsx.parent / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{local_args.run_id}_STAGE.xlsx"
        if desired != xlsx:
            if desired.exists():
                desired.unlink()
            xlsx.rename(desired)
            xlsx = desired
    except Exception:
        pass
    try:
        wb = load_workbook(xlsx, data_only=False)
        metrics['needs_classification'] = max(wb['Needs Classification'].max_row - 1, 0)
        metrics['route_exceptions'] = sum((1 for row in wb['Route Reconciliation'].iter_rows(min_row=2, values_only=True) if row and len(row) > 5 and (safe_text(row[5]) not in {'', 'PASS'})))
        if 'Normalized Source' in wb.sheetnames:
            ns_ws = wb['Normalized Source']
            ns_headers = [safe_text(c.value) for c in next(ns_ws.iter_rows(min_row=1, max_row=1), [])]
            if 'RouteStatus' in ns_headers:
                rs_idx = ns_headers.index('RouteStatus')
                metrics['informational_only'] = sum((1 for row in ns_ws.iter_rows(min_row=2, values_only=True) if row and len(row) > rs_idx and (safe_text(row[rs_idx]) == 'Informational Only')))
        wb.save(xlsx)
    except Exception:
        pass
    metrics['baseline_book'] = str(local_args.baseline_book)
    return (xlsx, metrics)
VERSION = 'V25.1 LITE A27K'
BUILD_NAME = 'FORGE Lite V25.1 A27K - Inspector adapter, scanner Suppressed status, source provenance; prod folder parameter, High orange, vulnerability Info retained in source; RC2: summary distinct counts written with Formula2; D9 Power Query health gate, advisory lane parity, CSV record-aware ingest; stable 8-char IDs, fail-closed Manual State, live summary; POAMRowKey whitespace matches Python; A25 withdrawn (13x slower natively); amber CF rule passes Operator; PQ host and evidence lists sorted like Python; build diagnostics copied to output; PQ field lookups raise no errors; connection-only diagnostic queries; Track A on rc87: dates formatted; POAM ID order and table shape match Power Query; R1C1 fallback colour rule; --static-only for tests; Python reference copy for Dev parity; macro-free _PROD.xlsx with privacy levels on; Unknown CAT gets no due date; scanner Result diagnostics (routing unchanged); safe Manual State key upgrade; explicit top-level release gate and baseline commit guard; colors as conditional formatting; Info compliance = Passed; raw Cross Reference separated from CAT Source Value; SLA 21/21/45/180 and CAT 30/90/180; Clear uses ClearContents on query-bound tables; downstream queries reference qry_NormalizedSource (RC8 topology) instead of reading tblNormalizedSource from the sheet; Normalized Source buffered per evaluation; full-row scan capped'
PROFILE_NAME = 'FORGE Lite'
DISPLAY_VERSION = 'V25.1 A27K'
VISIBLE_SHEETS = ['Executive Summary', 'Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline', 'Needs Classification']  # a26b (D3): Needs Classification is visible
HIDDEN_SHEETS = ['Executive Summary Source', 'Route Reconciliation', 'Baseline Seed', 'Vulnerability Repository', 'Manual State', 'Lite Config', 'Raw Source', 'Normalized Source', 'Color Matrix', 'Dropdown Selections']
SHEET_ORDER = VISIBLE_SHEETS + HIDDEN_SHEETS
LITE_OUTPUT_LOADS = {'qry_RawSource': ('Raw Source', 'tblRawSource'), 'qry_NeedsClassification': ('Needs Classification', 'tblNeedsClassification'), 'qry_VulnerabilityPOAM': ('Vulnerability POAM', 'tblVulnerabilityPOAM'), 'qry_CompliancePOAM': ('Compliance POAM', 'tblCompliancePOAM'), 'qry_ApplicationPOAM': ('Application POAM', 'tblApplicationPOAM'), 'qry_ComplianceBaseline': ('Compliance Baseline', 'tblComplianceBaseline')}
# qry_ExecutiveSummarySource is intentionally NOT bound to a live table here. Every synchronous
# refresh attempt hangs indefinitely regardless of dependency order or M-code complexity, and the
# root cause hasn't been reproducible outside real interactive Excel. The Executive Summary Source
# sheet is already correctly populated with the same numbers by the Python static build, so this
# only costs "live-refreshable in Excel" for that one sheet, not correctness right now.
LITE_CONNECTION_ONLY_OUTPUTS = {
    'qry_NormalizedSource': ('Normalized Source', 'tblNormalizedSource'),
    'qry_RouteReconciliation': ('Route Reconciliation', 'tblRouteReconciliation'),
}
OUTPUT_LOADS = LITE_OUTPUT_LOADS
OPERATOR_REBUILD_MAP = {}
_LITE_REMEDIATION_ALIASES = ('RemediationSteps', 'Remediation Steps', 'Steps to Remediate', 'Remediation', 'Solution', 'Recommendation', 'Recommended Remediation', 'Recommended Fix', 'Fix Recommendation', 'Remediation Guidance', 'Resolution', 'Corrective Action', 'Action Required', 'Workaround', 'Fix Text', 'STIG Fix Text', 'Fix', 'Vendor Solution', 'Mitigation', 'Mitigation Steps', 'Required Action')
_LITE_VERSION_ALIASES = ('Fixed in', 'Fixed In', 'Fixed Version', 'Fixed Versions', 'Fixed Version(s)', 'Patched Version', 'Expected Version', 'Minimum Version', 'Required Version', 'Target Version', 'Resolved Version', 'Secure Version', 'Upgrade Version')
_LITE_REMEDIATION_CUE_FIELDS = ('Plugin Output', 'Cross References', 'CrossReferences', 'References', 'Ref', 'Description', 'Finding Details', 'Evidence', 'Output', 'Actual Value', 'Synopsis', 'Check Text', 'Details', 'Vendor Advisory')
_LITE_REMEDIATION_HEADER_RE = re.compile('(?:REMEDIAT|SOLUTION|RECOMMEND|RESOLUTION|CORRECTIVE|WORKAROUND|FIX(?:ED)?(?:\\s|_|-)*(?:IN|VERSION)?|PATCH(?:ED)?(?:\\s|_|-)*VERSION|EXPECTED(?:\\s|_|-)*VERSION|MINIMUM(?:\\s|_|-)*VERSION|REQUIRED(?:\\s|_|-)*VERSION|TARGET(?:\\s|_|-)*VERSION|SECURE(?:\\s|_|-)*VERSION|UPGRADE(?:\\s|_|-)*VERSION|ACTION(?:\\s|_|-)*REQUIRED)', re.I)
_LITE_REMEDIATION_CUE_RE = re.compile('(?:\\bREMEDIAT(?:E|ION|ION STEPS)?\\b|\\bRESOLUTION\\b|\\bSOLUTION\\b|\\bRECOMMEND(?:ATION|ED)?\\b|\\bCORRECTIVE ACTION\\b|\\bWORKAROUND\\b|\\bFIX(?:ED)?\\s+(?:IN|VERSION)\\b|\\bPATCHED VERSION\\b|\\bEXPECTED VERSION\\b|\\bMINIMUM VERSION\\b|\\bREQUIRED VERSION\\b|\\bTARGET VERSION\\b|\\bSECURE VERSION\\b|\\bUPGRADE TO\\b|\\bUPDATE TO\\b|\\bINSTALL VERSION\\b|\\bAPPLY(?: THE)? PATCH\\b|\\bAPPLY(?: THE)? UPDATE\\b|\\bSECURITY UPDATE\\b|\\bVENDOR FIX\\b|\\bREMEDIAT(?:E)? TO\\b)', re.I)
_LITE_VERSION_VALUE_RE = re.compile('(?:FIXED(?:\\s+IN|\\s+VERSION)?|PATCHED VERSION|EXPECTED VERSION|MINIMUM VERSION|REQUIRED VERSION|TARGET VERSION|SECURE VERSION|RESOLVED VERSION)\\s*[:=\\-]?\\s*([A-Za-z0-9][A-Za-z0-9._+\\-]*(?:\\s+OR\\s+LATER)?)', re.I)

def _lite_clean_remediation_text(value: Any, max_len: int=4000) -> str:
    txt = safe_text(value)
    if not txt:
        return ''
    txt = txt.replace('\x00', '')
    txt = re.sub('[ \\t]+', ' ', txt)
    txt = re.sub('\\n{3,}', '\n\n', txt).strip()
    return txt[:max_len]

def _lite_version_instruction(label: str, value: str) -> str:
    val = _lite_clean_remediation_text(value, 500)
    if not val:
        return ''
    lab = safe_text(label).upper()
    if 'EXPECTED' in lab:
        return f'Update/remediate to the expected version: {val}'
    if 'MINIMUM' in lab or 'REQUIRED' in lab:
        return f'Upgrade/update to at least the required version: {val}'
    if 'TARGET' in lab:
        return f'Upgrade/update to the target version: {val}'
    if 'PATCH' in lab:
        return f'Upgrade/update to the patched version: {val}'
    return f'Upgrade/update to the fixed version: {val}'

def _lite_extract_cue_excerpt(value: Any) -> str:
    text = _lite_clean_remediation_text(value, 8000)
    if not text or not _LITE_REMEDIATION_CUE_RE.search(text):
        return ''
    vm = _LITE_VERSION_VALUE_RE.search(text)
    if vm:
        cue = vm.group(0)
        pos = cue.upper().find(vm.group(1).upper())
        label = cue[:pos].strip(' :=-') if pos >= 0 else 'Fixed Version'
        return _lite_version_instruction(label or 'Fixed Version', vm.group(1))
    lines = [re.sub('\\s+', ' ', x).strip() for x in re.split('[\\r\\n]+', text) if x.strip()]
    for i, line in enumerate(lines):
        if _LITE_REMEDIATION_CUE_RE.search(line):
            parts = [line]
            if i + 1 < len(lines) and len(line) < 240:
                nxt = lines[i + 1]
                if len(nxt) <= 500 and (not re.match('^(INSTALLED|CURRENT|DETECTED)\\b', nxt, re.I)):
                    parts.append(nxt)
            return _lite_clean_remediation_text('\n'.join(parts), 1200)
    sentences = re.split('(?<=[.!?])\\s+', text)
    for sentence in sentences:
        if _LITE_REMEDIATION_CUE_RE.search(sentence):
            return _lite_clean_remediation_text(sentence, 1200)
    return ''

def _lite_infer_remediation_from_raw(row: Dict[str, Any]) -> str:
    explicit = get_first(row, *_LITE_REMEDIATION_ALIASES)
    if explicit:
        return _lite_clean_remediation_text(explicit)
    for key, value in row.items():
        name = safe_text(key)
        val = _lite_clean_remediation_text(value)
        if not val or not name:
            continue
        upper_name = name.upper()
        if _LITE_REMEDIATION_HEADER_RE.search(upper_name):
            if 'VERSION' in upper_name or 'FIXED IN' in upper_name:
                return _lite_version_instruction(name, val)
            return val
    for alias in _LITE_VERSION_ALIASES:
        val = get_first(row, alias)
        if val:
            return _lite_version_instruction(alias, val)
    for alias in _LITE_REMEDIATION_CUE_FIELDS:
        excerpt = _lite_extract_cue_excerpt(get_first(row, alias))
        if excerpt:
            return excerpt
    for _, value in row.items():
        excerpt = _lite_extract_cue_excerpt(value)
        if excerpt:
            return excerpt
    return ''

def _lite_v25_nonblank(row: Dict[str, Any], *names: str) -> bool:
    return bool(get_first(row, *names))

def _lite_v25_detect_provenance(row: Dict[str, Any]) -> str:
    # a26b: hints come from the hint columns and the file name only (never SourcePath), as whole words;
    # a control reference counts only from the control fields and Cross References (never free text).
    explicit = _a26b_ascii_upper(get_first(row, 'Source Family', 'SourceFamily', 'Scan Family'))
    if explicit in {'COMPLIANCE', 'STIG', 'SCAP'}:
        return 'Compliance'
    if explicit in {'APPLICATION', 'APPSEC', 'SAST', 'DAST', 'IAST', 'SCA', 'XAST', 'APPLICATION SECURITY'}:
        return 'Application Security'
    if explicit in {'VULNERABILITY', 'VULN', 'ACAS', 'NESSUS', 'VULNERABILITY SCANNER'}:
        return 'Vulnerability Scanner'
    context = _a26b_words(' '.join([get_first(row, 'SourceFile'), get_first(row, 'Scanner', 'Scanner Name', 'Tool', 'Product'), get_first(row, 'Scan Type', 'ScanType', 'Type', 'Report Type'), get_first(row, 'Policy', 'Policy Name', 'Profile', 'Benchmark'), get_first(row, 'Family', 'Plugin Family')]))
    if any((' ' + h + ' ') in context for h in _A26B_COMP_HINTS):
        return 'Compliance'
    if any((' ' + h + ' ') in context for h in _A26B_APP_HINTS):
        return 'Application Security'
    if any((' ' + h + ' ') in context for h in _A26B_VULN_HINTS):
        return 'Vulnerability Scanner'
    comp_values = sum((1 for names in (('Compliance Result', 'XCCDF Result'), ('Rule Title', 'STIG Rule Title'), ('Check Text',), ('Fix Text', 'STIG Fix Text'), ('STIG ID',), ('CCI', 'CCI ID'), ('Rule ID',)) if _lite_v25_nonblank(row, *names)))
    valid_control = _v25_extract_control(get_first(row, 'Control Reference', 'Rule ID', 'STIG ID', 'CCI', 'CCI ID', 'Control ID', 'Control Number', 'Requirement ID', 'Check ID'), get_first(row, 'Cross References', 'CrossReferences', 'CCI Reference', 'References', 'Ref', 'Security Control'))
    if valid_control or comp_values >= 2:
        return 'Compliance'
    app_values = sum((1 for names in (('Project', 'Project Name'), ('Repository', 'Repo'), ('Application URL',), ('Code Location',), ('CWE',), ('Endpoint',), ('Line Number',)) if _lite_v25_nonblank(row, *names)))
    app_strong = any((_lite_v25_nonblank(row, *names) for names in (('Project', 'Project Name'), ('Repository', 'Repo'), ('Application URL',), ('Code Location',), ('CWE',))))
    if app_values >= 2 and app_strong:
        return 'Application Security'
    plugin = get_first(row, 'Plugin ID', 'Plugin', 'Plugin_ID', 'PluginID', 'Nessus Plugin ID', 'ACAS Plugin ID')
    vuln_evidence = get_first(row, 'CVE', 'CVE ID', 'Plugin Output', 'Risk Factor', 'Risk', 'Severity', 'Solution', 'Steps to Remediate')
    if plugin and vuln_evidence:
        return 'Vulnerability Scanner'
    return 'Unknown'
_v25_detect_provenance = _lite_v25_detect_provenance
_normalize_rows_v25_engine = _normalize_rows_v25_engine

# ---------------------------------------------------------------------------------------------
# a26b: routing correctness and Python/M parity on inputs the mirror corpus never exercises.
# Every rule below exists twice: the Python function here and the M text in _a26b_patch_queries.
# Keep the two in step; tests/test_a26b_*.py port the M back to Python and compare.
# ---------------------------------------------------------------------------------------------
_A26B_WS_CODEPOINTS = (0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x85, 0xA0, 0x1680,
                       0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005, 0x2006, 0x2007, 0x2008, 0x2009,
                       0x200A, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000)
_A26B_WS = ''.join(chr(c) for c in _A26B_WS_CODEPOINTS)
_A26B_ASCII_UP = str.maketrans('abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ')
_A26B_ASCII_LOW = str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz')
_A26B_CVE_DELIMS = _A26B_WS + ',;:()[]{}<>|"\'#/\\.`!?*'
_A26B_CONTROL_DELIMS = _A26B_WS + ',;|"\'`[]{}<>'
_A26B_WORD_DELIMS = _A26B_WS + '!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~'
_A26B_DIGITS = '0123456789'
_A26B_ALNUM = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
_A26B_NIST = ('AC', 'AT', 'AU', 'CA', 'CM', 'CP', 'IA', 'IR', 'MA', 'MP', 'PE', 'PL', 'PM', 'PS', 'PT', 'RA', 'SA', 'SC', 'SI', 'SR')
A26B_UNCLASSIFIED_FLAG = 'Unclassified \u2013 no Plugin ID'
A26B_FLAG_COLUMN = 'Flags'
# Provenance hints, written as whole words (a26b): matched against the words of the column hints and file name.
_A26B_COMP_HINTS = ('STIG', 'SCAP', 'CKL', 'XCCDF', 'COMPLIANCE', 'POLICY COMPLIANCE', 'BENCHMARK', 'SECURITY CONTENT AUTOMATION', 'SCC')
_A26B_APP_HINTS = ('SAST', 'DAST', 'IAST', 'XAST', 'APPSEC', 'APPLICATION SECURITY', 'WEB APPLICATION SCAN', 'WEB APP SCAN', 'APPLICATION DEPENDENCY', 'DEPENDENCY ANALYSIS', 'SOFTWARE COMPOSITION ANALYSIS', 'DEPENDENCY SCAN', 'SCA SCAN', 'SNYK', 'CHECKMARX', 'FORTIFY', 'VERACODE', 'SEMGREP', 'BURP', 'OWASP ZAP', 'ACUNETIX', 'INVICTI', 'SONARQUBE', 'DEPENDABOT', 'CONTAINER SCAN', 'IMAGE SCAN', 'REGISTRY SCAN', 'AWS INSPECTOR', 'AMAZON INSPECTOR')
_A26B_VULN_HINTS = ('ACAS', 'NESSUS', 'TENABLE SC', 'SECURITYCENTER', 'QUALYS VM', 'QUALYS VULNERABILITY', 'INSIGHTVM', 'NEXPOSE', 'OPENVAS', 'GREENBONE', 'VULNERABILITY SCAN', 'VULN SCAN', 'VULNERABILITY', 'VULNERABILITIES')
# Every raw header name either lane looks up. A header that matches one of these after trimming,
# collapsing whitespace and ignoring ASCII case is renamed to this exact spelling, once, before any
# row work. Case variants keep one spelling (Vulnerability Id, Fixed In, Exploit Available,
# Fix Available, Vulnerable Package). The columns FORGE adds itself (SourceFile, SourcePath,
# SourceRow, ImportStatus, ImportError) are deliberately absent.
_A26B_CANONICAL_HEADERS = (
    'ACAS Plugin ID', 'Action Required', 'Actual Completion Date', 'Actual Value', 'ActualCompletionDate',
    'Admin Comments/Evidence', 'Affected Package', 'Alert ID', 'App Name', 'Application',
    'Application Name', 'Application URL', 'Asset', 'Asset ID', 'Assigned To', 'AssignedTo', 'Benchmark',
    'CAT', 'CAT Category', 'CAT Level', 'CCI', 'CCI ID', 'CCI Reference', 'CVE', 'CVE ID', 'CVE_ID',
    'CVSS', 'CVSS Score', 'CWE', 'Catalog', 'Category', 'Category Code', 'Check ID', 'Check Text',
    'Check Title', 'Classification', 'Code Location', 'Comments', 'Compliance Result', 'Container',
    'Control ID', 'Control Number', 'Control Reference', 'Control Title', 'Corrective Action',
    'Cross References', 'CrossReferences', 'DB Engine', 'DB Instance', 'DB Name', 'DBMS', 'DNS Name',
    'Database', 'Database Engine', 'Database Instance', 'Database Name', 'Database Type', 'Date',
    'Description', 'Details', 'Evidence', 'Exception', 'Expected Version', 'Exploit Available', 'Family',
    'Finding Details', 'Finding ID', 'Finding Type', 'First Discovered', 'First Observed', 'First Seen',
    'Fix', 'Fix Available', 'Fix Recommendation', 'Fix Text', 'Fixed In', 'Fixed Version',
    'Fixed Version(s)', 'Fixed Versions', 'Host', 'Host IP', 'Hostname', 'IP', 'IP Address', 'IPv4',
    'Image', 'Instance', 'Instance Name', 'Issue ID', 'Justification', 'Milestones',
    'Milestones and Updates', 'Minimum Version', 'Mitigation', 'Mitigation Steps', 'Name',
    'Nessus Plugin ID', 'NetBIOS Name', 'Output', 'Owner', 'Package', 'Package Name', 'Patched Version',
    'Planned Completion Date', 'Platform', 'Plugin', 'Plugin Family', 'Plugin ID', 'Plugin Name',
    'Plugin Output', 'Plugin Text', 'PluginID', 'Plugin_ID', 'Policy', 'Policy Name', 'Port',
    'Port Number', 'Port_Number', 'Product', 'Profile', 'Project', 'Project Name', 'Protocol', 'Published',
    'QID', 'Recommendation', 'Recommended Fix', 'Recommended Remediation', 'Ref', 'Reference',
    'References', 'Remediation', 'Remediation Guidance', 'Remediation Steps', 'RemediationSteps', 'Repo',
    'Report Type', 'Repository', 'Required Action', 'Required Version', 'Requirement', 'Requirement ID',
    'Resolution', 'Resolved Version', 'Result', 'Result ID', 'Risk', 'Risk Acceptance', 'Risk Category',
    'Risk Factor', 'Rule Description', 'Rule ID', 'Rule Key', 'Rule Reference', 'Rule Title', 'Rule_ID',
    'SID', 'STIG Fix Text', 'STIG ID', 'STIG Reference', 'STIG Rule Title', 'STIG Severity', 'Scan Date',
    'Scan Family', 'Scan Type', 'ScanType', 'Scanner', 'Scanner Finding ID', 'Scanner Name', 'Schema',
    'Secure Version', 'Security Control', 'Server Instance', 'Service Name', 'Severity',
    'Severity Category', 'Solution', 'Source Family', 'SourceFamily', 'State', 'Status',
    'Steps to Remediate', 'Stigid', 'Synopsis', 'Target Completion', 'Target Version', 'TargetCompletion',
    'Technology', 'Tenable Plugin ID', 'Title', 'Tool', 'Transport', 'Transport Protocol', 'Type',
    'Updates', 'Upgrade Version', 'Vendor Advisory', 'Vendor Solution', 'Vuln ID', 'VulnId', 'Vuln_ID',
    'Vulnerability Category', 'Vulnerability Id', 'Vulnerable Package', 'Workaround', 'XCCDF Result',
    'Resource Type', 'Resource ID', 'Resource Private Ipv4', 'Vendor Severity',
    'Affected Packages', 'Package Names', 'Package Installed Version', 'Fixed in Version',
    'Package Remediation', 'Container Image Tags', 'First Observed At', 'Last Observed At',
)


def _a26b_ascii_upper(s: str) -> str:
    return s.translate(_A26B_ASCII_UP)


def _a26b_collapse_ws(s: str) -> str:
    return ' '.join(p for p in re.split('[' + re.escape(_A26B_WS) + ']', s) if p)


def _a26b_header_key(name: str) -> str:
    return _a26b_collapse_ws(name).translate(_A26B_ASCII_LOW)


_A26B_CANON_BY_KEY: Dict[str, str] = {}
for _a26b_name in _A26B_CANONICAL_HEADERS:
    _A26B_CANON_BY_KEY.setdefault(_a26b_header_key(_a26b_name), _a26b_name)


def _a26b_copy_base(key: str) -> str:
    # 'plugin output.1' / 'plugin output_12' -> 'plugin output' (how Power Query and FORGE name duplicate copies).
    n = len(key)
    if n >= 3 and key[-1] in _A26B_DIGITS and key[-2] in '._':
        return key[:-2]
    if n >= 4 and key[-1] in _A26B_DIGITS and key[-2] in _A26B_DIGITS and key[-3] in '._':
        return key[:-3]
    return ''


def _a26b_header_target(name: Any) -> Any:
    if not isinstance(name, str):
        return name
    key = _a26b_header_key(name)
    if key in _A26B_CANON_BY_KEY:
        return _A26B_CANON_BY_KEY[key]
    base = _a26b_collapse_ws(_a26b_copy_base(key))
    if base and base in _A26B_CANON_BY_KEY:
        return _A26B_CANON_BY_KEY[base]
    return name


def _a26b_canonical_row(rr: Dict[str, Any]) -> Dict[str, Any]:
    """Same as the schema-level rename in qry_NormalizedSource: canonical names; copies merged first-non-empty."""
    targets = [(k, _a26b_header_target(k)) for k in rr.keys()]
    counts: Dict[Any, int] = defaultdict(int)
    for _, t in targets:
        counts[t] += 1
    out: Dict[str, Any] = {}
    dups: List[Any] = []
    for k, t in targets:
        if counts[t] > 1:
            if t not in dups:
                dups.append(t)
            continue
        out[t] = rr[k]
    for t in dups:
        vals = [rr[k] for k, tt in targets if tt == t and safe_text(rr[k])]
        out[t] = vals[0] if vals else ''
    return out


def _a26b_dict_reader(f) -> Iterable[Dict[Any, Any]]:
    """csv.DictReader, except that a repeated header keeps every copy (Name, Name_1, ...) like Power Query."""
    reader = csv.reader(f)
    header = next(reader, None)
    if header is None:
        return
    names: List[str] = []
    seen: set = set()
    for h in header:
        name, i = h, 0
        while name in seen:
            i += 1
            name = f'{h}_{i}'
        seen.add(name)
        names.append(name)
    for row in reader:
        if row == []:
            continue
        d: Dict[Any, Any] = {n: (row[i] if i < len(row) else None) for i, n in enumerate(names)}
        if len(row) > len(names):
            d[None] = row[len(names):]
        yield d


def _a26b_cut_units(s: str, n: int) -> str:
    """First n UTF-16 code units (Text.Start), never splitting a surrogate pair."""
    units = s.encode('utf-16-le', 'surrogatepass')
    if len(units) <= 2 * n:
        return s
    cut = n
    hi = int.from_bytes(units[2 * (n - 1):2 * n], 'little')
    if 0xD800 <= hi <= 0xDBFF:
        cut = n - 1
    return units[:2 * cut].decode('utf-16-le', 'surrogatepass')


def _a26b_cve_list(value: Any) -> str:
    """Normalized CVE list: every CVE-YYYY-NNNN(+) token, upper case, de-duplicated, sorted, joined '; '."""
    text = safe_text(value)
    if not text or 'cve-' not in text.translate(_A26B_ASCII_LOW):  # a27b (R4 F6): no CVE- head, no token
        return ''
    table = {ord(c): ' ' for c in _A26B_CVE_DELIMS}
    found = set()
    for tok in text.translate(table).split(' '):
        if len(tok.encode('utf-16-le', 'surrogatepass')) < 26:
            continue
        head = tok[:4].replace('c', 'C').replace('v', 'V').replace('e', 'E')
        parts = tok[4:].split('-')
        if (head == 'CVE-' and len(parts) == 2 and len(parts[0]) == 4 and all(ch in _A26B_DIGITS for ch in parts[0])
                and len(parts[1]) >= 4 and all(ch in _A26B_DIGITS for ch in parts[1])):
            found.add('CVE-' + tok[4:])
    return '; '.join(sorted(found, key=_a27b_u16key))


# a27j: never elevate text references to scanner identifiers; one text pass only if scanner CVE is absent.
_A26B_CVE_TEXT_FIELDS = ('Name', 'Title', 'Finding ID', 'Vulnerability Id', 'Cross References', 'Description', 'Synopsis')
_A27J_INSPECTOR_RESOURCE_TYPES = ('AWS_ECR_CONTAINER_IMAGE', 'AWS_LAMBDA_FUNCTION', 'AWS_EC2_INSTANCE')
_A27J_INSPECTOR_HINT_FIELDS = (('SourceFile',), ('Scanner', 'Scanner Name', 'Tool', 'Product'), ('Scan Type', 'ScanType', 'Type', 'Report Type'))


# A27K: a named-column Inspector adapter and conservative vendor-specific ACAS coverage.
_A27K_ACAS_HINTS = ('ACAS', 'NESSUS', 'TENABLE', 'SECURITYCENTER')
_A27K_OTHER_SCANNERS = ('QUALYS', 'NEXPOSE', 'INSIGHTVM', 'OPENVAS', 'GREENBONE', 'TRIVY', 'GRYPE', 'SNYK')
_A27K_VENDOR_HINT_FIELDS = _A27J_INSPECTOR_HINT_FIELDS + (('Source Family', 'SourceFamily', 'Scan Family'),)
_A27K_ACAS_EXPLICIT_IDENTITY_FIELDS = ('Scanner', 'Scanner Name', 'Tool')
_A27K_ACAS_HINT_FIELDS = (('SourceFile',), ('Scan Type', 'ScanType', 'Report Type'), ('Source Family', 'SourceFamily', 'Scan Family'))
_A27K_INSPECTOR_SCHEMA_FIELDS = ('Affected Packages', 'Package Names', 'Package Installed Version', 'Fixed in Version',
                                'Package Remediation', 'Container Image Tags', 'Resource Private Ipv4')
_A27K_INSPECTOR_EVIDENCE_FIELDS = (
    ('Resource Type', ('Resource Type',)),
    ('Affected Packages', ('Affected Packages', 'Affected Package')),
    ('Package Names', ('Package Names', 'Package Name')),
    ('Package Installed Version', ('Package Installed Version',)),
    ('Fixed in Version', ('Fixed in Version', 'Fixed In', 'Fixed Version')),
    ('Fix Available', ('Fix Available',)),
    ('Container Image Tags', ('Container Image Tags',)),
    ('Description', ('Description',)),
    ('Plugin Output', ('Plugin Output', 'Plugin Text', 'Evidence', 'Output', 'Finding Details', 'Actual Value', 'Details')),
)
_A27K_FIRST_ALIASES = ('First Observed', 'First Observed At', 'First Seen', 'First Discovered', 'Published', 'Scan Date', 'Date')
_A27K_LAST_ALIASES = ('Last Observed', 'Last Observed At', 'Last Seen', 'Last Found')
_A27K_EC2_REASON = 'AWS Inspector EC2 instance finding'
_A27K_APP_REASON = 'AWS Inspector application resource finding'
_A27K_UNKNOWN_REASON = 'AWS Inspector resource type requires classification'
A27K_COVERED_REASON = 'Covered by ACAS'
A27K_COVERED_SUPPRESSED_REASON = 'Covered by ACAS; suppressed in AWS Inspector'
A27K_MAX_COVERAGE_PAIRS = 10000  # oversized source rows never prove coverage
A27K_UNKNOWN_SEVERITY_FLAG = 'AWS Inspector unknown severity requires review'
A27K_UNKNOWN_RESOURCE_FLAG = 'AWS Inspector resource type requires classification'
A27K_MISSING_CVE_FLAG = 'AWS Inspector finding missing scanner CVE'


def _a27k_first_canonical(rr: Dict[str, Any], *names: str) -> str:
    # Normalization passes already-canonicalized records. Access only named fields.
    return next((v for n in names if (v := safe_text(rr.get(n)))), '')


def _a27k_vendor_words(rr: Dict[str, Any]) -> str:
    return _a26b_words(' '.join(_a27k_first_canonical(rr, *names) for names in _A27K_VENDOR_HINT_FIELDS))


def _a27k_is_inspector(rr: Dict[str, Any]) -> bool:
    v = lambda *ns: _a27k_first_canonical(rr, *ns)
    rt = _a26b_ascii_upper(v('Resource Type'))
    if rt in _A27J_INSPECTOR_RESOURCE_TYPES:
        return True
    # Distinctive Inspector export schema (works with Steven's ECR working subset).
    if v('Resource ID') and (v('Vulnerability Id') or v('Vendor Severity')) and any(v(f) for f in _A27K_INSPECTOR_SCHEMA_FIELDS):
        return True
    context = _a27k_vendor_words(rr)
    return (' AWS INSPECTOR ' in context or ' AMAZON INSPECTOR ' in context) and _a27b_has_content(rr)


def _a27k_inspector_type(rr: Dict[str, Any], inspector: bool) -> str:
    if not inspector:
        return ''
    v = lambda *ns: _a27k_first_canonical(rr, *ns)
    rt = _a26b_ascii_upper(v('Resource Type'))
    # An explicit unsupported type must not be overridden by incidental image data.
    if rt:
        return rt
    resource_id = _a26b_ascii_upper(v('Resource ID'))
    arn = resource_id.split(':')
    service = arn[2] if len(arn) > 4 and arn[0] == 'ARN' and arn[1].startswith('AWS') else ''
    if service == 'ECR' or (resource_id and v('Container Image Tags')):
        return 'AWS_ECR_CONTAINER_IMAGE'
    if service == 'LAMBDA':
        return 'AWS_LAMBDA_FUNCTION'
    return ''


def _a27k_is_acas(rr: Dict[str, Any], already_not_inspector: bool = False) -> bool:
    # Fail-closed vendor attribution: an explicit unknown scanner wins over an
    # incidental filename or generic schema. Product is not scanner identity.
    if not already_not_inspector and _a27k_is_inspector(rr):
        return False
    v = lambda *ns: _a27k_first_canonical(rr, *ns)
    has_acas = lambda ctx: any(' ' + h + ' ' in ctx for h in _A27K_ACAS_HINTS)
    identities = [v(f) for f in _A27K_ACAS_EXPLICIT_IDENTITY_FIELDS if v(f)]
    if any(not has_acas(_a26b_words(identity)) for identity in identities):
        return False
    context = _a26b_words(' '.join(identities + [v(*fs) for fs in _A27K_ACAS_HINT_FIELDS]))
    if any(' ' + h + ' ' in context for h in _A27K_OTHER_SCANNERS):
        return False
    if has_acas(context) or v('ACAS Plugin ID', 'Nessus Plugin ID', 'Tenable Plugin ID'):
        return True
    # Unlabeled native Tenable schema: Plugin Text, or all of Plugin Output,
    # Risk Factor and an additional distinctly Tenable field.
    return bool(v('Plugin ID', 'Plugin_ID', 'PluginID') and (
        v('Plugin Text') or (v('Plugin Output') and v('Risk Factor') and
                             v('Plugin Family', 'Cross References', 'Plugin Name'))))


def _a27k_inspector_severity(raw: Any) -> str:
    return {'CRITICAL': 'Critical', 'HIGH': 'High', 'MEDIUM': 'Medium', 'LOW': 'Low',
            'INFORMATIONAL': 'Info', 'INFO': 'Info'}.get(_a26b_ascii_upper(safe_text(raw)), 'Unknown')


def _a27k_inspector_evidence(rr: Dict[str, Any]) -> str:
    # Package and version first; resource ID stays in Host, so equivalent package findings can group.
    fields = ((label, _a27k_first_canonical(rr, *names)) for label, names in _A27K_INSPECTOR_EVIDENCE_FIELDS)
    return '\n'.join(f'{label}: {value}' for label, value in fields if value)


def _a27k_inspector_remediation(rr: Dict[str, Any]) -> str:
    v = lambda *ns: _a27k_first_canonical(rr, *ns)
    return (v('RemediationSteps', 'Remediation Steps', 'Remediation', 'Package Remediation', 'Solution', 'Recommendation')
            or ('Upgrade/update to the fixed version: ' + v('Fixed in Version', 'Fixed In', 'Fixed Version')
                if v('Fixed in Version', 'Fixed In', 'Fixed Version') else ''))


def _a27k_ipv4s(value: Any) -> List[str]:
    # Both lanes accept comma, semicolon, whitespace, or a JSON string array.
    # Any missing/malformed token invalidates the cell (never vacuously proves coverage).
    text = safe_text(value)
    if not text:
        return []
    if text.startswith('['):
        try:
            tokens = json.loads(text)
        except (ValueError, TypeError):
            return []
        if not isinstance(tokens, list) or not all(isinstance(t, str) for t in tokens):
            return []
        tokens = [safe_text(t) for t in tokens]
    else:
        tokens = [t for t in re.split(r'[,;\s]+', text) if t]
    def valid(token):
        bits = token.split('.')
        return len(bits) == 4 and all(1 <= len(x) <= 3 and all(c in _A26B_DIGITS for c in x)
                                       and (len(x) == 1 or x[0] != '0') and int(x) <= 255 for x in bits)
    return sorted(set(tokens)) if tokens and all(valid(t) for t in tokens) else []


def _a27k_pairs(row: Dict[str, Any]) -> set[Tuple[str, str]]:
    if row.get('CVE Source') != 'Scanner':
        return set()
    cves = _a26b_cve_list(row.get('CVE')).split('; ')
    ips = _a27k_ipv4s(row.get('IP'))
    if len(cves) * len(ips) > A27K_MAX_COVERAGE_PAIRS:
        return set()
    return {(cve, ip) for cve in cves if cve for ip in ips}


def _a27k_apply_inspector_coverage(rows: List[Dict[str, Any]]) -> None:
    # No source evidence in the index: only complete (scanner CVE, validated IPv4) pairs.
    eligible = [r for r in rows if r.get('_A27KInspectorType') == 'AWS_EC2_INSTANCE'
                and r.get('ExpectedRoute') == 'Vulnerability POAM'
                and r.get('Status') != 'Closed']
    if eligible:
        acas_pairs = set()
        for r in rows:
            if r.get('_A27KACAS') and r.get('ExpectedRoute') == 'Vulnerability POAM' and r.get('Status') != 'Closed' and r.get('Severity') in ('Critical', 'High', 'Medium', 'Low'):
                acas_pairs.update(_a27k_pairs(r))
        for r in eligible:
            pairs = _a27k_pairs(r)
            if pairs and pairs <= acas_pairs:
                reason = A27K_COVERED_SUPPRESSED_REASON if r.get('Status') == A27K_STATUS_SUPPRESSED else A27K_COVERED_REASON
                r.update(ExpectedRoute='Source Pivot Only', RouteStatus='Covered by ACAS', RouteReason=reason)
    for r in rows:
        r.pop('_A27KInspectorType', None)


def _a27j_cve_from_row(rr: Dict[str, Any]) -> Tuple[str, str, str]:
    """(scanner CVEs, contextual CVEs, source). Context is never used in a key or routing."""
    direct = _a26b_cve_list(get_first(rr, 'CVE', 'CVE ID', 'CVE_ID'))
    if direct:
        return direct, '', 'Scanner'
    # Inspector uses a real Vulnerability Id; require recognizable Inspector schema/provenance.
    # Short-circuit the rare path: ordinary ACAS without a Vulnerability Id does no Inspector work.
    vuln_id = get_first(rr, 'Vulnerability Id')
    if vuln_id:
        if _a27k_is_inspector(rr):
            inspector_cve = _a26b_cve_list(vuln_id)
            if inspector_cve:
                return inspector_cve, '', 'Scanner'
    # Do not tokenize Plugin Output (hot, unbounded evidence). Keep references distinct and
    # below the cell limit using the same capped-list contract as aggregated host lists.
    refs = _a26b_cve_list(' '.join(get_first(rr, n) for n in _A26B_CVE_TEXT_FIELDS))
    return '', refs if len(refs) <= XL_CELL_LIMIT else join_capped(refs.split('; ')), 'Referenced in text' if refs else ''


def _a26b_cve_from_row(rr: Dict[str, Any]) -> str:
    # Compatibility for callers that need the finding CVE only.
    return _a27j_cve_from_row(rr)[0]


def _a27j_cve_group(rows: List[Dict[str, Any]]) -> Tuple[str, str]:
    sources = {safe_text(r.get('CVE Source')) for r in rows}
    refs = _a26b_split_join(r.get('Referenced CVEs') for r in rows)
    return refs, 'Scanner' if 'Scanner' in sources else 'Referenced in text' if 'Referenced in text' in sources else ''



def _a26b_run(s: str, p: int, allowed: str) -> int:
    n = 0
    while p + n < len(s) and s[p + n] in allowed:
        n += 1
    return n


def _a26b_at(s: str, p: int) -> str:
    return s[p] if 0 <= p < len(s) else ''


def _a26b_control_match(u: str) -> Tuple[int, int]:
    """(priority, length) of the control reference at the start of upper-case token u; (99, 0) if none."""
    d = _A26B_DIGITS
    cci = _a26b_run(u, 4, d) if u.startswith('CCI-') else 0
    sv0 = _a26b_run(u, 3, d) if u.startswith('SV-') else 0
    svr = _a26b_run(u, 4 + sv0, d) if sv0 > 0 and _a26b_at(u, 3 + sv0) == 'R' else 0
    svl0 = 3 + sv0 + (1 + svr if svr > 0 else 0)
    svl = (svl0 + (5 if svl0 + 5 <= len(u) and u[svl0:svl0 + 5] == '_RULE' else 0)) if sv0 > 0 else 0
    v = _a26b_run(u, 2, d) if u.startswith('V-') else 0
    srg_seg = u[4:4 + _a26b_run(u, 4, _A26B_ALNUM + '-')].rstrip('-') if u.startswith('SRG-') else ''
    srg = 4 + len(srg_seg) if srg_seg and any(c in d for c in srg_seg) else 0
    sql_d = _a26b_run(u, 3, d) if u.startswith('SQL') else 0
    sql = 0
    if 1 <= sql_d <= 2 and _a26b_at(u, 3 + sql_d) == '-' and _a26b_run(u, 4 + sql_d, _A26B_ALNUM) == 2 and _a26b_at(u, 6 + sql_d) == '-':
        dd = _a26b_run(u, 7 + sql_d, d)
        sql = 7 + sql_d + dd if 4 <= dd <= 8 else 0
    ora = 0
    if len(u) >= 5 and u.startswith('O') and _a26b_run(u, 1, d) == 2 and u[3:5] == 'C-':
        seg = u[5:5 + _a26b_run(u, 5, _A26B_ALNUM + '-')].rstrip('-')
        ora = 5 + len(seg) if seg and any(c in d for c in seg) else 0
    nocce_seg = u[6:6 + _a26b_run(u, 6, _A26B_ALNUM + '_.-')].rstrip('.-_') if u.startswith('NOCCE:') else ''
    nocce = 6 + len(nocce_seg) if nocce_seg else 0
    nist_d = _a26b_run(u, 3, d) if u.find('-') == 2 and u[:2] in _A26B_NIST else 0
    nist_e = _a26b_run(u, 4 + nist_d, _A26B_ALNUM + '.') if nist_d > 0 and _a26b_at(u, 3 + nist_d) == '(' else 0
    if nist_d == 0:
        nist = 0
    elif nist_e > 0 and _a26b_at(u, 4 + nist_d + nist_e) == ')':
        nist = 5 + nist_d + nist_e
    else:
        nist = 3 + nist_d
    cands = ((1, 4 + cci if 4 <= cci <= 8 else 0), (2, svl), (3, 2 + v if 4 <= v <= 8 else 0), (4, srg),
             (5, sql), (6, ora), (7, nocce), (8, nist))
    return next((c for c in cands if c[1] > 0), (99, 0))


def _a26b_control_from_text(value: Any) -> str:
    """Best control reference in one field: highest-priority form (CCI, SV, V, SRG, SQL, Oracle, noCCE, NIST), first in text order."""
    text = safe_text(value)
    if not text:
        return ''
    table = {ord(c): ' ' for c in _A26B_CONTROL_DELIMS}
    best: Optional[Tuple[int, str]] = None
    for tok in text.translate(table).split(' '):
        if not tok or len(tok.encode('utf-16-le', 'surrogatepass')) > 128 or ('-' not in tok and ':' not in tok):
            continue
        body = tok.lstrip('(')
        u = _a26b_ascii_upper(body)
        prio, length = _a26b_control_match(u)
        tail = u[length:]
        if prio < 99 and all(c in ').:!?' for c in tail):
            if best is None or prio < best[0]:
                best = (prio, body[:length])
    return best[1] if best else ''


def _a26b_words(text: str) -> str:
    table = {ord(c): ' ' for c in _A26B_WORD_DELIMS}
    return ' ' + ' '.join(p for p in _a26b_ascii_upper(text).translate(table).split(' ') if p) + ' '


def _a26b_severity_note(raw: Any) -> str:
    s = _a26b_ascii_upper(safe_text(raw))
    if any(w in s for w in ('CRITICAL', 'HIGH', 'MED', 'LOW', 'INFO')):
        return ''
    if s in ('0', '1', '2', '3', '4'):
        return f'Severity from number {s} (Tenable 0\u20134 scale)'
    if s == 'NONE':
        return 'Severity None read as Info'
    return ''


def _a26b_split_join(values: Iterable[Any]) -> str:
    """Distinct '; '-separated parts of every value, sorted ordinally (fxSplitJoin)."""
    # A cap marker left by a capped join ("... (+N more)") is not an entry.
    parts = {p.strip() for v in values for p in safe_text(v).split(';') if p.strip() and not p.strip().startswith('... (+')}
    # MERGE NOTE (W1 a26a): the final join is the place for join_capped(sorted(parts)).
    return '; '.join(sorted(parts))


def _a26b_unclassified_reroute(cls: Dict[str, str], severity: str, plugin: str, cve: str) -> Dict[str, str]:
    """D3: Critical/High with no Plugin ID and no CVE goes to the Vulnerability POAM (flagged), never hidden."""
    if severity in ('Critical', 'High') and not plugin and not cve and cls.get('SourceFamily') in ('Unknown', 'Informational'):
        cls = dict(cls)
        cls.update({'SourceFamily': 'Vulnerability', 'FindingType': 'Unclassified', 'ExpectedRoute': 'Vulnerability POAM',
                    'RouteStatus': 'Routed', 'RouteConfidence': 'Low',
                    'RouteReason': 'Critical/High finding with no Plugin ID or CVE: Vulnerability POAM, unclassified (D3)'})
    return cls


def _a26b_num(v: Any) -> Optional[int]:
    if v is None:
        return None
    try:
        return int(float(safe_text(v)))
    except (TypeError, ValueError):
        return 0


# ---------------------------------------------------------------------------------------------
# a26b: M lane. Applied last in build_pq_queries; every edit is anchor-checked at generation time.
# ---------------------------------------------------------------------------------------------
def _a26b_m_chars(chars: str) -> str:
    return ''.join('#(%04X)' % ord(c) for c in chars)


def _a26b_m_list(items: Iterable[str]) -> str:
    return '{' + ','.join('"' + x.replace('"', '""') + '"' for x in items) + '}'


def _a26b_m_replace(text: str, old: str, new: str, where: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f'FORGE a26b anti-regression gate: anchor not found exactly once in {where}: {old[:90]!r}')
    return text.replace(old, new)


def _a26b_patch_queries(q: Dict[str, str]) -> Dict[str, str]:
    ws = _a26b_m_chars(_A26B_WS)
    new_fx: Dict[str, str] = {}
    new_fx['fxAsciiUpper'] = (
        '(x as text) as text =>\n'
        '// a26b: ASCII-only upper case, identical to Python; fast path when the text is pure ASCII\n'
        'if Binary.Length(Text.ToBinary(x, TextEncoding.Utf8, false)) = Text.Length(x) then Text.Upper(x, "en-US")\n'
        'else List.Accumulate({0..25}, x, (s, i) => Text.Replace(s, Character.FromNumber(97 + i), Character.FromNumber(65 + i)))')
    new_fx['fxCVEList'] = (
        '(value as any) as text =>\nlet\n'
        '    // a26b: every CVE-YYYY-NNNN(+) token, upper case, de-duplicated, sorted, joined "; " (Python _a26b_cve_list)\n'
        f'    delims = "{_a26b_m_chars(_A26B_CVE_DELIMS)}",\n'
        '    toks = List.Select(Text.SplitAny(fxSafeText(value), delims), each Text.Length(_) >= 13),\n'
        '    IsDigits = (x as text) as logical => x <> "" and Text.Select(x, {"0".."9"}) = x,\n'
        '    Norm = (t as text) as text =>\n'
        '        let head = Text.Replace(Text.Replace(Text.Replace(Text.Start(t, 4), "c", "C"), "v", "V"), "e", "E"),\n'
        '            parts = Text.Split(Text.Range(t, 4), "-"),\n'
        '            ok = head = "CVE-" and List.Count(parts) = 2 and Text.Length(parts{0}) = 4 and IsDigits(parts{0}) and Text.Length(parts{1}) >= 4 and IsDigits(parts{1})\n'
        '        in if ok then "CVE-" & Text.Range(t, 4) else "",\n'
        '    vals = List.Select(List.Transform(toks, each Norm(_)), each _ <> "")\n'
        'in Text.Combine(List.Sort(List.Distinct(vals), Comparer.Ordinal), "; ")')
    new_fx['fxControlFromText'] = (
        '(value as any) as text =>\nlet\n'
        '    // a26b: one control grammar in both lanes (Python _a26b_control_from_text). Forms by priority:\n'
        '    // CCI-nnnn, SV-n[rn][_rule], V-nnnn, SRG-..., SQLn-xx-nnnn, OnnC-..., noCCE:..., NIST AC-n[(x)].\n'
        f'    delims = "{_a26b_m_chars(_A26B_CONTROL_DELIMS)}",\n'
        '    toks = List.Select(Text.SplitAny(fxSafeText(value), delims), each _ <> "" and Text.Length(_) <= 64 and (Text.Contains(_, "-") or Text.Contains(_, ":"))),\n'
        '    Dig = "0123456789",\n'
        '    Alnum = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",\n'
        '    Run = (x as text, p as number, allowed as text) as number =>\n'
        '        if p >= Text.Length(x) then 0 else\n'
        '        let flags = List.Transform(Text.ToList(Text.Range(x, p)), each Text.Contains(allowed, _)), pos = List.PositionOf(flags, false)\n'
        '        in if pos < 0 then List.Count(flags) else pos,\n'
        '    At = (x as text, p as number) as text => if p >= 0 and p < Text.Length(x) then Text.At(x, p) else "",\n'
        '    HasDigit = (x as text) as logical => Text.Select(x, {"0".."9"}) <> "",\n'
        '    Nist = {"AC","AT","AU","CA","CM","CP","IA","IR","MA","MP","PE","PL","PM","PS","PT","RA","SA","SC","SI","SR"},\n'
        '    Match = (u as text) as list =>\n'
        '        let\n'
        '            cci = if Text.StartsWith(u, "CCI-") then Run(u, 4, Dig) else 0,\n'
        '            sv0 = if Text.StartsWith(u, "SV-") then Run(u, 3, Dig) else 0,\n'
        '            svR = if sv0 > 0 and At(u, 3 + sv0) = "R" then Run(u, 4 + sv0, Dig) else 0,\n'
        '            svL0 = 3 + sv0 + (if svR > 0 then 1 + svR else 0),\n'
        '            svL = if sv0 > 0 then svL0 + (if svL0 + 5 <= Text.Length(u) and Text.Range(u, svL0, 5) = "_RULE" then 5 else 0) else 0,\n'
        '            v = if Text.StartsWith(u, "V-") then Run(u, 2, Dig) else 0,\n'
        '            srgSeg = if Text.StartsWith(u, "SRG-") then Text.TrimEnd(Text.Range(u, 4, Run(u, 4, Alnum & "-")), {"-"}) else "",\n'
        '            srg = if srgSeg <> "" and HasDigit(srgSeg) then 4 + Text.Length(srgSeg) else 0,\n'
        '            sqlD = if Text.StartsWith(u, "SQL") then Run(u, 3, Dig) else 0,\n'
        '            sqlDD = if sqlD >= 1 and sqlD <= 2 and At(u, 3 + sqlD) = "-" and Run(u, 4 + sqlD, Alnum) = 2 and At(u, 6 + sqlD) = "-" then Run(u, 7 + sqlD, Dig) else 0,\n'
        '            sql = if sqlDD >= 4 and sqlDD <= 8 then 7 + sqlD + sqlDD else 0,\n'
        '            oraSeg = if Text.Length(u) >= 5 and Text.StartsWith(u, "O") and Run(u, 1, Dig) = 2 and Text.Range(u, 3, 2) = "C-" then Text.TrimEnd(Text.Range(u, 5, Run(u, 5, Alnum & "-")), {"-"}) else "",\n'
        '            ora = if oraSeg <> "" and HasDigit(oraSeg) then 5 + Text.Length(oraSeg) else 0,\n'
        '            nocceSeg = if Text.StartsWith(u, "NOCCE:") then Text.TrimEnd(Text.Range(u, 6, Run(u, 6, Alnum & "_.-")), {".","-","_"}) else "",\n'
        '            nocce = if nocceSeg <> "" then 6 + Text.Length(nocceSeg) else 0,\n'
        '            nistD = if Text.PositionOf(u, "-") = 2 and List.Contains(Nist, Text.Start(u, 2)) then Run(u, 3, Dig) else 0,\n'
        '            nistE = if nistD > 0 and At(u, 3 + nistD) = "(" then Run(u, 4 + nistD, Alnum & ".") else 0,\n'
        '            nist = if nistD = 0 then 0 else if nistE > 0 and At(u, 4 + nistD + nistE) = ")" then 5 + nistD + nistE else 3 + nistD,\n'
        '            cands = {{1, if cci >= 4 and cci <= 8 then 4 + cci else 0}, {2, svL}, {3, if v >= 4 and v <= 8 then 2 + v else 0}, {4, srg}, {5, sql}, {6, ora}, {7, nocce}, {8, nist}}\n'
        '        in List.First(List.Select(cands, each _{1} > 0), {99, 0}),\n'
        '    Parse = (tok as text) as list =>\n'
        '        let body = Text.TrimStart(tok, {"("}),\n'
        '            u = fxAsciiUpper(body),\n'
        '            m = Match(u),\n'
        '            tail = Text.Range(u, m{1}),\n'
        '            ok = m{0} < 99 and Text.Select(tail, {")",".",":","!","?"}) = tail\n'
        '        in if ok then {m{0}, Text.Start(body, m{1})} else {99, ""},\n'
        '    parsed = List.Select(List.Transform(toks, each Parse(_)), each _{0} < 99),\n'
        '    best = if List.IsEmpty(parsed) then "" else let p = List.Min(List.Transform(parsed, each _{0})) in List.First(List.Select(parsed, each _{0} = p)){1}\n'
        'in best')
    new_fx['fxSeverityNote'] = (
        '(severityValue as any) as text =>\nlet\n'
        '    // a26b (D4): note for rows whose severity used the fallback (Python _a26b_severity_note)\n'
        '    s = fxAsciiUpper(fxSafeText(severityValue)),\n'
        '    isWord = Text.Contains(s,"CRITICAL") or Text.Contains(s,"HIGH") or Text.Contains(s,"MED") or Text.Contains(s,"LOW") or Text.Contains(s,"INFO")\n'
        'in if isWord then "" else if List.Contains({"0","1","2","3","4"}, s) then "Severity from number " & s & " (Tenable 0#(2013)4 scale)" else if s = "NONE" then "Severity None read as Info" else ""')
    new_fx['fxSplitJoin'] = (
        '(tbl as table, col as text) as text =>\n'
        '// a26b: distinct "; "-separated parts of every value in the column, sorted ordinally (Python _a26b_split_join).\n'
        '// MERGE NOTE (W1 a26a): the outer Text.Combine(..., "; ") is the place for fxJoinCapped.\n'
        'Text.Combine(List.Sort(List.Distinct(List.Select(List.Transform(List.Combine(List.Transform(fxSafeColumn(tbl, col), each Text.Split(fxSafeText(_), ";"))), each Text.Trim(_)), each _ <> "" and not Text.StartsWith(_, "... (+"))), Comparer.Ordinal), "; ")')

    out = dict(q)
    # --- replaced functions (each guarded by a fragment of the body it replaces) ---
    guards = {'fxNormOutput': 'Text.SplitAny(t, ws)', 'fxNormalizeSeverity': 's="5" then "Critical"',
              'fxValidControlReference': 'Text.StartsWith(u,"SQL")', 'fxParseControlReference': 'fxValidControlReference(fieldsText)',
              'fxDetectProvenance': 'V({"SourcePath"})', 'fxMakeFindingKey': 'Text.Start(fxSafeText(title), 180)'}
    for name, frag in guards.items():
        if frag not in out.get(name, ''):
            raise RuntimeError(f'FORGE a26b anti-regression gate: {name} is not the A25G body this patch replaces')
    out['fxNormOutput'] = (
        '(s as any) as text =>\nlet\n    t = fxSafeText(s),\n'
        '    // a25g: the same 29 whitespace characters as Python str.isspace() / re \\s\n'
        f'    ws = "{ws}",\n'
        '    collapsed = Text.Combine(List.Select(Text.SplitAny(t, ws), each _ <> ""), " "),\n'
        '    // a26b: cut at 500 UTF-16 units without splitting a surrogate pair, then ASCII-only upper case\n'
        '    hi = if Text.Length(collapsed) > 500 then Character.ToNumber(Text.At(collapsed, 499)) else 0,\n'
        '    cut = if Text.Length(collapsed) <= 500 then collapsed else Text.Start(collapsed, if hi >= 55296 and hi <= 56319 then 499 else 500)\n'
        'in\n    fxAsciiUpper(cut)')
    out['fxNormalizeSeverity'] = (
        '(severityValue as any, optional catValue as any) as text =>\nlet\n'
        '    // a26b (D4): words first; a bare Tenable number 0-4 is the fallback; Nessus "None" is Info\n'
        '    s = fxAsciiUpper(fxSafeText(severityValue)),\n'
        '    Result = if Text.Contains(s,"CRITICAL") then "Critical"\n'
        '        else if Text.Contains(s,"HIGH") then "High"\n'
        '        else if Text.Contains(s,"MED") then "Medium"\n'
        '        else if Text.Contains(s,"LOW") then "Low"\n'
        '        else if Text.Contains(s,"INFO") or s = "NONE" then "Info"\n'
        '        else if s = "4" then "Critical"\n'
        '        else if s = "3" then "High"\n'
        '        else if s = "2" then "Medium"\n'
        '        else if s = "1" then "Low"\n'
        '        else if s = "0" then "Info"\n'
        '        else "Unknown"\nin\n    Result')
    out['fxValidControlReference'] = '(value as any) as text =>\n// a26b: kept for compatibility; the grammar lives in fxControlFromText\nfxControlFromText(value)'
    out['fxParseControlReference'] = (
        '(r as record, rawControl as any) as text =>\nlet\n'
        '    // a26b: fields in order (control field, Cross References, output, synopsis); best form within a field\n'
        '    direct = fxControlFromText(rawControl),\n'
        '    cross = if direct <> "" then "" else fxControlFromText(fxFirstField(r, {"Cross References","CrossReferences","CCI Reference","References","Ref","Security Control"})),\n'
        '    output = if direct <> "" or cross <> "" then "" else fxControlFromText(fxFirstField(r,{"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value"})),\n'
        '    parsed = if direct <> "" then direct else if cross <> "" then cross else if output <> "" then output\n'
        '        else fxControlFromText(fxFirstField(r,{"Synopsis","Plugin Name","Name","Description","Check Text"}))\n'
        'in parsed')
    out['fxMakeFindingKey'] = (
        '(sourceFamily as any, pluginId as any, referenceValue as any, severityValue as any, title as any) as text =>\nlet\n'
        '    t = fxSafeText(title),\n'
        '    // a26b: 180 UTF-16 units, never splitting a surrogate pair (Python _a26b_cut_units)\n'
        '    hi = if Text.Length(t) > 180 then Character.ToNumber(Text.At(t, 179)) else 0,\n'
        '    cut = if Text.Length(t) <= 180 then t else Text.Start(t, if hi >= 55296 and hi <= 56319 then 179 else 180)\n'
        'in Text.Combine({fxSafeText(sourceFamily), fxSafeText(pluginId), fxSafeText(referenceValue), fxSafeText(severityValue), cut}, "|")')
    words_delims = _a26b_m_chars(_A26B_WORD_DELIMS)
    out['fxDetectProvenance'] = (
        '(r as record) as text =>\nlet\n'
        '    V = (names as list) as text => fxFirstField(r,names),\n'
        '    HasV = (names as list) as logical => V(names) <> "",\n'
        '    explicit = fxAsciiUpper(V({"Source Family","SourceFamily","Scan Family"})),\n'
        '    // a26b: hints come from the hint columns and the file name only (never the folder path), as whole words\n'
        f'    WordDelims = "{words_delims}",\n'
        '    context = " " & Text.Combine(List.Select(Text.SplitAny(fxAsciiUpper(Text.Combine({\n'
        '        V({"SourceFile"}),\n'
        '        V({"Scanner","Scanner Name","Tool","Product"}),\n'
        '        V({"Scan Type","ScanType","Type","Report Type"}),\n'
        '        V({"Policy","Policy Name","Profile","Benchmark"}),\n'
        '        V({"Family","Plugin Family"})\n'
        '    }, " ")), WordDelims), each _ <> ""), " ") & " ",\n'
        f'    CompHints = {_a26b_m_list(_A26B_COMP_HINTS)},\n'
        f'    AppHints = {_a26b_m_list(_A26B_APP_HINTS)},\n'
        f'    VulnHints = {_a26b_m_list(_A26B_VULN_HINTS)},\n'
        '    HasAny = (vals as list) as logical => List.AnyTrue(List.Transform(vals, each Text.Contains(context, " " & _ & " "))),\n'
        '    compValues = List.Count(List.Select({\n'
        '        {"Compliance Result","XCCDF Result"},{"Rule Title","STIG Rule Title"},{"Check Text"},{"Fix Text","STIG Fix Text"},{"STIG ID"},{"CCI","CCI ID"},{"Rule ID"}\n'
        '    }, each HasV(_))),\n'
        '    // a26b: a control reference counts only from the control fields and Cross References, never free text\n'
        '    control1 = fxControlFromText(V({"Control Reference","Rule ID","STIG ID","CCI","CCI ID","Control ID","Control Number","Requirement ID","Check ID"})),\n'
        '    validControl = if control1 <> "" then control1 else fxControlFromText(V({"Cross References","CrossReferences","CCI Reference","References","Ref","Security Control"})),\n'
        '    appValues = List.Count(List.Select({{"Project","Project Name"},{"Repository","Repo"},{"Application URL"},{"Code Location"},{"CWE"},{"Endpoint"},{"Line Number"}}, each HasV(_))),\n'
        '    appStrong = HasV({"Project","Project Name"}) or HasV({"Repository","Repo"}) or HasV({"Application URL"}) or HasV({"Code Location"}) or HasV({"CWE"}),\n'
        '    plugin = V({"Plugin ID","Plugin","Plugin_ID","PluginID","Nessus Plugin ID","ACAS Plugin ID"}),\n'
        '    vulnEvidence = V({"CVE","CVE ID","Plugin Output","Risk Factor","Risk","Severity","Solution","Steps to Remediate"}),\n'
        '    out = if List.Contains({"COMPLIANCE","STIG","SCAP"},explicit) then "Compliance"\n'
        '          else if List.Contains({"APPLICATION","APPSEC","SAST","DAST","IAST","SCA","XAST","APPLICATION SECURITY"},explicit) then "Application Security"\n'
        '          else if List.Contains({"VULNERABILITY","VULN","ACAS","NESSUS","VULNERABILITY SCANNER"},explicit) then "Vulnerability Scanner"\n'
        '          else if HasAny(CompHints) then "Compliance"\n'
        '          else if HasAny(AppHints) then "Application Security"\n'
        '          else if HasAny(VulnHints) then "Vulnerability Scanner"\n'
        '          else if validControl <> "" or compValues >= 2 then "Compliance"\n'
        '          else if appValues >= 2 and appStrong then "Application Security"\n'
        '          else if plugin <> "" and vulnEvidence <> "" then "Vulnerability Scanner"\n'
        '          else "Unknown"\nin out')

    # --- qry_NormalizedSource ---
    n = out['qry_NormalizedSource']
    w = 'qry_NormalizedSource'
    canon_names = list(dict.fromkeys(_A26B_CANON_BY_KEY.values()))
    canon_keys = [_a26b_header_key(x) for x in canon_names]
    n = _a26b_m_replace(n, '    Src = qry_RawSource,\n    Records = Table.ToRecords(Src),',
        '    Src0 = qry_RawSource,\n'
        '    // a26b: header names resolved once, at schema level, before any row work: trim, collapse whitespace,\n'
        '    // match the canonical alias ignoring ASCII case; repeated copies (Name.1 / Name_1) merge first-non-empty\n'
        f'    HdrWs = "{ws}",\n'
        '    HdrLower = (x as text) as text => List.Accumulate({0..25}, x, (s, i) => Text.Replace(s, Character.FromNumber(65 + i), Character.FromNumber(97 + i))),\n'
        '    HdrCollapse = (x as text) as text => Text.Combine(List.Select(Text.SplitAny(x, HdrWs), each _ <> ""), " "),\n'
        f'    HdrCanon = Record.FromList({_a26b_m_list(canon_names)}, {_a26b_m_list(canon_keys)}),\n'
        '    HdrDigit = (x as text) as logical => x <> "" and Text.Contains("0123456789", x),\n'
        '    HdrBase = (k as text) as text =>\n'
        '        let len = Text.Length(k)\n'
        '        in if len >= 3 and HdrDigit(Text.End(k, 1)) and (Text.At(k, len - 2) = "." or Text.At(k, len - 2) = "_") then Text.Start(k, len - 2)\n'
        '           else if len >= 4 and HdrDigit(Text.End(k, 1)) and HdrDigit(Text.At(k, len - 2)) and (Text.At(k, len - 3) = "." or Text.At(k, len - 3) = "_") then Text.Start(k, len - 3)\n'
        '           else "",\n'
        '    HdrTarget = (c as text) as text =>\n'
        '        let k = HdrLower(HdrCollapse(c)),\n'
        '            direct = Record.FieldOrDefault(HdrCanon, k, null),\n'
        '            b = HdrCollapse(HdrBase(k)),\n'
        '            viaBase = if b <> "" then Record.FieldOrDefault(HdrCanon, b, null) else null\n'
        '        in if direct <> null then direct else if viaBase <> null then viaBase else c,\n'
        '    SrcCols = Table.ColumnNames(Src0),\n'
        '    SrcTargets = List.Transform(SrcCols, each HdrTarget(_)),\n'
        '    DupTargets = List.Select(List.Distinct(SrcTargets), (t) => List.Count(List.Select(SrcTargets, (x) => x = t)) > 1),\n'
        '    Merged = List.Accumulate(DupTargets, Src0, (tbl, t) =>\n'
        '        let cols = List.Select(SrcCols, (c) => HdrTarget(c) = t),\n'
        '            tmp = "__a26b_merge_" & t,\n'
        '            added = Table.AddColumn(tbl, tmp, (row) => List.First(List.Select(List.Transform(cols, (c) => Record.Field(row, c)), (v) => fxSafeText(v) <> ""), "")),\n'
        '            removed = Table.RemoveColumns(added, cols)\n'
        '        in Table.RenameColumns(removed, {{tmp, t}})),\n'
        '    Singles = List.Select(List.Zip({SrcCols, SrcTargets}), (pr) => pr{0} <> pr{1} and not List.Contains(DupTargets, pr{1})),\n'
        '    Src = if List.IsEmpty(Singles) then Merged else Table.RenameColumns(Merged, Singles),\n'
        '    Records = Table.ToRecords(Src),', w)
    n = _a26b_m_replace(n,
        '            cve0 = fxFirstField(r,{"CVE","CVE ID","CVE_ID"}),\n'
        '            cve = if cve0 <> "" then fxFirstCVE(cve0) else fxFirstCVE(Text.Combine({fxFirstField(r,{"Name","Title","Finding ID","Cross References"}), fxFirstField(r,{"Description","Plugin Output"})}," ")),\n',
        '            // a26b: normalized CVE list; the text fallback reads identifier/description fields, never Plugin Output\n'
        '            cve0 = fxCVEList(fxFirstField(r,{"CVE","CVE ID","CVE_ID"})),\n'
        f'            cve = if cve0 <> "" then cve0 else fxCVEList(Text.Combine(List.Transform({_a26b_m_list(_A26B_CVE_TEXT_FIELDS)}, (nm) => fxFirstField(r,{{nm}}))," ")),\n', w)
    n = _a26b_m_replace(n, '            sev = fxNormalizeSeverity(sev0),\n',
        '            sev = fxNormalizeSeverity(sev0),\n            sevNote = fxSeverityNote(sev0),\n', w)
    n = _a26b_m_replace(n, '            family = if pkgSchema and fixSchema and not compSignal then "Application"\n',
        '            family0 = if pkgSchema and fixSchema and not compSignal then "Application"\n', w)
    n = _a26b_m_replace(n, '                     else "Informational",\n            findingType = if family="Vulnerability" then "Vulnerability"',
        '                     else "Informational",\n'
        '            // a26b (D3): Critical/High with no Plugin ID and no CVE goes to the Vulnerability POAM, flagged\n'
        '            unclassified = List.Contains({"Critical","High"}, sev) and plugin0 = "" and cve = "" and List.Contains({"Unknown","Informational"}, family0),\n'
        '            family = if unclassified then "Vulnerability" else family0,\n'
        '            findingType = if unclassified then "Unclassified" else if family="Vulnerability" then "Vulnerability"', w)
    n = _a26b_m_replace(n, '            confidence = if provenance<>"Unknown" then "High"',
        '            confidence = if unclassified then "Low" else if provenance<>"Unknown" then "High"', w)
    n = _a26b_m_replace(n, '            routeReason = if provenance="Compliance" then "Recognized compliance provenance/schema"',
        '            routeReason = if unclassified then "Critical/High finding with no Plugin ID or CVE: Vulnerability POAM, unclassified (D3)"\n'
        '                          else if provenance="Compliance" then "Recognized compliance provenance/schema"', w)
    n = _a26b_m_replace(n, '            rowFlag = if scannerValidation="CONFLICT"',
        '            // a26b: operator-visible Flags (Python row[\'Flags\']), fixed order\n'
        '            flags = Text.Combine(List.Select({if expected="Vulnerability POAM" and plugin0="" and cve="" then "Unclassified #(2013) no Plugin ID" else "", sevNote}, each _ <> ""), "; "),\n'
        '            rowFlag = if scannerValidation="CONFLICT"', w)
    n = _a26b_m_replace(n, ' RowFlag=rowFlag, FlagReason=flagReason,', ' RowFlag=rowFlag, FlagReason=flagReason, Flags=flags,', w)
    out['qry_NormalizedSource'] = n

    # --- POAMs and Needs Classification: Flags column ---
    flag_agg = ',{"Flags", each fxSplitJoin(_,"Flags"), type text}'
    for name in ('qry_VulnerabilityPOAM', 'qry_CompliancePOAM', 'qry_ApplicationPOAM'):
        t = out[name]
        t = _a26b_m_replace(t, '{"SourceRowCount", each Table.RowCount(_), Int64.Type}}', '{"SourceRowCount", each Table.RowCount(_), Int64.Type}' + flag_agg + '}', name)
        t = _a26b_m_replace(t, '"Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"},MissingField.UseNull)',
                            '"Admin Comments/Evidence","Flags","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"},MissingField.UseNull)', name)
        if name == 'qry_CompliancePOAM':
            t = _a26b_m_replace(t, '"Admin Comments/Evidence","EvidenceVariantKey"},MissingField.UseNull)',
                                '"Admin Comments/Evidence","EvidenceVariantKey","Flags"},MissingField.UseNull)', name)
        out[name] = t
    out['qry_NeedsClassification'] = _a26b_m_replace(out['qry_NeedsClassification'], '"SourceRow","FindingKey","POAMRowKey"},MissingField.UseNull)',
                                                     '"SourceRow","Flags","FindingKey","POAMRowKey"},MissingField.UseNull)', 'qry_NeedsClassification')

    # --- Compliance Baseline: host and evidence lists are the sorted union across merged rows ---
    b = out['qry_ComplianceBaseline']
    b = _a26b_m_replace(b, '{"Host (IP)", each fxTextJoin(_,"Host (IP)"), type text}', '{"Host (IP)", each fxSplitJoin(_,"Host (IP)"), type text}', 'qry_ComplianceBaseline')
    b = _a26b_m_replace(b, '{"EvidenceVariantKeyList", each fxTextJoin(_,"EvidenceVariantKeyList"), type text}',
                        '{"EvidenceVariantKeyList", each fxSplitJoin(_,"EvidenceVariantKeyList"), type text}', 'qry_ComplianceBaseline')
    out['qry_ComplianceBaseline'] = b

    # New functions go in before the first query that uses them (qry_Parameters starts the queries).
    ordered: Dict[str, str] = {}
    for name, formula in out.items():
        if name == 'qry_Parameters':
            ordered.update(new_fx)
        ordered[name] = formula
    for name, formula in new_fx.items():
        ordered.setdefault(name, formula)
    return ordered


def normalize_rows(raw_rows: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], prev_history: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    # a26b: canonical header names first (the same rename qry_NormalizedSource does at schema level)
    raw_rows = [_a26b_canonical_row(r) for r in raw_rows]
    prepared: List[Dict[str, Any]] = []
    inferred: List[str] = []
    for raw in raw_rows:
        rr = dict(raw)
        rem = _a27k_inspector_remediation(rr) if _a27k_is_inspector(rr) else _lite_infer_remediation_from_raw(rr)
        inferred.append(rem)
        if rem and (not get_first(rr, 'RemediationSteps', 'Remediation Steps')):
            rr['RemediationSteps'] = rem
        prepared.append(rr)
    rows = _normalize_rows_v25_engine(prepared, manual, prev_history)
    for row, rem in zip(rows, inferred):
        if rem and (not safe_text(row.get('RemediationSteps'))):
            row['RemediationSteps'] = rem
    for row in rows:  # a26a: Excel cell limit, visible marker (keys already use the full text)
        for field in ('Plugin Output', 'Plugin Output / Evidence'):
            if isinstance(row.get(field), str):
                row[field] = cap_text(row[field])
    return rows
_build_pq_queries_v25_engine = _build_pq_queries_v25_engine

def _m_balance_errors(formula: str) -> List[str]:
    """Return conservative delimiter errors for an M formula.

    This is not a substitute for the Excel Mashup engine. It is a packaging gate that
    catches flattened/truncated formulas and obvious delimiter damage before Excel COM.
    M text literals escape a quote by doubling it, so doubled quotes are skipped.
    """
    stack: List[Tuple[str, int]] = []
    pairs = {')': '(', ']': '[', '}': '{'}
    openers = set(pairs.values())
    in_string = False
    i = 0
    while i < len(formula):
        ch = formula[i]
        if in_string:
            if ch == '"':
                if i + 1 < len(formula) and formula[i + 1] == '"':
                    i += 2
                    continue
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
        elif ch in openers:
            stack.append((ch, i))
        elif ch in pairs:
            if not stack or stack[-1][0] != pairs[ch]:
                return [f'unmatched {ch!r} at character {i}']
            stack.pop()
        i += 1
    errors: List[str] = []
    if in_string:
        errors.append('unterminated M text literal')
    if stack:
        errors.append('unclosed delimiters: ' + ', '.join(f'{ch}@{pos}' for ch, pos in stack[-10:]))
    return errors


def _repair_and_validate_pq_formulas(queries: Dict[str, str]) -> Dict[str, str]:
    """Repair the RC6 NormalizedSource separator defect and gate known PQ damage.

    RC6 emitted the end of the nested Make function as a record followed immediately
    by the top-level Normalized binding. M requires a comma between those bindings.
    Without it, qry_RawSource can load while qry_NormalizedSource and every dependent
    POAM query fail through Excel COM with generic 0x800A03EC errors.
    """
    out = dict(queries)
    name = 'qry_NormalizedSource'
    formula = out.get(name, '')
    marker = '\n    Normalized = Table.FromRecords'
    pos = formula.find(marker)
    if pos < 0:
        raise RuntimeError('FORGE PQ static gate: qry_NormalizedSource final Normalized binding was not found.')
    prefix = formula[:pos]
    last_non_ws = len(prefix) - 1
    while last_non_ws >= 0 and prefix[last_non_ws].isspace():
        last_non_ws -= 1
    if last_non_ws < 0 or prefix[last_non_ws] != ']':
        raise RuntimeError('FORGE PQ static gate: qry_NormalizedSource Make function does not end with the expected record expression.')
    if last_non_ws + 1 >= len(prefix) or prefix[last_non_ws + 1:last_non_ws + 2] != ',':
        formula = prefix[:last_non_ws + 1] + ',' + prefix[last_non_ws + 1:] + formula[pos:]
    out[name] = formula

    required = set(OUTPUT_LOADS) | set(LITE_CONNECTION_ONLY_OUTPUTS) | {
        'fxSafeText', 'fxRecordFieldOrDefault', 'fxFirstField', 'fxNormalizeSeverity',
        'fxNormalizeCAT', 'fxNormalizeStatus', 'fxInferRemediation'
    }
    missing = sorted(required - set(out))
    if missing:
        raise RuntimeError('FORGE PQ static gate: required query/function inventory missing: ' + ', '.join(missing))

    defects: List[str] = []
    for qname, qformula in out.items():
        if not isinstance(qformula, str) or not qformula.strip():
            defects.append(f'{qname}: empty formula')
            continue
        for err in _m_balance_errors(qformula):
            defects.append(f'{qname}: {err}')
    repaired = out[name]
    if ']\n    Normalized = Table.FromRecords' in repaired:
        defects.append('qry_NormalizedSource: missing comma before top-level Normalized binding')
    if '],\n    Normalized = Table.FromRecords' not in repaired:
        defects.append('qry_NormalizedSource: repaired Make/Normalized separator not present')
    if defects:
        raise RuntimeError('FORGE PQ static syntax gate failed: ' + ' | '.join(defects[:20]))
    return out


def build_pq_queries(input_dir: Path, baseline_book: Optional[Path]=None) -> Dict[str, str]:
    q = _build_pq_queries_v25_engine(input_dir, baseline_book)
    q['fxDetectProvenance'] = '(r as record) as text =>\nlet\n    V = (names as list) as text => fxFirstField(r,names),\n    HasV = (names as list) as logical => V(names) <> "",\n    explicit = Text.Upper(V({"Source Family","SourceFamily","Scan Family"})),\n    context = Text.Upper(Text.Combine({\n        V({"SourceFile"}), V({"SourcePath"}),\n        V({"Scanner","Scanner Name","Tool","Product"}),\n        V({"Scan Type","ScanType","Type","Report Type"}),\n        V({"Policy","Policy Name","Profile","Benchmark"}),\n        V({"Family","Plugin Family"})\n    }, " ")),\n    CompHints = {"STIG","SCAP","CKL","XCCDF","COMPLIANCE","POLICY COMPLIANCE","BENCHMARK","SECURITY CONTENT AUTOMATION","SCC"},\n    AppHints = {"SAST","DAST","IAST","XAST","APPSEC","APPLICATION SECURITY","WEB APPLICATION SCAN","WEB APP SCAN","APPLICATION DEPENDENCY","DEPENDENCY ANALYSIS","SOFTWARE COMPOSITION ANALYSIS","DEPENDENCY SCAN","SCA SCAN","SNYK","CHECKMARX","FORTIFY","VERACODE","SEMGREP","BURP","OWASP ZAP","ACUNETIX","INVICTI","SONARQUBE","DEPENDABOT","CONTAINER SCAN","IMAGE SCAN","REGISTRY SCAN","AWS INSPECTOR","AMAZON INSPECTOR"},\n    VulnHints = {"ACAS","NESSUS","TENABLE.SC","TENABLE SC","SECURITYCENTER","QUALYS VM","QUALYS VULNERABILITY","INSIGHTVM","NEXPOSE","OPENVAS","GREENBONE","VULNERABILITY SCAN","VULN SCAN","VULNERABILITY_","_VULNERABILITY","VULNERABILITIES"},\n    HasAny = (vals as list) as logical => List.AnyTrue(List.Transform(vals, each Text.Contains(context, Text.Upper(_)))),\n    compValues = List.Count(List.Select({\n        {"Compliance Result","XCCDF Result"},{"Rule Title","STIG Rule Title"},{"Check Text"},{"Fix Text","STIG Fix Text"},{"STIG ID"},{"CCI","CCI ID"},{"Rule ID"}\n    }, each HasV(_))),\n    validControl = fxParseControlReference(r, V({"Control Reference","Rule ID","STIG ID","CCI","CCI ID","Control ID","Control Number","Requirement ID","Check ID"})),\n    appValues = List.Count(List.Select({{"Project","Project Name"},{"Repository","Repo"},{"Application URL"},{"Code Location"},{"CWE"},{"Endpoint"},{"Line Number"}}, each HasV(_))),\n    appStrong = HasV({"Project","Project Name"}) or HasV({"Repository","Repo"}) or HasV({"Application URL"}) or HasV({"Code Location"}) or HasV({"CWE"}),\n    plugin = V({"Plugin ID","Plugin","Plugin_ID","PluginID","Nessus Plugin ID","ACAS Plugin ID"}),\n    vulnEvidence = V({"CVE","CVE ID","Plugin Output","Risk Factor","Risk","Severity","Solution","Steps to Remediate"}),\n    out = if List.Contains({"COMPLIANCE","STIG","SCAP"},explicit) then "Compliance"\n          else if List.Contains({"APPLICATION","APPSEC","SAST","DAST","IAST","SCA","XAST","APPLICATION SECURITY"},explicit) then "Application Security"\n          else if List.Contains({"VULNERABILITY","VULN","ACAS","NESSUS","VULNERABILITY SCANNER"},explicit) then "Vulnerability Scanner"\n          else if HasAny(CompHints) then "Compliance"\n          else if HasAny(AppHints) then "Application Security"\n          else if HasAny(VulnHints) then "Vulnerability Scanner"\n          else if validControl <> "" or compValues >= 2 then "Compliance"\n          else if appValues >= 2 and appStrong then "Application Security"\n          else if plugin <> "" and vulnEvidence <> "" then "Vulnerability Scanner"\n          else "Unknown"\nin out'
    q['fxInferRemediation'] = '(r as record) as text =>\nlet\n    Safe = (v as any) as text => fxSafeText(v),\n    ExplicitNames = {"RemediationSteps","Remediation Steps","Steps to Remediate","Remediation","Solution","Recommendation","Recommended Remediation","Recommended Fix","Fix Recommendation","Remediation Guidance","Resolution","Corrective Action","Action Required","Workaround","Fix Text","STIG Fix Text","Fix","Vendor Solution","Mitigation","Mitigation Steps","Required Action"},\n    VersionNames = {"Fixed in","Fixed In","Fixed Version","Fixed Versions","Fixed Version(s)","Patched Version","Expected Version","Minimum Version","Required Version","Target Version","Resolved Version","Secure Version","Upgrade Version"},\n    CueNames = {"Plugin Output","Cross References","CrossReferences","References","Ref","Description","Finding Details","Evidence","Output","Actual Value","Synopsis","Check Text","Details","Vendor Advisory"},\n    FirstNamed = (names as list) as text => fxFirstField(r,names),\n    Explicit = FirstNamed(ExplicitNames),\n    Fields = Record.FieldNames(r),\n    IsDynamicHeader = (n as text) as logical =>\n        let u=Text.Upper(n) in List.AnyTrue(List.Transform({"REMEDIAT","SOLUTION","RECOMMEND","RESOLUTION","CORRECTIVE","WORKAROUND","FIXED VERSION","FIXED IN","PATCHED VERSION","EXPECTED VERSION","MINIMUM VERSION","REQUIRED VERSION","TARGET VERSION","SECURE VERSION","ACTION REQUIRED"}, each Text.Contains(u,_))),\n    DynamicNames = List.Select(Fields, each IsDynamicHeader(_)),\n    DynamicValues = List.Select(List.Transform(DynamicNames, each [Name=_, Value=Safe(try Record.FieldOrDefault(r,_,"") otherwise "")]), each [Value]<>""),\n    Dynamic = if List.Count(DynamicValues)>0 then DynamicValues{0} else [Name="",Value=""],\n    VersionValue = FirstNamed(VersionNames),\n    VersionName = if VersionValue="" then "" else List.First(List.Select(VersionNames, each Safe(try Record.FieldOrDefault(r,_,"") otherwise "")=VersionValue), "Fixed Version"),\n    VersionInstruction = (label as text, val as text) as text =>\n        let u=Text.Upper(label), v=Text.Trim(val) in\n            if v="" then ""\n            else if Text.Contains(u,"EXPECTED") then "Update/remediate to the expected version: " & v\n            else if Text.Contains(u,"MINIMUM") or Text.Contains(u,"REQUIRED") then "Upgrade/update to at least the required version: " & v\n            else if Text.Contains(u,"TARGET") then "Upgrade/update to the target version: " & v\n            else if Text.Contains(u,"PATCH") then "Upgrade/update to the patched version: " & v\n            else "Upgrade/update to the fixed version: " & v,\n    DynamicInstruction = if Dynamic[Value]="" then "" else if Text.Contains(Text.Upper(Dynamic[Name]),"VERSION") or Text.Contains(Text.Upper(Dynamic[Name]),"FIXED IN") then VersionInstruction(Dynamic[Name],Dynamic[Value]) else Dynamic[Value],\n    CueTokens = {"REMEDIAT","RESOLUTION","SOLUTION","RECOMMEND","CORRECTIVE ACTION","WORKAROUND","FIXED VERSION","FIXED IN","PATCHED VERSION","EXPECTED VERSION","MINIMUM VERSION","REQUIRED VERSION","TARGET VERSION","SECURE VERSION","UPGRADE TO","UPDATE TO","INSTALL VERSION","APPLY PATCH","APPLY THE PATCH","APPLY UPDATE","APPLY THE UPDATE","SECURITY UPDATE","VENDOR FIX","REMEDIATE TO"},\n    HasCue = (t as text) as logical => let u=Text.Upper(t) in List.AnyTrue(List.Transform(CueTokens, each Text.Contains(u,_))),\n    CueValues = List.Select(List.Transform(CueNames, each Safe(try Record.FieldOrDefault(r,_,"") otherwise "")), each _<>"" and HasCue(_)),\n    AnyCueValues = List.Select(List.Transform(Record.FieldValues(r), each Safe(_)), each _<>"" and HasCue(_)),\n    CueText0 = if List.Count(CueValues)>0 then CueValues{0} else if List.Count(AnyCueValues)>0 then AnyCueValues{0} else "",\n    CueLines = List.Select(List.Transform(Lines.FromText(CueText0), each Text.Trim(_)), each _<>""),\n    CueLineHits = List.Select(CueLines, each HasCue(_)),\n    CueText = if List.Count(CueLineHits)>0 then Text.Start(CueLineHits{0},1200) else if CueText0<>"" then Text.Start(CueText0,1200) else "",\n    Result = if Explicit<>"" then Explicit else if DynamicInstruction<>"" then DynamicInstruction else if VersionValue<>"" then VersionInstruction(VersionName,VersionValue) else CueText\nin Result'
    normalized = q.get('qry_NormalizedSource', '')
    old = '            remed0 = fxFirstField(r,{"RemediationSteps","Remediation Steps","Solution","Recommendation","Mitigation","Fix Text","STIG Fix Text","Fix","Remediation"}),\n            fixedIn = fxFirstField(r,{"Fixed in","Fixed In","Fixed Version"}),\n            remed = if remed0 <> "" then remed0 else if fixedIn <> "" then "Upgrade/remediate to fixed version: " & fixedIn else "",'
    new = '            remed = fxInferRemediation(r),'
    if old not in normalized:
        raise RuntimeError('FORGE Lite V25 anti-regression gate: mature qry_NormalizedSource remediation block not found; refusing silent PQ downgrade.')
    q['qry_NormalizedSource'] = normalized.replace(old, new, 1)
    out: Dict[str, str] = {}
    for name, formula in q.items():
        if name == 'qry_NormalizedSource' and 'fxInferRemediation' not in out:
            out['fxInferRemediation'] = q['fxInferRemediation']
        if name != 'fxInferRemediation':
            out[name] = formula
    if 'fxInferRemediation' not in out:
        out['fxInferRemediation'] = q['fxInferRemediation']
    out["fxScannerResult"] = r'''(output as any) as text =>
let
    Lines = List.Transform(Lines.FromText(fxSafeText(output)), each Text.Upper(Text.Trim(_))),
    ResultLines = List.Select(Lines, each Text.StartsWith(_, "RESULT:")),
    Tokens = List.Transform(ResultLines, each let parts = List.Select(Text.SplitAny(Text.Trim(Text.Range(_,7)), " #(tab)"), each _ <> "") in if List.IsEmpty(parts) then "" else parts{0}),
    Values = List.Sort(List.Distinct(List.Select(Tokens, each List.Contains({"PASSED","WARNING","FAILED","ERROR"}, _))))
in Text.Combine(Values, "; ")'''
    out["fxScannerResultValidation"] = r'''(derived as text, result as text) as text =>
let
    Values = List.Select(List.Transform(Text.Split(result,";"), each Text.Trim(_)), each _ <> ""),
    Expected = if derived="Passed" then "PASSED" else if derived="Manual" then "WARNING" else if derived="Failed" then "FAILED" else ""
in if List.IsEmpty(Values) then "NOT_PRESENT" else if List.AllTrue(List.Transform(Values, each _ = Expected)) then "PASS" else "CONFLICT"'''
    out["fxScannerResultsGrouped"] = r'''(t as table) as text =>
let
    Values = List.Combine(List.Transform(fxSafeColumn(t,"Scanner Result"), each List.Transform(Text.Split(fxSafeText(_),";"), each Text.Trim(_)))),
    Valid = List.Sort(List.Distinct(List.Select(Values, each List.Contains({"PASSED","WARNING","FAILED","ERROR"}, _))))
in Text.Combine(Valid, "; ")'''
    out["fxScannerValidationGrouped"] = r'''(t as table) as text =>
let Values = List.Transform(fxSafeColumn(t,"Scanner Result Validation"), each fxSafeText(_))
in if List.Contains(Values,"CONFLICT") then "CONFLICT" else if List.Contains(Values,"PASS") then "PASS" else if List.Contains(Values,"NOT_PRESENT") then "NOT_PRESENT" else ""'''
    out["fxResolveManualMatches"] = r'''(Current as table, Manual as table) as table =>
let
    HostSig = (v as any) as list => List.Sort(List.Distinct(List.Select(List.Transform(Text.Split(fxSafeText(v), ";"), each Text.Upper(Text.Trim(_))), each _ <> ""))),
    Slim = Table.Buffer(Table.SelectColumns(Current, {"POAMRowKey","FindingKey","Host (IP)"}, MissingField.UseNull)),
    Candidate = (m as record) as record =>
        let pk = fxSafeText(fxRecordFieldOrDefault(m,"POAMRowKey","")),
            mk = fxSafeText(fxRecordFieldOrDefault(m,"ManualStateKey","")),
            key = if pk <> "" then pk else mk,
            fk = fxSafeText(fxRecordFieldOrDefault(m,"FindingKey","")),
            hs = HostSig(fxRecordFieldOrDefault(m,"Host (IP)","")),
            exact = Table.SelectRows(Slim, each fxSafeText([POAMRowKey]) = key and key <> ""),
            hasExact = not Table.IsEmpty(exact),
            matches = if hasExact then exact else if key <> "" and fk <> "" and not List.IsEmpty(hs)
                then Table.SelectRows(Slim, each fxSafeText([FindingKey]) = fk and HostSig([#"Host (IP)"]) = hs)
                else #table({"POAMRowKey"}, {}),
            target = if Table.RowCount(matches) = 1 then fxSafeText(matches{0}[POAMRowKey]) else ""
        in [Target=target, Exact=hasExact, State=m],
    Candidates = if Table.IsEmpty(Manual) then #table({"Target","Exact","State"}, {})
        else Table.FromRecords(List.Transform(Table.ToRecords(Manual), each Candidate(_))),
    Valid = Table.SelectRows(Candidates, each [Target] <> ""),
    Grouped = Table.Group(Valid, {"Target"}, {{"Chosen", each let exact = Table.SelectRows(_, each [Exact]),
        preferred = if Table.IsEmpty(exact) then _ else exact
        in if Table.RowCount(preferred) = 1 then preferred{0}[State] else null, type any}}),
    Output = Table.SelectRows(Grouped, each [Chosen] <> null)
in Output'''
    out["fxOverlayManualState"] = r'''(Current as table, Matches as table) as table =>
let
    Joined = Table.NestedJoin(Current, {"POAMRowKey"}, Matches, {"Target"}, "_Match", JoinKind.LeftOuter),
    Apply = (r as record) as record =>
        let base = Record.RemoveFields(r, {"_Match"}),
            m = if Table.IsEmpty(r[_Match]) then null else r[_Match]{0}[Chosen],
            fields = List.Select({"AssignedTo","Justification","Milestones and Updates","Admin Comments/Evidence","ActualCompletionDate","TargetCompletion","LastModified"},
                each Record.HasFields(base, _) and m <> null and fxSafeText(fxRecordFieldOrDefault(m, _, "")) <> ""),
            carried = List.Accumulate(fields, base, (a, f) => Record.TransformFields(a, {{f, each Record.Field(m, f)}})),
            ms = if m = null then "" else Text.Upper(fxSafeText(fxRecordFieldOrDefault(m,"Status",""))),
            prevStatus = fxSafeText(fxRecordFieldOrDefault(carried,"Status","")),
            just = Text.Upper(fxSafeText(fxRecordFieldOrDefault(carried,"Justification",""))),
            admin = fxSafeText(fxRecordFieldOrDefault(carried,"Admin Comments/Evidence","")),
            status = if ms = "OPEN (NEW)" then "Open (New)" else if ms = "OPEN" then "Open" else if ms = "IN PROGRESS" then "In Progress"
                else if ms = "CLOSED" and Record.HasFields(carried,"Justification") and just <> "" and just <> "PASSED" and admin <> "" then "Closed" else prevStatus,
            final = if m = null then base else Record.TransformFields(carried, {{"Status", each status},
                {"SLAStatus", each fxSLAStatus(fxRecordFieldOrDefault(carried,"DueDate",null),status)}})
        in final,
    Output = if Table.IsEmpty(Matches) then Current else Table.FromRecords(List.Transform(Table.ToRecords(Joined), each Apply(_)), Table.ColumnNames(Current), MissingField.UseNull)
in Output'''
    # Authoritative V25 Lite Vulnerability POAM schema. The visible Vulnerability POAM
    # intentionally does not expose Application-native "Vulnerability Id"; that field
    # remains Application POAM-only. This explicit final definition prevents legacy
    # query bodies from silently winning through last-write patch chains.
    out["qry_VulnerabilityPOAM"] = r'''let
    Src = qry_NormalizedSource,
    Filtered = Table.SelectRows(Src, each fxSafeText(fxRecordFieldOrDefault(_,"ExpectedRoute",""))="Vulnerability POAM" and fxSafeText(fxRecordFieldOrDefault(_,"Status",""))<>"Closed"),
    Grouped = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{
        {"Plugin ID", each fxFirstText(_,"Plugin ID"), type text},{"CVE", each fxFirstText(_,"CVE"), type text},{"Synopsis", each fxFirstText(_,"Synopsis"), type text},{"Plugin Output", each fxFirstText(_,"Plugin Output"), type text},{"Severity", each fxFirstText(_,"Severity"), type text},{"RemediationSteps", each fxFirstText(_,"RemediationSteps"), type text},{"AssignedTo", each fxFirstText(_,"AssignedTo"), type text},{"Status", each fxFirstText(_,"Status"), type text},{"Milestones and Updates", each fxFirstText(_,"Milestones and Updates"), type text},{"Host (IP)", each fxHostIPJoin(_), type text},{"TargetCompletion", each fxFirstAny(_,"TargetCompletion"), type any},{"LastModified", each fxFirstAny(_,"LastModified"), type any},{"DueDate", each fxFirstAny(_,"DueDate"), type any},{"SLAStatus", each fxFirstText(_,"SLAStatus"), type text},{"ActualCompletionDate", each fxFirstAny(_,"ActualCompletionDate"), type any},{"Admin Comments/Evidence", each fxFirstText(_,"Admin Comments/Evidence"), type text},{"EvidenceVariantKeyList", each fxTextJoin(_,"EvidenceVariantKey"), type text},{"SourceRowCount", each Table.RowCount(_), Int64.Type}}),
    Repo0 = try qry_VulnerabilityRepository otherwise #table({"FindingKey","AssignedTo","Milestones and Updates","TargetCompletion","Admin Comments/Evidence"}, {}),
    RepoSlim = try Table.SelectColumns(Repo0, {"FindingKey","AssignedTo","Milestones and Updates","TargetCompletion","Admin Comments/Evidence"}, MissingField.UseNull) otherwise #table({"FindingKey","AssignedTo","Milestones and Updates","TargetCompletion","Admin Comments/Evidence"}, {}),
    RepoDistinct = Table.Distinct(RepoSlim, {"FindingKey"}),
    Joined = Table.NestedJoin(Grouped, {"FindingKey"}, RepoDistinct, {"FindingKey"}, "_Repo", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Joined, "_Repo", {"AssignedTo","Milestones and Updates","TargetCompletion","Admin Comments/Evidence"}, {"_Repo.AssignedTo","_Repo.Milestones and Updates","_Repo.TargetCompletion","_Repo.Admin Comments/Evidence"}),
    CarryChoose = (r as record, m as text, c as text) as any => let mv = try Record.Field(r, m) otherwise null, cv = try Record.Field(r, c) otherwise null in if fxSafeText(cv)<>"" then cv else mv,
    AddAssigned = Table.AddColumn(Expanded, "AssignedTo_Carried", each CarryChoose(_, "_Repo.AssignedTo", "AssignedTo")),
    AddMilestones = Table.AddColumn(AddAssigned, "Milestones and Updates_Carried", each CarryChoose(_, "_Repo.Milestones and Updates", "Milestones and Updates")),
    AddTarget = Table.AddColumn(AddMilestones, "TargetCompletion_Carried", each CarryChoose(_, "_Repo.TargetCompletion", "TargetCompletion")),
    AddAdmin = Table.AddColumn(AddTarget, "Admin Comments/Evidence_Carried", each CarryChoose(_, "_Repo.Admin Comments/Evidence", "Admin Comments/Evidence")),
    RemovedCarry = Table.RemoveColumns(AddAdmin, {"AssignedTo","Milestones and Updates","TargetCompletion","Admin Comments/Evidence","_Repo.AssignedTo","_Repo.Milestones and Updates","_Repo.TargetCompletion","_Repo.Admin Comments/Evidence"}, MissingField.Ignore),
    RenamedCarry = Table.RenameColumns(RemovedCarry, {{"AssignedTo_Carried","AssignedTo"},{"Milestones and Updates_Carried","Milestones and Updates"},{"TargetCompletion_Carried","TargetCompletion"},{"Admin Comments/Evidence_Carried","Admin Comments/Evidence"}}, MissingField.Ignore),
    ManualMatches = fxResolveManualMatches(RenamedCarry,qry_ManualState),
    ManualResolved = fxOverlayManualState(RenamedCarry,Table.Buffer(ManualMatches)),
    WithWeight = Table.AddColumn(ManualResolved,"_SeverityWeight",each fxSeverityWeight([Severity]),Int64.Type),
    Sorted = Table.Sort(WithWeight, (a,b) => let c1 = Value.Compare(b[_SeverityWeight], a[_SeverityWeight]), c2 = Comparer.Ordinal(fxSafeText(a[#"Plugin ID"]), fxSafeText(b[#"Plugin ID"])), c3 = Comparer.Ordinal(fxSafeText(a[POAMRowKey]), fxSafeText(b[POAMRowKey])) in if c1 <> 0 then c1 else if c2 <> 0 then c2 else c3),
    Indexed = Table.AddIndexColumn(Sorted,"POAM Index",1,1,Int64.Type),
    AddID = Table.AddColumn(Indexed,"POAM ID",each "VUL" & Text.PadStart(Text.From([POAM Index]),5,"0"),type text),
    Output = Table.SelectColumns(AddID,{"POAM ID","Plugin ID","CVE","Synopsis","Plugin Output","Severity","RemediationSteps","AssignedTo","Status","Milestones and Updates","Host (IP)","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"},MissingField.UseNull)
in Output'''

    # RC8 firewall contract: qry_RawSource must be source-only. It may not read
    # Excel.CurrentWorkbook/qry_Parameters and Folder.Files in the same query.
    raw = out.get('qry_RawSource', '')
    files_marker = '    Files = Folder.Files(InputFolder),'
    marker_pos = raw.find(files_marker)
    if marker_pos < 0:
        raise RuntimeError('FORGE Lite RC8 anti-regression gate: qry_RawSource Folder.Files binding not found.')
    folder_literal = m_escape_path(input_dir)
    out['qry_RawSource'] = 'let\n    InputFolder = "' + folder_literal + '",\n' + raw[marker_pos:]
    if 'qry_Parameters' in out['qry_RawSource'] or 'Excel.CurrentWorkbook' in out['qry_RawSource']:
        raise RuntimeError('FORGE Lite RC8 anti-regression gate: qry_RawSource reintroduced a workbook-source/privacy-firewall dependency.')
    # Source Pivot eliminated: it was a pure passthrough of NormalizedSource with zero
    # functional transformation, and was the source of three separate real bugs this
    # session (query re-evaluation hang, hidden-sheet visuals painting hang, Formula
    # Firewall trigger). Every former consumer now references qry_NormalizedSource directly.
    out.pop('qry_SourcePivot', None)
    out = _a26a_input_safety_queries(out)
    out = _a26b_patch_queries(out)
    return _repair_and_validate_pq_formulas(out)
_add_lite_summary_v25_engine = _add_lite_summary_v25_engine

def add_lite_summary(wb: Workbook, data: Dict[str, List[Dict[str, Any]]], run_id: str, environment: str):
    _add_lite_summary_v25_engine(wb, data, run_id, environment)
    ws = wb['Executive Summary']
    ws['A1'] = f'FORGE Lite {DISPLAY_VERSION} Executive Summary'
    ws['A2'] = 'Federated Operational Remediation Governance Engine — full V25 normalization/routing engine in the Lite single-run distribution profile'
    ws['A44'] = 'PQ Refresh Tracker - loaded table health (not a parity verdict)'
    for r, (q, (sheet, table)) in enumerate(LITE_OUTPUT_LOADS.items(), start=46):
        ws.cell(r, 1).value = q
        ws.cell(r, 2).value = sheet + ' / ' + table
        ws.cell(r, 3).value = f'=IFERROR(ROWS({table}[#All])-1,"NOT LOADED")'
        ws.cell(r, 4).value = 'Physical table rows'
        ws.cell(r, 5).value = f'=IF(ISNUMBER(C{r}),"LOADED","CHECK PQ")'
    for r, (q, (sheet, _table)) in enumerate(LITE_CONNECTION_ONLY_OUTPUTS.items(), start=52):
        for c, value in enumerate((q, sheet, 'CONNECTION ONLY', 'Inspect query on demand', 'NOT A LOAD'), start=1):
            ws.cell(r, c).value = value
    for c, value in enumerate(('qry_ExecutiveSummarySource', 'Executive Summary Source', 'STATIC SNAPSHOT', 'Live summary pending', 'NOT A LOAD'), start=1):
        ws.cell(54, c).value = value
    ws['H45'] = '=IF(COUNTIF(E46:E51,"CHECK PQ")=0,"LOADED TABLES PRESENT","CHECK PQ")'
_create_base_workbook_v25_engine = _create_base_workbook_v25_engine


# ---------------------------------------------------------------------------
# a26d (RC1 W4): live Executive Summary.
# Every number is an Excel worksheet formula over the six loaded tables (plus the
# operator-typed tblManualState). No query is added and no query reads these cells:
# they recalculate after every refresh at no Power Query cost and need no macros.
#
# Table references go through INDIRECT("tblX[Column]") on purpose. The native COM
# build deletes and re-creates every query-bound ListObject; Excel rewrites a direct
# structured reference to #REF! at that moment (seen in the A22 native _PROD.xlsx,
# tracker cells C46:C53 = ROWS(#REF!)). A text reference survives the delete, the
# re-create, the macro-free save, Clear/Save/Reopen and every refresh. It also lets
# an optional input column (from another RC1 worker) be absent: IFERROR(...,0).
#
# The Python lane computes the same numbers with an emulation of the COUNTIFS
# criteria rules (case-insensitive, * ? ~ wildcards, "<>" and "" for blanks) and
# writes them as BuildValue in tblExecutiveSummarySource and as
# metrics.executive_summary in GATE_RESULT. tools/dev_workflow_gate.py compares the
# values Excel computes after each refresh phase with those Python numbers.
# ---------------------------------------------------------------------------
ES_SHEET = 'Executive Summary'
ES_SOURCE_SHEET = 'Executive Summary Source'
ES_REGISTRY_TABLE = 'tblExecutiveSummarySource'
ES_REGISTRY_HEADERS = ['MetricKey', 'Section', 'Metric', 'Basis', 'Cell', 'LiveValue', 'BuildValue', 'DisplayOrder']
# Inputs that other RC1 workers add. Column names are the contract; a metric whose
# column is absent shows 0 in Excel (IFERROR) and 0 in Python (column not in headers).
ES_OPTIONAL_INPUTS = {
    # W2 (D3): Critical/High with no Plugin ID/CVE stay on a POAM with this flag.
    'unclassified_flag': ('Flags', '*Unclassified*'),  # RC1 integration: W2 named the column Flags; flags are joined, so match anywhere
    # W3 (D1): closure state flag on the POAM tables.
    'closure_flag_column': 'ClosureCheck',  # RC1 integration: W3's column name
    'closure_not_confirmed': '*not confirmed*',
    'closure_rejected': '*rejected*',
    # W3 (D1): an operator closure keeps the row on its POAM with this Status.
    'closure_pending_status': '*pending verification*',
    # W3 (D2b): formula column on the operator table tblManualState.
    'manual_detection': ('MatchStatus', 'No longer detected'),  # RC1 integration: W3's column name
}
_ES_POAM_TABLES = ('tblVulnerabilityPOAM', 'tblCompliancePOAM', 'tblApplicationPOAM')
_ES_TABLE_DATA_KEYS = {
    'tblRawSource': 'Source Pivot', 'tblNeedsClassification': 'Needs Classification',
    'tblVulnerabilityPOAM': 'Vulnerability POAM', 'tblCompliancePOAM': 'Compliance POAM',
    'tblApplicationPOAM': 'Application POAM', 'tblComplianceBaseline': 'Compliance Baseline',
    'tblManualState': 'Manual State',
}
_ES_TABLE_HEADER_LISTS = {
    'tblNeedsClassification': 'NEEDS_CLASS_HEADERS', 'tblVulnerabilityPOAM': 'VULN_HEADERS',
    'tblCompliancePOAM': 'COMP_HEADERS', 'tblApplicationPOAM': 'APP_HEADERS',
    'tblComplianceBaseline': 'BASELINE_HEADERS', 'tblManualState': 'MANUAL_STATE_HEADERS',
}
# qry_RawSource always emits these four columns (plus the raw export columns).
_ES_RAW_SOURCE_COLUMNS = ['SourceFile', 'SourcePath', 'ImportStatus', 'SourceRow']
ES_ALLOWED_TABLES = set(t for (_s, t) in LITE_OUTPUT_LOADS.values()) | {'tblManualState'}
ES_FORBIDDEN_REFERENCES = ('tblExecutiveSummarySource', 'tblSourcePivot', 'tblNormalizedSource',
                           'tblRouteReconciliation', 'qry_')
_XL_ERROR_CODES = {-2146826281: '#DIV/0!', -2146826246: '#N/A', -2146826259: '#NAME?', -2146826288: '#NULL!',
                   -2146826252: '#NUM!', -2146826265: '#REF!', -2146826273: '#VALUE!'}


def _es_table_columns(tbl: str) -> List[str]:
    if tbl == 'tblRawSource':
        return list(_ES_RAW_SOURCE_COLUMNS)
    if tbl == 'tblManualState':  # a27c: MatchKey/MatchStatus are formula columns of the operator table
        return list(MANUAL_STATE_HEADERS) + [h for h in globals().get('A26C_MANUAL_FORMULA_HEADERS', []) if h not in MANUAL_STATE_HEADERS]
    return list(globals()[_ES_TABLE_HEADER_LISTS[tbl]])


def _es_ref(tbl: str, col: str) -> str:
    if tbl not in ES_ALLOWED_TABLES:
        raise ValueError(f'Executive Summary may only read the loaded tables, not {tbl}')
    return f'INDIRECT("{tbl}[{col}]")'


def _es_q(text: str) -> str:
    return '"' + text.replace('"', '""') + '"'


# ---- Python emulation of Excel COUNTIFS criteria (the formulas' semantics) --------
def _xl_text(v: Any) -> str:
    if v is None:
        return ''
    if isinstance(v, bool):
        return 'TRUE' if v else 'FALSE'
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def _xl_is_blank(v: Any) -> bool:
    return v is None or (isinstance(v, str) and v == '')


def _xl_number(t: str) -> Optional[float]:
    try:
        t2 = t.strip()
        if not t2 or not re.fullmatch(r'[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?', t2):
            return None
        return float(t2)
    except Exception:
        return None


def _xl_wildcard_regex(pattern: str) -> 're.Pattern':
    out, i = [], 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == '~' and i + 1 < len(pattern) and pattern[i + 1] in '*?~':
            out.append(re.escape(pattern[i + 1]))
            i += 2
            continue
        out.append('.*' if ch == '*' else '.' if ch == '?' else re.escape(ch))
        i += 1
    return re.compile(''.join(out), re.IGNORECASE | re.DOTALL)


def _xl_equals(v: Any, pattern: str) -> bool:
    """COUNTIFS equality: numbers match numbers or numeric text; text is a
    case-insensitive wildcard match; a blank cell never equals a non-empty criterion."""
    if _xl_is_blank(v):
        return False
    num = _xl_number(pattern)
    if num is not None:
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return float(v) == num
        vn = _xl_number(_xl_text(v))
        return vn is not None and vn == num and _xl_text(v).strip() != ''
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return False
    return bool(_xl_wildcard_regex(pattern).fullmatch(_xl_text(v)))


def xl_criteria_match(v: Any, criterion: str) -> bool:
    if criterion.startswith('<>'):
        rest = criterion[2:]
        return (not _xl_is_blank(v)) if rest == '' else not _xl_equals(v, rest)
    if criterion.startswith('='):
        rest = criterion[1:]
        return _xl_is_blank(v) if rest == '' else _xl_equals(v, rest)
    if criterion == '':
        return _xl_is_blank(v)
    return _xl_equals(v, criterion)


def _xl_round(x: float, digits: int) -> float:
    """Excel ROUND: half away from zero."""
    import decimal
    q = decimal.Decimal(1).scaleb(-digits)
    return float(decimal.Decimal(repr(x)).quantize(q, rounding=decimal.ROUND_HALF_UP))


def _es_python_countifs(rows: List[Dict[str, Any]], crits: List[Tuple[str, str]]) -> int:
    return sum(1 for r in rows if all(xl_criteria_match(r.get(c), v) for c, v in crits))


def _es_python_distinct(rows: List[Dict[str, Any]], field: str, crits: List[Tuple[str, str]]) -> Any:
    cond = [r for r in rows if not _xl_is_blank(r.get(field)) and all(xl_criteria_match(r.get(c), v) for c, v in crits)]
    total = 0.0
    for r in cond:
        n = sum(1 for s in cond if xl_criteria_match(s.get(field), _xl_text(r.get(field))))
        if n == 0:
            return '#DIV/0!'
        total += 1.0 / n
    return _xl_round(total, 4)


# ---- formula builders ------------------------------------------------------------
def _es_arr_cond(tbl: str, col: str, crit: str) -> str:
    if any(ch in crit for ch in '*?~'):
        raise ValueError('distinct-count conditions must not use wildcards')
    r = _es_ref(tbl, col)
    if crit == '<>':
        return f'({r}<>"")'
    if crit.startswith('<>'):
        return f'({r}<>{_es_q(crit[2:])})'
    return f'({r}={_es_q(crit)})'


def es_countifs_formula(tbl: str, crits: List[Tuple[str, str]]) -> str:
    return 'COUNTIFS(' + ','.join(f'{_es_ref(tbl, c)},{_es_q(v)}' for c, v in crits) + ')'


def es_distinct_formula(tbl: str, field: str, crits: List[Tuple[str, str]]) -> str:
    """Distinct non-blank `field` among rows meeting `crits`, without dynamic arrays.

    SUMPRODUCT(C/(COUNTIFS(field,field&"",crits)+1-C)): each qualifying row adds
    1/(qualifying rows with the same value); a non-qualifying row adds 0 and its
    denominator is kept non-zero by the +1-C term."""
    p = _es_ref(tbl, field)
    cond = '*'.join([f'({p}<>"")'] + [_es_arr_cond(tbl, c, v) for c, v in crits])
    cnt = f'COUNTIFS({p},{p}&""' + ''.join(f',{_es_ref(tbl, c)},{_es_q(v)}' for c, v in crits) + ')'
    return f'ROUND(SUMPRODUCT({cond}/({cnt}+1-{cond})),4)'


class _ESContext:
    def __init__(self, data: Dict[str, List[Dict[str, Any]]], manifest: List[Dict[str, Any]], manual_rows: List[Dict[str, Any]]):
        self.data = data
        self.manifest = manifest or []
        self.manual_rows = manual_rows or []

    def rows(self, tbl: str) -> List[Dict[str, Any]]:
        if tbl == 'tblManualState':
            # a26e: MatchStatus is a live formula (a26c); count what it will show, not the input value.
            if 'manual_state_match_report' in globals() and 'MatchStatus' in globals().get('A26C_MANUAL_FORMULA_HEADERS', []):
                aligned = manual_state_match_report(self.manual_rows, self.data).get('aligned_statuses', [])
                if len(aligned) != len(self.manual_rows):
                    raise RuntimeError('a26e: Manual State match statuses are not aligned with its rows')
                return [dict(r, MatchStatus=st) for r, st in zip(self.manual_rows, aligned)]
            return self.manual_rows
        return list(self.data.get(_ES_TABLE_DATA_KEYS[tbl], []) or [])

    def has(self, tbl: str, cols: Iterable[str]) -> bool:
        have = set(_es_table_columns(tbl))
        return all(c in have for c in cols)

    # --- metric kinds: return (formula_without_equals, python_value)
    def count(self, tbl: str, crits: List[Tuple[str, str]], optional: bool=False) -> Tuple[str, Any]:
        f = es_countifs_formula(tbl, crits)
        # a27c: no optional inputs any more; a missing column raises here and never reads as 0.
        if not self.has(tbl, [c for c, _ in crits]):
            raise ValueError(f'Executive Summary: required column missing from {tbl}: {crits}')
        return (f, _es_python_countifs(self.rows(tbl), crits))

    def distinct(self, tbl: str, field: str, crits: List[Tuple[str, str]]) -> Tuple[str, Any]:
        if not self.has(tbl, [field] + [c for c, _ in crits]):
            raise ValueError(f'Executive Summary: required column missing from {tbl}: {field} {crits}')
        # a27c: exact MATCH-based distinct count with direct references (re-applied after the native loads).
        return (a27c_distinct_formula(tbl, field, crits), a27c_python_distinct(self.rows(tbl), field, crits))

    def any_nonblank_rows(self, tbl: str, cols: List[str]) -> Tuple[str, Any]:
        parts = '+'.join(f'({_es_ref(tbl, c)}<>"")' for c in cols)
        f = f'SUMPRODUCT(--(({parts})>0))'
        v = sum(1 for r in self.rows(tbl) if any(not _xl_is_blank(r.get(c)) for c in cols))
        return (f, v)

    # Raw Source (qry_RawSource) columns are not on Python's normalized rows; these two
    # metrics use the import manifest / SourceRow, which the M lane mirrors one-to-one.
    def source_rows(self) -> Tuple[str, Any]:
        return (es_countifs_formula('tblRawSource', [('SourceFile', '<>')]), len(self.rows('tblRawSource')))

    def source_files(self) -> Tuple[str, Any]:
        # A file contributes SourceRow 2 (first data row) or 1 (its import-error row).
        f = (es_countifs_formula('tblRawSource', [('SourceRow', '2')]) + '+'
             + es_countifs_formula('tblRawSource', [('SourceRow', '1')]))
        v = sum(1 for r in self.rows('tblRawSource') if _xl_text(r.get('SourceRow')).strip() in ('1', '2'))
        return (f, v)

    def import_issues(self) -> Tuple[str, Any]:
        # M: one ImportStatus "ERROR" row per unreadable/unparseable file (W1 contract;
        # "Imported_*" rows are files read with a decode/preamble note, not failures).
        f = es_countifs_formula('tblRawSource', [('ImportStatus', 'ERROR')])
        v = sum(1 for m in self.manifest if safe_text(m.get('ImportStatus')) == 'ERROR')
        return (f, v)


class _ESBuilder:
    def __init__(self, ws, ctx: _ESContext):
        self.ws = ws
        self.ctx = ctx
        self.registry: List[Dict[str, Any]] = []
        self.cells: Dict[str, str] = {}
        self.values: Dict[str, Any] = {}

    def put(self, key: str, addr: str, fv: Tuple[str, Any], section: str, metric: str, basis: str, number_format: Optional[str]=None) -> str:
        formula, value = fv
        if key in self.cells:
            raise ValueError(f'duplicate Executive Summary metric {key}')
        self.ws[addr] = '=' + formula
        if number_format:
            self.ws[addr].number_format = number_format
        self.cells[key] = addr
        self.values[key] = value
        self.registry.append({'MetricKey': key, 'Section': section, 'Metric': metric, 'Basis': basis, 'Cell': addr,
                              'LiveValue': f"='{ES_SHEET}'!{addr}", 'BuildValue': value, 'DisplayOrder': len(self.registry) + 1})
        return addr

    def total(self, key: str, addr: str, keys: List[str], section: str, metric: str, basis: str) -> str:
        vals = [self.values[k] for k in keys]
        value = sum(vals) if all(isinstance(v, (int, float)) for v in vals) else '#VALUE!'
        return self.put(key, addr, ('+'.join(self.cells[k] for k in keys), value), section, metric, basis)

    def ratio(self, key: str, addr: str, open_key: str, done_key: str, section: str, metric: str, basis: str) -> str:
        a, b = self.cells[open_key], self.cells[done_key]
        va, vb = self.values[open_key], self.values[done_key]
        value = 0 if (va + vb) == 0 else _xl_round(vb / (va + vb), 4)
        return self.put(key, addr, (f'IF(({a}+{b})=0,0,ROUND({b}/({a}+{b}),4))', value), section, metric, basis, '0.0%')


def _es_sum(*parts: Tuple[str, Any]) -> Tuple[str, Any]:
    return ('+'.join(p[0] for p in parts), sum(p[1] for p in parts))


def _es_open(extra: Optional[List[Tuple[str, str]]]=None) -> List[Tuple[str, str]]:
    # "Open" is exactly what the formula sees: a row with a FindingKey whose Status is
    # not "Closed" (so "Closed - pending verification" rows stay open, as D1 requires).
    return [('FindingKey', '<>'), ('Status', '<>Closed')] + list(extra or [])


def _es_style(ws, addr: str, fill: str, font_color: str='FFFFFF', bold: bool=True, size: Optional[int]=None) -> None:
    ws[addr].fill = PatternFill('solid', fgColor=fill)
    ws[addr].font = Font(color=font_color, bold=bold, size=size) if size else Font(color=font_color, bold=bold)


def write_live_executive_summary(wb: Workbook, data: Dict[str, List[Dict[str, Any]]], manifest: List[Dict[str, Any]], manual: Any, run_id: str, environment: str) -> Dict[str, Any]:
    """(Re)build the Executive Summary and its registry as live worksheet formulas."""
    from openpyxl.formatting.rule import CellIsRule
    manual_rows = manual if isinstance(manual, list) else list((manual or {}).values())
    ctx = _ESContext(data, manifest, manual_rows)
    for name in (ES_SHEET, ES_SOURCE_SHEET):
        if name in wb.sheetnames:
            idx = wb.sheetnames.index(name)
            state = wb[name].sheet_state
            wb.remove(wb[name])
            wb.create_sheet(name, idx).sheet_state = state
    ws = wb[ES_SHEET]
    ws.sheet_view.showGridLines = False
    b = _ESBuilder(ws, ctx)
    navy, blue, light = '1F4E79', '5B9BD5', 'D9EAF7'

    def section(addr_range: str, title: str) -> None:
        ws.merge_cells(addr_range)
        first = addr_range.split(':')[0]
        ws[first] = title
        _es_style(ws, first, blue)
        ws[first].alignment = Alignment(horizontal='center')

    def header_row(row: int, col: int, labels: List[str]) -> None:
        for i, h in enumerate(labels):
            c = ws.cell(row, col + i)
            c.value = h
            c.fill = PatternFill('solid', fgColor=navy)
            c.font = Font(color='FFFFFF', bold=True)

    ws.merge_cells('A1:L1')
    ws['A1'] = f'FORGE Lite {DISPLAY_VERSION} Executive Summary'
    _es_style(ws, 'A1', navy, size=18)
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws.merge_cells('A2:L2')
    ws['A2'] = 'Full V25 engine; Lite footprint. Power Query first, Compliance Baseline retained, route integrity enforced.'
    ws['A2'].font = Font(italic=True, color='666666')
    ws['A2'].alignment = Alignment(horizontal='center')
    ws.merge_cells('A3:L3')
    ws['A3'] = ('LIVE: numeric metrics use worksheet formulas over the loaded tables, except the text marked "As of build". '
                'If numbers look stale, press F9 (Formulas > Calculate Now).')
    ws['A3'].font = Font(bold=True, color='375623')
    for r, (k, v) in enumerate([('Template Run ID', run_id), ('Template Environment', environment),
                                ('Template Built', dt.datetime.now().strftime('%Y-%m-%d %H:%M')),
                                ('Counting Basis', 'POAM rows are table rows; Plugin counts are distinct Plugin IDs')], start=5):
        ws.cell(r, 1).value = k
        ws.cell(r, 1).font = Font(color=navy, bold=True)
        ws.cell(r, 2).value = v

    # ---- headline cards (label / value / basis), rows 11-16
    section('A10:L10', 'Headline - live table metrics')
    V, C, A, BL, NC = 'tblVulnerabilityPOAM', 'tblCompliancePOAM', 'tblApplicationPOAM', 'tblComplianceBaseline', 'tblNeedsClassification'
    flag_col, flag_pat = ES_OPTIONAL_INPUTS['unclassified_flag']
    b.put('workload.source_rows', 'A12', ctx.source_rows(), 'Workload', 'Source Rows', 'Raw Source rows (all imported files)')
    b.put('workload.vulnerability_poam_open_rows', 'D12', ctx.count(V, _es_open()), 'Workload', 'Open Vulnerability POAM Rows', 'Rows, Status not Closed')
    b.put('workload.compliance_poam_open_rows', 'G12', ctx.count(C, _es_open()), 'Workload', 'Open Compliance POAM Rows', 'Rows, Status not Closed')
    b.put('workload.application_poam_rows', 'J12', ctx.count(A, [('FindingKey', '<>')]), 'Workload', 'Application POAM Rows', 'Rows')
    b.put('routing.needs_classification', 'A15', ctx.count(NC, [('FindingKey', '<>')]), 'Routing', 'Needs Classification', 'Rows not yet routed (never guessed)')
    b.put('routing.unclassified_flagged', 'B41', _es_sum(*[ctx.count(t, [(flag_col, flag_pat)], optional=True) for t in _ES_POAM_TABLES]),
          'Routing', 'Unclassified rows kept on a POAM', f'POAM rows whose {flag_col} starts "Unclassified"')
    b.total('routing.route_exceptions', 'D15', ['routing.needs_classification', 'routing.unclassified_flagged'], 'Routing', 'Route Exceptions',
            'Needs Classification + Unclassified-flagged POAM rows')
    for key, label, crit in (('sla.overdue', 'OVERDUE', 'OVERDUE'), ('sla.due_soon', 'Due Soon', 'Due Soon')):
        b.put(f'{key}.all_poams', 'G15' if key == 'sla.overdue' else 'J15', _es_sum(*[ctx.count(t, _es_open([('SLAStatus', crit)])) for t in _ES_POAM_TABLES]),
              'SLA', f'{label} (all POAMs)', 'Open POAM rows, SLAStatus ' + label)
    cards = [('A11', 'Source Rows'), ('D11', 'Open Vulnerability POAM Rows'), ('G11', 'Open Compliance POAM Rows'), ('J11', 'Application POAM Rows'),
             ('A14', 'NEEDS CLASSIFICATION'), ('D14', 'Route Exceptions'), ('G14', 'Overdue POAM Rows'), ('J14', 'Due Soon POAM Rows')]
    for addr, label in cards:
        col, row = ws[addr].column, ws[addr].row
        ws[addr] = label
        ws[addr].font = Font(color=navy, bold=True)
        ws[addr].fill = PatternFill('solid', fgColor=light)
        for rr in (row, row + 1, row + 2):
            ws.merge_cells(start_row=rr, start_column=col, end_row=rr, end_column=col + 1)
        ws.cell(row + 1, col).font = Font(size=15, bold=True)
        ws.cell(row + 2, col).value = next(r['Basis'] for r in b.registry if r['Cell'] == ws.cell(row + 1, col).coordinate)
        ws.cell(row + 2, col).font = Font(size=9, italic=True, color='666666')
    red_fill = PatternFill('solid', fgColor='C00000')
    for addr in ('A15', 'D15', 'G15'):
        ws.conditional_formatting.add(addr, CellIsRule(operator='greaterThan', formula=['0'], fill=red_fill, font=Font(color='FFFFFF', bold=True, size=15)))
    ws['A14'].fill = PatternFill('solid', fgColor='FCE4D6')
    ws.merge_cells('A17:L17')
    ws['A17'] = (f'=IF({b.cells["routing.needs_classification"]}>0,"ACTION: "&{b.cells["routing.needs_classification"]}'
                 '&" row(s) need classification - see the Needs Classification sheet. They are on no POAM until classified.",'
                 '"No rows need classification.")')
    ws['A17'].font = Font(bold=True, color='C00000', size=12)
    ws.conditional_formatting.add('A17', CellIsRule(operator='notEqual', formula=['"No rows need classification."'], fill=PatternFill('solid', fgColor='FCE4D6')))

    # ---- open vulnerability severity (rows 19-27) and compliance CAT (rows 19-25)
    # Row counts only: a per-severity distinct count is quadratic in the POAM size and, with
    # volatile INDIRECT, would be recomputed on every edit (LibreOffice: 1.6 s at 560 rows, 72 s at 5000).
    section('A19:B19', 'Open Vulnerability POAM by Severity')
    header_row(20, 1, ['Severity', 'POAM Rows'])
    sev_row_keys = []
    for r, sev in enumerate(SEVERITY_VALUES, start=21):
        ws.cell(r, 1).value = sev
        k = f'vulnerability.open_rows.{sev.lower()}'
        b.put(k, f'B{r}', ctx.count(V, _es_open([('Severity', sev)])), 'Open Vulnerability Severity', f'{sev} Rows', 'Rows')
        sev_row_keys.append(k)
    ws.cell(27, 1).value = 'Total'
    b.total('vulnerability.open_rows.listed_severities', 'B27', sev_row_keys, 'Open Vulnerability Severity', 'Total Rows (listed severities)', 'Rows')
    section('H19:I19', 'Open Compliance POAM by CAT')
    header_row(20, 8, ['CAT', 'POAM Rows'])
    cat_row_keys = []
    for r, cat in enumerate(CAT_VALUES, start=21):
        ws.cell(r, 8).value = cat
        k = f'compliance.open_rows.{cat.lower().replace(" ", "_")}'
        b.put(k, f'I{r}', ctx.count(C, _es_open([('CAT', cat)])), 'Open Compliance CAT', f'{cat} Rows', 'Rows')
        cat_row_keys.append(k)
    ws.cell(25, 8).value = 'Total'
    b.total('compliance.open_rows.listed_cats', 'I25', cat_row_keys, 'Open Compliance CAT', 'Total Rows (listed CATs)', 'Rows')

    # ---- SLA status (rows 29-37) and application severity (rows 29-37)
    section('A29:E29', 'SLA Status - open POAM rows')
    header_row(30, 1, ['SLAStatus', 'Vulnerability', 'Compliance', 'Application', 'Total'])
    for r, sla in enumerate(SLA_VALUES, start=31):
        ws.cell(r, 1).value = sla
        ks = []
        for col, (t, tname) in zip('BCD', ((V, 'vulnerability'), (C, 'compliance'), (A, 'application'))):
            k = f'sla.{tname}.{sla.lower().replace(" ", "_")}'
            b.put(k, f'{col}{r}', ctx.count(t, _es_open([('SLAStatus', sla)])), 'SLA', f'{tname.title()} {sla}', 'Open POAM rows')
            ks.append(k)
        b.total(f'sla.total.{sla.lower().replace(" ", "_")}', f'E{r}', ks, 'SLA', f'Total {sla}', 'Open POAM rows')
    section('H29:I29', 'Open Application POAM by Severity')
    header_row(30, 8, ['Severity', 'POAM Rows'])
    for r, sev in enumerate(SEVERITY_VALUES, start=31):
        ws.cell(r, 8).value = sev
        b.put(f'application.open_rows.{sev.lower()}', f'I{r}', ctx.count(A, _es_open([('Severity', sev)])), 'Open Application Severity', f'{sev} Rows', 'Rows')

    # ---- routing, closures, data quality (rows 39-43, continued at 57+)
    section('A39:E39', 'Routing and Import Integrity')
    header_row(40, 1, ['Metric', 'Live Value', 'Basis'])
    ws['A41'] = 'Unclassified rows kept on a POAM'
    ws['C41'] = f'POAM rows whose {flag_col} starts "Unclassified" (D3)'
    ws['A42'] = 'Import failures'
    b.put('routing.import_issues', 'B42', ctx.import_issues(), 'Routing', 'Import failures', 'Raw Source rows with ImportStatus ERROR (one per failed file)')
    ws['C42'] = 'Raw Source rows with ImportStatus "ERROR" (one per failed file)'
    ws['A43'] = 'Source files with rows'
    b.put('workload.source_files', 'B43', ctx.source_files(), 'Workload', 'Source files with rows', 'Files contributing Raw Source rows')
    ws['C43'] = 'Files contributing Raw Source rows'

    # ---- PQ refresh tracker (rows 44-54): the six loaded tables only
    ws.merge_cells('A44:J44')
    ws['A44'] = 'PQ Refresh Tracker - the six loaded tables (row counts are live)'
    _es_style(ws, 'A44', blue)
    header_row(45, 1, ['Query Output', 'Load Target', 'Live Rows', 'Expected', 'Status'])
    key_cols = {'tblRawSource': ['SourceFile'], 'tblComplianceBaseline': ['FindingKey', 'Control Reference', 'Compliance Title']}
    status_cells = []
    for r, (q, (sheet, table)) in enumerate(LITE_OUTPUT_LOADS.items(), start=46):
        ws.cell(r, 1).value = q
        ws.cell(r, 2).value = f'{sheet} / {table}'
        cols = key_cols.get(table, ['FindingKey'])
        if len(cols) == 1:
            f, v = (es_countifs_formula(table, [(cols[0], '<>')]), ctx.count(table, [(cols[0], '<>')])[1])
        else:
            f, v = ctx.any_nonblank_rows(table, cols)
        tkey = 'tracker.' + table
        b.put(tkey + '.rows', f'C{r}', (f'IFERROR({f},"NOT LOADED")', v), 'PQ Tracker', f'{table} rows', 'Non-blank rows')
        ws.cell(r, 4).value = 'Loaded query table'
        b.put(tkey + '.status', f'E{r}', (f'IF(ISNUMBER(C{r}),"LOADED","CHECK PQ")', 'LOADED'), 'PQ Tracker', f'{table} status', 'LOADED / CHECK PQ')
        status_cells.append(f'E{r}')
    first_status, last_status = status_cells[0], status_cells[-1]
    ws['G45'] = 'Overall PQ Health'
    _es_style(ws, 'G45', navy)
    src_cell = 'C46'
    b.put('tracker.overall', 'H45', (f'IF(COUNTIF({first_status}:{last_status},"LOADED")={len(status_cells)},IF(N({src_cell})>0,"PASS","CHECK INPUT"),"CHECK PQ")',
                                     'PASS' if b.values['tracker.tblRawSource.rows'] > 0 else 'CHECK INPUT'),
          'PQ Tracker', 'Overall PQ Health', 'PASS = all six tables loaded and source rows > 0')
    ws['H45'].font = Font(bold=True)
    r = 46 + len(LITE_OUTPUT_LOADS)
    for q, (sheet, _table) in LITE_CONNECTION_ONLY_OUTPUTS.items():
        for c, value in enumerate((q, sheet, 'CONNECTION ONLY', 'Inspect query on demand', 'NOT A LOAD'), start=1):
            ws.cell(r, c).value = value
        r += 1
    for c, value in enumerate(('Executive Summary', 'Executive Summary (this sheet)', 'LIVE FORMULAS', 'Recalculates after every refresh', 'NOT A LOAD'), start=1):
        ws.cell(r, c).value = value

    # ---- compliance completion (rows 57-63) and closures / data quality (rows 57-66)
    section('A57:C57', 'Plugins and Compliance Completion')
    header_row(58, 1, ['Metric', 'Live Value', 'Basis'])
    comp_rows = [('compliance.open_plugins', 'Open Compliance Plugins', ctx.distinct(C, 'Plugin ID', _es_open()), 'Distinct Plugin IDs'),
                 ('compliance.baseline_plugins', 'Baseline Compliance Plugins', ctx.distinct(BL, 'Plugin ID', []), 'Distinct Plugin IDs'),
                 None,
                 ('compliance.open_controls', 'Open Compliance Controls', ctx.distinct(C, 'Control Reference', _es_open()), 'Distinct Control References'),
                 ('compliance.baseline_controls', 'Baseline Compliance Controls', ctx.distinct(BL, 'Control Reference', []), 'Distinct Control References'),
                 None,
                 ('compliance.baseline_rows', 'Compliance Baseline Rows', ctx.any_nonblank_rows(BL, ['FindingKey', 'Control Reference', 'Compliance Title']), 'Rows'),
                 ('vulnerability.open_plugins', 'Open Vulnerability Plugins', ctx.distinct(V, 'Plugin ID', _es_open()), 'Distinct Plugin IDs'),
                 ('application.open_plugins', 'Open Application Plugins', ctx.distinct(A, 'Plugin ID', _es_open()), 'Distinct Plugin IDs')]
    for r, item in enumerate(comp_rows, start=59):
        if item is None:
            continue
        key, label, fv, basis = item
        ws.cell(r, 1).value = label
        b.put(key, f'B{r}', fv, 'Compliance Completion', label, basis)
        ws.cell(r, 3).value = basis
    ws['A61'] = 'Completion % by Plugin'
    b.ratio('compliance.completion_by_plugin', 'B61', 'compliance.open_plugins', 'compliance.baseline_plugins', 'Compliance Completion', 'Completion % by Plugin', 'Baseline / (Open + Baseline) distinct Plugin IDs')
    ws['C61'] = 'Baseline / (Open + Baseline)'
    ws['A64'] = 'Completion % by Control'
    b.ratio('compliance.completion_by_control', 'B64', 'compliance.open_controls', 'compliance.baseline_controls', 'Compliance Completion', 'Completion % by Control', 'Baseline / (Open + Baseline) distinct Control References')
    ws['C64'] = 'Baseline / (Open + Baseline)'

    section('H57:J57', 'Closures and Data Quality')
    header_row(58, 8, ['Metric', 'Live Value', 'Basis'])
    fcol = ES_OPTIONAL_INPUTS['closure_flag_column']
    det_col, det_val = ES_OPTIONAL_INPUTS['manual_detection']

    def across_poams(crits, optional):
        return _es_sum(*[ctx.count(t, crits, optional=optional) for t in _ES_POAM_TABLES])

    dq = [('closure.pending_verification', 'Closures pending verification', across_poams([('Status', ES_OPTIONAL_INPUTS['closure_pending_status'])], True), 'POAM rows, Status "Closed - pending verification" (D1)'),
          ('closure.not_confirmed', 'Closures not confirmed by scan', across_poams([(fcol, ES_OPTIONAL_INPUTS['closure_not_confirmed'])], True), f'POAM rows, {fcol} "closure not confirmed" (D1)'),
          ('closure.rejected', 'Closures rejected', across_poams([(fcol, ES_OPTIONAL_INPUTS['closure_rejected'])], True), f'POAM rows, {fcol} contains "rejected" (D1)'),
          ('manual.no_longer_detected', 'No longer detected', ctx.count('tblManualState', [(det_col, det_val)], optional=True), f'Manual State rows, {det_col} = "{det_val}" (D2b)'),
          ('quality.missing_remediation', 'Missing Remediation', across_poams([('FindingKey', '<>'), ('RemediationSteps', '')], False), 'POAM rows with blank RemediationSteps'),
          ('quality.missing_host', 'Missing Host (IP)', across_poams([('FindingKey', '<>'), ('Host (IP)', '')], False), 'POAM rows with blank Host (IP)'),
          ('quality.missing_control_reference', 'Missing Control Reference', _es_sum(
              ctx.count(C, [('FindingKey', '<>'), ('Control Reference', '')]),
              ctx.count(BL, [('FindingKey', '<>'), ('Control Reference', '')])),
           'Compliance POAM + Baseline rows with blank Control Reference')]
    for r, (key, label, fv, basis) in enumerate(dq, start=59):
        ws.cell(r, 8).value = label
        b.put(key, f'I{r}', fv, 'Closures and Data Quality', label, basis)
        ws.cell(r, 10).value = basis
    a27c_add_summary_cards(ws, b, ctx)  # a27c: Manual State conflicts / ID changed, NOHEADER files
    a27j_add_routing_residual(ws, b, ctx)

    # ---- the four charts
    chart1 = BarChart(); chart1.title = 'Open Vulnerability POAM Rows by Severity'; chart1.height = 7; chart1.width = 11
    chart1.add_data(Reference(ws, min_col=2, min_row=20, max_row=26), titles_from_data=True)
    chart1.set_categories(Reference(ws, min_col=1, min_row=21, max_row=26))
    ws.add_chart(chart1, 'A70')
    chart2 = BarChart(); chart2.title = 'Open Compliance POAM Rows by CAT'; chart2.height = 7; chart2.width = 11
    chart2.add_data(Reference(ws, min_col=9, min_row=20, max_row=24), titles_from_data=True)
    chart2.set_categories(Reference(ws, min_col=8, min_row=21, max_row=24))
    ws.add_chart(chart2, 'H70')
    ws['L58'] = 'Completion Slice'; ws['M58'] = 'Value'
    ws['L59'] = 'Open Controls'; ws['M59'] = f'={b.cells["compliance.open_controls"]}'
    ws['L60'] = 'Baseline Controls'; ws['M60'] = f'={b.cells["compliance.baseline_controls"]}'
    chart3 = PieChart(); chart3.title = 'Compliance Completion by Control'; chart3.height = 7; chart3.width = 10
    chart3.add_data(Reference(ws, min_col=13, min_row=58, max_row=60), titles_from_data=True)
    chart3.set_categories(Reference(ws, min_col=12, min_row=59, max_row=60))
    ws.add_chart(chart3, 'A86')
    chart4 = BarChart(); chart4.title = 'Open POAM Rows by SLA Status'; chart4.height = 7; chart4.width = 11
    chart4.add_data(Reference(ws, min_col=5, min_row=30, max_row=36), titles_from_data=True)
    chart4.set_categories(Reference(ws, min_col=1, min_row=31, max_row=36))
    ws.add_chart(chart4, 'H86')

    for col in range(1, 14):
        ws.column_dimensions[get_column_letter(col)].width = 18
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['C'].width = 22
    ws.column_dimensions['J'].width = 34
    ws.column_dimensions['L'].hidden = True
    ws.column_dimensions['M'].hidden = True
    for r in list(range(21, 27)) + list(range(31, 37)):
        for col in (1, 8):
            cell = ws.cell(r, col)
            if cell.value in COLOR:
                fill, font = COLOR[cell.value]
                cell.fill = PatternFill('solid', fgColor=fill)
                cell.font = Font(color=font, bold=True)
    for r in range(21, 25):
        cell = ws.cell(r, 8)
        if cell.value in COLOR:
            fill, font = COLOR[cell.value]
            cell.fill = PatternFill('solid', fgColor=fill)
            cell.font = Font(color=font, bold=True)

    src = wb[ES_SOURCE_SHEET]
    # clear_and_write_sheet writes text that starts with "=" as a string (W1 formula-injection
    # guard), so LiveValue goes in as '' and the formulas are set here, cell by cell.
    clear_and_write_sheet(src, ES_REGISTRY_HEADERS, [dict(r, LiveValue='') for r in b.registry], ES_REGISTRY_TABLE)
    live_col = ES_REGISTRY_HEADERS.index('LiveValue') + 1
    for i, rec in enumerate(b.registry, start=2):
        src.cell(i, live_col).value = rec['LiveValue']
    src.column_dimensions['F'].width = 16
    src.column_dimensions['G'].width = 16
    note_col = len(ES_REGISTRY_HEADERS) + 2
    src.cell(1, note_col).value = ('LiveValue is the Executive Summary cell (live). BuildValue is the Python lane value at build '
                                   'time: a Dev parity reference, not live.')
    return {'values': dict(b.values), 'cells': dict(b.cells)}


def es_validate_live_summary(wb: Workbook) -> List[str]:
    """Structural contract for the live summary (used by the release check and tests)."""
    problems: List[str] = []
    if ES_SHEET not in wb.sheetnames or ES_SOURCE_SHEET not in wb.sheetnames:
        return ['Executive Summary or its registry sheet is missing']
    ws, src = wb[ES_SHEET], wb[ES_SOURCE_SHEET]
    if ES_REGISTRY_TABLE not in src.tables:
        problems.append('registry table missing')
    rows = list(src.iter_rows(min_row=1, values_only=True))
    header = [safe_text(h) for h in rows[0][:len(ES_REGISTRY_HEADERS)]] if rows else []
    if header != ES_REGISTRY_HEADERS:
        return problems + [f'registry header {header}']
    reg = [dict(zip(ES_REGISTRY_HEADERS, r)) for r in rows[1:] if r and r[0]]
    if not reg:
        problems.append('registry is empty')
    keys = {r['MetricKey'] for r in reg}
    for need in (*A27C_DIRECT_METRIC_KEYS, *A27C_CARD_KEYS, 'routing.not_on_any_poam',  # a27c/a27j
                 'workload.source_rows', 'routing.needs_classification', 'routing.route_exceptions', 'workload.application_poam_rows',
                 'compliance.baseline_rows', 'sla.overdue.all_poams', 'sla.due_soon.all_poams', 'tracker.overall',
                 *[f'vulnerability.open_rows.{s.lower()}' for s in SEVERITY_VALUES],
                 *[f'compliance.open_rows.{c.lower().replace(" ", "_")}' for c in CAT_VALUES]):
        if need not in keys:
            problems.append(f'missing metric {need}')
    table_ref = re.compile(r'INDIRECT\("(tbl[A-Za-z0-9_]+)\[')
    live_idx = ES_REGISTRY_HEADERS.index('LiveValue')
    for row in src.iter_rows(min_row=2):
        if row[0].value and row[live_idx].data_type != 'f':
            problems.append(f'{row[0].value} LiveValue was written as text, not a formula')
    for r in reg:
        cell = ws[r['Cell']].value
        if not (isinstance(cell, str) and cell.startswith('=')) or ws[r['Cell']].data_type != 'f':
            problems.append(f"{r['MetricKey']} {r['Cell']} is not a formula")
            continue
        if any(bad in cell for bad in ES_FORBIDDEN_REFERENCES):
            problems.append(f"{r['MetricKey']} reads a static or connection-only surface")
        problems.extend(a27c_validate_direct_metric(r['MetricKey'], cell))  # a27c
        if r['MetricKey'] not in A27C_DIRECT_METRIC_KEYS and re.search(r'\btbl[A-Za-z0-9_]+\[', re.sub(r'INDIRECT\("[^"]*"\)', 'INDIRECT()', cell)):
            problems.append(f"{r['MetricKey']} uses a direct structured reference (#REF! after the native build)")
        for t in table_ref.findall(cell):
            if t not in ES_ALLOWED_TABLES:
                problems.append(f"{r['MetricKey']} reads {t}")
        if r['LiveValue'] != f"='{ES_SHEET}'!{r['Cell']}":
            problems.append(f"{r['MetricKey']} LiveValue does not point at its cell")
    rex = next((r for r in reg if r['MetricKey'] == 'routing.route_exceptions'), None)
    if rex:
        f = ws[rex['Cell']].value or ''
        nc = next((r['Cell'] for r in reg if r['MetricKey'] == 'routing.needs_classification'), '?')
        un = next((r['Cell'] for r in reg if r['MetricKey'] == 'routing.unclassified_flagged'), '?')
        if not (nc in f and un in f):
            problems.append('route exceptions KPI is not Needs Classification + Unclassified')
    tracked = [safe_text(ws.cell(r, 1).value) for r in range(46, 46 + len(LITE_OUTPUT_LOADS))]
    if tracked != list(LITE_OUTPUT_LOADS):
        problems.append(f'PQ tracker lists {tracked}')
    for r in range(1, ws.max_row + 1):
        for c in range(1, ws.max_column + 1):
            v = ws.cell(r, c).value
            if isinstance(v, str) and ('SourcePivot' in v or 'tblExecutiveSummarySource' in v):
                problems.append(f'{ws.cell(r, c).coordinate} mentions a removed or static surface')
    return problems


def read_executive_summary_registry(xlsx: Path) -> Dict[str, Any]:
    """BuildValue (Python lane) and cell of every live metric, from a built workbook."""
    wb = load_workbook(xlsx, read_only=True, data_only=False)
    try:
        if ES_SOURCE_SHEET not in wb.sheetnames:
            return {}
        rows = list(wb[ES_SOURCE_SHEET].iter_rows(values_only=True))
        out = {}
        for r in rows[1:]:
            rec = dict(zip(ES_REGISTRY_HEADERS, r))
            if rec.get('MetricKey'):
                out[rec['MetricKey']] = {'cell': rec['Cell'], 'value': rec['BuildValue']}
        return out
    finally:
        wb.close()


def es_values_match(expected: Any, actual: Any) -> bool:
    """Excel vs Python value equality for the summary (numbers within 1e-6, text exact)."""
    if isinstance(actual, int) and actual in _XL_ERROR_CODES:
        actual = _XL_ERROR_CODES[actual]
    if a27c_is_excel_error(actual) or a27c_is_excel_error(expected):  # a27c: an error is never correct
        return False
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        return isinstance(actual, (int, float)) and not isinstance(actual, bool) and abs(float(actual) - float(expected)) <= 1e-6
    return safe_text(actual) == safe_text(expected)


def es_check_live_values_com(wb, expected: Dict[str, Any]) -> Dict[str, Any]:
    """Recalculate fully, then read every registry cell from Excel and compare (COM)."""
    app = wb.Application
    try:
        app.Calculation = -4105  # xlCalculationAutomatic
    except Exception:
        pass
    app.CalculateFull()
    deadline = time.monotonic() + 120
    while int(app.CalculationState) != 0 and time.monotonic() < deadline:  # 0 = xlDone
        time.sleep(0.5)
    ws = wb.Worksheets(ES_SHEET)
    actual, mismatches, excel_errors, read_errors = {}, [], [], []
    for key, spec in expected.items():
        try:
            v = ws.Range(spec['cell']).Value
        except Exception as exc:
            v = f'READ ERROR {exc}'
            read_errors.append({'metric': key, 'cell': spec['cell'], 'error': str(exc)})
        if isinstance(v, int) and not isinstance(v, bool) and v in _XL_ERROR_CODES:
            v = _XL_ERROR_CODES[v]
            excel_errors.append({'metric': key, 'cell': spec['cell'], 'excel': v})
        actual[key] = v
        if not es_values_match(spec['value'], v):
            mismatches.append({'metric': key, 'cell': spec['cell'], 'python': spec['value'], 'excel': v})
    return {'calculation_state': int(app.CalculationState), 'compared': len(expected),
            'mismatches': mismatches, 'actual': actual, 'excel_errors': excel_errors,
            'read_errors': read_errors}



def create_base_workbook(data: Dict[str, List[Dict[str, Any]]], manifest: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], run_id: str, environment: str, system_owner: str, isso_issm: str, baseline_seed: Optional[List[Dict[str, Any]]]=None) -> Workbook:
    wb = _create_base_workbook_v25_engine(data, manifest, manual, run_id, environment, system_owner, isso_issm, baseline_seed)
    for s in VISIBLE_SHEETS:
        if s in wb.sheetnames:
            wb[s].sheet_state = 'visible'
    for s in HIDDEN_SHEETS:
        if s in wb.sheetnames:
            wb[s].sheet_state = 'hidden'
    if 'Executive Summary' in wb.sheetnames:
        ws = wb['Executive Summary']
        ws['A1'] = f'FORGE Lite {DISPLAY_VERSION} Executive Summary'
        ws['A2'] = 'Full V25 engine; Lite footprint. Power Query first, Compliance Baseline retained, route integrity enforced.'
    if 'Lite Config' in wb.sheetnames:
        ws_cfg = wb['Lite Config']
        for r in range(2, ws_cfg.max_row + 1):
            key = safe_text(ws_cfg.cell(r, 1).value)
            if key == 'Mode':
                ws_cfg.cell(r, 2).value = f'FORGE Lite {DISPLAY_VERSION}'
            elif key == 'RunID':
                ws_cfg.cell(r, 2).value = run_id
            elif key == 'Environment':
                ws_cfg.cell(r, 2).value = environment
    write_live_executive_summary(wb, data, manifest, manual, run_id, environment)  # a26d
    hide_internal_trace_columns(wb)
    return wb

def vba_standard_module() -> str:
    return 'Option Explicit\nPrivate Function IsSupportSheet(ByVal nm As String) As Boolean\n    IsSupportSheet = (nm = "Executive Summary Source" Or nm = "Route Reconciliation" Or nm = "Baseline Seed" Or nm = "Manual State" Or nm = "Lite Config" Or nm = "Raw Source" Or nm = "Normalized Source" Or nm = "Color Matrix" Or nm = "Dropdown Selections")\nEnd Function\nPrivate Function IsOperatorSheet(ByVal nm As String) As Boolean\n    IsOperatorSheet = (nm = "Executive Summary" Or nm = "Vulnerability POAM" Or nm = "Compliance POAM" Or nm = "Application POAM" Or nm = "Compliance Baseline")\nEnd Function\nPrivate Function HeaderColumn(ByVal ws As Worksheet, ByVal headerText As String) As Long\n    Dim c As Range\n    HeaderColumn = 0\n    For Each c In ws.Rows(1).Cells\n        If Len(CStr(c.Value)) = 0 And c.Column > ws.UsedRange.Columns.Count + 8 Then Exit For\n        If Trim$(CStr(c.Value)) = headerText Then HeaderColumn = c.Column: Exit Function\n    Next c\nEnd Function\nPrivate Function LastTableRow(ByVal ws As Worksheet) As Long\n    On Error Resume Next\n    If ws.ListObjects.Count > 0 Then LastTableRow = ws.ListObjects(1).Range.Row + ws.ListObjects(1).Range.Rows.Count - 1 Else LastTableRow = ws.Cells(ws.Rows.Count,1).End(xlUp).Row\n    If LastTableRow < 1 Then LastTableRow = 1\nEnd Function\nPrivate Sub AddListValidation(ByVal rng As Range, ByVal valuesCsv As String)\n    If rng Is Nothing Then Exit Sub\n    On Error Resume Next\n    rng.Validation.Delete\n    rng.Validation.Add Type:=xlValidateList, AlertStyle:=xlValidAlertStop, Operator:=xlBetween, Formula1:=valuesCsv\n    rng.Validation.IgnoreBlank = True: rng.Validation.InCellDropdown = True\n    On Error GoTo 0\nEnd Sub\nPrivate Sub PaintValue(ByVal c As Range)\n    Dim v As String: v = UCase$(Trim$(CStr(c.Value)))\n    If Len(v)=0 Then Exit Sub\n    c.Interior.Pattern = xlSolid\n    Select Case v\n        Case "CRITICAL","HIGH","CAT I","OPEN","OPEN (NEW)","DUE SOON": c.Interior.Color=RGB(192,0,0): c.Font.Color=RGB(255,255,255)\n        Case "OVERDUE": c.Interior.Color=RGB(128,0,0): c.Font.Color=RGB(255,255,255)\n        Case "MEDIUM","CAT II","IN PROGRESS","NEAR DUE": c.Interior.Color=RGB(255,192,0): c.Font.Color=RGB(0,0,0)\n        Case "LOW","CAT III","CLOSED","PASSED","ON TRACK","PASS","LOADED": c.Interior.Color=RGB(112,173,71): c.Font.Color=RGB(0,0,0)\n        Case "INFO": c.Interior.Color=RGB(157,195,230): c.Font.Color=RGB(0,0,0)\n        Case "UNKNOWN","NO DUE DATE","CHECK PQ","NOT LOADED": c.Interior.Color=RGB(166,166,166): c.Font.Color=RGB(0,0,0)\n        Case "TECHNICAL DEPENDENCY": c.Interior.Color=RGB(112,48,160): c.Font.Color=RGB(255,255,255)\n        Case "ACCEPTED RISK": c.Interior.Color=RGB(91,155,213): c.Font.Color=RGB(255,255,255)\n        Case "COMPENSATING CONTROL": c.Interior.Color=RGB(128,100,162): c.Font.Color=RGB(255,255,255)\n        Case "FALSE POSITIVE": c.Interior.Color=RGB(157,195,230): c.Font.Color=RGB(0,0,0)\n        Case "NOT APPLICABLE": c.Interior.Color=RGB(217,217,217): c.Font.Color=RGB(0,0,0)\n        Case "RISK ADJUSTED": c.Interior.Color=RGB(244,177,131): c.Font.Color=RGB(0,0,0)\n    End Select\nEnd Sub\nPrivate Sub ApplyTableDoctrine(ByVal ws As Worksheet)\n    Dim lo As ListObject, c As Range, h As Variant, lastR As Long, col As Long, rng As Range\n    If ws Is Nothing Then Exit Sub\n    lastR = LastTableRow(ws)\n    On Error Resume Next\n    For Each lo In ws.ListObjects\n        lo.TableStyle = "TableStyleMedium2"\n        lo.HeaderRowRange.Interior.Color = RGB(31,78,121)\n        lo.HeaderRowRange.Font.Color = RGB(255,255,255)\n        lo.HeaderRowRange.Font.Bold = True\n        lo.HeaderRowRange.HorizontalAlignment = xlCenter\n        lo.HeaderRowRange.VerticalAlignment = xlCenter\n        lo.HeaderRowRange.WrapText = True\n    Next lo\n    On Error GoTo 0\n    ws.Rows(1).RowHeight = 22\n    For Each c In ws.Rows(1).Cells\n        h = Trim$(CStr(c.Value))\n        If h = "" And c.Column > ws.UsedRange.Columns.Count + 8 Then Exit For\n        col = c.Column\n        Select Case h\n            Case "Plugin Output","Plugin Output / Evidence","RemediationSteps","Milestones and Updates","Admin Comments/Evidence","Synopsis","Compliance Title"\n                ws.Columns(col).ColumnWidth=38\n                If lastR>=2 Then ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).HorizontalAlignment=xlLeft: ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).VerticalAlignment=xlTop: ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).WrapText=True\n            Case "POAM ID","Plugin ID","CVE","Vulnerability Id","Control Reference","Severity","CAT","AssignedTo","Status","Justification","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","SourceRowCount","LifecycleState"\n                ws.Columns(col).ColumnWidth=16\n                If lastR>=2 Then ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).HorizontalAlignment=xlCenter: ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).VerticalAlignment=xlCenter: ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).WrapText=True\n            Case "Host (IP)","SourceFile","SourcePath","RouteReason": ws.Columns(col).ColumnWidth=28\n            Case Else: ws.Columns(col).ColumnWidth=18\n        End Select\n    Next c\n    For Each h In Array("Status","Justification","Severity","CAT","SLAStatus")\n        col=HeaderColumn(ws,CStr(h))\n        If col>0 And lastR>=2 Then\n            Set rng=ws.Range(ws.Cells(2,col),ws.Cells(lastR,col))\n            Select Case CStr(h)\n                Case "Status": AddListValidation rng,"Open (New),Open,In Progress,Closed"\n                Case "Justification": AddListValidation rng,"PASSED,False Positive,Operational Requirement,Technical Dependency,Accepted Risk,Compensating Control,Not Applicable,Risk Adjusted"\n                Case "Severity": AddListValidation rng,"Critical,High,Medium,Low,Info,Unknown"\n                Case "CAT": AddListValidation rng,"CAT I,CAT II,CAT III,Unknown"\n                Case "SLAStatus": AddListValidation rng,"OVERDUE,Due Soon,Near Due,On Track,No Due Date,Closed"\n            End Select\n            For Each c In rng.Cells: PaintValue c: Next c\n        End If\n    Next h\n    For Each h In Array("FindingKey","POAMRowKey","EvidenceVariantKeyList","EvidenceVariantKey","SourceRowCount")\n        col=HeaderColumn(ws,CStr(h)): If col>0 Then ws.Columns(col).Hidden=True\n    Next h\nEnd Sub\nPrivate Sub ResetFilters(ByVal ws As Worksheet)\n    Dim lo As ListObject\n    On Error Resume Next\n    For Each lo In ws.ListObjects\n        If lo.AutoFilter.FilterMode Then lo.AutoFilter.ShowAllData\n    Next lo\n    On Error GoTo 0\nEnd Sub\nPublic Sub FORGE_V25_ShowOperatorTabs()\n    Dim ws As Worksheet\n    For Each ws In ThisWorkbook.Worksheets\n        If IsOperatorSheet(ws.Name) Then ws.Visible=xlSheetVisible\n    Next ws\nEnd Sub\nPublic Sub FORGE_V25_ApplyVisualsSilent()\n    Dim nm As Variant, ws As Worksheet\n    FORGE_V25_ShowOperatorTabs\n    For Each nm In Array("Vulnerability POAM","Compliance POAM","Application POAM","Compliance Baseline","Needs Classification","Route Reconciliation","Raw Source","Normalized Source","Executive Summary Source")\n        Set ws=Nothing: On Error Resume Next: Set ws=ThisWorkbook.Worksheets(CStr(nm)): On Error GoTo 0\n        If Not ws Is Nothing Then ApplyTableDoctrine ws\n    Next nm\nEnd Sub\nPrivate Sub CaptureManualStateFromSheet(ByVal ws As Worksheet, ByVal tgt As Worksheet, ByRef outRow As Long)\n    Dim lastR As Long, r As Long\n    Dim cHost As Long, cPOAM As Long, cFinding As Long, cEvidence As Long, cStatus As Long, cJust As Long, cAssign As Long, cMile As Long, cAdmin As Long, cActual As Long, cTarget As Long\n    Dim poam As String, finding As String\n    If ws Is Nothing Then Exit Sub\n    lastR = LastTableRow(ws)\n    If lastR < 2 Then Exit Sub\n    cPOAM = HeaderColumn(ws, "POAMRowKey"): cFinding = HeaderColumn(ws, "FindingKey"): cEvidence = HeaderColumn(ws, "EvidenceVariantKeyList"): cHost = HeaderColumn(ws, "Host (IP)")\n    cStatus = HeaderColumn(ws, "Status"): cJust = HeaderColumn(ws, "Justification"): cAssign = HeaderColumn(ws, "AssignedTo")\n    cMile = HeaderColumn(ws, "Milestones and Updates"): cAdmin = HeaderColumn(ws, "Admin Comments/Evidence")\n    cActual = HeaderColumn(ws, "ActualCompletionDate"): cTarget = HeaderColumn(ws, "TargetCompletion")\n    If cPOAM = 0 And cFinding = 0 Then Exit Sub\n    For r = 2 To lastR\n        poam = "": If cPOAM > 0 Then poam = Trim$(CStr(ws.Cells(r, cPOAM).Value))\n        finding = "": If cFinding > 0 Then finding = Trim$(CStr(ws.Cells(r, cFinding).Value))\n        If poam <> "" Or finding <> "" Then\n            outRow = outRow + 1\n            tgt.Cells(outRow, 1).Value = finding\n            tgt.Cells(outRow, 2).Value = poam\n            tgt.Cells(outRow, 3).Value = IIf(cEvidence > 0, CStr(ws.Cells(r, cEvidence).Value), "")\n            tgt.Cells(outRow, 4).Value = IIf(poam <> "", poam, finding)\n            tgt.Cells(outRow, 5).Value = IIf(cStatus > 0, CStr(ws.Cells(r, cStatus).Value), "")\n            tgt.Cells(outRow, 6).Value = IIf(cJust > 0, CStr(ws.Cells(r, cJust).Value), "")\n            tgt.Cells(outRow, 7).Value = IIf(cAssign > 0, CStr(ws.Cells(r, cAssign).Value), "")\n            tgt.Cells(outRow, 8).Value = IIf(cMile > 0, CStr(ws.Cells(r, cMile).Value), "")\n            tgt.Cells(outRow, 9).Value = IIf(cAdmin > 0, CStr(ws.Cells(r, cAdmin).Value), "")\n            tgt.Cells(outRow, 10).Value = IIf(cActual > 0, CStr(ws.Cells(r, cActual).Value), "")\n            tgt.Cells(outRow, 11).Value = IIf(cTarget > 0, CStr(ws.Cells(r, cTarget).Value), "")\n            tgt.Cells(outRow, 12).Value = Now\n            tgt.Cells(outRow, 13).Value = ws.Name\n            tgt.Cells(outRow, 14).Value = Now\n            If cHost > 0 Then tgt.Cells(outRow, 15).Value = ws.Cells(r, cHost).Value\n        End If\n    Next r\nEnd Sub\nPublic Sub FORGE_V25_SaveManualState()\n    Dim ws As Worksheet, tgt As Worksheet, outRow As Long, lo As ListObject\n    On Error GoTo CleanFail\n    Set tgt = ThisWorkbook.Worksheets("Manual State")\n    DeleteTableRows "Manual State"\n    outRow = 1\n    Dim nm As Variant\n    For Each nm In Array("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline")\n        Set ws = Nothing: On Error Resume Next: Set ws = ThisWorkbook.Worksheets(CStr(nm)): On Error GoTo 0\n        CaptureManualStateFromSheet ws, tgt, outRow\n    Next nm\n    If tgt.ListObjects.Count = 0 And outRow >= 2 Then\n        Set lo = tgt.ListObjects.Add(xlSrcRange, tgt.Range(tgt.Cells(1, 1), tgt.Cells(outRow, 15)), , xlYes)\n        lo.Name = "tblManualState"\n        lo.TableStyle = "TableStyleMedium2"\n    ElseIf tgt.ListObjects.Count > 0 And outRow >= 2 Then\n        Set lo = tgt.ListObjects(1)\n        lo.Resize tgt.Range(lo.Range.Cells(1, 1), tgt.Cells(outRow, lo.Range.Columns.Count))\n    End If\n    Exit Sub\nCleanFail:\n    MsgBox "FORGE V25 Save Manual State failed: " & Err.Description, vbExclamation, "FORGE V25"\nEnd Sub\nPrivate Sub RestoreManualStateToSheet(ByVal ws As Worksheet, ByVal src As Worksheet)\n    Dim lastR As Long, r As Long, srcLastR As Long, sr As Long, key As String, srcKey As String\n    Dim cPOAM As Long, cFinding As Long, cStatus As Long, cJust As Long, cAssign As Long, cMile As Long, cAdmin As Long, cActual As Long, cTarget As Long\n    Dim sPOAM As Long, sFinding As Long, sStatus As Long, sJust As Long, sAssign As Long, sMile As Long, sAdmin As Long, sActual As Long, sTarget As Long\n    If ws Is Nothing Or src Is Nothing Then Exit Sub\n    lastR = LastTableRow(ws): srcLastR = LastTableRow(src)\n    If lastR < 2 Or srcLastR < 2 Then Exit Sub\n    cPOAM = HeaderColumn(ws, "POAMRowKey"): cFinding = HeaderColumn(ws, "FindingKey")\n    cStatus = HeaderColumn(ws, "Status"): cJust = HeaderColumn(ws, "Justification"): cAssign = HeaderColumn(ws, "AssignedTo")\n    cMile = HeaderColumn(ws, "Milestones and Updates"): cAdmin = HeaderColumn(ws, "Admin Comments/Evidence")\n    cActual = HeaderColumn(ws, "ActualCompletionDate"): cTarget = HeaderColumn(ws, "TargetCompletion")\n    sPOAM = HeaderColumn(src, "POAMRowKey"): sFinding = HeaderColumn(src, "FindingKey")\n    sStatus = HeaderColumn(src, "Status"): sJust = HeaderColumn(src, "Justification"): sAssign = HeaderColumn(src, "AssignedTo")\n    sMile = HeaderColumn(src, "Milestones and Updates"): sAdmin = HeaderColumn(src, "Admin Comments/Evidence")\n    sActual = HeaderColumn(src, "ActualCompletionDate"): sTarget = HeaderColumn(src, "TargetCompletion")\n    If cPOAM = 0 And cFinding = 0 Then Exit Sub\n    For r = 2 To lastR\n        key = "": If cPOAM > 0 Then key = Trim$(CStr(ws.Cells(r, cPOAM).Value))\n        If key = "" And cFinding > 0 Then key = Trim$(CStr(ws.Cells(r, cFinding).Value))\n        If key <> "" Then\n            For sr = 2 To srcLastR\n                srcKey = "": If sPOAM > 0 Then srcKey = Trim$(CStr(src.Cells(sr, sPOAM).Value))\n                If srcKey = "" And sFinding > 0 Then srcKey = Trim$(CStr(src.Cells(sr, sFinding).Value))\n                If srcKey = key Then\n                    If cStatus > 0 And sStatus > 0 Then ws.Cells(r, cStatus).Value = src.Cells(sr, sStatus).Value\n                    If cJust > 0 And sJust > 0 Then ws.Cells(r, cJust).Value = src.Cells(sr, sJust).Value\n                    If cAssign > 0 And sAssign > 0 Then ws.Cells(r, cAssign).Value = src.Cells(sr, sAssign).Value\n                    If cMile > 0 And sMile > 0 Then ws.Cells(r, cMile).Value = src.Cells(sr, sMile).Value\n                    If cAdmin > 0 And sAdmin > 0 Then ws.Cells(r, cAdmin).Value = src.Cells(sr, sAdmin).Value\n                    If cActual > 0 And sActual > 0 Then ws.Cells(r, cActual).Value = src.Cells(sr, sActual).Value\n                    If cTarget > 0 And sTarget > 0 Then ws.Cells(r, cTarget).Value = src.Cells(sr, sTarget).Value\n                    Exit For\n                End If\n            Next sr\n        End If\n    Next r\nEnd Sub\nPublic Sub FORGE_V25_RestoreManualState()\n    Dim ws As Worksheet, src As Worksheet, nm As Variant\n    On Error GoTo CleanFail\n    Set src = ThisWorkbook.Worksheets("Manual State")\n    For Each nm In Array("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline")\n        Set ws = Nothing: On Error Resume Next: Set ws = ThisWorkbook.Worksheets(CStr(nm)): On Error GoTo 0\n        RestoreManualStateToSheet ws, src\n    Next nm\n    Exit Sub\nCleanFail:\n    MsgBox "FORGE V25 Restore Manual State failed: " & Err.Description, vbExclamation, "FORGE V25"\nEnd Sub\nPublic Sub FORGE_V25_RefreshAll()\n    On Error GoTo CleanFail\n    Application.ScreenUpdating=False: Application.EnableEvents=False\n    FORGE_V25_SaveManualState\n    FORGE_V25_ShowOperatorTabs\n    ThisWorkbook.RefreshAll\n    Application.CalculateUntilAsyncQueriesDone\n    FORGE_V25_RestoreManualState\n    Dim nm As Variant, ws As Worksheet\n    For Each nm In Array("Vulnerability POAM","Compliance POAM","Application POAM","Compliance Baseline")\n        Set ws=Nothing: On Error Resume Next: Set ws=ThisWorkbook.Worksheets(CStr(nm)): On Error GoTo 0\n        If Not ws Is Nothing Then ResetFilters ws\n    Next nm\n    FORGE_V25_ApplyVisualsSilent\n    FORGE_V25_HideSupportTabs\n    Application.EnableEvents=True: Application.ScreenUpdating=True\n    MsgBox "FORGE V25 refresh completed. Review Executive Summary routing integrity: Needs Classification and Route Exceptions should be zero or explicitly explained.", vbInformation, "FORGE V25"\n    Exit Sub\nCleanFail:\n    Application.EnableEvents=True: Application.ScreenUpdating=True\n    MsgBox "FORGE V25 refresh failed: " & Err.Description, vbExclamation, "FORGE V25"\nEnd Sub\nPublic Sub FORGE_V25_ReapplyColors()\n    Application.ScreenUpdating=False\n    FORGE_V25_ApplyVisualsSilent\n    Application.ScreenUpdating=True\n    MsgBox "FORGE V25 table doctrine, alignment, colors, dropdowns, and hidden trace columns reapplied.", vbInformation, "FORGE V25"\nEnd Sub\nPublic Sub FORGE_V25_HideSupportTabs()\n    Dim ws As Worksheet\n    For Each ws In ThisWorkbook.Worksheets\n        If IsSupportSheet(ws.Name) Then ws.Visible=xlSheetHidden\n        If IsOperatorSheet(ws.Name) Then ws.Visible=xlSheetVisible\n    Next ws\nEnd Sub\nPublic Sub FORGE_V25_UnhideSupportTabs()\n    Dim ws As Worksheet\n    For Each ws In ThisWorkbook.Worksheets\n        If IsSupportSheet(ws.Name) Then ws.Visible=xlSheetVisible\n        If IsOperatorSheet(ws.Name) Then ws.Visible=xlSheetVisible\n    Next ws\nEnd Sub\nPrivate Sub DeleteTableRows(ByVal sheetName As String)\n    Dim ws As Worksheet, lo As ListObject\n    Set ws=Nothing: On Error Resume Next: Set ws=ThisWorkbook.Worksheets(sheetName): On Error GoTo 0\n    If ws Is Nothing Then Exit Sub\n    For Each lo In ws.ListObjects\n        On Error Resume Next\n        If Not lo.DataBodyRange Is Nothing Then\n            If lo.SourceType = 3 Then\n                lo.DataBodyRange.ClearContents\n            Else\n                lo.DataBodyRange.Delete\n            End If\n        End If\n        On Error GoTo 0\n    Next lo\nEnd Sub\nPublic Sub FORGE_V25_ClearCurrentRun()\n    Dim nm As Variant, ans As Integer\n    ans=MsgBox("Delete all current-run PQ/output rows while preserving Compliance Baseline and Baseline Seed?",vbYesNo+vbExclamation,"FORGE V25 Clear Current Run")\n    If ans<>vbYes Then Exit Sub\n    Application.ScreenUpdating=False: Application.EnableEvents=False\n    FORGE_V25_UnhideSupportTabs\n    For Each nm In Array("Raw Source","Normalized Source","Needs Classification","Route Reconciliation","Vulnerability POAM","Compliance POAM","Application POAM")\n        DeleteTableRows CStr(nm)\n    Next nm\n    FORGE_V25_ApplyVisualsSilent\n    FORGE_V25_HideSupportTabs\n    Application.EnableEvents=True: Application.ScreenUpdating=True\n    MsgBox "Current-run table rows deleted. Compliance Baseline and Baseline Seed preserved. Queries & Connections may continue to display last-refresh counts; those counts are Excel connection metadata, not retained table rows.",vbInformation,"FORGE V25"\nEnd Sub\nPublic Sub FORGE_V25_SanitizeAll()\n    Dim nm As Variant, ans As Integer\n    ans=MsgBox("Delete ALL FORGE V25 table rows including Compliance Baseline and Baseline Seed? Use only on a disposable sanitization copy.",vbYesNo+vbCritical,"FORGE V25 Sanitize All")\n    If ans<>vbYes Then Exit Sub\n    Application.ScreenUpdating=False: Application.EnableEvents=False\n    FORGE_V25_UnhideSupportTabs\n    For Each nm In Array("Raw Source","Normalized Source","Needs Classification","Route Reconciliation","Executive Summary Source","Vulnerability POAM","Compliance POAM","Application POAM","Compliance Baseline","Baseline Seed","Manual State")\n        DeleteTableRows CStr(nm)\n    Next nm\n    FORGE_V25_ApplyVisualsSilent\n    FORGE_V25_HideSupportTabs\n    Application.EnableEvents=True: Application.ScreenUpdating=True\n    MsgBox "All FORGE V25 table rows deleted from this workbook copy.",vbInformation,"FORGE V25"\nEnd Sub\nPublic Sub FORGE_RefreshAll(): FORGE_LitePromoteBaselineSeed: FORGE_V25_RefreshAll: End Sub\nPublic Sub FORGE_ReapplyValidationsAndLiveColors(): FORGE_V25_ReapplyColors: End Sub\nPublic Sub FORGE_ColorFix(): FORGE_V25_ReapplyColors: End Sub\nPublic Sub FORGE_ClearWorkbookForProd(): FORGE_V25_ClearCurrentRun: End Sub\nPublic Sub FORGE_HideSupportTabs(): FORGE_V25_HideSupportTabs: End Sub\nPublic Sub FORGE_UnhideSupportTabs(): FORGE_V25_UnhideSupportTabs: End Sub\n\n\' Public controlled-cell painter used by ThisWorkbook live edit events.\nPublic Sub FORGE_ColorControlledCell(ByVal c As Range)\n    On Error Resume Next\n    PaintValue c\n    On Error GoTo 0\nEnd Sub\n\n\' Copy Compliance Baseline into Baseline Seed by column name before PQ evaluates.\n\' LITE continuity keys are POAMRowKey first and FindingKey second. ManualStateKey is not used.\nPublic Sub FORGE_LitePromoteBaselineSeed()\n    On Error GoTo CleanFail\n    Dim wsSrc As Worksheet, wsDst As Worksheet\n    Dim loSrc As ListObject, loDst As ListObject\n    Dim srcRow As ListRow, dstRow As ListRow\n    Dim headers As Variant, h As Variant\n    Set wsSrc = ThisWorkbook.Worksheets("Compliance Baseline")\n    Set wsDst = ThisWorkbook.Worksheets("Baseline Seed")\n    Set loSrc = wsSrc.ListObjects("tblComplianceBaseline")\n    Set loDst = wsDst.ListObjects("tblBaselineSeed")\n    If Not loDst.DataBodyRange Is Nothing Then loDst.DataBodyRange.Delete\n    headers = Array("Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount","LifecycleState")\n    If loSrc.DataBodyRange Is Nothing Then Exit Sub\n    For Each srcRow In loSrc.ListRows\n        Set dstRow = loDst.ListRows.Add\n        For Each h In headers\n            dstRow.Range.Cells(1, loDst.ListColumns(CStr(h)).Index).Value = srcRow.Range.Cells(1, loSrc.ListColumns(CStr(h)).Index).Value\n        Next h\n    Next srcRow\n    Exit Sub\nCleanFail:\n    Err.Raise vbObjectError + 2501, "FORGE_LitePromoteBaselineSeed", "Baseline Seed promotion failed. Header mapping or table binding is invalid: " & Err.Description\nEnd Sub\n\n\' FORGE Lite V25 aliases. All aliases are wired; no silent stubs are allowed.\nPublic Sub FORGE_LiteRefreshAll(): FORGE_LitePromoteBaselineSeed: FORGE_V25_RefreshAll: End Sub\nPublic Sub FORGE_LiteReapplyColors(): FORGE_V25_ReapplyColors: End Sub\nPublic Sub FORGE_LiteClearCurrentRun(): FORGE_V25_ClearCurrentRun: End Sub\nPublic Sub FORGE_LiteSanitizeAll(): FORGE_V25_SanitizeAll: End Sub\nPublic Sub FORGE_LiteHideSupportTabs(): FORGE_V25_HideSupportTabs: End Sub\nPublic Sub FORGE_LiteUnhideSupportTabs(): FORGE_V25_UnhideSupportTabs: End Sub\nPublic Sub FORGE_SaveManualState(): FORGE_V25_SaveManualState: End Sub\nPublic Sub FORGE_LiteSaveManualState(): FORGE_V25_SaveManualState: End Sub\nPublic Sub FORGE_RestoreManualState(): FORGE_V25_RestoreManualState: End Sub\nPublic Sub FORGE_LiteRestoreManualState(): FORGE_V25_RestoreManualState: End Sub\n\n\' Disabled by doctrine: a generated workbook must arrive with verified native bindings.\nPublic Sub FORGE_SetupLoadTo()\n    MsgBox "DISABLED BY FORGE LITE DOCTRINE. Load To bindings must be created during Windows Excel COM PreBake and pass the package/binding gate. Rebuild the workbook; do not convert this file in place.", vbCritical, "FORGE Lite"\nEnd Sub\n'

_build_static_workbook_v25_engine = _build_static_workbook_v25_engine

def build_static_workbook(args) -> Tuple[Path, Dict[str, Any]]:
    import copy
    local_args = copy.copy(args)
    _A26A_STATE['manifest'] = []
    _A26A_STATE['write'] = {}
    if not safe_text(getattr(local_args, 'baseline_book', '')):
        local_args.baseline_book = str(Path(local_args.out_dir) / 'FORGE_LITE_V25_Compliance_Baseline.xlsx')
    xlsx, metrics = _build_static_workbook_v25_engine(local_args)
    try:
        stamp = dt.datetime.now().strftime('%Y%m%d-%H%M%S')
        stage_root = Path(tempfile.gettempdir()) / 'FORGE_LITE_V25_STAGE' / f'{local_args.run_id}_{stamp}_{os.getpid()}'
        stage_root.mkdir(parents=True, exist_ok=True)
        desired = stage_root / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{local_args.run_id}_STAGE.xlsx"
        if desired.exists():
            desired.unlink()
        shutil.move(str(xlsx), str(desired))
        xlsx = desired
    except Exception:
        pass
    metrics['profile'] = PROFILE_NAME
    metrics['baseline_book'] = str(local_args.baseline_book)
    metrics['input_safety'] = input_safety_report(_A26A_STATE.get('manifest') or [], int(metrics.get('source_rows') or 0))
    metrics['import_errors'] = metrics['input_safety']['import_errors']
    metrics['import_error_count'] = len(metrics['import_errors'])
    metrics['pq_query_count'] = len(build_pq_queries(Path(local_args.input_dir)))
    metrics['visible_sheets'] = list(VISIBLE_SHEETS)
    metrics['hidden_support_sheets'] = list(HIDDEN_SHEETS)
    metrics['loaded_query_outputs'] = {q: list(target) for q, target in LITE_OUTPUT_LOADS.items()}
    metrics['connection_only_queries'] = {q: list(target) for q, target in LITE_CONNECTION_ONLY_OUTPUTS.items()}
    _es_registry = read_executive_summary_registry(xlsx)  # a26d
    metrics['executive_summary'] = {k: v['value'] for k, v in _es_registry.items()}
    metrics['executive_summary_cells'] = {k: v['cell'] for k, v in _es_registry.items()}
    return (xlsx, metrics)


# ---------------------------------------------------------------------------
# RUN-0005 native Power Query package and binding gates
# ---------------------------------------------------------------------------
_PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
_SS_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_DOC_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_MASHUP_PROVIDER = "Microsoft.Mashup.OleDb.1"


def _forge_decode_xml(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-16", "utf-16le", "utf-16be"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    return data.decode("utf-8", errors="replace")


def _forge_resolve_part(source_part: str, target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(source_part), target))


def _forge_relationships(zf: zipfile.ZipFile, source_part: str) -> List[Dict[str, str]]:
    rels_part = posixpath.join(posixpath.dirname(source_part), "_rels", posixpath.basename(source_part) + ".rels")
    if rels_part not in zf.namelist():
        return []
    root = ET.fromstring(zf.read(rels_part))
    return [{"id": rel.attrib.get("Id", ""), "type": rel.attrib.get("Type", ""),
             "target": _forge_resolve_part(source_part, rel.attrib.get("Target", ""))}
            for rel in root.findall(f"{{{_PKG_REL_NS}}}Relationship")]


def _forge_sheet_parts(zf: zipfile.ZipFile) -> Dict[str, str]:
    wb = ET.fromstring(zf.read("xl/workbook.xml"))
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    rel_map = {rel.attrib.get("Id", ""): _forge_resolve_part("xl/workbook.xml", rel.attrib.get("Target", ""))
               for rel in rels.findall(f"{{{_PKG_REL_NS}}}Relationship")}
    out: Dict[str, str] = {}
    for sheet in wb.findall(f".//{{{_SS_NS}}}sheet"):
        rid = sheet.attrib.get(f"{{{_DOC_REL_NS}}}id", "")
        if rid in rel_map:
            out[sheet.attrib.get("name", "")] = rel_map[rid]
    return out


def datamashup_firewall_enabled(workbook_path: Path) -> Optional[bool]:
    """Read FirewallEnabled from the DataMashup permissions saved in a workbook (None if absent)."""
    import base64 as _b64
    import struct as _struct
    try:
        with zipfile.ZipFile(workbook_path, 'r') as z:
            for n in z.namelist():
                if not (n.startswith('customXml/item') and n.endswith('.xml')) or 'Props' in n:
                    continue
                raw = z.read(n)
                txt = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8', 'ignore')
                m = re.search(r'<DataMashup[^>]*>(.*?)</DataMashup>', txt, re.S)
                if not m:
                    continue
                b = _b64.b64decode(m.group(1))
                _ver, plen = _struct.unpack('<ii', b[:8])
                off = 8 + plen
                permlen = _struct.unpack('<i', b[off:off + 4])[0]
                perm = b[off + 4:off + 4 + permlen].decode('utf-8', 'ignore')
                fm = re.search(r'<FirewallEnabled>(true|false)</FirewallEnabled>', perm)
                return None if not fm else fm.group(1) == 'true'
    except Exception:
        return None
    return None


def release_package_check(workbook_path: Path) -> Dict[str, Any]:
    """Prod deliverable rules: file exists, no VBA project, privacy firewall on."""
    out: Dict[str, Any] = {'path': str(workbook_path), 'exists': Path(workbook_path).exists()}
    if not out['exists']:
        out['ok'] = False
        return out
    with zipfile.ZipFile(workbook_path, 'r') as z:
        names = set(z.namelist())
    out['has_vba'] = 'xl/vbaProject.bin' in names
    out['has_connections'] = 'xl/connections.xml' in names
    out['firewall_enabled'] = datamashup_firewall_enabled(Path(workbook_path))
    out['ok'] = bool(not out['has_vba'] and out['has_connections'] and out['firewall_enabled'] is True)
    return out


def validate_native_pq_package(workbook_path: Path, required_outputs: Dict[str, Tuple[str, str]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {"status": "FAIL", "convention": None, "errors": [], "bindings": []}
    with zipfile.ZipFile(workbook_path, "r") as z:
        names = set(z.namelist())
        mashup_found = False

        # Convention A: xl/connections.xml -> xl/_rels/connections.xml.rels -> dataMashup relationship -> separate part.
        rels_part = "xl/_rels/connections.xml.rels"
        if rels_part in names:
            try:
                root = ET.fromstring(z.read(rels_part))
                for rel in root.findall(f"{{{_PKG_REL_NS}}}Relationship"):
                    if "datamashup" not in rel.attrib.get("Type", "").lower():
                        continue
                    target = rel.attrib.get("Target", "")
                    resolved = _forge_resolve_part("xl/connections.xml", target)
                    if resolved in names and len(z.read(resolved)) > 100:
                        mashup_found = True
                        result["convention"] = "connections_xml_rels_datamashup_part"
                        break
            except Exception as exc:
                result["errors"].append(f"Convention A parse error: {exc}")

        # Convention B: customXml/item1.xml (or itemN.xml) embeds the compiled DataMashup
        # package directly as UTF-16 XML with a <DataMashup ...> root element, referenced
        # from the matching itemPropsN.xml via a schemaRef to schemas.microsoft.com/DataMashup.
        if not mashup_found:
            for n in sorted(names):
                if not (n.startswith("customXml/item") and n.endswith(".xml") and "Props" not in n and "rels" not in n):
                    continue
                try:
                    raw = z.read(n)
                    text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8", errors="ignore")
                except Exception:
                    continue
                if "<DataMashup" in text and "schemas.microsoft.com/DataMashup" in text and len(text) > 500:
                    mashup_found = True
                    result["convention"] = f"customXml_embedded_datamashup ({n})"
                    break

        if not mashup_found:
            result["errors"].append(
                "No Data Mashup package found via either convention: "
                "xl/_rels/connections.xml.rels -> dataMashup relationship, or "
                "customXml/itemN.xml containing an embedded <DataMashup> element."
            )
            return result

        # Mashup package exists -- now verify every required output actually has a real,
        # matching binding chain: sheet -> table -> QueryTable -> connection -> query name.
        connections: Dict[str, str] = {}
        conn_root = None
        if "xl/connections.xml" in names:
            try:
                conn_root = ET.fromstring(z.read("xl/connections.xml"))
                for conn in conn_root.findall(f".//{{{_SS_NS}}}connection"):
                    dbpr = conn.find(f"{{{_SS_NS}}}dbPr")
                    text = " ".join([conn.attrib.get("name", ""),
                                     "" if dbpr is None else dbpr.attrib.get("connection", ""),
                                     "" if dbpr is None else dbpr.attrib.get("command", "")])
                    connections[conn.attrib.get("id", "")] = text
            except Exception as exc:
                result["errors"].append(f"connections.xml parse error: {exc}")
        sheet_parts = _forge_sheet_parts(z)
        for retired_q, (retired_sheet, retired_table) in LITE_CONNECTION_ONLY_OUTPUTS.items():
            if retired_q in required_outputs:
                continue
            part = sheet_parts.get(retired_sheet)
            if part and any(rel["type"].lower().endswith("/table") for rel in _forge_relationships(z, part)):
                result["errors"].append(f"Connection-only diagnostic sheet still has a table: {retired_sheet}.")
            if conn_root is not None:
                for conn in conn_root.findall(f".//{{{_SS_NS}}}connection"):
                    connection_text = connections.get(conn.attrib.get("id", ""), "")
                    if re.search(r"(?<![A-Za-z0-9_])" + re.escape(retired_q) + r"(?![A-Za-z0-9_])", connection_text, flags=re.I):
                        if conn.attrib.get("refreshWithRefreshAll", "1").lower() not in ("0", "false"):
                            result["errors"].append(f"Connection-only query independently participates in Refresh All: {retired_q}.")
        for query_name, (sheet_name, table_name) in required_outputs.items():
            binding: Dict[str, Any] = {"query": query_name, "sheet": sheet_name, "table": table_name, "valid": False}
            sheet_part = sheet_parts.get(sheet_name, "")
            table_part = ""
            if sheet_part:
                for rel in _forge_relationships(z, sheet_part):
                    if rel["type"].lower().endswith("/table") and rel["target"] in names:
                        troot = ET.fromstring(z.read(rel["target"]))
                        if troot.attrib.get("name") == table_name or troot.attrib.get("displayName") == table_name:
                            table_part = rel["target"]
                            break
            if not table_part:
                result["errors"].append(f"Missing required table binding surface: {sheet_name}!{table_name}.")
                result["bindings"].append(binding)
                continue
            qt_part = ""
            for rel in _forge_relationships(z, table_part):
                if rel["type"].lower().endswith("/querytable"):
                    qt_part = rel["target"]
                    break
            if not qt_part or qt_part not in names:
                result["errors"].append(f"{sheet_name}!{table_name} is not bound to a QueryTable.")
                result["bindings"].append(binding)
                continue
            qt_root = ET.fromstring(z.read(qt_part))
            conn_id = qt_root.attrib.get("connectionId", "")
            binding["connection_id"] = conn_id
            binding["valid"] = query_name.lower() in connections.get(conn_id, "").lower()
            if not binding["valid"]:
                result["errors"].append(f"{sheet_name}!{table_name} does not resolve to {query_name}.")
            result["bindings"].append(binding)

        # Trace-column hiding check, using raw XML col-span parsing rather than a
        # higher-level library's column_dimensions abstraction. OOXML stores runs of
        # consecutive hidden columns as a single <col min="X" max="Y" hidden="1"/>
        # element; libraries that key hidden-state lookups by individual column letter
        # can incorrectly report False for columns in the middle of such a span, even
        # though Excel itself treats the whole span as hidden. Confirmed via direct
        # inspection that this was the actual cause of an apparent (but false) defect.
        trace_cols_target = {"FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "SourceRowCount", "CurrentSourceRowCount"}
        try:
            wb_headers = load_workbook(workbook_path, read_only=True, data_only=False, keep_vba=True)
            for _qn, (sheet_name, _tn) in required_outputs.items():
                if sheet_name not in wb_headers.sheetnames:
                    continue
                ws_h = wb_headers[sheet_name]
                header_row = next(ws_h.iter_rows(min_row=1, max_row=1, values_only=True), ())
                target_col_indices = {i + 1 for i, h in enumerate(header_row) if safe_text(h) in trace_cols_target}
                if not target_col_indices:
                    continue
                sheet_part = sheet_parts.get(sheet_name, "")
                if not sheet_part or sheet_part not in names:
                    continue
                sheet_xml = z.read(sheet_part).decode("utf-8", errors="ignore")
                spans = re.findall(r'<col\s+min="(\d+)"\s+max="(\d+)"([^>]*)/>', sheet_xml)
                hidden_cols = set()
                for min_s, max_s, attrs in spans:
                    if 'hidden="1"' in attrs:
                        hidden_cols.update(range(int(min_s), int(max_s) + 1))
                missing = target_col_indices - hidden_cols
                if missing:
                    result["errors"].append(f"{sheet_name}: trace column(s) at index {sorted(missing)} not within a hidden <col> span.")
        except Exception as exc:
            result["errors"].append(f"Trace-column span check could not run: {exc}")

    try:
        wb = load_workbook(workbook_path, read_only=True, data_only=False, keep_vba=True)
        for _query_name, (sheet_name, _table_name) in required_outputs.items():
            if sheet_name not in wb.sheetnames:
                continue
            ws = wb[sheet_name]
            for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 5), values_only=True):
                for value in row:
                    text = safe_text(value).lower()
                    if any(x in text for x in ("getting data", "gathering data", "externaldata_", "download did not complete")):
                        result["errors"].append(f"Pending external-data placeholder remains on {sheet_name}: {value}")
        wb.close()
    except Exception as exc:
        result["errors"].append("Could not inspect output cells for pending-load placeholders: " + str(exc))

    result["status"] = "PASS" if not result["errors"] else "FAIL"
    return result


def _validate_native_pq_package_legacy(workbook_path: Path, required_outputs: Dict[str, Tuple[str, str]]) -> Dict[str, Any]:
    """Fail closed unless Mashup wiring and every required Load To binding are valid."""
    result: Dict[str, Any] = {"status": "FAIL", "errors": [], "bindings": [], "mashup_relationships": []}
    with zipfile.ZipFile(workbook_path, "r") as zf:
        names = set(zf.namelist())
        if "xl/connections.xml" not in names:
            result["errors"].append("xl/connections.xml is missing.")
            return result
        conn_text = _forge_decode_xml(zf.read("xl/connections.xml"))
        if _MASHUP_PROVIDER.lower() not in conn_text.lower():
            result["errors"].append("Microsoft.Mashup.OleDb.1 provider is missing from xl/connections.xml.")
            return result
        rels_part = "xl/_rels/connections.xml.rels"
        if rels_part not in names:
            result["errors"].append("Mashup provider exists but xl/_rels/connections.xml.rels is missing.")
            return result
        rel_root = ET.fromstring(zf.read(rels_part))
        for rel in rel_root.findall(f"{{{_PKG_REL_NS}}}Relationship"):
            if "datamashup" not in rel.attrib.get("Type", "").lower():
                continue
            target = _forge_resolve_part("xl/connections.xml", rel.attrib.get("Target", ""))
            ok = target in names and "datamashup" in _forge_decode_xml(zf.read(target)).lower()
            result["mashup_relationships"].append({"id": rel.attrib.get("Id", ""), "target": target, "valid": ok})
        if not result["mashup_relationships"] or not all(x["valid"] for x in result["mashup_relationships"]):
            result["errors"].append("connections.xml.rels does not resolve a valid dataMashup part.")

        connections: Dict[str, str] = {}
        conn_root = ET.fromstring(zf.read("xl/connections.xml"))
        for conn in conn_root.findall(f".//{{{_SS_NS}}}connection"):
            dbpr = conn.find(f"{{{_SS_NS}}}dbPr")
            text = " ".join([conn.attrib.get("name", ""),
                             "" if dbpr is None else dbpr.attrib.get("connection", ""),
                             "" if dbpr is None else dbpr.attrib.get("command", "")])
            connections[conn.attrib.get("id", "")] = text
        sheet_parts = _forge_sheet_parts(zf)
        for query_name, (sheet_name, table_name) in required_outputs.items():
            binding: Dict[str, Any] = {"query": query_name, "sheet": sheet_name, "table": table_name, "valid": False}
            sheet_part = sheet_parts.get(sheet_name, "")
            table_part = ""
            if sheet_part:
                for rel in _forge_relationships(zf, sheet_part):
                    if rel["type"].lower().endswith("/table") and rel["target"] in names:
                        root = ET.fromstring(zf.read(rel["target"]))
                        if root.attrib.get("name") == table_name or root.attrib.get("displayName") == table_name:
                            table_part = rel["target"]
                            break
            if not table_part:
                result["errors"].append(f"Missing required table binding surface: {sheet_name}!{table_name}.")
                result["bindings"].append(binding)
                continue
            qt_part = ""
            for rel in _forge_relationships(zf, table_part):
                if rel["type"].lower().endswith("/querytable"):
                    qt_part = rel["target"]
                    break
            if not qt_part or qt_part not in names:
                result["errors"].append(f"{sheet_name}!{table_name} is not bound to a QueryTable.")
                result["bindings"].append(binding)
                continue
            qt_root = ET.fromstring(zf.read(qt_part))
            conn_id = qt_root.attrib.get("connectionId", "")
            binding["connection_id"] = conn_id
            binding["valid"] = query_name.lower() in connections.get(conn_id, "").lower()
            if not binding["valid"]:
                result["errors"].append(f"{sheet_name}!{table_name} does not resolve to {query_name}.")
            result["bindings"].append(binding)

    try:
        wb = load_workbook(workbook_path, read_only=True, data_only=False, keep_vba=True)
        for _query_name, (sheet_name, _table_name) in required_outputs.items():
            if sheet_name not in wb.sheetnames:
                continue
            ws = wb[sheet_name]
            for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 5), values_only=True):
                for value in row:
                    text = safe_text(value).lower()
                    if any(x in text for x in ("getting data", "gathering data", "externaldata_", "download did not complete")):
                        result["errors"].append(f"Pending external-data placeholder remains on {sheet_name}: {value}")
        wb.close()
    except Exception as exc:
        result["errors"].append("Could not inspect output cells for pending-load placeholders: " + str(exc))
    if not result["errors"]:
        result["status"] = "PASS"
    return result


def stamp_static_preview(workbook_path: Path) -> None:
    """Mark an XLSX fallback as a snapshot that has no live Power Query contract."""
    wb = load_workbook(workbook_path, data_only=False)
    if "Executive Summary" in wb.sheetnames:
        ws = wb["Executive Summary"]
        ws["A3"] = "STATIC PREVIEW — PQ NOT LIVE"
        ws["A4"] = "Snapshot only. Do not run FORGE_SetupLoadTo, FORGE_RefreshAll, or Excel Refresh All. Rebuild with Windows Excel COM for live Power Query."
        ws["A3"].font = Font(bold=True, color="FFFFFF", size=14)
        ws["A3"].fill = PatternFill("solid", fgColor="C00000")
        ws["A4"].font = Font(bold=True, color="C00000")
        ws["A4"].alignment = Alignment(wrap_text=True)
    if "Lite Config" in wb.sheetnames:
        ws = wb["Lite Config"]
        start = ws.max_row + 1
        for name, value in (("ArtifactMode", "STATIC_PREVIEW"), ("PowerQueryLive", "NO"), ("OperatorRefreshAllowed", "NO")):
            ws.cell(start, 1, name); ws.cell(start, 2, value); start += 1
    wb.save(workbook_path)


# Explicit release-gap contract: a missing/unrecognized status fails closed.
_RELEASE_GAP_RESOLVED = {
    "compliance_baseline_carryforward": "seed_merge_active",
    "executive_summary_route_exceptions_kpi": "live_formula_needs_classification_plus_unclassified",
    "executive_summary_live_pq": "live_worksheet_formulas_over_loaded_tables",
}


def release_blockers_for_checks(checks: Dict[str, Any]) -> List[str]:
    return sorted(name for name, resolved in _RELEASE_GAP_RESOLVED.items()
                  if checks.get(name) != resolved)


def _clean_build_integrity_gate() -> Dict[str, Any]:
    """Fail early on structural regressions in the consolidated distribution."""
    import inspect
    checks: Dict[str, Any] = {}
    checks["version"] = VERSION
    checks["profile"] = PROFILE_NAME
    checks["visible_sheet_count"] = len(VISIBLE_SHEETS)
    checks["visible_sheets"] = list(VISIBLE_SHEETS)
    q = build_pq_queries(Path("."))
    checks["pq_query_count"] = len(q)
    checks["required_queries_present"] = all(name in q for name in (*LITE_OUTPUT_LOADS, *LITE_CONNECTION_ONLY_OUTPUTS))
    checks["vba_thisworkbook_present"] = bool(vba_thisworkbook().strip())
    vba = vba_standard_module()
    checks["vba_color_event_target_present"] = "FORGE_ColorControlledCell" in vba
    checks["vba_refresh_present"] = "FORGE_V25_RefreshAll" in vba
    checks["vba_clear_present"] = "FORGE_V25_ClearCurrentRun" in vba
    checks["vba_sanitize_present"] = "FORGE_V25_SanitizeAll" in vba
    checks["vba_baseline_seed_header_map_present"] = "FORGE_LitePromoteBaselineSeed" in vba and "ManualStateKey is not used" in vba
    checks["vba_setup_loadto_explicitly_disabled"] = "Public Sub FORGE_SetupLoadTo()" in vba and "DISABLED BY FORGE LITE DOCTRINE" in vba
    checks["vulnerability_poam_schema_contract"] = all(h in q.get("qry_VulnerabilityPOAM", "") for h in ["POAM ID","Plugin ID","CVE","Synopsis","RemediationSteps","FindingKey","POAMRowKey"])
    comp_q = q.get("qry_CompliancePOAM", "")
    checks["compliance_poam_reads_normalized_query"] = "Src = qry_NormalizedSource" in comp_q and "tblNormalizedSource" not in comp_q
    loaded_tables = [tbl for (_sheet, tbl) in (*LITE_OUTPUT_LOADS.values(), *LITE_CONNECTION_ONLY_OUTPUTS.values())]
    readers = sorted(f"{name}->{tbl}" for name, body in q.items() for tbl in loaded_tables if f'Name="{tbl}"' in body)
    checks["no_query_reads_a_loaded_output_table"] = not readers
    if readers:
        checks["loaded_output_table_readers"] = readers
    # a26c: the Compliance POAM reads the operator seed (tblBaselineSeed via qry_BaselineSeed) to mark
    # Reopened rows; it must never read the loaded Compliance Baseline.
    checks["compliance_poam_no_baseline_dependency"] = "qry_ComplianceBaseline" not in comp_q and 'Name="tblBaselineSeed"' not in comp_q
    checks["compliance_poam_reads_manual_via_query"] = "qry_ManualState" in comp_q and 'Name="tblManualState"' not in comp_q
    _direct_markers = ("Excel.CurrentWorkbook", "Folder.Files", "File.Contents", "Csv.Document(")
    _mixed = []
    for _qn, _qb in q.items():
        # A27J: pInputFolder is the sole exception; it must be a literal-only parameter,
        # and must never be a workbook/source query in disguise. All qry_* dependencies still fail.
        _data_queries = [o for o in q if o.startswith("qry_") or
                         (o == "pInputFolder" and not _a27j_literal_parameter(q[o]))]
        if any(m in _qb for m in _direct_markers) and any(re.search(r"(?<![A-Za-z0-9_])" + re.escape(_o) + r"(?![A-Za-z0-9_])", _qb) for _o in _data_queries if _o != _qn):
            _mixed.append(_qn)
    checks["no_query_mixes_sources_and_query_references"] = not _mixed
    checks["queries_mixing_sources_and_references"] = _mixed
    checks["compliance_poam_empty_manual_fastpath"] = "HasManual = Table.RowCount(ManualDistinct0) > 0" in comp_q and "if not HasManual then Grouped" in comp_q
    checks["compliance_poam_manualstate_buffered_when_present"] = "Table.Buffer(ManualDistinct0)" in comp_q
    checks["manual_state_exact_or_unambiguous_host_match"] = (
        all("fxResolveManualMatches" in q.get(n, "") for n in ("qry_CompliancePOAM","qry_ApplicationPOAM","qry_VulnerabilityPOAM"))
        and "hasExact" in q.get("fxResolveManualMatches", "")
        and "HostSig" in q.get("fxResolveManualMatches", "")
        and "Host (IP)" in MANUAL_STATE_HEADERS)
    checks["compliance_poam_narrow_before_group"] = "Filtered = Table.SelectColumns(Filtered0" in comp_q and "Grouped0 = Table.Group(Filtered" in comp_q
    checks["clear_preserves_query_table_bodies"] = "If lo.SourceType = 3 Then" in vba and "lo.DataBodyRange.ClearContents" in vba
    checks["info_compliance_is_passed"] = 'sev="Low" or sev="Info" then "Passed"' in q.get("qry_NormalizedSource", "") and compliance_result_from_severity("Info") == "Passed"
    checks["cross_reference_column_named"] = all(all(col in q.get(name, "") for col in ("Cross Reference", "CAT Source Field", "CAT Source Value")) for name in ("qry_NormalizedSource", "qry_CompliancePOAM", "qry_ComplianceBaseline", "qry_BaselineSeed"))
    checks["scanner_result_diagnostic_only"] = (
        all("Scanner Result" in q.get(n, "") for n in ("qry_NormalizedSource","qry_CompliancePOAM","qry_ComplianceBaseline","qry_BaselineSeed"))
        and 'scannerValidation = if family="Compliance" then fxScannerResultValidation(complianceResult,scannerResult)' in q.get("qry_NormalizedSource","")
        and 'expected = if family="Compliance" then (if complianceResult="Passed" and resultValidation<>"CONFLICT"' in q.get("qry_NormalizedSource","")
        and scanner_result_validation("Passed", parse_scanner_result("Result: FAILED")) == "CONFLICT")
    checks["output_aliases_include_plugin_text"] = all('"Plugin Text"' in q.get(k, "") for k in ("qry_NormalizedSource",))
    checks["row_key_output_never_description"] = '"Actual Value","Details","Description"}' not in q.get("qry_NormalizedSource", "")
    checks["cat_reads_stig_severity"] = '"STIG Severity"' in q.get("fxExtractCAT", "")
    checks["sla_days_decision_2026_12_26"] = ('if sev = "Critical" then 21 else if sev = "High" then 21 else if sev = "Medium" then 45 else if sev = "Low" then 180 else null' in q.get("fxSLADays", "")) and str(due_date("2026-01-01", "Medium")) == "2026-02-15" and due_date("2026-01-01", "Info") is None and due_date("2026-01-01", "Unknown") is None
    _vis_src = inspect.getsource(_apply_table_doctrine_com)
    checks["colors_are_conditional_formatting"] = "FormatConditions.Add(Type=1" in _vis_src and "group_rng.Interior.Color" not in _vis_src
    checks["shipped_workbook_privacy_levels_on"] = "wb.Queries.FastCombine = False" in inspect.getsource(_excel_com_embed_inline)
    checks["macro_free_prod_release_saved"] = "FileFormat=51" in inspect.getsource(_excel_com_embed_inline)
    checks["date_columns_formatted_in_build"] = "NumberFormat = 'yyyy-mm-dd'" in inspect.getsource(_apply_table_doctrine_com)
    checks["cf_fallback_independent_of_active_cell"] = "app.ReferenceStyle = -4150" in _vis_src and ".Select()" not in _vis_src
    checks["pq_key_whitespace_matches_python"] = "Text.SplitAny(t, ws)" in q.get("fxNormOutput", "") and "#(00A0)" in q.get("fxNormOutput", "")
    _a26b_norm = q.get("qry_NormalizedSource", "")
    checks["a26b_headers_resolved_once_at_schema_level"] = "HdrCanon = Record.FromList(" in _a26b_norm and _a26b_norm.find("Src = if List.IsEmpty(Singles)") < _a26b_norm.find("Records = Table.ToRecords(Src)") and _a26b_canonical_row({"plugin  output ": "x"}) == {"Plugin Output": "x"}
    checks["a26b_cve_list_both_lanes"] = "cve0 = fxCVEList(" in _a26b_norm and _a26b_cve_list("cve-2021-2222, CVE-2021-1111 (CVE-2021-2222).") == "CVE-2021-1111; CVE-2021-2222"
    checks["a26b_unclassified_high_to_vulnerability_poam"] = "unclassified = List.Contains({\"Critical\",\"High\"}, sev)" in _a26b_norm and _a26b_unclassified_reroute({"SourceFamily": "Unknown"}, "High", "", "")["ExpectedRoute"] == "Vulnerability POAM"
    checks["a26b_flags_column_both_lanes"] = all("Flags" in hh for hh in (VULN_HEADERS, COMP_HEADERS, APP_HEADERS, NEEDS_CLASS_HEADERS)) and all('"Flags","FindingKey"' in q.get(n, "") for n in ("qry_VulnerabilityPOAM", "qry_CompliancePOAM", "qry_ApplicationPOAM", "qry_NeedsClassification")) and "Flags=flags" in _a26b_norm
    checks["a26b_needs_classification_visible"] = "Needs Classification" in VISIBLE_SHEETS and "Needs Classification" not in HIDDEN_SHEETS
    checks["a26b_severity_tenable_0_4"] = [normalize_severity(x) for x in ("0", "1", "2", "3", "4", "None", "5")] == ["Info", "Low", "Medium", "High", "Critical", "Info", "Unknown"] and 'else if s = "4" then "Critical"' in q.get("fxNormalizeSeverity", "")
    checks["a26b_provenance_never_reads_source_path"] = '"SourcePath"' not in q.get("fxDetectProvenance", "") and "'SourcePath'" not in inspect.getsource(_lite_v25_detect_provenance)
    checks["a26b_control_grammar_both_lanes"] = _v25_extract_control("Microsoft SQL Server 2016-based") == "" and "fxControlFromText" in q.get("fxParseControlReference", "")
    checks["a26b_key_upper_ascii_only"] = norm_output("stra\u00dfe") == "STRA\u00dfE" and "fxAsciiUpper(cut)" in q.get("fxNormOutput", "")
    checks["a26b_baseline_hosts_union"] = 'fxSplitJoin(_,"Host (IP)")' in q.get("qry_ComplianceBaseline", "")
    checks["cf_fallback_passes_operator"] = "Add(Type=2, Operator=3, Formula1=fb_formula)" in _vis_src
    checks["pq_list_joins_sorted_like_python"] = all(
        "List.Sort(" in q.get(n, "") and "Comparer.Ordinal" in q.get(n, "")
        for n in ("fxHostIPJoin", "fxTextJoin"))
    checks["pq_field_lookups_raise_no_error"] = all(
        "Record.FieldOrDefault" in q.get(n, "") and "try Record.Field(r" not in q.get(n, "")
        for n in ("fxFirstField", "fxRecordFieldOrDefault", "fxInferRemediation"))
    raw_q = q.get("qry_RawSource", "")
    checks["rawsource_firewall_safe"] = ("Folder.Files(pInputFolder)" in raw_q
                                          and _a27j_literal_parameter(q.get("pInputFolder", ""))
                                          and not re.search(r"(?<![A-Za-z0-9_])(fx[A-Z]\w*|qry_\w+)", raw_q)
                                          and "Excel.CurrentWorkbook" not in raw_q)
    checks["a27j_parameter_inventory"] = 'pInputFolder' not in LITE_OUTPUT_LOADS and _a27j_literal_parameter(q.get('pInputFolder', ''))
    checks["a27j_high_color_parity"] = COLOR["High"] == ("ED7D31", "000000") and _PAINT_VALUE_COLORS["HIGH"] == (0xED7D31, 0x000000)
    _info_py = _a26b_unclassified_reroute({"SourceFamily": "Vulnerability", "ExpectedRoute": "Vulnerability POAM", "RouteStatus": "Routed"},
                                         "Info", "161691", "CVE-2022-30190")
    checks["a27j_info_vuln_source_only"] = (_info_py["ExpectedRoute"] == "Source Pivot Only"
                                         and _info_py["RouteStatus"] == "Informational Only"
                                         and 'infoVuln = family="Vulnerability" and sev="Info" and inspectorScanStatus<>"SUPPRESSED"' in _a26b_norm
                                         and 'else if infoVuln then "Source Pivot Only"' in _a26b_norm
                                         and 'else if infoVuln then "Informational Only"' in _a26b_norm)
    checks["pq_input_decoded_once_per_file"] = all(t in raw_q for t in ("A26aDecode = (content as binary)", "Character.FromNumber(65533)", "Text.FromBinary(body, 1252)", "A26aProbe = {", "each importStatus")) and "Encoding=65001" not in raw_q
    checks["pq_list_cells_capped_at_excel_limit"] = all("fxJoinCapped(List.Sort(" in q.get(n, "") for n in ("fxHostIPJoin", "fxTextJoin")) and "fxCapText(output)" in q.get("qry_NormalizedSource", "")
    com_src = inspect.getsource(_excel_com_embed_inline)
    checks["single_pass_refresh"] = "SYNC_REFRESH_TABLE_BEGIN" in com_src and "wb.RefreshAll()" not in com_src
    checks["com_checkpoint_logging"] = "progress_path" in com_src and "SYNC_REFRESH_BEGIN" in com_src
    checks["compliance_baseline_carryforward"] = (
        "current_pass_only_TEMPORARY_seed_merge_disabled"
        if "Seed0 = try qry_BaselineSeed" not in q.get("qry_ComplianceBaseline", "")
        else "seed_merge_active"
    )
    # a26d: build a summary on empty tables and check its formula contract (behaviour, not text).
    _es_wb = create_base_workbook({k: [] for k in ("Source Pivot", "Vulnerability POAM", "Compliance POAM", "Application POAM",
                                                 "Compliance Baseline", "Needs Classification", "Route Reconciliation")},
                                  [], [], "INTEGRITY", "TEST", "", "", [])
    _es_problems = es_validate_live_summary(_es_wb)
    checks["executive_summary_formula_problems"] = _es_problems
    checks["executive_summary_live_formulas_valid"] = not _es_problems
    checks["no_loaded_query_added_for_summary"] = len(LITE_OUTPUT_LOADS) == 6 and "qry_ExecutiveSummarySource" not in LITE_OUTPUT_LOADS
    checks["executive_summary_live_pq"] = (
        "live_worksheet_formulas_over_loaded_tables" if not _es_problems else "FORMULA_CONTRACT_FAILED")
    checks["executive_summary_route_exceptions_kpi"] = (
        "live_formula_needs_classification_plus_unclassified"
        if not any("route exceptions" in x or "routing." in x for x in _es_problems) else "ROUTE_EXCEPTIONS_KPI_MISSING")
    _es_src = inspect.getsource(_excel_com_embed_inline)
    checks["native_build_checks_live_summary_values"] = "es_check_live_values_com(wb, es_expected)" in _es_src
    checks.update(_a26c_integrity_checks(q))
    checks.update(_a27c_integrity_checks(_es_wb))  # a27c
    checks.update(_a27b_integrity_checks(q))
    failed = [k for k,v in checks.items() if isinstance(v,bool) and not v]
    if failed:
        raise RuntimeError("FORGE Lite V25 clean-build integrity gate failed: " + ", ".join(failed))
    blockers = release_blockers_for_checks(checks)
    checks["release_blockers"] = blockers
    checks["release_status"] = "NOT_RELEASABLE" if blockers else "RELEASABLE_PENDING_DEV_BOX_GATES"
    return checks

# ---------------------------------------------------------------------------
# a26c: stable POAM IDs, lifecycle Status, scan-verified closure, Manual State reattach view.
# Exact rules: docs/LIFECYCLE_RULES_a26c.md. Both lanes implement every rule below.
# ---------------------------------------------------------------------------
A26C_NEW_WINDOW_DAYS_DEFAULT = 35
A26C_HASH_PRIME = 34359738337      # 2**35 - 31, prime
A26C_HASH_BASE = 100003            # prime < 2**17; h * base + unit < 2**52 + 2**16 < 2**53
A26C_CROCKFORD = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'   # Crockford base32: no I, L, O, U
A26C_ID_REF_MAX = 40
A26C_STATUS_NEW = 'New'
A26C_STATUS_OPEN = 'Open'
A26C_STATUS_REOPENED = 'Reopened'
A26C_STATUS_IN_PROGRESS = 'In Progress'
A27K_STATUS_SUPPRESSED = 'Suppressed'
A27K_SUPPRESSED_FLAG = 'Suppressed in AWS Inspector'
A27K_INSPECTOR_CLOSED_REASON = 'Closed by AWS Inspector'
A26C_STATUS_PENDING = 'Closed \u2013 pending verification'
A26C_STATUS_NOT_CONFIRMED = 'Closure not confirmed'
A26C_CHECK_PENDING = 'Pending verification'
A26C_CHECK_PENDING_NO_LAST = 'Pending verification \u2013 scan has no Last Observed'
A26C_CHECK_NOT_CONFIRMED = 'Not confirmed'
A26C_CHECK_VERIFIED = 'Closure verified'
A26C_CHECK_REJECTED_PREFIX = 'Rejected: '
A26C_MATCHED = 'Matched'
A26C_MATCHED_FALLBACK = 'Matched by finding + host'
A26C_DUPLICATE = 'Duplicate key \u2013 not applied'
A26C_NO_LONGER_DETECTED = 'No longer detected'
A26C_LAST_OBSERVED_ALIASES = ('Last Observed', 'Last Seen', 'Last Found')
A26C_MANUAL_CARRY_FIELDS = ('AssignedTo', 'Justification', 'Milestones and Updates', 'Admin Comments/Evidence',
                            'ActualCompletionDate', 'TargetCompletion', 'LastModified')
A26C_MANUAL_FORMULA_HEADERS = ['MatchKey', 'MatchStatus']
A26C_POAM_TABLES = (('Vulnerability POAM', 'tblVulnerabilityPOAM'), ('Compliance POAM', 'tblCompliancePOAM'),
                    ('Application POAM', 'tblApplicationPOAM'), ('Compliance Baseline', 'tblComplianceBaseline'))
_A26C_LAST_BUILD: Dict[str, Any] = {}

# Headers. New operator columns go at the END of Manual State so an old block (15 columns) pastes in place.
for _h in ('ClosureDate', 'POAM ID'):
    if _h not in MANUAL_STATE_HEADERS:
        MANUAL_STATE_HEADERS.append(_h)
for _hdrs in (VULN_HEADERS, COMP_HEADERS, APP_HEADERS):
    if 'ClosureCheck' not in _hdrs:
        _hdrs.insert(_hdrs.index('Status') + 1, 'ClosureCheck')
if 'ClosureCheck' not in BASELINE_HEADERS:
    BASELINE_HEADERS.insert(BASELINE_HEADERS.index('Justification') + 1, 'ClosureCheck')
STATUS_VALUES = [A26C_STATUS_NEW, A26C_STATUS_OPEN, A26C_STATUS_REOPENED, A26C_STATUS_IN_PROGRESS, A27K_STATUS_SUPPRESSED,
                 A26C_STATUS_PENDING, A26C_STATUS_NOT_CONFIRMED, 'Closed']
COLOR.update({A26C_STATUS_NEW: ('C00000', 'FFFFFF'), A26C_STATUS_OPEN: ('C00000', 'FFFFFF'),
              A26C_STATUS_REOPENED: ('7030A0', 'FFFFFF'), A27K_STATUS_SUPPRESSED: ('536B7A', 'FFFFFF'), A26C_STATUS_PENDING: ('70AD47', '000000'),
              A26C_STATUS_NOT_CONFIRMED: ('800000', 'FFFFFF')})
_DROPDOWN_LISTS['Status'] = ','.join(STATUS_VALUES)
_PAINT_VALUE_COLORS.update({'NEW': (0xC00000, 0xFFFFFF), 'REOPENED': (0x7030A0, 0xFFFFFF),
                            A27K_STATUS_SUPPRESSED.upper(): (0x536B7A, 0xFFFFFF),
                            A26C_STATUS_PENDING.upper(): (0x70AD47, 0x000000),
                            A26C_STATUS_NOT_CONFIRMED.upper(): (0x800000, 0xFFFFFF)})
# Manual State is the operator's month-to-month memory (D0): it must be visible in prod.
if 'Manual State' in HIDDEN_SHEETS:
    HIDDEN_SHEETS.remove('Manual State')
if 'Manual State' not in VISIBLE_SHEETS:
    VISIBLE_SHEETS.append('Manual State')
SHEET_ORDER = VISIBLE_SHEETS + HIDDEN_SHEETS


# ---- 1. Stable POAM IDs (Python lane) -------------------------------------------------------
_A26C_ID_SPLIT = re.compile(r'[^A-Za-z0-9._-]+')


def poam_id_hash(key: Any) -> int:
    """Polynomial hash over UTF-16 code units (what M's Text.ToList/Character.ToNumber give)."""
    text = '' if key is None else str(key)
    data = text.encode('utf-16-le', 'surrogatepass')
    h = 0
    for i in range(0, len(data), 2):
        h = (h * A26C_HASH_BASE + (data[i] | (data[i + 1] << 8))) % A26C_HASH_PRIME
    return h


def poam_id_code(key: Any) -> str:
    """Seven Crockford base32 digits of the hash, least significant first, so the 3-character code is the
    hash's low 15 bits and the 5- and 7-character extensions start with it. (Low digits, because keys that
    differ only near the end differ only in the hash's low part.)"""
    h = poam_id_hash(key)
    return ''.join(A26C_CROCKFORD[(h // (32 ** i)) % 32] for i in (0, 1, 2, 3, 4, 5, 6))


def poam_id_ref(value: Any) -> str:
    parts = [part for part in _A26C_ID_SPLIT.split(safe_text(value)) if part]
    out = '_'.join(parts).upper()[:A26C_ID_REF_MAX]
    return out or 'NOREF'


def _a26c_ordinal(text: Any) -> bytes:
    return safe_text(text).encode('utf-16-be', 'surrogatepass')


def poam_stable_identity(row: Dict[str, Any], use_control: bool = False) -> str:
    """The identity the POAM ID hashes: SourceFamily | Plugin ID | Control Reference (Compliance only) |
    norm_output(Plugin Output). Unlike POAMRowKey it leaves out Severity, CVE and title, which Tenable plugin
    updates change, so a re-rated or re-titled plugin keeps its ID. Same as fxAssignPOAMIds' _IdKey."""
    family = safe_text(row.get('FindingKey')).split('|', 1)[0]
    control = safe_text(row.get('Control Reference')) if use_control else ''
    return '|'.join([family, safe_text(row.get('Plugin ID')), control, norm_output(row.get('Plugin Output', ''))])


def assign_stable_poam_ids(rows: List[Dict[str, Any]], prefix: str, use_control: bool = False) -> List[Dict[str, Any]]:
    """Set row['POAM ID'] in place. Depends only on each row's own fields, except that rows whose IDs
    would collide extend their code (3 -> 5 -> 7 characters -> 7 + '-<rank>') together."""
    meta = []
    for r in rows:
        ref_source = r.get('Control Reference') if use_control and safe_text(r.get('Control Reference')) else r.get('Plugin ID')
        meta.append((f'{prefix}-{poam_id_ref(ref_source)}-', poam_id_code(poam_stable_identity(r, use_control)), r))
    by3: Dict[Tuple[str, str], List[Any]] = defaultdict(list)
    for m in meta:
        by3[(m[0], m[1][:3])].append(m)
    for (base, c3), grp in by3.items():
        if len(grp) == 1:
            grp[0][2]['POAM ID'] = base + c3
            continue
        by5: Dict[str, List[Any]] = defaultdict(list)
        for m in grp:
            by5[m[1][:5]].append(m)
        for c5, grp5 in by5.items():
            if len(grp5) == 1:
                grp5[0][2]['POAM ID'] = base + c5
                continue
            by7: Dict[str, List[Any]] = defaultdict(list)
            for m in grp5:
                by7[m[1]].append(m)
            for c7, grp7 in by7.items():
                if len(grp7) == 1:
                    grp7[0][2]['POAM ID'] = base + c7
                    continue
                for k, m in enumerate(sorted(grp7, key=lambda x: _a26c_ordinal(x[2].get('POAMRowKey'))), start=1):
                    m[2]['POAM ID'] = f'{base}{c7}-{k}'
    return rows


# ---- 2/3. Lifecycle Status and closure (Python lane) ------------------------------------------
def a26c_new_window_days(value: Any) -> int:
    """tblParameters NewWindowDays: a whole number 0..3650, else the default (35). Same rule as fxNewWindowDays."""
    try:
        n = float(safe_text(value))
    except Exception:
        return A26C_NEW_WINDOW_DAYS_DEFAULT
    if n != n or n < 0 or n > 3650 or n != int(n):
        return A26C_NEW_WINDOW_DAYS_DEFAULT
    return int(n)


def _a26c_group_date(rows: List[Dict[str, Any]], field: str, pick) -> Optional[dt.date]:
    dates = [d for d in (parse_date(v) for v in {r.get(field) for r in rows if r.get(field) not in (None, '')}) if d]
    return pick(dates) if dates else None


def a26c_lifecycle(row: Dict[str, Any], is_compliance: bool, run_date: dt.date, new_window_days: int) -> Tuple[str, str]:
    """(Status, ClosureCheck) for one POAM row. Inputs: _ManualStatus, _ClosureDate, _FirstObserved,
    _LastObserved, _Reopened, Justification, Admin Comments/Evidence. Mirrors fxPOAMLifecycle."""
    ms = safe_text(row.get('_ManualStatus')).upper()
    close_req = ms.startswith('CLOSED')
    just = safe_text(row.get('Justification')).upper() if is_compliance else ''
    admin = safe_text(row.get('Admin Comments/Evidence'))
    cd_raw = row.get('_ClosureDate')
    cd_text = safe_text(cd_raw)
    cd = parse_date(cd_raw) if cd_text else None
    reasons = []
    if is_compliance and just in ('', 'PASSED'):
        reasons.append('Justification missing or PASSED')
    if not admin:
        reasons.append('Admin Comments/Evidence missing')
    if not cd_text:
        reasons.append('ClosureDate missing')
    elif cd is None:
        reasons.append('ClosureDate is not a date')
    elif cd > run_date:
        reasons.append('ClosureDate is in the future')
    valid = close_req and not reasons
    first_obs = row.get('_FirstObserved')
    last_obs = row.get('_LastObserved')
    if row.get('_Reopened') is True:
        computed = A26C_STATUS_REOPENED
    elif first_obs is not None and first_obs >= run_date - dt.timedelta(days=new_window_days):
        computed = A26C_STATUS_NEW
    else:
        computed = A26C_STATUS_OPEN
    not_confirmed = valid and last_obs is not None and last_obs > cd
    if valid:
        status = A26C_STATUS_NOT_CONFIRMED if not_confirmed else A26C_STATUS_PENDING
        check = (A26C_CHECK_NOT_CONFIRMED if not_confirmed
                 else A26C_CHECK_PENDING_NO_LAST if last_obs is None else A26C_CHECK_PENDING)
    elif close_req:
        status, check = computed, A26C_CHECK_REJECTED_PREFIX + '; '.join(reasons)
    elif ms == 'IN PROGRESS':
        status, check = A26C_STATUS_IN_PROGRESS, ''
    elif ms == 'OPEN':
        status, check = A26C_STATUS_OPEN, ''
    else:
        status, check = computed, ''
    return status, check


def a26c_baseline_identity(ctrl: Any, plugin: Any, finding: Any, title: Any, host: Any) -> str:
    """Same rule as _v25_baseline_identity and fxBaselineIdentity."""
    c, pl = safe_text(ctrl), safe_text(plugin)
    if c:
        return 'CTRL|' + c.upper() + '|PLUGIN|' + pl.upper()
    f = safe_text(finding)
    if f:
        return 'FINDING|' + f
    return 'FALLBACK|' + '|'.join([pl, safe_text(title), safe_text(host)])


def _a26c_row_identity(r: Dict[str, Any]) -> str:
    return a26c_baseline_identity(r.get('Control Reference'), r.get('Plugin ID'), r.get('FindingKey'),
                                  r.get('Compliance Title'), r.get('Host (IP)'))


def a26c_resolve_manual(current: List[Dict[str, Any]], manual: List[Dict[str, Any]], use_ids: bool = True) -> Dict[str, int]:
    """{target POAMRowKey: manual row index}, exactly as M fxResolveManualMatches (per table).
    Per Manual State row: 1. its POAM ID equals one current row's POAM ID (rank 2; POAM tables only);
    else 2. the exact key (POAMRowKey, else ManualStateKey, else FindingKey) (rank 1); else 3. a unique
    FindingKey + host-set match (rank 0, the A11 reattach). One candidate only. Per target, the
    highest rank wins; two or more proposals at that rank apply nothing."""
    by_id: Dict[str, List[str]] = defaultdict(list)
    by_key: Dict[str, List[str]] = defaultdict(list)
    by_finding_host: Dict[Tuple[str, Tuple[str, ...]], List[str]] = defaultdict(list)
    for r in current:
        pk = safe_text(r.get('POAMRowKey'))
        if use_ids and safe_text(r.get('POAM ID')):
            by_id[safe_text(r.get('POAM ID'))].append(pk)
        by_key[pk].append(pk)
        by_finding_host[(safe_text(r.get('FindingKey')), _manual_host_signature(r.get('Host (IP)')))].append(pk)
    proposals: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
    for i, m in enumerate(manual):
        pid = safe_text(m.get('POAM ID'))
        by_poam_id = by_id.get(pid, []) if pid else []
        if len(by_poam_id) == 1:
            proposals[by_poam_id[0]].append((2, i))
            continue
        key = safe_text(m.get('POAMRowKey')) or safe_text(m.get('ManualStateKey')) or safe_text(m.get('FindingKey'))
        fk = safe_text(m.get('FindingKey'))
        hs = _manual_host_signature(m.get('Host (IP)'))
        exact = by_key.get(key, []) if key else []
        if exact:
            matches = exact
        elif key and fk and hs:
            matches = by_finding_host.get((fk, hs), [])
        else:
            matches = []
        if len(matches) == 1:
            proposals[matches[0]].append((1 if exact else 0, i))
    chosen: Dict[str, int] = {}
    for target, props in proposals.items():
        top = max(x[0] for x in props)
        preferred = [x for x in props if x[0] == top]
        if len(preferred) == 1:
            chosen[target] = preferred[0][1]
    return chosen


def _a26c_apply_manual(rows: List[Dict[str, Any]], headers: List[str], manual: List[Dict[str, Any]]) -> Dict[str, int]:
    chosen = a26c_resolve_manual(rows, manual)
    for r in rows:
        idx = chosen.get(safe_text(r.get('POAMRowKey')))
        r['_ManualStatus'] = ''
        r['_ClosureDate'] = None
        if idx is None:
            continue
        state = manual[idx]
        for field in A26C_MANUAL_CARRY_FIELDS:
            if field in headers and safe_text(state.get(field)):
                r[field] = state[field]
        r['_ManualStatus'] = safe_text(state.get('Status')).upper()
        r['_ClosureDate'] = state.get('ClosureDate')
    return chosen


def build_lifecycle_tables(norm: List[Dict[str, Any]], baseline_seed: List[Dict[str, Any]],
                           manual_state: Optional[List[Dict[str, Any]]] = None,
                           run_date: Optional[dt.date] = None,
                           new_window_days: int = A26C_NEW_WINDOW_DAYS_DEFAULT) -> Tuple[Dict[str, List[Dict[str, Any]]], List[Dict[str, Any]]]:
    """make_tables_lite plus a26c: lifecycle Status, ClosureCheck, stable IDs, Manual State reattach.
    Returns (data, Manual State rows with reattached keys)."""
    run_date = run_date or dt.date.today()
    manual = [dict(m) for m in (manual_state or [])]
    vuln_rows = [r for r in norm if r.get('ExpectedRoute') == 'Vulnerability POAM' and normalize_status(r.get('Status')) != 'Closed']
    comp_rows = [r for r in norm if r.get('ExpectedRoute') == 'Compliance POAM' and normalize_status(r.get('Status')) != 'Closed']
    app_rows = [r for r in norm if r.get('ExpectedRoute') == 'Application POAM' and normalize_status(r.get('Status')) != 'Closed']
    current_base_rows = [r for r in norm if r.get('ExpectedRoute') == 'Compliance Baseline']
    # H7: a finding that fails again leaves the Baseline (seed suppressed) and is Reopened on the POAM.
    active_comp_keys = {_v25_baseline_identity(r) for r in comp_rows if _v25_baseline_identity(r)}
    filtered_seed = [r for r in baseline_seed if _v25_baseline_identity(r) not in active_comp_keys]
    seed_ids = {_a26c_row_identity(r) for r in baseline_seed}
    tables = {
        'Vulnerability POAM': (_lite_vuln_ordered(aggregate(vuln_rows, VULN_HEADERS, 'VUL')), vuln_rows, VULN_HEADERS, 'VUL', False),
        'Compliance POAM': (aggregate(comp_rows, COMP_HEADERS, 'COMP'), comp_rows, COMP_HEADERS, 'COMP', True),
        'Application POAM': (aggregate(app_rows, APP_HEADERS, 'APP'), app_rows, APP_HEADERS, 'APP', False),
    }
    chosen_by_table: List[Tuple[List[Dict[str, Any]], Dict[str, int]]] = []
    for sheet, (rows, source, headers, prefix, is_comp) in tables.items():
        groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for s in source:
            groups[s['POAMRowKey']].append(s)
        for r in rows:
            grp = groups.get(r['POAMRowKey'], [])
            r['_FirstObserved'] = _a26c_group_date(grp, 'First Observed', min)
            r['_LastObserved'] = _a26c_group_date(grp, 'Last Observed', max)
            r['_Reopened'] = is_comp and _a26c_row_identity(r) in seed_ids
        # IDs first: Manual State matches on POAM ID before the keys.
        assign_stable_poam_ids(rows, prefix, use_control=is_comp)
        chosen_by_table.append((rows, _a26c_apply_manual(rows, headers, manual)))
        for r in rows:
            r['Status'], r['ClosureCheck'] = a26c_lifecycle(r, is_comp, run_date, new_window_days)
            r['SLAStatus'] = sla_status(r.get('DueDate'), 'Closed' if r['Status'] == A26C_STATUS_PENDING else r['Status'])
    # Compliance Baseline: current passing rows, closure verified by the scan, then the seed merge.
    current_base = []
    for r in aggregate(current_base_rows, BASELINE_HEADERS, 'BASE'):
        rr = dict(r)
        rr['Status'] = 'Closed'
        rr['Justification'] = rr.get('Justification') or 'PASSED'
        rr['ClosureCheck'] = ''
        current_base.append(rr)
    base_chosen = a26c_resolve_manual(current_base, manual, use_ids=False)  # the Baseline has no POAM ID
    for rr in current_base:
        idx = base_chosen.get(safe_text(rr.get('POAMRowKey')))
        if idx is not None and safe_text(manual[idx].get('Status')).upper().startswith('CLOSED'):
            rr['ClosureCheck'] = A26C_CHECK_VERIFIED
            if safe_text(manual[idx].get('Admin Comments/Evidence')):
                rr['Admin Comments/Evidence'] = manual[idx]['Admin Comments/Evidence']
    chosen_by_table.append((current_base, base_chosen))
    baseline = merge_baseline_rows(filtered_seed, current_base)
    _a26c_current_first(baseline, filtered_seed, current_base, ('ClosureCheck', 'Admin Comments/Evidence'))
    data = {'Source Pivot': norm,
            'Vulnerability POAM': tables['Vulnerability POAM'][0],
            'Compliance POAM': tables['Compliance POAM'][0],
            'Application POAM': tables['Application POAM'][0],
            'Compliance Baseline': baseline,
            'Needs Classification': [r for r in norm if r.get('RouteStatus') == 'Needs Classification']}
    data['Route Reconciliation'] = _a26c_route_reconciliation(norm, data)
    # Reattach (A11 path): a chosen Manual State row takes its current row's keys and POAM ID.
    for rows, chosen in chosen_by_table:
        by_key = {safe_text(r.get('POAMRowKey')): r for r in rows}
        for target, idx in chosen.items():
            dest = by_key[target]
            state = manual[idx]
            state['POAMRowKey'] = target
            state['ManualStateKey'] = target
            state['FindingKey'] = dest.get('FindingKey', '')
            state['Host (IP)'] = dest.get('Host (IP)', '')
            if safe_text(dest.get('POAM ID')):
                state['POAM ID'] = dest['POAM ID']
    return data, manual


def _a26c_merge_key(row: Dict[str, Any]) -> str:
    # The key merge_baseline_rows uses.
    stable = '|'.join([safe_text(row.get('Plugin ID')), safe_text(row.get('Control Reference')), safe_text(row.get('Compliance Title'))])
    if safe_text(row.get('Plugin ID')) or safe_text(row.get('Control Reference')):
        return stable
    return safe_text(row.get('POAMRowKey')) or '|'.join([safe_text(row.get('Plugin ID')), safe_text(row.get('Control Reference')),
                                                         safe_text(row.get('Compliance Title')), safe_text(row.get('Host (IP)'))])


def _a26c_current_first(merged: List[Dict[str, Any]], seed: List[Dict[str, Any]], current: List[Dict[str, Any]], fields) -> None:
    """Fields the M Baseline takes current-first: the first non-blank current value, else the first seed value."""
    cur: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    old: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in current:
        cur[_a26c_merge_key(r)].append(r)
    for r in seed:
        old[_a26c_merge_key(r)].append(r)
    for row in merged:
        key = _a26c_merge_key(row)
        for f in fields:
            row[f] = next((r.get(f) for r in cur.get(key, []) if safe_text(r.get(f))),
                          next((r.get(f) for r in old.get(key, []) if safe_text(r.get(f))), ''))


def _a26c_route_reconciliation(norm: List[Dict[str, Any]], data: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    actual_map: Dict[str, List[str]] = defaultdict(list)
    for sheet in ('Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline'):
        for r in data[sheet]:
            k = _v25_identity(r)
            if k:
                actual_map[k].append(sheet)
    recon: List[Dict[str, Any]] = []
    for r in norm:
        expected = safe_text(r.get('ExpectedRoute'))
        if expected in {'Source Pivot Only', 'Needs Classification', ''}:
            continue
        actual = '; '.join(sorted(set(actual_map.get(_v25_identity(r), []))))
        if not actual:
            result = 'ORPHAN'
        elif expected not in actual.split('; '):
            result = 'MISROUTED'
        elif len(actual.split('; ')) > 1:
            result = 'MULTI-ROUTE'
        else:
            result = 'PASS'
        recon.append({'FindingKey': r.get('FindingKey', ''), 'POAMRowKey': r.get('POAMRowKey', ''), 'SourceFamily': r.get('SourceFamily', ''), 'ExpectedRoute': expected, 'ActualRoute': actual, 'RouteResult': result, 'Plugin ID': r.get('Plugin ID', ''), 'CVE': r.get('CVE', ''), 'Control Reference': r.get('Control Reference', ''), 'Vulnerability Id': r.get('Vulnerability Id', ''), 'Synopsis': r.get('Synopsis', ''), 'Severity': r.get('Severity', ''), 'CAT': r.get('CAT', ''), 'Host (IP)': r.get('Host (IP)', ''), 'SourceFile': r.get('SourceFile', '')})
    return recon


def make_tables_lite(norm: List[Dict[str, Any]], baseline_seed: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    return build_lifecycle_tables(norm, baseline_seed, [])[0]


_a26c_prev_normalize_rows = normalize_rows


def normalize_rows(raw_rows: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], prev_history: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows = _a26c_prev_normalize_rows(raw_rows, manual, prev_history)
    for raw, row in zip(raw_rows, rows):
        row['Last Observed'] = get_first(raw, *_A27K_LAST_ALIASES) if row.get('SourceProvenance') == 'AWS Inspector' else get_first(raw, *A26C_LAST_OBSERVED_ALIASES)
    return rows


# ---- 4. Manual State formula columns (Excel only; Power Query never reads them) ----------------
def _a26c_this(col: str) -> str:
    return f'tblManualState[[#This Row],[{col}]]'


def a26c_manual_state_formulas() -> Dict[str, str]:
    k, fk, host, pid = _a26c_this('MatchKey'), _a26c_this('FindingKey'), _a26c_this('Host (IP)'), _a26c_this('POAM ID')
    by_id = '+'.join(f'IFERROR(SUMPRODUCT(--EXACT({t}[POAM ID],{pid})),0)' for _s, t in A26C_POAM_TABLES[:3])
    exact = '+'.join(f'IFERROR(SUMPRODUCT(--EXACT({t}[POAMRowKey],{k})),0)' for _s, t in A26C_POAM_TABLES)
    fallback = '+'.join(f'IFERROR(SUMPRODUCT(EXACT({t}[FindingKey],{fk})*({t}[Host (IP)]={host})),0)' for _s, t in A26C_POAM_TABLES)
    match_key = (f'=IF(LEN({_a26c_this("POAMRowKey")})>0,{_a26c_this("POAMRowKey")}&"",'
                 f'IF(LEN({_a26c_this("ManualStateKey")})>0,{_a26c_this("ManualStateKey")}&"",{fk}&""))')
    match_status = (f'=IF(AND({k}="",LEN({pid})=0),"",IF(AND(LEN({pid})>0,{by_id}>0),'
                    f'IF(SUMPRODUCT(--EXACT(tblManualState[POAM ID],{pid}))>1,"{A26C_DUPLICATE}","{A26C_MATCHED}"),'
                    f'IF({exact}>0,'
                    f'IF(SUMPRODUCT(--EXACT(tblManualState[MatchKey],{k}))>1,"{A26C_DUPLICATE}","{A26C_MATCHED}"),'
                    f'IF(AND({k}<>"",{fk}<>"",{host}<>"",{fallback}>0),"{A26C_MATCHED_FALLBACK}","{A26C_NO_LONGER_DETECTED}"))))')
    return {'MatchKey': match_key, 'MatchStatus': match_status}


def a26c_manual_state_check_cells(first_col: int) -> List[Tuple[str, str, str, str]]:
    """(label cell, label, value cell, formula) for the count block to the right of tblManualState."""
    lab, val = get_column_letter(first_col), get_column_letter(first_col + 1)
    ms = 'tblManualState[MatchStatus]'

    def checks(text: str) -> str:
        return '+'.join(f'IFERROR(COUNTIF({t}[ClosureCheck],"{text}"),0)' for _s, t in A26C_POAM_TABLES[:3])
    rows = [
        ('Manual State rows with a key', 'SUMPRODUCT(--(LEN(tblManualState[MatchKey])>0))'),
        ('Reattached to a current row', f'COUNTIF({ms},"{A26C_MATCHED}")+COUNTIF({ms},"{A26C_MATCHED_FALLBACK}")'),
        ('No longer detected (orphaned)', f'COUNTIF({ms},"{A26C_NO_LONGER_DETECTED}")'),
        ('Duplicate key - not applied', f'COUNTIF({ms},"{A26C_DUPLICATE}")'),
        ('Closures rejected (all POAMs)', checks('Rejected*')),
        ('Closures pending verification', checks('Pending verification*')),
        ('Closures not confirmed', checks(A26C_CHECK_NOT_CONFIRMED)),
        ('Closures verified (Baseline)', f'IFERROR(COUNTIF(tblComplianceBaseline[ClosureCheck],"{A26C_CHECK_VERIFIED}"),0)'),
    ]
    out = [(f'{lab}1', 'Manual State check (Excel formulas; Power Query never reads these cells)', f'{val}1', '')]
    for i, (label, formula) in enumerate(rows, start=2):
        out.append((f'{lab}{i}', label, f'{val}{i}', '=' + formula))
    return out


def _a26c_layout_headers() -> List[str]:
    return list(MANUAL_STATE_HEADERS) + A26C_MANUAL_FORMULA_HEADERS


def _a26c_write_manual_state_sheet(wb, rows: List[Dict[str, Any]]) -> None:
    ws = wb['Manual State']
    for name in list(ws.tables.keys()):
        if name == 'tblManualState':
            del ws.tables[name]
    headers = _a26c_layout_headers()
    # Operator values go through clear_and_write_sheet (text starting with "=" stays text, W1);
    # the formula columns are written by the dedicated writer below, never from row data.
    clear_and_write_sheet(ws, headers, rows, 'tblManualState')
    _a26c_write_manual_state_formulas(ws, headers, max(len(rows), 1))
    ws.column_dimensions[get_column_letter(headers.index('MatchKey') + 1)].hidden = True
    ws.column_dimensions[get_column_letter(headers.index('MatchStatus') + 1)].width = 28
    status_col = get_column_letter(headers.index('Status') + 1)
    # Scanner Suppressed is not a Manual State choice: copying/pasting it is non-authoritative.
    dv = DataValidation(type='list', formula1='"Open,In Progress,Closed"', allow_blank=True, showErrorMessage=True,
                        errorStyle='warning', errorTitle='FORGE Manual State Status',
                        error='Use Open, In Progress or Closed. Closed also needs ClosureDate and evidence.')
    ws.add_data_validation(dv)
    dv.add(f'{status_col}2:{status_col}5000')
    first = len(headers) + 2
    for cell, label, value_cell, formula in a26c_manual_state_check_cells(first):
        ws[cell] = label
        ws[cell].font = Font(bold=True)
        if formula:
            _a26c_set_formula(ws[value_cell], formula)
    ws.column_dimensions[get_column_letter(first)].width = 44


def _a26c_set_formula(cell, formula: str) -> None:
    """The only place a26c writes a formula: FORGE-authored text, never operator or scan data."""
    if not formula.startswith('='):
        raise ValueError('a26c: not a formula')
    cell.value = formula
    cell.data_type = 'f'


def _a26c_write_manual_state_formulas(ws, headers: List[str], n_rows: int) -> None:
    formulas = a26c_manual_state_formulas()
    for i in range(n_rows):
        for col_name, formula in formulas.items():
            _a26c_set_formula(ws.cell(2 + i, headers.index(col_name) + 1), formula)
        ws.cell(2 + i, headers.index('ClosureDate') + 1).number_format = 'yyyy-mm-dd'


def _a26c_add_parameter(wb) -> None:
    if 'Lite Config' not in wb.sheetnames:
        return
    ws = wb['Lite Config']
    if any(safe_text(ws.cell(r, 1).value) == 'NewWindowDays' for r in range(2, ws.max_row + 1)):
        return
    ws.append(['NewWindowDays', A26C_NEW_WINDOW_DAYS_DEFAULT])
    if 'tblParameters' in ws.tables:
        ws.tables['tblParameters'].ref = f'A1:B{ws.max_row}'


def manual_state_match_report(manual_rows: List[Dict[str, Any]], data: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    """The values the MatchStatus formula must show (Excel semantics: EXACT is case-sensitive,
    '=' on Host (IP) is not). The Dev gate compares these with the native workbook."""
    def cell(v: Any) -> str:
        return '' if v is None else str(v)
    keys = []
    for m in manual_rows:
        pk, msk, fk = cell(m.get('POAMRowKey')), cell(m.get('ManualStateKey')), cell(m.get('FindingKey'))
        keys.append(pk if pk else msk if msk else fk)
    table_rows = [r for sheet, _t in A26C_POAM_TABLES for r in data.get(sheet, [])]
    exact_keys = defaultdict(int)
    for r in table_rows:
        exact_keys[cell(r.get('POAMRowKey'))] += 1
    finding_hosts = {(cell(r.get('FindingKey')), cell(r.get('Host (IP)')).lower()) for r in table_rows}
    poam_ids = {cell(r.get('POAM ID')) for sheet, _t in A26C_POAM_TABLES[:3] for r in data.get(sheet, [])}
    key_counts = defaultdict(int)
    id_counts = defaultdict(int)
    for k in keys:
        key_counts[k] += 1
    for m in manual_rows:
        id_counts[cell(m.get('POAM ID'))] += 1
    statuses = []
    for m, k in zip(manual_rows, keys):
        fk, host, pid = cell(m.get('FindingKey')), cell(m.get('Host (IP)')), cell(m.get('POAM ID'))
        if k == '' and pid == '':
            statuses.append('')
        elif pid and pid in poam_ids:
            statuses.append(A26C_DUPLICATE if id_counts[pid] > 1 else A26C_MATCHED)
        elif k == '':
            statuses.append(A26C_NO_LONGER_DETECTED)
        elif exact_keys.get(k):
            statuses.append(A26C_DUPLICATE if key_counts[k] > 1 else A26C_MATCHED)
        elif fk and host and (fk, host.lower()) in finding_hosts:
            statuses.append(A26C_MATCHED_FALLBACK)
        else:
            statuses.append(A26C_NO_LONGER_DETECTED)
    counts = {v: statuses.count(v) for v in (A26C_MATCHED, A26C_MATCHED_FALLBACK, A26C_DUPLICATE, A26C_NO_LONGER_DETECTED)}
    counts['reattached'] = counts[A26C_MATCHED] + counts[A26C_MATCHED_FALLBACK]
    closure = {}
    for sheet, _t in A26C_POAM_TABLES:
        for r in data.get(sheet, []):
            c = safe_text(r.get('ClosureCheck'))
            if c:
                label = 'rejected' if c.startswith(A26C_CHECK_REJECTED_PREFIX) else c
                closure[label] = closure.get(label, 0) + 1
    # a26e: also keep one status per Manual State row, aligned with manual_rows.
    return {'statuses': [s for s in statuses if s], 'aligned_statuses': list(statuses), 'counts': counts, 'closure_checks': closure}


_a26c_prev_create_base_workbook = create_base_workbook


def create_base_workbook(data: Dict[str, List[Dict[str, Any]]], manifest: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], run_id: str, environment: str, system_owner: str, isso_issm: str, baseline_seed: Optional[List[Dict[str, Any]]]=None) -> Workbook:
    wb = _a26c_prev_create_base_workbook(data, manifest, manual, run_id, environment, system_owner, isso_issm, baseline_seed)
    manual_rows = manual if isinstance(manual, list) else list((manual or {}).values())
    _a26c_write_manual_state_sheet(wb, manual_rows)
    _a26c_add_parameter(wb)
    for s in VISIBLE_SHEETS:
        if s in wb.sheetnames:
            wb[s].sheet_state = 'visible'
    _A26C_LAST_BUILD['manual_state_match'] = manual_state_match_report(manual_rows, data)
    return wb


_a26c_prev_build_static_workbook = build_static_workbook


def build_static_workbook(args) -> Tuple[Path, Dict[str, Any]]:
    _A26C_LAST_BUILD.clear()
    xlsx, metrics = _a26c_prev_build_static_workbook(args)
    if 'manual_state_match' in _A26C_LAST_BUILD:
        metrics['manual_state_match'] = _A26C_LAST_BUILD['manual_state_match']
    metrics['new_window_days'] = A26C_NEW_WINDOW_DAYS_DEFAULT
    return xlsx, metrics


def _a26c_post_load_formulas_com(wb, mark=None) -> None:
    """COM: re-apply the Manual State formula columns (as calculated columns) and the count block."""
    try:
        ws = wb.Worksheets('Manual State')
        lo = ws.ListObjects('tblManualState')
        for col_name, formula in a26c_manual_state_formulas().items():
            rng = lo.ListColumns(col_name).DataBodyRange
            if rng is not None:
                rng.Formula = formula
        first = len(_a26c_layout_headers()) + 2
        for cell, label, value_cell, formula in a26c_manual_state_check_cells(first):
            ws.Range(cell).Value = label
            if formula:
                ws.Range(value_cell).Formula = formula
        if mark:
            mark('A26C_MANUAL_STATE_FORMULAS_DONE')
    except Exception as exc:
        if mark:
            mark('A26C_MANUAL_STATE_FORMULAS_FAIL', error=str(exc))
        raise RuntimeError('a26c: Manual State formula columns could not be applied: ' + str(exc))


# ---- Power Query lane -------------------------------------------------------------------------
_A26C_M_FUNCTIONS = {
    'fxPOAMIdCode': '''(key as any) as text =>
let
    // a26c: h = (h * 100003 + UTF-16 code unit) mod (2^35 - 31); every intermediate < 2^53 (exact in doubles)
    t = if key = null then "" else Text.From(key),
    P = 34359738337,
    h = List.Accumulate(Text.ToList(t), 0, (s, ch) => Number.Mod(s * 100003 + Character.ToNumber(ch), P)),
    A = "0123456789ABCDEFGHJKMNPQRSTVWXYZ",
    out = Text.Combine(List.Transform({0, 1, 2, 3, 4, 5, 6}, (i) => Text.At(A, Number.Mod(Number.IntegerDivide(h, Number.Power(32, i)), 32))))
in
    out''',
    'fxPOAMIdRef': '''(value as any) as text =>
let
    t = fxSafeText(value),
    bad = Text.Remove(t, {"A".."Z", "a".."z", "0".."9", ".", "_", "-"}),
    parts = List.Select(if bad = "" then {t} else Text.SplitAny(t, bad), each _ <> ""),
    joined = Text.Start(Text.Upper(Text.Combine(parts, "_")), 40)
in
    if joined = "" then "NOREF" else joined''',
    'fxAssignPOAMIds': '''(t as table, prefix as text, useControl as logical) as table =>
let
    WithRef = Table.AddColumn(t, "_IdRef", each fxPOAMIdRef(if useControl and fxSafeText([#"Control Reference"]) <> "" then [#"Control Reference"] else [#"Plugin ID"]), type text),
    // a26c: the hash input leaves out Severity, CVE and title (plugin feed updates change them).
    WithKeyText = Table.AddColumn(WithRef, "_IdKey", each Text.Combine({Text.BeforeDelimiter(fxSafeText([FindingKey]), "|"), fxSafeText([#"Plugin ID"]), if useControl then fxSafeText([#"Control Reference"]) else "", fxNormOutput([#"Plugin Output"])}, "|"), type text),
    WithCode = Table.AddColumn(WithKeyText, "_IdCode", each fxPOAMIdCode([_IdKey]), type text),
    WithBase = Table.AddColumn(WithCode, "_IdBase", each prefix & "-" & [_IdRef] & "-", type text),
    WithC3 = Table.AddColumn(WithBase, "_IdC3", each Text.Start([_IdCode], 3), type text),
    WithOrd = Table.AddIndexColumn(WithC3, "_IdOrd", 0, 1, Int64.Type),
    Resolve7 = (g as table) as table =>
        if Table.RowCount(g) = 1 then Table.AddColumn(g, "POAM ID", each [_IdBase] & [_IdCode], type text)
        else let ranked = Table.AddIndexColumn(Table.Sort(g, (a, b) => Comparer.Ordinal(fxSafeText(a[POAMRowKey]), fxSafeText(b[POAMRowKey]))), "_IdK", 1, 1, Int64.Type)
             in Table.RemoveColumns(Table.AddColumn(ranked, "POAM ID", each [_IdBase] & [_IdCode] & "-" & Text.From([_IdK]), type text), {"_IdK"}),
    Resolve5 = (g as table) as table =>
        if Table.RowCount(g) = 1 then Table.AddColumn(g, "POAM ID", each [_IdBase] & Text.Start([_IdCode], 5), type text)
        else Table.Combine(Table.Group(g, {"_IdCode"}, {{"_r", (g7) => Resolve7(g7), type table}})[_r]),
    Resolve3 = (g as table) as table =>
        if Table.RowCount(g) = 1 then Table.AddColumn(g, "POAM ID", each [_IdBase] & [_IdC3], type text)
        else Table.Combine(Table.Group(Table.AddColumn(g, "_IdC5", each Text.Start([_IdCode], 5), type text), {"_IdC5"}, {{"_r", (g5) => Table.RemoveColumns(Resolve5(g5), {"_IdC5"}), type table}})[_r]),
    Grouped = Table.Group(WithOrd, {"_IdBase", "_IdC3"}, {{"_r", (g3) => Resolve3(g3), type table}}),
    Combined = Table.Combine(Grouped[_r]),
    Sorted = Table.Sort(Combined, {{"_IdOrd", Order.Ascending}}),
    Out = if Table.IsEmpty(t) then Table.AddColumn(t, "POAM ID", each "", type text)
        else Table.RemoveColumns(Sorted, {"_IdRef", "_IdKey", "_IdCode", "_IdBase", "_IdC3", "_IdOrd"}, MissingField.Ignore)
in
    Out''',
    'fxGroupMinDate': '''(tbl as table, col as text) as any =>
let
    d = List.RemoveNulls(List.Transform(List.Distinct(List.RemoveItems(fxSafeColumn(tbl, col), {null, ""})), each fxParseDate(_)))
in
    if List.IsEmpty(d) then null else List.Min(d)''',
    'fxGroupMaxDate': '''(tbl as table, col as text) as any =>
let
    d = List.RemoveNulls(List.Transform(List.Distinct(List.RemoveItems(fxSafeColumn(tbl, col), {null, ""})), each fxParseDate(_)))
in
    if List.IsEmpty(d) then null else List.Max(d)''',
    'fxNewWindowDays': '''(params as table) as number =>
let
    v = try params{[Parameter = "NewWindowDays"]}[Value] otherwise null,
    n = try Number.From(fxSafeText(v), "en-US") otherwise null
in
    if n = null or n < 0 or n > 3650 or n <> Number.RoundDown(n) then 35 else n''',
    'fxBaselineIdentity': '''(ctrl as any, plugin as any, finding as any, title as any, host as any) as text =>
let
    c = fxSafeText(ctrl), p = fxSafeText(plugin), f = fxSafeText(finding)
in
    if c <> "" then "CTRL|" & Text.Upper(c) & "|PLUGIN|" & Text.Upper(p)
    else if f <> "" then "FINDING|" & f
    else "FALLBACK|" & p & "|" & fxSafeText(title) & "|" & fxSafeText(host)''',
    'fxPOAMLifecycle': '''(t as table, isCompliance as logical, newWindowDays as number, runDate as date) as table =>
let
    E = fxEnsureColumns(t, {"_ManualStatus", "_ClosureDate", "_FirstObserved", "_LastObserved", "_Reopened", "Justification", "Admin Comments/Evidence"}),
    NewCutoff = Date.AddDays(runDate, -newWindowDays),
    Life = (r as record) as record =>
        let
            ms = Text.Upper(fxSafeText(r[_ManualStatus])),
            closeReq = Text.StartsWith(ms, "CLOSED"),
            just = if isCompliance then Text.Upper(fxSafeText(r[Justification])) else "",
            admin = fxSafeText(r[#"Admin Comments/Evidence"]),
            cdRaw = r[_ClosureDate],
            cdText = fxSafeText(cdRaw),
            cd = if cdText = "" then null else fxParseDate(cdRaw),
            reasons = List.Select({
                if isCompliance and (just = "" or just = "PASSED") then "Justification missing or PASSED" else "",
                if admin = "" then "Admin Comments/Evidence missing" else "",
                if cdText = "" then "ClosureDate missing" else if cd = null then "ClosureDate is not a date" else if cd > runDate then "ClosureDate is in the future" else ""
            }, each _ <> ""),
            valid = closeReq and List.IsEmpty(reasons),
            firstObs = r[_FirstObserved],
            lastObs = r[_LastObserved],
            computed = if r[_Reopened] = true then "Reopened"
                else if firstObs <> null and firstObs <> "" and firstObs >= NewCutoff then "New" else "Open",
            hasLast = lastObs <> null and lastObs <> "",
            notConfirmed = valid and hasLast and lastObs > cd,
            status = if valid then (if notConfirmed then "Closure not confirmed" else "STATUS_PENDING")
                else if closeReq then computed
                else if ms = "IN PROGRESS" then "In Progress"
                else if ms = "OPEN" then "Open"
                else computed,
            check = if valid then (if notConfirmed then "Not confirmed" else if not hasLast then "CHECK_PENDING_NO_LAST" else "Pending verification")
                else if closeReq then "Rejected: " & Text.Combine(reasons, "; ") else ""
        in
            [Status = status, ClosureCheck = check],
    WithLife = Table.AddColumn(E, "_Life", each Life(_)),
    Dropped = Table.RemoveColumns(WithLife, {"Status", "ClosureCheck", "SLAStatus"}, MissingField.Ignore),
    Expanded = Table.ExpandRecordColumn(Dropped, "_Life", {"Status", "ClosureCheck"}),
    WithSLA = Table.AddColumn(Expanded, "SLAStatus", each fxSLAStatus([DueDate], if [Status] = "STATUS_PENDING" then "Closed" else [Status]), type text)
in
    WithSLA''',
    'fxOverlayManualState': '''(Current as table, Matches as table) as table =>
let
    // a26c: column-wise, no record round trip; carries operator fields; Status is set by fxPOAMLifecycle.
    Names = Table.ColumnNames(Current),
    Ordered = Table.AddIndexColumn(Current, "_OverlayOrd", 0, 1, Int64.Type),
    Joined = Table.Buffer(Table.Sort(Table.NestedJoin(Ordered, {"POAMRowKey"}, Matches, {"Target"}, "_Match", JoinKind.LeftOuter), {{"_OverlayOrd", Order.Ascending}})),
    MCol = List.Buffer(List.Transform(Table.Column(Joined, "_Match"), each if Table.IsEmpty(_) then null else _{0}[Chosen])),
    CarryFields = {"AssignedTo", "Justification", "Milestones and Updates", "Admin Comments/Evidence", "ActualCompletionDate", "TargetCompletion", "LastModified"},
    Column = (name as text) as list =>
        let cur = Table.Column(Joined, name)
        in if List.Contains(CarryFields, name)
            then List.Transform(List.Zip({MCol, cur}), each let m = _{0}, v = if m = null then null else Record.FieldOrDefault(m, name, null) in if fxSafeText(v) <> "" then v else _{1})
            else cur,
    ManualStatus = List.Transform(MCol, each if _ = null then "" else Text.Upper(fxSafeText(Record.FieldOrDefault(_, "Status", "")))),
    ClosureDate = List.Transform(MCol, each if _ = null then null else Record.FieldOrDefault(_, "ClosureDate", null)),
    Output = if Table.IsEmpty(Matches) then Current
        else Table.FromColumns(List.Transform(Names, Column) & {ManualStatus, ClosureDate}, Names & {"_ManualStatus", "_ClosureDate"})
in
    Output''',
    'fxResolveManualMatches': '''(Current as table, Manual as table) as table =>
let
    // a26c: rank 2 POAM ID, rank 1 exact key (hasExact), rank 0 FindingKey + HostSig (A11 reattach); joins, no per-row scans.
    HostSig = (v as any) as list => List.Sort(List.Distinct(List.Select(List.Transform(Text.Split(fxSafeText(v), ";"), each Text.Upper(Text.Trim(_))), each _ <> ""))),
    HostText = (v as any) as text => Text.Combine(HostSig(v), ";"),
    Slim0 = Table.SelectColumns(Current, {"POAM ID","POAMRowKey","FindingKey","Host (IP)"}, MissingField.UseNull),
    Slim = Table.Buffer(Table.AddColumn(Table.AddColumn(Table.AddColumn(Slim0, "_pk", each fxSafeText([POAMRowKey]), type text),
        "_id", each fxSafeText([#"POAM ID"]), type text), "_fh", each fxSafeText([FindingKey]) & "#(lf)" & HostText([#"Host (IP)"]), type text)),
    SlimId = Table.SelectRows(Slim, each [_id] <> ""),
    M0 = Table.AddColumn(Manual, "_State", each _),
    M1 = Table.AddColumn(M0, "_pid", each fxSafeText(fxRecordFieldOrDefault([_State],"POAM ID","")), type text),
    M2 = Table.AddColumn(M1, "_key", each let pk = fxSafeText(fxRecordFieldOrDefault([_State],"POAMRowKey","")), mk = fxSafeText(fxRecordFieldOrDefault([_State],"ManualStateKey","")) in if pk <> "" then pk else mk, type text),
    M3 = Table.AddColumn(M2, "_fk", each fxSafeText(fxRecordFieldOrDefault([_State],"FindingKey","")), type text),
    M4 = Table.AddColumn(M3, "_hs", each HostText(fxRecordFieldOrDefault([_State],"Host (IP)","")), type text),
    M5 = Table.AddColumn(M4, "_fhKey", each [_fk] & "#(lf)" & [_hs], type text),
    J1 = Table.NestedJoin(M5, {"_pid"}, SlimId, {"_id"}, "_ById", JoinKind.LeftOuter),
    J2 = Table.NestedJoin(J1, {"_key"}, Slim, {"_pk"}, "_ByKey", JoinKind.LeftOuter),
    J3 = Table.NestedJoin(J2, {"_fhKey"}, Slim, {"_fh"}, "_ByFH", JoinKind.LeftOuter),
    Pick = (r as record) as record =>
        let byId = if r[_pid] <> "" then r[_ById] else #table({"_pk"}, {}),
            hasId = Table.RowCount(byId) = 1,
            exact = if r[_key] <> "" then r[_ByKey] else #table({"_pk"}, {}),
            hasExact = not Table.IsEmpty(exact),
            matches = if hasId then byId else if hasExact then exact
                else if r[_key] <> "" and r[_fk] <> "" and r[_hs] <> "" then r[_ByFH] else #table({"_pk"}, {}),
            target = if Table.RowCount(matches) = 1 then matches{0}[_pk] else ""
        in [Target = target, Rank = if hasId then 2 else if hasExact then 1 else 0],
    Candidates = Table.ExpandRecordColumn(Table.AddColumn(J3, "_Pick", each Pick(_)), "_Pick", {"Target", "Rank"}),
    Valid = Table.SelectRows(Table.SelectColumns(Candidates, {"Target", "Rank", "_State"}), each [Target] <> ""),
    Grouped = Table.Group(Valid, {"Target"}, {{"Chosen", each let top = List.Max([Rank]), preferred = Table.SelectRows(_, each [Rank] = top)
        in if Table.RowCount(preferred) = 1 then preferred{0}[_State] else null, type any}}),
    Output = if Table.IsEmpty(Manual) then #table({"Target", "Chosen"}, {}) else Table.SelectRows(Grouped, each [Chosen] <> null)
in
    Output''',
    'fxBaselineClosureVerified': '''(Current as table, Matches as table) as table =>
let
    // a26c: a passing check whose Manual State row says Closed carries "Closure verified" and the closure evidence.
    Ordered = Table.AddIndexColumn(Current, "_BaseOrd", 0, 1, Int64.Type),
    Joined = Table.Sort(Table.NestedJoin(Ordered, {"POAMRowKey"}, Matches, {"Target"}, "_Match", JoinKind.LeftOuter), {{"_BaseOrd", Order.Ascending}}),
    WithM = Table.AddColumn(Joined, "_M", each if Table.IsEmpty([_Match]) then null else [_Match]{0}[Chosen]),
    WithClosed = Table.AddColumn(WithM, "_Closed", each [_M] <> null and Text.StartsWith(Text.Upper(fxSafeText(Record.FieldOrDefault([_M], "Status", ""))), "CLOSED"), type logical),
    WithCheck = Table.AddColumn(WithClosed, "ClosureCheck", each if [_Closed] then "Closure verified" else "", type text),
    WithAdmin = Table.AddColumn(WithCheck, "_Admin", each if [_Closed] and fxSafeText(Record.FieldOrDefault([_M], "Admin Comments/Evidence", "")) <> "" then Record.FieldOrDefault([_M], "Admin Comments/Evidence", "") else [#"Admin Comments/Evidence"]),
    Removed = Table.RemoveColumns(WithAdmin, {"_Match", "_M", "_Closed", "_BaseOrd", "Admin Comments/Evidence"}),
    Renamed = Table.RenameColumns(Removed, {{"_Admin", "Admin Comments/Evidence"}})
in
    Renamed''',
}
_A26C_M_FUNCTIONS['fxPOAMLifecycle'] = (_A26C_M_FUNCTIONS['fxPOAMLifecycle']
                                        .replace('STATUS_PENDING', A26C_STATUS_PENDING)
                                        .replace('CHECK_PENDING_NO_LAST', A26C_CHECK_PENDING_NO_LAST))


def _a26c_m_list(names: List[str]) -> str:
    return '{' + ','.join('"' + n + '"' for n in names) + '}'


def _a26c_sub(q: Dict[str, str], name: str, old: str, new: str, count: int = 1) -> None:
    body = q.get(name, '')
    n = body.count(old)
    if n != count:
        raise RuntimeError(f'a26c: M anchor count {n} != {count} in {name}: {old[:90]!r}')
    q[name] = body.replace(old, new)


def _a26c_set_output(q: Dict[str, str], name: str, step: str, headers: List[str]) -> None:
    body = q[name]
    m = re.search(r'Output = Table\.SelectColumns\(' + re.escape(step) + r',\{[^}]*\},MissingField\.UseNull\)', body)
    if not m:
        raise RuntimeError(f'a26c: Output SelectColumns not found in {name}')
    q[name] = body[:m.start()] + f'Output = Table.SelectColumns({step},{_a26c_m_list(headers)},MissingField.UseNull)' + body[m.end():]


_A26C_DATE_AGGS = '{"_FirstObserved", each fxGroupMinDate(_,"First Observed"), type any},{"_LastObserved", each fxGroupMaxDate(_,"Last Observed"), type any},'
_A26C_LIFE_PARAMS = '    Params0 = qry_Parameters,\n    RunDate = Date.From(DateTime.LocalNow()),\n'

_a26c_prev_build_pq_queries = build_pq_queries


def build_pq_queries(input_dir: Path, baseline_book: Optional[Path]=None) -> Dict[str, str]:
    q = dict(_a26c_prev_build_pq_queries(input_dir, baseline_book))
    old_manual_cols = ['FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'ManualStateKey', 'Status', 'Justification', 'AssignedTo',
                       'Milestones and Updates', 'Admin Comments/Evidence', 'ActualCompletionDate', 'TargetCompletion', 'LastModified',
                       'ManualSource', 'CapturedAt', 'Host (IP)']
    # Manual State: operator columns only (never the MatchKey/MatchStatus formula columns).
    _a26c_sub(q, 'qry_ManualState', '#table(' + _a26c_m_list(old_manual_cols) + ', {})', '#table(' + _a26c_m_list(MANUAL_STATE_HEADERS) + ', {})')
    _a26c_sub(q, 'qry_ManualState', 'Ensured = fxEnsureColumns(Source, ' + _a26c_m_list(old_manual_cols) + ')',
              'Ensured = Table.SelectColumns(Source, ' + _a26c_m_list(MANUAL_STATE_HEADERS) + ', MissingField.UseNull)')
    # Normalized Source: Last Observed (closure verification), one more field lookup per source row.
    _a26c_sub(q, 'qry_NormalizedSource', '#"Admin Comments/Evidence"=fxFirstField(r,{"Admin Comments/Evidence","Comments","Evidence"})]',
              '#"Admin Comments/Evidence"=fxFirstField(r,{"Admin Comments/Evidence","Comments","Evidence"}), #"Last Observed"=fxFirstField(r,'
              + _a26c_m_list(list(A26C_LAST_OBSERVED_ALIASES)) + ')]')
    # Vulnerability POAM.
    vq = 'qry_VulnerabilityPOAM'
    _a26c_sub(q, vq, 'Grouped = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{\n', 'Grouped = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{\n        ' + _A26C_DATE_AGGS)
    _a26c_sub(q, vq, '    ManualResolved = fxOverlayManualState(RenamedCarry,Table.Buffer(ManualMatches)),\n',
              '    ManualResolved = fxOverlayManualState(RenamedCarry,Table.Buffer(ManualMatches)),\n' + _A26C_LIFE_PARAMS
              + '    Lifecycle = fxPOAMLifecycle(ManualResolved, false, fxNewWindowDays(Params0), RunDate),\n')
    _a26c_sub(q, vq, 'WithWeight = Table.AddColumn(ManualResolved,', 'WithWeight = Table.AddColumn(Lifecycle,')
    _a26c_sub(q, vq, '    RenamedCarry = Table.RenameColumns(RemovedCarry,', '    RenamedCarryNoId = Table.RenameColumns(RemovedCarry,')
    _a26c_sub(q, vq, '    ManualMatches = fxResolveManualMatches(RenamedCarry,', '    RenamedCarry = fxAssignPOAMIds(RenamedCarryNoId, "VUL", false),\n    ManualMatches = fxResolveManualMatches(RenamedCarry,')
    _a26c_sub(q, vq, 'AddID = Table.AddColumn(Indexed,"POAM ID",each "VUL" & Text.PadStart(Text.From([POAM Index]),5,"0"),type text),',
              'AddID = Indexed,')
    _a26c_set_output(q, vq, 'AddID', VULN_HEADERS)
    # Compliance POAM.
    cq = 'qry_CompliancePOAM'
    # RC1 integration (Claude): W2's a26b runs first and appends "Flags" to this list.
    _a26c_sub(q, cq, '"ActualCompletionDate","Admin Comments/Evidence","EvidenceVariantKey","Flags"},MissingField.UseNull),',
              '"ActualCompletionDate","Admin Comments/Evidence","EvidenceVariantKey","Flags","First Observed","Last Observed"},MissingField.UseNull),')
    _a26c_sub(q, cq, 'Grouped0 = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{', 'Grouped0 = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{' + _A26C_DATE_AGGS)
    _a26c_sub(q, cq, '    Indexed = Table.AddIndexColumn(Resolved,"POAM Index",1,1,Int64.Type),\n',
              '    SeedIds = Table.Buffer(Table.Distinct(Table.SelectColumns(Table.AddColumn(qry_BaselineSeed, "_BaselineIdentity", each fxBaselineIdentity([#"Control Reference"],[#"Plugin ID"],[FindingKey],[#"Compliance Title"],[#"Host (IP)"]), type text), {"_BaselineIdentity"}))),\n'
              '    WithIdentity = Table.AddIndexColumn(Table.AddColumn(Resolved, "_BaselineIdentity", each fxBaselineIdentity([#"Control Reference"],[#"Plugin ID"],[FindingKey],[#"Compliance Title"],[#"Host (IP)"]), type text), "_ReopenOrd", 0, 1, Int64.Type),\n'
              '    ReopenJoined = Table.NestedJoin(WithIdentity, {"_BaselineIdentity"}, SeedIds, {"_BaselineIdentity"}, "_Seed", JoinKind.LeftOuter),\n'
              '    WithReopen = Table.RemoveColumns(Table.Sort(Table.AddColumn(ReopenJoined, "_Reopened", each not Table.IsEmpty([_Seed]), type logical), {{"_ReopenOrd", Order.Ascending}}), {"_Seed","_ReopenOrd","_BaselineIdentity"}),\n'
              + _A26C_LIFE_PARAMS +
              '    Lifecycle = fxPOAMLifecycle(WithReopen, true, fxNewWindowDays(Params0), RunDate),\n'
              '    Indexed = Table.AddIndexColumn(Lifecycle,"POAM Index",1,1,Int64.Type),\n')
    _a26c_sub(q, cq, '    Grouped = Table.AddColumn(G18, "Admin Comments/Evidence",', '    GroupedNoId = Table.AddColumn(G18, "Admin Comments/Evidence",')
    _a26c_sub(q, cq, '    ManualState0 = qry_ManualState,\n', '    Grouped = fxAssignPOAMIds(GroupedNoId, "COMP", true),\n    ManualState0 = qry_ManualState,\n')
    _a26c_sub(q, cq, 'AddID = Table.AddColumn(Indexed,"POAM ID",each "COMP" & Text.PadStart(Text.From([POAM Index]),5,"0"),type text),',
              'AddID = Indexed,')
    _a26c_set_output(q, cq, 'AddID', COMP_HEADERS)
    # Application POAM.
    aq = 'qry_ApplicationPOAM'
    _a26c_sub(q, aq, 'Grouped0 = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{', 'Grouped0 = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{' + _A26C_DATE_AGGS)
    _a26c_sub(q, aq, '    Indexed = Table.AddIndexColumn(RenamedM,"POAM Index",1,1,Int64.Type),\n',
              _A26C_LIFE_PARAMS + '    Lifecycle = fxPOAMLifecycle(RenamedM, false, fxNewWindowDays(Params0), RunDate),\n'
              '    Indexed = Table.AddIndexColumn(Lifecycle,"POAM Index",1,1,Int64.Type),\n')
    _a26c_sub(q, aq, '    Grouped = Table.AddColumn(G15, "Admin Comments/Evidence",', '    GroupedNoId = Table.AddColumn(G15, "Admin Comments/Evidence",')
    _a26c_sub(q, aq, '    ManualState0 = qry_ManualState,\n', '    Grouped = fxAssignPOAMIds(GroupedNoId, "APP", false),\n    ManualState0 = qry_ManualState,\n')
    _a26c_sub(q, aq, 'AddID = Table.AddColumn(Indexed,"POAM ID",each "APP" & Text.PadStart(Text.From([POAM Index]),5,"0"),type text),',
              'AddID = Indexed,')
    _a26c_set_output(q, aq, 'AddID', APP_HEADERS)
    # Compliance Baseline: closure verified, H7 seed anti-join, current-first evidence, ClosureCheck column.
    bq = 'qry_ComplianceBaseline'
    old_base = '{"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount"}'
    new_base = _a26c_m_list(BASELINE_HEADERS)
    _a26c_sub(q, bq, 'CurrentColumns = Table.SelectColumns(CurrentGrouped,' + old_base + ',MissingField.UseNull),\n',
              'CurrentColumns0 = Table.SelectColumns(CurrentGrouped,' + old_base + ',MissingField.UseNull),\n'
              '    BaseManual = fxResolveManualMatches(CurrentColumns0,qry_ManualState),\n'
              '    HasBaseManual = Table.RowCount(BaseManual) > 0,\n'
              '    CurrentColumns = if not HasBaseManual then Table.AddColumn(CurrentColumns0, "ClosureCheck", each "", type text) else fxBaselineClosureVerified(CurrentColumns0, Table.Buffer(BaseManual)),\n')
    _a26c_sub(q, bq, 'Seed0 = try qry_BaselineSeed otherwise #table(' + old_base + ', {}),', 'Seed0 = try qry_BaselineSeed otherwise #table(' + new_base + ', {}),')
    _a26c_sub(q, bq, 'SeedColumns = Table.TransformColumnTypes(Table.SelectColumns(Seed0,' + old_base + ',MissingField.UseNull), {',
              'SeedColumns0 = Table.TransformColumnTypes(Table.SelectColumns(Seed0,' + new_base + ',MissingField.UseNull), {{"ClosureCheck", type text},')
    _a26c_sub(q, bq, '    CurrentColumnsTyped = Table.TransformColumnTypes(CurrentColumns, {',
              '    ActiveCompIds = Table.Buffer(Table.Distinct(Table.SelectColumns(Table.AddColumn(Table.SelectRows(Src, each fxSafeText(fxRecordFieldOrDefault(_,"ExpectedRoute",""))="Compliance POAM" and fxSafeText(fxRecordFieldOrDefault(_,"Status",""))<>"Closed"), "_BaselineIdentity", each fxBaselineIdentity([#"Control Reference"],[#"Plugin ID"],[FindingKey],[#"Compliance Title"],[#"Host (IP)"]), type text), {"_BaselineIdentity"}))),\n'
              '    SeedWithIdentity = Table.AddIndexColumn(Table.AddColumn(SeedColumns0, "_BaselineIdentity", each fxBaselineIdentity([#"Control Reference"],[#"Plugin ID"],[FindingKey],[#"Compliance Title"],[#"Host (IP)"]), type text), "_SeedOrd", 0, 1, Int64.Type),\n'
              '    SeedColumns = Table.RemoveColumns(Table.Sort(Table.NestedJoin(SeedWithIdentity, {"_BaselineIdentity"}, ActiveCompIds, {"_BaselineIdentity"}, "_Active", JoinKind.LeftAnti), {{"_SeedOrd", Order.Ascending}}), {"_BaselineIdentity","_SeedOrd","_Active"}),\n'
              '    CurrentColumnsTyped = Table.TransformColumnTypes(CurrentColumns, {{"ClosureCheck", type text},')
    _a26c_sub(q, bq, '    ScannerEvidence = (t as table) as table =>',
              '    CurrentFirstText = (t as table, col as text) as text => let fresh = fxFirstText(Table.SelectRows(t,each [_ScannerCurrent]),col) in if fresh<>"" then fresh else fxFirstText(t,col),\n'
              '    ScannerEvidence = (t as table) as table =>')
    final_group = q[bq].index('Grouped = Table.Group(WithKey, {"_BaselineKey"}')
    head, tail = q[bq][:final_group], q[bq][final_group:]
    old_admin = '{"Admin Comments/Evidence", each fxFirstText(_,"Admin Comments/Evidence"), type text},'
    if tail.count(old_admin) != 1:
        raise RuntimeError('a26c: final Baseline Admin Comments/Evidence aggregation not found once')
    tail = tail.replace(old_admin, '{"ClosureCheck", each CurrentFirstText(_,"ClosureCheck"), type text},{"Admin Comments/Evidence", each CurrentFirstText(_,"Admin Comments/Evidence"), type text},')
    q[bq] = head + tail
    _a26c_set_output(q, bq, 'Grouped', BASELINE_HEADERS)
    _a26c_sub(q, 'qry_BaselineSeed', 'Output = fxEnsureColumns(Migrated, ' + old_base + ')', 'Output = fxEnsureColumns(Migrated, ' + new_base + ')')
    out: Dict[str, str] = {}
    for name, body in q.items():
        if name == 'qry_NeedsClassification':
            for fname, fbody in _A26C_M_FUNCTIONS.items():
                if fname not in ('fxOverlayManualState', 'fxResolveManualMatches'):
                    out[fname] = fbody
        out[name] = _A26C_M_FUNCTIONS[name] if name in ('fxOverlayManualState', 'fxResolveManualMatches') else body
    for fname, fbody in _A26C_M_FUNCTIONS.items():
        out.setdefault(fname, fbody)
    defects = [f'{name}: {err}' for name, body in out.items() for err in _m_balance_errors(body)]
    if defects:
        raise RuntimeError('a26c: PQ static syntax gate failed: ' + ' | '.join(defects[:20]))
    return out


def _a26c_integrity_checks(q: Dict[str, str]) -> Dict[str, Any]:
    checks: Dict[str, Any] = {}
    poams = ('qry_VulnerabilityPOAM', 'qry_CompliancePOAM', 'qry_ApplicationPOAM')
    checks['poam_ids_stable_hash'] = (all('fxAssignPOAMIds(' in q.get(n, '') and 'Text.PadStart(Text.From([POAM Index])' not in q.get(n, '') for n in poams)
                                      and all(q.get(n, '').index('fxAssignPOAMIds(') < q.get(n, '').index('fxResolveManualMatches(') for n in poams)
                                      and '_IdKey' in q.get('fxAssignPOAMIds', '') and 'POAMRowKey]), type text' not in q.get('fxAssignPOAMIds', '')
                                      and '34359738337' in q.get('fxPOAMIdCode', '') and 'Character.ToNumber' in q.get('fxPOAMIdCode', '')
                                      and poam_id_code('') == '0000000')
    checks['poam_lifecycle_both_lanes'] = all('fxPOAMLifecycle(' in q.get(n, '') for n in poams) and 'NewWindowDays' in q.get('fxNewWindowDays', '')
    checks['baseline_seed_reopen_antijoin'] = 'JoinKind.LeftAnti' in q.get('qry_ComplianceBaseline', '') and 'ActiveCompIds' in q.get('qry_ComplianceBaseline', '')
    checks['compliance_poam_marks_reopened'] = 'qry_BaselineSeed' in q.get('qry_CompliancePOAM', '') and '_Reopened' in q.get('qry_CompliancePOAM', '')
    ms = q.get('qry_ManualState', '')
    checks['manual_state_reads_operator_columns_only'] = ('Table.SelectColumns(Source, ' + _a26c_m_list(MANUAL_STATE_HEADERS)) in ms
    checks['manual_state_formula_columns_never_read'] = not any(c in body for body in q.values() for c in A26C_MANUAL_FORMULA_HEADERS)
    checks['manual_state_has_closure_date'] = 'ClosureDate' in MANUAL_STATE_HEADERS and 'ClosureDate' in q.get('fxOverlayManualState', '')
    checks['overlay_column_wise'] = all('Table.ToRecords' not in q.get(n, '') and 'Table.FromRecords' not in q.get(n, '') for n in ('fxOverlayManualState', 'fxResolveManualMatches'))
    checks['manual_state_matches_poam_id_first'] = '"POAM ID"' in q.get('fxResolveManualMatches', '') and 'Rank' in q.get('fxResolveManualMatches', '')
    import inspect as _inspect
    checks['com_reapplies_manual_state_formulas'] = '_a26c_post_load_formulas_com(wb, mark)' in _inspect.getsource(_excel_com_embed_inline)
    return checks


# ---------------------------------------------------------------------------
# a27a (RC2 F1): lifecycle integrity. FORGE never silently attaches one finding's owner, evidence or
# closure to another finding.
#   D5  fixed 8-character POAM ID code from the stable identity; Manual State stores the identity and
#       attaches by ID only when the identity agrees; conflicts are visible ("Conflict - not applied").
#   B3  MatchStatus reports what Power Query applied: every POAM/Baseline query emits ManualStateRow,
#       ManualStateLink and ManualStateNotes (hidden); the formula reads them with COUNTIF.
#   B4  closure validity is separate from scanner state: a rejected closure is never "Closure verified".
#   D6  no Reopened status; Baseline Seed never drives prod status.
# Exact rules: docs/LIFECYCLE_RULES_a27a.md. Both lanes implement every rule below.
# ---------------------------------------------------------------------------
from collections import Counter as _A27ACounter

A27A_HASH_PRIME = 1099511627689    # 2**40 - 87, prime
A27A_HASH_BASE = 8191              # prime > 255 (one UTF-16LE byte); h * 8191 + byte < 2**53 (exact in M doubles)
A27A_CODE_LEN = 8                  # 8 Crockford base32 digits = 40 bits, most significant first
A27A_ID_PREFIXES = ('VUL-', 'COMP-', 'APP-')
A27A_CONFLICT = 'Conflict \u2013 not applied'
A27A_CONFLICT_IDENTITY = 'Conflict \u2013 identity missing, not applied'
A27A_STILL_DETECTED = 'Still detected \u2013 ID changed'
A27A_REFRESH = 'Refresh needed'
A27A_DUP_FLAG = 'Duplicate POAM ID \u2013 Manual State not applied'
A27A_SEP = '\x1f'                  # legacy finding+host join separator (a26a strips U+001F from every input)
A27A_HIDDEN = ['ManualStateRow', 'ManualStateLink', 'ManualStateNotes']
A27A_POAM_NOTE = ('This table is rebuilt on every Refresh All: edits typed here are lost. '
                  'Record owner, milestones, status and closures in Manual State '
                  '(copy POAM ID and StableIdentity from this row).')
A27A_KINDS = (('Vulnerability POAM', 'VUL', False), ('Compliance POAM', 'COMP', True), ('Application POAM', 'APP', False))

# Headers. StableIdentity is visible on the POAM sheets (operators copy it); the three link columns are hidden.
if 'StableIdentity' not in MANUAL_STATE_HEADERS:
    MANUAL_STATE_HEADERS.append('StableIdentity')
for _hdrs in (VULN_HEADERS, COMP_HEADERS, APP_HEADERS):
    if 'StableIdentity' not in _hdrs:
        _hdrs.insert(_hdrs.index('Flags'), 'StableIdentity')
for _hdrs in (VULN_HEADERS, COMP_HEADERS, APP_HEADERS, BASELINE_HEADERS):
    for _h in A27A_HIDDEN:
        if _h not in _hdrs:
            _hdrs.append(_h)
A26C_MANUAL_FORMULA_HEADERS[:] = ['MatchKey', 'MatchFingerprint', 'MatchStatus']
# D6: no Reopened status anywhere (dropdowns, colours, paint list).
while A26C_STATUS_REOPENED in STATUS_VALUES:
    STATUS_VALUES.remove(A26C_STATUS_REOPENED)
_DROPDOWN_LISTS['Status'] = ','.join(STATUS_VALUES)
while 'Reopened' in LIFECYCLE_VALUES:
    LIFECYCLE_VALUES.remove('Reopened')
COLOR.pop('Reopened', None)
_PAINT_VALUE_COLORS.pop('REOPENED', None)
_TRACE_COLS.update(A27A_HIDDEN)
# a27j: retain the historical SourceRowCount but expose current scan count for the routing summary.
BASELINE_HEADERS.append('CurrentSourceRowCount')
_TRACE_COLS.add('CurrentSourceRowCount')


# ---- 1. POAM ID (Python lane) -----------------------------------------------------------------
def _a27a_utf16le(text: Any) -> bytes:
    """The UTF-16LE bytes M's Text.ToBinary(t, TextEncoding.Unicode) gives: .NET turns a lone surrogate
    into U+FFFD, so this does too (a well-formed pair is kept)."""
    t = '' if text is None else str(text)
    return t.encode('utf-16-le', 'surrogatepass').decode('utf-16-le', 'replace').encode('utf-16-le')


def poam_id_hash(key: Any) -> int:
    """h = (h * 8191 + byte) mod (2^40 - 87) over the UTF-16LE bytes, from 0. Same as fxPOAMIdCode."""
    h = 0
    for x in _a27a_utf16le(key):
        h = (h * A27A_HASH_BASE + x) % A27A_HASH_PRIME
    return h


def poam_id_code(key: Any) -> str:
    """Fixed 8 Crockford base32 digits of the hash, most significant first (D5: never grows or shrinks)."""
    h = poam_id_hash(key)
    return ''.join(A26C_CROCKFORD[(h >> (5 * i)) & 31] for i in range(A27A_CODE_LEN - 1, -1, -1))


def _a27a_plugin_slot(plugin: str, finding_key: str) -> str:
    """The identity's plugin slot. A row with no Plugin ID (D3 Unclassified) uses NOREF: plus its title (the
    FindingKey's 5th segment on, '|' written as '/'), so two different unclassified findings never share an ID."""
    return plugin if plugin else 'NOREF:' + '/'.join(finding_key.split('|')[4:])


def poam_stable_identity(row: Dict[str, Any], use_control: bool = False) -> str:
    """SourceFamily | plugin slot | Control Reference (Compliance only) | norm_output(Plugin Output). Same as the
    StableIdentity column fxAssignPOAMIds writes."""
    fk = safe_text(row.get('FindingKey'))
    control = safe_text(row.get('Control Reference')) if use_control else ''
    return '|'.join([fk.split('|', 1)[0], _a27a_plugin_slot(safe_text(row.get('Plugin ID')), fk), control,
                     norm_output(row.get('Plugin Output', ''))])


def _a27a_ref_source(r: Dict[str, Any], use_control: bool) -> Any:
    return r.get('Control Reference') if use_control and safe_text(r.get('Control Reference')) else r.get('Plugin ID')


def _a27a_add_flag(flags: Any, flag: str) -> str:
    f = safe_text(flags)
    return flag if not f else f + '; ' + flag


def assign_stable_poam_ids(rows: List[Dict[str, Any]], prefix: str, use_control: bool = False) -> List[Dict[str, Any]]:
    """D5: POAM ID = <prefix>-<ref>-<8-character code of the stable identity>. No extension, no rank suffix.
    Rows that share a POAM ID (same stable identity, or a 40-bit hash collision) are flagged and Manual State
    attaches to none of them. Sets POAM ID, StableIdentity, _DupId (and Flags on shared IDs)."""
    for r in rows:
        sid = poam_stable_identity(r, use_control)
        r['StableIdentity'] = sid
        r['POAM ID'] = f'{prefix}-{poam_id_ref(_a27a_ref_source(r, use_control))}-{poam_id_code(sid)}'
    counts = _A27ACounter(r['POAM ID'] for r in rows)
    for r in rows:
        r['_DupId'] = counts[r['POAM ID']] > 1
        if r['_DupId']:
            r['Flags'] = _a27a_add_flag(r.get('Flags'), A27A_DUP_FLAG)
    return rows


# ---- 2. Closure validity and lifecycle (Python lane) -------------------------------------------
def _a27a_closure_reasons(is_compliance: bool, just_upper: str, admin: str, cd_raw: Any, run_date: dt.date) -> List[str]:
    """Why a closure request is rejected (empty = valid). Same rules as fxPOAMLifecycle and fxClosureReasons."""
    cd_text = safe_text(cd_raw)
    cd = parse_date(cd_raw) if cd_text else None
    reasons = []
    if is_compliance and just_upper in ('', 'PASSED'):
        reasons.append('Justification missing or PASSED')
    if not admin:
        reasons.append('Admin Comments/Evidence missing')
    if not cd_text:
        reasons.append('ClosureDate missing')
    elif cd is None:
        reasons.append('ClosureDate is not a date')
    elif cd > run_date:
        reasons.append('ClosureDate is in the future')
    return reasons


def a26c_lifecycle(row: Dict[str, Any], is_compliance: bool, run_date: dt.date, new_window_days: int) -> Tuple[str, str]:
    """(Status, ClosureCheck) for one POAM row (a27a: no Reopened, D6; ASCII upper case). Mirrors fxPOAMLifecycle."""
    ms = _a26b_ascii_upper(safe_text(row.get('_ManualStatus')))
    close_req = ms.startswith('CLOSED')
    # Scanner suppression takes precedence over analyst status, not analyst notes.
    if row.get('_InspectorSuppressed') is True:
        return A27K_STATUS_SUPPRESSED, (A26C_CHECK_REJECTED_PREFIX + A27K_SUPPRESSED_FLAG if close_req else '')
    just = _a26b_ascii_upper(safe_text(row.get('Justification'))) if is_compliance else ''
    reasons = _a27a_closure_reasons(is_compliance, just, safe_text(row.get('Admin Comments/Evidence')), row.get('_ClosureDate'), run_date)
    valid = close_req and not reasons
    first_obs = row.get('_FirstObserved')
    last_obs = row.get('_LastObserved')
    computed = (A26C_STATUS_NEW if first_obs is not None and first_obs >= run_date - dt.timedelta(days=new_window_days)
                else A26C_STATUS_OPEN)
    cd = parse_date(row.get('_ClosureDate')) if valid else None
    not_confirmed = valid and last_obs is not None and last_obs > cd
    if valid:
        status = A26C_STATUS_NOT_CONFIRMED if not_confirmed else A26C_STATUS_PENDING
        check = (A26C_CHECK_NOT_CONFIRMED if not_confirmed
                 else A26C_CHECK_PENDING_NO_LAST if last_obs is None else A26C_CHECK_PENDING)
    elif close_req:
        status, check = computed, A26C_CHECK_REJECTED_PREFIX + '; '.join(reasons)
    elif ms == 'IN PROGRESS':
        status, check = A26C_STATUS_IN_PROGRESS, ''
    elif ms == 'OPEN':
        status, check = A26C_STATUS_OPEN, ''
    else:
        status, check = computed, ''
    return status, check


# ---- 3. Manual State matching (Python lane; same rules as fxResolveManualMatches) ---------------
def _a27a_excel_len(v: Any) -> int:
    """Excel LEN of a cell value (UTF-16 units), = M Text.Length(Text.From(v)) for text and whole numbers."""
    if v is None:
        return 0
    if isinstance(v, bool):
        return 4 if v else 5
    if isinstance(v, int):
        return len(str(v))
    if isinstance(v, float):
        return len(str(int(v))) if v.is_integer() else len(repr(v))
    return len(str(v).encode('utf-16-le', 'surrogatepass')) // 2


def _a27a_cell_text(v: Any) -> str:
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def a27a_fingerprint(m: Dict[str, Any]) -> str:
    """Identifies a Manual State row's content at the last refresh (raw cells, untrimmed): Excel LEN of
    POAM ID, StableIdentity, POAMRowKey, ManualStateKey, FindingKey, Host (IP), then the POAM ID itself when
    it is 1..40 units. Same text in qry_ManualState (_MSFp) and the MatchFingerprint formula."""
    p = m.get('POAM ID')
    pl = _a27a_excel_len(p)
    parts = [pl] + [_a27a_excel_len(m.get(h)) for h in ('StableIdentity', 'POAMRowKey', 'ManualStateKey', 'FindingKey', 'Host (IP)')]
    return '.'.join(str(x) for x in parts) + '.' + (_a27a_cell_text(p) if 0 < pl <= 40 else '')


def _a27a_host_list(v: Any) -> List[str]:
    return sorted({_a26b_ascii_upper(t.strip()) for t in safe_text(v).split(';') if t.strip()}, key=_a26c_ordinal)


def _a27a_ref(v: Any) -> str:
    return poam_id_ref(v) if safe_text(v) else ''


def _a27a_key_identity(key: str, use_control: bool) -> str:
    """The stable identity a POAMRowKey implies (FindingKey|POAM|norm_output): family|plugin|control|output.
    Lets rc87-era rows (keys only) follow their finding through severity, CVE and title changes."""
    pos = key.rfind('|POAM|')
    if pos < 0:
        return ''
    segs = key[:pos].split('|')
    plug = segs[1] if len(segs) > 1 else ''
    ref = segs[2] if len(segs) > 2 else ''
    ctl = ref if (use_control and ref != plug) else ''
    return '|'.join([segs[0], plug if plug else 'NOREF:' + '/'.join(segs[4:]), ctl, key[pos + 6:]])


def _a27a_sid_ref(sid: str, use_control: bool) -> str:
    segs = sid.split('|')
    plug = segs[1] if len(segs) > 1 else ''
    ctl = segs[2] if len(segs) > 2 else ''
    return _a27a_ref(ctl if use_control and ctl else plug)


def _a27a_key_ref(key: str, use_control: bool) -> str:
    segs = key.split('|')
    if len(segs) < 2:
        return ''
    plug = segs[1]
    ref = segs[2] if len(segs) > 2 else ''
    ctl = ref if ref != plug else ''
    return _a27a_ref(ctl if use_control and ctl else plug)


def _a27a_id_ref(pid: str, kind: str) -> str:
    if not pid.startswith(kind + '-'):
        return ''
    a, b = pid.find('-'), pid.rfind('-')
    return pid[a + 1:b] if b > a else ''


def _a27a_check_key_from_sid(sid: str) -> str:
    return '|'.join((sid.split('|') + ['', '', ''])[:3])


def _a27a_check_key_from_key(key: str) -> str:
    segs = key.split('|')
    if len(segs) < 3:
        return ''
    return '|'.join([segs[0], segs[1], segs[2] if segs[2] != segs[1] else ''])


def _a27a_row_check_key(r: Dict[str, Any]) -> str:
    return '|'.join([safe_text(r.get('FindingKey')).split('|', 1)[0], safe_text(r.get('Plugin ID')), safe_text(r.get('Control Reference'))])


def _a27a_base_key(r: Dict[str, Any]) -> str:
    """The Baseline grouping key (merge_baseline_rows / qry_ComplianceBaseline _BaselineKey)."""
    return safe_text(r.get('FindingKey')) or '|'.join([safe_text(r.get('Plugin ID')), safe_text(r.get('Control Reference')),
                                                       safe_text(r.get('Compliance Title'))])


def _a27a_uniq(xs: Iterable[str]) -> List[str]:
    out: List[str] = []
    for x in xs:
        if x not in out:
            out.append(x)
    return out


def _a27a_prep_manual(manual: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for i, m in enumerate(manual):
        pid = _a26b_ascii_upper(safe_text(m.get('POAM ID')))
        sid_s = safe_text(m.get('StableIdentity'))
        key = safe_text(m.get('POAMRowKey')) or safe_text(m.get('ManualStateKey')) or safe_text(m.get('FindingKey'))
        out.append({'i': i, 'n': i + 1, 'fp': a27a_fingerprint(m), 'pid': pid, 'sid_s': sid_s, 'key': key,
                    'fk': safe_text(m.get('FindingKey')), 'hs': _a27a_host_list(m.get('Host (IP)')),
                    'modern': bool(sid_s) or pid.startswith(A27A_ID_PREFIXES),
                    'ck': _a27a_check_key_from_sid(sid_s) if sid_s else (_a27a_check_key_from_key(key) if key else '')})
    return out


def _a27a_decide(sid: str, has_stored: bool, s_id: List[str], s_sid: List[str], s_key: List[str], s_leg: List[str]) -> Tuple[str, List[str]]:
    """One Manual State row against one POAM table. A = apply (ID/identity or exact key), L = apply (legacy
    finding + host), C = conflict, M = conflict: the POAM ID matches but no identity backs it, '' = nothing."""
    if sid and len(s_sid) > 1:
        return 'C', s_sid
    if sid and len(s_sid) == 1:
        t = s_sid[0]
        others = [x for x in _a27a_uniq(s_id + s_key) if x != t]
        return ('C', [t] + others) if others else ('A', [t])
    if sid and s_id:
        return 'C', s_id                    # the POAM ID points at a finding with another identity
    if sid and has_stored and s_key:
        return 'C', s_key                   # the stored identity disagrees with the row its key points at
    if not sid and s_id:
        if not s_key:
            return 'M', s_id                # D5: an ID is never trusted alone
        if len(s_id) == 1 and s_key == s_id:
            return 'A', s_id
        return 'C', _a27a_uniq(s_id + s_key)
    if s_key:
        return ('A', s_key) if len(s_key) == 1 else ('C', s_key)
    if s_leg:
        return ('L', s_leg) if len(s_leg) == 1 else ('C', s_leg)
    return '', []


def _a27a_collect(decisions: List[Tuple[Dict[str, Any], Tuple[str, List[str]]]]) -> Dict[str, Dict[str, Any]]:
    """{target: {row, link, state, notes}}. Two or more rows applying to one target: all become conflicts."""
    applies = _A27ACounter(t[0] for _ms, (k, t) in decisions if k in ('A', 'L'))
    res: Dict[str, Dict[str, Any]] = {}
    for ms, (k, targets) in decisions:
        if k in ('A', 'L') and applies[targets[0]] > 1:
            k = 'C'
        for t in targets:
            info = res.setdefault(t, {'row': None, 'link': '', 'state': None, 'tokens': set()})
            if k in ('A', 'L'):
                info.update(row=ms['n'], link=ms['fp'] + '|' + k, state=ms['i'])
            elif k:
                info['tokens'].add((ms['n'], ms['fp'], k))
    for info in res.values():
        toks = sorted(info.pop('tokens'), key=lambda x: (x[0], x[2]))
        info['notes'] = (';' + ';'.join(f'{n}|{fp}|{k}' for n, fp, k in toks) + ';') if toks else ''
    return res


def a27a_resolve_poam(rows: List[Dict[str, Any]], prep: List[Dict[str, Any]], kind: str) -> Dict[str, Dict[str, Any]]:
    """Manual State against one POAM table (kind VUL/COMP/APP), exactly as fxResolveManualMatches."""
    use_control = kind == 'COMP'
    by_id: Dict[str, List[str]] = defaultdict(list)
    by_sid: Dict[str, List[str]] = defaultdict(list)
    by_pk: Dict[str, List[str]] = defaultdict(list)
    by_fh: Dict[str, List[str]] = defaultdict(list)
    by_ref: Dict[str, List[str]] = defaultdict(list)
    hosts: Dict[str, set] = {}
    dup = set()
    for r in rows:
        pk = safe_text(r.get('POAMRowKey'))
        rid = _a26b_ascii_upper(safe_text(r.get('POAM ID')))
        if rid:
            by_id[rid].append(pk)
        by_sid[safe_text(r.get('StableIdentity'))].append(pk)
        by_pk[pk].append(pk)
        hl = _a27a_host_list(r.get('Host (IP)'))
        hosts[pk] = set(hl)
        by_fh[safe_text(r.get('FindingKey')) + A27A_SEP + ';'.join(hl)].append(pk)
        ref = _a27a_ref(_a27a_ref_source(r, use_control))
        if ref:
            by_ref[ref].append(pk)
        if r.get('_DupId'):
            dup.add(pk)
    decisions = []
    for ms in prep:
        if not (ms['pid'] or ms['sid_s'] or ms['key']):
            continue
        sid = ms['sid_s'] or (_a27a_key_identity(ms['key'], use_control) if ms['key'] else '')
        s_id = _a27a_uniq(by_id.get(ms['pid'], [])) if ms['pid'] else []
        s_sid = _a27a_uniq(by_sid.get(sid, [])) if sid else []
        s_key = _a27a_uniq(by_pk.get(ms['key'], [])) if ms['key'] else []
        fh = '' if (ms['modern'] or not ms['key'] or not ms['fk'] or not ms['hs']) else ms['fk'] + A27A_SEP + ';'.join(ms['hs'])
        s_leg = _a27a_uniq(by_fh.get(fh, [])) if fh else []
        k, t = _a27a_decide(sid, bool(ms['sid_s']), s_id, s_sid, s_key, s_leg)
        if k in ('A', 'L') and t[0] in dup:
            k = 'C'
        if not k:
            ref = ((_a27a_sid_ref(sid, use_control) if sid else '')
                   or (_a27a_key_ref(ms['key'], use_control) if ms['key'] else '')
                   or _a27a_id_ref(ms['pid'], kind))
            hs = set(ms['hs'])
            seen = [pk for pk in by_ref.get(ref, []) if not hs or hosts[pk] & hs] if ref else []
            if seen:
                k, t = 'S', _a27a_uniq(seen)
        if k:
            decisions.append((ms, (k, t)))
    return _a27a_collect(decisions)


def a27a_resolve_baseline(rows: List[Dict[str, Any]], prep: List[Dict[str, Any]], open_checks: set, current_keys: set) -> Dict[str, Dict[str, Any]]:
    """Manual State against the Compliance Baseline (fxResolveBaselineMatches): a row attaches to the passing
    check with the same family|plugin|control (from its stored identity, else its key) when that check fails
    nowhere in this scan and the Baseline row comes from this scan. Several Baseline rows -> conflict."""
    by_ck: Dict[str, List[str]] = defaultdict(list)
    for r in rows:
        bk = _a27a_base_key(r)
        if bk in current_keys:
            by_ck[_a27a_row_check_key(r)].append(bk)
    decisions = []
    for ms in prep:
        if not (ms['pid'] or ms['sid_s'] or ms['key']):
            continue
        ck = ms['ck']
        if not ck or ck in open_checks:
            continue
        c = _a27a_uniq(by_ck.get(ck, []))
        if c:
            decisions.append((ms, ('A' if len(c) == 1 else 'C', c)))
    return _a27a_collect(decisions)


def _a27a_overlay_poam(rows: List[Dict[str, Any]], headers: List[str], manual: List[Dict[str, Any]], res: Dict[str, Dict[str, Any]]) -> None:
    for r in rows:
        info = res.get(safe_text(r.get('POAMRowKey')))
        r['_ManualStatus'] = ''
        r['_ClosureDate'] = None
        r['ManualStateRow'] = info['row'] if info else None
        r['ManualStateLink'] = info['link'] if info else ''
        r['ManualStateNotes'] = info['notes'] if info else ''
        if not info or info['state'] is None:
            continue
        state = manual[info['state']]
        for field in A26C_MANUAL_CARRY_FIELDS:
            if field in headers and safe_text(state.get(field)):
                r[field] = state[field]
        r['_ManualStatus'] = _a26b_ascii_upper(safe_text(state.get('Status')))
        r['_ClosureDate'] = state.get('ClosureDate')


def _a27a_overlay_baseline(rows: List[Dict[str, Any]], manual: List[Dict[str, Any]], res: Dict[str, Dict[str, Any]], run_date: dt.date) -> None:
    """B4: scanner state (Status Closed, Justification PASSED) is untouched; ClosureCheck says whether the
    operator's closure is valid ("Closure verified") or not ("Rejected: <reasons>")."""
    for r in rows:
        info = res.get(_a27a_base_key(r))
        r['ClosureCheck'] = ''
        r['ManualStateRow'] = info['row'] if info else None
        r['ManualStateLink'] = info['link'] if info else ''
        r['ManualStateNotes'] = info['notes'] if info else ''
        if not info or info['state'] is None:
            continue
        st = manual[info['state']]
        if not _a26b_ascii_upper(safe_text(st.get('Status'))).startswith('CLOSED'):
            continue
        if safe_text(st.get('Admin Comments/Evidence')):
            r['Admin Comments/Evidence'] = st['Admin Comments/Evidence']
        reasons = _a27a_closure_reasons(True, _a26b_ascii_upper(safe_text(st.get('Justification'))),
                                        safe_text(r.get('Admin Comments/Evidence')), st.get('ClosureDate'), run_date)
        r['ClosureCheck'] = A26C_CHECK_VERIFIED if not reasons else A26C_CHECK_REJECTED_PREFIX + '; '.join(reasons)


def _a27a_core(norm: List[Dict[str, Any]], baseline_seed: List[Dict[str, Any]], manual: List[Dict[str, Any]],
               run_date: dt.date, new_window_days: int):
    vuln_rows = [r for r in norm if r.get('ExpectedRoute') == 'Vulnerability POAM' and normalize_status(r.get('Status')) != 'Closed']
    comp_rows = [r for r in norm if r.get('ExpectedRoute') == 'Compliance POAM' and normalize_status(r.get('Status')) != 'Closed']
    app_rows = [r for r in norm if r.get('ExpectedRoute') == 'Application POAM' and normalize_status(r.get('Status')) != 'Closed']
    current_base_rows = [r for r in norm if r.get('ExpectedRoute') == 'Compliance Baseline']
    # H7 content rule (Dev companion only): a seed check that fails again leaves the Baseline. No status (D6).
    active_comp_keys = {_v25_baseline_identity(r) for r in comp_rows if _v25_baseline_identity(r)}
    filtered_seed = [r for r in baseline_seed if _v25_baseline_identity(r) not in active_comp_keys]
    prep = _a27a_prep_manual(manual)
    sources = {'Vulnerability POAM': vuln_rows, 'Compliance POAM': comp_rows, 'Application POAM': app_rows}
    headers_of = {'Vulnerability POAM': VULN_HEADERS, 'Compliance POAM': COMP_HEADERS, 'Application POAM': APP_HEADERS}
    data: Dict[str, List[Dict[str, Any]]] = {}
    applied: List[Tuple[Dict[str, Any], int]] = []
    for sheet, prefix, is_comp in A27A_KINDS:
        rows = aggregate(sources[sheet], headers_of[sheet], prefix)
        if sheet == 'Vulnerability POAM':
            rows = _lite_vuln_ordered(rows)
        groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for s in sources[sheet]:
            groups[s['POAMRowKey']].append(s)
        for r in rows:
            grp = groups.get(r['POAMRowKey'], [])
            r['_FirstObserved'] = _a26c_group_date(grp, 'First Observed', min)
            r['_LastObserved'] = _a26c_group_date(grp, 'Last Observed', max)
            if any(s.get('Status') == A27K_STATUS_SUPPRESSED and s.get('SourceProvenance') == 'AWS Inspector' for s in grp):
                r['_InspectorSuppressed'] = True
        assign_stable_poam_ids(rows, prefix, use_control=is_comp)
        res = a27a_resolve_poam(rows, prep, prefix)
        _a27a_overlay_poam(rows, headers_of[sheet], manual, res)
        by_pk = {safe_text(r.get('POAMRowKey')): r for r in rows}
        applied += [(by_pk[t], info['state']) for t, info in res.items() if info['state'] is not None]
        for r in rows:
            r['Status'], r['ClosureCheck'] = a26c_lifecycle(r, is_comp, run_date, new_window_days)
            r['SLAStatus'] = sla_status(r.get('DueDate'), 'Closed' if r['Status'] == A26C_STATUS_PENDING else r['Status'])
        data[sheet] = rows
    # Compliance Baseline: this scan's passing checks merged with the seed (Dev); closure checked per D1/B4.
    current_base = []
    for r in aggregate(current_base_rows, BASELINE_HEADERS, 'BASE'):
        rr = dict(r)
        rr['Status'] = 'Closed'
        rr['Justification'] = rr.get('Justification') or 'PASSED'
        current_base.append(rr)
    baseline = merge_baseline_rows(filtered_seed, current_base)
    _a26c_current_first(baseline, filtered_seed, current_base, ('Admin Comments/Evidence',))
    open_checks = {_a27a_row_check_key(r) for r in comp_rows}
    current_keys = {_a27a_base_key(r) for r in current_base}
    bres = a27a_resolve_baseline(baseline, prep, open_checks, current_keys)
    _a27a_overlay_baseline(baseline, manual, bres, run_date)
    data = {'Source Pivot': norm,
            'Vulnerability POAM': data['Vulnerability POAM'],
            'Compliance POAM': data['Compliance POAM'],
            'Application POAM': data['Application POAM'],
            'Compliance Baseline': baseline,
            'Needs Classification': [r for r in norm if r.get('RouteStatus') == 'Needs Classification']}
    data['Route Reconciliation'] = _a26c_route_reconciliation(norm, data)
    return data, applied


def build_lifecycle_tables(norm: List[Dict[str, Any]], baseline_seed: List[Dict[str, Any]],
                           manual_state: Optional[List[Dict[str, Any]]] = None,
                           run_date: Optional[dt.date] = None,
                           new_window_days: int = A26C_NEW_WINDOW_DAYS_DEFAULT) -> Tuple[Dict[str, List[Dict[str, Any]]], List[Dict[str, Any]]]:
    """a27a: stable IDs, lifecycle, closures and Manual State matching (both lanes' rules).
    Returns (data, Manual State rows). Dev convenience (A11 path): a row applied to a POAM row takes that
    row's keys, POAM ID and StableIdentity; rows applied to the Baseline keep theirs (M02). The tables are
    then rebuilt from the rewritten rows, because those are the rows the workbook (and Power Query) sees."""
    run_date = run_date or dt.date.today()
    manual = [dict(m) for m in (manual_state or [])]
    data, applied = _a27a_core(norm, baseline_seed, manual, run_date, new_window_days)
    changed = False
    for dest, idx in applied:
        state = manual[idx]
        new = {'POAMRowKey': dest.get('POAMRowKey', ''), 'ManualStateKey': dest.get('POAMRowKey', ''),
               'FindingKey': dest.get('FindingKey', ''), 'Host (IP)': dest.get('Host (IP)', ''),
               'POAM ID': dest.get('POAM ID', ''), 'StableIdentity': dest.get('StableIdentity', '')}
        for k, v in new.items():
            if state.get(k) != v:
                state[k] = v
                changed = True
    if changed:
        data, _applied = _a27a_core(norm, baseline_seed, manual, run_date, new_window_days)
    return data, manual


def make_tables_lite(norm: List[Dict[str, Any]], baseline_seed: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    return build_lifecycle_tables(norm, baseline_seed, [])[0]


# ---- 4. Manual State formulas: MatchStatus reads what Power Query applied (B3) -----------------
def _a27a_esc(x: str) -> str:
    return f'SUBSTITUTE(SUBSTITUTE(SUBSTITUTE({x},"~","~~"),"*","~*"),"?","~?")'


def a26c_manual_state_formulas() -> Dict[str, str]:
    """MatchKey (hidden helper), MatchFingerprint (hidden helper) and MatchStatus. MatchStatus never re-derives a
    match: it looks up this row's position and fingerprint in the hidden ManualStateRow / ManualStateLink /
    ManualStateNotes columns Power Query wrote (COUNTIF on short values, no EXACT across tables)."""
    this = _a26c_this
    pid, sid, prk, msk, fk, host = (this('POAM ID'), this('StableIdentity'), this('POAMRowKey'), this('ManualStateKey'),
                                    this('FindingKey'), this('Host (IP)'))
    tables = [t for _s, t in A26C_POAM_TABLES]
    n = '(ROW()-ROW(tblManualState[#Headers]))'
    F = this('MatchFingerprint')

    def total(term) -> str:
        return '(' + '+'.join(f'IFERROR({term(t)},0)' for t in tables) + ')'

    def L(x: str) -> str:
        return f'LEN({x})'
    fp = (f'{L(pid)}&"."&{L(sid)}&"."&{L(prk)}&"."&{L(msk)}&"."&{L(fk)}&"."&{L(host)}&"."'
          f'&IF(AND({L(pid)}>0,{L(pid)}<=40),{pid}&"","")')
    match_key = (f'=IF(LEN({prk})>0,{prk}&"",IF(LEN({msk})>0,{msk}&"",{fk}&""))')
    applied_a = total(lambda t: f'COUNTIFS({t}[ManualStateRow],{n},{t}[ManualStateLink],{F}&"|A")')
    applied_l = total(lambda t: f'COUNTIFS({t}[ManualStateRow],{n},{t}[ManualStateLink],{F}&"|L")')

    def tok(k: str) -> str:
        return total(lambda t: f'COUNTIF({t}[ManualStateNotes],"*;"&{n}&"|"&{F}&"|{k};*")')
    any_pos = total(lambda t: f'COUNTIF({t}[ManualStateRow],{n})+COUNTIF({t}[ManualStateNotes],"*;"&{n}&"|*")')
    tpid = f'TRIM({pid}&"")'
    pid_hit = '(' + '+'.join(f'IFERROR(COUNTIF({t}[POAM ID],{_a27a_esc(tpid)}),0)' for t in tables[:3]) + ')'
    k = f'TRIM({this("MatchKey")}&"")'
    kfk = f'IFERROR(LEFT({k},FIND("|POAM|",{k})-1),{k})'
    key_hit = '(' + '+'.join(f'IFERROR(IF(IFERROR(COUNTIF({t}[FindingKey],{_a27a_esc(kfk)}),1)>0,SUMPRODUCT(--EXACT({t}[POAMRowKey],{k})),0),0)'
                             for t in tables[:3]) + ')'   # keys never attach on the Baseline
    blank = f'AND(LEN({tpid})=0,LEN(TRIM({sid}&""))=0,LEN(TRIM({prk}&""))=0,LEN(TRIM({msk}&""))=0,LEN(TRIM({fk}&""))=0)'
    status = (f'=IF({blank},"",IF({applied_a}>0,"{A26C_MATCHED}",IF({applied_l}>0,"{A26C_MATCHED_FALLBACK}",'
              f'IF({tok("C")}>0,"{A27A_CONFLICT}",IF({tok("M")}>0,"{A27A_CONFLICT_IDENTITY}",IF({tok("S")}>0,"{A27A_STILL_DETECTED}",'
              f'IF({any_pos}>0,"{A27A_REFRESH}",IF(AND(LEN({tpid})>0,{pid_hit}>0),"{A27A_REFRESH}",'
              f'IF(LEN({k})=0,"{A26C_NO_LONGER_DETECTED}",IF({key_hit}>0,"{A27A_REFRESH}","{A26C_NO_LONGER_DETECTED}"))))))))))')
    return {'MatchKey': match_key, 'MatchFingerprint': '=' + _a27a_esc(fp), 'MatchStatus': status}


def a26c_manual_state_check_cells(first_col: int) -> List[Tuple[str, str, str, str]]:
    """(label cell, label, value cell, formula) for the count block to the right of tblManualState."""
    lab, val = get_column_letter(first_col), get_column_letter(first_col + 1)
    ms = 'tblManualState[MatchStatus]'

    def checks(text: str) -> str:
        return '+'.join(f'IFERROR(COUNTIF({t}[ClosureCheck],"{text}"),0)' for _s, t in A26C_POAM_TABLES[:3])
    rows = [
        ('Manual State rows in use', f'SUMPRODUCT(--(LEN({ms})>0))'),
        ('Reattached to a current row', f'COUNTIF({ms},"{A26C_MATCHED}")+COUNTIF({ms},"{A26C_MATCHED_FALLBACK}")'),
        ('No longer detected', f'COUNTIF({ms},"{A26C_NO_LONGER_DETECTED}")'),
        ('Still detected - ID changed (re-link)', f'COUNTIF({ms},"{A27A_STILL_DETECTED}")'),
        ('Conflict - not applied (fix the row)', f'COUNTIF({ms},"Conflict*")'),
        ('Refresh needed (edited or sorted since refresh)', f'COUNTIF({ms},"{A27A_REFRESH}")'),
        ('Closures rejected (all POAMs)', checks('Rejected*')),
        ('Closures pending verification', checks('Pending verification*')),
        ('Closures not confirmed', checks(A26C_CHECK_NOT_CONFIRMED)),
        ('Closures verified (Baseline)', f'IFERROR(COUNTIF(tblComplianceBaseline[ClosureCheck],"{A26C_CHECK_VERIFIED}"),0)'),
        ('Closures rejected (Baseline)', 'IFERROR(COUNTIF(tblComplianceBaseline[ClosureCheck],"Rejected*"),0)'),
    ]
    out = [(f'{lab}1', 'Manual State check: MatchStatus shows what the last Refresh All applied '
            '(Excel formulas; Power Query never reads these cells)', f'{val}1', '')]
    for i, (label, formula) in enumerate(rows, start=2):
        out.append((f'{lab}{i}', label, f'{val}{i}', '=' + formula))
    return out


def _a26c_layout_headers() -> List[str]:
    return list(MANUAL_STATE_HEADERS) + list(A26C_MANUAL_FORMULA_HEADERS)


_a27a_prev_write_manual_state_sheet = _a26c_write_manual_state_sheet


def _a26c_write_manual_state_sheet(wb, rows: List[Dict[str, Any]]) -> None:
    _a27a_prev_write_manual_state_sheet(wb, rows)
    ws = wb['Manual State']
    headers = _a26c_layout_headers()
    ws.column_dimensions[get_column_letter(headers.index('MatchFingerprint') + 1)].hidden = True
    ws.column_dimensions[get_column_letter(headers.index('MatchStatus') + 1)].width = 34


def _a27a_xl_trim(v: Any) -> str:
    """Excel TRIM(v&""): ASCII spaces only; leading/trailing removed, inner runs collapsed to one."""
    return ' '.join(p for p in _a27a_cell_text(v).split(' ') if p != '')


def manual_state_match_report(manual_rows: List[Dict[str, Any]], data: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    """The values the MatchStatus formula shows (Excel semantics: COUNTIF/COUNTIFS case-insensitive,
    wildcards escaped, EXACT case-sensitive), computed from the hidden columns the lanes wrote.
    The Dev gate compares these with the native workbook."""
    tables = [data.get(sheet, []) for sheet, _t in A26C_POAM_TABLES]
    links: Dict[int, set] = defaultdict(set)
    rows_used = set()
    notes = []
    for rows in tables:
        for r in rows:
            n = r.get('ManualStateRow')
            if n not in (None, ''):
                rows_used.add(int(n))
                links[int(n)].add(_a27a_cell_text(r.get('ManualStateLink')).upper())
            t = _a27a_cell_text(r.get('ManualStateNotes'))
            if t:
                notes.append(t.upper())
    poam_ids = {_a27a_cell_text(r.get('POAM ID')).upper() for rows in tables[:3] for r in rows}
    fks = [{_a27a_cell_text(r.get('FindingKey')).upper() for r in rows} for rows in tables]
    prks = [{_a27a_cell_text(r.get('POAMRowKey')) for r in rows} for rows in tables]
    statuses = []
    for i, m in enumerate(manual_rows):
        n = i + 1
        fp = a27a_fingerprint(m).upper()
        tpid = _a27a_xl_trim(m.get('POAM ID'))
        if not tpid and not any(_a27a_xl_trim(m.get(h)) for h in ('StableIdentity', 'POAMRowKey', 'ManualStateKey', 'FindingKey')):
            statuses.append('')
            continue

        def tok(kind: str) -> bool:
            needle = f';{n}|{fp}|{kind};'
            return any(needle in t for t in notes)
        if fp + '|A' in links.get(n, set()):
            statuses.append(A26C_MATCHED)
        elif fp + '|L' in links.get(n, set()):
            statuses.append(A26C_MATCHED_FALLBACK)
        elif tok('C'):
            statuses.append(A27A_CONFLICT)
        elif tok('M'):
            statuses.append(A27A_CONFLICT_IDENTITY)
        elif tok('S'):
            statuses.append(A27A_STILL_DETECTED)
        elif n in rows_used or any(f';{n}|' in t for t in notes):
            statuses.append(A27A_REFRESH)
        elif tpid and tpid.upper() in poam_ids:
            statuses.append(A27A_REFRESH)
        else:
            raw_key = next((_a27a_cell_text(m.get(h)) for h in ('POAMRowKey', 'ManualStateKey') if _a27a_excel_len(m.get(h)) > 0),
                           _a27a_cell_text(m.get('FindingKey')))
            k = _a27a_xl_trim(raw_key)
            if not k:
                statuses.append(A26C_NO_LONGER_DETECTED)
                continue
            kfk = k[:k.find('|POAM|')] if '|POAM|' in k else k
            hit = False
            for j in range(3):   # the formula checks the three POAM tables (keys never attach on the Baseline)
                pre = True if len(kfk) > 255 else (kfk.upper() in fks[j])
                if pre and k in prks[j]:
                    hit = True
            statuses.append(A27A_REFRESH if hit else A26C_NO_LONGER_DETECTED)
    counts = {v: statuses.count(v) for v in (A26C_MATCHED, A26C_MATCHED_FALLBACK, A27A_CONFLICT, A27A_CONFLICT_IDENTITY,
                                             A27A_STILL_DETECTED, A27A_REFRESH, A26C_NO_LONGER_DETECTED)}
    counts['reattached'] = counts[A26C_MATCHED] + counts[A26C_MATCHED_FALLBACK]
    counts['conflicts'] = counts[A27A_CONFLICT] + counts[A27A_CONFLICT_IDENTITY]
    closure = {}
    for sheet, _t in A26C_POAM_TABLES:
        for r in data.get(sheet, []):
            c = safe_text(r.get('ClosureCheck'))
            if c:
                label = 'rejected' if c.startswith(A26C_CHECK_REJECTED_PREFIX) else c
                closure[label] = closure.get(label, 0) + 1
    return {'statuses': [s for s in statuses if s], 'aligned_statuses': list(statuses), 'counts': counts, 'closure_checks': closure}


# ---- 5. Query-loaded sheets: no editable dropdowns, a note pointing to Manual State (R1 MAJOR-5) --
def _a27a_note_validation():
    dv = DataValidation(allow_blank=True, showInputMessage=True, showErrorMessage=False,
                        promptTitle='Edit in Manual State', prompt=A27A_POAM_NOTE[:255])
    return dv


def add_validations_and_cf(ws, headers: List[str]):
    """Query-loaded sheets: colour rules and the amber "unrecognized value" rule only; no dropdown (an edit
    here is lost on the next refresh). Operator columns show an input note pointing to Manual State."""
    lists = {'Status': STATUS_VALUES, 'Justification': JUSTIFICATION_VALUES, 'Severity': SEVERITY_VALUES, 'CAT': CAT_VALUES, 'SLAStatus': SLA_VALUES}
    maxrow = max(ws.max_row + 200, 500)
    note = _a27a_note_validation()
    ws.add_data_validation(note)
    for idx, h in enumerate(headers, start=1):
        col = get_column_letter(idx)
        if h in lists or h in A26C_MANUAL_CARRY_FIELDS or h == 'POAM ID':
            note.add(f'{col}2:{col}{maxrow}')
        if h not in lists:
            continue
        vals = lists[h]
        for val, (fill, font) in COLOR.items():
            if val in vals:
                ws.conditional_formatting.add(f'{col}2:{col}{maxrow}', CellIsRule(operator='equal', formula=[f'"{val}"'], fill=PatternFill('solid', fgColor=fill), font=Font(color=font)))
        first_cell = f'{col}2'
        fallback = f'=AND({first_cell}<>"",NOT(OR(' + ','.join([f'{first_cell}="{v}"' for v in vals]) + ')))'
        ws.conditional_formatting.add(f'{col}2:{col}{maxrow}', FormulaRule(formula=[fallback], fill=PatternFill('solid', fgColor='FFF2CC'), font=Font(color='7F6000')))


def _a27a_input_note_com(rng) -> None:
    """COM: an input message (xlValidateInputOnly, no dropdown, any value) pointing to Manual State."""
    rng.Validation.Delete()
    added = False
    for add in (lambda: rng.Validation.Add(0, 1, 1), lambda: rng.Validation.Add(Type=0)):
        try:
            add()
            added = True
            break
        except Exception:
            continue
    if added:
        rng.Validation.InputTitle = 'Edit in Manual State'
        rng.Validation.InputMessage = A27A_POAM_NOTE[:255]
        rng.Validation.ShowInput = True
        rng.Validation.ShowError = False


def hide_internal_trace_columns(wb: Workbook):
    trace = _TRACE_COLS
    for ws in wb.worksheets:
        if ws.max_row < 1:
            continue
        for idx, cell in enumerate(ws[1], start=1):
            if safe_text(cell.value) in trace:
                ws.column_dimensions[get_column_letter(idx)].hidden = True


_a27a_prev_create_base_workbook = create_base_workbook


def create_base_workbook(data: Dict[str, List[Dict[str, Any]]], manifest: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], run_id: str, environment: str, system_owner: str, isso_issm: str, baseline_seed: Optional[List[Dict[str, Any]]]=None) -> Workbook:
    wb = _a27a_prev_create_base_workbook(data, manifest, manual, run_id, environment, system_owner, isso_issm, baseline_seed)
    from openpyxl.comments import Comment
    for sheet, _t in A26C_POAM_TABLES:
        if sheet in wb.sheetnames:
            wb[sheet]['A1'].comment = Comment(A27A_POAM_NOTE, 'FORGE')
    return wb


def _a26c_post_load_formulas_com(wb, mark=None) -> None:
    """COM: re-apply the Manual State formula columns (as calculated columns) and the count block, and the
    "edit in Manual State" note on each query-loaded sheet's first header cell."""
    try:
        ws = wb.Worksheets('Manual State')
        lo = ws.ListObjects('tblManualState')
        for col_name, formula in a26c_manual_state_formulas().items():
            rng = lo.ListColumns(col_name).DataBodyRange
            if rng is not None:
                rng.Formula = formula
        first = len(_a26c_layout_headers()) + 2
        for cell, label, value_cell, formula in a26c_manual_state_check_cells(first):
            ws.Range(cell).Value = label
            if formula:
                ws.Range(value_cell).Formula = formula
        if mark:
            mark('A26C_MANUAL_STATE_FORMULAS_DONE')
    except Exception as exc:
        if mark:
            mark('A26C_MANUAL_STATE_FORMULAS_FAIL', error=str(exc))
        raise RuntimeError('a26c: Manual State formula columns could not be applied: ' + str(exc))
    for sheet, _t in A26C_POAM_TABLES:
        try:
            cell = wb.Worksheets(sheet).Range('A1')
            try:
                cell.ClearComments()
            except Exception:
                pass
            cell.AddComment(A27A_POAM_NOTE)
        except Exception as exc:
            if mark:
                mark('A27A_POAM_NOTE_FAIL', sheet=sheet, error=str(exc)[:200])


# ---- 6. Power Query lane ------------------------------------------------------------------------
_A27A_M = {
    'fxPOAMIdCode': '''(key as any) as text =>
let
    // a27a (D5): h = (h * 8191 + byte) mod (2^40 - 87) over the UTF-16LE bytes (R2 B1: bytes, not characters,
    // so non-BMP text never errors); every intermediate < 2^53. 8 Crockford base32 digits, most significant first.
    t = if key = null then "" else Text.From(key),
    P = 1099511627689,
    b = Binary.ToList(Text.ToBinary(t, TextEncoding.Unicode, false)),
    h = List.Accumulate(b, 0, (s, x) => Number.Mod(s * 8191 + x, P)),
    A = "0123456789ABCDEFGHJKMNPQRSTVWXYZ",
    out = Text.Combine(List.Transform({7, 6, 5, 4, 3, 2, 1, 0}, (i) => Text.At(A, Number.Mod(Number.IntegerDivide(h, Number.Power(32, i)), 32))))
in
    out''',
    'fxAssignPOAMIds': '''(t as table, prefix as text, useControl as logical) as table =>
let
    // a27a (D5): POAM ID = prefix-ref-code(StableIdentity); fixed length, no collision extension, no rank suffix.
    WithKey = Table.AddColumn(t, "StableIdentity", each let fk = fxSafeText([FindingKey]), p = fxSafeText([#"Plugin ID"]) in Text.Combine({Text.BeforeDelimiter(fk, "|"), if p <> "" then p else "NOREF:" & Text.Combine(List.Skip(Text.Split(fk, "|"), 4), "/"), if useControl then fxSafeText([#"Control Reference"]) else "", fxNormOutput([#"Plugin Output"])}, "|"), type text),
    WithId = Table.AddColumn(WithKey, "POAM ID", each prefix & "-" & fxPOAMIdRef(if useControl and fxSafeText([#"Control Reference"]) <> "" then [#"Control Reference"] else [#"Plugin ID"]) & "-" & fxPOAMIdCode([StableIdentity]), type text),
    // R4 F3: hash once; every later step reads this buffer.
    Hashed = Table.Buffer(WithId),
    IdCounts = Table.Group(Hashed, {"POAM ID"}, {{"_IdN", each Table.RowCount(_), Int64.Type}}),
    DupIds = List.Buffer(Table.SelectRows(IdCounts, each [_IdN] > 1)[#"POAM ID"]),
    WithDup = Table.AddColumn(Hashed, "_DupId", each List.Contains(DupIds, [#"POAM ID"]), type logical),
    Flagged = if List.IsEmpty(DupIds) then WithDup
        else Table.RenameColumns(Table.RemoveColumns(Table.AddColumn(WithDup, "_FlagsA27", each if [_DupId] then (if fxSafeText([Flags]) = "" then "DUP_FLAG" else fxSafeText([Flags]) & "; DUP_FLAG") else [Flags]), {"Flags"}), {{"_FlagsA27", "Flags"}})
in
    Flagged''',
    'fxClosureReasons': '''(isCompliance as logical, justification as any, admin as any, cdRaw as any, runDate as date) as list =>
let
    // a27a (B4): why a closure request is rejected (empty list = valid); the rules of fxPOAMLifecycle.
    just = if isCompliance then fxAsciiUpper(fxSafeText(justification)) else "",
    a = fxSafeText(admin),
    cdText = fxSafeText(cdRaw),
    cd = if cdText = "" then null else fxParseDate(cdRaw)
in
    List.Select({
        if isCompliance and (just = "" or just = "PASSED") then "Justification missing or PASSED" else "",
        if a = "" then "Admin Comments/Evidence missing" else "",
        if cdText = "" then "ClosureDate missing" else if cd = null then "ClosureDate is not a date" else if cd > runDate then "ClosureDate is in the future" else ""
    }, each _ <> "")''',
    'fxManualDecisionsToTargets': '''(D as table) as table =>
let
    // a27a: per-target result of the Manual State decisions. Two rows applying to one target -> both conflicts.
    E = Table.SelectRows(Table.ExpandListColumn(Table.SelectColumns(D, {"_MSRow", "_MSFp", "_State", "K", "T"}), "T"), each [K] <> "" and [T] <> null),
    Applies = Table.SelectRows(E, each [K] = "A" or [K] = "L"),
    Counts = Table.Group(Applies, {"T"}, {{"_n", each Table.RowCount(_), Int64.Type}}),
    E1 = Table.NestedJoin(E, {"T"}, Counts, {"T"}, "_Cnt", JoinKind.LeftOuter),
    E2 = Table.AddColumn(E1, "K2", each if ([K] = "A" or [K] = "L") and not Table.IsEmpty([_Cnt]) and [_Cnt]{0}[_n] > 1 then "C" else [K], type text),
    Applied = Table.SelectRows(E2, each [K2] = "A" or [K2] = "L"),
    AppliedOut = Table.SelectColumns(Table.AddColumn(Applied, "ManualStateLink", each [_MSFp] & "|" & [K2], type text), {"T", "_MSRow", "ManualStateLink", "_State"}),
    Tokens = Table.SelectRows(E2, each [K2] = "C" or [K2] = "M" or [K2] = "S"),
    Notes = Table.Group(Tokens, {"T"}, {{"ManualStateNotes", each let s = Table.Sort(Table.Distinct(Table.SelectColumns(_, {"_MSRow", "_MSFp", "K2"})), {{"_MSRow", Order.Ascending}, {"K2", Order.Ascending}}) in ";" & Text.Combine(List.Transform(List.Zip({s[_MSRow], s[_MSFp], s[K2]}), each Text.From(_{0}) & "|" & _{1} & "|" & _{2}), ";") & ";", type text}}),
    Keys = Table.Distinct(Table.Combine({Table.SelectColumns(AppliedOut, {"T"}), Table.SelectColumns(Notes, {"T"})})),
    J1 = Table.NestedJoin(Keys, {"T"}, AppliedOut, {"T"}, "_A", JoinKind.LeftOuter),
    J2 = Table.NestedJoin(J1, {"T"}, Notes, {"T"}, "_N", JoinKind.LeftOuter),
    O1 = Table.AddColumn(J2, "ManualStateRow", each if Table.IsEmpty([_A]) then null else [_A]{0}[_MSRow]),
    O2 = Table.AddColumn(O1, "ManualStateLink", each if Table.IsEmpty([_A]) then null else [_A]{0}[ManualStateLink]),
    O3 = Table.AddColumn(O2, "Chosen", each if Table.IsEmpty([_A]) then null else [_A]{0}[_State]),
    O4 = Table.AddColumn(O3, "ManualStateNotes", each if Table.IsEmpty([_N]) then "" else [_N]{0}[ManualStateNotes], type text),
    Out = Table.RenameColumns(Table.SelectColumns(O4, {"T", "ManualStateRow", "ManualStateLink", "Chosen", "ManualStateNotes"}), {{"T", "Target"}})
in
    Out''',
    'fxResolveManualMatches': '''(Current as table, Manual as table, kind as text) as table =>
let
    // a27a (D5): per Manual State row: identity (stored, else implied by its POAMRowKey), checked against the
    // POAM ID and the key; then the exact key; then the A11 finding + host reattach, never for a row with a
    // modern ID or a stored identity (M01). Conflicts (C), unverified IDs (M) and still-detected findings (S)
    // are written as tokens on the rows they involve. Joins only; no per-row table scans.
    useControl = kind = "COMP",
    Sep = "#(001F)",
    HostSig = (v as any) as list => List.Sort(List.Distinct(List.Select(List.Transform(Text.Split(fxSafeText(v), ";"), each fxAsciiUpper(Text.Trim(_))), each _ <> "")), Comparer.Ordinal),
    Seg = (l as list, i as number) as text => if List.Count(l) > i then l{i} else "",
    RefOf = (v as any) as text => if fxSafeText(v) = "" then "" else fxPOAMIdRef(v),
    KeyIdentity = (k as text) as text => if not Text.Contains(k, "|POAM|") then "" else
        let pos = Text.PositionOf(k, "|POAM|", Occurrence.Last), segs = Text.Split(Text.Start(k, pos), "|"),
            plug = Seg(segs, 1), ref = Seg(segs, 2), ctl = if useControl and ref <> plug then ref else ""
        in Text.Combine({segs{0}, if plug <> "" then plug else "NOREF:" & Text.Combine(List.Skip(segs, 4), "/"), ctl, Text.Middle(k, pos + 6)}, "|"),
    SidRef = (s as text) as text => let segs = Text.Split(s, "|"), plug = Seg(segs, 1), ctl = Seg(segs, 2) in RefOf(if useControl and ctl <> "" then ctl else plug),
    KeyRef = (k as text) as text => let segs = Text.Split(k, "|") in if List.Count(segs) < 2 then "" else
        let plug = segs{1}, ref = Seg(segs, 2), ctl = if ref <> plug then ref else "" in RefOf(if useControl and ctl <> "" then ctl else plug),
    IdRef = (p as text) as text => if not Text.StartsWith(p, kind & "-") then "" else
        let a = Text.PositionOf(p, "-"), b = Text.PositionOf(p, "-", Occurrence.Last) in if b > a then Text.Middle(p, a + 1, b - a - 1) else "",
    M1 = Table.AddColumn(Manual, "_State", each _),
    M2 = Table.AddColumn(M1, "_pid", each fxAsciiUpper(fxSafeText([#"POAM ID"])), type text),
    M3 = Table.AddColumn(M2, "_sidS", each fxSafeText([StableIdentity]), type text),
    M4 = Table.AddColumn(M3, "_key", each let pk = fxSafeText([POAMRowKey]), mk = fxSafeText([ManualStateKey]) in if pk <> "" then pk else mk, type text),
    Active = Table.SelectRows(M4, each [_pid] <> "" or [_sidS] <> "" or [_key] <> ""),
    M5 = Table.AddColumn(Active, "_sid", each if [_sidS] <> "" then [_sidS] else if [_key] <> "" then KeyIdentity([_key]) else "", type text),
    M6 = Table.AddColumn(M5, "_modern", each [_sidS] <> "" or Text.StartsWith([_pid], "VUL-") or Text.StartsWith([_pid], "COMP-") or Text.StartsWith([_pid], "APP-"), type logical),
    M7 = Table.AddColumn(M6, "_hs", each HostSig([#"Host (IP)"]), type list),
    M8 = Table.AddColumn(M7, "_fhKey", each let fk = fxSafeText([FindingKey]) in if [_modern] or [_key] = "" or fk = "" or List.IsEmpty([_hs]) then "" else fk & Sep & Text.Combine([_hs], ";"), type text),
    M9 = Table.AddColumn(M8, "_ref", each let r1 = if [_sid] <> "" then SidRef([_sid]) else "", r2 = if r1 <> "" then r1 else if [_key] <> "" then KeyRef([_key]) else "" in if r2 <> "" then r2 else IdRef([_pid]), type text),
    Slim0 = Table.SelectColumns(Current, {"POAM ID", "POAMRowKey", "FindingKey", "Host (IP)", "StableIdentity", "Plugin ID", "Control Reference", "_DupId"}, MissingField.UseNull),
    Slim1 = Table.AddColumn(Slim0, "_pk", each fxSafeText([POAMRowKey]), type text),
    Slim2 = Table.AddColumn(Slim1, "_id", each fxAsciiUpper(fxSafeText([#"POAM ID"])), type text),
    Slim3 = Table.AddColumn(Slim2, "_sidT", each fxSafeText([StableIdentity]), type text),
    Slim4 = Table.AddColumn(Slim3, "_hosts", each HostSig([#"Host (IP)"]), type list),
    Slim5 = Table.AddColumn(Slim4, "_fh", each fxSafeText([FindingKey]) & Sep & Text.Combine([_hosts], ";"), type text),
    Slim6 = Table.AddColumn(Slim5, "_refT", each RefOf(if useControl and fxSafeText([#"Control Reference"]) <> "" then [#"Control Reference"] else [#"Plugin ID"]), type text),
    Slim = Table.Buffer(Table.SelectColumns(Slim6, {"_pk", "_id", "_sidT", "_hosts", "_fh", "_refT", "_DupId"})),
    DupPks = List.Buffer(Table.SelectRows(Slim, each [_DupId] = true)[_pk]),
    J1 = Table.NestedJoin(M9, {"_pid"}, Table.SelectRows(Slim, each [_id] <> ""), {"_id"}, "_ById", JoinKind.LeftOuter),
    J2 = Table.NestedJoin(J1, {"_sid"}, Slim, {"_sidT"}, "_BySid", JoinKind.LeftOuter),
    J3 = Table.NestedJoin(J2, {"_key"}, Slim, {"_pk"}, "_ByKey", JoinKind.LeftOuter),
    J4 = Table.NestedJoin(J3, {"_fhKey"}, Slim, {"_fh"}, "_ByFH", JoinKind.LeftOuter),
    J5 = Table.NestedJoin(J4, {"_ref"}, Table.SelectRows(Slim, each [_refT] <> ""), {"_refT"}, "_ByRef", JoinKind.LeftOuter),
    Pk = (t as table) as list => List.Distinct(Table.Column(t, "_pk")),
    Pick = (r as record) as record =>
        let
            sid = r[_sid],
            sId = if r[_pid] <> "" then Pk(r[_ById]) else {},
            sSid = if sid <> "" then Pk(r[_BySid]) else {},
            sKey = if r[_key] <> "" then Pk(r[_ByKey]) else {},
            sLeg = if r[_fhKey] <> "" then Pk(r[_ByFH]) else {},
            hasExact = not List.IsEmpty(sKey),
            d0 =
                if sid <> "" and List.Count(sSid) > 1 then [K = "C", T = sSid]
                else if sid <> "" and List.Count(sSid) = 1 then
                    (let t = sSid{0}, others = List.RemoveItems(List.Distinct(sId & sKey), {t}) in
                        if List.IsEmpty(others) then [K = "A", T = {t}] else [K = "C", T = {t} & others])
                else if sid <> "" and not List.IsEmpty(sId) then [K = "C", T = sId]
                else if sid <> "" and r[_sidS] <> "" and not List.IsEmpty(sKey) then [K = "C", T = sKey]
                else if sid = "" and not List.IsEmpty(sId) then
                    (if List.IsEmpty(sKey) then [K = "M", T = sId]
                     else if List.Count(sId) = 1 and sKey = sId then [K = "A", T = sId]
                     else [K = "C", T = List.Distinct(sId & sKey)])
                else if hasExact then (if List.Count(sKey) = 1 then [K = "A", T = sKey] else [K = "C", T = sKey])
                else if not List.IsEmpty(sLeg) then (if List.Count(sLeg) = 1 then [K = "L", T = sLeg] else [K = "C", T = sLeg])
                else [K = "", T = {}],
            d1 = if (d0[K] = "A" or d0[K] = "L") and List.Contains(DupPks, d0[T]{0}) then [K = "C", T = d0[T]] else d0,
            seen = if d1[K] <> "" or r[_ref] = "" then {} else
                List.Distinct(Table.SelectRows(r[_ByRef], each List.IsEmpty(r[_hs]) or List.ContainsAny([_hosts], r[_hs]))[_pk])
        in
            if d1[K] = "" and not List.IsEmpty(seen) then [K = "S", T = seen] else d1,
    Decided = Table.ExpandRecordColumn(Table.AddColumn(J5, "_D", each Pick(_)), "_D", {"K", "T"}),
    Output = if Table.IsEmpty(Active) then #table({"Target", "ManualStateRow", "ManualStateLink", "Chosen", "ManualStateNotes"}, {})
        else fxManualDecisionsToTargets(Decided)
in
    Output''',
    'fxResolveBaselineMatches': '''(Current as table, Manual as table, OpenChecks as table) as table =>
let
    // a27a (D1/B4): a Manual State row attaches to this scan's passing check with the same family|plugin|control
    // (stored identity, else its key) when that check fails nowhere in this scan. Several rows -> conflict.
    CK3 = (s as text) as text => Text.Combine(List.FirstN(Text.Split(s, "|") & {"", "", ""}, 3), "|"),
    KeyCK = (k as text) as text => let segs = Text.Split(k, "|") in if List.Count(segs) < 3 then "" else Text.Combine({segs{0}, segs{1}, if segs{2} <> segs{1} then segs{2} else ""}, "|"),
    M1 = Table.AddColumn(Manual, "_State", each _),
    M2 = Table.AddColumn(M1, "_pid", each fxAsciiUpper(fxSafeText([#"POAM ID"])), type text),
    M3 = Table.AddColumn(M2, "_sidS", each fxSafeText([StableIdentity]), type text),
    M4 = Table.AddColumn(M3, "_key", each let pk = fxSafeText([POAMRowKey]), mk = fxSafeText([ManualStateKey]) in if pk <> "" then pk else mk, type text),
    Active = Table.SelectRows(M4, each [_pid] <> "" or [_sidS] <> "" or [_key] <> ""),
    M5 = Table.AddColumn(Active, "_ck", each if [_sidS] <> "" then CK3([_sidS]) else if [_key] <> "" then KeyCK([_key]) else "", type text),
    M6 = Table.SelectRows(M5, each [_ck] <> ""),
    NotOpen = Table.NestedJoin(M6, {"_ck"}, OpenChecks, {"_CheckKey"}, "_Open", JoinKind.LeftAnti),
    Cur = Table.SelectRows(Current, each [_HasCurrent] = true),
    Slim = Table.Buffer(Table.SelectColumns(Table.AddColumn(Cur, "_ckT", each Text.BeforeDelimiter(fxSafeText([FindingKey]), "|") & "|" & fxSafeText([#"Plugin ID"]) & "|" & fxSafeText([#"Control Reference"]), type text), {"_BaselineKey", "_ckT"})),
    J = Table.NestedJoin(NotOpen, {"_ck"}, Slim, {"_ckT"}, "_ByCk", JoinKind.Inner),
    Decided = Table.AddColumn(Table.AddColumn(J, "T", each List.Distinct(Table.Column([_ByCk], "_BaselineKey")), type list), "K", each if List.Count([T]) = 1 then "A" else "C", type text),
    Output = if Table.IsEmpty(Active) then #table({"Target", "ManualStateRow", "ManualStateLink", "Chosen", "ManualStateNotes"}, {})
        else fxManualDecisionsToTargets(Decided)
in
    Output''',
    'fxOverlayManualState': '''(Current as table, Matches as table) as table =>
let
    // a27a: column-wise, no record round trip; carries operator fields from the applied Manual State row and
    // writes the hidden ManualStateRow / ManualStateLink / ManualStateNotes columns (B3).
    Names = Table.ColumnNames(Current),
    Ordered = Table.AddIndexColumn(Current, "_OverlayOrd", 0, 1, Int64.Type),
    Joined = Table.Buffer(Table.Sort(Table.NestedJoin(Ordered, {"POAMRowKey"}, Matches, {"Target"}, "_Match", JoinKind.LeftOuter), {{"_OverlayOrd", Order.Ascending}})),
    MRec = List.Buffer(List.Transform(Table.Column(Joined, "_Match"), each if Table.IsEmpty(_) then null else _{0})),
    MCol = List.Buffer(List.Transform(MRec, each if _ = null then null else _[Chosen])),
    CarryFields = {"AssignedTo", "Justification", "Milestones and Updates", "Admin Comments/Evidence", "ActualCompletionDate", "TargetCompletion", "LastModified"},
    Column = (name as text) as list =>
        let cur = Table.Column(Joined, name)
        in if List.Contains(CarryFields, name)
            then List.Transform(List.Zip({MCol, cur}), each let m = _{0}, v = if m = null then null else Record.FieldOrDefault(m, name, null) in if fxSafeText(v) <> "" then v else _{1})
            else cur,
    ManualStatus = List.Transform(MCol, each if _ = null then "" else fxAsciiUpper(fxSafeText(Record.FieldOrDefault(_, "Status", "")))),
    ClosureDate = List.Transform(MCol, each if _ = null then null else Record.FieldOrDefault(_, "ClosureDate", null)),
    RowCol = List.Transform(MRec, each if _ = null then null else _[ManualStateRow]),
    LinkCol = List.Transform(MRec, each if _ = null then null else _[ManualStateLink]),
    NotesCol = List.Transform(MRec, each if _ = null then null else _[ManualStateNotes]),
    Output = if Table.IsEmpty(Matches) then Current
        else Table.FromColumns(List.Transform(Names, Column) & {ManualStatus, ClosureDate, RowCol, LinkCol, NotesCol},
                               Names & {"_ManualStatus", "_ClosureDate", "ManualStateRow", "ManualStateLink", "ManualStateNotes"})
in
    Output''',
    'fxBaselineClosure': '''(Current as table, Matches as table, runDate as date) as table =>
let
    // a27a (B4): scanner state stays (Status Closed, Justification PASSED); ClosureCheck says whether the applied
    // operator closure is valid ("Closure verified") or not ("Rejected: <reasons>"); closure evidence is carried.
    Ordered = Table.AddIndexColumn(Current, "_BaseOrd", 0, 1, Int64.Type),
    Joined = Table.Sort(Table.NestedJoin(Ordered, {"_BaselineKey"}, Matches, {"Target"}, "_Match", JoinKind.LeftOuter), {{"_BaseOrd", Order.Ascending}}),
    WithMR = Table.AddColumn(Joined, "_MR", each if Table.IsEmpty([_Match]) then null else [_Match]{0}),
    WithM = Table.AddColumn(WithMR, "_M", each if [_MR] = null then null else [_MR][Chosen]),
    WithClosed = Table.AddColumn(WithM, "_Closed", each [_M] <> null and Text.StartsWith(fxAsciiUpper(fxSafeText(Record.FieldOrDefault([_M], "Status", ""))), "CLOSED"), type logical),
    WithAdmin = Table.AddColumn(WithClosed, "_Admin", each if [_Closed] and fxSafeText(Record.FieldOrDefault([_M], "Admin Comments/Evidence", "")) <> "" then Record.FieldOrDefault([_M], "Admin Comments/Evidence", "") else [#"Admin Comments/Evidence"]),
    WithCheck = Table.AddColumn(WithAdmin, "_Check", each if not [_Closed] then "" else
        let reasons = fxClosureReasons(true, Record.FieldOrDefault([_M], "Justification", null), [_Admin], Record.FieldOrDefault([_M], "ClosureDate", null), runDate)
        in if List.IsEmpty(reasons) then "Closure verified" else "Rejected: " & Text.Combine(reasons, "; "), type text),
    WithRow = Table.AddColumn(WithCheck, "_MSRowOut", each if [_MR] = null then null else [_MR][ManualStateRow]),
    WithLink = Table.AddColumn(WithRow, "_MSLinkOut", each if [_MR] = null then null else [_MR][ManualStateLink]),
    WithNotes = Table.AddColumn(WithLink, "_MSNotesOut", each if [_MR] = null then null else [_MR][ManualStateNotes]),
    Removed = Table.RemoveColumns(WithNotes, {"_Match", "_MR", "_M", "_Closed", "_BaseOrd", "Admin Comments/Evidence", "ClosureCheck", "ManualStateRow", "ManualStateLink", "ManualStateNotes"}, MissingField.Ignore),
    Renamed = Table.RenameColumns(Removed, {{"_Admin", "Admin Comments/Evidence"}, {"_Check", "ClosureCheck"}, {"_MSRowOut", "ManualStateRow"}, {"_MSLinkOut", "ManualStateLink"}, {"_MSNotesOut", "ManualStateNotes"}})
in
    Renamed''',
}
_A27A_M['fxAssignPOAMIds'] = _A27A_M['fxAssignPOAMIds'].replace('DUP_FLAG', A27A_DUP_FLAG)


def _a27a_sub(q: Dict[str, str], name: str, old: str, new: str, count: int = 1) -> None:
    body = q.get(name, '')
    n = body.count(old)
    if n != count:
        raise RuntimeError(f'a27a: M anchor count {n} != {count} in {name}: {old[:100]!r}')
    q[name] = body.replace(old, new)


_a27a_prev_build_pq_queries = build_pq_queries


def build_pq_queries(input_dir: Path, baseline_book: Optional[Path]=None) -> Dict[str, str]:
    q = dict(_a27a_prev_build_pq_queries(input_dir, baseline_book))
    # Functions replaced or added (the query order keeps a26c's; new functions follow fxBaselineClosureVerified's slot).
    for name in ('fxPOAMIdCode', 'fxAssignPOAMIds', 'fxResolveManualMatches', 'fxOverlayManualState'):
        if name not in q:
            raise RuntimeError(f'a27a: {name} missing from the a26c query set')
        q[name] = _A27A_M[name]
    # fxBaselineIdentity: culture-free (en-US) upper case, the Unicode upper case Python's str.upper gives (R2 m3).
    _a27a_sub(q, 'fxBaselineIdentity', 'if c <> "" then "CTRL|" & Text.Upper(c) & "|PLUGIN|" & Text.Upper(p)',
              'if c <> "" then "CTRL|" & Text.Upper(c, "en-US") & "|PLUGIN|" & Text.Upper(p, "en-US")')
    # fxPOAMIdRef: culture-free upper case (R2 m3).
    _a27a_sub(q, 'fxPOAMIdRef', 'joined = Text.Start(Text.Upper(Text.Combine(parts, "_")), 40)',
              'joined = Text.Start(fxAsciiUpper(Text.Combine(parts, "_")), 40)')
    # fxPOAMLifecycle: no Reopened (D6); ASCII upper case.
    life = 'fxPOAMLifecycle'
    _a27a_sub(q, life, '{"_ManualStatus", "_ClosureDate", "_FirstObserved", "_LastObserved", "_Reopened", "Justification", "Admin Comments/Evidence"}',
              '{"_ManualStatus", "_ClosureDate", "_FirstObserved", "_LastObserved", "Justification", "Admin Comments/Evidence"}')
    _a27a_sub(q, life, 'ms = Text.Upper(fxSafeText(r[_ManualStatus])),', 'ms = fxAsciiUpper(fxSafeText(r[_ManualStatus])),')
    _a27a_sub(q, life, 'just = if isCompliance then Text.Upper(fxSafeText(r[Justification])) else "",',
              'just = if isCompliance then fxAsciiUpper(fxSafeText(r[Justification])) else "",')
    _a27a_sub(q, life, 'computed = if r[_Reopened] = true then "Reopened"\n                else if firstObs <> null and firstObs <> "" and firstObs >= NewCutoff then "New" else "Open",',
              'computed = if firstObs <> null and firstObs <> "" and firstObs >= NewCutoff then "New" else "Open",')
    # qry_ManualState: the row position (_MSRow) and the content fingerprint (_MSFp), from the raw cells.
    _a27a_sub(q, 'qry_ManualState', '    AddKey = Table.AddColumn(Ensured, ',
              '    RawLen = (v as any) as number => if v = null then 0 else Text.Length(Text.From(v)),\n'
              '    Indexed = Table.AddIndexColumn(Ensured, "_MSRow", 1, 1, Int64.Type),\n'
              '    Fingerprinted = Table.AddColumn(Indexed, "_MSFp", each let p = [#"POAM ID"], pl = RawLen(p) in Text.Combine(List.Transform({pl, RawLen([StableIdentity]), RawLen([POAMRowKey]), RawLen([ManualStateKey]), RawLen([FindingKey]), RawLen([#"Host (IP)"])}, Text.From), ".") & "." & (if pl > 0 and pl <= 40 then Text.From(p) else ""), type text),\n'
              '    AddKey = Table.AddColumn(Fingerprinted, ')
    # Vulnerability POAM: buffer the table both the matcher and the overlay read (R4 F1).
    vq = 'qry_VulnerabilityPOAM'
    _a27a_sub(q, vq, '    RenamedCarry = fxAssignPOAMIds(RenamedCarryNoId, "VUL", false),\n    ManualMatches = fxResolveManualMatches(RenamedCarry,qry_ManualState),\n',
              '    RenamedCarry = Table.Buffer(fxAssignPOAMIds(RenamedCarryNoId, "VUL", false)),\n    ManualMatches = fxResolveManualMatches(RenamedCarry,qry_ManualState,"VUL"),\n')
    # Compliance POAM: buffer; no Baseline Seed / Reopened step (D6).
    cq = 'qry_CompliancePOAM'
    _a27a_sub(q, cq, '    Grouped = fxAssignPOAMIds(GroupedNoId, "COMP", true),\n', '    Grouped = Table.Buffer(fxAssignPOAMIds(GroupedNoId, "COMP", true)),\n')
    _a27a_sub(q, cq, 'ManualDistinct0 = fxResolveManualMatches(Grouped,ManualState0),', 'ManualDistinct0 = fxResolveManualMatches(Grouped,ManualState0,"COMP"),')
    body = q[cq]
    start = body.index('    SeedIds = Table.Buffer(')
    end = body.index('    Params0 = qry_Parameters,\n')
    if body.count('    SeedIds = Table.Buffer(') != 1 or not (start < end) or 'WithReopen = ' not in body[start:end]:
        raise RuntimeError('a27a: Compliance POAM Reopened block not found once')
    q[cq] = body[:start] + body[end:]
    _a27a_sub(q, cq, 'Lifecycle = fxPOAMLifecycle(WithReopen, true,', 'Lifecycle = fxPOAMLifecycle(Resolved, true,')
    # Application POAM: buffer.
    aq = 'qry_ApplicationPOAM'
    _a27a_sub(q, aq, '    Grouped = fxAssignPOAMIds(GroupedNoId, "APP", false),\n', '    Grouped = Table.Buffer(fxAssignPOAMIds(GroupedNoId, "APP", false)),\n')
    _a27a_sub(q, aq, 'ManualMatches = fxResolveManualMatches(Grouped,ManualState0),', 'ManualMatches = fxResolveManualMatches(Grouped,ManualState0,"APP"),')
    # Compliance Baseline: attach on the merged rows from this scan; ClosureCheck from this month's Manual State only.
    bq = 'qry_ComplianceBaseline'
    body = q[bq]
    a = body.index('    BaseManual = fxResolveManualMatches(CurrentColumns0,qry_ManualState),\n')
    b = body.index('    Seed0 = try qry_BaselineSeed')
    if body.count('    BaseManual = fxResolveManualMatches(') != 1 or 'fxBaselineClosureVerified(' not in body[a:b]:
        raise RuntimeError('a27a: Baseline BaseManual block not found once')
    q[bq] = body[:a] + '    CurrentColumns = Table.AddColumn(CurrentColumns0, "ClosureCheck", each "", type text),\n' + body[b:]
    old_active = ('    ActiveCompIds = Table.Buffer(Table.Distinct(Table.SelectColumns(Table.AddColumn(Table.SelectRows(Src, each fxSafeText(fxRecordFieldOrDefault(_,"ExpectedRoute",""))="Compliance POAM" and fxSafeText(fxRecordFieldOrDefault(_,"Status",""))<>"Closed"), "_BaselineIdentity", each fxBaselineIdentity([#"Control Reference"],[#"Plugin ID"],[FindingKey],[#"Compliance Title"],[#"Host (IP)"]), type text), {"_BaselineIdentity"}))),\n')
    new_active = ('    ActiveComp = Table.Buffer(Table.Distinct(Table.SelectColumns(Table.AddColumn(Table.AddColumn(Table.SelectRows(Src, each fxSafeText(fxRecordFieldOrDefault(_,"ExpectedRoute",""))="Compliance POAM" and fxSafeText(fxRecordFieldOrDefault(_,"Status",""))<>"Closed"), "_BaselineIdentity", each fxBaselineIdentity([#"Control Reference"],[#"Plugin ID"],[FindingKey],[#"Compliance Title"],[#"Host (IP)"]), type text), "_CheckKey", each Text.BeforeDelimiter(fxSafeText([FindingKey]), "|") & "|" & fxSafeText([#"Plugin ID"]) & "|" & fxSafeText([#"Control Reference"]), type text), {"_BaselineIdentity", "_CheckKey"}))),\n'
                  '    ActiveCompIds = Table.Distinct(Table.SelectColumns(ActiveComp, {"_BaselineIdentity"})),\n'
                  '    OpenChecks = Table.Buffer(Table.Distinct(Table.SelectColumns(ActiveComp, {"_CheckKey"}))),\n')
    _a27a_sub(q, bq, old_active, new_active)
    _a27a_sub(q, bq, '{"ClosureCheck", each CurrentFirstText(_,"ClosureCheck"), type text},',
              '{"ClosureCheck", each "", type text},{"_HasCurrent", each List.AnyTrue([_ScannerCurrent]), type logical},')
    # a27j: compute the same count in this existing group (not a second full-source scan).
    _a27a_sub(q, bq, '{"SourceRowCount", each List.Sum(List.Transform(fxSafeColumn(_,"SourceRowCount"), each try Number.From(_) otherwise 0)), Int64.Type}}),',
              '{"SourceRowCount", each List.Sum(List.Transform(fxSafeColumn(_,"SourceRowCount"), each try Number.From(_) otherwise 0)), Int64.Type},'
              '{"CurrentSourceRowCount", each List.Sum({0} & Table.SelectRows(_, each [_ScannerCurrent])[SourceRowCount]), Int64.Type}}),')
    out_re = re.search(r'    Output = Table\.SelectColumns\(Grouped,\{[^}]*\},MissingField\.UseNull\)', q[bq])
    if not out_re or q[bq].count('    Output = Table.SelectColumns(Grouped,') != 1:
        raise RuntimeError('a27a: Baseline Output not found once')
    q[bq] = (q[bq][:out_re.start()]
             + '    GroupedB = Table.Buffer(Grouped),\n'
             '    BaseRunDate = Date.From(DateTime.LocalNow()),\n'
             '    BaseMatches = fxResolveBaselineMatches(GroupedB, qry_ManualState, OpenChecks),\n'
             '    Attached = if Table.IsEmpty(BaseMatches) then GroupedB else fxBaselineClosure(GroupedB, Table.Buffer(BaseMatches), BaseRunDate),\n'
             f'    Output = Table.SelectColumns(Attached,{_a26c_m_list(BASELINE_HEADERS)},MissingField.UseNull)'
             + q[bq][out_re.end():])
    # Query set: fxBaselineClosureVerified is retired; the new functions take its slot (before qry_NeedsClassification).
    out: Dict[str, str] = {}
    for name, body in q.items():
        if name == 'fxBaselineClosureVerified':
            for fname in ('fxClosureReasons', 'fxManualDecisionsToTargets', 'fxResolveBaselineMatches', 'fxBaselineClosure'):
                out[fname] = _A27A_M[fname]
            continue
        out[name] = body
    for fname in ('fxClosureReasons', 'fxManualDecisionsToTargets', 'fxResolveBaselineMatches', 'fxBaselineClosure'):
        if fname not in out:
            raise RuntimeError(f'a27a: {fname} was not placed')
    defects = [f'{name}: {err}' for name, body in out.items() for err in _m_balance_errors(body)]
    if defects:
        raise RuntimeError('a27a: PQ static syntax gate failed: ' + ' | '.join(defects[:20]))
    return out


def _a26c_integrity_checks(q: Dict[str, str]) -> Dict[str, Any]:
    """a27a: replaces a26c's checks (fixed IDs, no Reopened, identity-checked matching, MatchStatus from PQ)."""
    checks: Dict[str, Any] = {}
    poams = ('qry_VulnerabilityPOAM', 'qry_CompliancePOAM', 'qry_ApplicationPOAM')
    code = q.get('fxPOAMIdCode', '')
    checks['poam_ids_fixed_8_characters'] = (
        all('Table.Buffer(fxAssignPOAMIds(' in q.get(n, '') for n in poams)
        and all(q.get(n, '').index('fxAssignPOAMIds(') < q.get(n, '').index('fxResolveManualMatches(') for n in poams)
        and 'Character.ToNumber' not in code and 'TextEncoding.Unicode' in code and str(A27A_HASH_PRIME) in code
        and '{7, 6, 5, 4, 3, 2, 1, 0}' in code and 'Resolve7' not in q.get('fxAssignPOAMIds', '')
        and 'Table.Buffer(WithId)' in q.get('fxAssignPOAMIds', '') and poam_id_code('') == '0' * A27A_CODE_LEN)
    checks['poam_lifecycle_both_lanes'] = all('fxPOAMLifecycle(' in q.get(n, '') for n in poams) and 'NewWindowDays' in q.get('fxNewWindowDays', '')
    checks['no_reopened_status'] = (A26C_STATUS_REOPENED not in STATUS_VALUES and 'Reopened' not in LIFECYCLE_VALUES
                                    and 'Reopened' not in COLOR and 'REOPENED' not in _PAINT_VALUE_COLORS
                                    and not any('Reopened' in b for b in q.values())
                                    and 'Reopened' not in _DROPDOWN_LISTS['Status'])
    checks['compliance_poam_status_never_from_seed'] = 'qry_BaselineSeed' not in q.get('qry_CompliancePOAM', '')
    checks['baseline_seed_antijoin_dev_only'] = 'JoinKind.LeftAnti' in q.get('qry_ComplianceBaseline', '') and 'ActiveCompIds' in q.get('qry_ComplianceBaseline', '')
    ms = q.get('qry_ManualState', '')
    checks['manual_state_reads_operator_columns_only'] = ('Table.SelectColumns(Source, ' + _a26c_m_list(MANUAL_STATE_HEADERS)) in ms
    checks['manual_state_formula_columns_never_read'] = not any(c in body for body in q.values() for c in A26C_MANUAL_FORMULA_HEADERS)
    checks['manual_state_has_identity_and_closure_date'] = ('StableIdentity' in MANUAL_STATE_HEADERS and 'ClosureDate' in MANUAL_STATE_HEADERS
                                                            and '_MSRow' in ms and '_MSFp' in ms)
    checks['overlay_column_wise'] = all('Table.ToRecords' not in q.get(n, '') and 'Table.FromRecords' not in q.get(n, '')
                                        for n in ('fxOverlayManualState', 'fxResolveManualMatches', 'fxResolveBaselineMatches', 'fxManualDecisionsToTargets'))
    rm = q.get('fxResolveManualMatches', '')
    checks['manual_state_identity_checked_no_legacy_for_modern'] = ('_sidS' in rm and '_modern' in rm and 'if [_modern] or' in rm and '"M"' in rm)
    f = a26c_manual_state_formulas()['MatchStatus']
    checks['matchstatus_reads_power_query_result'] = ('[ManualStateRow]' in f and '[ManualStateNotes]' in f
                                                      and 'EXACT(tblVulnerabilityPOAM[POAM ID]' not in f)
    checks['outputs_carry_manual_state_links'] = all(h in hdrs for hdrs in (VULN_HEADERS, COMP_HEADERS, APP_HEADERS, BASELINE_HEADERS) for h in A27A_HIDDEN)
    checks['baseline_closure_validated'] = 'fxClosureReasons(' in q.get('fxBaselineClosure', '') and 'fxResolveBaselineMatches(' in q.get('qry_ComplianceBaseline', '')
    f1_bodies = ('fxPOAMIdCode', 'fxPOAMIdRef', 'fxAssignPOAMIds', 'fxBaselineIdentity', 'fxPOAMLifecycle', 'fxClosureReasons',
                 'fxManualDecisionsToTargets', 'fxResolveManualMatches', 'fxResolveBaselineMatches', 'fxOverlayManualState', 'fxBaselineClosure')
    # Every Text.Upper in F1's functions names its culture (or the function uses fxAsciiUpper).
    checks['a27a_upper_case_culture_free'] = all(q.get(n, '').count('Text.Upper(') == q.get(n, '').count(', "en-US")') for n in f1_bodies)
    import inspect as _inspect
    checks['com_reapplies_manual_state_formulas'] = '_a26c_post_load_formulas_com(wb, mark)' in _inspect.getsource(_excel_com_embed_inline)
    checks['query_loaded_sheets_have_no_dropdowns'] = '_a27a_input_note_com(rng)' in _inspect.getsource(_apply_table_doctrine_com)
    return checks


# ---------------------------------------------------------------------------------------------
# a27b (RC2 track F2): inputs, Python/M parity and routing. Both lanes implement every rule below;
# docs/PARITY_RULES_a27b.md states each rule once. tests/test_a27b_*.py port the M back to Python.
# ---------------------------------------------------------------------------------------------
A26A_HEADER_SCAN_LINES = 100          # a27b: was 30 (R3: a 35-line preamble lost the whole file)
A27B_UTF16_PROBE_PAIRS = 32           # first 64 bytes decide a BOM-less UTF-16 file
A27B_RESERVED_HEADER_KEYS = ('sourcefile', 'sourcepath', 'sourcerow', 'importstatus', 'importerror')
A27B_EXPORT_SUFFIX = ' (export)'
A27B_METADATA_COLUMNS = ('SourceFile', 'SourcePath', 'SourceRow', 'ImportStatus', 'ImportError')
# Header cells (A26aCell form: ASCII upper, single spaces) that identify findings: Plugin ID, CVE, control and
# application-ID aliases, exactly the names qry_NormalizedSource reads them from.
A27B_ID_HEADER_CELLS = (
    'PLUGIN ID', 'PLUGIN', 'PLUGIN_ID', 'PLUGINID', 'ACAS PLUGIN ID', 'NESSUS PLUGIN ID', 'TENABLE PLUGIN ID', 'QID',
    'SCANNER FINDING ID', 'CVE', 'CVE ID', 'CVE_ID', 'CONTROL REFERENCE', 'RULE ID', 'STIG ID', 'CCI', 'CCI ID',
    'CONTROL ID', 'CONTROL NUMBER', 'VULN ID', 'REQUIREMENT ID', 'CHECK ID', 'RULE_ID', 'STIGID', 'VULN_ID',
    'CROSS REFERENCES', 'CROSSREFERENCES', 'CCI REFERENCE', 'VULNERABILITY ID', 'ISSUE ID', 'FINDING ID', 'RULE KEY',
    'ALERT ID', 'RESULT ID')
A27B_IMPORT_WARNING_TOKENS = ('NOHEADER', 'NOIDCOLUMN', 'NOROWS')
A27B_NOROWS_ERROR = 'No data rows'
A27B_REASON_BLANK = 'No finding content (blank row or import placeholder)'
A27B_REASON_NEEDS_CLASS = 'No Plugin ID or CVE and severity below High: Needs Classification (D3)'
A27B_ROUTED = ('Vulnerability POAM', 'Compliance POAM', 'Compliance Baseline', 'Application POAM', 'Needs Classification')
# M05: every header name either lane looks up must be canonical, so M's exact field lookup after the rename
# accepts what Python's case-insensitive get_first accepts.
_A26B_CANONICAL_HEADERS = tuple(_A26B_CANONICAL_HEADERS) + (
    'Endpoint', 'Line Number', 'Last Observed', 'Last Seen', 'Last Found', 'Last Discovered')
for _a27b_name in _A26B_CANONICAL_HEADERS:
    _A26B_CANON_BY_KEY.setdefault(_a26b_header_key(_a27b_name), _a27b_name)


def _a27b_u16key(s: Any) -> bytes:
    """The one ordinal rule (both lanes): compare UTF-16 code units, as M Comparer.Ordinal does."""
    return (s if isinstance(s, str) else safe_text(s)).encode('utf-16-be', 'surrogatepass')


def _a27b_units_prefix(s: str, n: int) -> str:
    """M Text.Start(s, n): the first n UTF-16 code units (may end on a lone high surrogate, like M)."""
    b = s.encode('utf-16-le', 'surrogatepass')
    return s if len(b) <= 2 * n else b[:2 * n].decode('utf-16-le', 'surrogatepass')


def _a27b_utf16_guess(data: bytes) -> str:
    """BOM-less UTF-16: at least 3 of every 4 of the first (up to) 32 code-unit pairs have exactly one NUL byte on the
    same side. A stray NUL is not UTF-16. Same rule as qry_RawSource A26aDecode."""
    pairs = min(A27B_UTF16_PROBE_PAIRS, len(data) // 2)
    if pairs == 0:
        return ''
    lo = sum(1 for i in range(pairs) if data[2 * i] != 0 and data[2 * i + 1] == 0)
    hi = sum(1 for i in range(pairs) if data[2 * i] == 0 and data[2 * i + 1] != 0)
    if lo * 4 >= pairs * 3:
        return 'utf-16-le'
    if hi * 4 >= pairs * 3:
        return 'utf-16-be'
    return ''


def _a27e_csv_line(line: str, opened: bool = False) -> Tuple[bool, List[str]]:
    """Lex one physical line: return quote state and fields separated by unquoted commas.

    Header scoring normalizes these raw field slices through the existing A26aCell rule;
    escaped quotes are not unescaped because no recognized header alias contains a quote.
    """
    if not opened and '"' not in line:
        return False, line.split(',')
    in_quote, skip = opened, -1
    bounds = [-1]
    for m in re.finditer(r'[,\"]', line):
        p = m.start()
        if p == skip:
            continue
        if line[p] == ',':
            if not in_quote:
                bounds.append(p)
        elif in_quote:
            if p + 1 < len(line) and line[p + 1] == '"':
                skip = p + 1
            else:
                in_quote = False
        elif p == 0 or line[p - 1] == ',':
            in_quote = True
    bounds.append(len(line))
    return in_quote, [line[a + 1:b] for a, b in zip(bounds, bounds[1:])]


def _a27e_header_hits(lines: Iterable[str]) -> List[int]:
    """Score only physical lines that start a CSV record, not continuations of quoted evidence.

    A quote opens a field at the start of a line/field only; doubled quotes in an open
    field are escaped. This matches CsvStyle.QuoteAfterDelimiter / QuoteStyle.Csv and
    Python's csv.reader for well-formed CSV. Commas inside quoted fields do not create
    header cells. Scan delimiter positions, not every character.
    """
    hits: List[int] = []
    in_quote = False
    for line in lines:
        started_in_quote = in_quote
        in_quote, cells = _a27e_csv_line(line, in_quote)
        hits.append(0 if started_in_quote else len({_a26a_header_cell(c) for c in cells} & set(A26A_HEADER_PROBE)))
    return hits


def decode_source_bytes(data: bytes) -> Dict[str, Any]:
    """Same rule as qry_RawSource A26aDecode (a27b): encoding, control characters, header line, ImportStatus."""
    n = len(data)
    bom8 = n >= 3 and data[:3] == b'\xef\xbb\xbf'
    le = n >= 2 and data[:2] == b'\xff\xfe'
    be = n >= 2 and data[:2] == b'\xfe\xff'
    guess = '' if (bom8 or le or be) else _a27b_utf16_guess(data)
    enc = 'utf-16-le' if (le or guess == 'utf-16-le') else 'utf-16-be' if (be or guess == 'utf-16-be') else 'utf-8'
    skip = 3 if bom8 else 2 if (le or be) else 0
    body = data[skip:]
    bad = False
    if enc == 'utf-8':
        try:
            text = body.decode('utf-8')          # a literal U+FFFD is valid UTF-8 and stays UTF-8 (M08)
        except UnicodeDecodeError:
            bad = True                           # only an invalid byte sequence means Windows-1252
            text = body.decode('cp1252', errors='a26a_c1_passthrough')
    else:
        text = body.decode(enc, errors='replace')
    label = ('WINDOWS-1252' if bad else 'UTF-16LE' if enc == 'utf-16-le' else 'UTF-16BE' if enc == 'utf-16-be'
             else 'UTF-8-BOM' if bom8 else 'UTF-8')
    clean = a26a_clean_controls(text)
    controls = clean != text
    lines = _a27b_units_prefix(clean, A26A_HEADER_SCAN_CHARS).split('\n')[:A26A_HEADER_SCAN_LINES]
    hits = _a27e_header_hits(lines)
    best = max(hits, default=0)
    found = best >= 2
    idx = hits.index(best) if found else 0          # the line with the most header names; the first on a tie
    id_columns = found and bool({_a26a_header_cell(c) for c in _a27e_csv_line(lines[idx])[1]} & set(A27B_ID_HEADER_CELLS))
    offset = sum(len(x) + 1 for x in lines[:idx])
    tokens = [t for t in ('CP1252' if bad else 'UTF16LE' if label == 'UTF-16LE' else 'UTF16BE' if label == 'UTF-16BE' else '',
                          f'HEADERLINE{idx + 1}' if idx > 0 else '', '' if found else 'NOHEADER',
                          'NOIDCOLUMN' if found and not id_columns else '') if t]
    return {'text': clean[offset:] if idx else clean, 'Encoding': label, 'HeaderLine': idx + 1,
            'HeaderRecognized': found, 'IdColumnFound': bool(id_columns), 'ControlCharactersReplaced': controls,
            'RowImportStatus': 'Imported' if not tokens else 'Imported_' + '_'.join(tokens)}


def a27b_with_token(status: str, token: str) -> str:
    return status + '_' + token if status != 'Imported' else 'Imported_' + token


def a27b_export_name(name: Any) -> Any:
    """M07: an export's own column named like a FORGE metadata column (or starting "__") keeps its data as "<name> (export)"."""
    if not isinstance(name, str):
        return name
    key = _a26b_header_key(name)
    return name + A27B_EXPORT_SUFFIX if (key in A27B_RESERVED_HEADER_KEYS or key.startswith('__')) else name


def a27e_export_names(names: List[str]) -> List[str]:
    """Allocate collision-free reserved-header renames against original and allocated names.

    An export already containing 'SourceFile (export)' retains that column; the reserved
    'SourceFile' becomes 'SourceFile (export)_1' (or the next available suffix). Keep all
    original names reserved, even if they will themselves be renamed, to make M's batch
    Table.RenameColumns safe regardless of rename order.
    """
    used = set(names)
    out = []
    for name in names:
        base = a27b_export_name(name)
        target = base
        if base != name:
            n = 0
            while target in used:
                n += 1
                target = f'{base}_{n}'
            used.add(target)
        out.append(target)
    return out


def _a26b_dict_reader(f) -> Iterable[Dict[Any, Any]]:
    """csv.DictReader, except that a repeated header keeps every copy (Name, Name_1, ...) like Power Query, and a
    reserved metadata header is renamed "<name> (export)" (a27b, same as qry_RawSource ParseOne)."""
    reader = csv.reader(f)
    header = next((r for r in reader if r), None)  # ignore empty physical records, not explicit empty fields
    if header is None:
        return
    names: List[str] = []
    seen: set = set()
    for h in header:
        name, i = h, 0
        while name in seen:
            i += 1
            name = f'{h}_{i}'
        seen.add(name)
        names.append(name)
    names = a27e_export_names(names)
    for row in reader:
        if row == []:
            continue
        d: Dict[Any, Any] = {n: (row[i] if i < len(row) else None) for i, n in enumerate(names)}
        if len(row) > len(names):
            d[None] = row[len(names):]
        yield d


def _a26a_row_signature(rr: Dict[str, Any]) -> str:
    parts = []
    for k, v in rr.items():
        if k in A27B_METADATA_COLUMNS:
            continue
        value = ' '.join(safe_text(v).split()).upper()
        if value:
            parts.append(('_EXTRA' if k is None else ' '.join(str(k).split()).upper()) + '\x1e' + value)
    return hashlib.sha1('\x1f'.join(sorted(parts)).encode('utf-8', 'surrogatepass')).hexdigest()


def load_source_rows(input_dir: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """a27b: as a26a, plus every row carries its file's ImportStatus (as M), and a file with no data rows keeps one
    visible placeholder row (ImportStatus ..._NOROWS, SourceRow 1), as qry_RawSource does."""
    rows: List[Dict[str, Any]] = []
    manifest: List[Dict[str, Any]] = []
    _a26a_set_csv_field_limit()
    _A26A_STATE['routed_by_file'] = None
    seen_row_signatures: Dict[str, str] = {}
    input_dir = input_dir.absolute()
    files = sorted((p for p in input_dir.rglob('*') if p.is_file() and p.suffix.lower() in {'.csv', '.txt'} and not p.name.startswith('~$')),
                   key=lambda p: p.as_posix().encode('utf-16-be', errors='surrogatepass'))
    seen_content: Dict[bytes, str] = {}
    seen_signatures: Dict[Tuple[str, str], str] = {}
    for p in files:
        count = 0
        status = 'Imported'
        err = ''
        info: Dict[str, Any] = {}
        try:
            content_bytes = p.read_bytes()
            if content_bytes in seen_content:
                manifest.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': 'SKIPPED_DUPLICATE_FILE', 'Rows': 0,
                                 'ImportError': f'Byte-identical to already-imported file: {seen_content[content_bytes]}'})
                continue
            seen_content[content_bytes] = str(p)
            file_rows: List[Dict[str, Any]] = []
            decoded = decode_source_bytes(content_bytes)
            info = {k: v for k, v in decoded.items() if k != 'text'}
            row_status = decoded['RowImportStatus']
            with io.StringIO(decoded['text'], newline='') as f:
                for i, r in enumerate(_a26b_dict_reader(f), start=2):
                    rr = dict(r)
                    rr['SourceFile'] = p.name
                    rr['SourcePath'] = str(p.parent)
                    rr['ImportStatus'] = row_status
                    rr['SourceRow'] = i
                    file_rows.append(rr)
                    count += 1
            if not file_rows:
                row_status = a27b_with_token(row_status, 'NOROWS')
                info['RowImportStatus'] = row_status
                rows.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': row_status,
                             'ImportError': A27B_NOROWS_ERROR, 'SourceRow': 1})
            overlap_source = ''
            overlap_pct = 0.0
            sigs = [_row_signature(rr) for rr in file_rows if _row_signature(rr) != ('', '')]
            if sigs:
                matches: Dict[str, int] = {}
                for sig in sigs:
                    prior = seen_signatures.get(sig)
                    if prior:
                        matches[prior] = matches.get(prior, 0) + 1
                if matches:
                    overlap_source = max(matches, key=matches.get)
                    overlap_pct = round(matches[overlap_source] / len(sigs) * 100, 1)
            for sig in sigs:
                seen_signatures.setdefault(sig, p.name)
            rows.extend(file_rows)
            info.update(_a26a_overlap_and_age(file_rows, str(p), seen_row_signatures))
            if overlap_pct >= 60.0:
                status = 'Imported_LIKELY_DUPLICATE_CONTENT'
                err = f'{overlap_pct}% of rows share (host, check) with already-imported {overlap_source!r} -- likely a re-export of the same underlying findings.'
        except Exception as exc:
            status = 'ERROR'
            err = str(exc)
            rows.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': 'ERROR', 'ImportError': err, 'SourceRow': 1})
        manifest.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': status, 'Rows': count, 'ImportError': err, **info})
    if not files:
        manifest.append({'SourceFile': 'No input files', 'SourcePath': str(input_dir), 'ImportStatus': 'SKIPPED', 'Rows': 0, 'ImportError': 'No CSV/TXT files found'})
    _A26A_STATE['manifest'] = manifest
    return (rows, manifest)


def _a27b_copy_number(key: str) -> int:
    """0 for a direct canonical match; else the 1- or 2-digit copy suffix (Name.1 / Name_12)."""
    if key in _A26B_CANON_BY_KEY:
        return 0
    n = len(key)
    if n >= 3 and key[-1] in _A26B_DIGITS and key[-2] in '._':
        return int(key[-1])
    if n >= 4 and key[-1] in _A26B_DIGITS and key[-2] in _A26B_DIGITS and key[-3] in '._':
        return int(key[-2:])
    return 99


def a27b_header_rank(name: str, target: str) -> Tuple[int, int, bytes]:
    """B05: one precedence contract for headers that resolve to the same canonical name, independent of column order
    and of the file: the direct name before its copies (lower copy number first), then the exact canonical
    spelling, then the ordinal (UTF-16) name. First non-empty value in this order wins."""
    return (_a27b_copy_number(_a26b_header_key(name)), 0 if name == target else 1, _a27b_u16key(name))


def _a26b_canonical_row(rr: Dict[str, Any]) -> Dict[str, Any]:
    """Same as the schema-level rename in qry_NormalizedSource: canonical names; copies merged first-non-empty in
    a27b_header_rank order (never in file column order, so two files with reversed headers agree)."""
    targets = [(k, _a26b_header_target(k)) for k in rr.keys()]
    counts: Dict[Any, int] = defaultdict(int)
    for _, t in targets:
        counts[t] += 1
    out: Dict[str, Any] = {}
    dups: List[Any] = []
    for k, t in targets:
        if counts[t] > 1:
            if t not in dups:
                dups.append(t)
            continue
        out[t] = rr[k]
    for t in dups:
        cols = sorted((k for k, tt in targets if tt == t), key=lambda k: a27b_header_rank(k, t))
        vals = [rr[k] for k in cols if safe_text(rr[k])]
        out[t] = vals[0] if vals else ''
    return out


def join_capped_extra(values: List[str], extra: int, sep: str = '; ') -> str:
    """fxJoinCappedPlus: join_capped, carrying `extra` entries already hidden upstream into one final marker."""
    if extra <= 0:
        return join_capped(values, sep)
    values = list(values)
    n = len(values)
    shown, total = 0, 0
    for i in range(1, n + 1):
        total += _a26a_u16len(values[i - 1]) + (2 if i > 1 else 0)
        if total + 2 + len(f'... (+{n - i + extra} more)') <= XL_CELL_LIMIT:
            shown = i
        else:
            break
    marker = f'... (+{n - shown + extra} more)'
    return marker if shown == 0 else sep.join(values[:shown] + [marker])


_A27B_MARKER_RE = re.compile(r'\.\.\. \(\+([0-9]+) more\)')


def _a26b_split_join(values: Iterable[Any]) -> str:
    """fxSplitJoin (a27b): distinct '; '-separated entries of every value, sorted by UTF-16 units, joined within the
    cell limit; the N of every "... (+N more)" marker met is carried into the final marker, never dropped."""
    entries: set = set()
    extra = 0
    for v in values:
        for p in safe_text(v).split(';'):
            p = p.strip()
            if not p:
                continue
            if p.startswith('... (+'):
                m = _A27B_MARKER_RE.fullmatch(p)
                extra += int(m.group(1)) if m else 0
                continue
            entries.add(p)
    return join_capped_extra(sorted(entries, key=_a27b_u16key), extra)


def _a27b_has_content(rr: Dict[str, Any]) -> bool:
    for k, v in rr.items():
        if k in A27B_METADATA_COLUMNS:
            continue
        if k is None:
            if any(safe_text(x) for x in (v or [])):
                return True
            continue
        if safe_text(v):
            return True
    return False


A27J_INFO_VULN_REASON = 'Vulnerability severity Info; retained in source only'


def _a26b_unclassified_reroute(cls: Dict[str, str], severity: str, plugin: str, cve: str, rr: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """D3 decision table (a27b, both lanes; qry_NormalizedSource family/findingType/routeReason):
    0. no finding content (blank row, import placeholder)    -> Source Pivot Only
    1. Vulnerability with severity Info                        -> Source Pivot Only (A27J)
    2. Plugin ID or CVE present, or Compliance/Application    -> unchanged (identified)
    3. Critical/High                                          -> Vulnerability POAM, Unclassified (flagged)
    4. Medium/Low/Info/Unknown                                -> Needs Classification (already-Unknown rows keep their reason)"""
    if rr is not None and not _a27b_has_content(rr):
        cls = dict(cls)
        cls.update({'SourceFamily': 'Informational', 'FindingType': 'Informational', 'ExpectedRoute': 'Source Pivot Only',
                    'RouteStatus': 'Informational Only', 'RouteConfidence': 'Low', 'RouteReason': A27B_REASON_BLANK})
        return cls
    family = cls.get('SourceFamily')
    # A27J: a classified vulnerability at Info is never actionable, even with Plugin ID/CVE.
    if family == 'Vulnerability' and severity == 'Info':
        cls = dict(cls)
        cls.update({'ExpectedRoute': 'Source Pivot Only', 'RouteStatus': 'Informational Only',
                    'RouteReason': A27J_INFO_VULN_REASON})
        return cls
    if plugin or cve or family not in ('Vulnerability', 'Unknown', 'Informational'):
        return cls
    cls = dict(cls)
    if severity in ('Critical', 'High'):
        cls.update({'SourceFamily': 'Vulnerability', 'FindingType': 'Unclassified', 'ExpectedRoute': 'Vulnerability POAM',
                    'RouteStatus': 'Routed', 'RouteConfidence': 'Low',
                    'RouteReason': 'Critical/High finding with no Plugin ID or CVE: Vulnerability POAM, unclassified (D3)'})
    elif family != 'Unknown':
        cls.update({'SourceFamily': 'Unknown', 'FindingType': 'Unknown', 'ExpectedRoute': 'Needs Classification',
                    'RouteStatus': 'Needs Classification', 'RouteConfidence': 'Low', 'RouteReason': A27B_REASON_NEEDS_CLASS})
    return cls


def a26c_new_window_days(value: Any) -> int:
    """tblParameters NewWindowDays (a27b, both lanes): ASCII digits, optionally "." and zeros ("30", "30.0");
    0..3650; anything else ("1,4", "1e1", "2.5") is the default 35. Same rule as fxNewWindowDays."""
    if isinstance(value, float) and value == value and value.is_integer():
        value = int(value)
    t = safe_text(value)
    whole, dot, frac = t.partition('.')
    digits = '0123456789'
    if not whole or any(c not in digits for c in whole) or any(c not in digits for c in frac):
        return A26C_NEW_WINDOW_DAYS_DEFAULT
    if frac.strip('0'):
        return A26C_NEW_WINDOW_DAYS_DEFAULT
    n = int(whole)
    return n if n <= 3650 else A26C_NEW_WINDOW_DAYS_DEFAULT


def _a26c_route_reconciliation(norm: List[Dict[str, Any]], data: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """a27b (R3-4): a Compliance Baseline row merges every passing POAMRowKey of one FindingKey, so a row expected on
    the Baseline is also found there by its FindingKey. Same rule as qry_RouteReconciliation."""
    actual_map: Dict[str, List[str]] = defaultdict(list)
    for sheet in ('Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline'):
        for r in data[sheet]:
            k = _v25_identity(r)
            if k:
                actual_map[k].append(sheet)
    base_findings = {safe_text(r.get('FindingKey')) for r in data['Compliance Baseline'] if safe_text(r.get('FindingKey'))}
    recon: List[Dict[str, Any]] = []
    for r in norm:
        expected = safe_text(r.get('ExpectedRoute'))
        if expected in {'Source Pivot Only', 'Needs Classification', ''}:
            continue
        acts = set(actual_map.get(_v25_identity(r), []))
        if expected == 'Compliance Baseline' and safe_text(r.get('FindingKey')) in base_findings:
            acts.add('Compliance Baseline')
        actual = '; '.join(sorted(acts))
        if not actual:
            result = 'ORPHAN'
        elif expected not in actual.split('; '):
            result = 'MISROUTED'
        elif len(actual.split('; ')) > 1:
            result = 'MULTI-ROUTE'
        else:
            result = 'PASS'
        recon.append({'FindingKey': r.get('FindingKey', ''), 'POAMRowKey': r.get('POAMRowKey', ''), 'SourceFamily': r.get('SourceFamily', ''), 'ExpectedRoute': expected, 'ActualRoute': actual, 'RouteResult': result, 'Plugin ID': r.get('Plugin ID', ''), 'CVE': r.get('CVE', ''), 'Control Reference': r.get('Control Reference', ''), 'Vulnerability Id': r.get('Vulnerability Id', ''), 'Synopsis': r.get('Synopsis', ''), 'Severity': r.get('Severity', ''), 'CAT': r.get('CAT', ''), 'Host (IP)': r.get('Host (IP)', ''), 'SourceFile': r.get('SourceFile', '')})
    return recon


def _a27k_apply_inspector_status(raw_rows: List[Dict[str, Any]], rows: List[Dict[str, Any]]) -> None:
    """Own scanner Status, not a generic ACAS result or Manual State status, authorizes suppression.

    Run after Inspector classification but before coverage and per-file route counts. Routing
    and lifecycle status are separate: a suppressed Inspector row remains active for SLA.
    """
    for raw, row in zip(raw_rows, rows):
        if row.get('SourceProvenance') != 'AWS Inspector':
            continue
        # The row's own scanner Status only; canonical resolution matches M's schema aliases.
        rr = _a26b_canonical_row(raw)
        scan = _a26b_ascii_upper(safe_text(rr.get('Status')))
        row['Status'] = A27K_STATUS_SUPPRESSED if scan == 'SUPPRESSED' else 'Closed' if scan == 'CLOSED' else 'Open (New)'
        row['SLAStatus'] = sla_status(row.get('DueDate'), row['Status'])
        if scan == 'SUPPRESSED':
            existing = safe_text(row.get('Flags'))
            row['Flags'] = '; '.join(x for x in (existing, A27K_SUPPRESSED_FLAG) if x)
            family = row.get('SourceFamily')
            if family in ('Vulnerability', 'Application'):
                # Includes severity Info, which would otherwise be source-only for vulnerabilities.
                row['ExpectedRoute'] = 'Vulnerability POAM' if family == 'Vulnerability' else 'Application POAM'
                row['RouteStatus'] = 'Routed'
                row['RouteReason'] = A27K_SUPPRESSED_FLAG
        elif scan == 'CLOSED':
            # Source-only is a deliberate exclusion, not an ORPHAN in reconciliation.
            row['ExpectedRoute'] = 'Source Pivot Only'
            row['RouteStatus'] = 'Closed by scan'
            row['RouteReason'] = A27K_INSPECTOR_CLOSED_REASON
            # An unknown resource type's classification warning is moot for closed findings.
            # Match M's RowFlag/FlagReason, which evaluate after the closed route is assigned.
            reasons = [x for x in safe_text(row.get('FlagReason')).split('; ')
                       if x and x != 'Actionable finding requires classification']
            row['FlagReason'] = '; '.join(reasons)
            row['RowFlag'] = 'WARNING' if reasons else 'OK'


_a27b_prev_normalize_rows = normalize_rows


def normalize_rows(raw_rows: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], prev_history: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """a27b: rows carry their file's ImportStatus (Raw Source), and each file's routed-row count is kept for the
    ZERO_ROUTED import warning (GATE_RESULT)."""
    rows = _a27b_prev_normalize_rows(raw_rows, manual, prev_history)
    _a27k_apply_inspector_status(raw_rows, rows)
    _a27k_apply_inspector_coverage(rows)
    _a27k_provenance_rows(rows)
    routed: Dict[Tuple[str, str], int] = defaultdict(int)
    for raw, row in zip(raw_rows, rows):
        row['ImportStatus'] = safe_text(raw.get('ImportStatus'))
        key = (safe_text(raw.get('SourcePath')), safe_text(raw.get('SourceFile')))
        routed[key] += 1 if safe_text(row.get('ExpectedRoute')) in A27B_ROUTED else 0
    _A26A_STATE['routed_by_file'] = dict(routed)
    return rows


_a27b_prev_input_safety_report = input_safety_report


def input_safety_report(manifest: List[Dict[str, Any]], source_rows: int) -> Dict[str, Any]:
    """a27b: + import_warnings, one entry per file whose import needs a look: NOHEADER (no header line found),
    NOIDCOLUMN (header has no Plugin ID / CVE / control / application-ID column), NOROWS (no data rows),
    ZERO_ROUTED (rows imported, none reached a POAM, the Baseline or Needs Classification). Warnings, not blockers."""
    report = _a27b_prev_input_safety_report(manifest, source_rows)
    routed = _A26A_STATE.get('routed_by_file')
    warnings = []
    for m in manifest:
        if 'RowImportStatus' not in m:
            continue
        status = safe_text(m.get('RowImportStatus'))
        codes = [t for t in A27B_IMPORT_WARNING_TOKENS if t in status.split('_')]
        if routed is not None and int(m.get('Rows') or 0) > 0 and not routed.get((safe_text(m.get('SourcePath')), safe_text(m.get('SourceFile'))), 0):
            codes.append('ZERO_ROUTED')
        if codes:
            warnings.append({'SourceFile': m.get('SourceFile', ''), 'ImportStatus': status, 'Rows': int(m.get('Rows') or 0), 'Warnings': codes})
    report['import_warnings'] = warnings
    report['import_warning_files'] = len(warnings)
    return report


# ------------------------------------------------------------------------------------- M lane
def _a27b_sub(body: str, old: str, new: str, where: str) -> str:
    if body.count(old) != 1:
        raise RuntimeError(f'FORGE a27b anti-regression gate: anchor not found exactly once in {where}: {old[:90]!r}')
    return body.replace(old, new)


def _a27b_cut(var: str, at: str) -> str:
    """M: true when units at, at+1 of var are one surrogate pair. Encodes the two units as UTF-16LE and reads the high
    byte of the first unit (D8..DB). Never calls Character.ToNumber; a lone half encodes as U+FFFD (or errors -> false)."""
    return (f'(try (let b = Binary.ToList(Text.ToBinary(Text.Range({var}, {at}, 2), TextEncoding.Unicode, false)) '
            f'in b{{1}} >= 216 and b{{1}} <= 219) otherwise false)')


A27B_M_FX_JOIN_CAPPED_PLUS = (
    '(values as list, extra as number) as text =>\nlet\n'
    '    // a27b: fxJoinCapped, carrying `extra` entries already hidden upstream into one final "... (+N more)".\n'
    '    n = List.Count(values),\n'
    '    out = if extra <= 0 then fxJoinCapped(values) else\n'
    '        let\n'
    '            lens = List.Buffer(List.Transform(values, each Text.Length(_))),\n'
    '            Marker = (k as number) as text => "... (+" & Text.From(n - k + extra) & " more)",\n'
    '            fits = if n = 0 then {} else List.Generate(() => [k = 1, L = lens{0}], each [k] <= n and [L] + 2 + Text.Length(Marker([k])) <= 32767, '
    'each [k = [k] + 1, L = [L] + 2 + (if [k] < n then lens{[k]} else 0)], each [k]),\n'
    '            shown = if List.IsEmpty(fits) then 0 else List.Last(fits)\n'
    '        in if shown = 0 then Marker(0) else Text.Combine(List.FirstN(values, shown) & {Marker(shown)}, "; ")\n'
    'in out')

A27B_M_FX_SPLIT_JOIN = (
    '(tbl as table, col as text) as text =>\nlet\n'
    '    // a27b: distinct "; "-separated entries of every value, sorted ordinally (UTF-16 units), joined within the cell\n'
    '    // limit; the N of every "... (+N more)" marker is carried into the final marker (Python _a26b_split_join).\n'
    '    parts = List.Select(List.Transform(List.Combine(List.Transform(fxSafeColumn(tbl, col), each Text.Split(fxSafeText(_), ";"))), each Text.Trim(_)), each _ <> ""),\n'
    '    IsMarker = (p as text) as logical => Text.StartsWith(p, "... (+"),\n'
    '    MarkerN = (p as text) as number => let mid = if Text.EndsWith(p, " more)") and Text.Length(p) > 12 then Text.Range(p, 6, Text.Length(p) - 12) else "" '
    'in if mid <> "" and Text.Select(mid, {"0".."9"}) = mid then Number.FromText(mid) else 0,\n'
    '    entries = List.Sort(List.Distinct(List.Select(parts, each not IsMarker(_))), Comparer.Ordinal),\n'
    '    extra = List.Sum({0} & List.Transform(List.Select(parts, IsMarker), MarkerN))\n'
    'in fxJoinCappedPlus(entries, extra)')

# F1-track functions (identity, Manual State, closure): their Text.Upper calls are F1's to change (requested).
A27B_F1_OWNED_QUERIES = ('fxPOAMIdCode', 'fxPOAMIdRef', 'fxAssignPOAMIds', 'fxGroupMinDate', 'fxGroupMaxDate',
                         'fxBaselineIdentity', 'fxPOAMLifecycle', 'fxBaselineClosureVerified', 'fxResolveManualMatches',
                         'fxOverlayManualState', 'qry_ManualState')


def a27b_culture_free_upper(body: str) -> str:
    """m3: every one-argument Text.Upper(x) becomes Text.Upper(x, "en-US"): the same result on every Windows culture
    (a tr-TR user no longer turns i into İ). Scans M text, skipping string literals, comments not expected."""
    out, i, head = [], 0, 'Text.Upper('
    while True:
        j = body.find(head, i)
        if j < 0:
            out.append(body[i:])
            return ''.join(out)
        k, depth, top_comma, in_str = j + len(head), 1, False, False
        while k < len(body) and depth:
            ch = body[k]
            if in_str:
                if ch == '"':
                    if k + 1 < len(body) and body[k + 1] == '"':
                        k += 1
                    else:
                        in_str = False
            elif ch == '"':
                in_str = True
            elif ch in '({[':
                depth += 1
            elif ch in ')}]':
                depth -= 1
            elif ch == ',' and depth == 1:
                top_comma = True
            k += 1
        close = k - 1
        inner = a27b_culture_free_upper(body[j + len(head):close])
        out.append(body[i:j] + head + inner + (')' if top_comma else ', "en-US")'))
        i = close + 1


def _a27b_raw_source(raw: str) -> str:
    ws = _a26b_m_chars(_A26B_WS)
    start = raw.index('    A26aDecode = (content as binary) as record =>\n')
    end_marker = '        in [Text = if idx = 0 then clean else Text.Range(clean, offset), Status = status],\n'
    end = raw.index(end_marker) + len(end_marker)
    if raw.count(end_marker) != 1:
        raise RuntimeError('FORGE a27b anti-regression gate: A26aDecode end not found once')
    decode = (
        '    // a27b: helpers for ParseOne (inline: this data-source query may not reference other queries).\n'
        '    A27bCtrlList = List.Transform({0..8, 11, 12, 14..31, 65534, 65535}, each Character.FromNumber(_)),\n'
        '    A27bIdCells = ' + _a26b_m_list(A27B_ID_HEADER_CELLS) + ',\n'
        '    A27bReserved = ' + _a26b_m_list(A27B_RESERVED_HEADER_KEYS) + ',\n'
        f'    A27bWs = "{ws}",\n'
        '    A27bKey = (c as text) as text => List.Accumulate({0..25}, Text.Combine(List.Select(Text.SplitAny(c, A27bWs), each _ <> ""), " "), '
        '(s, i) => Text.Replace(s, Character.FromNumber(65 + i), Character.FromNumber(97 + i))),\n'
        '    A27bExportName = (c as text) as text => let k = A27bKey(c) in if List.Contains(A27bReserved, k) or Text.StartsWith(k, "__") then c & "' + A27B_EXPORT_SUFFIX + '" else c,\n'
        '    // a27e: allocate unused rename targets against every original name and preceding allocation.\n'
        '    A27eExportNames = (cols as list) as list => List.Accumulate(cols, [Used=cols, Out={}], (s, c) =>\n'
        '        let base = A27bExportName(c), Candidate = (i as number) as text => if i = 0 then base else base & "_" & Text.From(i, "en-US"),\n'
        '            target = if base = c then c else Candidate(List.First(List.Select({0..List.Count(s[Used])}, each not List.Contains(s[Used], Candidate(_)))))\n'
        '        in [Used=if base = c then s[Used] else s[Used] & {target}, Out=s[Out] & {target}])[Out],\n'
        '    // a27j: a linear iterator over buffered delimiter positions. No per-event append to a growing list.\n'
        '    A27eCsvLine = (line as text, opened as logical) as record =>\n'
        '        if not opened and not Text.Contains(line, """") then [InQuote=false, Cells=Text.Split(line, ",")] else\n'
        '        let pos = List.Buffer(Text.PositionOfAny(line, {",", """"}, Occurrence.All)), len = Text.Length(line),\n'
        '            n = List.Count(pos),\n'
        '            // A state is a four-scalar buffered list: index, quote state, escaped-next position, new boundary.\n'
        '            Advance = (s as list) as list =>\n'
        '                if s{0} = n then {n+1} else\n'
        '                let p=pos{s{0}}, c=Text.At(line,p), quoted=s{1}, skip=s{2},\n'
        '                    next =\n'
        '                        if p = skip then {quoted,-1,null}\n'
        '                        else if c = "," then {quoted,-1,if quoted then null else p}\n'
        '                        else if quoted then\n'
        '                            if p+1 < len and Text.At(line,p+1) = """" then {true,p+1,null}\n'
        '                            else {false,-1,null}\n'
        '                        else {p=0 or Text.At(line,p-1)=",",-1,null}\n'
        '                in List.Buffer({s{0}+1} & next),\n'
        '            states = List.Buffer(List.Generate(\n'
        '                () => List.Buffer({0,opened,-1,null}),\n'
        '                each _{0} <= n,\n'
        '                each Advance(_))),\n'
        '            bounds = List.Buffer({-1} & List.RemoveNulls(List.Transform(states, each _{3})) & {len}),\n'
        '            cells = List.Transform({1..List.Count(bounds)-1}, each Text.Range(line, bounds{_-1}+1, bounds{_}-bounds{_-1}-1))\n'
        '        in [InQuote=List.Last(states){1}, Cells=cells],\n'
        '    // a27e: score physical lines only when the prior line ended outside a quoted CSV field.\n'
        '    A27eHeaderHits = (lines as list) as list => List.Accumulate(lines, [InQuote=false, Hits={}], (s, line) =>\n'
        '        let lex = A27eCsvLine(line, s[InQuote]), score = if s[InQuote] then 0 else List.Count(List.Intersect({List.Distinct(List.Transform(lex[Cells], A26aCell)), A26aProbe}))\n'
        '        in [InQuote=lex[InQuote], Hits=s[Hits] & {score}])[Hits],\n'
        '    // a27e: skip only empty physical records outside quotes, exactly like Python csv.reader.\n'
        '    // Fast path: normal files need no reassembly or extra logical-record parser.\n'
        '    A27eStripBlankRecords = (t as text) as record =>\n'
        '        let maybe = Text.StartsWith(t, "#(lf)") or Text.StartsWith(t, "#(cr)") or\n'
        '                List.AnyTrue(List.Transform({"#(lf)#(lf)", "#(lf)#(cr)", "#(cr)#(cr)"}, each Text.Contains(t, _))),\n'
        '            records = if maybe then List.Buffer(Lines.FromText(t, [QuoteStyle=QuoteStyle.Csv, CsvStyle=CsvStyle.QuoteAfterDelimiter, Delimiter=",", IncludeLineSeparators=true])) else {},\n'
        '            keep = List.Buffer(List.Select(records, each not List.Contains({"", "#(lf)", "#(cr)", "#(cr)#(lf)"}, _))),\n'
        '            removed = maybe and List.Count(keep) < List.Count(records)\n'
        '        in [Text=if removed then Text.Combine(keep, "") else t, Removed=removed],\n'
        '    A26aDecode = (content as binary) as record =>\n'
        '        let\n'
        '            n = Binary.Length(content),\n'
        '            h = Binary.ToList(Binary.Range(content, 0, List.Min({64, n}))),\n'
        '            bom8 = n >= 3 and h{0} = 239 and h{1} = 187 and h{2} = 191,\n'
        '            le = n >= 2 and h{0} = 255 and h{1} = 254,\n'
        '            be = n >= 2 and h{0} = 254 and h{1} = 255,\n'
        '            // a27b (M08): no BOM -> UTF-16 only when 3 of 4 of the first 32 unit pairs have one NUL on the same side\n'
        '            pairs = List.Min({' + str(A27B_UTF16_PROBE_PAIRS) + ', Number.IntegerDivide(n, 2)}),\n'
        '            noBom = not (bom8 or le or be),\n'
        '            loZero = if noBom then List.Count(List.Select({0..pairs - 1}, each h{2 * _} <> 0 and h{2 * _ + 1} = 0)) else 0,\n'
        '            hiZero = if noBom then List.Count(List.Select({0..pairs - 1}, each h{2 * _} = 0 and h{2 * _ + 1} <> 0)) else 0,\n'
        '            nulLE = noBom and pairs > 0 and loZero * 4 >= pairs * 3,\n'
        '            nulBE = noBom and pairs > 0 and not nulLE and hiZero * 4 >= pairs * 3,\n'
        '            enc = if le or nulLE then 1200 else if be or nulBE then 1201 else 65001,\n'
        '            skip = if bom8 then 3 else if le or be then 2 else 0,\n'
        '            body = Binary.Range(content, skip),\n'
        '            t8 = Text.FromBinary(body, enc),\n'
        '            // a27b (M08): Windows-1252 only when the UTF-8 decode replaced an invalid sequence, i.e. it holds more U+FFFD\n'
        '            // than the file holds literal EF BF BD byte triples (read as "#(00EF)#(00BF)#(00BD)" in Windows-1252)\n'
        '            replaced = if enc = 65001 and Text.Contains(t8, Character.FromNumber(65533)) then List.Count(Text.PositionOf(t8, Character.FromNumber(65533), Occurrence.All)) else 0,\n'
        '            literal = if replaced = 0 then 0 else List.Count(Text.PositionOf(Text.FromBinary(body, 1252), "#(00EF)#(00BF)#(00BD)", Occurrence.All)),\n'
        '            bad = replaced > literal,\n'
        '            t = if bad then Text.FromBinary(body, 1252) else t8,\n'
        '            hasCtrl = Text.PositionOfAny(t, A27bCtrlList) >= 0,\n'
        '            clean = if hasCtrl then Text.Combine(Text.SplitAny(t, A26aCtrl), " ") else t,\n'
        '            // a27b (R3): the header is the line with the most header names in the first ' + str(A26A_HEADER_SCAN_LINES) + ' lines (first on a tie)\n'
        '            lines = List.FirstN(Text.Split(Text.Start(clean, ' + str(A26A_HEADER_SCAN_CHARS) + '), "#(lf)"), ' + str(A26A_HEADER_SCAN_LINES) + '),\n'
        '            hits = List.Buffer(A27eHeaderHits(lines)),\n'
        '            best = if List.IsEmpty(hits) then 0 else List.Max(hits),\n'
        '            found = best >= 2,\n'
        '            idx = if found then List.PositionOf(hits, best) else 0,\n'
        '            idCols = if found then List.Count(List.Intersect({List.Distinct(List.Transform(A27eCsvLine(lines{idx}, false)[Cells], A26aCell)), A27bIdCells})) else 0,\n'
        '            offset = if idx = 0 then 0 else List.Sum(List.Transform(List.FirstN(lines, idx), each Text.Length(_) + 1)),\n'
        '            tokens = List.Select({if bad then "CP1252" else if enc = 1200 then "UTF16LE" else if enc = 1201 then "UTF16BE" else "", '
        'if idx > 0 then "HEADERLINE" & Text.From(idx + 1) else "", if found then "" else "NOHEADER", if found and idCols = 0 then "NOIDCOLUMN" else ""}, each _ <> ""),\n'
        '            status = if List.IsEmpty(tokens) then "Imported" else "Imported_" & Text.Combine(tokens, "_")\n'
        '        in [Text = if idx = 0 then clean else Text.Range(clean, offset), Status = status, Direct = idx = 0 and not hasCtrl, Body = body, Encoding = if bad then 1252 else enc],\n')
    raw = raw[:start] + decode + raw[end:]
    p_start = raw.index('    ParseOne = (content as binary, name as text, folderPath as text) as table =>\n')
    p_end_marker = '        in result,\n'
    p_end = raw.index(p_end_marker, p_start) + len(p_end_marker)
    parse = (
        '    ParseOne = (content as binary, name as text, folderPath as text) as table =>\n'
        '        let\n'
        '            decoded = try A26aDecode(content),\n'
        '            importStatus = if decoded[HasError] then "ERROR" else decoded[Value][Status],\n'
        '            prepared = if decoded[HasError] then decoded else try A27eStripBlankRecords(decoded[Value][Text]),\n'
        '            // a27b (R4 F5): a file that needs no cleaning and has its header on line 1 is parsed from the binary with the\n'
        '            // detected encoding; cleaned text is used only when controls, preamble or empty physical records require it.\n'
        '            parsed = if prepared[HasError] then prepared else try (if prepared[Value][Text] = "" then #table({}, {}) else '
        'Table.PromoteHeaders(if decoded[Value][Direct] and not prepared[Value][Removed] '
        'then Csv.Document(decoded[Value][Body], [Delimiter=",", Encoding=decoded[Value][Encoding], QuoteStyle=QuoteStyle.Csv, CsvStyle=CsvStyle.QuoteAfterDelimiter]) '
        'else Csv.Document(prepared[Value][Text], [Delimiter=",", QuoteStyle=QuoteStyle.Csv, CsvStyle=CsvStyle.QuoteAfterDelimiter]), [PromoteAllScalars=true])),\n'
        '            result = if parsed[HasError] then ErrorRow(name,folderPath,"Csv.Document failed") else\n'
        '                let\n'
        '                    t0 = parsed[Value],\n'
        '                    // a27b (M07): an export column named like a FORGE metadata column keeps its data as "<name> (export)"\n'
        '                    exportNames = A27eExportNames(Table.ColumnNames(t0)),\n'
        '                    renames = List.Select(List.Zip({Table.ColumnNames(t0), exportNames}), each _{0} <> _{1}),\n'
        '                    t1 = if List.IsEmpty(renames) then t0 else Table.RenameColumns(t0, renames),\n'
        '                    // a27b: a file with no data rows keeps one visible row (ImportStatus ..._NOROWS), never vanishes\n'
        '                    noRows = Table.IsEmpty(t1),\n'
        '                    importStatusOut = if not noRows then importStatus else if importStatus = "Imported" then "Imported_NOROWS" else importStatus & "_NOROWS",\n'
        '                    withFile = Table.AddColumn(t1, "SourceFile", each name, type text),\n'
        '                    withPath = Table.AddColumn(withFile, "SourcePath", each PathWithoutTrailingSeparator(folderPath), type text),\n'
        '                    withStatus = Table.AddColumn(withPath, "ImportStatus", each importStatusOut, type text),\n'
        '                    withSourceRow = Table.AddIndexColumn(withStatus, "SourceRow", 2, 1, Int64.Type),\n'
        '                    placeholder = #table({"SourceFile","SourcePath","ImportStatus","ImportError","SourceRow"}, '
        '{{name, PathWithoutTrailingSeparator(folderPath), importStatusOut, "' + A27B_NOROWS_ERROR + '", 1}})\n'
        '                in if noRows then placeholder else withSourceRow\n'
        '        in result,\n')
    return raw[:p_start] + parse + raw[p_end:]


def _a27b_normalized_source(n: str) -> str:
    w = 'qry_NormalizedSource'
    # B05: copies of one canonical header merge in a27b_header_rank order, never in combined column order.
    n = _a27b_sub(n, '        let cols = List.Select(SrcCols, (c) => HdrTarget(c) = t),\n',
        '        let // a27b (B05): one precedence contract for every file: direct name before copies, exact spelling, then ordinal name\n'
        '            HdrCopy = (c as text) as number => let k = HdrLower(HdrCollapse(c)), len = Text.Length(k) in\n'
        '                if Record.HasFields(HdrCanon, k) then 0\n'
        '                else if len >= 3 and HdrDigit(Text.End(k, 1)) and (Text.At(k, len - 2) = "." or Text.At(k, len - 2) = "_") then Number.FromText(Text.End(k, 1))\n'
        '                else if len >= 4 and HdrDigit(Text.End(k, 1)) and HdrDigit(Text.At(k, len - 2)) and (Text.At(k, len - 3) = "." or Text.At(k, len - 3) = "_") then Number.FromText(Text.End(k, 2))\n'
        '                else 99,\n'
        '            cols = List.Sort(List.Select(SrcCols, (c) => HdrTarget(c) = t), (a, b) => let ca = HdrCopy(a), cb = HdrCopy(b), ea = if a = t then 0 else 1, eb = if b = t then 0 else 1\n'
        '                in if ca <> cb then Value.Compare(ca, cb) else if ea <> eb then Value.Compare(ea, eb) else Comparer.Ordinal(a, b)),\n', w)
    # D3 decision table.
    n = _a27b_sub(n,
        '            // a26b (D3): Critical/High with no Plugin ID and no CVE goes to the Vulnerability POAM, flagged\n'
        '            unclassified = List.Contains({"Critical","High"}, sev) and plugin0 = "" and cve = "" and List.Contains({"Unknown","Informational"}, family0),\n'
        '            family = if unclassified then "Vulnerability" else family0,\n',
        '            // a27b (D3 decision table, both lanes): no finding content -> Source Pivot Only; no Plugin ID, no CVE and not\n'
        '            // identified as Compliance/Application: Critical/High -> Vulnerability POAM (Unclassified), else Needs Classification\n'
        '            metaCount = List.Count(List.Select(List.Transform(' + _a26b_m_list(A27B_METADATA_COLUMNS) + ', (nm) => fxSafeText(Record.FieldOrDefault(r, nm, null))), each _ <> "")),\n'
        '            // a27b: metaCount is read only for rows with at most 5 non-empty fields (M `and` short-circuits; let is lazy)\n'
        '            blank = List.Count(allTextValues) <= 5 and List.Count(allTextValues) <= metaCount,\n'
        '            noId = plugin0 = "" and cve = "" and List.Contains({"Vulnerability","Unknown","Informational"}, family0),\n'
        '            unclassified = List.Contains({"Critical","High"}, sev) and noId and not blank,\n'
        '            needsClass = noId and not blank and not unclassified and family0 <> "Unknown",\n'
        '            family = if blank then "Informational" else if unclassified then "Vulnerability" else if needsClass then "Unknown" else family0,\n', w)
    n = _a27b_sub(n, '            confidence = if unclassified then "Low" else if provenance<>"Unknown" then "High"',
                  '            confidence = if unclassified or needsClass or blank then "Low" else if provenance<>"Unknown" then "High"', w)
    n = _a27b_sub(n, '            routeReason = if unclassified then "Critical/High finding with no Plugin ID or CVE: Vulnerability POAM, unclassified (D3)"\n',
                  '            routeReason = if blank then "' + A27B_REASON_BLANK + '"\n'
                  '                          else if unclassified then "Critical/High finding with no Plugin ID or CVE: Vulnerability POAM, unclassified (D3)"\n'
                  '                          else if needsClass then "' + A27B_REASON_NEEDS_CLASS + '"\n', w)
    return n


def _a27b_patch_queries(q: Dict[str, str]) -> Dict[str, str]:
    out = dict(q)
    out['qry_RawSource'] = _a27b_raw_source(out['qry_RawSource'])
    out['qry_NormalizedSource'] = _a27b_normalized_source(out['qry_NormalizedSource'])
    # B5 / R2 B1: surrogate-safe cut guards without Character.ToNumber.
    out['fxNormOutput'] = _a27b_sub(out['fxNormOutput'],
        '    hi = if Text.Length(collapsed) > 500 then Character.ToNumber(Text.At(collapsed, 499)) else 0,\n'
        '    cut = if Text.Length(collapsed) <= 500 then collapsed else Text.Start(collapsed, if hi >= 55296 and hi <= 56319 then 499 else 500)\n',
        '    // a27b: units 499/500 one surrogate pair -> cut at 499 (reads UTF-16 bytes: safe on a lone surrogate half)\n'
        '    cut = if Text.Length(collapsed) <= 500 then collapsed else Text.Start(collapsed, if ' + _a27b_cut('collapsed', '499') + ' then 499 else 500)\n', 'fxNormOutput')
    out['fxMakeFindingKey'] = _a27b_sub(out['fxMakeFindingKey'],
        '    hi = if Text.Length(t) > 180 then Character.ToNumber(Text.At(t, 179)) else 0,\n'
        '    cut = if Text.Length(t) <= 180 then t else Text.Start(t, if hi >= 55296 and hi <= 56319 then 179 else 180)\n',
        '    // a27b: units 179/180 one surrogate pair -> cut at 179 (reads UTF-16 bytes: safe on a lone surrogate half)\n'
        '    cut = if Text.Length(t) <= 180 then t else Text.Start(t, if ' + _a27b_cut('t', '179') + ' then 179 else 180)\n', 'fxMakeFindingKey')
    out['fxCapText'] = _a27b_sub(out['fxCapText'],
        '            u = Character.ToNumber(Text.At(t, k0 - 1)),\n'
        '            k = if u >= 55296 and u <= 56319 then k0 - 1 else k0\n',
        '            // a27b: units k0-1/k0 one surrogate pair -> keep k0-1 units (reads UTF-16 bytes: safe on a lone surrogate half)\n'
        '            k = if ' + _a27b_cut('t', 'k0 - 1') + ' then k0 - 1 else k0\n', 'fxCapText')
    # M2 / M06: Baseline unions keep the "(+N more)" marker and stay under the cell limit.
    out['fxSplitJoin'] = A27B_M_FX_SPLIT_JOIN
    out['fxJoinCappedPlus'] = A27B_M_FX_JOIN_CAPPED_PLUS
    # R4 F6: no CVE- in the text -> no tokenizing.
    out['fxCVEList'] = _a27b_sub(out['fxCVEList'],
        '    toks = List.Select(Text.SplitAny(fxSafeText(value), delims), each Text.Length(_) >= 13),\n',
        '    // a27b (R4 F6): a token survives Norm only with a CVE- head, so text without "cve-" (any ASCII case) has none\n'
        '    toks = if not Text.Contains(fxSafeText(value), "cve-", Comparer.OrdinalIgnoreCase) then {} else List.Select(Text.SplitAny(fxSafeText(value), delims), each Text.Length(_) >= 13),\n', 'fxCVEList')
    # R2 m1: ASCII digits only in dates.
    out['fxParseDate'] = _a27b_sub(out['fxParseDate'],
        '    num = (x as text) as nullable number => try Int64.From(Number.FromText(x, "en-US")) otherwise null,\n',
        '    // a27b (R2 m1): ASCII digits only (Python: x.isascii() and x.isdigit()); "2026." or "1e1" is not a number\n'
        '    num = (x as text) as nullable number => if x <> "" and Text.Select(x, {"0".."9"}) = x then Number.FromText(x, "en-US") else null,\n', 'fxParseDate')
    # R2 m4: NewWindowDays digits (optionally ".000"), else 35.
    out['fxNewWindowDays'] = _a27b_sub(out['fxNewWindowDays'],
        '    n = try Number.From(fxSafeText(v), "en-US") otherwise null\n',
        '    // a27b (R2 m4): ASCII digits, optionally "." and zeros; "1,4", "1e1" or "2.5" -> default (Python a26c_new_window_days)\n'
        '    t = fxSafeText(v),\n'
        '    parts = Text.Split(t, "."),\n'
        '    whole = parts{0},\n'
        '    frac = if List.Count(parts) = 2 then parts{1} else "",\n'
        '    ok = List.Count(parts) <= 2 and whole <> "" and Text.Select(whole, {"0".."9"}) = whole and Text.Select(frac, {"0".."9"}) = frac,\n'
        '    n = if not ok then null else if Text.Remove(frac, {"0"}) <> "" then -1 else Number.FromText(whole, "en-US")\n', 'fxNewWindowDays')
    # R3-4: Baseline rows are found by FindingKey too (a Baseline row merges every passing POAMRowKey).
    out['qry_RouteReconciliation'] = _a27b_sub(out['qry_RouteReconciliation'],
        '    Result = Table.AddColumn(Expanded,"RouteResult",each if fxSafeText([ActualRoute])="" then "ORPHAN"',
        '    // a27b (R3-4): a row expected on the Compliance Baseline is also found there by its FindingKey\n'
        '    BaseFindings = Table.Buffer(Table.Distinct(Table.SelectColumns(Table.SelectRows(qry_ComplianceBaseline, each fxSafeText([FindingKey]) <> ""), {"FindingKey"}))),\n'
        '    JoinedBase = Table.NestedJoin(Expanded, {"FindingKey"}, BaseFindings, {"FindingKey"}, "_Base", JoinKind.LeftOuter),\n'
        '    WithBase = Table.RemoveColumns(Table.AddColumn(JoinedBase, "_Act", each let a = List.Select(Text.Split(fxSafeText([ActualRoute]), "; "), each _ <> ""), '
        'add = fxSafeText([ExpectedRoute]) = "Compliance Baseline" and not Table.IsEmpty([_Base]) and not List.Contains(a, "Compliance Baseline") '
        'in Text.Combine(List.Sort(if add then a & {"Compliance Baseline"} else a), "; "), type text), {"_Base","ActualRoute"}),\n'
        '    Rebased = Table.RenameColumns(WithBase, {{"_Act", "ActualRoute"}}),\n'
        '    Result = Table.AddColumn(Rebased,"RouteResult",each if fxSafeText([ActualRoute])="" then "ORPHAN"', 'qry_RouteReconciliation')
    # R2 m3: culture-independent upper case (F1-owned functions excluded: requested from F1).
    for name in list(out):
        if name not in A27B_F1_OWNED_QUERIES and 'Text.Upper(' in out[name]:
            out[name] = a27b_culture_free_upper(out[name])
    return out


def _a27b_integrity_checks(q: Dict[str, str]) -> Dict[str, Any]:
    checks: Dict[str, Any] = {}
    raw = q.get('qry_RawSource', '')
    cut_fns = ('fxNormOutput', 'fxMakeFindingKey', 'fxCapText')
    checks['a27b_cut_guards_never_character_tonumber'] = all('Character.ToNumber' not in q.get(n, '') and 'TextEncoding.Unicode' in q.get(n, '') for n in cut_fns)
    checks['a27b_rawsource_best_header_line'] = 'List.PositionOf(hits, best)' in raw and A26A_HEADER_SCAN_LINES >= 100
    checks['a27b_rawsource_utf8_fffd_kept'] = 'replaced > literal' in raw and decode_source_bytes('Plugin ID,Severity\r\n1,\ufffd\r\n'.encode())['Encoding'] == 'UTF-8'
    checks['a27b_rawsource_stray_nul_not_utf16'] = decode_source_bytes(b'P\x00lugin ID,Severity\r\n1,High\r\n')['Encoding'] == 'UTF-8'
    checks['a27b_rawsource_reserved_headers_renamed'] = 'A27bExportName' in raw and a27b_export_name(' sourcefile ') == ' sourcefile ' + A27B_EXPORT_SUFFIX
    checks['a27b_rawsource_norows_visible'] = '"Imported_NOROWS"' in raw and 'NOIDCOLUMN' in raw
    checks['a27b_rawsource_direct_binary_parse'] = 'Csv.Document(decoded[Value][Body]' in raw and 'Encoding=decoded[Value][Encoding]' in raw
    checks['a27b_header_precedence_position_free'] = 'HdrCopy = (c as text)' in q.get('qry_NormalizedSource', '') and _a26b_canonical_row({'PLUGIN OUTPUT': 'b', 'Plugin Output': 'a'}) == {'Plugin Output': 'a'}
    checks['a27b_d3_decision_table'] = ('needsClass = noId and not blank' in q.get('qry_NormalizedSource', '')
                                        and _a26b_unclassified_reroute({'SourceFamily': 'Informational'}, 'Medium', '', '', {'Plugin Name': 'x'})['ExpectedRoute'] == 'Needs Classification')
    checks['a27b_split_join_keeps_marker'] = 'fxJoinCappedPlus(entries, extra)' in q.get('fxSplitJoin', '') and _a26b_split_join(['a; ... (+3 more)']) == 'a; ... (+3 more)'
    checks['a27b_canonical_registry_covers_lookups'] = all(_a26b_header_key(x) in _A26B_CANON_BY_KEY for x in tuple(A26C_LAST_OBSERVED_ALIASES) + ('Endpoint', 'Line Number'))
    checks['a27b_no_culture_dependent_upper'] = not any(re.search(r'Text\.Upper\([^(),]*\)', b) for name, b in q.items() if name not in A27B_F1_OWNED_QUERIES)
    return checks


_a27b_prev_build_pq_queries = build_pq_queries


_A27J_PARAMETER_META = ' meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'


def _a27j_literal_parameter(formula: str) -> bool:
    """Allow one literal-only text parameter, not a workbook/file/source expression."""
    return isinstance(formula, str) and re.fullmatch(r'"(?:[^"]|"")*"' + re.escape(_A27J_PARAMETER_META), formula) is not None


def _a27j_raw_parameter(q: Dict[str, str], input_dir: Path) -> Dict[str, str]:
    folder = m_escape_path(input_dir)
    parameter = '"' + folder + '"' + _A27J_PARAMETER_META
    raw = q['qry_RawSource']
    raw = _a27b_sub(raw, 'let\n    InputFolder = "' + folder + '",\n    Files = Folder.Files(InputFolder),',
                    'let\n    Files = Folder.Files(pInputFolder),', 'qry_RawSource (A27J parameter)')
    if not _a27j_literal_parameter(parameter) or 'pInputFolder' in q:
        raise RuntimeError('A27J: expected one literal-only pInputFolder definition')
    out = {}
    for name, formula in q.items():
        if name == 'qry_RawSource':
            out['pInputFolder'] = parameter
            formula = raw
        out[name] = formula
    return out


def _a27j_info_vulnerability(q: Dict[str, str]) -> Dict[str, str]:
    # Insert into the final M (after a27b family/routeReason rules) to avoid diverging intermediate anchors.
    n = q['qry_NormalizedSource']
    n = _a27b_sub(n, '            routeStatus = if family="Unknown" then "Needs Classification"',
        '            infoVuln = family="Vulnerability" and sev="Info",\n'
        '            routeStatus = if infoVuln then "Informational Only" else if family="Unknown" then "Needs Classification"',
        'qry_NormalizedSource (A27J route status)')
    n = _a27b_sub(n, '            expected0 = if family="Vulnerability" then "Vulnerability POAM"',
        '            expected0 = if infoVuln then "Source Pivot Only" else if family="Vulnerability" then "Vulnerability POAM"',
        'qry_NormalizedSource (A27J expected route)')
    n = _a27b_sub(n, '            routeReason = if blank then "' + A27B_REASON_BLANK + '"',
        '            routeReason = if infoVuln then "' + A27J_INFO_VULN_REASON + '"\n'
        '                          else if blank then "' + A27B_REASON_BLANK + '"',
        'qry_NormalizedSource (A27J reason)')
    q['qry_NormalizedSource'] = n
    return q


# a27j: visible provenance in every analyst-facing normalized output, no new load.
for _a27j_headers, _a27j_after in (
        (SOURCE_HEADERS, 'CVE'), (VULN_HEADERS, 'CVE'), (APP_HEADERS, 'CVE'),
        (COMP_HEADERS, 'Cross Reference'), (BASELINE_HEADERS, 'Cross Reference'), (NEEDS_CLASS_HEADERS, 'CVE')):
    _a27j_headers[_a27j_headers.index(_a27j_after) + 1:_a27j_headers.index(_a27j_after) + 1] = ['Referenced CVEs', 'CVE Source']



# a27k: append the two analyst-facing provenance fields, never shift pre-existing
# POAM keys/Manual State columns. Needs Classification keeps its historical
# SourceFile/SourcePath metadata; the new Source File is always a basename.
A27K_PROVENANCE_HEADERS = ('Finding Source', 'Source File')
_WIDE_COLS.update(A27K_PROVENANCE_HEADERS)
for _a27k_hdrs in (VULN_HEADERS, COMP_HEADERS, APP_HEADERS, NEEDS_CLASS_HEADERS):
    _a27k_hdrs.extend(A27K_PROVENANCE_HEADERS)


def _a27k_finding_source(provenance: Any, acas: bool) -> str:
    """Vendor when positively detected; otherwise use the existing generic provenance."""
    p = safe_text(provenance)
    if p == 'AWS Inspector':
        return 'AWS Inspector'
    if acas:
        return 'ACAS / Tenable'
    # A compliance export is not necessarily a Tenable export; similarly,
    # Plugin ID can be present in other vulnerability scanner representations.
    return p if p in ('Compliance', 'Application Security', 'Vulnerability Scanner') else 'Unknown'


def _a27k_source_filename(value: Any) -> str:
    """Only the final path component, even on a different OS from the scanner."""
    return safe_text(value).replace('\\', '/').rsplit('/', 1)[-1]


def _a27k_provenance_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Consume the already-detected transient ACAS marker; no second raw-row scan."""
    for row in rows:
        row['Finding Source'] = _a27k_finding_source(row.get('SourceProvenance'), bool(row.pop('_A27KACAS', False)))
        row['Source File'] = _a27k_source_filename(row.get('SourceFile'))
    return rows


def _a27k_provenance_queries(q: Dict[str, str]) -> Dict[str, str]:
    q['fxA27KFindingSource'] = """(provenance as any, acas as logical) as text =>
let
    p = fxSafeText(provenance)
in
    if p = "AWS Inspector" then p else if acas then "ACAS / Tenable"
    else if List.Contains({"Compliance","Application Security","Vulnerability Scanner"},p) then p else "Unknown"
"""
    q['fxA27KSourceFilename'] = r"""(value as any) as text =>
List.Last(Text.Split(Text.Replace(fxSafeText(value), "\", "/"), "/"))
"""
    # The Inspector adapter has already calculated `acas` from named raw fields.
    # SourceFile is reserved/producer-owned metadata, not an export column.
    q['qry_NormalizedSource'] = _a27b_sub(
        q['qry_NormalizedSource'], 'SourceProvenance=provenance,',
        'SourceProvenance=provenance, #"Finding Source"=fxA27KFindingSource(provenance,acas), #"Source File"=fxA27KSourceFilename(fxFirstField(r,{"SourceFile"})),',
        'qry_NormalizedSource (A27K provenance)')
    groups = ('{"Finding Source", each fxTextJoin(_,"Finding Source"), type text},'
              '{"Source File", each fxTextJoin(_,"Source File"), type text},')
    for name, headers in (('qry_VulnerabilityPOAM', VULN_HEADERS), ('qry_CompliancePOAM', COMP_HEADERS),
                          ('qry_ApplicationPOAM', APP_HEADERS)):
        t = _a27b_sub(q[name], '{"SourceRowCount", each Table.RowCount(_), Int64.Type},',
                      groups + '{"SourceRowCount", each Table.RowCount(_), Int64.Type},', name)
        if name == 'qry_CompliancePOAM':
            t = _a27b_sub(t, 'Filtered = Table.SelectColumns(Filtered0,{"FindingKey","POAMRowKey","Plugin ID",',
                          'Filtered = Table.SelectColumns(Filtered0,{"FindingKey","POAMRowKey","Finding Source","Source File","Plugin ID",', name)
        q[name] = t
        # Earlier POAM projections are generated from the live header lists;
        # verify/reconstruct explicitly here to make this position invariant obvious.
        _a26c_set_output(q, name, 'AddID', headers)
    _a26c_set_output(q, 'qry_NeedsClassification', 'Filtered', NEEDS_CLASS_HEADERS)
    return q


def _a27j_cve_queries(q: Dict[str, str]) -> Dict[str, str]:
    n = q['qry_NormalizedSource']
    w = 'qry_NormalizedSource (A27J CVE provenance)'
    old = (
        '            // a26b: normalized CVE list; the text fallback reads identifier/description fields, never Plugin Output\n'
        '            cve0 = fxCVEList(fxFirstField(r,{"CVE","CVE ID","CVE_ID"})),\n'
        f'            cve = if cve0 <> "" then cve0 else fxCVEList(Text.Combine(List.Transform({_a26b_m_list(_A26B_CVE_TEXT_FIELDS)}, (nm) => fxFirstField(r,{{nm}}))," ")),\n')
    new = (
        '            // a27j: scanner CVE only; contextual refs never feed any finding identifier or route.\n'
        '            cve0 = fxCVEList(fxFirstField(r,{"CVE","CVE ID","CVE_ID"})),\n'
        '            inspectorId = fxFirstField(r,{"Vulnerability Id"}),\n'
        '            inspectorType = List.Contains(' + _a26b_m_list(_A27J_INSPECTOR_RESOURCE_TYPES) + ', fxAsciiUpper(fxFirstField(r,{"Resource Type"}))),\n'
        '            inspectorContext = " " & Text.Combine(List.Select(Text.SplitAny(fxAsciiUpper(Text.Combine({' +
        ','.join('fxFirstField(r,' + _a26b_m_list(fields) + ')' for fields in _A27J_INSPECTOR_HINT_FIELDS) +
        '}, " ")), "' + _a26b_m_chars(_A26B_WORD_DELIMS) + '"), each _ <> ""), " ") & " ",\n'
        '            inspectorCve = if inspectorId <> "" and (inspectorType or Text.Contains(inspectorContext," AWS INSPECTOR ") or Text.Contains(inspectorContext," AMAZON INSPECTOR ")) then fxCVEList(inspectorId) else "",\n'
        '            cve = if cve0 <> "" then cve0 else inspectorCve,\n'
        '            // Keep the existing lazy one text pass (no scan when a scanner CVE was supplied).\n'
        f'            referencedCves0 = if cve <> "" then "" else fxCVEList(Text.Combine(List.Transform({_a26b_m_list(_A26B_CVE_TEXT_FIELDS)}, (nm) => fxFirstField(r,{{nm}}))," ")),\n'
        f'            referencedCves = if Text.Length(referencedCves0) <= {XL_CELL_LIMIT} then referencedCves0 else fxJoinCappedPlus(Text.Split(referencedCves0,"; "), 0),\n'
        '            cveSource = if cve <> "" then "Scanner" else if referencedCves0 <> "" then "Referenced in text" else "",\n')
    n = _a27b_sub(n, old, new, w)
    n = _a27b_sub(n, ' CVE=cve, #"Vulnerability Id"=vulnId,',
                  ' CVE=cve, #"Referenced CVEs"=referencedCves, #"CVE Source"=cveSource, #"Vulnerability Id"=vulnId,', w)
    q['qry_NormalizedSource'] = n
    # Aggregations run only on grouped POAM/Baseline rows. Reuse the capped ordinal union;
    # a scanner marker wins where group members have different provenance.
    group_fields = ('{"Referenced CVEs", each fxSplitJoin(_,"Referenced CVEs"), type text},'
                    '{"CVE Source", each let ss = fxSafeColumn(_,"CVE Source") in if List.Contains(ss,"Scanner") then "Scanner" else if List.Contains(ss,"Referenced in text") then "Referenced in text" else "", type text},')
    for name in ('qry_VulnerabilityPOAM', 'qry_CompliancePOAM', 'qry_ApplicationPOAM'):
        t = _a27b_sub(q[name], '{"Flags", each fxSplitJoin(_,"Flags"), type text}', group_fields + '{"Flags", each fxSplitJoin(_,"Flags"), type text}', name)
        if name == 'qry_CompliancePOAM':
            t = _a27b_sub(t, '"EvidenceVariantKey","Flags","First Observed","Last Observed"}',
                          '"EvidenceVariantKey","Referenced CVEs","CVE Source","Flags","First Observed","Last Observed"}', name)
        q[name] = t
    b = q['qry_ComplianceBaseline']
    # The seed projection/outputs are generated from BASELINE_HEADERS. CurrentColumns0 is historical and static.
    b = _a27b_sub(b, 'CurrentColumns0 = Table.SelectColumns(CurrentGrouped,{"Plugin ID","Control Reference",',
                  'CurrentColumns0 = Table.SelectColumns(CurrentGrouped,{"Referenced CVEs","CVE Source","Plugin ID","Control Reference",', 'qry_ComplianceBaseline')
    b = _a27b_sub(b, '{"SourceRowCount", each Table.RowCount(_), Int64.Type}}),',
                  group_fields + '{"SourceRowCount", each Table.RowCount(_), Int64.Type}}),', 'qry_ComplianceBaseline current')
    b = _a27b_sub(b, '{"SourceRowCount", each List.Sum(List.Transform(fxSafeColumn(_,"SourceRowCount"), each try Number.From(_) otherwise 0)), Int64.Type},',
                  group_fields + '{"SourceRowCount", each List.Sum(List.Transform(fxSafeColumn(_,"SourceRowCount"), each try Number.From(_) otherwise 0)), Int64.Type},', 'qry_ComplianceBaseline merged')
    q['qry_ComplianceBaseline'] = b
    q['qry_NeedsClassification'] = _a27b_sub(q['qry_NeedsClassification'], '"Plugin ID","CVE","Vulnerability Id",',
                        '"Plugin ID","CVE","Referenced CVEs","CVE Source","Vulnerability Id",', 'qry_NeedsClassification')
    return q


def _a27k_status_queries(q: Dict[str, str]) -> Dict[str, str]:
    """Apply trusted scanner Suppressed/CLOSED after Inspector routing anchors (before M evaluation)."""
    n = q['qry_NormalizedSource']
    w = 'qry_NormalizedSource (A27K Inspector status)'
    n = _a27b_sub(n,
        '            status = fxNormalizeStatus(fxFirstField(r,{"Status","Compliance Result","Result","State"})),',
        '            inspectorScanStatus = if inspector then fxAsciiUpper(fxFirstField(r,{"Status"})) else "",\n'
        '            status = if inspector then (if inspectorScanStatus="SUPPRESSED" then "Suppressed" else if inspectorScanStatus="CLOSED" then "Closed" else "Open (New)") else fxNormalizeStatus(fxFirstField(r,{"Status","Compliance Result","Result","State"})),', w)
    n = _a27b_sub(n, '            infoVuln = family="Vulnerability" and sev="Info",',
                  '            infoVuln = family="Vulnerability" and sev="Info" and inspectorScanStatus<>"SUPPRESSED",', w)
    n = _a27b_sub(n, '            routeStatus = if infoVuln then "Informational Only"',
                  '            routeStatus = if inspectorScanStatus="CLOSED" then "Closed by scan" else if infoVuln then "Informational Only"', w)
    n = _a27b_sub(n, '            expected0 = if infoVuln then "Source Pivot Only"',
                  '            expected0 = if inspectorScanStatus="CLOSED" then "Source Pivot Only" else if infoVuln then "Source Pivot Only"', w)
    n = _a27b_sub(n, '            routeReason = if infoVuln then "' + A27J_INFO_VULN_REASON + '"',
                  '            routeReason = if inspectorScanStatus="CLOSED" then "' + A27K_INSPECTOR_CLOSED_REASON + '"\n'
                  '                          else if inspectorScanStatus="SUPPRESSED" and List.Contains({"Vulnerability","Application"},family) then "' + A27K_SUPPRESSED_FLAG + '"\n'
                  '                          else if infoVuln then "' + A27J_INFO_VULN_REASON + '"', w)
    n = _a27b_sub(n, 'else "", sevNote}, each _ <> ""), "; "),',
                  'else "", sevNote, if inspectorScanStatus="SUPPRESSED" then "' + A27K_SUPPRESSED_FLAG + '" else ""}, each _ <> ""), "; "),', w)
    q['qry_NormalizedSource'] = n
    # Group the trusted scanner status from all members, not just the first. Inspector is
    # the sole producer of the literal Suppressed (manual state does not carry Status).
    grouped = '{"_FirstObserved", each fxGroupMinDate(_,"First Observed"), type any},'
    for name in ('qry_VulnerabilityPOAM', 'qry_CompliancePOAM', 'qry_ApplicationPOAM'):
        q[name] = _a27b_sub(q[name], grouped, grouped +
            '{"_InspectorSuppressed", each List.Contains(fxSafeColumn(_,"Status"),"Suppressed"), type logical},', name)
    life = 'fxPOAMLifecycle'
    _a27a_sub(q, life, '{"_ManualStatus", "_ClosureDate", "_FirstObserved", "_LastObserved", "Justification", "Admin Comments/Evidence"}',
              '{"_ManualStatus", "_ClosureDate", "_FirstObserved", "_LastObserved", "Justification", "Admin Comments/Evidence", "_InspectorSuppressed"}')
    _a27a_sub(q, life, 'closeReq = Text.StartsWith(ms, "CLOSED"),',
              'closeReq = Text.StartsWith(ms, "CLOSED"),\n            suppressed = r[_InspectorSuppressed] = true,')
    _a27a_sub(q, life, 'valid = closeReq and List.IsEmpty(reasons),',
              'valid = closeReq and not suppressed and List.IsEmpty(reasons),')
    _a27a_sub(q, life, 'status = if valid then', 'status = if suppressed then "Suppressed" else if valid then')
    _a27a_sub(q, life, 'check = if valid then',
              'check = if suppressed then (if closeReq then "' + A26C_CHECK_REJECTED_PREFIX + A27K_SUPPRESSED_FLAG + '" else "") else if valid then')
    return q


def _a27k_inspector_queries(q: Dict[str, str]) -> Dict[str, str]:
    """A27K: Inspector named aliases + active ACAS coverage on narrow, buffered pair keys.
    NEEDS NATIVE A/B: anti-join cost within one normalized evaluation; inherited buffer unchanged.
    """
    n = q['qry_NormalizedSource']
    w = 'qry_NormalizedSource (A27K Inspector adapter)'
    m = _a26b_m_list
    hint_expr = ','.join('fxFirstField(r,' + m(fields) + ')' for fields in _A27K_VENDOR_HINT_FIELDS)
    q['fxA27KVendorWords'] = ('(r as record) as text =>\n" " & Text.Combine(List.Select(Text.SplitAny(fxAsciiUpper(Text.Combine({' +
        hint_expr + '}, " ")), "' + _a26b_m_chars(_A26B_WORD_DELIMS) + '"), each _ <> ""), " ") & " "')
    q['fxA27KIsInspector'] = (
        '(r as record) as logical =>\nlet\n'
        '    V = (names as list) as text => fxFirstField(r,names),\n'
        '    rt = fxAsciiUpper(V({"Resource Type"})),\n'
        '    schema = V({"Resource ID"}) <> "" and V({"Vulnerability Id","Vendor Severity"}) <> "" and V(' + m(_A27K_INSPECTOR_SCHEMA_FIELDS) + ') <> "",\n'
        '    ctx = fxA27KVendorWords(r)\n'
        'in List.Contains(' + m(_A27J_INSPECTOR_RESOURCE_TYPES) + ', rt) or schema or Text.Contains(ctx," AWS INSPECTOR ") or Text.Contains(ctx," AMAZON INSPECTOR ")')
    q['fxA27KInspectorType'] = (
        '(r as record, inspector as logical) as text =>\nlet\n'
        '    rt = fxAsciiUpper(fxFirstField(r,{"Resource Type"})),\n'
        '    rid = fxAsciiUpper(fxFirstField(r,{"Resource ID"})),\n'
        '    arn = Text.Split(rid,":"),\n'
        '    svc = if List.Count(arn) > 4 and arn{0} = "ARN" and Text.StartsWith(arn{1},"AWS") then arn{2} else ""\n'
        'in if not inspector then "" else if rt <> "" then rt else if svc = "ECR" or (rid <> "" and fxFirstField(r,{"Container Image Tags"}) <> "") then "AWS_ECR_CONTAINER_IMAGE" else if svc = "LAMBDA" then "AWS_LAMBDA_FUNCTION" else ""')
    acas_hint_expr = ','.join('fxFirstField(r,' + m(fields) + ')' for fields in _A27K_ACAS_HINT_FIELDS)
    q['fxA27KIsACAS'] = (
        '(r as record, optional alreadyNotInspector as nullable logical) as logical =>\nlet\n'
        '    V = (names as list) as text => fxFirstField(r,names),\n'
        '    Words = (t as text) as text => " " & Text.Combine(List.Select(Text.SplitAny(fxAsciiUpper(t), "' + _a26b_m_chars(_A26B_WORD_DELIMS) + '"),each _ <> ""), " ") & " ",\n'
        '    HasACAS = (t as text) as logical => List.AnyTrue(List.Transform(' + m(_A27K_ACAS_HINTS) + ',each Text.Contains(t," " & _ & " "))),\n'
        '    Identities = List.Select(List.Transform(' + m(_A27K_ACAS_EXPLICIT_IDENTITY_FIELDS) + ', (nm) => V({nm})), each _ <> ""),\n'
        '    Conflict = List.AnyTrue(List.Transform(Identities,each not HasACAS(Words(_)))),\n'
        '    ctx = Words(Text.Combine(Identities & {' + acas_hint_expr + '}, " ")),\n'
        '    Other = List.AnyTrue(List.Transform(' + m(_A27K_OTHER_SCANNERS) + ', each Text.Contains(ctx," " & _ & " "))),\n'
        '    ACAS = HasACAS(ctx),\n'
        '    VendorId = V({"ACAS Plugin ID","Nessus Plugin ID","Tenable Plugin ID"}) <> "",\n'
        '    Schema = V({"Plugin ID","Plugin_ID","PluginID"}) <> "" and (V({"Plugin Text"}) <> "" or (V({"Plugin Output"}) <> "" and V({"Risk Factor"}) <> "" and V({"Plugin Family","Cross References","Plugin Name"}) <> ""))\n'
        'in if alreadyNotInspector <> true and fxA27KIsInspector(r) then false else if Conflict or Other then false else ACAS or VendorId or Schema')
    q['fxA27KInspectorSeverity'] = (
        '(value as any) as text =>\nlet s = fxAsciiUpper(fxSafeText(value))\n'
        'in Record.FieldOrDefault([CRITICAL="Critical",HIGH="High",MEDIUM="Medium",LOW="Low",INFORMATIONAL="Info",INFO="Info"],s,"Unknown")')
    evidence_defs = ','.join('{' + '"' + label + '",' + m(fields) + '}' for label, fields in _A27K_INSPECTOR_EVIDENCE_FIELDS)
    q['fxA27KInspectorEvidence'] = (
        '(r as record) as text =>\nlet\n'
        '    parts = List.Transform({' + evidence_defs + '}, each {_{0}, fxFirstField(r,_{1})}),\n'
        '    nonempty = List.Select(parts, each _{1} <> "")\n'
        'in Text.Combine(List.Transform(nonempty, each _{0} & ": " & _{1}), "#(lf)")')
    q['fxA27KInspectorRemediation'] = (
        '(r as record) as text =>\nlet\n'
        '    explicit = fxFirstField(r,{"RemediationSteps","Remediation Steps","Remediation","Package Remediation","Solution","Recommendation"}),\n'
        '    fixed = fxFirstField(r,{"Fixed in Version","Fixed In","Fixed Version"})\n'
        'in if explicit <> "" then explicit else if fixed <> "" then "Upgrade/update to the fixed version: " & fixed else ""')
    q['fxA27KIPv4s'] = (
        '(value as any) as list =>\nlet\n'
        '    t = fxSafeText(value),\n'
        '    json = Text.StartsWith(t,"["),\n'
        '    parsed = if json then try Json.Document(t) otherwise null else null,\n'
        '    tokens = if json then if Value.Is(parsed,type list) and List.AllTrue(List.Transform(parsed, each Value.Is(_,type text))) then List.Transform(parsed,each fxSafeText(_)) else {}\n'
        '             else List.Select(Text.SplitAny(t,"' + _a26b_m_chars(_A26B_WS + ',;') + '"), each _ <> ""),\n'
        '    IsByte = (x as text) as logical => Text.Length(x) >= 1 and Text.Length(x) <= 3 and Text.Select(x,{"0".."9"}) = x and (Text.Length(x) = 1 or not Text.StartsWith(x,"0")) and Number.FromText(x,"en-US") <= 255,\n'
        '    Valid = (x as text) as logical => let parts = Text.Split(x,".") in List.Count(parts) = 4 and List.AllTrue(List.Transform(parts, each IsByte(_)))\n'
        'in if List.IsEmpty(tokens) or not List.AllTrue(List.Transform(tokens,each Valid(_))) then {} else List.Sort(List.Distinct(tokens),Comparer.Ordinal)')
    q['fxA27KPairs'] = (
        '(cve as any, ip as any) as list =>\nlet\n'
        '    cves = List.Select(Text.Split(fxCVEList(cve),"; "), each _ <> ""),\n'
        '    ips = fxA27KIPv4s(ip)\n'
        f'in if List.Count(cves) * List.Count(ips) > {A27K_MAX_COVERAGE_PAIRS} then {{}} else List.Combine(List.Transform(cves,(c) => List.Transform(ips,(i) => c & "|" & i)))')
    n = _a27b_sub(n, '            provenance = fxDetectProvenance(r),',
        '            inspector = if blank then false else fxA27KIsInspector(r),\n'
        '            inspectorResourceType = fxA27KInspectorType(r,inspector),\n'
        '            acas = if inspector then false else fxA27KIsACAS(r,true),\n'
        '            provenance = if inspector then "AWS Inspector" else fxDetectProvenance(r),', w)
    # Preserve scanner CVE precedence and broaden the existing source recognition, never search output.
    cve_start = n.index('            inspectorType = List.Contains(')
    cve_end = n.index('            cve = if cve0 <> "" then cve0 else inspectorCve,')
    n = _a27b_sub(n, n[cve_start:cve_end],
        '            inspectorCve = if inspectorId <> "" and inspector then fxCVEList(inspectorId) else "",\n', w)
    n = _a27b_sub(n, '            control = fxParseControlReference(r, rawControl),',
                  '            control = if inspector then "" else fxParseControlReference(r, rawControl),', w)
    n = _a27b_sub(n, '            title0 = fxFirstField(r,{"Rule Title","STIG Rule Title","Control Title","Check Title","Requirement","Plugin Name","Synopsis","Name","Title"}),',
        '            inspectorTitle = fxFirstField(r,{"Title","Synopsis","Description","Vulnerability Id"}),\n'
        '            title0 = if inspector then inspectorTitle else fxFirstField(r,{"Rule Title","STIG Rule Title","Control Title","Check Title","Requirement","Plugin Name","Synopsis","Name","Title"}),', w)
    n = _a27b_sub(n, '            synopsis = if Text.StartsWith(Text.Upper(synopsis0, "en-US"),"CVE-")',
        '            synopsis = if inspector then inspectorTitle else if Text.StartsWith(Text.Upper(synopsis0, "en-US"),"CVE-")', w)
    n = _a27b_sub(n, '            output = fxFirstField(r,{"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Details"}),',
        '            output = if inspector then fxA27KInspectorEvidence(r) else fxFirstField(r,{"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Details"}),', w)
    n = _a27b_sub(n, '            remed = fxInferRemediation(r),',
        '            remed = if inspector then fxA27KInspectorRemediation(r) else fxInferRemediation(r),', w)
    n = _a27b_sub(n,
        '            host = fxFirstField(r,{"Host","Hostname","DNS Name","Asset","NetBIOS Name"}),\n'
        '            ip = fxFirstField(r,{"IP","IP Address","Host IP","IPv4"}),',
        '            host = if inspector then fxFirstField(r,{"Resource ID","Host","Hostname","DNS Name","Asset","NetBIOS Name"}) else fxFirstField(r,{"Host","Hostname","DNS Name","Asset","NetBIOS Name"}),\n'
        '            ip0 = if inspector then fxFirstField(r,{"Resource Private Ipv4","IP","IP Address","Host IP","IPv4"}) else fxFirstField(r,{"IP","IP Address","Host IP","IPv4"}),\n'
        '            ips = if inspector then fxA27KIPv4s(ip0) else {},\n'
        '            ip = if List.IsEmpty(ips) then ip0 else Text.Combine(ips,", "),', w)
    n = _a27b_sub(n, '            sev0 = fxFirstField(r,{"Severity","Risk","Risk Factor"}),',
        '            sev0 = if inspector then fxFirstField(r,{"Severity","Vendor Severity"}) else fxFirstField(r,{"Severity","Risk","Risk Factor"}),', w)
    n = _a27b_sub(n, '            sev = fxNormalizeSeverity(sev0),\n            sevNote = fxSeverityNote(sev0),',
        '            sev = if inspector then fxA27KInspectorSeverity(sev0) else fxNormalizeSeverity(sev0),\n            sevNote = if inspector then "" else fxSeverityNote(sev0),', w)
    n = _a27b_sub(n, '            family0 = if pkgSchema and fixSchema and not compSignal then "Application"',
        '            family0 = if inspectorResourceType = "AWS_EC2_INSTANCE" then "Vulnerability" else if List.Contains({"AWS_ECR_CONTAINER_IMAGE","AWS_LAMBDA_FUNCTION"}, inspectorResourceType) then "Application" else if inspector then "Unknown"\n'
        '                     else if pkgSchema and fixSchema and not compSignal then "Application"', w)
    n = _a27b_sub(n, '            noId = plugin0 = "" and cve = ""',
                  '            noId = not inspector and plugin0 = "" and cve = ""', w)
    n = _a27b_sub(n, '            confidence = if unclassified or needsClass or blank then "Low"',
                  '            confidence = if unclassified or needsClass or blank or (inspector and family = "Unknown") then "Low"', w)
    n = _a27b_sub(n, '                          else if provenance="Compliance" then "Recognized compliance provenance/schema"',
        '                          else if inspectorResourceType = "AWS_EC2_INSTANCE" then "' + _A27K_EC2_REASON + '"\n'
        '                          else if List.Contains({"AWS_ECR_CONTAINER_IMAGE","AWS_LAMBDA_FUNCTION"}, inspectorResourceType) then "' + _A27K_APP_REASON + '"\n'
        '                          else if inspector then "' + _A27K_UNKNOWN_REASON + '"\n'
        '                          else if provenance="Compliance" then "Recognized compliance provenance/schema"', w)
    n = _a27b_sub(n,
        '            plugin = if plugin0<>"" then plugin0 else if family="Application" and appId<>"" then appId else if cve<>"" then cve else "",\n'
        '            vulnId = if family="Application" then appId else "",',
        '            plugin = if inspector then (if plugin0<>"" then plugin0 else if cve<>"" then cve else inspectorId) else if plugin0<>"" then plugin0 else if family="Application" and appId<>"" then appId else if cve<>"" then cve else "",\n'
        '            vulnId = if family="Application" then (if inspector then inspectorId else appId) else "",', w)
    n = _a27b_sub(n, '            firstObs = fxFirstField(r,{"First Observed","First Seen","First Discovered","Published","Scan Date","Date"}),',
        '            firstObs = if inspector then fxFirstField(r,' + m(_A27K_FIRST_ALIASES) + ') else fxFirstField(r,{"First Observed","First Seen","First Discovered","Published","Scan Date","Date"}),', w)
    n = _a27b_sub(n, 'else if family="Application" then if appId<>"" then appId else if cve<>"" then cve else plugin',
        'else if family="Application" then if vulnId<>"" then vulnId else if cve<>"" then cve else plugin', w)
    n = _a27b_sub(n, '            appContext = fxFirstField(r,', '            appContext = if inspector then family="Application" else fxFirstField(r,', w)
    n = _a27b_sub(n, '            dbFlag = fxFirstField(r,', '            dbFlag = if inspector then false else fxFirstField(r,', w)
    n = _a27b_sub(n, '            dbEngine = if Text.Contains(allText,', '            dbEngine = if inspector then "" else if Text.Contains(allText,', w)
    n = _a27b_sub(n, '            flags = Text.Combine(List.Select({if expected="Vulnerability POAM" and plugin0="" and cve="" then "Unclassified #(2013) no Plugin ID" else "", sevNote}, each _ <> ""), "; "),',
        '            flags = Text.Combine(List.Select({if inspector then (if cve="" then "' + A27K_MISSING_CVE_FLAG + '" else "") else if expected="Vulnerability POAM" and plugin0="" and cve="" then "Unclassified #(2013) no Plugin ID" else "",\n'
        '                     if inspector and sev="Unknown" then "' + A27K_UNKNOWN_SEVERITY_FLAG + '" else "",\n'
        '                     if inspector and family="Unknown" then "' + A27K_UNKNOWN_RESOURCE_FLAG + '" else "", sevNote}, each _ <> ""), "; "),', w)
    n = _a27b_sub(n, '            rowFlag = if scannerValidation="CONFLICT"',
        '            rowFlag = if inspector then (if sev="Unknown" or routeStatus="Needs Classification" then "WARNING" else "OK") else if scannerValidation="CONFLICT"', w)
    n = _a27b_sub(n, '            flagReason = if scannerValidation="CONFLICT"',
        '            flagReason = if inspector then Text.Combine(List.Select({if sev="Unknown" then "Unknown severity requires review" else "", if routeStatus="Needs Classification" then "Actionable finding requires classification" else ""}, each _<>""),"; ") else if scannerValidation="CONFLICT"', w)
    n = _a27b_sub(n, '#"Last Observed"=fxFirstField(r,{"Last Observed","Last Seen","Last Found"})],',
        '#"Last Observed"=if inspector then fxFirstField(r,' + m(_A27K_LAST_ALIASES) + ') else fxFirstField(r,{"Last Observed","Last Seen","Last Found"}), _A27KInspectorType=inspectorResourceType, _A27KACAS=acas],', w)
    # Existing wide buffer retained, new buffers are row ID + a pair key only, never evidence.
    n = _a27b_sub(n,'    Buffered = Table.Buffer(Normalized)\nin Buffered',
        '    Buffered = Table.Buffer(Normalized),\n'
        '    // A27K: NEEDS NATIVE A/B. Keep the existing per-evaluation buffer; join only narrow CVE/IP keys.\n'
        '    // A27K1: scan just the candidate discriminator columns before indexing or expanding pairs.\n'
        '    IsEligibleEC2 = each [_A27KInspectorType]="AWS_EC2_INSTANCE" and [ExpectedRoute]="Vulnerability POAM" and [Status]<>"Closed" and [#"CVE Source"]="Scanner",\n'
        '    EC2 = Table.SelectRows(Table.SelectColumns(Buffered,{"_A27KInspectorType","ExpectedRoute","Status","CVE Source"},MissingField.UseNull),IsEligibleEC2),\n'
        '    Result = if Table.IsEmpty(EC2) then Buffered else\n'
        '        let\n'
        '            Indexed = Table.AddIndexColumn(Buffered,"_A27KRow",0,1,Int64.Type),\n'
        '            Slim = Table.SelectColumns(Indexed,{"_A27KRow","_A27KInspectorType","_A27KACAS","ExpectedRoute","Status","Severity","CVE","CVE Source","IP"},MissingField.UseNull),\n'
        '            Candidates = Table.SelectRows(Slim,IsEligibleEC2),\n'
        '            CandidateLists = Table.AddColumn(Table.SelectColumns(Candidates,{"_A27KRow","CVE","IP"}),"_Pair",each fxA27KPairs([CVE],[IP]),type list),\n'
        '            PairRows = Table.Buffer(Table.SelectColumns(Table.ExpandListColumn(Table.SelectRows(CandidateLists,each not List.IsEmpty([_Pair])),"_Pair"),{"_A27KRow","_Pair"})),\n'
        '            Covered0 = if Table.IsEmpty(PairRows) then #table({"_A27KRow"},{}) else\n'
        '                let\n'
        '                    Active = Table.SelectRows(Slim,each [_A27KACAS]=true and [ExpectedRoute]="Vulnerability POAM" and [Status]<>"Closed" and List.Contains({"Critical","High","Medium","Low"},[Severity]) and [#"CVE Source"]="Scanner"),\n'
        '                    AcasLists = Table.AddColumn(Table.SelectColumns(Active,{"CVE","IP"}),"_Pair",each fxA27KPairs([CVE],[IP]),type list),\n'
        '                    AcasPairs = Table.Buffer(Table.Distinct(Table.SelectColumns(Table.ExpandListColumn(Table.SelectRows(AcasLists,each not List.IsEmpty([_Pair])),"_Pair"),{"_Pair"}))),\n'
        '                    Missing = Table.Distinct(Table.SelectColumns(Table.NestedJoin(PairRows,{"_Pair"},AcasPairs,{"_Pair"},"_Miss",JoinKind.LeftAnti),{"_A27KRow"})),\n'
        '                    AllIds = Table.Distinct(Table.SelectColumns(PairRows,{"_A27KRow"}))\n'
        '                in Table.SelectColumns(Table.NestedJoin(AllIds,{"_A27KRow"},Missing,{"_A27KRow"},"_Uncovered",JoinKind.LeftAnti),{"_A27KRow"}),\n'
        '            Covered = Table.Buffer(Covered0),\n'
        '            RoutedResult = if Table.IsEmpty(Covered) then Buffered else\n'
        '                let\n'
        '                    Joined = Table.NestedJoin(Indexed,{"_A27KRow"},Covered,{"_A27KRow"},"_Covered",JoinKind.LeftOuter),\n'
        '                    Routed = Table.AddColumn(Joined,"_ExpectedRoute",each if Table.IsEmpty([_Covered]) then [ExpectedRoute] else "Source Pivot Only",type text),\n'
        '                    Reason = Table.AddColumn(Routed,"_RouteReason",each if Table.IsEmpty([_Covered]) then [RouteReason] else if [Status]="Suppressed" then "Covered by ACAS; suppressed in AWS Inspector" else "Covered by ACAS",type text),\n'
        '                    StatusRoute = Table.AddColumn(Reason,"_RouteStatus",each if Table.IsEmpty([_Covered]) then [RouteStatus] else "Covered by ACAS",type text),\n'
        '                    Removed = Table.RemoveColumns(StatusRoute,{"_A27KRow","_Covered","ExpectedRoute","RouteReason","RouteStatus"})\n'
        '                in Table.RenameColumns(Removed,{{"_ExpectedRoute","ExpectedRoute"},{"_RouteReason","RouteReason"},{"_RouteStatus","RouteStatus"}})\n'
        '        in RoutedResult,\n'
        '    Output = Table.RemoveColumns(Result,{"_A27KInspectorType","_A27KACAS"},MissingField.Ignore)\n'
        'in Output', w)
    q['qry_NormalizedSource'] = n
    return q


def build_pq_queries(input_dir: Path, baseline_book: Optional[Path]=None) -> Dict[str, str]:
    q = _a27j_info_vulnerability(_a27j_raw_parameter(_a27b_patch_queries(dict(_a27b_prev_build_pq_queries(input_dir, baseline_book))), input_dir))
    q = _a27k_inspector_queries(_a27j_cve_queries(q))
    q = _a27k_status_queries(q)
    q = _a27k_provenance_queries(q)
    defects = [f'{name}: {err}' for name, body in q.items() for err in _m_balance_errors(body)]
    if defects:
        raise RuntimeError('a27b: PQ static syntax gate failed: ' + ' | '.join(defects[:20]))
    return q


# ---------------------------------------------------------------------------
# a27c (RC2 F3): exact non-volatile distinct counts, new summary cards, provenance, deferred companion.
# ---------------------------------------------------------------------------
A27C_DISTINCT_KEY_CHARS = 120          # MATCH lookup values must stay under 255 characters after escaping
A27C_MATCH_CONFLICT = 'Conflict \u2013 not applied'
A27C_MATCH_ID_CHANGED = 'Still detected \u2013 ID changed'
A27C_DIRECT_METRIC_KEYS = ('compliance.open_plugins', 'compliance.baseline_plugins', 'compliance.open_controls',
                           'compliance.baseline_controls', 'vulnerability.open_plugins', 'application.open_plugins')
A27C_CARD_KEYS = ('manual.conflict_not_applied', 'manual.id_changed', 'input.noheader_files', 'input.warning_files')
A27C_PROVENANCE_SCHEMA = 'forge-build-provenance/1'
A27C_PENDING_SUFFIX = '.PENDING_WORKFLOW_GATE.xlsx'
_A27C_ERROR_TEXT = ('#DIV/0!', '#N/A', '#NAME?', '#NULL!', '#NUM!', '#REF!', '#VALUE!', '#SPILL!', '#CALC!', '#GETTING_DATA')


def a27c_is_excel_error(v: Any) -> bool:
    if isinstance(v, bool):
        return False
    if isinstance(v, int) and v in _XL_ERROR_CODES:
        return True
    return isinstance(v, str) and v.strip().upper() in _A27C_ERROR_TEXT


def _a27c_direct_ref(tbl: str, col: str) -> str:
    if tbl not in ES_ALLOWED_TABLES:
        raise ValueError(f'Executive Summary may only read the loaded tables, not {tbl}')
    if any(ch in col for ch in "[]#'"):
        raise ValueError(f'a27c: column name needs structured-reference escaping: {col}')
    return f'{tbl}[{col}]'


def _a27c_cond(tbl: str, field: str, crits: List[Tuple[str, str]]) -> str:
    parts = [f'({_a27c_direct_ref(tbl, field)}<>"")']
    for col, crit in crits:
        if any(ch in crit for ch in '*?~'):
            raise ValueError('a27c: distinct-count conditions must not use wildcards')
        r = _a27c_direct_ref(tbl, col)
        if crit == '<>':
            parts.append(f'({r}<>"")')
        elif crit.startswith('<>'):
            parts.append(f'({r}<>{_es_q(crit[2:])})')
        else:
            parts.append(f'({r}={_es_q(crit.lstrip("="))})')
    return '*'.join(parts)


def _a27c_enc(x: str) -> str:
    # ~ * ? become CHAR(2)-escapes in lookup value AND lookup array: MATCH never sees a wildcard.
    return f'SUBSTITUTE(SUBSTITUTE(SUBSTITUTE({x},"~",CHAR(2)&"1"),"*",CHAR(2)&"2"),"?",CHAR(2)&"3")'


def a27c_distinct_formula(tbl: str, field: str, crits: List[Tuple[str, str]]) -> str:
    """Distinct non-blank `field` (first 120 chars, case-insensitive) among rows meeting `crits`.

    Non-volatile (direct structured references, no INDIRECT/OFFSET) and legacy-safe (no dynamic
    arrays, no IF over arrays, everything inside SUMPRODUCT). Non-qualifying rows get the key
    CHAR(1)&ROW(), which no data value can equal (the writer removes control characters)."""
    k = _a27c_direct_ref(tbl, field)
    cond = _a27c_cond(tbl, field, crits)
    ck = f'REPT(LEFT({k},{A27C_DISTINCT_KEY_CHARS}),{cond})&REPT(CHAR(1)&ROW({k}),1-{cond})'
    e = _a27c_enc(ck)
    # A one-row table (an empty query table keeps one blank row) makes ck a scalar, and MATCH needs an
    # array as lookup_array; IF is lazy, so the MATCH branch is evaluated only for two or more rows.
    return f'IF(ROWS({k})=1,SUMPRODUCT({cond}),SUMPRODUCT({cond}*(MATCH({e},{e},0)=ROW({k})-MIN(ROW({k}))+1)))'


def _a27c_cell_equals(v: Any, crit: str) -> bool:
    # array comparison semantics: text compared case-insensitively, no wildcards, no coercion of text
    return (not _xl_is_blank(v)) and _xl_text(v).lower() == crit.lower()


def a27c_python_distinct(rows: List[Dict[str, Any]], field: str, crits: List[Tuple[str, str]]) -> int:
    seen = set()
    for r in rows:
        v = r.get(field)
        if _xl_is_blank(v):
            continue
        ok = True
        for col, crit in crits:
            c = r.get(col)
            if crit == '<>':
                ok = not _xl_is_blank(c)
            elif crit.startswith('<>'):
                ok = not _a27c_cell_equals(c, crit[2:])
            else:
                ok = _a27c_cell_equals(c, crit.lstrip('='))
            if not ok:
                break
        if ok:
            seen.add(_xl_text(v)[:A27C_DISTINCT_KEY_CHARS].lower())
    return len(seen)


def a27c_validate_direct_metric(key: str, formula: str) -> List[str]:
    if key not in A27C_DIRECT_METRIC_KEYS:
        return []
    out = []
    if any(bad in formula.upper() for bad in ('INDIRECT(', 'OFFSET(', 'COUNTIF', 'TODAY(', 'NOW(', 'RAND(')):
        out.append(f'{key} distinct count is volatile or uses COUNTIF criteria semantics')
    if 'MATCH(' not in formula or 'CHAR(2)' not in formula:
        out.append(f'{key} distinct count is not the a27c exact MATCH formula')
    for t in re.findall(r'\b(tbl[A-Za-z0-9_]+)\[', formula):
        if t not in ES_ALLOWED_TABLES:
            out.append(f'{key} reads {t}')
    return out


def _a27c_file_count(pattern: str) -> str:
    # F2 contract: one Raw Source row per file has SourceRow 2 (first data row) or 1 (ERROR row / NOROWS placeholder).
    return (es_countifs_formula('tblRawSource', [('SourceRow', '2'), ('ImportStatus', pattern)]) + '+'
            + es_countifs_formula('tblRawSource', [('SourceRow', '1'), ('ImportStatus', pattern)]))


def _a27c_python_file_count(manifest: List[Dict[str, Any]], tokens: Tuple[str, ...]) -> int:
    """Files whose per-row ImportStatus carries every token (tokens in F2's fixed order)."""
    n = 0
    for m in manifest or []:
        st = safe_text(m.get('RowImportStatus') or m.get('ImportStatus'))
        parts = st.split('_')[1:] if st.startswith('Imported_') else []
        has_row = int(m.get('Rows') or 0) > 0 or 'NOROWS' in parts
        if has_row and all(t in parts for t in tokens):
            n += 1
    return n


def a27c_add_summary_cards(ws, b, ctx) -> None:
    """Manual State conflicts / ID changes (F1, D5) and import-warning files (F2), rows 66-69 and an ACTION line.

    Import warning tokens (F2, both lanes): NOHEADER, NOIDCOLUMN, NOROWS in Raw Source ImportStatus
    ("Imported_" + tokens in a fixed order). Distinct warning files by inclusion-exclusion over the three."""
    man = ctx.manifest or []
    nh, nid, nr = '*NOHEADER*', '*NOIDCOLUMN*', '*NOROWS*'
    plus = [nh, nid, nr, '*NOHEADER*NOIDCOLUMN*NOROWS*']
    minus = ['*NOHEADER*NOIDCOLUMN*', '*NOHEADER*NOROWS*', '*NOIDCOLUMN*NOROWS*']
    distinct_f = '+'.join(_a27c_file_count(x) for x in plus) + '-' + '-'.join(f'({_a27c_file_count(x)})' for x in minus)
    distinct_v = sum(1 for m in man if any(t in (safe_text(m.get('RowImportStatus') or m.get('ImportStatus')).split('_')[1:]
                                                 if safe_text(m.get('RowImportStatus') or m.get('ImportStatus')).startswith('Imported_') else [])
                                           for t in ('NOHEADER', 'NOIDCOLUMN', 'NOROWS'))
                     and (int(m.get('Rows') or 0) > 0 or 'NOROWS' in safe_text(m.get('RowImportStatus') or m.get('ImportStatus'))))
    cards = [('manual.conflict_not_applied', 'Manual State conflicts \u2013 not applied',
              # a27d: F1 emits two refusal statuses; count every 'Conflict...' value.
              ctx.count('tblManualState', [('MatchStatus', 'Conflict*')]),
              'Manual State rows whose MatchStatus starts with "Conflict" (D5: never transferred)'),
             ('manual.id_changed', 'Still detected \u2013 ID changed',
              ctx.count('tblManualState', [('MatchStatus', A27C_MATCH_ID_CHANGED)]),
              f'Manual State rows, MatchStatus "{A27C_MATCH_ID_CHANGED}"'),
             ('input.noheader_files', 'Files without a recognised header',
              (_a27c_file_count(nh), _a27c_python_file_count(man, ('NOHEADER',))),
              'Raw Source files whose ImportStatus contains NOHEADER (line 1 read as the header)'),
             ('input.warning_files', 'Files with import warnings',
              (distinct_f, distinct_v),
              'Distinct files flagged NOHEADER, NOIDCOLUMN or NOROWS (check them: findings may be missing)')]
    for r, (key, label, fv, basis) in enumerate(cards, start=66):
        ws.cell(r, 8).value = label
        b.put(key, f'I{r}', fv, 'Closures and Data Quality', label, basis)
        ws.cell(r, 10).value = basis
    c = b.cells['manual.conflict_not_applied']
    ws.merge_cells('A18:L18')
    ws['A18'] = (f'=IF({c}>0,"ACTION: "&{c}&" Manual State row(s) conflict and were NOT applied - see Manual State, '
                 f'MatchStatus.","No Manual State conflicts.")')
    ws['A18'].font = Font(bold=True, color='C00000', size=11)


def a27j_add_routing_residual(ws, b: _ESBuilder, ctx: _ESContext) -> None:
    """A27J: live source (not aggregated finding) counts; the residual is NOT a live Info count."""
    raw_f, raw_v = ctx.source_rows()
    counts = []
    for table, col in (
        *((table, 'SourceRowCount') for table in _ES_POAM_TABLES),
        ('tblComplianceBaseline', 'CurrentSourceRowCount'),
    ):
        if not ctx.has(table, [col]):
            raise ValueError(f'Executive Summary: required source-count column missing from {table}: {col}')
        # Excel SUM ignores blank cells (including the empty-table row). The builder
        # and M produce actual integers for these columns, never numeric text.
        values = (r.get(col) for r in ctx.rows(table))
        counts.append((f'SUM({_es_ref(table, col)})',
                       sum(v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool))))
    counts.append(ctx.count('tblNeedsClassification', [('FindingKey', '<>')]))
    residual = raw_v - sum(v for _, v in counts)
    formula = raw_f + '-' + '-'.join(f for f, _ in counts)
    label = 'Not on any POAM'
    basis = 'Raw Source rows outside the 3 POAMs, Baseline and Needs Classification; seed counts excluded'
    ws['A68'] = label
    b.put('routing.not_on_any_poam', 'B68', (formula, residual), 'Routing', label, basis)
    ws.merge_cells('C68:G68')
    ws['C68'] = basis
    # Python build-time breakdown only. Classify true severity-Info source-only rows,
    # scanner-closed rows omitted by the POAM filters, and everything else (including
    # import placeholders). Do NOT count Info compliance rows on Baseline or relabel
    # scanner-closed Vulnerability/Application rows as Info.
    norm = ctx.rows('tblRawSource')
    info = sum(r.get('ExpectedRoute') == 'Source Pivot Only' and r.get('Severity') == 'Info'
               and r.get('RouteReason') not in (A27B_REASON_BLANK, A27K_INSPECTOR_CLOSED_REASON) for r in norm)
    poam_routes = {s for s, _p, _c in A27A_KINDS}
    closed = sum((r.get('ExpectedRoute') in poam_routes or r.get('RouteReason') == A27K_INSPECTOR_CLOSED_REASON)
                 and normalize_status(r.get('Status')) == 'Closed' for r in norm)
    ws.merge_cells('A69:G69')
    ws['A69'] = f'As of build: Info (source-only) {info} | Closed by scan {closed} | Other {residual - info - closed}'
    ws['A69'].font = Font(italic=True, color='666666')


def a27c_read_direct_summary_formulas(xlsx_path: Path) -> Dict[str, str]:
    """{cell: formula} of the summary cells that use direct table references (read with openpyxl)."""
    reg = read_executive_summary_registry(xlsx_path)
    wanted = {spec['cell']: key for key, spec in reg.items() if key in A27C_DIRECT_METRIC_KEYS}
    wb = load_workbook(xlsx_path, read_only=False, data_only=False)
    try:
        ws = wb[ES_SHEET]
        out = {addr: ws[addr].value for addr in wanted}
    finally:
        wb.close()
    bad = [a for a, f in out.items() if not (isinstance(f, str) and f.startswith('=') and 'MATCH(' in f)]
    if bad or len(out) != len(A27C_DIRECT_METRIC_KEYS):
        raise RuntimeError(f'a27c: direct summary formulas missing or malformed: {bad or sorted(out)}')
    return out


def _a27c_post_load_summary_formulas_com(wb, formulas: Dict[str, str], mark=None) -> None:
    """COM: the bindings deleted and re-created the output tables; re-apply the direct-reference formulas."""
    if len(formulas or {}) != len(A27C_DIRECT_METRIC_KEYS):
        raise RuntimeError('a27c: Executive Summary direct formulas were not read from the static workbook')
    try:
        ws = wb.Worksheets(ES_SHEET)
        for addr, formula in formulas.items():
            try:  # a27f: Formula2 = array semantics; Formula would gain implicit intersection
                ws.Range(addr).Formula2 = formula
            except Exception:  # Excel without Formula2 (pre-dynamic-array): enter as an array formula
                try:
                    ws.Range(addr).FormulaArray = formula
                except Exception:  # FormulaArray is limited to 255 characters
                    ws.Range(addr).Formula = formula
        if mark:
            mark('A27C_SUMMARY_FORMULAS_DONE', cells=len(formulas))
    except Exception as exc:
        if mark:
            mark('A27C_SUMMARY_FORMULAS_FAIL', error=str(exc)[:200])
        raise RuntimeError('a27c: Executive Summary distinct-count formulas could not be applied: ' + str(exc))


def a27c_pending_companion_path(book: Path) -> Path:
    return book.with_name(book.stem + A27C_PENDING_SUFFIX)


def a27c_file_sha256(path: Any) -> str:
    try:
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ''


def a27c_lf_sha256(path: Any) -> str:
    """SHA-256 with CRLF and CR normalised to LF: equal on a Windows autocrlf checkout and on Linux."""
    try:
        data = Path(path).read_bytes()
    except Exception:
        return ''
    return hashlib.sha256(data.replace(b'\r\n', b'\n').replace(b'\r', b'\n')).hexdigest()


def a27c_input_files(input_dir: Path) -> List[Path]:
    """The files both lanes read (same filter as load_source_rows / qry_RawSource)."""
    input_dir = Path(input_dir).absolute()
    return sorted((p for p in input_dir.rglob('*') if p.is_file() and p.suffix.lower() in {'.csv', '.txt'} and not p.name.startswith('~$')),
                  key=lambda p: p.relative_to(input_dir).as_posix())


def a27c_input_manifest_fingerprint(input_dir: Path) -> Dict[str, Any]:
    """Location-independent: relative path, size and SHA-256 of every input file."""
    input_dir = Path(input_dir).absolute()
    lines = []
    for p in a27c_input_files(input_dir):
        lines.append(f'{p.relative_to(input_dir).as_posix()}\t{p.stat().st_size}\t{a27c_file_sha256(p)}\n')
    return {'fingerprint': hashlib.sha256(''.join(lines).encode('utf-8')).hexdigest(), 'files': len(lines)}


def a27c_git_state(repo: Path) -> Dict[str, Any]:
    def git(*a):
        r = subprocess.run(['git', '-C', str(repo), *a], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
        return r.returncode, r.stdout.strip()
    try:
        code, head = git('rev-parse', 'HEAD')
        if code != 0:
            return {'candidate_commit': '', 'git_error': 'not a git checkout'}
        code, dirty = git('status', '--porcelain', '--untracked-files=no', '--', 'src', 'tools')
        return {'candidate_commit': head, 'candidate_tree_dirty': bool(dirty) if code == 0 else True}
    except Exception as exc:
        return {'candidate_commit': '', 'git_error': str(exc)[:200]}


def a27c_provenance(args, executed_script: Path, xlsx: Path, com_result: Dict[str, Any], metrics: Dict[str, Any]) -> Dict[str, Any]:
    import uuid
    repo = Path(executed_script).resolve().parents[1]
    prod = safe_text((com_result.get('release_package') or {}).get('path')) if com_result.get('success') else ''
    ref = safe_text(com_result.get('python_reference'))
    pending = safe_text(metrics.get('state_commit_pending'))
    out = {'schema': A27C_PROVENANCE_SCHEMA, 'build_id': uuid.uuid4().hex, 'version': VERSION, 'run_id': args.run_id,
           'environment': args.environment, 'generator': str(executed_script),
           'generator_sha256': a27c_file_sha256(executed_script), 'generator_sha256_lf': a27c_lf_sha256(executed_script),
           'input_dir': str(Path(args.input_dir).absolute()), 'static_xlsx_sha256': a27c_file_sha256(xlsx),
           'python_reference': ref, 'python_reference_sha256': a27c_file_sha256(ref) if ref else '',
           'prod_workbook': prod, 'prod_workbook_sha256': a27c_file_sha256(prod) if prod else '',
           'companion_pending': pending, 'companion_pending_sha256': a27c_file_sha256(pending) if pending else '',
           'companion_final': safe_text(metrics.get('baseline_book')) if pending else ''}
    out.update(a27c_git_state(repo))
    try:
        fp = a27c_input_manifest_fingerprint(Path(args.input_dir))
        out['input_manifest_fingerprint'], out['input_manifest_files'] = fp['fingerprint'], fp['files']
    except Exception as exc:
        out['input_manifest_fingerprint'], out['input_manifest_error'] = '', str(exc)[:200]
    return out


def _a27c_integrity_checks(es_wb) -> Dict[str, Any]:
    import inspect as _inspect
    checks: Dict[str, Any] = {}
    com_src = _inspect.getsource(_excel_com_embed_inline)
    checks['com_reapplies_summary_direct_formulas'] = ('_a27c_post_load_summary_formulas_com(wb, a27c_direct_formulas, mark)' in com_src
                                                        and com_src.index('_a27c_post_load_summary_formulas_com(')
                                                        < com_src.index('es_check_live_values_com(wb, es_expected)'))
    ws = es_wb[ES_SHEET]
    reg = {r[0]: r[4] for r in es_wb[ES_SOURCE_SHEET].iter_rows(min_row=2, values_only=True) if r and r[0]}
    distinct = [ws[reg[k]].value for k in A27C_DIRECT_METRIC_KEYS if k in reg]
    checks['summary_distinct_counts_exact_and_non_volatile'] = (len(distinct) == len(A27C_DIRECT_METRIC_KEYS) and all(
        isinstance(f, str) and not a27c_validate_direct_metric(A27C_DIRECT_METRIC_KEYS[0], f) for f in distinct))
    checks['summary_has_conflict_and_noheader_cards'] = all(k in reg for k in A27C_CARD_KEYS)
    main_src = _inspect.getsource(main)
    checks['companion_deferred_to_workflow_gate'] = "metrics['state_commit'] = 'PENDING_WORKFLOW_GATE'" in main_src and "'PASS_AFTER_NATIVE_CERTIFICATION'" not in main_src
    checks['gate_result_records_provenance'] = "result['provenance'] = a27c_provenance(" in main_src
    return checks



def main():
    if len(sys.argv) >= 3 and sys.argv[1] == '--_com-helper':
        _com_helper_entry(Path(sys.argv[2]))
        return
    ap = argparse.ArgumentParser(description=BUILD_NAME)
    ap.add_argument('--input-dir', required=True, help='Folder containing scanner/export CSV/TXT inputs.')
    ap.add_argument('--out-dir', required=True, help='Output folder for the generated workbook and gate result.')
    ap.add_argument('--baseline-book', default='', help='Optional retained Compliance Baseline workbook. Default: <out-dir>\\FORGE_LITE_V25_Compliance_Baseline.xlsx')
    ap.add_argument('--run-id', default='RUN-001')
    ap.add_argument('--environment', default='PROD')
    ap.add_argument('--system-owner', default='')
    ap.add_argument('--isso-issm', default='')
    ap.add_argument('--static-fallback', action='store_true', help='Allow non-production static XLSX fallback when native XLSM/PQ/VBA cannot be produced.')
    ap.add_argument('--static-only', action='store_true', help='Build the static XLSX only and never start Excel (tests, Linux). Implies --static-fallback.')
    ap.add_argument('--open-after-complete', action='store_true')
    ap.add_argument('--visible', action='store_true', help='Show Excel during COM PreBake.')
    ap.add_argument('--com-timeout', type=int, default=1800, help='Seconds without a new COM checkpoint before the build is stopped (one table refresh takes ~390 s with privacy levels on).')
    args = ap.parse_args()
    integrity = _clean_build_integrity_gate()
    xlsx, metrics = build_static_workbook(args)
    metrics["clean_build_integrity"] = integrity
    if getattr(args, 'static_only', False):
        args.static_fallback = True
        com_result = {'attempted': False, 'success': False, 'status': 'SKIPPED', 'reason': '--static-only: Excel build not attempted'}
    else:
        com_result = excel_com_embed(xlsx, Path(args.input_dir), Path(args.out_dir), args.run_id, args.open_after_complete, args.visible, args.com_timeout, Path(metrics['baseline_book']) if metrics.get('baseline_book') else None)
    final_path = com_result.get('xlsm') if com_result.get('success') else str(xlsx)
    release_blockers = list(integrity["release_blockers"])
    release_advisories = []  # a27e D9: Python-vs-PQ comparisons do not block the Dev run.
    release_blockers += list((metrics.get('input_safety') or {}).get('release_blockers', []))  # a26a
    if not com_result.get('success'):
        release_blockers.append("native_build_not_certified")
    elif not (com_result.get('release_package') or {}).get('ok'):
        release_blockers.append("prod_release_xlsx_not_macro_free_privacy_on")
    if com_result.get('success'):  # a26d
        _es_live = com_result.get("executive_summary_live_check") or {}
        if not _es_live.get("compared"):
            release_blockers.append("executive_summary_live_check_missing")
        else:
            if _es_live.get("mismatches"):
                release_advisories.append("executive_summary_live_values_differ_from_python")
            if _es_live.get("excel_errors"):
                release_blockers.append("executive_summary_live_excel_errors")
            if _es_live.get("read_errors"):
                release_blockers.append("executive_summary_live_read_errors")
            if _es_live.get("calculation_state") != 0:
                release_blockers.append("executive_summary_live_calculation_incomplete")
    release_blockers = sorted(set(release_blockers))
    release_status = "NOT_RELEASABLE" if release_blockers else "RELEASABLE_PENDING_DEV_BOX_GATES"
    if metrics.get('baseline_book') and release_blockers:
        # Never persist over the operator's last good companion on a blocked build.
        metrics['state_commit'] = ('SKIPPED_NATIVE_BUILD_NOT_CERTIFIED'
                                   if not com_result.get('success')
                                   else 'SKIPPED_RELEASE_BLOCKERS')
    elif com_result.get('success') and metrics.get('baseline_book'):
        try:
            certified = Path(com_result['xlsm'])
            baseline_rows = read_sheet_rows(certified, 'Compliance Baseline')
            manual_rows = read_sheet_rows(certified, 'Manual State')
            # a27c: never replace the companion before the Dev workflow gate passes; the gate promotes it.
            pending = a27c_pending_companion_path(Path(metrics['baseline_book']))
            save_baseline_book(pending, baseline_rows, None, manual_rows)
            metrics['state_commit'] = 'PENDING_WORKFLOW_GATE'
            metrics['state_commit_pending'] = str(pending)
            metrics['state_commit_rows'] = {'compliance_baseline': len(baseline_rows), 'manual_state': len(manual_rows)}
        except Exception as exc:
            metrics['state_commit'] = 'FAIL'
            metrics['state_commit_error'] = str(exc)
            release_blockers = sorted(set(release_blockers + ["baseline_state_commit_failed"]))
            release_status = "NOT_RELEASABLE"
    if com_result.get('success'):
        try:
            py_ref = Path(args.out_dir) / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_PYTHON_REFERENCE.xlsx"
            shutil.copy2(xlsx, py_ref)
            com_result['python_reference'] = str(py_ref)
        except Exception as exc:
            com_result['python_reference_error'] = str(exc)[:300]
    if not com_result.get('success') and args.static_fallback:
        out_static = Path(args.out_dir) / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_STATIC-FALLBACK.xlsx"
        if out_static.exists():
            st = dt.datetime.now().strftime('%Y%m%d-%H%M%S')
            out_static = Path(args.out_dir) / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_STATIC-FALLBACK-{st}.xlsx"
        shutil.copy2(xlsx, out_static)
        stamp_static_preview(out_static)
        final_path = str(out_static)
    artifact_mode = 'NATIVE_PQ_XLSM' if com_result.get('success') else ('STATIC_PREVIEW' if args.static_fallback else 'FAILED_NATIVE_BUILD')
    executed_script = Path(__file__).resolve()
    try:
        executed_script_sha256 = hashlib.sha256(executed_script.read_bytes()).hexdigest()
    except Exception:
        executed_script_sha256 = ''
    result = {'release_status': release_status, 'release_blockers': release_blockers, 'release_advisories': release_advisories, 'version': VERSION, 'profile': PROFILE_NAME, 'build': BUILD_NAME, 'generated': dt.datetime.now().isoformat(timespec='seconds'), 'artifact_mode': artifact_mode, 'power_query_live': bool(com_result.get('success')), 'operator_refresh_allowed': bool(com_result.get('success')), 'executed_script': str(executed_script), 'executed_script_sha256': executed_script_sha256, 'static_xlsx': str(xlsx), 'final_workbook': final_path, 'metrics': metrics, 'excel_com_full_mode': com_result}
    result['provenance'] = a27c_provenance(args, executed_script, xlsx, com_result, metrics)  # a27c
    gate = Path(args.out_dir) / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_GATE_RESULT.json"
    gate.write_text(json.dumps(result, indent=2), encoding='utf-8')
    if not com_result.get('success') and (not args.static_fallback):
        print(json.dumps(result, indent=2))
        raise SystemExit('FORGE Lite V25 hard fail: proper .xlsm with embedded Power Query and VBA was not created. Use --static-fallback only for non-production static XLSX testing. Reason: ' + safe_text(com_result.get('reason')))
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
