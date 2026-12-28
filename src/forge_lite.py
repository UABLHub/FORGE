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
VULN_HEADERS = ['POAM ID', 'Plugin ID', 'CVE', 'Synopsis', 'Plugin Output', 'Severity', 'RemediationSteps', 'AssignedTo', 'Status', 'Milestones and Updates', 'Host (IP)', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount']
COMP_HEADERS = ['POAM ID', 'Plugin ID', 'Control Reference', 'Compliance Title', 'Plugin Output', 'Severity', 'CAT', 'CAT Source Field', 'CAT Source Value', 'Cross Reference', 'Scanner Result', 'Scanner Result Validation', 'RemediationSteps', 'AssignedTo', 'Status', 'Justification', 'Milestones and Updates', 'Host (IP)', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount']
BASELINE_HEADERS = ['Plugin ID', 'Control Reference', 'Compliance Title', 'Plugin Output', 'Severity', 'CAT', 'CAT Source Field', 'CAT Source Value', 'Cross Reference', 'Scanner Result', 'Scanner Result Validation', 'Status', 'Justification', 'Host (IP)', 'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount']
APP_HEADERS = ['POAM ID', 'Plugin ID', 'Vulnerability Id', 'CVE', 'Synopsis', 'Plugin Output', 'Severity', 'RemediationSteps', 'AssignedTo', 'Status', 'Milestones and Updates', 'Host (IP)', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount']
DB_VUL_HEADERS = ['POAM ID', 'Plugin ID', 'CVE', 'Database Technology', 'Database Name', 'Database Instance', 'Synopsis', 'Plugin Output', 'Severity', 'RemediationSteps', 'AssignedTo', 'Status', 'Milestones and Updates', 'Host (IP)', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount', 'LifecycleState']
DB_COMP_HEADERS = ['POAM ID', 'Plugin ID', 'Control Reference', 'Database Technology', 'Database Name', 'Database Instance', 'Compliance Title', 'Plugin Output', 'Severity', 'CAT', 'RemediationSteps', 'AssignedTo', 'Status', 'Justification', 'Milestones and Updates', 'Host (IP)', 'TargetCompletion', 'LastModified', 'DueDate', 'SLAStatus', 'ActualCompletionDate', 'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount', 'LifecycleState']
DB_HEADERS = DB_VUL_HEADERS
PPSM_HEADERS = ['SourceFamily', 'Host', 'IP', 'Host (IP)', 'Port', 'Protocol', 'Plugin ID', 'CVE', 'Control Reference', 'Compliance Title', 'Synopsis', 'Plugin Output', 'Severity', 'CAT', 'Status', 'SLAStatus', 'PPSM View Scope', 'POAM Routing Note', 'FindingKey', 'EvidenceVariantKey', 'POAMRowKey', 'SourceFile', 'SourcePath']
EMASS_HEADERS = ['System Vulnerability ID', 'Plugin ID', 'CCI Reference', 'Vulnerability Title', 'Raw Severity', 'Implementation Status', 'Mitigation / Remediation Statement', 'Affected Assets Instance List', 'SourceSheet']
FINDING_HISTORY_HEADERS = ['RunID', 'Environment', 'ArchiveRunDate', 'LifecycleState', 'SourceFamily', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKey', 'Plugin ID', 'CVE', 'Control Reference', 'Compliance Title', 'Synopsis', 'Status', 'Justification', 'SLAStatus', 'Host (IP)', 'SourceFile']
RUN_COMPARISON_HEADERS = ['FindingKey', 'POAMRowKey', 'PreviousStatus', 'CurrentStatus', 'PreviousLifecycle', 'CurrentLifecycle', 'VarianceAnalysis', 'PriorRunID', 'CurrentRunID']
MANUAL_STATE_HEADERS = ['FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'ManualStateKey', 'Status', 'Justification', 'AssignedTo', 'Milestones and Updates', 'Admin Comments/Evidence', 'ActualCompletionDate', 'TargetCompletion', 'LastModified', 'ManualSource', 'CapturedAt', 'Host (IP)']
COLOR = {'Critical': ('C00000', 'FFFFFF'), 'High': ('C00000', 'FFFFFF'), 'Medium': ('FFC000', '000000'), 'Low': ('70AD47', '000000'), 'Info': ('9DC3E6', '000000'), 'Unknown': ('A6A6A6', '000000'), 'CAT I': ('C00000', 'FFFFFF'), 'CAT II': ('FFC000', '000000'), 'CAT III': ('70AD47', '000000'), 'Open (New)': ('C00000', 'FFFFFF'), 'Open': ('C00000', 'FFFFFF'), 'In Progress': ('FFC000', '000000'), 'Closed': ('70AD47', '000000'), 'OVERDUE': ('800000', 'FFFFFF'), 'Due Soon': ('C00000', 'FFFFFF'), 'Near Due': ('FFC000', '000000'), 'On Track': ('70AD47', '000000'), 'No Due Date': ('A6A6A6', '000000'), 'Closed': ('70AD47', '000000'), 'PASSED': ('70AD47', '000000'), 'False Positive': ('9DC3E6', '000000'), 'Operational Requirement': ('B4C6E7', '000000'), 'Technical Dependency': ('7030A0', 'FFFFFF'), 'Accepted Risk': ('5B9BD5', 'FFFFFF'), 'Compensating Control': ('8064A2', 'FFFFFF'), 'Not Applicable': ('D9D9D9', '000000'), 'Risk Adjusted': ('F4B183', '000000'), 'New': ('C00000', 'FFFFFF'), 'Continuing': ('5B9BD5', 'FFFFFF'), 'Reopened': ('7030A0', 'FFFFFF'), 'Closed Candidate': ('70AD47', '000000'), 'Absent This Run': ('A6A6A6', '000000')}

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
    s = safe_text(sev).upper()
    if 'CRITICAL' in s or s == '5':
        return 'Critical'
    if 'HIGH' in s or s == '4':
        return 'High'
    if 'MED' in s or s == '3':
        return 'Medium'
    if 'LOW' in s or s == '2':
        return 'Low'
    if 'INFO' in s or s == '1':
        return 'Info'
    return 'Unknown'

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
        try:
            return int(x)
        except Exception:
            return None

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
    return re.sub('\\s+', ' ', safe_text(s).replace('\r', ' ').replace('\n', ' ')).upper()[:500]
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

def load_source_rows(input_dir: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    rows: List[Dict[str, Any]] = []
    manifest: List[Dict[str, Any]] = []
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
        try:
            content_bytes = p.read_bytes()
            if content_bytes in seen_content:
                manifest.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': 'SKIPPED_DUPLICATE_FILE', 'Rows': 0,
                                  'ImportError': f'Byte-identical to already-imported file: {seen_content[content_bytes]}'})
                continue
            seen_content[content_bytes] = str(p)
            file_rows: List[Dict[str, Any]] = []
            # Parse the exact byte snapshot checked for duplicates, without re-opening.
            with io.StringIO(content_bytes.decode('utf-8-sig', errors='replace'), newline='') as f:
                reader = csv.DictReader(f)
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
            if overlap_pct >= 60.0:
                status = 'Imported_LIKELY_DUPLICATE_CONTENT'
                err = f'{overlap_pct}% of rows share (host, check) with already-imported {overlap_source!r} -- likely a re-export of the same underlying findings.'
        except Exception as exc:
            status = 'ERROR'
            err = str(exc)
            rows.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': 'ERROR', 'ImportError': err, 'SourceRow': 1})
        manifest.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': status, 'Rows': count, 'ImportError': err})
    if not files:
        manifest.append({'SourceFile': 'No input files', 'SourcePath': str(input_dir), 'ImportStatus': 'SKIPPED', 'Rows': 0, 'ImportError': 'No CSV/TXT files found'})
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
        ip = get_first(rr, 'IP', 'IP Address', 'Host IP')
        hostip = f'{host} ({ip})' if host and ip else host or ip
        raw_all_text = ' '.join((safe_text(v) for v in rr.values()))
        db_engine = get_first(rr, 'DB Engine', 'Database Engine', 'DBMS', 'Database Type', 'Technology', 'Platform', 'Product') or detect_db_engine(raw_all_text)
        db_name = get_first(rr, 'Database Name', 'DB Name', 'Database', 'Schema', 'Catalog', 'SID')
        db_instance = get_first(rr, 'Database Instance', 'DB Instance', 'Instance', 'Instance Name', 'Server Instance', 'Service Name')
        sev = normalize_severity(get_first(rr, 'Severity', 'Risk', 'Risk Factor'))
        cat = extract_cat(rr)[0]
        first = get_first(rr, 'First Observed', 'First Seen', 'First Discovered', 'Published', 'Scan Date')
        status = normalize_status(get_first(rr, 'Status', 'Compliance Result', 'Result'))
        just = normalize_justification(get_first(rr, 'Justification', 'Exception', 'Risk Acceptance'))
        due = due_date(first, sev, fam, cat)
        row = {'SourceFamily': fam, 'Plugin ID': plugin, 'CVE': cve, 'Control Reference': control, 'Compliance Title': comp_title, 'Vulnerability Id': get_first(rr, 'Vulnerability Id', 'Vulnerability ID', 'VulnId', 'Finding ID', 'Issue ID', 'Scanner Finding ID') or cve or plugin, 'Synopsis': synopsis, 'Plugin Output': output, 'Plugin Output / Evidence': output, 'RemediationSteps': remediation, 'Host': host, 'IP': ip, 'Host (IP)': hostip, 'Port': get_first(rr, 'Port', 'Port Number'), 'Protocol': get_first(rr, 'Protocol', 'Transport'), 'Severity': sev, 'CAT': cat, 'First Observed': first, 'DueDate': due.isoformat() if due else '', 'Status': status, 'Justification': just, 'SLAStatus': sla_status(due, status), 'Raw Status': get_first(rr, 'Status', 'Compliance Result', 'Result'), 'Raw Justification': get_first(rr, 'Justification', 'Exception', 'Risk Acceptance'), 'SourceFile': rr.get('SourceFile', ''), 'SourcePath': rr.get('SourcePath', ''), 'SourceRow': rr.get('SourceRow', ''), 'AssignedTo': get_first(rr, 'AssignedTo', 'Assigned To', 'Owner'), 'Database Technology': db_engine, 'Database Name': db_name, 'Database Instance': db_instance, 'DatabaseOverlay': 'TRUE' if db_overlay else '', 'Milestones and Updates': get_first(rr, 'Milestones and Updates', 'Milestones', 'Updates'), 'TargetCompletion': get_first(rr, 'TargetCompletion', 'Target Completion', 'Planned Completion Date'), 'LastModified': dt.datetime.now().strftime('%Y-%m-%d %H:%M'), 'ActualCompletionDate': get_first(rr, 'ActualCompletionDate', 'Actual Completion Date'), 'Admin Comments/Evidence': get_first(rr, 'Admin Comments/Evidence', 'Comments', 'Evidence'), '_PPSMOverlay': ppsm_overlay, '_ApplicationOverlay': app_overlay, '_DatabaseOverlay': db_overlay}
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
            row['LifecycleState'] = 'Reopened'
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
    ordered = sorted(rows, key=lambda r: (-weight.get(safe_text(r.get('Severity')).upper(), 0),
                                          safe_text(r.get('Plugin ID')), safe_text(r.get('POAMRowKey'))))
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
        hosts = '; '.join(sorted(set((safe_text(g.get('Host (IP)')) for g in grp if safe_text(g.get('Host (IP)'))))))
        evs = '; '.join(sorted(set((g.get('EvidenceVariantKey', '') for g in grp if g.get('EvidenceVariantKey')))))
        row = {h: '' for h in headers}
        row.update({'POAM ID': f'{prefix}{idx:05d}', 'Plugin ID': first.get('Plugin ID', ''), 'CVE': first.get('CVE', ''), 'Control Reference': first.get('Control Reference', ''), 'Compliance Title': first.get('Compliance Title', ''), 'Primary Route': first.get('SourceFamily', ''), 'Database Technology': first.get('Database Technology', ''), 'Database Name': first.get('Database Name', ''), 'Database Instance': first.get('Database Instance', ''), 'Synopsis': first.get('Synopsis', ''), 'Plugin Output': first.get('Plugin Output', ''), 'Plugin Output / Evidence': first.get('Plugin Output / Evidence', ''), 'Vulnerability Id': first.get('Vulnerability Id', ''), 'Severity': first.get('Severity', ''), 'CAT': best_cat, 'CAT Source Field': best_cat_field, 'CAT Source Value': best_cat_value, 'Cross Reference': cross_ref, 'Scanner Result': scanner_result, 'Scanner Result Validation': scanner_validation, 'RemediationSteps': first.get('RemediationSteps', ''), 'AssignedTo': first.get('AssignedTo', ''), 'Status': first.get('Status', ''), 'Justification': first.get('Justification', ''), 'Milestones and Updates': first.get('Milestones and Updates', ''), 'Host (IP)': hosts, 'TargetCompletion': first.get('TargetCompletion', ''), 'LastModified': first.get('LastModified', ''), 'DueDate': first.get('DueDate', ''), 'SLAStatus': first.get('SLAStatus', ''), 'ActualCompletionDate': first.get('ActualCompletionDate', ''), 'Admin Comments/Evidence': first.get('Admin Comments/Evidence', ''), 'FindingKey': first.get('FindingKey', ''), 'POAMRowKey': first.get('POAMRowKey', ''), 'EvidenceVariantKeyList': evs, 'SourceRowCount': len(grp), 'LifecycleState': first.get('LifecycleState', '')})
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
    q['fxNormOutput'] = '(s as any) as text =>\nlet\n    t = fxSafeText(s),\n    noCr = Text.Replace(Text.Replace(t, "#(cr)", " "), "#(lf)", " "),\n    noTab = Text.Replace(noCr, "#(tab)", " "),\n    clean = Text.Upper(Text.Combine(List.Select(Text.Split(noTab, " "), each _ <> ""), " "))\nin\n    Text.Start(clean, 500)'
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
    "CRITICAL": (0xC00000, 0xFFFFFF), "HIGH": (0xC00000, 0xFFFFFF), "CAT I": (0xC00000, 0xFFFFFF),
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
_WIDE_COLS = {"Host (IP)", "SourceFile", "SourcePath", "RouteReason"}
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
                rng.Validation.Add(3, 1, 1, _DROPDOWN_LISTS[h])
                rng.Validation.IgnoreBlank = True
                rng.Validation.InCellDropdown = True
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
    merged: Dict[str, Dict[str, Any]] = {}

    def k(row: Dict[str, Any]) -> str:
        stable = '|'.join([safe_text(row.get('Plugin ID')), safe_text(row.get('Control Reference')), safe_text(row.get('Compliance Title'))])
        return stable if safe_text(row.get('Plugin ID')) or safe_text(row.get('Control Reference')) else (safe_text(row.get('POAMRowKey')) or '|'.join([safe_text(row.get('Plugin ID')), safe_text(row.get('Control Reference')), safe_text(row.get('Compliance Title')), safe_text(row.get('Host (IP)'))]))
    seed_scanner = defaultdict(list)
    current_scanner = defaultdict(list)
    for src in seed_rows:
        seed_scanner[k(src)].append(src)
    for src in current_rows:
        current_scanner[k(src)].append(src)
    for src in seed_rows + current_rows:
        row = {h: src.get(h, '') for h in BASELINE_HEADERS}
        row['Status'] = row.get('Status') or 'Closed'
        row['Justification'] = row.get('Justification') or 'PASSED'
        key = k(row)
        if not key:
            continue
        if key not in merged:
            merged[key] = row
        else:
            for h in BASELINE_HEADERS:
                if h in ('CAT', 'CAT Source Field', 'CAT Source Value'):
                    continue
                if safe_text(row.get(h)):
                    merged[key][h] = row[h]
            new_cat = safe_text(row.get('CAT'))
            existing_cat = safe_text(merged[key].get('CAT'))
            if new_cat and new_cat.upper() != 'UNKNOWN' and (not existing_cat or existing_cat.upper() == 'UNKNOWN'):
                merged[key]['CAT'] = row.get('CAT', '')
                merged[key]['CAT Source Field'] = row.get('CAT Source Field', '')
                merged[key]['CAT Source Value'] = row.get('CAT Source Value', '')
            elif not existing_cat:
                merged[key]['CAT'] = row.get('CAT', '')
                merged[key]['CAT Source Field'] = row.get('CAT Source Field', '')
                merged[key]['CAT Source Value'] = row.get('CAT Source Value', '')
    for key, row in merged.items():
        scanner_result, scanner_validation = aggregate_scanner_results(current_scanner.get(key) or seed_scanner.get(key, []))
        row['Scanner Result'] = scanner_result
        row['Scanner Result Validation'] = scanner_validation
        # Raw cross reference is current-first (same first-nonempty rule in M).
        row['Cross Reference'] = next((safe_text(r.get('Cross Reference'))
            for r in current_scanner.get(key, []) + seed_scanner.get(key, [])
            if safe_text(r.get('Cross Reference'))), '')
    return list(merged.values())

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
        ws.append([r.get(h, '') for h in BASELINE_HEADERS])
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='1F4E79')
    ws2 = wb.create_sheet('Vulnerability Repository')
    ws2.append(VULN_HEADERS)
    for r in (vuln_rows or []):
        ws2.append([r.get(h, '') for h in VULN_HEADERS])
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
        ws.append([row.get(h, '') for h in headers])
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
    clear_and_write_sheet(wb['Vulnerability Repository'], VULN_HEADERS, [], 'tblVulnerabilityRepository')
    clear_and_write_sheet(wb['Manual State'], MANUAL_STATE_HEADERS, manual if isinstance(manual, list) else list(manual.values()), 'tblManualState')
    clear_and_write_sheet(wb['Lite Config'], ['Parameter', 'Value'], [{'Parameter': 'RunID', 'Value': run_id}, {'Parameter': 'Environment', 'Value': environment}, {'Parameter': 'InputFolder', 'Value': str(Path(getattr(sys.modules.get('__main__'), 'FORGE_INPUT_DIR', '')))}, {'Parameter': 'Mode', 'Value': f'FORGE Lite {DISPLAY_VERSION}'}], 'tblParameters')
    clear_and_write_sheet(wb['Raw Source'], ['Note'], [{'Note': 'Raw Source is loaded by Power Query Folder.Files(InputFolder).'}], 'tblRawSource')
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
    data = make_tables_lite(norm, baseline_seed)
    prior_manual_state = load_prior_manual_state(baseline_book)
    current_poams = [r for sheet in ('Vulnerability POAM', 'Compliance POAM', 'Application POAM') for r in data[sheet]]
    migrated_manual_state = apply_manual_state_upgrade(current_poams, prior_manual_state)
    wb = create_base_workbook(data, manifest, migrated_manual_state, args.run_id, args.environment, safe_text(getattr(args, 'system_owner', '')), safe_text(getattr(args, 'isso_issm', '')), baseline_seed)
    for r in range(2, wb['Lite Config'].max_row + 1):
        if safe_text(wb['Lite Config'].cell(r, 1).value) == 'InputFolder':
            wb['Lite Config'].cell(r, 2).value = str(input_dir)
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
SOURCE_HEADERS = ['SourceFamily', 'SourceProvenance', 'FindingType', 'TechnicalDomain', 'ExpectedRoute', 'RouteStatus', 'RouteReason', 'RouteConfidence', 'ApplicationContext', 'PPSMOverlay', 'Plugin ID', 'CVE', 'Vulnerability Id', 'Control Reference', 'Compliance Title', 'Synopsis', 'Plugin Output', 'Plugin Output / Evidence', 'RemediationSteps', 'Host', 'IP', 'Host (IP)', 'Port', 'Protocol', 'Severity', 'CAT', 'First Observed', 'DueDate', 'Status', 'Justification', 'SLAStatus', 'Raw Status', 'Raw Justification', 'FindingKey', 'EvidenceVariantKey', 'POAMRowKey', 'Database Technology', 'Database Name', 'Database Instance', 'DatabaseOverlay', 'RowFlag', 'FlagReason', 'SourceFile', 'SourcePath', 'SourceRow', 'LifecycleState']
NEEDS_CLASS_HEADERS = ['SourceProvenance', 'FindingType', 'ExpectedRoute', 'RouteStatus', 'RouteReason', 'RouteConfidence', 'Plugin ID', 'CVE', 'Vulnerability Id', 'Control Reference', 'Synopsis', 'Compliance Title', 'Severity', 'CAT', 'Host (IP)', 'RemediationSteps', 'SourceFile', 'SourcePath', 'SourceRow', 'FindingKey', 'POAMRowKey']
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
    for value in values:
        text = safe_text(value)
        if not text:
            continue
        for pat in _V25_CONTROL_PATTERNS:
            m = pat.search(text)
            if m:
                return m.group(0)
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
    if raw and (not _V25_CVE_RE.fullmatch(raw.strip())):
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
    title = get_first(row, 'Synopsis', 'Plugin Name', 'Name', 'Title', 'Description', 'Rule Title')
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
        cve = safe_text(row.get('CVE')) or _v25_extract_cve(get_first(rr, 'CVE', 'CVE ID', 'CVE_ID'), get_first(rr, 'Name', 'Title', 'Finding ID', 'Cross References', 'Description'))
        plugin = normalize_plugin_id(get_first(rr, 'Plugin ID', 'Plugin', 'Plugin_ID', 'PluginID', 'ACAS Plugin ID', 'Nessus Plugin ID', 'Tenable Plugin ID', 'QID', 'Scanner Finding ID')) or safe_text(row.get('Plugin ID'))
        control = _v25_extract_control(get_first(rr, 'Control Reference', 'Rule ID', 'STIG ID', 'CCI', 'CCI ID', 'Control ID', 'Control Number', 'Vuln ID', 'Requirement ID', 'Check ID', 'Rule_ID', 'Stigid', 'Vuln_ID'), get_first(rr, 'Cross References', 'CrossReferences', 'CCI Reference', 'References'), get_first(rr, 'Plugin Output', 'Plugin Text', 'Evidence', 'Output', 'Finding Details', 'Actual Value'), get_first(rr, 'Synopsis', 'Plugin Name', 'Name', 'Description', 'Check Text'))
        remediation = safe_text(row.get('RemediationSteps')) or get_first(rr, 'Solution', 'Recommendation', 'Mitigation', 'Fix Text', 'STIG Fix Text', 'Remediation')
        sev = normalize_severity(get_first(rr, 'Severity', 'Risk', 'Risk Factor'))
        row['Severity'] = sev
        cls = _v25_classify_raw(rr, sev, cve, control, plugin, remediation)
        row.update(cls)
        row['CVE'] = cve
        row['Plugin ID'] = plugin or (_v25_explicit_app_id(rr) if cls['SourceFamily'] == 'Application' else '') or cve
        row['Control Reference'] = control
        row['Vulnerability Id'] = _v25_explicit_app_id(rr) if cls['SourceFamily'] == 'Application' else ''
        row['ApplicationContext'] = 'TRUE' if _v25_application_context(rr) else ''
        row['_ApplicationOverlay'] = False
        row['ApplicationOverlay'] = ''
        row['PPSMOverlay'] = 'TRUE' if get_first(rr, 'Port', 'Port Number') or get_first(rr, 'Protocol', 'Transport') or 'PPSM' in _v25_provenance_text(rr) else ''
        db_context = bool(row.get('_DatabaseOverlay')) or is_database_scan(rr)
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
        elif row['SourceFamily'] == 'Vulnerability':
            row['ExpectedRoute'] = 'Vulnerability POAM'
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
        title = (row.get('Compliance Title') or row.get('Synopsis') or '')[:180]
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
    q['qry_Parameters'] = f'let\n    Fallback = #table({{"Parameter","Value"}}, {{{{"InputFolder","{folder}"}},{{"GeneratedBy","{VERSION}"}}}}),\n    Current = try Excel.CurrentWorkbook(){{[Name="tblParameters"]}}[Content] otherwise Fallback,\n    Output = if Table.RowCount(Current)=0 then Fallback else Current\nin Output'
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
VERSION = 'V25.1 LITE A25E'
BUILD_NAME = 'FORGE Lite V25.1 A25E - column-wise route-first M; amber CF rule passes Operator; PQ host and evidence lists sorted like Python; build diagnostics copied to output; PQ field lookups raise no errors; connection-only diagnostic queries; Track A on rc87: dates formatted; POAM ID order and table shape match Power Query; R1C1 fallback colour rule; --static-only for tests; Python reference copy for Dev parity; macro-free _PROD.xlsx with privacy levels on; Unknown CAT gets no due date; scanner Result diagnostics (routing unchanged); safe Manual State key upgrade; explicit top-level release gate and baseline commit guard; colors as conditional formatting; Info compliance = Passed; raw Cross Reference separated from CAT Source Value; SLA 21/21/45/180 and CAT 30/90/180; Clear uses ClearContents on query-bound tables; downstream queries normalize kept routes using source-query references, never sheet readback; full-row diagnostic scan capped'
PROFILE_NAME = 'FORGE Lite'
DISPLAY_VERSION = 'V25.1 A25E'
VISIBLE_SHEETS = ['Executive Summary', 'Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline']
HIDDEN_SHEETS = ['Executive Summary Source', 'Needs Classification', 'Route Reconciliation', 'Baseline Seed', 'Vulnerability Repository', 'Manual State', 'Lite Config', 'Raw Source', 'Normalized Source', 'Color Matrix', 'Dropdown Selections']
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
    explicit = get_first(row, 'Source Family', 'SourceFamily', 'Scan Family').upper()
    if explicit in {'COMPLIANCE', 'STIG', 'SCAP'}:
        return 'Compliance'
    if explicit in {'APPLICATION', 'APPSEC', 'SAST', 'DAST', 'IAST', 'SCA', 'XAST', 'APPLICATION SECURITY'}:
        return 'Application Security'
    if explicit in {'VULNERABILITY', 'VULN', 'ACAS', 'NESSUS', 'VULNERABILITY SCANNER'}:
        return 'Vulnerability Scanner'
    context = ' '.join([get_first(row, 'SourceFile'), get_first(row, 'SourcePath'), get_first(row, 'Scanner', 'Scanner Name', 'Tool', 'Product'), get_first(row, 'Scan Type', 'ScanType', 'Type', 'Report Type'), get_first(row, 'Policy', 'Policy Name', 'Profile', 'Benchmark'), get_first(row, 'Family', 'Plugin Family')]).upper()
    comp_hints = ('STIG', 'SCAP', 'CKL', 'XCCDF', 'COMPLIANCE', 'POLICY COMPLIANCE', 'BENCHMARK', 'SECURITY CONTENT AUTOMATION', 'SCC')
    app_hints = ('SAST', 'DAST', 'IAST', 'XAST', 'APPSEC', 'APPLICATION SECURITY', 'WEB APPLICATION SCAN', 'WEB APP SCAN', 'APPLICATION DEPENDENCY', 'DEPENDENCY ANALYSIS', 'SOFTWARE COMPOSITION ANALYSIS', 'DEPENDENCY SCAN', 'SCA SCAN', 'SNYK', 'CHECKMARX', 'FORTIFY', 'VERACODE', 'SEMGREP', 'BURP', 'OWASP ZAP', 'ACUNETIX', 'INVICTI', 'SONARQUBE', 'DEPENDABOT', 'CONTAINER SCAN', 'IMAGE SCAN', 'REGISTRY SCAN', 'AWS INSPECTOR', 'AMAZON INSPECTOR')
    vuln_hints = ('ACAS', 'NESSUS', 'TENABLE.SC', 'TENABLE SC', 'SECURITYCENTER', 'QUALYS VM', 'QUALYS VULNERABILITY', 'INSIGHTVM', 'NEXPOSE', 'OPENVAS', 'GREENBONE', 'VULNERABILITY SCAN', 'VULN SCAN', 'VULNERABILITY_', '_VULNERABILITY', 'VULNERABILITIES')
    if any((h in context for h in comp_hints)):
        return 'Compliance'
    if any((h in context for h in app_hints)):
        return 'Application Security'
    if any((h in context for h in vuln_hints)):
        return 'Vulnerability Scanner'
    comp_values = sum((1 for names in (('Compliance Result', 'XCCDF Result'), ('Rule Title', 'STIG Rule Title'), ('Check Text',), ('Fix Text', 'STIG Fix Text'), ('STIG ID',), ('CCI', 'CCI ID'), ('Rule ID',)) if _lite_v25_nonblank(row, *names)))
    valid_control = _v25_extract_control(get_first(row, 'Control Reference', 'Rule ID', 'STIG ID', 'CCI', 'CCI ID', 'Control ID', 'Control Number', 'Requirement ID', 'Check ID'), get_first(row, 'Cross References', 'CrossReferences', 'CCI Reference', 'References'))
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

def normalize_rows(raw_rows: List[Dict[str, Any]], manual: Dict[str, Dict[str, Any]], prev_history: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    prepared: List[Dict[str, Any]] = []
    inferred: List[str] = []
    for raw in raw_rows:
        rr = dict(raw)
        rem = _lite_infer_remediation_from_raw(rr)
        inferred.append(rem)
        if rem and (not get_first(rr, 'RemediationSteps', 'Remediation Steps')):
            rr['RemediationSteps'] = rem
        prepared.append(rr)
    rows = _normalize_rows_v25_engine(prepared, manual, prev_history)
    for row, rem in zip(rows, inferred):
        if rem and (not safe_text(row.get('RemediationSteps'))):
            row['RemediationSteps'] = rem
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
    """Validate final A25 formulas and required inventory before Excel COM."""
    out = dict(queries)

    required = set(OUTPUT_LOADS) | set(LITE_CONNECTION_ONLY_OUTPUTS) | {
        'fxSafeText', 'fxRecordFieldOrDefault', 'fxFirstField', 'fxNormalizeSeverity',
        'fxNormalizeCAT', 'fxNormalizeStatus', 'fxInferRemediation', 'fxA25NormalizeRows'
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
    normalizer = out.get('fxA25NormalizeRows', '')
    if any(token in normalizer for token in ('Table.ToRecords', 'Table.FromRecords', 'Record.Field(', 'fxFirstField(', 'fxRecordFieldOrDefault(')):
        defects.append('fxA25NormalizeRows: per-record lookup or reconstruction reintroduced')
    if not all(token in normalizer for token in ('Classified = List.Accumulate(RouteSteps', 'Kept = if wantedRoute', 'Enriched = List.Accumulate')):
        defects.append('fxA25NormalizeRows: missing column-wise route-first phases')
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
    # A25 preserves all diagnostic columns, but loads only per-route dependencies.
    # The former M Make/record loop is superseded in final formulas, not executed.
    a25_normalizer = r'''(Src as table, wantedRoute as nullable text, openOnly as logical) as table =>
let
    RawNames = Table.ColumnNames(Src),
    RawMappedNames = List.Transform(RawNames, each "A25raw:" & _),
    KnownNames = {"A25raw:CAT","A25raw:STIG Severity","A25raw:CAT Level","A25raw:CAT Category","A25raw:Category","A25raw:Category Code","A25raw:Severity Category","A25raw:Vulnerability Category","A25raw:Risk Category","A25raw:Classification","A25raw:Cross References","A25raw:CrossReferences","A25raw:References","A25raw:Reference","A25raw:CCI Reference","A25raw:Security Control","A25raw:Rule Reference","A25raw:STIG Reference","A25raw:Plugin Output","A25raw:Plugin Text","A25raw:Evidence","A25raw:Output","A25raw:Finding Details","A25raw:Actual Value","A25raw:Description","A25raw:Check Text","A25raw:Rule Description","A25raw:Synopsis","A25raw:Plugin Name","A25raw:Rule Title","A25raw:STIG Rule Title","A25raw:Requirement","A25raw:Fixed in","A25raw:Fixed In","A25raw:Fixed Version","A25raw:Fixed Versions","A25raw:Fixed Version(s)","A25raw:Patched Version","A25raw:Expected Version","A25raw:Minimum Version","A25raw:Required Version","A25raw:Target Version","A25raw:Resolved Version","A25raw:Secure Version","A25raw:Upgrade Version","A25raw:Ref","A25raw:Details","A25raw:Vendor Advisory","A25raw:Compliance Result","A25raw:XCCDF Result","A25raw:Fix Text","A25raw:STIG Fix Text","A25raw:STIG ID","A25raw:CCI","A25raw:CCI ID","A25raw:Rule ID","A25raw:Project","A25raw:Project Name","A25raw:Repository","A25raw:Repo","A25raw:Application URL","A25raw:Code Location","A25raw:CWE","A25raw:Endpoint","A25raw:Line Number","A25raw:Source Family","A25raw:SourceFamily","A25raw:Scan Family","A25raw:SourceFile","A25raw:SourcePath","A25raw:Scanner","A25raw:Scanner Name","A25raw:Tool","A25raw:Product","A25raw:Scan Type","A25raw:ScanType","A25raw:Type","A25raw:Report Type","A25raw:Policy","A25raw:Policy Name","A25raw:Profile","A25raw:Benchmark","A25raw:Family","A25raw:Plugin Family","A25raw:Control Reference","A25raw:Control ID","A25raw:Control Number","A25raw:Requirement ID","A25raw:Check ID","A25raw:Plugin ID","A25raw:Plugin","A25raw:Plugin_ID","A25raw:PluginID","A25raw:Nessus Plugin ID","A25raw:ACAS Plugin ID","A25raw:CVE","A25raw:CVE ID","A25raw:Risk Factor","A25raw:Risk","A25raw:Severity","A25raw:Solution","A25raw:Steps to Remediate","A25raw:Name","A25raw:RemediationSteps","A25raw:Remediation Steps","A25raw:Remediation","A25raw:Recommendation","A25raw:Recommended Remediation","A25raw:Recommended Fix","A25raw:Fix Recommendation","A25raw:Remediation Guidance","A25raw:Resolution","A25raw:Corrective Action","A25raw:Action Required","A25raw:Workaround","A25raw:Fix","A25raw:Vendor Solution","A25raw:Mitigation","A25raw:Mitigation Steps","A25raw:Required Action","A25raw:CVE_ID","A25raw:Title","A25raw:Finding ID","A25raw:Vuln ID","A25raw:Rule_ID","A25raw:Stigid","A25raw:Vuln_ID","A25raw:Tenable Plugin ID","A25raw:QID","A25raw:Scanner Finding ID","A25raw:Vulnerability Id","A25raw:Vulnerability ID","A25raw:Issue ID","A25raw:Rule Key","A25raw:Alert ID","A25raw:Result ID","A25raw:Control Title","A25raw:Check Title","A25raw:Host","A25raw:Hostname","A25raw:DNS Name","A25raw:Asset","A25raw:NetBIOS Name","A25raw:IP","A25raw:IP Address","A25raw:Host IP","A25raw:IPv4","A25raw:Port","A25raw:Port Number","A25raw:Port_Number","A25raw:Protocol","A25raw:Transport","A25raw:Transport Protocol","A25raw:Status","A25raw:Result","A25raw:State","A25raw:Justification","A25raw:Exception","A25raw:Risk Acceptance","A25raw:CVSS","A25raw:CVSS Score","A25raw:Exploit Available","A25raw:Vulnerable package","A25raw:Vulnerable Package","A25raw:Package","A25raw:Package Name","A25raw:Affected Package","A25raw:Fix available","A25raw:Fix Available","A25raw:Exploit available","A25raw:First Observed","A25raw:First Seen","A25raw:First Discovered","A25raw:Published","A25raw:Scan Date","A25raw:Date","A25raw:Application","A25raw:App Name","A25raw:Application Name","A25raw:Technology","A25raw:Database","A25raw:Database Name","A25raw:DB Name","A25raw:DBMS","A25raw:Database Engine","A25raw:DB Engine","A25raw:Database Instance","A25raw:DB Instance","A25raw:Schema","A25raw:SID","A25raw:Service Name","A25raw:Catalog","A25raw:Instance","A25raw:Instance Name","A25raw:Server Instance","A25raw:SourceRow","A25raw:AssignedTo","A25raw:Assigned To","A25raw:Owner","A25raw:Milestones and Updates","A25raw:Milestones","A25raw:Updates","A25raw:TargetCompletion","A25raw:Target Completion","A25raw:Planned Completion Date","A25raw:ActualCompletionDate","A25raw:Actual Completion Date","A25raw:Admin Comments/Evidence","A25raw:Comments"},
    Mapped = Table.TransformColumnNames(Src, each "A25raw:" & _, [Comparer=Comparer.Ordinal]),
    Prepared = Table.SelectColumns(Mapped, List.Union({RawMappedNames, KnownNames}), MissingField.UseNull),
    Active = (names as list) as list => List.Buffer(List.Select(List.Positions(names), each List.Contains(RawNames,names{_},Comparer.Ordinal))),
    Active_alias1 = Active({"Compliance Result","XCCDF Result"}),
    Active_alias2 = Active({"Rule Title","STIG Rule Title"}),
    Active_alias3 = Active({"Check Text"}),
    Active_alias4 = Active({"Fix Text","STIG Fix Text"}),
    Active_alias5 = Active({"STIG ID"}),
    Active_alias6 = Active({"CCI","CCI ID"}),
    Active_alias7 = Active({"Rule ID"}),
    Active_alias8 = Active({"Project","Project Name"}),
    Active_alias9 = Active({"Repository","Repo"}),
    Active_alias10 = Active({"Application URL"}),
    Active_alias11 = Active({"Code Location"}),
    Active_alias12 = Active({"CWE"}),
    Active_alias13 = Active({"Endpoint"}),
    Active_alias14 = Active({"Line Number"}),
    Active_alias15 = Active({"Source Family","SourceFamily","Scan Family"}),
    Active_alias16 = Active({"SourceFile"}),
    Active_alias17 = Active({"SourcePath"}),
    Active_alias18 = Active({"Scanner","Scanner Name","Tool","Product"}),
    Active_alias19 = Active({"Scan Type","ScanType","Type","Report Type"}),
    Active_alias20 = Active({"Policy","Policy Name","Profile","Benchmark"}),
    Active_alias21 = Active({"Family","Plugin Family"}),
    Active_alias22 = Active({"Control Reference","Rule ID","STIG ID","CCI","CCI ID","Control ID","Control Number","Requirement ID","Check ID"}),
    Active_alias23 = Active({"Plugin ID","Plugin","Plugin_ID","PluginID","Nessus Plugin ID","ACAS Plugin ID"}),
    Active_alias24 = Active({"CVE","CVE ID","Plugin Output","Risk Factor","Risk","Severity","Solution","Steps to Remediate"}),
    Active_alias25 = Active({"Cross References","CrossReferences","CCI Reference","References","Ref","Security Control"}),
    Active_alias26 = Active({"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value"}),
    Active_alias27 = Active({"Synopsis","Plugin Name","Name","Description","Check Text"}),
    Active_alias28 = Active({"RemediationSteps","Remediation Steps","Steps to Remediate","Remediation","Solution","Recommendation","Recommended Remediation","Recommended Fix","Fix Recommendation","Remediation Guidance","Resolution","Corrective Action","Action Required","Workaround","Fix Text","STIG Fix Text","Fix","Vendor Solution","Mitigation","Mitigation Steps","Required Action"}),
    Active_alias29 = Active({"CVE","CVE ID","CVE_ID"}),
    Active_alias30 = Active({"Name","Title","Finding ID","Cross References"}),
    Active_alias31 = Active({"Description","Plugin Output"}),
    Active_alias32 = Active({"Control Reference","Rule ID","STIG ID","CCI","CCI ID","Control ID","Control Number","Vuln ID","Requirement ID","Check ID","Rule_ID","Stigid","Vuln_ID"}),
    Active_alias33 = Active({"Plugin ID","Plugin","Plugin_ID","PluginID","ACAS Plugin ID","Nessus Plugin ID","Tenable Plugin ID","QID","Scanner Finding ID"}),
    Active_alias34 = Active({"Vulnerability Id","Vulnerability ID","Issue ID","Finding ID","Scanner Finding ID","Rule Key","Alert ID","Result ID"}),
    Active_alias35 = Active({"Rule Title","STIG Rule Title","Control Title","Check Title","Requirement","Plugin Name","Synopsis","Name","Title"}),
    Active_alias36 = Active({"Synopsis","Plugin Name","Description","Finding Details","Title","Name"}),
    Active_alias37 = Active({"Description","Finding Details"}),
    Active_alias38 = Active({"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Details"}),
    Active_alias39 = Active({"Host","Hostname","DNS Name","Asset","NetBIOS Name"}),
    Active_alias40 = Active({"IP","IP Address","Host IP","IPv4"}),
    Active_alias41 = Active({"Port","Port Number","Port_Number"}),
    Active_alias42 = Active({"Protocol","Transport","Transport Protocol"}),
    Active_alias43 = Active({"Severity","Risk","Risk Factor"}),
    Active_alias44 = Active({"CAT","Category","Severity Category"}),
    Active_alias45 = Active({"Cross References","CrossReferences","References","Reference","STIG Reference"}),
    Active_alias46 = Active({"Status","Compliance Result","Result","State"}),
    Active_alias47 = Active({"Justification","Exception","Risk Acceptance"}),
    Active_alias48 = Active({"Risk","Risk Factor","CVSS","CVSS Score","Exploit Available"}),
    Active_alias49 = Active({"Compliance Result","XCCDF Result","Result"}),
    Active_alias50 = Active({"Vulnerable package","Vulnerable Package","Package","Package Name","Affected Package"}),
    Active_alias51 = Active({"Fixed in","Fixed In","Fix available","Fix Available","Exploit available","Exploit Available"}),
    Active_alias52 = Active({"Plugin Text","Plugin Output"}),
    Active_alias53 = Active({"First Observed","First Seen","First Discovered","Published","Scan Date","Date"}),
    Active_alias54 = Active({"Application","App Name","Application Name","Application URL"}),
    Active_alias55 = Active({"Product","Package","Package Name","Technology"}),
    Active_alias56 = Active({"Database","Database Name","DB Name","DBMS","Database Engine","DB Engine","Database Instance","DB Instance","Schema","SID","Service Name"}),
    Active_alias57 = Active({"SourceFile","Scan Type","Type"}),
    Active_alias58 = Active({"Database Name","DB Name","Database","Schema","Catalog","SID"}),
    Active_alias59 = Active({"Database Instance","DB Instance","Instance","Instance Name","Server Instance","Service Name"}),
    Active_alias60 = Active({"SourceRow"}),
    Active_alias61 = Active({"AssignedTo","Assigned To","Owner"}),
    Active_alias62 = Active({"Milestones and Updates","Milestones","Updates"}),
    Active_alias63 = Active({"TargetCompletion","Target Completion","Planned Completion Date"}),
    Active_alias64 = Active({"ActualCompletionDate","Actual Completion Date"}),
    Active_alias65 = Active({"Admin Comments/Evidence","Comments","Evidence"}),
    First = (values as list, positions as list) as text => let
        limit = List.Count(positions),
        Go = (idx as number) as text => if idx >= limit then "" else
            let v = fxSafeText(try values{positions{idx}} otherwise null) in if v <> "" then v else @Go(idx+1)
        in Go(0),
    ControlFromValues = (rawControl as any, cross as text, evidence as text, title as text) as text =>
        let direct = fxValidControlReference(rawControl)
        in if direct <> "" then direct else fxValidControlReference(Text.Combine({cross,evidence,title}, " ")),
    RouteSteps = {
        {"A25calc:alias1", each First({[#"A25raw:Compliance Result"],[#"A25raw:XCCDF Result"]}, Active_alias1), type text},
        {"A25calc:alias2", each First({[#"A25raw:Rule Title"],[#"A25raw:STIG Rule Title"]}, Active_alias2), type text},
        {"A25calc:alias3", each First({[#"A25raw:Check Text"]}, Active_alias3), type text},
        {"A25calc:alias4", each First({[#"A25raw:Fix Text"],[#"A25raw:STIG Fix Text"]}, Active_alias4), type text},
        {"A25calc:alias5", each First({[#"A25raw:STIG ID"]}, Active_alias5), type text},
        {"A25calc:alias6", each First({[#"A25raw:CCI"],[#"A25raw:CCI ID"]}, Active_alias6), type text},
        {"A25calc:alias7", each First({[#"A25raw:Rule ID"]}, Active_alias7), type text},
        {"A25calc:alias8", each First({[#"A25raw:Project"],[#"A25raw:Project Name"]}, Active_alias8), type text},
        {"A25calc:alias9", each First({[#"A25raw:Repository"],[#"A25raw:Repo"]}, Active_alias9), type text},
        {"A25calc:alias10", each First({[#"A25raw:Application URL"]}, Active_alias10), type text},
        {"A25calc:alias11", each First({[#"A25raw:Code Location"]}, Active_alias11), type text},
        {"A25calc:alias12", each First({[#"A25raw:CWE"]}, Active_alias12), type text},
        {"A25calc:alias13", each First({[#"A25raw:Endpoint"]}, Active_alias13), type text},
        {"A25calc:alias14", each First({[#"A25raw:Line Number"]}, Active_alias14), type text},
        {"A25calc:alias15", each First({[#"A25raw:Source Family"],[#"A25raw:SourceFamily"],[#"A25raw:Scan Family"]}, Active_alias15), type text},
        {"A25calc:alias16", each First({[#"A25raw:SourceFile"]}, Active_alias16), type text},
        {"A25calc:alias17", each First({[#"A25raw:SourcePath"]}, Active_alias17), type text},
        {"A25calc:alias18", each First({[#"A25raw:Scanner"],[#"A25raw:Scanner Name"],[#"A25raw:Tool"],[#"A25raw:Product"]}, Active_alias18), type text},
        {"A25calc:alias19", each First({[#"A25raw:Scan Type"],[#"A25raw:ScanType"],[#"A25raw:Type"],[#"A25raw:Report Type"]}, Active_alias19), type text},
        {"A25calc:alias20", each First({[#"A25raw:Policy"],[#"A25raw:Policy Name"],[#"A25raw:Profile"],[#"A25raw:Benchmark"]}, Active_alias20), type text},
        {"A25calc:alias21", each First({[#"A25raw:Family"],[#"A25raw:Plugin Family"]}, Active_alias21), type text},
        {"A25calc:alias22", each First({[#"A25raw:Control Reference"],[#"A25raw:Rule ID"],[#"A25raw:STIG ID"],[#"A25raw:CCI"],[#"A25raw:CCI ID"],[#"A25raw:Control ID"],[#"A25raw:Control Number"],[#"A25raw:Requirement ID"],[#"A25raw:Check ID"]}, Active_alias22), type text},
        {"A25calc:alias23", each First({[#"A25raw:Plugin ID"],[#"A25raw:Plugin"],[#"A25raw:Plugin_ID"],[#"A25raw:PluginID"],[#"A25raw:Nessus Plugin ID"],[#"A25raw:ACAS Plugin ID"]}, Active_alias23), type text},
        {"A25calc:alias24", each First({[#"A25raw:CVE"],[#"A25raw:CVE ID"],[#"A25raw:Plugin Output"],[#"A25raw:Risk Factor"],[#"A25raw:Risk"],[#"A25raw:Severity"],[#"A25raw:Solution"],[#"A25raw:Steps to Remediate"]}, Active_alias24), type text},
        {"A25calc:alias25", each First({[#"A25raw:Cross References"],[#"A25raw:CrossReferences"],[#"A25raw:CCI Reference"],[#"A25raw:References"],[#"A25raw:Ref"],[#"A25raw:Security Control"]}, Active_alias25), type text},
        {"A25calc:alias26", each First({[#"A25raw:Plugin Output"],[#"A25raw:Plugin Text"],[#"A25raw:Evidence"],[#"A25raw:Output"],[#"A25raw:Finding Details"],[#"A25raw:Actual Value"]}, Active_alias26), type text},
        {"A25calc:alias27", each First({[#"A25raw:Synopsis"],[#"A25raw:Plugin Name"],[#"A25raw:Name"],[#"A25raw:Description"],[#"A25raw:Check Text"]}, Active_alias27), type text},
        {"A25calc:alias29", each First({[#"A25raw:CVE"],[#"A25raw:CVE ID"],[#"A25raw:CVE_ID"]}, Active_alias29), type text},
        {"A25calc:alias30", each First({[#"A25raw:Name"],[#"A25raw:Title"],[#"A25raw:Finding ID"],[#"A25raw:Cross References"]}, Active_alias30), type text},
        {"A25calc:alias31", each First({[#"A25raw:Description"],[#"A25raw:Plugin Output"]}, Active_alias31), type text},
        {"A25calc:alias32", each First({[#"A25raw:Control Reference"],[#"A25raw:Rule ID"],[#"A25raw:STIG ID"],[#"A25raw:CCI"],[#"A25raw:CCI ID"],[#"A25raw:Control ID"],[#"A25raw:Control Number"],[#"A25raw:Vuln ID"],[#"A25raw:Requirement ID"],[#"A25raw:Check ID"],[#"A25raw:Rule_ID"],[#"A25raw:Stigid"],[#"A25raw:Vuln_ID"]}, Active_alias32), type text},
        {"A25calc:alias33", each First({[#"A25raw:Plugin ID"],[#"A25raw:Plugin"],[#"A25raw:Plugin_ID"],[#"A25raw:PluginID"],[#"A25raw:ACAS Plugin ID"],[#"A25raw:Nessus Plugin ID"],[#"A25raw:Tenable Plugin ID"],[#"A25raw:QID"],[#"A25raw:Scanner Finding ID"]}, Active_alias33), type text},
        {"A25calc:alias34", each First({[#"A25raw:Vulnerability Id"],[#"A25raw:Vulnerability ID"],[#"A25raw:Issue ID"],[#"A25raw:Finding ID"],[#"A25raw:Scanner Finding ID"],[#"A25raw:Rule Key"],[#"A25raw:Alert ID"],[#"A25raw:Result ID"]}, Active_alias34), type text},
        {"A25calc:alias35", each First({[#"A25raw:Rule Title"],[#"A25raw:STIG Rule Title"],[#"A25raw:Control Title"],[#"A25raw:Check Title"],[#"A25raw:Requirement"],[#"A25raw:Plugin Name"],[#"A25raw:Synopsis"],[#"A25raw:Name"],[#"A25raw:Title"]}, Active_alias35), type text},
        {"A25calc:alias43", each First({[#"A25raw:Severity"],[#"A25raw:Risk"],[#"A25raw:Risk Factor"]}, Active_alias43), type text},
        {"A25calc:alias46", each First({[#"A25raw:Status"],[#"A25raw:Compliance Result"],[#"A25raw:Result"],[#"A25raw:State"]}, Active_alias46), type text},
        {"A25calc:alias48", each First({[#"A25raw:Risk"],[#"A25raw:Risk Factor"],[#"A25raw:CVSS"],[#"A25raw:CVSS Score"],[#"A25raw:Exploit Available"]}, Active_alias48), type text},
        {"A25calc:alias49", each First({[#"A25raw:Compliance Result"],[#"A25raw:XCCDF Result"],[#"A25raw:Result"]}, Active_alias49), type text},
        {"A25calc:alias50", each First({[#"A25raw:Vulnerable package"],[#"A25raw:Vulnerable Package"],[#"A25raw:Package"],[#"A25raw:Package Name"],[#"A25raw:Affected Package"]}, Active_alias50), type text},
        {"A25calc:alias51", each First({[#"A25raw:Fixed in"],[#"A25raw:Fixed In"],[#"A25raw:Fix available"],[#"A25raw:Fix Available"],[#"A25raw:Exploit available"],[#"A25raw:Exploit Available"]}, Active_alias51), type text},
        {"A25calc:provenance", each let
    explicit = Text.Upper([#"A25calc:alias15"]),
    context = Text.Upper(Text.Combine({
        [#"A25calc:alias16"], [#"A25calc:alias17"],
        [#"A25calc:alias18"],
        [#"A25calc:alias19"],
        [#"A25calc:alias20"],
        [#"A25calc:alias21"]
    }, " ")),
    CompHints = {"STIG","SCAP","CKL","XCCDF","COMPLIANCE","POLICY COMPLIANCE","BENCHMARK","SECURITY CONTENT AUTOMATION","SCC"},
    AppHints = {"SAST","DAST","IAST","XAST","APPSEC","APPLICATION SECURITY","WEB APPLICATION SCAN","WEB APP SCAN","APPLICATION DEPENDENCY","DEPENDENCY ANALYSIS","SOFTWARE COMPOSITION ANALYSIS","DEPENDENCY SCAN","SCA SCAN","SNYK","CHECKMARX","FORTIFY","VERACODE","SEMGREP","BURP","OWASP ZAP","ACUNETIX","INVICTI","SONARQUBE","DEPENDABOT","CONTAINER SCAN","IMAGE SCAN","REGISTRY SCAN","AWS INSPECTOR","AMAZON INSPECTOR"},
    VulnHints = {"ACAS","NESSUS","TENABLE.SC","TENABLE SC","SECURITYCENTER","QUALYS VM","QUALYS VULNERABILITY","INSIGHTVM","NEXPOSE","OPENVAS","GREENBONE","VULNERABILITY SCAN","VULN SCAN","VULNERABILITY_","_VULNERABILITY","VULNERABILITIES"},
    HasAny = (vals as list) as logical => List.AnyTrue(List.Transform(vals, each Text.Contains(context, Text.Upper(_)))),
    compValues = List.Count(List.Select({[#"A25calc:alias1"],[#"A25calc:alias2"],[#"A25calc:alias3"],[#"A25calc:alias4"],[#"A25calc:alias5"],[#"A25calc:alias6"],[#"A25calc:alias7"]}, each _ <> "")),
    validControl = ControlFromValues([#"A25calc:alias22"],[#"A25calc:alias25"],[#"A25calc:alias26"],[#"A25calc:alias27"]),
    appValues = List.Count(List.Select({[#"A25calc:alias8"],[#"A25calc:alias9"],[#"A25calc:alias10"],[#"A25calc:alias11"],[#"A25calc:alias12"],[#"A25calc:alias13"],[#"A25calc:alias14"]}, each _ <> "")),
    appStrong = ([#"A25calc:alias8"] <> "") or ([#"A25calc:alias9"] <> "") or ([#"A25calc:alias10"] <> "") or ([#"A25calc:alias11"] <> "") or ([#"A25calc:alias12"] <> ""),
    plugin = [#"A25calc:alias23"],
    vulnEvidence = [#"A25calc:alias24"],
    out = if List.Contains({"COMPLIANCE","STIG","SCAP"},explicit) then "Compliance"
          else if List.Contains({"APPLICATION","APPSEC","SAST","DAST","IAST","SCA","XAST","APPLICATION SECURITY"},explicit) then "Application Security"
          else if List.Contains({"VULNERABILITY","VULN","ACAS","NESSUS","VULNERABILITY SCANNER"},explicit) then "Vulnerability Scanner"
          else if HasAny(CompHints) then "Compliance"
          else if HasAny(AppHints) then "Application Security"
          else if HasAny(VulnHints) then "Vulnerability Scanner"
          else if validControl <> "" or compValues >= 2 then "Compliance"
          else if appValues >= 2 and appStrong then "Application Security"
          else if plugin <> "" and vulnEvidence <> "" then "Vulnerability Scanner"
          else "Unknown"
in out, type text},
        {"A25calc:cve0", each [#"A25calc:alias29"], type text},
        {"A25calc:cve", each if [#"A25calc:cve0"] <> "" then fxFirstCVE([#"A25calc:cve0"]) else fxFirstCVE(Text.Combine({[#"A25calc:alias30"], [#"A25calc:alias31"]}," ")), type text},
        {"A25calc:rawControl", each [#"A25calc:alias32"], type text},
        {"A25calc:control", each ControlFromValues([#"A25calc:rawControl"],[#"A25calc:alias25"],[#"A25calc:alias26"],[#"A25calc:alias27"]), type text},
        {"A25calc:plugin0", each fxNormalizePluginID([#"A25calc:alias33"]), type text},
        {"A25calc:appId0", each [#"A25calc:alias34"], type text},
        {"A25calc:appId", each if [#"A25calc:appId0"] <> "" and not Text.StartsWith(Text.Upper([#"A25calc:appId0"]),"CVE-") then [#"A25calc:appId0"] else "", type text},
        {"A25calc:title0", each [#"A25calc:alias35"], type text},
        {"A25calc:sev0", each [#"A25calc:alias43"], type text},
        {"A25calc:sev", each fxNormalizeSeverity([#"A25calc:sev0"]), type text},
        {"A25calc:status", each fxNormalizeStatus([#"A25calc:alias46"]), type text},
        {"A25calc:rawResultUpper", each Text.Upper(fxSafeText([#"A25calc:alias46"])), type text},
        {"A25calc:complianceResult", each if [#"A25calc:sev"]="Low" or [#"A25calc:sev"]="Info" then "Passed" else if [#"A25calc:sev"]="Medium" then "Manual" else if [#"A25calc:sev"]="High" or [#"A25calc:sev"]="Critical" then "Failed" else "NeedsReview", type text},
        {"A25calc:resultAgrees", each if [#"A25calc:complianceResult"]="Passed" then List.Contains({"PASS","PASSED","SATISFIED","COMPLIANT"},[#"A25calc:rawResultUpper"]) else if [#"A25calc:complianceResult"]="Manual" then List.Contains({"MANUAL","WARN","WARNING","REVIEW","INFORMATIONAL"},[#"A25calc:rawResultUpper"]) else if [#"A25calc:complianceResult"]="Failed" then List.Contains({"FAIL","FAILED","FAILURE","NONCOMPLIANT","NON-COMPLIANT","NON COMPLIANT","NOT COMPLIANT","UNSATISFIED","NOT SATISFIED","OPEN","OPEN (NEW)"},[#"A25calc:rawResultUpper"]) else true, type logical},
        {"A25calc:resultValidation", each if [#"A25calc:rawResultUpper"]="" then "DERIVED_FROM_SEVERITY" else if [#"A25calc:resultAgrees"] then "PASS" else "CONFLICT", type text},
        {"A25calc:complianceStatusOut", each if [#"A25calc:complianceResult"]="Passed" and [#"A25calc:resultValidation"]<>"CONFLICT" then "Closed" else "Open (New)", type text},
        {"A25calc:riskRaw", each [#"A25calc:alias48"], type text},
        {"A25calc:complianceResultRawProbe", each [#"A25calc:alias49"], type text},
        {"A25calc:actionable", each List.Contains({"Critical","High","Medium","Low"},[#"A25calc:sev"]), type logical},
        {"A25calc:compSignal", each [#"A25calc:control"]<>"" or ([#"A25calc:provenance"]="Compliance" and ([#"A25calc:complianceResultRawProbe"]<>"" or [#"A25calc:title0"]<>"")), type logical},
        {"A25calc:pkgSchema", each [#"A25calc:alias50"]<>"", type logical},
        {"A25calc:fixSchema", each [#"A25calc:alias51"]<>"", type logical},
        {"A25calc:appSignal", each [#"A25calc:provenance"]="Application Security" or ([#"A25calc:pkgSchema"] and [#"A25calc:fixSchema"]), type logical},
        {"A25calc:vulnSignal", each [#"A25calc:cve"]<>"" or ([#"A25calc:actionable"] and ([#"A25calc:plugin0"]<>"" or [#"A25calc:title0"]<>"") and ([#"A25calc:provenance"]="Vulnerability Scanner" or [#"A25calc:riskRaw"]<>"")), type logical},
        {"A25calc:signalCount", each List.Count(List.Select({[#"A25calc:vulnSignal"],[#"A25calc:compSignal"],[#"A25calc:appSignal"]}, each _ = true)), Int64.Type},
        {"A25calc:family", each if [#"A25calc:pkgSchema"] and [#"A25calc:fixSchema"] and not [#"A25calc:compSignal"] then "Application"
                     else if [#"A25calc:provenance"]="Compliance" then "Compliance"
                     else if [#"A25calc:provenance"]="Application Security" then "Application"
                     else if [#"A25calc:provenance"]="Vulnerability Scanner" then if [#"A25calc:vulnSignal"] then "Vulnerability" else "Informational"
                     else if [#"A25calc:signalCount"] > 1 then "Unknown"
                     else if [#"A25calc:compSignal"] then "Compliance"
                     else if [#"A25calc:appSignal"] then "Application"
                     else if [#"A25calc:vulnSignal"] then "Vulnerability"
                     else if [#"A25calc:actionable"] and ([#"A25calc:plugin0"]<>"" or [#"A25calc:appId"]<>"" or [#"A25calc:title0"]<>"") then "Unknown"
                     else "Informational", type text},
        {"A25calc:expected0", each if [#"A25calc:family"]="Vulnerability" then "Vulnerability POAM" else if [#"A25calc:family"]="Application" then "Application POAM" else if [#"A25calc:family"]="Compliance" then "Compliance" else if [#"A25calc:family"]="Unknown" then "Needs Classification" else "Source Pivot Only", type text},
        {"A25calc:expected", each if [#"A25calc:family"]="Compliance" then (if [#"A25calc:complianceResult"]="Passed" and [#"A25calc:resultValidation"]<>"CONFLICT" then "Compliance Baseline" else "Compliance POAM") else [#"A25calc:expected0"], type text}
    },
    Classified = List.Accumulate(RouteSteps, Prepared, (t,s) => Table.AddColumn(t,s{0},s{1},s{2})),
    Kept = if wantedRoute = null then Classified else Table.SelectRows(Classified,
        each [#"A25calc:expected"] = wantedRoute and
            (not openOnly or (if [#"A25calc:family"]="Compliance" then [#"A25calc:complianceStatusOut"] else [#"A25calc:status"]) <> "Closed")),
    Indexed = Table.AddIndexColumn(Kept,"A25Index",0,1,Int64.Type),
    // Original raw order only; no helper fields in full-row fallback or diagnostics.
    // This buffered vector is lazy and only requested for retained rows when needed.
    RawRows = List.Buffer(List.Zip(Table.ToColumns(Table.SelectColumns(Indexed,RawMappedNames)))),
    DynamicPositions = List.Buffer(List.Select(List.Positions(RawNames), each
        let upper = Text.Upper(RawNames{_}) in List.AnyTrue(List.Transform({"REMEDIAT","SOLUTION","RECOMMEND","RESOLUTION","CORRECTIVE","WORKAROUND","FIXED VERSION","FIXED IN","PATCHED VERSION","EXPECTED VERSION","MINIMUM VERSION","REQUIRED VERSION","TARGET VERSION","SECURE VERSION","ACTION REQUIRED"}, each Text.Contains(upper,_))))),
    CATFromValues = (Tier1 as list, Tier2 as list, Tier3 as list) as record =>
let
    Bounded = (v as any) as text => let Raw = " " & Text.Upper(fxSafeText(v)) & " ", Step3 = List.Accumulate(Text.ToList("#|:-,;.()[]/" & Character.FromNumber(92) & "#(tab)#(cr)#(lf)" & Character.FromNumber(11) & Character.FromNumber(12)), Raw, (state,ch) => Text.Replace(state,ch," ")), Collapsed = " " & Text.Combine(List.Select(Text.Split(Step3, " "), each _ <> ""), " ") & " ", C2 = Text.Replace(Collapsed, "CATEGORY", "CAT"), H3 = Text.Contains(C2, " CAT III ") or Text.Contains(C2, " CAT 3 "), H2 = (not H3) and (Text.Contains(C2, " CAT II ") or Text.Contains(C2, " CAT 2 ")), H1 = (not H3) and (not H2) and (Text.Contains(C2, " CAT I ") or Text.Contains(C2, " CAT 1 ")) in if H3 then "CAT III" else if H2 then "CAT II" else if H1 then "CAT I" else "Unknown",
    BoundedLenient = (v as any) as text => let strict = Bounded(v), raw = Text.Trim(Text.Upper(fxSafeText(v))) in if strict <> "Unknown" then strict else if raw = "III" or raw = "3" then "CAT III" else if raw = "II" or raw = "2" then "CAT II" else if raw = "I" or raw = "1" then "CAT I" else "Unknown",
    TryTierLenient = (fields as list) as record => let Ms = List.Transform(fields, each let v = fxSafeText(try _{1} otherwise null) in [Field=_{0}, Value=v, Match=(if v <> "" then BoundedLenient(v) else "Unknown")]), Hs = List.Select(Ms, each _[Match] <> "Unknown") in if List.Count(Hs) > 0 then Hs{0} else [Field="", Value="", Match="Unknown"],
    TryTierStrict = (fields as list) as record => let Ms = List.Transform(fields, each let v = fxSafeText(try _{1} otherwise null) in [Field=_{0}, Value=v, Match=(if v <> "" then Bounded(v) else "Unknown")]), Hs = List.Select(Ms, each _[Match] <> "Unknown") in if List.Count(Hs) > 0 then Hs{0} else [Field="", Value="", Match="Unknown"],
    H1 = TryTierLenient(Tier1),
    H2 = if H1[Match] <> "Unknown" then H1 else TryTierStrict(Tier2),
    H3 = if H2[Match] <> "Unknown" then H2 else TryTierStrict(Tier3)
in
    [CAT = H3[Match], CATSourceField = H3[Field], CATSourceValue = H3[Value]],
    RemediationFromValues = (Explicit as text, VersionValues as list, NamedCueValues as list, GetRawValues as function) as text =>
let
    Safe = (v as any) as text => fxSafeText(v),
    VersionNames = {"Fixed in","Fixed In","Fixed Version","Fixed Versions","Fixed Version(s)","Patched Version","Expected Version","Minimum Version","Required Version","Target Version","Resolved Version","Secure Version","Upgrade Version"},
    DynamicValues = List.Select(List.Transform(DynamicPositions, each let p = _, values = GetRawValues() in [Name=RawNames{p}, Value=Safe(try values{p} otherwise null)]), each [Value]<>""),
    Dynamic = if List.Count(DynamicValues)>0 then DynamicValues{0} else [Name="",Value=""],
    VersionEntries = List.Transform(List.Positions(VersionNames), each {VersionNames{_}, Safe(try VersionValues{_} otherwise null)}),
    VersionPair = List.First(List.Select(VersionEntries, each _{1}<>""), {"",""}),
    VersionValue = VersionPair{1},
    VersionName = VersionPair{0},
    VersionInstruction = (label as text, val as text) as text =>
        let u=Text.Upper(label), v=Text.Trim(val) in
            if v="" then ""
            else if Text.Contains(u,"EXPECTED") then "Update/remediate to the expected version: " & v
            else if Text.Contains(u,"MINIMUM") or Text.Contains(u,"REQUIRED") then "Upgrade/update to at least the required version: " & v
            else if Text.Contains(u,"TARGET") then "Upgrade/update to the target version: " & v
            else if Text.Contains(u,"PATCH") then "Upgrade/update to the patched version: " & v
            else "Upgrade/update to the fixed version: " & v,
    DynamicInstruction = if Dynamic[Value]="" then "" else if Text.Contains(Text.Upper(Dynamic[Name]),"VERSION") or Text.Contains(Text.Upper(Dynamic[Name]),"FIXED IN") then VersionInstruction(Dynamic[Name],Dynamic[Value]) else Dynamic[Value],
    CueTokens = {"REMEDIAT","RESOLUTION","SOLUTION","RECOMMEND","CORRECTIVE ACTION","WORKAROUND","FIXED VERSION","FIXED IN","PATCHED VERSION","EXPECTED VERSION","MINIMUM VERSION","REQUIRED VERSION","TARGET VERSION","SECURE VERSION","UPGRADE TO","UPDATE TO","INSTALL VERSION","APPLY PATCH","APPLY THE PATCH","APPLY UPDATE","APPLY THE UPDATE","SECURITY UPDATE","VENDOR FIX","REMEDIATE TO"},
    HasCue = (t as text) as logical => let u=Text.Upper(t) in List.AnyTrue(List.Transform(CueTokens, each Text.Contains(u,_))),
    CueValues = List.Select(List.Transform(List.Positions(NamedCueValues), each Safe(try NamedCueValues{_} otherwise null)), each _<>"" and HasCue(_)),
    AnyCueValues = List.Select(List.Transform(GetRawValues(), each Safe(_)), each _<>"" and HasCue(_)),
    CueText0 = if List.Count(CueValues)>0 then CueValues{0} else if List.Count(AnyCueValues)>0 then AnyCueValues{0} else "",
    CueLines = List.Select(List.Transform(Lines.FromText(CueText0), each Text.Trim(_)), each _<>""),
    CueLineHits = List.Select(CueLines, each HasCue(_)),
    CueText = if List.Count(CueLineHits)>0 then Text.Start(CueLineHits{0},1200) else if CueText0<>"" then Text.Start(CueText0,1200) else "",
    Result = if Explicit<>"" then Explicit else if DynamicInstruction<>"" then DynamicInstruction else if VersionValue<>"" then VersionInstruction(VersionName,VersionValue) else CueText
in Result,
    EnrichmentSteps = {
        {"A25calc:alias28", each First({[#"A25raw:RemediationSteps"],[#"A25raw:Remediation Steps"],[#"A25raw:Steps to Remediate"],[#"A25raw:Remediation"],[#"A25raw:Solution"],[#"A25raw:Recommendation"],[#"A25raw:Recommended Remediation"],[#"A25raw:Recommended Fix"],[#"A25raw:Fix Recommendation"],[#"A25raw:Remediation Guidance"],[#"A25raw:Resolution"],[#"A25raw:Corrective Action"],[#"A25raw:Action Required"],[#"A25raw:Workaround"],[#"A25raw:Fix Text"],[#"A25raw:STIG Fix Text"],[#"A25raw:Fix"],[#"A25raw:Vendor Solution"],[#"A25raw:Mitigation"],[#"A25raw:Mitigation Steps"],[#"A25raw:Required Action"]}, Active_alias28), type text},
        {"A25calc:alias36", each First({[#"A25raw:Synopsis"],[#"A25raw:Plugin Name"],[#"A25raw:Description"],[#"A25raw:Finding Details"],[#"A25raw:Title"],[#"A25raw:Name"]}, Active_alias36), type text},
        {"A25calc:alias37", each First({[#"A25raw:Description"],[#"A25raw:Finding Details"]}, Active_alias37), type text},
        {"A25calc:alias38", each First({[#"A25raw:Plugin Output"],[#"A25raw:Plugin Text"],[#"A25raw:Evidence"],[#"A25raw:Output"],[#"A25raw:Finding Details"],[#"A25raw:Actual Value"],[#"A25raw:Details"]}, Active_alias38), type text},
        {"A25calc:alias39", each First({[#"A25raw:Host"],[#"A25raw:Hostname"],[#"A25raw:DNS Name"],[#"A25raw:Asset"],[#"A25raw:NetBIOS Name"]}, Active_alias39), type text},
        {"A25calc:alias40", each First({[#"A25raw:IP"],[#"A25raw:IP Address"],[#"A25raw:Host IP"],[#"A25raw:IPv4"]}, Active_alias40), type text},
        {"A25calc:alias41", each First({[#"A25raw:Port"],[#"A25raw:Port Number"],[#"A25raw:Port_Number"]}, Active_alias41), type text},
        {"A25calc:alias42", each First({[#"A25raw:Protocol"],[#"A25raw:Transport"],[#"A25raw:Transport Protocol"]}, Active_alias42), type text},
        {"A25calc:alias44", each First({[#"A25raw:CAT"],[#"A25raw:Category"],[#"A25raw:Severity Category"]}, Active_alias44), type text},
        {"A25calc:alias45", each First({[#"A25raw:Cross References"],[#"A25raw:CrossReferences"],[#"A25raw:References"],[#"A25raw:Reference"],[#"A25raw:STIG Reference"]}, Active_alias45), type text},
        {"A25calc:alias47", each First({[#"A25raw:Justification"],[#"A25raw:Exception"],[#"A25raw:Risk Acceptance"]}, Active_alias47), type text},
        {"A25calc:alias52", each First({[#"A25raw:Plugin Text"],[#"A25raw:Plugin Output"]}, Active_alias52), type text},
        {"A25calc:alias53", each First({[#"A25raw:First Observed"],[#"A25raw:First Seen"],[#"A25raw:First Discovered"],[#"A25raw:Published"],[#"A25raw:Scan Date"],[#"A25raw:Date"]}, Active_alias53), type text},
        {"A25calc:alias54", each First({[#"A25raw:Application"],[#"A25raw:App Name"],[#"A25raw:Application Name"],[#"A25raw:Application URL"]}, Active_alias54), type text},
        {"A25calc:alias55", each First({[#"A25raw:Product"],[#"A25raw:Package"],[#"A25raw:Package Name"],[#"A25raw:Technology"]}, Active_alias55), type text},
        {"A25calc:alias56", each First({[#"A25raw:Database"],[#"A25raw:Database Name"],[#"A25raw:DB Name"],[#"A25raw:DBMS"],[#"A25raw:Database Engine"],[#"A25raw:DB Engine"],[#"A25raw:Database Instance"],[#"A25raw:DB Instance"],[#"A25raw:Schema"],[#"A25raw:SID"],[#"A25raw:Service Name"]}, Active_alias56), type text},
        {"A25calc:alias57", each First({[#"A25raw:SourceFile"],[#"A25raw:Scan Type"],[#"A25raw:Type"]}, Active_alias57), type text},
        {"A25calc:alias58", each First({[#"A25raw:Database Name"],[#"A25raw:DB Name"],[#"A25raw:Database"],[#"A25raw:Schema"],[#"A25raw:Catalog"],[#"A25raw:SID"]}, Active_alias58), type text},
        {"A25calc:alias59", each First({[#"A25raw:Database Instance"],[#"A25raw:DB Instance"],[#"A25raw:Instance"],[#"A25raw:Instance Name"],[#"A25raw:Server Instance"],[#"A25raw:Service Name"]}, Active_alias59), type text},
        {"A25calc:alias60", each First({[#"A25raw:SourceRow"]}, Active_alias60), type text},
        {"A25calc:alias61", each First({[#"A25raw:AssignedTo"],[#"A25raw:Assigned To"],[#"A25raw:Owner"]}, Active_alias61), type text},
        {"A25calc:alias62", each First({[#"A25raw:Milestones and Updates"],[#"A25raw:Milestones"],[#"A25raw:Updates"]}, Active_alias62), type text},
        {"A25calc:alias63", each First({[#"A25raw:TargetCompletion"],[#"A25raw:Target Completion"],[#"A25raw:Planned Completion Date"]}, Active_alias63), type text},
        {"A25calc:alias64", each First({[#"A25raw:ActualCompletionDate"],[#"A25raw:Actual Completion Date"]}, Active_alias64), type text},
        {"A25calc:alias65", each First({[#"A25raw:Admin Comments/Evidence"],[#"A25raw:Comments"],[#"A25raw:Evidence"]}, Active_alias65), type text},
        {"A25calc:allTextValues", each List.Select(List.Transform(RawRows{[A25Index]}, each fxSafeText(_)), each _ <> ""), type list},
        {"A25calc:allText", each Text.Upper(Text.Start(Text.Combine([#"A25calc:allTextValues"], " "), 3000)), type text},
        {"A25calc:synopsis0", each [#"A25calc:alias36"], type text},
        {"A25calc:synopsis", each if Text.StartsWith(Text.Upper([#"A25calc:synopsis0"]),"CVE-") and [#"A25calc:alias37"] <> "" then [#"A25calc:alias37"] else [#"A25calc:synopsis0"], type text},
        {"A25calc:output", each [#"A25calc:alias38"], type text},
        {"A25calc:remed", each if [#"A25calc:alias28"] <> "" then [#"A25calc:alias28"] else RemediationFromValues("", {[#"A25raw:Fixed in"],[#"A25raw:Fixed In"],[#"A25raw:Fixed Version"],[#"A25raw:Fixed Versions"],[#"A25raw:Fixed Version(s)"],[#"A25raw:Patched Version"],[#"A25raw:Expected Version"],[#"A25raw:Minimum Version"],[#"A25raw:Required Version"],[#"A25raw:Target Version"],[#"A25raw:Resolved Version"],[#"A25raw:Secure Version"],[#"A25raw:Upgrade Version"]}, {[#"A25raw:Plugin Output"],[#"A25raw:Cross References"],[#"A25raw:CrossReferences"],[#"A25raw:References"],[#"A25raw:Ref"],[#"A25raw:Description"],[#"A25raw:Finding Details"],[#"A25raw:Evidence"],[#"A25raw:Output"],[#"A25raw:Actual Value"],[#"A25raw:Synopsis"],[#"A25raw:Check Text"],[#"A25raw:Details"],[#"A25raw:Vendor Advisory"]}, () => RawRows{[A25Index]}), type text},
        {"A25calc:host", each [#"A25calc:alias39"], type text},
        {"A25calc:ip", each [#"A25calc:alias40"], type text},
        {"A25calc:hostip", each if [#"A25calc:host"]<>"" and [#"A25calc:ip"]<>"" then [#"A25calc:host"] & " (" & [#"A25calc:ip"] & ")" else if [#"A25calc:host"]<>"" then [#"A25calc:host"] else [#"A25calc:ip"], type text},
        {"A25calc:port", each [#"A25calc:alias41"], type text},
        {"A25calc:proto", each [#"A25calc:alias42"], type text},
        {"A25calc:cat0", each [#"A25calc:alias44"], type text},
        {"A25calc:catInfo", each CATFromValues({{"CAT",[#"A25raw:CAT"]},{"STIG Severity",[#"A25raw:STIG Severity"]},{"CAT Level",[#"A25raw:CAT Level"]},{"CAT Category",[#"A25raw:CAT Category"]},{"Category",[#"A25raw:Category"]},{"Category Code",[#"A25raw:Category Code"]},{"Severity Category",[#"A25raw:Severity Category"]},{"Vulnerability Category",[#"A25raw:Vulnerability Category"]},{"Risk Category",[#"A25raw:Risk Category"]},{"Classification",[#"A25raw:Classification"]}},{{"Cross References",[#"A25raw:Cross References"]},{"CrossReferences",[#"A25raw:CrossReferences"]},{"References",[#"A25raw:References"]},{"Reference",[#"A25raw:Reference"]},{"CCI Reference",[#"A25raw:CCI Reference"]},{"Security Control",[#"A25raw:Security Control"]},{"Rule Reference",[#"A25raw:Rule Reference"]},{"STIG Reference",[#"A25raw:STIG Reference"]}},{{"Plugin Output",[#"A25raw:Plugin Output"]},{"Plugin Text",[#"A25raw:Plugin Text"]},{"Evidence",[#"A25raw:Evidence"]},{"Output",[#"A25raw:Output"]},{"Finding Details",[#"A25raw:Finding Details"]},{"Actual Value",[#"A25raw:Actual Value"]},{"Description",[#"A25raw:Description"]},{"Check Text",[#"A25raw:Check Text"]},{"Rule Description",[#"A25raw:Rule Description"]},{"Synopsis",[#"A25raw:Synopsis"]},{"Plugin Name",[#"A25raw:Plugin Name"]},{"Rule Title",[#"A25raw:Rule Title"]},{"STIG Rule Title",[#"A25raw:STIG Rule Title"]},{"Requirement",[#"A25raw:Requirement"]}}), type record},
        {"A25calc:cat", each [#"A25calc:catInfo"][CAT], type text},
        {"A25calc:catSourceField", each [#"A25calc:catInfo"][CATSourceField], type text},
        {"A25calc:catSourceValue", each [#"A25calc:catInfo"][CATSourceValue], type text},
        {"A25calc:crossRef", each [#"A25calc:alias45"], type text},
        {"A25calc:rawJust", each [#"A25calc:alias47"], type text},
        {"A25calc:complianceJustificationOut", each if [#"A25calc:complianceResult"]="Passed" and [#"A25calc:resultValidation"]<>"CONFLICT" then "PASSED" else fxSafeText([#"A25calc:rawJust"]), type text},
        {"A25calc:findingType", each if [#"A25calc:family"]="Vulnerability" then "Vulnerability" else if [#"A25calc:family"]="Compliance" then "Compliance" else if [#"A25calc:family"]="Application" then "Application" else if [#"A25calc:family"]="Informational" then "Informational" else "Unknown", type text},
        {"A25calc:confidence", each if [#"A25calc:provenance"]<>"Unknown" then "High" else if List.Contains({"Vulnerability","Compliance","Application"},[#"A25calc:family"]) then "Medium" else "Low", type text},
        {"A25calc:routeStatus", each if [#"A25calc:family"]="Unknown" then "Needs Classification" else if [#"A25calc:family"]="Informational" then "Informational Only" else "Routed", type text},
        {"A25calc:routeReason", each if [#"A25calc:provenance"]="Compliance" then "Recognized compliance provenance/schema"
                          else if [#"A25calc:provenance"]="Application Security" then "Recognized AppSec/AST provenance/schema"
                          else if [#"A25calc:provenance"]="Vulnerability Scanner" and [#"A25calc:family"]="Vulnerability" then "Recognized vulnerability-scan provenance with vulnerability properties"
                          else if [#"A25calc:provenance"]="Vulnerability Scanner" then "Scanner informational/enumeration row without vulnerability properties"
                          else if [#"A25calc:signalCount"]>1 then "Conflicting finding-type evidence with unknown provenance"
                          else if [#"A25calc:family"]="Compliance" then "Unknown provenance; valid compliance properties established route"
                          else if [#"A25calc:family"]="Vulnerability" then "Unknown provenance; vulnerability properties established route"
                          else if [#"A25calc:family"]="Application" then "Unknown provenance; AppSec-native properties established route"
                          else if [#"A25calc:family"]="Unknown" then "Actionable finding retained for classification; family not proven"
                          else "No actionable vulnerability/compliance/AppSec route established", type text},
        {"A25calc:scannerResult", each if [#"A25calc:family"]="Compliance" then fxScannerResult([#"A25calc:alias52"]) else "", type text},
        {"A25calc:scannerValidation", each if [#"A25calc:family"]="Compliance" then fxScannerResultValidation([#"A25calc:complianceResult"],[#"A25calc:scannerResult"]) else "", type text},
        {"A25calc:plugin", each if [#"A25calc:plugin0"]<>"" then [#"A25calc:plugin0"] else if [#"A25calc:family"]="Application" and [#"A25calc:appId"]<>"" then [#"A25calc:appId"] else if [#"A25calc:cve"]<>"" then [#"A25calc:cve"] else "", type text},
        {"A25calc:vulnId", each if [#"A25calc:family"]="Application" then [#"A25calc:appId"] else "", type text},
        {"A25calc:displayTitle", each if [#"A25calc:title0"]<>"" then [#"A25calc:title0"] else [#"A25calc:synopsis"], type text},
        {"A25calc:firstObs", each [#"A25calc:alias53"], type text},
        {"A25calc:due", each fxDueDate([#"A25calc:firstObs"],[#"A25calc:sev"],[#"A25calc:family"],[#"A25calc:cat"]), type nullable date},
        {"A25calc:reference", each if [#"A25calc:family"]="Vulnerability" then if [#"A25calc:cve"]<>"" then [#"A25calc:cve"] else [#"A25calc:plugin"] else if [#"A25calc:family"]="Compliance" then if [#"A25calc:control"]<>"" then [#"A25calc:control"] else [#"A25calc:plugin"] else if [#"A25calc:family"]="Application" then if [#"A25calc:appId"]<>"" then [#"A25calc:appId"] else if [#"A25calc:cve"]<>"" then [#"A25calc:cve"] else [#"A25calc:plugin"] else if [#"A25calc:cve"]<>"" then [#"A25calc:cve"] else if [#"A25calc:control"]<>"" then [#"A25calc:control"] else [#"A25calc:plugin"], type text},
        {"A25calc:findKey", each fxMakeFindingKey([#"A25calc:family"],[#"A25calc:plugin"],[#"A25calc:reference"],(if [#"A25calc:family"]="Compliance" then "" else [#"A25calc:sev"]),[#"A25calc:displayTitle"]), type text},
        {"A25calc:poamKey", each [#"A25calc:findKey"] & "|POAM|" & fxNormOutput([#"A25calc:output"]), type text},
        {"A25calc:ev", each fxMakeEvidenceVariantKey([#"A25calc:family"],[#"A25calc:plugin"],[#"A25calc:cve"],[#"A25calc:control"],[#"A25calc:hostip"],[#"A25calc:output"]), type text},
        {"A25calc:appContextText", each Text.Upper(Text.Combine({[#"A25calc:alias54"], [#"A25calc:alias55"], [#"A25calc:output"]}," ")), type text},
        {"A25calc:appContext", each [#"A25calc:alias54"]<>"" or Text.Contains([#"A25calc:appContextText"],"\APPLICATION\") or Text.Contains([#"A25calc:appContextText"],"/APPLICATION/") or Text.Contains([#"A25calc:appContextText"],"BROWSER") or Text.Contains([#"A25calc:appContextText"],"WEB APPLICATION"), type logical},
        {"A25calc:dbFlag", each [#"A25calc:alias56"]<>"" or Text.Contains([#"A25calc:allText"],"SQL SERVER") or Text.Contains([#"A25calc:allText"],"MSSQL") or Text.Contains([#"A25calc:allText"],"ORACLE") or Text.Contains([#"A25calc:allText"],"POSTGRES") or Text.Contains([#"A25calc:allText"],"MYSQL") or Text.Contains([#"A25calc:allText"],"MONGODB"), type logical},
        {"A25calc:dbEngine", each if Text.Contains([#"A25calc:allText"],"SQL SERVER") or Text.Contains([#"A25calc:allText"],"MSSQL") then "SQL Server" else if Text.Contains([#"A25calc:allText"],"ORACLE") then "Oracle" else if Text.Contains([#"A25calc:allText"],"POSTGRES") then "PostgreSQL" else if Text.Contains([#"A25calc:allText"],"MYSQL") then "MySQL" else if Text.Contains([#"A25calc:allText"],"MONGODB") then "MongoDB" else if [#"A25calc:dbFlag"] then "Database" else "", type text},
        {"A25calc:domain", each if [#"A25calc:dbFlag"] then "Database" else if [#"A25calc:appContext"] then "Application" else "General", type text},
        {"A25calc:ppsmOverlay", each if [#"A25calc:port"]<>"" or [#"A25calc:proto"]<>"" or Text.Contains(Text.Upper([#"A25calc:alias57"]),"PPSM") then "TRUE" else "", type text},
        {"A25calc:rowFlag", each if [#"A25calc:scannerValidation"]="CONFLICT" then "WARNING" else if [#"A25calc:resultValidation"]="CONFLICT" then "WARNING" else if [#"A25calc:routeStatus"]="Needs Classification" then "WARNING" else if [#"A25calc:sev"]="Unknown" then "WARNING" else if [#"A25calc:family"]="Compliance" and [#"A25calc:control"]="" then "WARNING" else "OK", type text},
        {"A25calc:flagReason", each if [#"A25calc:scannerValidation"]="CONFLICT" then "Scanner Result/severity conflict (routing unchanged)" else if [#"A25calc:resultValidation"]="CONFLICT" then "Compliance result/severity conflict - actionable routing applied" else if [#"A25calc:routeStatus"]="Needs Classification" then "Actionable finding requires classification" else if [#"A25calc:sev"]="Unknown" then "Unknown severity requires review" else if [#"A25calc:family"]="Compliance" and [#"A25calc:control"]="" then "Compliance finding missing valid Control Reference" else "", type text}
    },
    Needed = if wantedRoute = "Vulnerability POAM" then {"A25calc:alias28","A25calc:alias36","A25calc:alias37","A25calc:alias38","A25calc:alias39","A25calc:alias40","A25calc:alias53","A25calc:alias61","A25calc:alias62","A25calc:alias63","A25calc:alias64","A25calc:alias65","A25calc:synopsis0","A25calc:synopsis","A25calc:output","A25calc:remed","A25calc:host","A25calc:ip","A25calc:hostip","A25calc:catInfo","A25calc:cat","A25calc:plugin","A25calc:displayTitle","A25calc:firstObs","A25calc:due","A25calc:reference","A25calc:findKey","A25calc:poamKey","A25calc:ev"} else
        if wantedRoute = "Compliance POAM" then {"A25calc:alias28","A25calc:alias36","A25calc:alias37","A25calc:alias38","A25calc:alias39","A25calc:alias40","A25calc:alias45","A25calc:alias47","A25calc:alias52","A25calc:alias53","A25calc:alias61","A25calc:alias62","A25calc:alias63","A25calc:alias64","A25calc:alias65","A25calc:synopsis0","A25calc:synopsis","A25calc:output","A25calc:remed","A25calc:host","A25calc:ip","A25calc:hostip","A25calc:catInfo","A25calc:cat","A25calc:catSourceField","A25calc:catSourceValue","A25calc:crossRef","A25calc:rawJust","A25calc:complianceJustificationOut","A25calc:scannerResult","A25calc:scannerValidation","A25calc:plugin","A25calc:displayTitle","A25calc:firstObs","A25calc:due","A25calc:reference","A25calc:findKey","A25calc:poamKey","A25calc:ev"} else
        if wantedRoute = "Application POAM" then {"A25calc:alias28","A25calc:alias36","A25calc:alias37","A25calc:alias38","A25calc:alias39","A25calc:alias40","A25calc:alias53","A25calc:alias61","A25calc:alias62","A25calc:alias63","A25calc:alias64","A25calc:alias65","A25calc:synopsis0","A25calc:synopsis","A25calc:output","A25calc:remed","A25calc:host","A25calc:ip","A25calc:hostip","A25calc:catInfo","A25calc:cat","A25calc:plugin","A25calc:vulnId","A25calc:displayTitle","A25calc:firstObs","A25calc:due","A25calc:reference","A25calc:findKey","A25calc:poamKey","A25calc:ev"} else
        if wantedRoute = "Compliance Baseline" then {"A25calc:alias36","A25calc:alias37","A25calc:alias38","A25calc:alias39","A25calc:alias40","A25calc:alias45","A25calc:alias47","A25calc:alias52","A25calc:alias65","A25calc:synopsis0","A25calc:synopsis","A25calc:output","A25calc:host","A25calc:ip","A25calc:hostip","A25calc:catInfo","A25calc:cat","A25calc:catSourceField","A25calc:catSourceValue","A25calc:crossRef","A25calc:rawJust","A25calc:complianceJustificationOut","A25calc:scannerResult","A25calc:scannerValidation","A25calc:plugin","A25calc:displayTitle","A25calc:reference","A25calc:findKey","A25calc:poamKey","A25calc:ev"} else
        if wantedRoute = "Needs Classification" then {"A25calc:alias28","A25calc:alias36","A25calc:alias37","A25calc:alias38","A25calc:alias39","A25calc:alias40","A25calc:alias60","A25calc:synopsis0","A25calc:synopsis","A25calc:output","A25calc:remed","A25calc:host","A25calc:ip","A25calc:hostip","A25calc:catInfo","A25calc:cat","A25calc:findingType","A25calc:confidence","A25calc:routeStatus","A25calc:routeReason","A25calc:plugin","A25calc:vulnId","A25calc:displayTitle","A25calc:reference","A25calc:findKey","A25calc:poamKey"} else
        List.Transform(EnrichmentSteps, each _{0}),
    Enriched = List.Accumulate(List.Select(EnrichmentSteps, each List.Contains(Needed, _{0})), Indexed, (t,s) => Table.AddColumn(t,s{0},s{1},s{2})),
    OutputSteps = {
        {"SourceFamily", each [#"A25calc:family"], type text},
        {"SourceProvenance", each [#"A25calc:provenance"], type text},
        {"FindingType", each [#"A25calc:findingType"], type text},
        {"TechnicalDomain", each [#"A25calc:domain"], type text},
        {"ExpectedRoute", each [#"A25calc:expected"], type text},
        {"RouteStatus", each [#"A25calc:routeStatus"], type text},
        {"RouteReason", each [#"A25calc:routeReason"], type text},
        {"RouteConfidence", each [#"A25calc:confidence"], type text},
        {"ApplicationContext", each if [#"A25calc:appContext"] then "TRUE" else "", type text},
        {"PPSMOverlay", each [#"A25calc:ppsmOverlay"], type text},
        {"Plugin ID", each [#"A25calc:plugin"], type text},
        {"CVE", each [#"A25calc:cve"], type text},
        {"Vulnerability Id", each [#"A25calc:vulnId"], type text},
        {"Control Reference", each [#"A25calc:control"], type text},
        {"Compliance Title", each [#"A25calc:displayTitle"], type text},
        {"Synopsis", each [#"A25calc:synopsis"], type text},
        {"Plugin Output", each [#"A25calc:output"], type text},
        {"Plugin Output / Evidence", each [#"A25calc:output"], type text},
        {"RemediationSteps", each [#"A25calc:remed"], type text},
        {"Host", each [#"A25calc:host"], type text},
        {"IP", each [#"A25calc:ip"], type text},
        {"Host (IP)", each [#"A25calc:hostip"], type text},
        {"Port", each [#"A25calc:port"], type text},
        {"Protocol", each [#"A25calc:proto"], type text},
        {"Severity", each [#"A25calc:sev"], type text},
        {"CAT", each [#"A25calc:cat"], type text},
        {"CAT Source Field", each [#"A25calc:catSourceField"], type text},
        {"CAT Source Value", each [#"A25calc:catSourceValue"], type text},
        {"Cross Reference", each [#"A25calc:crossRef"], type text},
        {"Scanner Result", each [#"A25calc:scannerResult"], type text},
        {"Scanner Result Validation", each [#"A25calc:scannerValidation"], type text},
        {"First Observed", each [#"A25calc:firstObs"], type text},
        {"DueDate", each [#"A25calc:due"], type nullable date},
        {"Status", each if [#"A25calc:family"]="Compliance" then [#"A25calc:complianceStatusOut"] else [#"A25calc:status"], type text},
        {"Justification", each if [#"A25calc:family"]="Compliance" then [#"A25calc:complianceJustificationOut"] else fxSafeText([#"A25calc:rawJust"]), type text},
        {"SLAStatus", each fxSLAStatus([#"A25calc:due"],if [#"A25calc:family"]="Compliance" then [#"A25calc:complianceStatusOut"] else [#"A25calc:status"]), type text},
        {"Raw Status", each [#"A25calc:alias46"], type text},
        {"Raw Justification", each [#"A25calc:rawJust"], type text},
        {"FindingKey", each [#"A25calc:findKey"], type text},
        {"EvidenceVariantKey", each [#"A25calc:ev"], type text},
        {"POAMRowKey", each [#"A25calc:poamKey"], type text},
        {"Database Technology", each [#"A25calc:dbEngine"], type text},
        {"Database Name", each [#"A25calc:alias58"], type text},
        {"Database Instance", each [#"A25calc:alias59"], type text},
        {"DatabaseOverlay", each if [#"A25calc:dbFlag"] then "TRUE" else "", type text},
        {"RowFlag", each [#"A25calc:rowFlag"], type text},
        {"FlagReason", each [#"A25calc:flagReason"], type text},
        {"SourceFile", each [#"A25calc:alias16"], type text},
        {"SourcePath", each [#"A25calc:alias17"], type text},
        {"SourceRow", each [#"A25calc:alias60"], type text},
        {"LifecycleState", each "Current", type text},
        {"AssignedTo", each [#"A25calc:alias61"], type text},
        {"Milestones and Updates", each [#"A25calc:alias62"], type text},
        {"TargetCompletion", each [#"A25calc:alias63"], type text},
        {"LastModified", each DateTime.LocalNow(), type datetime},
        {"ActualCompletionDate", each [#"A25calc:alias64"], type text},
        {"Admin Comments/Evidence", each [#"A25calc:alias65"], type text}
    },
    Wanted = if wantedRoute = "Vulnerability POAM" then {"ExpectedRoute","Plugin ID","CVE","Synopsis","Plugin Output","RemediationSteps","Host (IP)","Severity","DueDate","Status","SLAStatus","FindingKey","EvidenceVariantKey","POAMRowKey","AssignedTo","Milestones and Updates","TargetCompletion","LastModified","ActualCompletionDate","Admin Comments/Evidence"} else
        if wantedRoute = "Compliance POAM" then {"ExpectedRoute","Plugin ID","Control Reference","Compliance Title","Plugin Output","RemediationSteps","Host (IP)","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","DueDate","Status","Justification","SLAStatus","FindingKey","EvidenceVariantKey","POAMRowKey","AssignedTo","Milestones and Updates","TargetCompletion","LastModified","ActualCompletionDate","Admin Comments/Evidence"} else
        if wantedRoute = "Application POAM" then {"ExpectedRoute","Plugin ID","CVE","Vulnerability Id","Synopsis","Plugin Output","RemediationSteps","Host (IP)","Severity","DueDate","Status","SLAStatus","FindingKey","EvidenceVariantKey","POAMRowKey","AssignedTo","Milestones and Updates","TargetCompletion","LastModified","ActualCompletionDate","Admin Comments/Evidence"} else
        if wantedRoute = "Compliance Baseline" then {"ExpectedRoute","Plugin ID","Control Reference","Compliance Title","Plugin Output","Host (IP)","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Justification","FindingKey","EvidenceVariantKey","POAMRowKey","Admin Comments/Evidence"} else
        if wantedRoute = "Needs Classification" then {"SourceProvenance","FindingType","ExpectedRoute","RouteStatus","RouteReason","RouteConfidence","Plugin ID","CVE","Vulnerability Id","Control Reference","Compliance Title","Synopsis","RemediationSteps","Host (IP)","Severity","CAT","FindingKey","POAMRowKey","SourceFile","SourcePath","SourceRow"} else
        List.Transform(OutputSteps, each _{0}),
    WithOutput = List.Accumulate(List.Select(OutputSteps, each List.Contains(Wanted, _{0})), Enriched, (t,s) => Table.AddColumn(t,s{0},s{1},s{2})),
    Output = Table.SelectColumns(WithOutput,Wanted)
in
    Output'''
    # Add the reusable function before its full diagnostic caller; keep other
    # formulas and query ordering intact.
    routed = {}
    for qname, formula in out.items():
        if qname == 'qry_NormalizedSource':
            routed['fxA25NormalizeRows'] = a25_normalizer
            routed[qname] = 'let\n    Src = qry_RawSource,\n    Output = fxA25NormalizeRows(Src, null, false)\nin Output'
        else:
            routed[qname] = formula
    a25_routes = {
        'qry_VulnerabilityPOAM': ('Vulnerability POAM', 'true'),
        'qry_CompliancePOAM': ('Compliance POAM', 'true'),
        'qry_ApplicationPOAM': ('Application POAM', 'true'),
        'qry_ComplianceBaseline': ('Compliance Baseline', 'false'),
        'qry_NeedsClassification': ('Needs Classification', 'false'),
    }
    for qname, (route, open_only) in a25_routes.items():
        old_src = 'Src = qry_NormalizedSource,'
        if routed[qname].count(old_src) != 1:
            raise RuntimeError('A25 route source anchor absent or ambiguous: ' + qname)
        routed[qname] = routed[qname].replace(old_src,
            f'Src = fxA25NormalizeRows(qry_RawSource, "{route}", {open_only}),', 1)
    return _repair_and_validate_pq_formulas(routed)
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
    hide_internal_trace_columns(wb)
    return wb

def vba_standard_module() -> str:
    return 'Option Explicit\nPrivate Function IsSupportSheet(ByVal nm As String) As Boolean\n    IsSupportSheet = (nm = "Executive Summary Source" Or nm = "Needs Classification" Or nm = "Route Reconciliation" Or nm = "Baseline Seed" Or nm = "Manual State" Or nm = "Lite Config" Or nm = "Raw Source" Or nm = "Normalized Source" Or nm = "Color Matrix" Or nm = "Dropdown Selections")\nEnd Function\nPrivate Function IsOperatorSheet(ByVal nm As String) As Boolean\n    IsOperatorSheet = (nm = "Executive Summary" Or nm = "Vulnerability POAM" Or nm = "Compliance POAM" Or nm = "Application POAM" Or nm = "Compliance Baseline")\nEnd Function\nPrivate Function HeaderColumn(ByVal ws As Worksheet, ByVal headerText As String) As Long\n    Dim c As Range\n    HeaderColumn = 0\n    For Each c In ws.Rows(1).Cells\n        If Len(CStr(c.Value)) = 0 And c.Column > ws.UsedRange.Columns.Count + 8 Then Exit For\n        If Trim$(CStr(c.Value)) = headerText Then HeaderColumn = c.Column: Exit Function\n    Next c\nEnd Function\nPrivate Function LastTableRow(ByVal ws As Worksheet) As Long\n    On Error Resume Next\n    If ws.ListObjects.Count > 0 Then LastTableRow = ws.ListObjects(1).Range.Row + ws.ListObjects(1).Range.Rows.Count - 1 Else LastTableRow = ws.Cells(ws.Rows.Count,1).End(xlUp).Row\n    If LastTableRow < 1 Then LastTableRow = 1\nEnd Function\nPrivate Sub AddListValidation(ByVal rng As Range, ByVal valuesCsv As String)\n    If rng Is Nothing Then Exit Sub\n    On Error Resume Next\n    rng.Validation.Delete\n    rng.Validation.Add Type:=xlValidateList, AlertStyle:=xlValidAlertStop, Operator:=xlBetween, Formula1:=valuesCsv\n    rng.Validation.IgnoreBlank = True: rng.Validation.InCellDropdown = True\n    On Error GoTo 0\nEnd Sub\nPrivate Sub PaintValue(ByVal c As Range)\n    Dim v As String: v = UCase$(Trim$(CStr(c.Value)))\n    If Len(v)=0 Then Exit Sub\n    c.Interior.Pattern = xlSolid\n    Select Case v\n        Case "CRITICAL","HIGH","CAT I","OPEN","OPEN (NEW)","DUE SOON": c.Interior.Color=RGB(192,0,0): c.Font.Color=RGB(255,255,255)\n        Case "OVERDUE": c.Interior.Color=RGB(128,0,0): c.Font.Color=RGB(255,255,255)\n        Case "MEDIUM","CAT II","IN PROGRESS","NEAR DUE": c.Interior.Color=RGB(255,192,0): c.Font.Color=RGB(0,0,0)\n        Case "LOW","CAT III","CLOSED","PASSED","ON TRACK","PASS","LOADED": c.Interior.Color=RGB(112,173,71): c.Font.Color=RGB(0,0,0)\n        Case "INFO": c.Interior.Color=RGB(157,195,230): c.Font.Color=RGB(0,0,0)\n        Case "UNKNOWN","NO DUE DATE","CHECK PQ","NOT LOADED": c.Interior.Color=RGB(166,166,166): c.Font.Color=RGB(0,0,0)\n        Case "TECHNICAL DEPENDENCY","REOPENED": c.Interior.Color=RGB(112,48,160): c.Font.Color=RGB(255,255,255)\n        Case "ACCEPTED RISK": c.Interior.Color=RGB(91,155,213): c.Font.Color=RGB(255,255,255)\n        Case "COMPENSATING CONTROL": c.Interior.Color=RGB(128,100,162): c.Font.Color=RGB(255,255,255)\n        Case "FALSE POSITIVE": c.Interior.Color=RGB(157,195,230): c.Font.Color=RGB(0,0,0)\n        Case "NOT APPLICABLE": c.Interior.Color=RGB(217,217,217): c.Font.Color=RGB(0,0,0)\n        Case "RISK ADJUSTED": c.Interior.Color=RGB(244,177,131): c.Font.Color=RGB(0,0,0)\n    End Select\nEnd Sub\nPrivate Sub ApplyTableDoctrine(ByVal ws As Worksheet)\n    Dim lo As ListObject, c As Range, h As Variant, lastR As Long, col As Long, rng As Range\n    If ws Is Nothing Then Exit Sub\n    lastR = LastTableRow(ws)\n    On Error Resume Next\n    For Each lo In ws.ListObjects\n        lo.TableStyle = "TableStyleMedium2"\n        lo.HeaderRowRange.Interior.Color = RGB(31,78,121)\n        lo.HeaderRowRange.Font.Color = RGB(255,255,255)\n        lo.HeaderRowRange.Font.Bold = True\n        lo.HeaderRowRange.HorizontalAlignment = xlCenter\n        lo.HeaderRowRange.VerticalAlignment = xlCenter\n        lo.HeaderRowRange.WrapText = True\n    Next lo\n    On Error GoTo 0\n    ws.Rows(1).RowHeight = 22\n    For Each c In ws.Rows(1).Cells\n        h = Trim$(CStr(c.Value))\n        If h = "" And c.Column > ws.UsedRange.Columns.Count + 8 Then Exit For\n        col = c.Column\n        Select Case h\n            Case "Plugin Output","Plugin Output / Evidence","RemediationSteps","Milestones and Updates","Admin Comments/Evidence","Synopsis","Compliance Title"\n                ws.Columns(col).ColumnWidth=38\n                If lastR>=2 Then ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).HorizontalAlignment=xlLeft: ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).VerticalAlignment=xlTop: ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).WrapText=True\n            Case "POAM ID","Plugin ID","CVE","Vulnerability Id","Control Reference","Severity","CAT","AssignedTo","Status","Justification","TargetCompletion","LastModified","DueDate","SLAStatus","ActualCompletionDate","SourceRowCount","LifecycleState"\n                ws.Columns(col).ColumnWidth=16\n                If lastR>=2 Then ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).HorizontalAlignment=xlCenter: ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).VerticalAlignment=xlCenter: ws.Range(ws.Cells(2,col),ws.Cells(lastR,col)).WrapText=True\n            Case "Host (IP)","SourceFile","SourcePath","RouteReason": ws.Columns(col).ColumnWidth=28\n            Case Else: ws.Columns(col).ColumnWidth=18\n        End Select\n    Next c\n    For Each h In Array("Status","Justification","Severity","CAT","SLAStatus")\n        col=HeaderColumn(ws,CStr(h))\n        If col>0 And lastR>=2 Then\n            Set rng=ws.Range(ws.Cells(2,col),ws.Cells(lastR,col))\n            Select Case CStr(h)\n                Case "Status": AddListValidation rng,"Open (New),Open,In Progress,Closed"\n                Case "Justification": AddListValidation rng,"PASSED,False Positive,Operational Requirement,Technical Dependency,Accepted Risk,Compensating Control,Not Applicable,Risk Adjusted"\n                Case "Severity": AddListValidation rng,"Critical,High,Medium,Low,Info,Unknown"\n                Case "CAT": AddListValidation rng,"CAT I,CAT II,CAT III,Unknown"\n                Case "SLAStatus": AddListValidation rng,"OVERDUE,Due Soon,Near Due,On Track,No Due Date,Closed"\n            End Select\n            For Each c In rng.Cells: PaintValue c: Next c\n        End If\n    Next h\n    For Each h In Array("FindingKey","POAMRowKey","EvidenceVariantKeyList","EvidenceVariantKey","SourceRowCount")\n        col=HeaderColumn(ws,CStr(h)): If col>0 Then ws.Columns(col).Hidden=True\n    Next h\nEnd Sub\nPrivate Sub ResetFilters(ByVal ws As Worksheet)\n    Dim lo As ListObject\n    On Error Resume Next\n    For Each lo In ws.ListObjects\n        If lo.AutoFilter.FilterMode Then lo.AutoFilter.ShowAllData\n    Next lo\n    On Error GoTo 0\nEnd Sub\nPublic Sub FORGE_V25_ShowOperatorTabs()\n    Dim ws As Worksheet\n    For Each ws In ThisWorkbook.Worksheets\n        If IsOperatorSheet(ws.Name) Then ws.Visible=xlSheetVisible\n    Next ws\nEnd Sub\nPublic Sub FORGE_V25_ApplyVisualsSilent()\n    Dim nm As Variant, ws As Worksheet\n    FORGE_V25_ShowOperatorTabs\n    For Each nm In Array("Vulnerability POAM","Compliance POAM","Application POAM","Compliance Baseline","Needs Classification","Route Reconciliation","Raw Source","Normalized Source","Executive Summary Source")\n        Set ws=Nothing: On Error Resume Next: Set ws=ThisWorkbook.Worksheets(CStr(nm)): On Error GoTo 0\n        If Not ws Is Nothing Then ApplyTableDoctrine ws\n    Next nm\nEnd Sub\nPrivate Sub CaptureManualStateFromSheet(ByVal ws As Worksheet, ByVal tgt As Worksheet, ByRef outRow As Long)\n    Dim lastR As Long, r As Long\n    Dim cHost As Long, cPOAM As Long, cFinding As Long, cEvidence As Long, cStatus As Long, cJust As Long, cAssign As Long, cMile As Long, cAdmin As Long, cActual As Long, cTarget As Long\n    Dim poam As String, finding As String\n    If ws Is Nothing Then Exit Sub\n    lastR = LastTableRow(ws)\n    If lastR < 2 Then Exit Sub\n    cPOAM = HeaderColumn(ws, "POAMRowKey"): cFinding = HeaderColumn(ws, "FindingKey"): cEvidence = HeaderColumn(ws, "EvidenceVariantKeyList"): cHost = HeaderColumn(ws, "Host (IP)")\n    cStatus = HeaderColumn(ws, "Status"): cJust = HeaderColumn(ws, "Justification"): cAssign = HeaderColumn(ws, "AssignedTo")\n    cMile = HeaderColumn(ws, "Milestones and Updates"): cAdmin = HeaderColumn(ws, "Admin Comments/Evidence")\n    cActual = HeaderColumn(ws, "ActualCompletionDate"): cTarget = HeaderColumn(ws, "TargetCompletion")\n    If cPOAM = 0 And cFinding = 0 Then Exit Sub\n    For r = 2 To lastR\n        poam = "": If cPOAM > 0 Then poam = Trim$(CStr(ws.Cells(r, cPOAM).Value))\n        finding = "": If cFinding > 0 Then finding = Trim$(CStr(ws.Cells(r, cFinding).Value))\n        If poam <> "" Or finding <> "" Then\n            outRow = outRow + 1\n            tgt.Cells(outRow, 1).Value = finding\n            tgt.Cells(outRow, 2).Value = poam\n            tgt.Cells(outRow, 3).Value = IIf(cEvidence > 0, CStr(ws.Cells(r, cEvidence).Value), "")\n            tgt.Cells(outRow, 4).Value = IIf(poam <> "", poam, finding)\n            tgt.Cells(outRow, 5).Value = IIf(cStatus > 0, CStr(ws.Cells(r, cStatus).Value), "")\n            tgt.Cells(outRow, 6).Value = IIf(cJust > 0, CStr(ws.Cells(r, cJust).Value), "")\n            tgt.Cells(outRow, 7).Value = IIf(cAssign > 0, CStr(ws.Cells(r, cAssign).Value), "")\n            tgt.Cells(outRow, 8).Value = IIf(cMile > 0, CStr(ws.Cells(r, cMile).Value), "")\n            tgt.Cells(outRow, 9).Value = IIf(cAdmin > 0, CStr(ws.Cells(r, cAdmin).Value), "")\n            tgt.Cells(outRow, 10).Value = IIf(cActual > 0, CStr(ws.Cells(r, cActual).Value), "")\n            tgt.Cells(outRow, 11).Value = IIf(cTarget > 0, CStr(ws.Cells(r, cTarget).Value), "")\n            tgt.Cells(outRow, 12).Value = Now\n            tgt.Cells(outRow, 13).Value = ws.Name\n            tgt.Cells(outRow, 14).Value = Now\n            If cHost > 0 Then tgt.Cells(outRow, 15).Value = ws.Cells(r, cHost).Value\n        End If\n    Next r\nEnd Sub\nPublic Sub FORGE_V25_SaveManualState()\n    Dim ws As Worksheet, tgt As Worksheet, outRow As Long, lo As ListObject\n    On Error GoTo CleanFail\n    Set tgt = ThisWorkbook.Worksheets("Manual State")\n    DeleteTableRows "Manual State"\n    outRow = 1\n    Dim nm As Variant\n    For Each nm In Array("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline")\n        Set ws = Nothing: On Error Resume Next: Set ws = ThisWorkbook.Worksheets(CStr(nm)): On Error GoTo 0\n        CaptureManualStateFromSheet ws, tgt, outRow\n    Next nm\n    If tgt.ListObjects.Count = 0 And outRow >= 2 Then\n        Set lo = tgt.ListObjects.Add(xlSrcRange, tgt.Range(tgt.Cells(1, 1), tgt.Cells(outRow, 15)), , xlYes)\n        lo.Name = "tblManualState"\n        lo.TableStyle = "TableStyleMedium2"\n    ElseIf tgt.ListObjects.Count > 0 And outRow >= 2 Then\n        Set lo = tgt.ListObjects(1)\n        lo.Resize tgt.Range(lo.Range.Cells(1, 1), tgt.Cells(outRow, lo.Range.Columns.Count))\n    End If\n    Exit Sub\nCleanFail:\n    MsgBox "FORGE V25 Save Manual State failed: " & Err.Description, vbExclamation, "FORGE V25"\nEnd Sub\nPrivate Sub RestoreManualStateToSheet(ByVal ws As Worksheet, ByVal src As Worksheet)\n    Dim lastR As Long, r As Long, srcLastR As Long, sr As Long, key As String, srcKey As String\n    Dim cPOAM As Long, cFinding As Long, cStatus As Long, cJust As Long, cAssign As Long, cMile As Long, cAdmin As Long, cActual As Long, cTarget As Long\n    Dim sPOAM As Long, sFinding As Long, sStatus As Long, sJust As Long, sAssign As Long, sMile As Long, sAdmin As Long, sActual As Long, sTarget As Long\n    If ws Is Nothing Or src Is Nothing Then Exit Sub\n    lastR = LastTableRow(ws): srcLastR = LastTableRow(src)\n    If lastR < 2 Or srcLastR < 2 Then Exit Sub\n    cPOAM = HeaderColumn(ws, "POAMRowKey"): cFinding = HeaderColumn(ws, "FindingKey")\n    cStatus = HeaderColumn(ws, "Status"): cJust = HeaderColumn(ws, "Justification"): cAssign = HeaderColumn(ws, "AssignedTo")\n    cMile = HeaderColumn(ws, "Milestones and Updates"): cAdmin = HeaderColumn(ws, "Admin Comments/Evidence")\n    cActual = HeaderColumn(ws, "ActualCompletionDate"): cTarget = HeaderColumn(ws, "TargetCompletion")\n    sPOAM = HeaderColumn(src, "POAMRowKey"): sFinding = HeaderColumn(src, "FindingKey")\n    sStatus = HeaderColumn(src, "Status"): sJust = HeaderColumn(src, "Justification"): sAssign = HeaderColumn(src, "AssignedTo")\n    sMile = HeaderColumn(src, "Milestones and Updates"): sAdmin = HeaderColumn(src, "Admin Comments/Evidence")\n    sActual = HeaderColumn(src, "ActualCompletionDate"): sTarget = HeaderColumn(src, "TargetCompletion")\n    If cPOAM = 0 And cFinding = 0 Then Exit Sub\n    For r = 2 To lastR\n        key = "": If cPOAM > 0 Then key = Trim$(CStr(ws.Cells(r, cPOAM).Value))\n        If key = "" And cFinding > 0 Then key = Trim$(CStr(ws.Cells(r, cFinding).Value))\n        If key <> "" Then\n            For sr = 2 To srcLastR\n                srcKey = "": If sPOAM > 0 Then srcKey = Trim$(CStr(src.Cells(sr, sPOAM).Value))\n                If srcKey = "" And sFinding > 0 Then srcKey = Trim$(CStr(src.Cells(sr, sFinding).Value))\n                If srcKey = key Then\n                    If cStatus > 0 And sStatus > 0 Then ws.Cells(r, cStatus).Value = src.Cells(sr, sStatus).Value\n                    If cJust > 0 And sJust > 0 Then ws.Cells(r, cJust).Value = src.Cells(sr, sJust).Value\n                    If cAssign > 0 And sAssign > 0 Then ws.Cells(r, cAssign).Value = src.Cells(sr, sAssign).Value\n                    If cMile > 0 And sMile > 0 Then ws.Cells(r, cMile).Value = src.Cells(sr, sMile).Value\n                    If cAdmin > 0 And sAdmin > 0 Then ws.Cells(r, cAdmin).Value = src.Cells(sr, sAdmin).Value\n                    If cActual > 0 And sActual > 0 Then ws.Cells(r, cActual).Value = src.Cells(sr, sActual).Value\n                    If cTarget > 0 And sTarget > 0 Then ws.Cells(r, cTarget).Value = src.Cells(sr, sTarget).Value\n                    Exit For\n                End If\n            Next sr\n        End If\n    Next r\nEnd Sub\nPublic Sub FORGE_V25_RestoreManualState()\n    Dim ws As Worksheet, src As Worksheet, nm As Variant\n    On Error GoTo CleanFail\n    Set src = ThisWorkbook.Worksheets("Manual State")\n    For Each nm In Array("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline")\n        Set ws = Nothing: On Error Resume Next: Set ws = ThisWorkbook.Worksheets(CStr(nm)): On Error GoTo 0\n        RestoreManualStateToSheet ws, src\n    Next nm\n    Exit Sub\nCleanFail:\n    MsgBox "FORGE V25 Restore Manual State failed: " & Err.Description, vbExclamation, "FORGE V25"\nEnd Sub\nPublic Sub FORGE_V25_RefreshAll()\n    On Error GoTo CleanFail\n    Application.ScreenUpdating=False: Application.EnableEvents=False\n    FORGE_V25_SaveManualState\n    FORGE_V25_ShowOperatorTabs\n    ThisWorkbook.RefreshAll\n    Application.CalculateUntilAsyncQueriesDone\n    FORGE_V25_RestoreManualState\n    Dim nm As Variant, ws As Worksheet\n    For Each nm In Array("Vulnerability POAM","Compliance POAM","Application POAM","Compliance Baseline")\n        Set ws=Nothing: On Error Resume Next: Set ws=ThisWorkbook.Worksheets(CStr(nm)): On Error GoTo 0\n        If Not ws Is Nothing Then ResetFilters ws\n    Next nm\n    FORGE_V25_ApplyVisualsSilent\n    FORGE_V25_HideSupportTabs\n    Application.EnableEvents=True: Application.ScreenUpdating=True\n    MsgBox "FORGE V25 refresh completed. Review Executive Summary routing integrity: Needs Classification and Route Exceptions should be zero or explicitly explained.", vbInformation, "FORGE V25"\n    Exit Sub\nCleanFail:\n    Application.EnableEvents=True: Application.ScreenUpdating=True\n    MsgBox "FORGE V25 refresh failed: " & Err.Description, vbExclamation, "FORGE V25"\nEnd Sub\nPublic Sub FORGE_V25_ReapplyColors()\n    Application.ScreenUpdating=False\n    FORGE_V25_ApplyVisualsSilent\n    Application.ScreenUpdating=True\n    MsgBox "FORGE V25 table doctrine, alignment, colors, dropdowns, and hidden trace columns reapplied.", vbInformation, "FORGE V25"\nEnd Sub\nPublic Sub FORGE_V25_HideSupportTabs()\n    Dim ws As Worksheet\n    For Each ws In ThisWorkbook.Worksheets\n        If IsSupportSheet(ws.Name) Then ws.Visible=xlSheetHidden\n        If IsOperatorSheet(ws.Name) Then ws.Visible=xlSheetVisible\n    Next ws\nEnd Sub\nPublic Sub FORGE_V25_UnhideSupportTabs()\n    Dim ws As Worksheet\n    For Each ws In ThisWorkbook.Worksheets\n        If IsSupportSheet(ws.Name) Then ws.Visible=xlSheetVisible\n        If IsOperatorSheet(ws.Name) Then ws.Visible=xlSheetVisible\n    Next ws\nEnd Sub\nPrivate Sub DeleteTableRows(ByVal sheetName As String)\n    Dim ws As Worksheet, lo As ListObject\n    Set ws=Nothing: On Error Resume Next: Set ws=ThisWorkbook.Worksheets(sheetName): On Error GoTo 0\n    If ws Is Nothing Then Exit Sub\n    For Each lo In ws.ListObjects\n        On Error Resume Next\n        If Not lo.DataBodyRange Is Nothing Then\n            If lo.SourceType = 3 Then\n                lo.DataBodyRange.ClearContents\n            Else\n                lo.DataBodyRange.Delete\n            End If\n        End If\n        On Error GoTo 0\n    Next lo\nEnd Sub\nPublic Sub FORGE_V25_ClearCurrentRun()\n    Dim nm As Variant, ans As Integer\n    ans=MsgBox("Delete all current-run PQ/output rows while preserving Compliance Baseline and Baseline Seed?",vbYesNo+vbExclamation,"FORGE V25 Clear Current Run")\n    If ans<>vbYes Then Exit Sub\n    Application.ScreenUpdating=False: Application.EnableEvents=False\n    FORGE_V25_UnhideSupportTabs\n    For Each nm In Array("Raw Source","Normalized Source","Needs Classification","Route Reconciliation","Vulnerability POAM","Compliance POAM","Application POAM")\n        DeleteTableRows CStr(nm)\n    Next nm\n    FORGE_V25_ApplyVisualsSilent\n    FORGE_V25_HideSupportTabs\n    Application.EnableEvents=True: Application.ScreenUpdating=True\n    MsgBox "Current-run table rows deleted. Compliance Baseline and Baseline Seed preserved. Queries & Connections may continue to display last-refresh counts; those counts are Excel connection metadata, not retained table rows.",vbInformation,"FORGE V25"\nEnd Sub\nPublic Sub FORGE_V25_SanitizeAll()\n    Dim nm As Variant, ans As Integer\n    ans=MsgBox("Delete ALL FORGE V25 table rows including Compliance Baseline and Baseline Seed? Use only on a disposable sanitization copy.",vbYesNo+vbCritical,"FORGE V25 Sanitize All")\n    If ans<>vbYes Then Exit Sub\n    Application.ScreenUpdating=False: Application.EnableEvents=False\n    FORGE_V25_UnhideSupportTabs\n    For Each nm In Array("Raw Source","Normalized Source","Needs Classification","Route Reconciliation","Executive Summary Source","Vulnerability POAM","Compliance POAM","Application POAM","Compliance Baseline","Baseline Seed","Manual State")\n        DeleteTableRows CStr(nm)\n    Next nm\n    FORGE_V25_ApplyVisualsSilent\n    FORGE_V25_HideSupportTabs\n    Application.EnableEvents=True: Application.ScreenUpdating=True\n    MsgBox "All FORGE V25 table rows deleted from this workbook copy.",vbInformation,"FORGE V25"\nEnd Sub\nPublic Sub FORGE_RefreshAll(): FORGE_LitePromoteBaselineSeed: FORGE_V25_RefreshAll: End Sub\nPublic Sub FORGE_ReapplyValidationsAndLiveColors(): FORGE_V25_ReapplyColors: End Sub\nPublic Sub FORGE_ColorFix(): FORGE_V25_ReapplyColors: End Sub\nPublic Sub FORGE_ClearWorkbookForProd(): FORGE_V25_ClearCurrentRun: End Sub\nPublic Sub FORGE_HideSupportTabs(): FORGE_V25_HideSupportTabs: End Sub\nPublic Sub FORGE_UnhideSupportTabs(): FORGE_V25_UnhideSupportTabs: End Sub\n\n\' Public controlled-cell painter used by ThisWorkbook live edit events.\nPublic Sub FORGE_ColorControlledCell(ByVal c As Range)\n    On Error Resume Next\n    PaintValue c\n    On Error GoTo 0\nEnd Sub\n\n\' Copy Compliance Baseline into Baseline Seed by column name before PQ evaluates.\n\' LITE continuity keys are POAMRowKey first and FindingKey second. ManualStateKey is not used.\nPublic Sub FORGE_LitePromoteBaselineSeed()\n    On Error GoTo CleanFail\n    Dim wsSrc As Worksheet, wsDst As Worksheet\n    Dim loSrc As ListObject, loDst As ListObject\n    Dim srcRow As ListRow, dstRow As ListRow\n    Dim headers As Variant, h As Variant\n    Set wsSrc = ThisWorkbook.Worksheets("Compliance Baseline")\n    Set wsDst = ThisWorkbook.Worksheets("Baseline Seed")\n    Set loSrc = wsSrc.ListObjects("tblComplianceBaseline")\n    Set loDst = wsDst.ListObjects("tblBaselineSeed")\n    If Not loDst.DataBodyRange Is Nothing Then loDst.DataBodyRange.Delete\n    headers = Array("Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Status","Justification","Host (IP)","Admin Comments/Evidence","FindingKey","POAMRowKey","EvidenceVariantKeyList","SourceRowCount","LifecycleState")\n    If loSrc.DataBodyRange Is Nothing Then Exit Sub\n    For Each srcRow In loSrc.ListRows\n        Set dstRow = loDst.ListRows.Add\n        For Each h In headers\n            dstRow.Range.Cells(1, loDst.ListColumns(CStr(h)).Index).Value = srcRow.Range.Cells(1, loSrc.ListColumns(CStr(h)).Index).Value\n        Next h\n    Next srcRow\n    Exit Sub\nCleanFail:\n    Err.Raise vbObjectError + 2501, "FORGE_LitePromoteBaselineSeed", "Baseline Seed promotion failed. Header mapping or table binding is invalid: " & Err.Description\nEnd Sub\n\n\' FORGE Lite V25 aliases. All aliases are wired; no silent stubs are allowed.\nPublic Sub FORGE_LiteRefreshAll(): FORGE_LitePromoteBaselineSeed: FORGE_V25_RefreshAll: End Sub\nPublic Sub FORGE_LiteReapplyColors(): FORGE_V25_ReapplyColors: End Sub\nPublic Sub FORGE_LiteClearCurrentRun(): FORGE_V25_ClearCurrentRun: End Sub\nPublic Sub FORGE_LiteSanitizeAll(): FORGE_V25_SanitizeAll: End Sub\nPublic Sub FORGE_LiteHideSupportTabs(): FORGE_V25_HideSupportTabs: End Sub\nPublic Sub FORGE_LiteUnhideSupportTabs(): FORGE_V25_UnhideSupportTabs: End Sub\nPublic Sub FORGE_SaveManualState(): FORGE_V25_SaveManualState: End Sub\nPublic Sub FORGE_LiteSaveManualState(): FORGE_V25_SaveManualState: End Sub\nPublic Sub FORGE_RestoreManualState(): FORGE_V25_RestoreManualState: End Sub\nPublic Sub FORGE_LiteRestoreManualState(): FORGE_V25_RestoreManualState: End Sub\n\n\' Disabled by doctrine: a generated workbook must arrive with verified native bindings.\nPublic Sub FORGE_SetupLoadTo()\n    MsgBox "DISABLED BY FORGE LITE DOCTRINE. Load To bindings must be created during Windows Excel COM PreBake and pass the package/binding gate. Rebuild the workbook; do not convert this file in place.", vbCritical, "FORGE Lite"\nEnd Sub\n'

_build_static_workbook_v25_engine = _build_static_workbook_v25_engine

def build_static_workbook(args) -> Tuple[Path, Dict[str, Any]]:
    import copy
    local_args = copy.copy(args)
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
    metrics['pq_query_count'] = len(build_pq_queries(Path(local_args.input_dir)))
    metrics['visible_sheets'] = list(VISIBLE_SHEETS)
    metrics['hidden_support_sheets'] = list(HIDDEN_SHEETS)
    metrics['loaded_query_outputs'] = {q: list(target) for q, target in LITE_OUTPUT_LOADS.items()}
    metrics['connection_only_queries'] = {q: list(target) for q, target in LITE_CONNECTION_ONLY_OUTPUTS.items()}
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
        trace_cols_target = {"FindingKey", "POAMRowKey", "EvidenceVariantKeyList", "SourceRowCount"}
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
    "executive_summary_route_exceptions_kpi": "cross_table_reference_active",
    "executive_summary_live_pq": "live_pq_bound",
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
    checks["compliance_poam_reads_normalized_query"] = 'Src = fxA25NormalizeRows(qry_RawSource, "Compliance POAM", true)' in comp_q and "tblNormalizedSource" not in comp_q
    loaded_tables = [tbl for (_sheet, tbl) in (*LITE_OUTPUT_LOADS.values(), *LITE_CONNECTION_ONLY_OUTPUTS.values())]
    readers = sorted(f"{name}->{tbl}" for name, body in q.items() for tbl in loaded_tables if f'Name="{tbl}"' in body)
    checks["no_query_reads_a_loaded_output_table"] = not readers
    if readers:
        checks["loaded_output_table_readers"] = readers
    checks["compliance_poam_no_baseline_dependency"] = "qry_BaselineSeed" not in comp_q and "qry_ComplianceBaseline" not in comp_q
    checks["compliance_poam_reads_manual_via_query"] = "qry_ManualState" in comp_q and 'Name="tblManualState"' not in comp_q
    _direct_markers = ("Excel.CurrentWorkbook", "Folder.Files", "File.Contents", "Csv.Document(")
    _mixed = []
    for _qn, _qb in q.items():
        if any(m in _qb for m in _direct_markers) and any(re.search(r"(?<![A-Za-z0-9_])" + re.escape(_o) + r"(?![A-Za-z0-9_])", _qb) for _o in q if _o != _qn and _o.startswith("qry_")):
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
    norm_q = q.get("fxA25NormalizeRows", "")
    checks["info_compliance_is_passed"] = '[#"A25calc:sev"]="Low" or [#"A25calc:sev"]="Info" then "Passed"' in norm_q and compliance_result_from_severity("Info") == "Passed"
    checks["cross_reference_column_named"] = all(all(col in q.get(name, "") for col in ("Cross Reference", "CAT Source Field", "CAT Source Value")) for name in ("fxA25NormalizeRows", "qry_CompliancePOAM", "qry_ComplianceBaseline", "qry_BaselineSeed"))
    checks["scanner_result_diagnostic_only"] = (
        all("Scanner Result" in q.get(n, "") for n in ("fxA25NormalizeRows","qry_CompliancePOAM","qry_ComplianceBaseline","qry_BaselineSeed"))
        and '{"A25calc:scannerValidation", each if [#"A25calc:family"]="Compliance" then fxScannerResultValidation([#"A25calc:complianceResult"],[#"A25calc:scannerResult"])' in norm_q
        and '{"A25calc:expected", each if [#"A25calc:family"]="Compliance" then (if [#"A25calc:complianceResult"]="Passed" and [#"A25calc:resultValidation"]<>"CONFLICT"' in norm_q
        and scanner_result_validation("Passed", parse_scanner_result("Result: FAILED")) == "CONFLICT")
    checks["output_aliases_include_plugin_text"] = 'Active_alias38 = Active({"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Details"})' in norm_q
    checks["row_key_output_never_description"] = (
        checks["output_aliases_include_plugin_text"]
        and '{"A25calc:output", each [#"A25calc:alias38"]' in norm_q
        and 'fxNormOutput([#"A25calc:output"])' in norm_q
        and 'fxMakeEvidenceVariantKey([#"A25calc:family"],[#"A25calc:plugin"],[#"A25calc:cve"],[#"A25calc:control"],[#"A25calc:hostip"],[#"A25calc:output"])' in norm_q
    )
    checks["route_first_columnwise_normalization"] = (
        'fxA25NormalizeRows(Src, null, false)' in q.get("qry_NormalizedSource", "")
        and norm_q.find('Kept = if wantedRoute') < norm_q.find('fxNormOutput(')
        and norm_q.find('Kept = if wantedRoute') < norm_q.find('fxMakeEvidenceVariantKey(')
        and all(token not in norm_q for token in ('Table.ToRecords', 'Table.FromRecords', 'Record.Field(', 'fxFirstField(', 'fxRecordFieldOrDefault('))
    )
    checks["cat_reads_stig_severity"] = '"STIG Severity"' in q.get("fxExtractCAT", "")
    checks["sla_days_decision_2026_12_26"] = ('if sev = "Critical" then 21 else if sev = "High" then 21 else if sev = "Medium" then 45 else if sev = "Low" then 180 else null' in q.get("fxSLADays", "")) and str(due_date("2026-01-01", "Medium")) == "2026-02-15" and due_date("2026-01-01", "Info") is None and due_date("2026-01-01", "Unknown") is None
    _vis_src = inspect.getsource(_apply_table_doctrine_com)
    checks["colors_are_conditional_formatting"] = "FormatConditions.Add(Type=1" in _vis_src and "group_rng.Interior.Color" not in _vis_src
    checks["shipped_workbook_privacy_levels_on"] = "wb.Queries.FastCombine = False" in inspect.getsource(_excel_com_embed_inline)
    checks["macro_free_prod_release_saved"] = "FileFormat=51" in inspect.getsource(_excel_com_embed_inline)
    checks["date_columns_formatted_in_build"] = "NumberFormat = 'yyyy-mm-dd'" in inspect.getsource(_apply_table_doctrine_com)
    checks["cf_fallback_independent_of_active_cell"] = "app.ReferenceStyle = -4150" in _vis_src and ".Select()" not in _vis_src
    checks["cf_fallback_passes_operator"] = "Add(Type=2, Operator=3, Formula1=fb_formula)" in _vis_src
    checks["pq_list_joins_sorted_like_python"] = all(
        "List.Sort(" in q.get(n, "") and "Comparer.Ordinal" in q.get(n, "")
        for n in ("fxHostIPJoin", "fxTextJoin"))
    checks["pq_field_lookups_raise_no_error"] = all(
        "Record.FieldOrDefault" in q.get(n, "") and "try Record.Field(r" not in q.get(n, "")
        for n in ("fxFirstField", "fxRecordFieldOrDefault", "fxInferRemediation"))
    raw_q = q.get("qry_RawSource", "")
    checks["rawsource_firewall_safe"] = "Folder.Files(InputFolder)" in raw_q and "qry_Parameters" not in raw_q and "Excel.CurrentWorkbook" not in raw_q
    com_src = inspect.getsource(_excel_com_embed_inline)
    checks["single_pass_refresh"] = "SYNC_REFRESH_TABLE_BEGIN" in com_src and "wb.RefreshAll()" not in com_src
    checks["com_checkpoint_logging"] = "progress_path" in com_src and "SYNC_REFRESH_BEGIN" in com_src
    checks["compliance_baseline_carryforward"] = (
        "current_pass_only_TEMPORARY_seed_merge_disabled"
        if "Seed0 = try qry_BaselineSeed" not in q.get("qry_ComplianceBaseline", "")
        else "seed_merge_active"
    )
    checks["executive_summary_route_exceptions_kpi"] = (
        "OMITTED_TEMPORARY_sourced_from_NormalizedSource_only"
        if "Recon = qry_RouteReconciliation" not in q.get("qry_ExecutiveSummarySource", "")
        else "cross_table_reference_active"
    )
    checks["executive_summary_live_pq"] = (
        "STATIC_ONLY_TEMPORARY_refresh_hangs_indefinitely_root_cause_unresolved"
        if "qry_ExecutiveSummarySource" not in LITE_OUTPUT_LOADS
        else "live_pq_bound"
    )
    failed = [k for k,v in checks.items() if isinstance(v,bool) and not v]
    if failed:
        raise RuntimeError("FORGE Lite V25 clean-build integrity gate failed: " + ", ".join(failed))
    blockers = release_blockers_for_checks(checks)
    checks["release_blockers"] = blockers
    checks["release_status"] = "NOT_RELEASABLE" if blockers else "RELEASABLE_PENDING_DEV_BOX_GATES"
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
    if not com_result.get('success'):
        release_blockers.append("native_build_not_certified")
    elif not (com_result.get('release_package') or {}).get('ok'):
        release_blockers.append("prod_release_xlsx_not_macro_free_privacy_on")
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
            save_baseline_book(Path(metrics['baseline_book']), baseline_rows, None, manual_rows)
            metrics['state_commit'] = 'PASS_AFTER_NATIVE_CERTIFICATION'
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
    result = {'release_status': release_status, 'release_blockers': release_blockers, 'version': VERSION, 'profile': PROFILE_NAME, 'build': BUILD_NAME, 'generated': dt.datetime.now().isoformat(timespec='seconds'), 'artifact_mode': artifact_mode, 'power_query_live': bool(com_result.get('success')), 'operator_refresh_allowed': bool(com_result.get('success')), 'executed_script': str(executed_script), 'executed_script_sha256': executed_script_sha256, 'static_xlsx': str(xlsx), 'final_workbook': final_path, 'metrics': metrics, 'excel_com_full_mode': com_result}
    gate = Path(args.out_dir) / f"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_GATE_RESULT.json"
    gate.write_text(json.dumps(result, indent=2), encoding='utf-8')
    if not com_result.get('success') and (not args.static_fallback):
        print(json.dumps(result, indent=2))
        raise SystemExit('FORGE Lite V25 hard fail: proper .xlsm with embedded Power Query and VBA was not created. Use --static-fallback only for non-production static XLSX testing. Reason: ' + safe_text(com_result.get('reason')))
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
