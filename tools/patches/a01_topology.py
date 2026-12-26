"""Track A step 1: keep the Normalized -> POAM chain inside Power Query.

rc87 makes every downstream query read tblNormalizedSource back from the
worksheet. That round-trip is the confirmed root cause of the prod Compliance
POAM failure (user Tests 1 and 2, 2026-09-02). V24.9 Lite RC8, the last build
that loaded Compliance in prod, referenced the query instead.

Also bounds the cost of referencing Normalized Source from several queries:
- caps the per-row full-field text scan (rc93 fix);
- buffers the Normalized Source result once.

Every edit asserts its anchor exists exactly where expected, so a wrong base
file fails loudly instead of patching silently.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

def sub(old, new, count):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f"anchor count {n} != {count}: {old[:80]!r}")
    s = s.replace(old, new)

# 1. Gate: stop certifying the round-trip; certify the opposite.
sub(
    """    checks["compliance_poam_direct_normalized_table"] = 'Excel.CurrentWorkbook(){[Name="tblNormalizedSource"]}[Content]' in comp_q\n""",
    """    checks["compliance_poam_reads_normalized_query"] = "Src = qry_NormalizedSource" in comp_q and "tblNormalizedSource" not in comp_q\n"""
    """    loaded_tables = [tbl for (_sheet, tbl) in LITE_OUTPUT_LOADS.values()]\n"""
    """    readers = sorted(f"{name}->{tbl}" for name, body in q.items() for tbl in loaded_tables if f'Name="{tbl}"' in body)\n"""
    """    checks["no_query_reads_a_loaded_output_table"] = not readers\n"""
    """    if readers:\n        checks["loaded_output_table_readers"] = readers\n""",
    1,
)

# 2. Every downstream query: worksheet round-trip -> query reference.
RT = 'Excel.CurrentWorkbook(){[Name="tblNormalizedSource"]}[Content]'
n_rt = s.count(RT)
if n_rt < 9:
    raise SystemExit(f"expected >= 9 round-trip reads, found {n_rt}")
s = s.replace(RT, "qry_NormalizedSource")

# 3. Normalized Source (active RC86-era definition): cap the full-row scan.
sub(
    """            allText = Text.Upper(Text.Combine(List.Transform(Record.FieldValues(r), each fxSafeText(_)), " ")),\\n            cve0 = fxFirstField(r,{"CVE","CVE ID","CVE_ID"}),""",
    """            allTextValues = List.Select(List.Transform(Record.FieldValues(r), each fxSafeText(_)), each _ <> ""),\\n            allText = Text.Upper(Text.Start(Text.Combine(allTextValues, " "), 3000)),\\n            cve0 = fxFirstField(r,{"CVE","CVE ID","CVE_ID"}),""",
    1,
)

# 4. Buffer Normalized Source once, so each consumer reads a materialized table.
sub(
    """    Normalized = Table.FromRecords(List.Transform(Records, each Make(_)))\\nin Normalized'""",
    """    Normalized = Table.FromRecords(List.Transform(Records, each Make(_))),\\n    Buffered = Table.Buffer(Normalized)\\nin Buffered'""",
    1,
)

# 5. Identity.
sub("VERSION = 'V25.0 LITE RC87'", "VERSION = 'V25.1 LITE A1'", 1)
sub("DISPLAY_VERSION = 'V25.0 RC86'", "DISPLAY_VERSION = 'V25.1 A1'", 1)
start = s.index("BUILD_NAME = 'FORGE Lite V25.0 RC87")
end = s.index("\n", start)
s = s[:start] + "BUILD_NAME = 'FORGE Lite V25.1 A1 - Track A step 1 on rc87: downstream queries reference qry_NormalizedSource (RC8 topology) instead of reading tblNormalizedSource from the sheet; Normalized Source buffered once; full-row scan capped'" + s[end:]

p.write_text(s, encoding="utf-8")
print("a01 applied; round-trip reads replaced:", n_rt)
