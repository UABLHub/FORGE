"""a26a: input safety in both lanes. No export may lose or corrupt data without a visible warning.

Swarm review 2026-12-28 (adversarial.md D1, D2, D3, D6, D7, D8, D9 and the Tier 1 folder findings).
One rule per file, decided from its first bytes and lines, identical in Python and Power Query:

1. Encoding: UTF-8 BOM (EF BB BF) -> UTF-8; FF FE -> UTF-16 LE; FE FF -> UTF-16 BE; no BOM with a NUL
   as byte 2 (byte 1 not NUL) -> UTF-16 LE, NUL as byte 1 (byte 2 not NUL) -> UTF-16 BE; otherwise
   UTF-8, and if that decode holds U+FFFD the whole file is decoded again as Windows-1252.
2. Control characters: every C0 control other than TAB/LF/CR, plus U+FFFE/U+FFFF (XML-illegal, so
   openpyxl crashed and Excel would repair), is replaced by one space in the decoded file text,
   before CSV parsing. Keys therefore stay identical across lanes (both compute them from the
   same cleaned text). \\x0b, \\x0c and \\x1c-\\x1f were already whitespace in POAMRowKey, so keys
   only change for rows holding NUL/\\x01-\\x08/\\x0e-\\x1b (those rows crashed Python before).
3. Header row: the first of the first 30 lines whose comma-separated cells hold at least 2 known
   header names (HEADER_PROBE, trimmed, quotes and repeated spaces removed, ASCII only,
   case-insensitive). Line 1 wins whenever it qualifies, so a normal export is untouched.
   Preamble lines above the header are skipped. No qualifying line -> line 1, flagged NOHEADER.
4. Raw Source ImportStatus is "Imported" for a plain UTF-8 file with its header on line 1;
   otherwise "Imported_" + tokens (CP1252 | UTF16LE | UTF16BE, HEADERLINE<n>, NOHEADER).
5. Excel's 32,767-character cell limit: list cells (Host (IP), EvidenceVariantKeyList, every
   fxTextJoin list) keep whole sorted entries and end with "; ... (+N more)"; Plugin Output keeps
   the head and ends with " ... (+N more characters)". Lengths are UTF-16 units in both lanes.
6. Python writer: every cell is XML-safe, never over the limit, and text starting with "=" is
   written as a string (never a live formula). Power Query loads values through a QueryTable,
   never formulas.
7. GATE_RESULT metrics: import_errors (release blocker source_import_errors), no_source_rows
   (release blocker), re-decoded files, skipped preambles, files with no recognized header, rows
   repeated across byte-different files, stale files (newest Last Observed more than 30 days
   older than the newest file's), and how many written cells the writer had to repair.
   Flags only: SourceRowCount and routing do not change.
Python csv field limit raised so a Plugin Text over 131,072 characters no longer drops its file.

Usage: python tools/patches/a26a_input_safety.py src/forge_lite.py
Does not bump VERSION (the orchestrator does).
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

if "a26a: input safety" in s:
    sys.exit("a26a: already applied")


def replace_once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"a26a: anchor '{label}' found {n} times, expected 1")
    s = s.replace(old, new)


HELPERS = r'''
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
    'CONTROL REFERENCE', 'EVIDENCE', 'FINDING DETAILS', 'ACTUAL VALUE')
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

'''

replace_once("def load_source_rows(input_dir: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:\n",
             HELPERS + "def load_source_rows(input_dir: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:\n",
             "load_source_rows def")
replace_once("    rows: List[Dict[str, Any]] = []\n    manifest: List[Dict[str, Any]] = []\n    # Folder.Files is recursive.",
             "    rows: List[Dict[str, Any]] = []\n    manifest: List[Dict[str, Any]] = []\n"
             "    _a26a_set_csv_field_limit()\n    seen_row_signatures: Dict[str, str] = {}\n    # Folder.Files is recursive.",
             "load_source_rows start")
replace_once("        count = 0\n        status = 'Imported'\n        err = ''\n        try:\n            content_bytes = p.read_bytes()\n",
             "        count = 0\n        status = 'Imported'\n        err = ''\n        info: Dict[str, Any] = {}\n        try:\n            content_bytes = p.read_bytes()\n",
             "load_source_rows loop")
replace_once("            with io.StringIO(content_bytes.decode('utf-8-sig', errors='replace'), newline='') as f:\n",
             "            # a26a: one decision per file (encoding, control characters, header line), as in qry_RawSource.\n"
             "            decoded = decode_source_bytes(content_bytes)\n"
             "            info = {k: v for k, v in decoded.items() if k != 'text'}\n"
             "            with io.StringIO(decoded['text'], newline='') as f:\n",
             "decode")
replace_once("            rows.extend(file_rows)\n            if overlap_pct >= 60.0:",
             "            rows.extend(file_rows)\n            info.update(_a26a_overlap_and_age(file_rows, str(p), seen_row_signatures))\n            if overlap_pct >= 60.0:",
             "overlap")
replace_once("        manifest.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': status, 'Rows': count, 'ImportError': err})\n",
             "        manifest.append({'SourceFile': p.name, 'SourcePath': str(p.parent), 'ImportStatus': status, 'Rows': count, 'ImportError': err, **info})\n",
             "manifest append")
replace_once("        manifest.append({'SourceFile': 'No input files', 'SourcePath': str(input_dir), 'ImportStatus': 'SKIPPED', 'Rows': 0, 'ImportError': 'No CSV/TXT files found'})\n    return (rows, manifest)\n",
             "        manifest.append({'SourceFile': 'No input files', 'SourcePath': str(input_dir), 'ImportStatus': 'SKIPPED', 'Rows': 0, 'ImportError': 'No CSV/TXT files found'})\n"
             "    _A26A_STATE['manifest'] = manifest\n    return (rows, manifest)\n",
             "load_source_rows return")
# Host / evidence lists: same cap as fxJoinCapped.
replace_once("        hosts = '; '.join(sorted(set((safe_text(g.get('Host (IP)')) for g in grp if safe_text(g.get('Host (IP)'))))))\n"
             "        evs = '; '.join(sorted(set((g.get('EvidenceVariantKey', '') for g in grp if g.get('EvidenceVariantKey')))))\n",
             "        hosts = join_capped(sorted(set((safe_text(g.get('Host (IP)')) for g in grp if safe_text(g.get('Host (IP)'))))))\n"
             "        evs = join_capped(sorted(set((g.get('EvidenceVariantKey', '') for g in grp if g.get('EvidenceVariantKey')))))\n",
             "aggregate joins")
# Writer: XML-safe, within the limit, never a formula.
replace_once("    for row in rows:\n        ws.append([row.get(h, '') for h in headers])\n",
             "    for row in rows:\n        _a26a_safe_append(ws, [row.get(h, '') for h in headers])\n",
             "clear_and_write_sheet append")
replace_once("    for r in rows:\n        ws.append([r.get(h, '') for h in BASELINE_HEADERS])\n",
             "    for r in rows:\n        _a26a_safe_append(ws, [r.get(h, '') for h in BASELINE_HEADERS])\n",
             "save_baseline_book append")
# Plugin Output display: same cap as fxCapText (keys were computed from the full text).
replace_once("            row['RemediationSteps'] = rem\n    return rows\n",
             "            row['RemediationSteps'] = rem\n"
             "    for row in rows:  # a26a: Excel cell limit, visible marker (keys already use the full text)\n"
             "        for field in ('Plugin Output', 'Plugin Output / Evidence'):\n"
             "            if isinstance(row.get(field), str):\n"
             "                row[field] = cap_text(row[field])\n"
             "    return rows\n",
             "normalize_rows cap")
replace_once("    out.pop('qry_SourcePivot', None)\n    return _repair_and_validate_pq_formulas(out)",
             "    out.pop('qry_SourcePivot', None)\n    out = _a26a_input_safety_queries(out)\n    return _repair_and_validate_pq_formulas(out)",
             "build_pq_queries return")
replace_once("def build_static_workbook(args) -> Tuple[Path, Dict[str, Any]]:\n    import copy\n    local_args = copy.copy(args)\n",
             "def build_static_workbook(args) -> Tuple[Path, Dict[str, Any]]:\n    import copy\n    local_args = copy.copy(args)\n"
             "    _A26A_STATE['manifest'] = []\n    _A26A_STATE['write'] = {}\n",
             "build_static_workbook start")
replace_once("    metrics['profile'] = PROFILE_NAME\n    metrics['baseline_book'] = str(local_args.baseline_book)\n",
             "    metrics['profile'] = PROFILE_NAME\n    metrics['baseline_book'] = str(local_args.baseline_book)\n"
             "    metrics['input_safety'] = input_safety_report(_A26A_STATE.get('manifest') or [], int(metrics.get('source_rows') or 0))\n"
             "    metrics['import_errors'] = metrics['input_safety']['import_errors']\n"
             "    metrics['import_error_count'] = len(metrics['import_errors'])\n",
             "build_static_workbook metrics")
replace_once("    release_blockers = list(integrity[\"release_blockers\"])\n",
             "    release_blockers = list(integrity[\"release_blockers\"])\n"
             "    release_blockers += list((metrics.get('input_safety') or {}).get('release_blockers', []))  # a26a\n",
             "main release blockers")
gate_anchor = '    checks["rawsource_firewall_safe"] = '
start = s.find(gate_anchor)
if start < 0 or s.count(gate_anchor) != 1:
    sys.exit("a26a: integrity-gate anchor not found exactly once")
end = s.index("\n", start) + 1
s = (s[:end]
     + '    checks["pq_input_decoded_once_per_file"] = all(t in raw_q for t in ("A26aDecode = (content as binary)", "Character.FromNumber(65533)", "Text.FromBinary(body, 1252)", "A26aProbe = {", "each importStatus")) and "Encoding=65001" not in raw_q\n'
     + '    checks["pq_list_cells_capped_at_excel_limit"] = all("fxJoinCapped(List.Sort(" in q.get(n, "") for n in ("fxHostIPJoin", "fxTextJoin")) and "fxCapText(output)" in q.get("qry_NormalizedSource", "")\n'
     + s[end:])
p.write_text(s, encoding="utf-8")
print("a26a applied")
