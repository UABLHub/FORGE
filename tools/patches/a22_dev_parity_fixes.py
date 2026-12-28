"""Fixes from the first real Dev-box run (A16, 2026-12-27, privacy on, Excel refresh).

The Power Query output in FORGE_V25_1_LITE_A16_R01_PROD.xlsx matched the Python lane on every row,
key, host, Severity, CAT, Status, Cross Reference and Scanner Result. Four differences remained:
  1. DueDate showed as a serial number (46229 = 2026-07-26). The value was right, but the column
     had no date format. Date columns now get yyyy-mm-dd from row 2 down, so refreshed rows keep
     the format.
  2. Vulnerability POAM IDs were numbered in a different order (558 of 560). M sorted by severity,
     then Plugin ID, with ties in no guaranteed order; Python kept first-appearance order. Both
     lanes now sort by severity weight (descending), then Plugin ID, then POAMRowKey, compared
     ordinally, and number VUL00001.. in that order.
  3. LifecycleState was a Python-only column; the Power Query tables never had it. It is dropped
     from the Lite sheet headers so both lanes have the same table shape (lifecycle counting still
     uses the row values).
  4. EvidenceVariantKeyList: already fixed in a17.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f"anchor count {n} != {count}: {old[:90]!r}")
    s = s.replace(old, new)


# 1. Date number format on every date column (COM build).
sub("""        headers[h] = c.Column
        col = c.Column
        rng = None
""", """        headers[h] = c.Column
        col = c.Column
        if h in ('DueDate', 'TargetCompletion', 'ActualCompletionDate', 'First Observed'):
            try:
                ws.Range(ws.Cells(2, col), ws.Cells(ws.Rows.Count, col)).NumberFormat = 'yyyy-mm-dd'
            except Exception as exc:
                mark('VISUALS_DATE_FORMAT_FAILED', sheet=ws.Name, column=h, error=str(exc)[:200])
        rng = None
""")

# 2a. M: deterministic, ordinal ordering for Vulnerability POAM IDs.
sub('Sorted = Table.Sort(WithWeight,{{"_SeverityWeight",Order.Descending},{"Plugin ID",Order.Ascending}}),',
    'Sorted = Table.Sort(WithWeight, (a,b) => let c1 = Value.Compare(b[_SeverityWeight], a[_SeverityWeight]), '
    'c2 = Comparer.Ordinal(fxSafeText(a[#"Plugin ID"]), fxSafeText(b[#"Plugin ID"])), '
    'c3 = Comparer.Ordinal(fxSafeText(a[POAMRowKey]), fxSafeText(b[POAMRowKey])) '
    'in if c1 <> 0 then c1 else if c2 <> 0 then c2 else c3),', 2)

# 2b. Python: the same ordering and numbering.
sub("def aggregate(rows: List[Dict[str, Any]], headers: List[str], prefix: str) -> List[Dict[str, Any]]:",
    '''def _lite_vuln_ordered(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Vulnerability POAM order, identical to the M lane: severity weight desc, Plugin ID, POAMRowKey (ordinal)."""
    weight = {'CRITICAL': 5, 'HIGH': 4, 'MEDIUM': 3, 'LOW': 2, 'INFO': 1, 'INFORMATIONAL': 1}
    ordered = sorted(rows, key=lambda r: (-weight.get(safe_text(r.get('Severity')).upper(), 0),
                                          safe_text(r.get('Plugin ID')), safe_text(r.get('POAMRowKey'))))
    for i, r in enumerate(ordered, start=1):
        r['POAM ID'] = f'VUL{i:05d}'
    return ordered


def aggregate(rows: List[Dict[str, Any]], headers: List[str], prefix: str) -> List[Dict[str, Any]]:''')
sub("    data = {'Source Pivot': norm, 'Vulnerability POAM': aggregate(vuln_rows, VULN_HEADERS, 'VUL'),",
    "    data = {'Source Pivot': norm, 'Vulnerability POAM': _lite_vuln_ordered(aggregate(vuln_rows, VULN_HEADERS, 'VUL')),")

# 3. LifecycleState is not a Lite table column (the Power Query tables never had it).
for name in ("VULN_HEADERS", "COMP_HEADERS", "BASELINE_HEADERS", "APP_HEADERS"):
    start = s.index(name + " = [")
    end = s.index("]", start)
    block = s[start:end]
    if not block.endswith(", 'LifecycleState'"):
        raise SystemExit(f"{name} does not end with LifecycleState")
    s = s[:start] + block[: -len(", 'LifecycleState'")] + s[end:]

# Gate.
sub('    checks["cf_fallback_anchored_on_first_data_cell"] = ',
    '    checks["date_columns_formatted_in_build"] = "NumberFormat = \'yyyy-mm-dd\'" in inspect.getsource(_apply_table_doctrine_com)\n'
    '    checks["cf_fallback_anchored_on_first_data_cell"] = ')

s = s.replace("VERSION = 'V25.1 LITE A21'", "VERSION = 'V25.1 LITE A22'").replace("DISPLAY_VERSION = 'V25.1 A21'", "DISPLAY_VERSION = 'V25.1 A22'")
p.write_text(s, encoding="utf-8")
print("a22 applied")
