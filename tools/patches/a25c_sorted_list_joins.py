"""a25c: Power Query sorts host and evidence-key lists the way Python does.

Python builds Host (IP) and EvidenceVariantKeyList as '; '.join(sorted(set(...))).
M used List.Distinct in arrival order, so on the mirror all 780 POAM/Baseline rows list hosts in a
different order than Python. A22 parity passed only because the gate compared list cells as sets;
A25's exact gate would fail every row for this reason alone. Sorting ordinally makes the lanes
agree (identical for BMP text; Python compares code points, .NET Ordinal UTF-16 units).
Usage: python tools/patches/a25c_sorted_list_joins.py src/forge_lite.py
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

EDITS = [
    ("""q['fxHostIPJoin'] = '(tbl as table) as text =>\\nText.Combine(List.Distinct(List.RemoveItems(List.Transform(fxSafeColumn(tbl, "Host (IP)"), each fxSafeText(_)), {""})), "; ")'""",
     """q['fxHostIPJoin'] = '(tbl as table) as text =>\\nText.Combine(List.Sort(List.Distinct(List.RemoveItems(List.Transform(fxSafeColumn(tbl, "Host (IP)"), each fxSafeText(_)), {""})), Comparer.Ordinal), "; ")'"""),
]

for a, b in EDITS:
    n = s.count(a)
    if n != 1:
        sys.exit(f"a25c: anchor count {n} != 1 (already applied?): {a[:70]!r}")
    s = s.replace(a, b)

# fxTextJoin is defined in the generator; find its single definition and patch the same way.
old_tj = """Text.Combine(List.Distinct(List.RemoveItems(List.Transform(fxSafeColumn(tbl, col), each fxSafeText(_)), {""})), "; ")'"""
new_tj = """Text.Combine(List.Sort(List.Distinct(List.RemoveItems(List.Transform(fxSafeColumn(tbl, col), each fxSafeText(_)), {""})), Comparer.Ordinal), "; ")'"""
n = s.count(old_tj)
if n != 1:
    sys.exit(f"a25c: fxTextJoin anchor count {n} != 1 (already applied?)")
s = s.replace(old_tj, new_tj)

gate_anchor = '    checks["pq_field_lookups_raise_no_error"] = all('
if s.count(gate_anchor) != 1:
    sys.exit("a25c: integrity-gate anchor not found exactly once")
s = s.replace(gate_anchor,
              '    checks["pq_list_joins_sorted_like_python"] = all(\n'
              '        "List.Sort(" in q.get(n, "") and "Comparer.Ordinal" in q.get(n, "")\n'
              '        for n in ("fxHostIPJoin", "fxTextJoin"))\n' + gate_anchor)
p.write_text(s, encoding="utf-8")
print("a25c applied")
