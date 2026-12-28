"""a25g: Power Query's POAMRowKey treats Unicode whitespace exactly as Python does.

Python norm_output uses re.sub(r'\\s+', ' ', ...), which matches all 29 characters for which
str.isspace() is True (NBSP, en/em spaces, ideographic space, U+0085 and so on). M's fxNormOutput only
split on space, tab, CR and LF. Found natively by the A25 edge fixture on the Dev box
(2026-12-28 08:20): Plugin 10's key kept U+00A0 in Excel, while Python turned it into a space, so that
finding would get a different POAMRowKey in each lane and orphan its Manual State row.
Fix: one native Text.SplitAny on the full Python whitespace set, so no per-character M loop.
Usage: python tools/patches/a25g_unicode_whitespace_key.py src/forge_lite.py
"""
import sys
from pathlib import Path

PY_WHITESPACE = ("0009 000A 000B 000C 000D 001C 001D 001E 001F 0020 0085 00A0 1680 2000 2001 2002 2003 "
                 "2004 2005 2006 2007 2008 2009 200A 2028 2029 202F 205F 3000").split()
M_WS = "".join(f"#({cp})" if len(cp) == 4 else cp for cp in PY_WHITESPACE)

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

old = ("    q['fxNormOutput'] = '(s as any) as text =>\\nlet\\n    t = fxSafeText(s),\\n"
       "    noCr = Text.Replace(Text.Replace(t, \"#(cr)\", \" \"), \"#(lf)\", \" \"),\\n"
       "    noTab = Text.Replace(noCr, \"#(tab)\", \" \"),\\n"
       "    clean = Text.Upper(Text.Combine(List.Select(Text.Split(noTab, \" \"), each _ <> \"\"), \" \"))\\n"
       "in\\n    Text.Start(clean, 500)'")
new = ("    q['fxNormOutput'] = '(s as any) as text =>\\nlet\\n    t = fxSafeText(s),\\n"
       "    // a25g: the same 29 whitespace characters as Python str.isspace() / re \\\\s\\n"
       f"    ws = \"{M_WS}\",\\n"
       "    clean = Text.Upper(Text.Combine(List.Select(Text.SplitAny(t, ws), each _ <> \"\"), \" \"))\\n"
       "in\\n    Text.Start(clean, 500)'")
n = s.count(old)
if n != 1:
    sys.exit(f"a25g: fxNormOutput anchor count {n} != 1 (already applied?)")
s = s.replace(old, new)

gate_anchor = '    checks["cf_fallback_passes_operator"] = '
if s.count(gate_anchor) != 1:
    sys.exit("a25g: integrity-gate anchor not found exactly once")
s = s.replace(gate_anchor,
              '    checks["pq_key_whitespace_matches_python"] = "Text.SplitAny(t, ws)" in q.get("fxNormOutput", "") and "#(00A0)" in q.get("fxNormOutput", "")\n'
              + gate_anchor)
for a, b in (("VERSION = 'V25.1 LITE A25F'", "VERSION = 'V25.1 LITE A25G'"),
             ("DISPLAY_VERSION = 'V25.1 A25F'", "DISPLAY_VERSION = 'V25.1 A25G'"),
             ("BUILD_NAME = 'FORGE Lite V25.1 A25F - ", "BUILD_NAME = 'FORGE Lite V25.1 A25G - POAMRowKey whitespace matches Python; ")):
    if s.count(a) != 1:
        sys.exit(f"a25g: version anchor count != 1: {a}")
    s = s.replace(a, b)
p.write_text(s, encoding="utf-8")
print("a25g applied")
