"""Track A step 2: Clear keeps query-bound table bodies.

rc87's DeleteTableRows ran DataBodyRange.Delete on every table, including the
ones bound to Power Query. V24.9 Lite RC8 used ClearContents. The user's
Test 2 (2026-09-02: Clear -> save -> close -> reopen) left Compliance unable to
load even in Dev. Query-bound tables now get ClearContents; plain tables
(Baseline Seed, Manual State) keep Delete.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
old = r"If Not lo.DataBodyRange Is Nothing Then lo.DataBodyRange.Delete\n        On Error GoTo 0\n    Next lo"
new = (r"If Not lo.DataBodyRange Is Nothing Then\n"
       r"            If lo.SourceType = 3 Then\n"
       r"                lo.DataBodyRange.ClearContents\n"
       r"            Else\n"
       r"                lo.DataBodyRange.Delete\n"
       r"            End If\n"
       r"        End If\n        On Error GoTo 0\n    Next lo")
if s.count(old) != 1:
    raise SystemExit(f"DeleteTableRows anchor count {s.count(old)} != 1")
s = s.replace(old, new)

gate_anchor = '    raw_q = q.get("qry_RawSource", "")\n'
if s.count(gate_anchor) != 1:
    raise SystemExit("gate anchor missing")
s = s.replace(gate_anchor,
    '    checks["clear_preserves_query_table_bodies"] = "If lo.SourceType = 3 Then" in vba and "lo.DataBodyRange.ClearContents" in vba\n' + gate_anchor)
s = s.replace("VERSION = 'V25.1 LITE A1'", "VERSION = 'V25.1 LITE A2'").replace("DISPLAY_VERSION = 'V25.1 A1'", "DISPLAY_VERSION = 'V25.1 A2'")
s = s.replace("BUILD_NAME = 'FORGE Lite V25.1 A1 - Track A step 1 on rc87:", "BUILD_NAME = 'FORGE Lite V25.1 A2 - Track A steps 1-2 on rc87: Clear uses ClearContents on query-bound tables;")
p.write_text(s, encoding="utf-8")
print("a02 applied")
