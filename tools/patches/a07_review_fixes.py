"""Fixes from the independent Track A review (2026-12-26).

HIGH-2  Formula.Firewall. qry_CompliancePOAM was the only query that both read a source directly
        (tblManualState through Excel.CurrentWorkbook) and referenced another query
        (qry_NormalizedSource). Power Query's rule is that one partition may access sources or
        reference other partitions, not both. Dev hides this because the build sets FastCombine,
        but prod did not keep that setting. It now reads Manual State through qry_ManualState, which
        returns the same columns with the same key rules. A new gate checks every query for the
        mixed pattern, and the gate that enforced the direct read is retired.
MEDIUM-1 The fallback colour rule uses a relative formula (X2). Through COM, Excel reads relative
        references from the active cell, so the rule could test the wrong column and row. The
        sheet is now activated and the first data cell of the column selected before the rule is
        added.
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


# HIGH-2: Compliance POAM reads Manual State through the query, not the sheet.
sub('ManualState0 = try Excel.CurrentWorkbook(){[Name="tblManualState"]}[Content] otherwise #table({"ManualStateKey","POAMRowKey","FindingKey","AssignedTo","Status","Justification","Milestones and Updates","Admin Comments/Evidence","ActualCompletionDate","TargetCompletion"}, {}),',
    'ManualState0 = qry_ManualState,')

old_gate = '    checks["compliance_poam_no_manual_query_dependency"] = "qry_ManualState" not in comp_q and \'Name="tblManualState"\' in comp_q\n'
new_gate = (
    '    checks["compliance_poam_reads_manual_via_query"] = "qry_ManualState" in comp_q and \'Name="tblManualState"\' not in comp_q\n'
    '    _direct_markers = ("Excel.CurrentWorkbook", "Folder.Files", "File.Contents", "Csv.Document(")\n'
    '    _mixed = []\n'
    '    for _qn, _qb in q.items():\n'
    '        if any(m in _qb for m in _direct_markers) and any(re.search(r"(?<![A-Za-z0-9_])" + re.escape(_o) + r"(?![A-Za-z0-9_])", _qb) for _o in q if _o != _qn and _o.startswith("qry_")):\n'
    '            _mixed.append(_qn)\n'
    '    checks["no_query_mixes_sources_and_query_references"] = not _mixed\n'
    '    checks["queries_mixing_sources_and_references"] = _mixed\n'
)
sub(old_gate, new_gate)

# MEDIUM-1: anchor the relative fallback formula on the column's first data cell.
sub("                allowed_expr = ','.join(f'{col_letter}2=\"{v}\"' for v in allowed_values)\n"
    "                fb = cf_rng.FormatConditions.Add(",
    "                allowed_expr = ','.join(f'{col_letter}2=\"{v}\"' for v in allowed_values)\n"
    "                # Excel reads relative references in a COM-added rule from the active cell.\n"
    "                try:\n"
    "                    ws.Activate()\n"
    "                    ws.Cells(2, col).Select()\n"
    "                except Exception as sel_exc:\n"
    "                    mark('VISUALS_CF_ANCHOR_FAILED', sheet=ws.Name, column=h, error=str(sel_exc)[:200])\n"
    "                    raise\n"
    "                fb = cf_rng.FormatConditions.Add(")
sub('    checks["colors_are_conditional_formatting"] = "FormatConditions.Add(Type=1" in _vis_src and "group_rng.Interior.Color" not in _vis_src',
    '    checks["colors_are_conditional_formatting"] = "FormatConditions.Add(Type=1" in _vis_src and "group_rng.Interior.Color" not in _vis_src\n'
    '    checks["cf_fallback_anchored_on_first_data_cell"] = "ws.Cells(2, col).Select()" in _vis_src')

p.write_text(s, encoding="utf-8")
print("a07 applied")
