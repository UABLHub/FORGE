"""a26b: routing correctness and Python/M parity on inputs the mirror corpus never exercises.

Applies to src/forge_lite.py at 4aa396e (A25G). Does not bump VERSION (the orchestrator does).
Usage: python tools/patches/a26b_routing_parity.py src/forge_lite.py

Both lanes, every item (evidence: history/reviews/swarm_2026-12-28/parity_rules.md):
 1. D3: Critical/High with no Plugin ID and no CVE -> Vulnerability POAM, flagged
    "Unclassified - no Plugin ID", severity-based due date. Medium and below stay on Needs
    Classification, which is now a visible sheet. New visible "Flags" column on the three POAMs and
    Needs Classification (both lanes, gate).
 2. H1: one CVE-list normalization (split, upper, de-duplicate, sort, "; "), used for the CVE cell and
    the FindingKey/POAMRowKey reference in both lanes (also fixes M1/M2: no Plugin Output scan, no
    trailing punctuation).
 3. H3: the Python Compliance Baseline groups like M (seed rows first, FindingKey, first non-empty per
    column, sorted split host/evidence lists, summed SourceRowCount): no passing host is lost.
 4. H4/H5: provenance never reads SourcePath; hints match whole words of the column hints and the file
    name; one control-token grammar in both lanes (CCI-, SV-..r.._rule, V-, SRG-, SQLn-xx-nnnn,
    OnnC-, noCCE:, NIST AC-1(2)); provenance reads control fields and Cross References only.
 5. D4: severity words first; a bare number reads on Tenable's 0-4 scale; "None" is Info; flagged.
 6. Header resolution: one canonical alias table; headers are trimmed, whitespace-collapsed and matched
    ignoring ASCII case, once (M: at schema level, before Table.ToRecords). Repeated header copies are
    merged first-non-empty. Python now accepts the aliases M already had (Details, IPv4, Date,
    Port_Number, Transport Protocol, State, Title, synopsis fallbacks).
 7. Key upper-casing is ASCII-only in both lanes (Python upper() turned "ss" into "SS"; .NET Text.Upper
    depends on the machine culture). Cut at 500 / 180 UTF-16 units without splitting a surrogate pair.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
if "a26b:" in s:
    sys.exit("a26b: already applied")


def rep(old, new, count=1, label=""):
    global s
    n = s.count(old)
    if n != count:
        sys.exit(f"a26b: anchor count {n} != {count}: {label or old[:80]!r}")
    s = s.replace(old, new)


def between(start, end, label):
    i = s.find(start)
    j = s.find(end, i + 1)
    if i < 0 or j < 0 or s.count(start) != 1:
        sys.exit(f"a26b: block anchor not found: {label}")
    return i, j


# ---------------------------------------------------------------------------------------------
# Python helper block (inserted before normalize_rows)
# ---------------------------------------------------------------------------------------------
CANON = r'''    'ACAS Plugin ID', 'Action Required', 'Actual Completion Date', 'Actual Value', 'ActualCompletionDate',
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
    'Vulnerability Category', 'Vulnerability Id', 'Vulnerable Package', 'Workaround', 'XCCDF Result','''
BLOCK = r'''# ---------------------------------------------------------------------------------------------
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
@@CANON@@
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
    if not text:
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
    return '; '.join(sorted(found))


_A26B_CVE_TEXT_FIELDS = ('Name', 'Title', 'Finding ID', 'Vulnerability Id', 'Cross References', 'Description')


def _a26b_cve_from_row(rr: Dict[str, Any]) -> str:
    direct = _a26b_cve_list(get_first(rr, 'CVE', 'CVE ID', 'CVE_ID'))
    if direct:
        return direct
    return _a26b_cve_list(' '.join(get_first(rr, n) for n in _A26B_CVE_TEXT_FIELDS))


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
'''.replace("@@CANON@@", CANON)
rep("_normalize_rows_v25_engine = _normalize_rows_v25_engine\n\ndef normalize_rows(",
    "_normalize_rows_v25_engine = _normalize_rows_v25_engine\n\n" + BLOCK + "\n\ndef normalize_rows(", label="normalize_rows")
rep("    prepared: List[Dict[str, Any]] = []\n    inferred: List[str] = []\n    for raw in raw_rows:\n",
    "    # a26b: canonical header names first (the same rename qry_NormalizedSource does at schema level)\n"
    "    raw_rows = [_a26b_canonical_row(r) for r in raw_rows]\n"
    "    prepared: List[Dict[str, Any]] = []\n    inferred: List[str] = []\n    for raw in raw_rows:\n", label="normalize_rows body")

# ---------------------------------------------------------------------------------------------
# 7. norm_output: ASCII-only upper, UTF-16 cut
# ---------------------------------------------------------------------------------------------
rep("def norm_output(s: str) -> str:\n    return re.sub('\\\\s+', ' ', safe_text(s).replace('\\r', ' ').replace('\\n', ' ')).upper()[:500]\n",
    "def norm_output(s: str) -> str:\n"
    "    # a26b: the 29 whitespace characters collapse to one space (a25g); cut at 500 UTF-16 units without\n"
    "    # splitting a surrogate pair (M Text.Start); ASCII-only upper case, culture-free and identical in M.\n"
    "    return _a26b_ascii_upper(_a26b_cut_units(_a26b_collapse_ws(safe_text(s)), 500))\n", label="norm_output")

# ---------------------------------------------------------------------------------------------
# 5. severity
# ---------------------------------------------------------------------------------------------
i, j = between("def normalize_severity(sev: Any, cat: Any='') -> str:", "def normalize_cat(", "normalize_severity")
old_sev = s[i:j]
assert "s == '5'" in old_sev and "s == '1'" in old_sev, "a26b: normalize_severity body changed"
s = s[:i] + '''def normalize_severity(sev: Any, cat: Any='') -> str:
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

''' + s[j:]

# ---------------------------------------------------------------------------------------------
# 6. ingest keeps repeated header copies (Name, Name_1 ...) so both lanes can merge them
# ---------------------------------------------------------------------------------------------
rep("                reader = csv.DictReader(f)\n",
    "                reader = _a26b_dict_reader(f)  # a26b: keeps repeated header copies\n", label="DictReader")

# rc9 base: the aliases M already accepts
rep("        ip = get_first(rr, 'IP', 'IP Address', 'Host IP')\n",
    "        ip = get_first(rr, 'IP', 'IP Address', 'Host IP', 'IPv4')\n", label="rc9 ip")
rep("        first = get_first(rr, 'First Observed', 'First Seen', 'First Discovered', 'Published', 'Scan Date')\n",
    "        first = get_first(rr, 'First Observed', 'First Seen', 'First Discovered', 'Published', 'Scan Date', 'Date')\n", label="rc9 first")
rep("        status = normalize_status(get_first(rr, 'Status', 'Compliance Result', 'Result'))\n",
    "        status = normalize_status(get_first(rr, 'Status', 'Compliance Result', 'Result', 'State'))\n", label="rc9 status")
rep("'Raw Status': get_first(rr, 'Status', 'Compliance Result', 'Result'),",
    "'Raw Status': get_first(rr, 'Status', 'Compliance Result', 'Result', 'State'),", label="rc9 raw status")

# ---------------------------------------------------------------------------------------------
# 4. control grammar + provenance
# ---------------------------------------------------------------------------------------------
i, j = between("def _v25_extract_control(*values: Any) -> str:", "def _v25_row_keys(", "_v25_extract_control")
s = s[:i] + '''def _v25_extract_control(*values: Any) -> str:
    # a26b: one token grammar in both lanes (fxControlFromText); fields in order, best form within a field.
    for value in values:
        found = _a26b_control_from_text(value)
        if found:
            return found
    return ''

''' + s[j:]

i, j = between("def _lite_v25_detect_provenance(row: Dict[str, Any]) -> str:", "_v25_detect_provenance = _lite_v25_detect_provenance", "provenance")
old_prov = s[i:j]
for frag in ("get_first(row, 'SourcePath')", "comp_hints = (", "valid_control = _v25_extract_control("):
    assert frag in old_prov, f"a26b: provenance body changed ({frag})"
s = s[:i] + '''def _lite_v25_detect_provenance(row: Dict[str, Any]) -> str:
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
''' + s[j:]

rep("    if raw and (not _V25_CVE_RE.fullmatch(raw.strip())):\n        return raw\n",
    "    if raw and (not _a26b_ascii_upper(raw).startswith('CVE-')):  # a26b: same test as M appId\n        return raw\n", label="app id")
rep("    title = get_first(row, 'Synopsis', 'Plugin Name', 'Name', 'Title', 'Description', 'Rule Title')\n    actionable =",
    "    title = get_first(row, 'Rule Title', 'STIG Rule Title', 'Control Title', 'Check Title', 'Requirement', 'Plugin Name', 'Synopsis', 'Name', 'Title')  # a26b: M title0\n    actionable =",
    label="classify title")

# ---------------------------------------------------------------------------------------------
# v25 engine row loop: CVE list, plugin, control, severity, D3, aliases, Flags
# ---------------------------------------------------------------------------------------------
rep("        cve = safe_text(row.get('CVE')) or _v25_extract_cve(get_first(rr, 'CVE', 'CVE ID', 'CVE_ID'), get_first(rr, 'Name', 'Title', 'Finding ID', 'Cross References', 'Description'))\n",
    "        cve = _a26b_cve_from_row(rr)  # a26b: normalized CVE list (fxCVEList)\n", label="cve")
rep("'Tenable Plugin ID', 'QID', 'Scanner Finding ID')) or safe_text(row.get('Plugin ID'))\n",
    "'Tenable Plugin ID', 'QID', 'Scanner Finding ID'))  # a26b: M plugin0 (no Finding ID / Name fallback)\n", label="plugin")
rep("'Rule_ID', 'Stigid', 'Vuln_ID'), get_first(rr, 'Cross References', 'CrossReferences', 'CCI Reference', 'References'), get_first(rr, 'Plugin Output'",
    "'Rule_ID', 'Stigid', 'Vuln_ID'), get_first(rr, 'Cross References', 'CrossReferences', 'CCI Reference', 'References', 'Ref', 'Security Control'), get_first(rr, 'Plugin Output'",
    label="control cross refs")
rep("        sev = normalize_severity(get_first(rr, 'Severity', 'Risk', 'Risk Factor'))\n        row['Severity'] = sev\n        cls = _v25_classify_raw(rr, sev, cve, control, plugin, remediation)\n",
    "        sev_raw = get_first(rr, 'Severity', 'Risk', 'Risk Factor')\n        sev = normalize_severity(sev_raw)\n        row['Severity'] = sev\n"
    "        cls = _a26b_unclassified_reroute(_v25_classify_raw(rr, sev, cve, control, plugin, remediation), sev, plugin, cve)\n",
    label="severity/classify")
rep("        row['ApplicationContext'] = 'TRUE' if _v25_application_context(rr) else ''\n",
    "        # a26b: the same aliases and title/synopsis rules as qry_NormalizedSource\n"
    "        output = get_first(rr, 'Plugin Output', 'Plugin Text', 'Evidence', 'Output', 'Finding Details', 'Actual Value', 'Details')\n"
    "        row['Plugin Output'] = output\n"
    "        row['Plugin Output / Evidence'] = output\n"
    "        host = get_first(rr, 'Host', 'Hostname', 'DNS Name', 'Asset', 'NetBIOS Name')\n"
    "        ip = get_first(rr, 'IP', 'IP Address', 'Host IP', 'IPv4')\n"
    "        row['Host'] = host\n"
    "        row['IP'] = ip\n"
    "        row['Host (IP)'] = f'{host} ({ip})' if host and ip else host or ip\n"
    "        row['Port'] = get_first(rr, 'Port', 'Port Number', 'Port_Number')\n"
    "        row['Protocol'] = get_first(rr, 'Protocol', 'Transport', 'Transport Protocol')\n"
    "        title0 = get_first(rr, 'Rule Title', 'STIG Rule Title', 'Control Title', 'Check Title', 'Requirement', 'Plugin Name', 'Synopsis', 'Name', 'Title')\n"
    "        syn0 = get_first(rr, 'Synopsis', 'Plugin Name', 'Description', 'Finding Details', 'Title', 'Name')\n"
    "        desc0 = get_first(rr, 'Description', 'Finding Details')\n"
    "        row['Synopsis'] = desc0 if _a26b_ascii_upper(syn0).startswith('CVE-') and desc0 else syn0\n"
    "        row['Compliance Title'] = title0 or row['Synopsis']\n"
    "        row['ApplicationContext'] = 'TRUE' if _v25_application_context(rr) else ''\n", label="aliases")
rep("        row['PPSMOverlay'] = 'TRUE' if get_first(rr, 'Port', 'Port Number') or get_first(rr, 'Protocol', 'Transport') or 'PPSM' in _v25_provenance_text(rr) else ''\n",
    "        row['PPSMOverlay'] = 'TRUE' if get_first(rr, 'Port', 'Port Number', 'Port_Number') or get_first(rr, 'Protocol', 'Transport', 'Transport Protocol') or 'PPSM' in _a26b_ascii_upper(get_first(rr, 'SourceFile', 'Scan Type', 'Type')) else ''  # a26b: never SourcePath\n",
    label="ppsm")
rep("        title = (row.get('Compliance Title') or row.get('Synopsis') or '')[:180]\n        row['FindingKey'] = '|'.join([safe_text(row.get('SourceFamily')), safe_text(row.get('Plugin ID')), safe_text(reference), (safe_text(sev) if row.get('SourceFamily') != 'Compliance' else ''), safe_text(title)])\n        row['EvidenceVariantKey'] = evidence_key(row)\n        row['POAMRowKey'] = row['FindingKey'] + '|POAM|' + norm_output(row.get('Plugin Output', ''))\n        flags: List[str] = []",
    "        title = _a26b_cut_units(safe_text(row.get('Compliance Title') or row.get('Synopsis') or ''), 180)  # a26b: M Text.Start units\n        row['FindingKey'] = '|'.join([safe_text(row.get('SourceFamily')), safe_text(row.get('Plugin ID')), safe_text(reference), (safe_text(sev) if row.get('SourceFamily') != 'Compliance' else ''), safe_text(title)])\n        row['EvidenceVariantKey'] = evidence_key(row)\n        row['POAMRowKey'] = row['FindingKey'] + '|POAM|' + norm_output(row.get('Plugin Output', ''))\n        flags: List[str] = []",
    label="finding key title")
rep("        row['RowFlag'] = 'WARNING' if flags else 'OK'\n        row['FlagReason'] = '; '.join(flags)\n        out.append(row)\n",
    "        row['RowFlag'] = 'WARNING' if flags else 'OK'\n        row['FlagReason'] = '; '.join(flags)\n"
    "        # a26b: operator-visible Flags (D3 unclassified, D4 severity fallback); same text and order as M\n"
    "        a26b_flags: List[str] = []\n"
    "        if row.get('ExpectedRoute') == 'Vulnerability POAM' and not plugin and not cve:\n"
    "            a26b_flags.append(A26B_UNCLASSIFIED_FLAG)\n"
    "        sev_note = _a26b_severity_note(sev_raw)\n"
    "        if sev_note:\n"
    "            a26b_flags.append(sev_note)\n"
    "        row['Flags'] = '; '.join(a26b_flags)\n"
    "        out.append(row)\n", label="flags")

# aggregate: Flags joined like fxSplitJoin
rep("'EvidenceVariantKeyList': evs, 'SourceRowCount': len(grp), 'LifecycleState': first.get('LifecycleState', '')})\n        out.append(row)\n",
    "'EvidenceVariantKeyList': evs, 'SourceRowCount': len(grp), 'LifecycleState': first.get('LifecycleState', '')})\n"
    "        if 'Flags' in headers:  # a26b\n            row['Flags'] = _a26b_split_join(g.get('Flags') for g in grp)\n"
    "        out.append(row)\n", label="aggregate flags")

# ---------------------------------------------------------------------------------------------
# 3. Compliance Baseline merge = qry_ComplianceBaseline
# ---------------------------------------------------------------------------------------------
i, j = between("def merge_baseline_rows(seed_rows: List[Dict[str, Any]], current_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:",
               "def _distinct_count(", "merge_baseline_rows")
assert "merged[key][h] = row[h]" in s[i:j], "a26b: merge_baseline_rows body changed"
s = s[:i] + '''def merge_baseline_rows(seed_rows: List[Dict[str, Any]], current_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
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
        counts = [n for n in (_a26b_num(r.get('SourceRowCount')) for r in rows) if n is not None]
        row['SourceRowCount'] = sum(counts) if counts else ''
        out.append(row)
    return out

''' + s[j:]

# ---------------------------------------------------------------------------------------------
# Headers, sheets, visuals
# ---------------------------------------------------------------------------------------------
tail = "'Admin Comments/Evidence', 'FindingKey', 'POAMRowKey', 'EvidenceVariantKeyList', 'SourceRowCount']"
for name in ("VULN_HEADERS", "COMP_HEADERS", "APP_HEADERS"):
    i = s.find(f"\n{name} = [")
    j = s.find("\n", i + 1)
    line = s[i:j]
    if i < 0 or line.count(tail) != 1:
        sys.exit(f"a26b: header anchor {name}")
    s = s[:i] + line.replace(tail, tail.replace("'FindingKey'", "'Flags', 'FindingKey'")) + s[j:]
rep("'RowFlag', 'FlagReason', 'SourceFile', 'SourcePath', 'SourceRow', 'LifecycleState']",
    "'RowFlag', 'FlagReason', 'Flags', 'SourceFile', 'SourcePath', 'SourceRow', 'LifecycleState']", label="SOURCE_HEADERS")
rep("'RemediationSteps', 'SourceFile', 'SourcePath', 'SourceRow', 'FindingKey', 'POAMRowKey']",
    "'RemediationSteps', 'SourceFile', 'SourcePath', 'SourceRow', 'Flags', 'FindingKey', 'POAMRowKey']", label="NEEDS_CLASS_HEADERS")
rep("VISIBLE_SHEETS = ['Executive Summary', 'Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline']\n"
    "HIDDEN_SHEETS = ['Executive Summary Source', 'Needs Classification', ",
    "VISIBLE_SHEETS = ['Executive Summary', 'Vulnerability POAM', 'Compliance POAM', 'Application POAM', 'Compliance Baseline', 'Needs Classification']  # a26b (D3): Needs Classification is visible\n"
    "HIDDEN_SHEETS = ['Executive Summary Source', ", label="sheets")
rep('IsSupportSheet = (nm = "Executive Summary Source" Or nm = "Needs Classification" Or nm = "Route Reconciliation"',
    'IsSupportSheet = (nm = "Executive Summary Source" Or nm = "Route Reconciliation"', label="vba support sheet")
rep('_WIDE_COLS = {"Host (IP)", "SourceFile", "SourcePath", "RouteReason"}',
    '_WIDE_COLS = {"Host (IP)", "SourceFile", "SourcePath", "RouteReason", "Flags"}', label="wide cols")

# The Vulnerability Repository is an operator table that M reads by column name: its schema stays as it was.
rep("    clear_and_write_sheet(wb['Vulnerability Repository'], VULN_HEADERS, [], 'tblVulnerabilityRepository')",
    "    clear_and_write_sheet(wb['Vulnerability Repository'], [h for h in VULN_HEADERS if h != 'Flags'], [], 'tblVulnerabilityRepository')  # a26b", label="repo sheet")
rep("    ws2.append(VULN_HEADERS)\n    for r in (vuln_rows or []):\n        ws2.append([r.get(h, '') for h in VULN_HEADERS])",
    "    ws2.append([h for h in VULN_HEADERS if h != 'Flags'])  # a26b: repository schema unchanged\n    for r in (vuln_rows or []):\n        ws2.append([r.get(h, '') for h in VULN_HEADERS if h != 'Flags'])", label="repo book")

# ---------------------------------------------------------------------------------------------
# M lane: _a26b_patch_queries runs last in build_pq_queries
# ---------------------------------------------------------------------------------------------
# RC1 integration (Claude): chained after W1's a26a hook, which runs first.
rep("    out = _a26a_input_safety_queries(out)\n    return _repair_and_validate_pq_formulas(out)\n",
    "    out = _a26a_input_safety_queries(out)\n    out = _a26b_patch_queries(out)\n    return _repair_and_validate_pq_formulas(out)\n", label="build_pq_queries")

# ---------------------------------------------------------------------------------------------
# Integrity gate
# ---------------------------------------------------------------------------------------------
gate_anchor = '    checks["cf_fallback_passes_operator"] = '
rep(gate_anchor, '''    _a26b_norm = q.get("qry_NormalizedSource", "")
    checks["a26b_headers_resolved_once_at_schema_level"] = "HdrCanon = Record.FromList(" in _a26b_norm and _a26b_norm.find("Src = if List.IsEmpty(Singles)") < _a26b_norm.find("Records = Table.ToRecords(Src)") and _a26b_canonical_row({"plugin  output ": "x"}) == {"Plugin Output": "x"}
    checks["a26b_cve_list_both_lanes"] = "cve0 = fxCVEList(" in _a26b_norm and _a26b_cve_list("cve-2021-2222, CVE-2021-1111 (CVE-2021-2222).") == "CVE-2021-1111; CVE-2021-2222"
    checks["a26b_unclassified_high_to_vulnerability_poam"] = "unclassified = List.Contains({\\"Critical\\",\\"High\\"}, sev)" in _a26b_norm and _a26b_unclassified_reroute({"SourceFamily": "Unknown"}, "High", "", "")["ExpectedRoute"] == "Vulnerability POAM"
    checks["a26b_flags_column_both_lanes"] = all("Flags" in hh for hh in (VULN_HEADERS, COMP_HEADERS, APP_HEADERS, NEEDS_CLASS_HEADERS)) and all('"Flags","FindingKey"' in q.get(n, "") for n in ("qry_VulnerabilityPOAM", "qry_CompliancePOAM", "qry_ApplicationPOAM", "qry_NeedsClassification")) and "Flags=flags" in _a26b_norm
    checks["a26b_needs_classification_visible"] = "Needs Classification" in VISIBLE_SHEETS and "Needs Classification" not in HIDDEN_SHEETS
    checks["a26b_severity_tenable_0_4"] = [normalize_severity(x) for x in ("0", "1", "2", "3", "4", "None", "5")] == ["Info", "Low", "Medium", "High", "Critical", "Info", "Unknown"] and 'else if s = "4" then "Critical"' in q.get("fxNormalizeSeverity", "")
    checks["a26b_provenance_never_reads_source_path"] = '"SourcePath"' not in q.get("fxDetectProvenance", "") and "'SourcePath'" not in inspect.getsource(_lite_v25_detect_provenance)
    checks["a26b_control_grammar_both_lanes"] = _v25_extract_control("Microsoft SQL Server 2016-based") == "" and "fxControlFromText" in q.get("fxParseControlReference", "")
    checks["a26b_key_upper_ascii_only"] = norm_output("stra\\u00dfe") == "STRA\\u00dfE" and "fxAsciiUpper(cut)" in q.get("fxNormOutput", "")
    checks["a26b_baseline_hosts_union"] = 'fxSplitJoin(_,"Host (IP)")' in q.get("qry_ComplianceBaseline", "")
''' + gate_anchor, label="gate")

p.write_text(s, encoding="utf-8")
print("a26b applied")
