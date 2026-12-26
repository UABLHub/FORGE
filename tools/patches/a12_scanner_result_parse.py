"""Parse explicit ACAS Result lines and flag conflicts, without touching routing."""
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


# Python and M operator/seed schemas; VBA seed promotion inherits the same fields.
sub("'CAT Source Value', 'Cross Reference'", "'CAT Source Value', 'Cross Reference', 'Scanner Result', 'Scanner Result Validation'", 2)
sub('"CAT Source Value","Cross Reference"', '"CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation"', 9)

sub("def parse_date(v: Any) -> Optional[dt.date]:",
    '''_SCANNER_RESULTS = {"PASSED", "WARNING", "FAILED", "ERROR"}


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


def parse_date(v: Any) -> Optional[dt.date]:''')
sub("            row['ComplianceResult'] = compliance_result\n            row['ResultValidation'] = validation",
    """            row['ComplianceResult'] = compliance_result
            row['ResultValidation'] = validation
            scanner_result = parse_scanner_result(get_first(rr, 'Plugin Text', 'Plugin Output'))
            row['Scanner Result'] = scanner_result
            row['Scanner Result Validation'] = scanner_result_validation(compliance_result, scanner_result)""")
sub("        flags: List[str] = []\n        if sev == 'Unknown':",
    """        flags: List[str] = []
        if row.get('Scanner Result Validation') == 'CONFLICT':
            flags.append('Scanner Result/severity conflict (routing unchanged)')
        if sev == 'Unknown':""")
sub("        cross_ref = next((safe_text(g.get('Cross Reference')) for g in grp if safe_text(g.get('Cross Reference'))), '')",
    """        cross_ref = next((safe_text(g.get('Cross Reference')) for g in grp if safe_text(g.get('Cross Reference'))), '')
        scanner_result, scanner_validation = aggregate_scanner_results(grp)""")
sub("'Cross Reference': cross_ref, 'RemediationSteps'", "'Cross Reference': cross_ref, 'Scanner Result': scanner_result, 'Scanner Result Validation': scanner_validation, 'RemediationSteps'")
# Keep conflict visibility when multiple output variants collapse into one baseline
# identity. Current evidence takes precedence as a pair; seed-only rows retain history.
sub("    for src in seed_rows + current_rows:\n        row = {h: src.get(h, '') for h in BASELINE_HEADERS}",
    """    seed_scanner = defaultdict(list)
    current_scanner = defaultdict(list)
    for src in seed_rows:
        seed_scanner[k(src)].append(src)
    for src in current_rows:
        current_scanner[k(src)].append(src)
    for src in seed_rows + current_rows:
        row = {h: src.get(h, '') for h in BASELINE_HEADERS}""")
sub("    return list(merged.values())",
    """    for key, row in merged.items():
        scanner_result, scanner_validation = aggregate_scanner_results(current_scanner.get(key) or seed_scanner.get(key, []))
        row['Scanner Result'] = scanner_result
        row['Scanner Result Validation'] = scanner_validation
        # Raw cross reference is current-first (same first-nonempty rule in M).
        row['Cross Reference'] = next((safe_text(r.get('Cross Reference'))
            for r in current_scanner.get(key, []) + seed_scanner.get(key, [])
            if safe_text(r.get('Cross Reference'))), '')
    return list(merged.values())""")

# M helpers are pure functions; no worksheet or folder access.
helper = '''    out["fxScannerResult"] = r\'''(output as any) as text =>
let
    Lines = List.Transform(Lines.FromText(fxSafeText(output)), each Text.Upper(Text.Trim(_))),
    ResultLines = List.Select(Lines, each Text.StartsWith(_, "RESULT:")),
    Tokens = List.Transform(ResultLines, each let parts = List.Select(Text.SplitAny(Text.Trim(Text.Range(_,7)), " #(tab)"), each _ <> "") in if List.IsEmpty(parts) then "" else parts{0}),
    Values = List.Sort(List.Distinct(List.Select(Tokens, each List.Contains({"PASSED","WARNING","FAILED","ERROR"}, _))))
in Text.Combine(Values, "; ")\'''
    out["fxScannerResultValidation"] = r\'''(derived as text, result as text) as text =>
let
    Values = List.Select(List.Transform(Text.Split(result,";"), each Text.Trim(_)), each _ <> ""),
    Expected = if derived="Passed" then "PASSED" else if derived="Manual" then "WARNING" else if derived="Failed" then "FAILED" else ""
in if List.IsEmpty(Values) then "NOT_PRESENT" else if List.AllTrue(List.Transform(Values, each _ = Expected)) then "PASS" else "CONFLICT"\'''
    out["fxScannerResultsGrouped"] = r\'''(t as table) as text =>
let
    Values = List.Combine(List.Transform(fxSafeColumn(t,"Scanner Result"), each List.Transform(Text.Split(fxSafeText(_),";"), each Text.Trim(_)))),
    Valid = List.Sort(List.Distinct(List.Select(Values, each List.Contains({"PASSED","WARNING","FAILED","ERROR"}, _))))
in Text.Combine(Valid, "; ")\'''
    out["fxScannerValidationGrouped"] = r\'''(t as table) as text =>
let Values = List.Transform(fxSafeColumn(t,"Scanner Result Validation"), each fxSafeText(_))
in if List.Contains(Values,"CONFLICT") then "CONFLICT" else if List.Contains(Values,"PASS") then "PASS" else if List.Contains(Values,"NOT_PRESENT") then "NOT_PRESENT" else ""\'''
'''
sub('    out["fxResolveManualMatches"] =', helper + '    out["fxResolveManualMatches"] =')
NL = r"\n"
sub('            expected = if family="Compliance"',
    '            scannerResult = if family="Compliance" then fxScannerResult(fxFirstField(r,{"Plugin Text","Plugin Output"})) else "",' + NL +
    '            scannerValidation = if family="Compliance" then fxScannerResultValidation(complianceResult,scannerResult) else "",' + NL +
    '            expected = if family="Compliance"')
