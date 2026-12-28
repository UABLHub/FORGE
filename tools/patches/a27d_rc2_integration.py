"""a27d: RC2 integration seams between F1 (a27a), F2 (a27b) and F3 (a27c) (Claude, orchestrator).

Apply after a27a, a27b, a27c. F3's conflict card counted only the exact "Conflict – not applied",
but F1 also emits "Conflict – identity missing, not applied" (an ID-only row refused under D5).
Both are conflicts that FORGE refused to apply, and the operator must see both, so count "Conflict*".
Usage: python tools/patches/a27d_rc2_integration.py src/forge_lite.py
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
old = ("              ctx.count('tblManualState', [('MatchStatus', A27C_MATCH_CONFLICT)]),\n"
       "              f'Manual State rows, MatchStatus \"{A27C_MATCH_CONFLICT}\" (D5: never transferred)'),\n")
new = ("              # a27d: F1 emits two refusal statuses; count every 'Conflict...' value.\n"
       "              ctx.count('tblManualState', [('MatchStatus', 'Conflict*')]),\n"
       "              'Manual State rows whose MatchStatus starts with \"Conflict\" (D5: never transferred)'),\n")
n = s.count(old)
if n != 1:
    sys.exit(f"a27d: anchor count {n} != 1 (already applied?)")
p.write_text(s.replace(old, new), encoding="utf-8")
print("a27d applied")
