"""a26e: RC1 integration seams between the four build workers (Claude, orchestrator).

Apply after a26a, a26b, a26c, a26d (in that order). Other integration edits live in the worker
patch copies and are marked "RC1 integration (Claude)":
  - a26b: its build_pq_queries hook is chained after a26a's.
  - a26c: its Compliance POAM column-list anchor expects a26b's "Flags" column.
  - a26d: Executive Summary inputs use the real column names: Flags (a26b), ClosureCheck and
    MatchStatus (a26c).
This patch: the Executive Summary's Python lane counted Manual State "No longer detected" from the
input rows, but a26c writes MatchStatus as a live formula. Python must count what the formula will
show, which is exactly what a26c's manual_state_match_report computes (and the Dev gate checks).
Usage: python tools/patches/a26e_rc1_integration.py src/forge_lite.py
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

EDITS = [
    ("    return {'statuses': [s for s in statuses if s], 'counts': counts, 'closure_checks': closure}\n",
     "    # a26e: also keep one status per Manual State row, aligned with manual_rows.\n"
     "    return {'statuses': [s for s in statuses if s], 'aligned_statuses': list(statuses), 'counts': counts, 'closure_checks': closure}\n"),
    ("    def rows(self, tbl: str) -> List[Dict[str, Any]]:\n        if tbl == 'tblManualState':\n            return self.manual_rows\n",
     "    def rows(self, tbl: str) -> List[Dict[str, Any]]:\n        if tbl == 'tblManualState':\n"
     "            # a26e: MatchStatus is a live formula (a26c); count what it will show, not the input value.\n"
     "            if 'manual_state_match_report' in globals() and 'MatchStatus' in globals().get('A26C_MANUAL_FORMULA_HEADERS', []):\n"
     "                aligned = manual_state_match_report(self.manual_rows, self.data).get('aligned_statuses', [])\n"
     "                if len(aligned) != len(self.manual_rows):\n"
     "                    raise RuntimeError('a26e: Manual State match statuses are not aligned with its rows')\n"
     "                return [dict(r, MatchStatus=st) for r, st in zip(self.manual_rows, aligned)]\n"
     "            return self.manual_rows\n"),
]
for old, new in EDITS:
    n = s.count(old)
    if n != 1:
        sys.exit(f"a26e: anchor count {n} != 1 (already applied?): {old[:70]!r}")
    s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
print("a26e applied")
