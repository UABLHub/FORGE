"""Reattach old Manual State keys safely, once per unambiguous finding/host group.

Exact current POAMRowKey wins. Fallback requires the same FindingKey and complete
normalized host set; a split/ambiguous or hostless legacy row is never broadcast.
Python rekeys the pre-baked input register; M resolves without writing to any
loaded worksheet table. This patch does not change routing or introduce history
rows into any POAM.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f"anchor count {n} != {count}: {old[:100]!r}")
    s = s.replace(old, new)


def section(start, end, new):
    """Replace exactly one section bounded by verified unique anchors."""
    global s
    if s.count(start) != 1 or s.count(end) != 1:
        raise SystemExit(f"section anchors not unique: {start[:80]!r}, {end[:80]!r}")
    i, j = s.index(start), s.index(end)
    if j <= i or j-i > 12000:
        raise SystemExit("section anchor order/length invalid")
    s = s[:i] + new + s[j:]


sub("'ManualSource', 'CapturedAt']", "'ManualSource', 'CapturedAt', 'Host (IP)']")
sub('"ManualSource","CapturedAt"}', '"ManualSource","CapturedAt","Host (IP)"}', 2)

sub("def _v25_identity(row: Dict[str, Any]) -> str:",
    """def _manual_host_signature(value: Any) -> Tuple[str, ...]:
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


def _v25_identity(row: Dict[str, Any]) -> str:""")
# Prebake the actual register, not an empty placeholder, and rekey migrated rows.
sub("    data = make_tables_lite(norm, baseline_seed)\n    wb = create_base_workbook(data, manifest, {}, args.run_id",
    """    data = make_tables_lite(norm, baseline_seed)
    prior_manual_state = load_prior_manual_state(baseline_book)
    current_poams = [r for sheet in ('Vulnerability POAM', 'Compliance POAM', 'Application POAM') for r in data[sheet]]
    migrated_manual_state = apply_manual_state_upgrade(current_poams, prior_manual_state)
    wb = create_base_workbook(data, manifest, migrated_manual_state, args.run_id""")
sub("    prior_manual_state = load_prior_manual_state(baseline_book)\n    return (xlsx,", "    return (xlsx,")
sub("clear_and_write_sheet(wb['Manual State'], MANUAL_STATE_HEADERS, [], 'tblManualState')",
    "clear_and_write_sheet(wb['Manual State'], MANUAL_STATE_HEADERS, manual if isinstance(manual, list) else list(manual.values()), 'tblManualState')")
# Recover missing legacy hosts only from an unambiguous exact old row in the supplied workbook.
sub("""            if any(safe_text(v) for v in d.values()):
                rows.append(d)
        return rows
    except Exception:
        return []
_rc8_build_pq_queries""",
    """            if any(safe_text(v) for v in d.values()):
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
_rc8_build_pq_queries""")

# Pure M helper: both inputs are existing query values, no direct sources/worksheet readback.
helper = '''    out["fxResolveManualMatches"] = r\'''(Current as table, Manual as table) as table =>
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
in Output\'''
    out["fxOverlayManualState"] = r\'''(Current as table, Matches as table) as table =>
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
in Output\'''
'''
sub('    # Authoritative V25 Lite Vulnerability POAM schema.', helper + '    # Authoritative V25 Lite Vulnerability POAM schema.')

# Existing compliance/application manual joins are replaced by the shared
# matcher. Keep the empty-register fast path, and buffer only resolved matches.
NL = r"\n"
section('    ManualState0 = qry_ManualState,' + NL,
        '    Indexed = Table.AddIndexColumn(Resolved',
        '    ManualState0 = qry_ManualState,' + NL +
        '    ManualDistinct0 = fxResolveManualMatches(Grouped,ManualState0),' + NL +
        '    HasManual = Table.RowCount(ManualDistinct0) > 0,' + NL +
        '    Resolved = if not HasManual then Grouped else fxOverlayManualState(Grouped,Table.Buffer(ManualDistinct0)),' + NL)
section('    ManualState0 = try qry_ManualState otherwise #table({"ManualStateKey","AssignedTo"', '    Indexed = Table.AddIndexColumn(RenamedM',
        '    ManualState0 = qry_ManualState,' + NL +
        '    ManualMatches = fxResolveManualMatches(Grouped,ManualState0),' + NL +
        '    RenamedM = fxOverlayManualState(Grouped,Table.Buffer(ManualMatches)),' + NL)
# Vulnerability POAM: only attach to current rows, never add retained history rows.
sub('    WithWeight = Table.AddColumn(RenamedCarry,"_SeverityWeight",each fxSeverityWeight([Severity]),Int64.Type),\n',
    '''    ManualMatches = fxResolveManualMatches(RenamedCarry,qry_ManualState),
    ManualResolved = fxOverlayManualState(RenamedCarry,Table.Buffer(ManualMatches)),
    WithWeight = Table.AddColumn(ManualResolved,"_SeverityWeight",each fxSeverityWeight([Severity]),Int64.Type),
''')
# Capture host in Dev-only VBA; the new header is appended, not inserted.
sub('Dim cPOAM As Long, cFinding As Long, cEvidence As Long, cStatus', 'Dim cHost As Long, cPOAM As Long, cFinding As Long, cEvidence As Long, cStatus')
sub('cPOAM = HeaderColumn(ws, "POAMRowKey"): cFinding = HeaderColumn(ws, "FindingKey"): cEvidence = HeaderColumn(ws, "EvidenceVariantKeyList")',
    'cPOAM = HeaderColumn(ws, "POAMRowKey"): cFinding = HeaderColumn(ws, "FindingKey"): cEvidence = HeaderColumn(ws, "EvidenceVariantKeyList"): cHost = HeaderColumn(ws, "Host (IP)")')
sub('tgt.Cells(outRow, 14).Value = Now', 'tgt.Cells(outRow, 14).Value = Now' + NL + '            If cHost > 0 Then tgt.Cells(outRow, 15).Value = ws.Cells(r, cHost).Value')
sub('tgt.Cells(outRow, 14)), , xlYes)', 'tgt.Cells(outRow, 15)), , xlYes)')
sub('    checks["compliance_poam_manualstate_buffered_when_present"] = "Table.Buffer(ManualDistinct0)" in comp_q',
    '''    checks["compliance_poam_manualstate_buffered_when_present"] = "Table.Buffer(ManualDistinct0)" in comp_q
    checks["manual_state_exact_or_unambiguous_host_match"] = (
        all("fxResolveManualMatches" in q.get(n, "") for n in ("qry_CompliancePOAM","qry_ApplicationPOAM","qry_VulnerabilityPOAM"))
        and "hasExact" in q.get("fxResolveManualMatches", "")
        and "HostSig" in q.get("fxResolveManualMatches", "")
        and "Host (IP)" in MANUAL_STATE_HEADERS)''')
sub("VERSION = 'V25.1 LITE A10'", "VERSION = 'V25.1 LITE A11'")
sub("DISPLAY_VERSION = 'V25.1 A10'", "DISPLAY_VERSION = 'V25.1 A11'")
sub("BUILD_NAME = 'FORGE Lite V25.1 A10 - Track A on rc87:", "BUILD_NAME = 'FORGE Lite V25.1 A11 - Track A on rc87: safe Manual State key upgrade;")
p.write_text(s, encoding="utf-8")
print("a11 applied")
