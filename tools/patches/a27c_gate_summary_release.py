"""a27c (RC2 track F3): Executive Summary correctness, build provenance, deferred companion commit.

Applies to src/forge_lite.py at 747336c (RC1 = A25G + a26a..a26e). Anchor-checked; refuses a second run.
Does not bump VERSION (the orchestrator sets 'V25.1 LITE A27C').

1. Executive Summary distinct counts (R4 F2, ChatGPT M12). The six SUMPRODUCT(1/COUNTIFS(INDIRECT…))
   cells were volatile (INDIRECT), quadratic, and wrong under COUNTIF semantics: wildcards (A* vs AB
   gave 1.5, ~* gave #DIV/0!), numeric coercion ("1.1" = "1.10", "01" = "1") and operator prefixes
   ("<5"). They are replaced by an exact, non-volatile formula with DIRECT structured references:
       SUMPRODUCT(cond * (MATCH(enc(ck), enc(ck), 0) = position))
   ck is the key (first 120 characters) on qualifying rows and a unique CHAR(1)&ROW() token elsewhere;
   enc() rewrites ~ * ? to CHAR(2)-escapes in BOTH the lookup value and the lookup array, so MATCH never
   sees a wildcard and needs no wildcard support. MATCH compares text to text (no numeric coercion),
   case-insensitively. Business rule (both lanes): number of distinct non-blank values among the
   qualifying rows, compared case-insensitively on their first 120 characters.
   Direct references turn into #REF! when the native build re-creates the tables, so the build reads
   the formulas from the static workbook before Excel opens it and re-applies them after the loads,
   exactly like a26c's Manual State formulas. The ~80 COUNTIFS(INDIRECT) cells stay (measured cheap).
2. Fail closed on inputs: the summary's Flags/ClosureCheck/MatchStatus counts no longer wrap IFERROR(…,0)
   and the build raises if a column is missing. tblManualState's columns include the formula columns
   (MatchKey, MatchStatus): before, the Python lane never counted MatchStatus (always 0).
3. New cards: Manual State "Conflict – not applied" and "Still detected – ID changed" (F1/D5) with an
   ACTION line, and files imported without a recognised header (ImportStatus "Imported*NOHEADER*").
4. A summary value that is an Excel error never "matches", even if Python expected the same error.
5. Provenance in *_GATE_RESULT.json: candidate commit (+dirty flag), generator SHA-256 as checked out
   and with line endings normalised to LF, run ID, build ID, input manifest fingerprint, Python
   reference and _PROD.xlsx SHA-256. The Dev workflow gate verifies all of them.
6. The Dev companion (baseline book) is no longer replaced by the build: the build writes
   <companion>.PENDING_WORKFLOW_GATE.xlsx and the workflow gate promotes it only on PASS.
Usage: python tools/patches/a27c_gate_summary_release.py src/forge_lite.py
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
if "a27c:" in s:
    sys.exit("a27c: already applied")

EDITS = [
    # 2. Manual State columns include the live formula columns, so MatchStatus metrics are counted.
    ("    if tbl == 'tblRawSource':\n        return list(_ES_RAW_SOURCE_COLUMNS)\n    return list(globals()[_ES_TABLE_HEADER_LISTS[tbl]])\n",
     "    if tbl == 'tblRawSource':\n        return list(_ES_RAW_SOURCE_COLUMNS)\n"
     "    if tbl == 'tblManualState':  # a27c: MatchKey/MatchStatus are formula columns of the operator table\n"
     "        return list(MANUAL_STATE_HEADERS) + [h for h in globals().get('A26C_MANUAL_FORMULA_HEADERS', []) if h not in MANUAL_STATE_HEADERS]\n"
     "    return list(globals()[_ES_TABLE_HEADER_LISTS[tbl]])\n"),
    # 2. "optional" inputs are integrated now: a missing column must fail, never read as 0.
    ("        f = es_countifs_formula(tbl, crits)\n        if optional:\n            ok = self.has(tbl, [c for c, _ in crits])\n"
     "            return (f'IFERROR({f},0)', _es_python_countifs(self.rows(tbl), crits) if ok else 0)\n",
     "        f = es_countifs_formula(tbl, crits)\n"
     "        # a27c: no optional inputs any more; a missing column raises here and never reads as 0.\n"),
    # 1. exact, non-volatile distinct counts.
    ("        return (es_distinct_formula(tbl, field, crits), _es_python_distinct(self.rows(tbl), field, crits))\n",
     "        # a27c: exact MATCH-based distinct count with direct references (re-applied after the native loads).\n"
     "        return (a27c_distinct_formula(tbl, field, crits), a27c_python_distinct(self.rows(tbl), field, crits))\n"),
    # 3. new cards, after the Closures and Data Quality block.
    ("        ws.cell(r, 10).value = basis\n\n    # ---- the four charts\n",
     "        ws.cell(r, 10).value = basis\n"
     "    a27c_add_summary_cards(ws, b, ctx)  # a27c: Manual State conflicts / ID changed, NOHEADER files\n\n"
     "    # ---- the four charts\n"),
    # 1. the structural validator accepts direct references only in the a27c distinct cells.
    ("        if re.search(r'\\btbl[A-Za-z0-9_]+\\[', re.sub(r'INDIRECT\\(\"[^\"]*\"\\)', 'INDIRECT()', cell)):\n",
     "        problems.extend(a27c_validate_direct_metric(r['MetricKey'], cell))  # a27c\n"
     "        if r['MetricKey'] not in A27C_DIRECT_METRIC_KEYS and re.search(r'\\btbl[A-Za-z0-9_]+\\[', re.sub(r'INDIRECT\\(\"[^\"]*\"\\)', 'INDIRECT()', cell)):\n"),
    ("    for need in ('workload.source_rows', 'routing.needs_classification', 'routing.route_exceptions', 'workload.application_poam_rows',\n",
     "    for need in (*A27C_DIRECT_METRIC_KEYS, *A27C_CARD_KEYS,  # a27c\n"
     "                 'workload.source_rows', 'routing.needs_classification', 'routing.route_exceptions', 'workload.application_poam_rows',\n"),
    # 4. an Excel error is never a match.
    ("    if isinstance(actual, int) and actual in _XL_ERROR_CODES:\n        actual = _XL_ERROR_CODES[actual]\n"
     "    if isinstance(expected, (int, float)) and not isinstance(expected, bool):\n",
     "    if isinstance(actual, int) and actual in _XL_ERROR_CODES:\n        actual = _XL_ERROR_CODES[actual]\n"
     "    if a27c_is_excel_error(actual) or a27c_is_excel_error(expected):  # a27c: an error is never correct\n"
     "        return False\n"
     "    if isinstance(expected, (int, float)) and not isinstance(expected, bool):\n"),
    # 1. COM: read the direct formulas before Excel opens the file, re-apply them after the loads.
    ("            es_expected = read_executive_summary_registry(xlsx_path)\n",
     "            es_expected = read_executive_summary_registry(xlsx_path)\n"
     "            a27c_direct_formulas = a27c_read_direct_summary_formulas(xlsx_path)  # a27c\n"),
    ("            es_expected = {}\n            result['executive_summary_live_check'] = {'error': 'registry unreadable: ' + str(exc)[:200]}\n",
     "            es_expected = {}\n            a27c_direct_formulas = {}\n"
     "            result['executive_summary_live_check'] = {'error': 'registry unreadable: ' + str(exc)[:200]}\n"),
    ("        _a26c_post_load_formulas_com(wb, mark)\n",
     "        _a26c_post_load_formulas_com(wb, mark)\n"
     "        _a27c_post_load_summary_formulas_com(wb, a27c_direct_formulas, mark)  # a27c\n"),
    # 6. defer the companion until the Dev workflow gate passes.
    ("            save_baseline_book(Path(metrics['baseline_book']), baseline_rows, None, manual_rows)\n"
     "            metrics['state_commit'] = 'PASS_AFTER_NATIVE_CERTIFICATION'\n",
     "            # a27c: never replace the companion before the Dev workflow gate passes; the gate promotes it.\n"
     "            pending = a27c_pending_companion_path(Path(metrics['baseline_book']))\n"
     "            save_baseline_book(pending, baseline_rows, None, manual_rows)\n"
     "            metrics['state_commit'] = 'PENDING_WORKFLOW_GATE'\n"
     "            metrics['state_commit_pending'] = str(pending)\n"),
    # 5. provenance.
    ("'metrics': metrics, 'excel_com_full_mode': com_result}\n    gate = Path(args.out_dir)",
     "'metrics': metrics, 'excel_com_full_mode': com_result}\n"
     "    result['provenance'] = a27c_provenance(args, executed_script, xlsx, com_result, metrics)  # a27c\n"
     "    gate = Path(args.out_dir)"),
    # integrity: the native build re-applies the summary's direct formulas.
    ("    checks.update(_a26c_integrity_checks(q))\n",
     "    checks.update(_a26c_integrity_checks(q))\n"
     "    checks.update(_a27c_integrity_checks(_es_wb))  # a27c\n"),
]

BLOCK = r'''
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
              ctx.count('tblManualState', [('MatchStatus', A27C_MATCH_CONFLICT)]),
              f'Manual State rows, MatchStatus "{A27C_MATCH_CONFLICT}" (D5: never transferred)'),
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

'''

for old, new in EDITS:
    n = s.count(old)
    if n != 1:
        sys.exit(f"a27c: anchor count {n} != 1: {old[:90]!r}")
    s = s.replace(old, new)

anchor = "\n\ndef main():\n    if len(sys.argv) >= 3 and sys.argv[1] == '--_com-helper':\n"
if s.count(anchor) != 1:
    sys.exit("a27c: main() anchor not found once")
s = s.replace(anchor, "\n" + BLOCK + anchor)
p.write_text(s, encoding="utf-8")
print("a27c applied")
