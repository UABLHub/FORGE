"""a26d (RC1 W4): live Executive Summary from worksheet formulas over the six loaded tables.

Before: the summary was written once by the Python build (tblExecutiveSummarySource values), so
after a prod refresh it was wrong, not blank; its refresh tracker used direct structured
references, which Excel rewrote to #REF! when the native COM build deleted and re-created the
query tables (A22 _PROD.xlsx: C46:C53 = ROWS(#REF!)), so "Overall PQ Health" could never PASS;
and the release check reported executive_summary_live_pq / executive_summary_route_exceptions_kpi.

After: every number is an Excel formula (COUNTIFS / SUMPRODUCT over INDIRECT("tblX[Column]"))
over the six loaded tables (and the operator table tblManualState). No query is added; no query
reads the summary. The Python lane computes the same numbers (BuildValue column in
tblExecutiveSummarySource, metrics.executive_summary in GATE_RESULT). The native build and
tools/dev_workflow_gate.py recalculate (CalculateFull) and compare Excel's values to Python's.
Only the Executive Summary and its hidden registry sheet change; POAM/Baseline cells do not.
Does not bump VERSION. Usage: python tools/patches/a26d_live_exec_summary.py src/forge_lite.py
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
if "def write_live_executive_summary(" in s:
    sys.exit("a26d: already applied")


def sub(old, new, what):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"a26d: anchor count {n} != 1 for {what}")
    s = s.replace(old, new)


BLOCK = r'''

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
            return self.manual_rows
        return list(self.data.get(_ES_TABLE_DATA_KEYS[tbl], []) or [])

    def has(self, tbl: str, cols: Iterable[str]) -> bool:
        have = set(_es_table_columns(tbl))
        return all(c in have for c in cols)

    # --- metric kinds: return (formula_without_equals, python_value)
    def count(self, tbl: str, crits: List[Tuple[str, str]], optional: bool=False) -> Tuple[str, Any]:
        f = es_countifs_formula(tbl, crits)
        if optional:
            ok = self.has(tbl, [c for c, _ in crits])
            return (f'IFERROR({f},0)', _es_python_countifs(self.rows(tbl), crits) if ok else 0)
        if not self.has(tbl, [c for c, _ in crits]):
            raise ValueError(f'Executive Summary: required column missing from {tbl}: {crits}')
        return (f, _es_python_countifs(self.rows(tbl), crits))

    def distinct(self, tbl: str, field: str, crits: List[Tuple[str, str]]) -> Tuple[str, Any]:
        if not self.has(tbl, [field] + [c for c, _ in crits]):
            raise ValueError(f'Executive Summary: required column missing from {tbl}: {field} {crits}')
        return (es_distinct_formula(tbl, field, crits), _es_python_distinct(self.rows(tbl), field, crits))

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
    ws['A3'] = ('LIVE: every number below is a worksheet formula over the loaded tables and recalculates after each '
                'refresh. If numbers look stale, press F9 (Formulas > Calculate Now).')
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
    for need in ('workload.source_rows', 'routing.needs_classification', 'routing.route_exceptions', 'workload.application_poam_rows',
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
        if re.search(r'\btbl[A-Za-z0-9_]+\[', re.sub(r'INDIRECT\("[^"]*"\)', 'INDIRECT()', cell)):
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
    actual, mismatches = {}, []
    for key, spec in expected.items():
        try:
            v = ws.Range(spec['cell']).Value
        except Exception as exc:
            v = f'READ ERROR {exc}'
        if isinstance(v, int) and v in _XL_ERROR_CODES:
            v = _XL_ERROR_CODES[v]
        actual[key] = v
        if not es_values_match(spec['value'], v):
            mismatches.append({'metric': key, 'cell': spec['cell'], 'python': spec['value'], 'excel': v})
    return {'calculation_state': int(app.CalculationState), 'compared': len(expected), 'mismatches': mismatches, 'actual': actual}

'''

# 1. the live summary block, just before create_base_workbook()
anchor = "_create_base_workbook_v25_engine = _create_base_workbook_v25_engine\n\ndef create_base_workbook("
sub(anchor, "_create_base_workbook_v25_engine = _create_base_workbook_v25_engine\n" + BLOCK + "\n\ndef create_base_workbook(", "block")

# 2. create_base_workbook() writes the live summary last (replaces the static layout)
sub("    hide_internal_trace_columns(wb)\n    return wb\n\ndef vba_standard_module",
    "    write_live_executive_summary(wb, data, manifest, manual, run_id, environment)  # a26d\n"
    "    hide_internal_trace_columns(wb)\n    return wb\n\ndef vba_standard_module", "create_base_workbook")

# 3. the Python numbers go to GATE_RESULT (and are already in the PYTHON_REFERENCE registry)
sub("    metrics['connection_only_queries'] = {q: list(target) for q, target in LITE_CONNECTION_ONLY_OUTPUTS.items()}\n    return (xlsx, metrics)",
    "    metrics['connection_only_queries'] = {q: list(target) for q, target in LITE_CONNECTION_ONLY_OUTPUTS.items()}\n"
    "    _es_registry = read_executive_summary_registry(xlsx)  # a26d\n"
    "    metrics['executive_summary'] = {k: v['value'] for k, v in _es_registry.items()}\n"
    "    metrics['executive_summary_cells'] = {k: v['cell'] for k, v in _es_registry.items()}\n"
    "    return (xlsx, metrics)", "build_static_workbook metrics")

# 4. release contract: a formula-based live summary and a live route-exceptions KPI
sub('    "executive_summary_route_exceptions_kpi": "cross_table_reference_active",\n    "executive_summary_live_pq": "live_pq_bound",\n',
    '    "executive_summary_route_exceptions_kpi": "live_formula_needs_classification_plus_unclassified",\n'
    '    "executive_summary_live_pq": "live_worksheet_formulas_over_loaded_tables",\n', "release gap contract")
old_checks = ('    checks["executive_summary_route_exceptions_kpi"] = (\n        "OMITTED_TEMPORARY_sourced_from_NormalizedSource_only"\n'
              '        if "Recon = qry_RouteReconciliation" not in q.get("qry_ExecutiveSummarySource", "")\n        else "cross_table_reference_active"\n    )\n'
              '    checks["executive_summary_live_pq"] = (\n        "STATIC_ONLY_TEMPORARY_refresh_hangs_indefinitely_root_cause_unresolved"\n'
              '        if "qry_ExecutiveSummarySource" not in LITE_OUTPUT_LOADS\n        else "live_pq_bound"\n    )\n')
new_checks = ('    # a26d: build a summary on empty tables and check its formula contract (behaviour, not text).\n'
              '    _es_wb = create_base_workbook({k: [] for k in ("Source Pivot", "Vulnerability POAM", "Compliance POAM", "Application POAM",\n'
              '                                                 "Compliance Baseline", "Needs Classification", "Route Reconciliation")},\n'
              '                                  [], [], "INTEGRITY", "TEST", "", "", [])\n'
              '    _es_problems = es_validate_live_summary(_es_wb)\n'
              '    checks["executive_summary_formula_problems"] = _es_problems\n'
              '    checks["executive_summary_live_formulas_valid"] = not _es_problems\n'
              '    checks["no_loaded_query_added_for_summary"] = len(LITE_OUTPUT_LOADS) == 6 and "qry_ExecutiveSummarySource" not in LITE_OUTPUT_LOADS\n'
              '    checks["executive_summary_live_pq"] = (\n'
              '        "live_worksheet_formulas_over_loaded_tables" if not _es_problems else "FORMULA_CONTRACT_FAILED")\n'
              '    checks["executive_summary_route_exceptions_kpi"] = (\n'
              '        "live_formula_needs_classification_plus_unclassified"\n'
              '        if not any("route exceptions" in x or "routing." in x for x in _es_problems) else "ROUTE_EXCEPTIONS_KPI_MISSING")\n'
              '    _es_src = inspect.getsource(_excel_com_embed_inline)\n'
              '    checks["native_build_checks_live_summary_values"] = "es_check_live_values_com(wb, es_expected)" in _es_src\n')
sub(old_checks, new_checks, "integrity checks")

# 5. native build: recalculate fully and compare the live summary with Python before saving
sub("        mark('WORKBOOK_OPEN_BEGIN', workbook=str(xlsx_path))\n",
    "        try:  # a26d: Python numbers for the live Executive Summary, read before Excel opens the file\n"
    "            es_expected = read_executive_summary_registry(xlsx_path)\n"
    "        except Exception as exc:\n"
    "            es_expected = {}\n"
    "            result['executive_summary_live_check'] = {'error': 'registry unreadable: ' + str(exc)[:200]}\n"
    "        mark('WORKBOOK_OPEN_BEGIN', workbook=str(xlsx_path))\n", "COM registry read")
sub("        xlsm_path = xlsx_path.with_suffix('.xlsm')\n        mark('SAVE_AS_XLSM_BEGIN', xlsm=str(xlsm_path))\n",
    "        try:  # a26d: calculation automatic + CalculateFull, then Excel's values vs Python's\n"
    "            mark('EXEC_SUMMARY_LIVE_CHECK_BEGIN', metrics=len(es_expected))\n"
    "            es_check = es_check_live_values_com(wb, es_expected)\n"
    "            es_check['actual'] = {k: (v if isinstance(v, (int, float, str, type(None))) else str(v)) for k, v in es_check['actual'].items()}\n"
    "            result['executive_summary_live_check'] = es_check\n"
    "            mark('EXEC_SUMMARY_LIVE_CHECK_DONE', compared=es_check['compared'], mismatches=len(es_check['mismatches']))\n"
    "        except Exception as exc:\n"
    "            result['executive_summary_live_check'] = {'error': str(exc)[:300]}\n"
    "            mark('EXEC_SUMMARY_LIVE_CHECK_FAILED', error=str(exc)[:200])\n"
    "        xlsm_path = xlsx_path.with_suffix('.xlsm')\n        mark('SAVE_AS_XLSM_BEGIN', xlsm=str(xlsm_path))\n", "COM live check")

# 6. a native build whose live summary disagrees with Python (or was not checked) is not releasable
sub('    release_blockers = sorted(set(release_blockers))\n    release_status = "NOT_RELEASABLE" if release_blockers else "RELEASABLE_PENDING_DEV_BOX_GATES"\n',
    '    if com_result.get(\'success\'):  # a26d\n'
    '        _es_live = com_result.get("executive_summary_live_check") or {}\n'
    '        if not _es_live.get("compared"):\n'
    '            release_blockers.append("executive_summary_live_check_missing")\n'
    '        elif _es_live.get("mismatches"):\n'
    '            release_blockers.append("executive_summary_live_values_differ_from_python")\n'
    '    release_blockers = sorted(set(release_blockers))\n    release_status = "NOT_RELEASABLE" if release_blockers else "RELEASABLE_PENDING_DEV_BOX_GATES"\n', "main release blockers")

p.write_text(s, encoding="utf-8")
print("a26d applied")