sub('#"Cross Reference"=crossRef,', '#"Cross Reference"=crossRef, #"Scanner Result"=scannerResult, #"Scanner Result Validation"=scannerValidation,')
sub('rowFlag = if resultValidation="CONFLICT"', 'rowFlag = if scannerValidation="CONFLICT" then "WARNING" else if resultValidation="CONFLICT"')
sub('flagReason = if resultValidation="CONFLICT"', 'flagReason = if scannerValidation="CONFLICT" then "Scanner Result/severity conflict (routing unchanged)" else if resultValidation="CONFLICT"')
# Grouped POAM and baseline variants report every recognized result and propagate conflict.
sub('{"Cross Reference", each fxFirstText(_,"Cross Reference"), type text}',
    '{"Cross Reference", each fxFirstText(_,"Cross Reference"), type text},{"Scanner Result", each fxScannerResultsGrouped(_), type text},{"Scanner Result Validation", each fxScannerValidationGrouped(_), type text}', 3)
# Preserve the CAT source field/value pair in a grouped baseline just as in Python.
sub('{"CAT", each fxFirstText(_,"CAT"), type text},{"CAT Source Field", each fxFirstText(_,"CAT Source Field"), type text},{"CAT Source Value", each fxFirstText(_,"CAT Source Value"), type text}',
    '{"CAT", each BestCAT(_), type text},{"CAT Source Field", each BestCATField(_), type text},{"CAT Source Value", each BestCATValue(_), type text}')
sub('{"CAT Source Value", type text},{"Cross Reference", type text}',
    '{"CAT Source Value", type text},{"Cross Reference", type text},{"Scanner Result", type text},{"Scanner Result Validation", type text}', 2)
sub('Combined = Table.Combine({SeedColumns, CurrentColumnsTyped}),',
    'Combined = Table.Combine({Table.AddColumn(SeedColumns,"_ScannerCurrent",each false,type logical), Table.AddColumn(CurrentColumnsTyped,"_ScannerCurrent",each true,type logical)}),')
sub('    BestCAT = (t as table) as text =>',
    '    ScannerEvidence = (t as table) as table => let fresh = Table.SelectRows(t,each [_ScannerCurrent]) in if Table.IsEmpty(fresh) then t else fresh,' + NL +
    '    CrossReferenceEvidence = (t as table) as text => let fresh = fxFirstText(Table.SelectRows(t,each [_ScannerCurrent]),"Cross Reference") in if fresh<>"" then fresh else fxFirstText(t,"Cross Reference"),' + NL +
    '    BestCAT = (t as table) as text =>')
# Match only the final baseline group: current group now also uses BestCATValue.
anchor = 'Grouped = Table.Group(WithKey, {"_BaselineKey"}, {' + NL + '        {"Plugin ID", each fxFirstText(_,"Plugin ID"), type text}'
if s.count(anchor) != 1:
    raise SystemExit("final baseline group anchor missing")
head, tail = s.split(anchor, 1)
old = '{"CAT Source Value", each BestCATValue(_), type text},{"Cross Reference", each fxFirstText(_,"Cross Reference"), type text},{"Scanner Result", each fxScannerResultsGrouped(_), type text},{"Scanner Result Validation", each fxScannerValidationGrouped(_), type text}'
new = '{"CAT Source Value", each BestCATValue(_), type text},{"Cross Reference", each CrossReferenceEvidence(_), type text},{"Scanner Result", each fxScannerResultsGrouped(ScannerEvidence(_)), type text},{"Scanner Result Validation", each fxScannerValidationGrouped(ScannerEvidence(_)), type text}'
if tail.count(old) != 1:
    raise SystemExit("final baseline scanner diagnostics anchor missing")
s = head + anchor + tail.replace(old,new)
sub('    checks["output_aliases_include_plugin_text"] =',
    '''    checks["scanner_result_diagnostic_only"] = (
        all("Scanner Result" in q.get(n, "") for n in ("qry_NormalizedSource","qry_CompliancePOAM","qry_ComplianceBaseline","qry_BaselineSeed"))
        and 'scannerValidation = if family="Compliance" then fxScannerResultValidation(complianceResult,scannerResult)' in q.get("qry_NormalizedSource","")
        and 'expected = if family="Compliance" then (if complianceResult="Passed" and resultValidation<>"CONFLICT"' in q.get("qry_NormalizedSource","")
        and scanner_result_validation("Passed", parse_scanner_result("Result: FAILED")) == "CONFLICT")
    checks["output_aliases_include_plugin_text"] =''')
sub("VERSION = 'V25.1 LITE A11'", "VERSION = 'V25.1 LITE A12'")
sub("DISPLAY_VERSION = 'V25.1 A11'", "DISPLAY_VERSION = 'V25.1 A12'")
sub("BUILD_NAME = 'FORGE Lite V25.1 A11 - Track A on rc87:", "BUILD_NAME = 'FORGE Lite V25.1 A12 - Track A on rc87: scanner Result diagnostics (routing unchanged);")
p.write_text(s, encoding="utf-8")
print("a12 applied")
