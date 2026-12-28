"""Cheaper exact duplicate-file check in qry_RawSource (follow-up to a20).

a20 turned every input file into one Base64 string and compared strings, which holds a text copy
of every export in memory, about 1.33x the input size. Raw Source also re-runs each time
Normalized Source does, about 8 times per Refresh All. Now each file's byte length is compared
first, and the bytes are compared (binary equality) only when two lengths match. Same result:
exact byte duplicates are skipped, and the first path is kept. No rule change; the Python lane
is unchanged. Both copies of the M text (plain and f-string) are patched."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
NL = "\\n"
pairs = []
for lb, rb in (("{", "}"), ("{{", "}}")):
    old = ("                else let key = Binary.ToText(snapshot[Value], BinaryEncoding.Base64)" + NL +
           "                     in if List.Contains(state[Seen],key,Comparer.Ordinal) then state" + NL +
           "                        else [Seen=state[Seen] & " + lb + "key" + rb + ", Tables=")
    new = ("                else let bin = snapshot[Value], len = Binary.Length(bin)" + NL +
           "                     in if List.AnyTrue(List.Transform(state[Seen], each _[Len] = len and _[Bin] = bin)) then state" + NL +
           "                        else [Seen=state[Seen] & " + lb + "[Len=len, Bin=bin]" + rb + ", Tables=")
    pairs.append((old, new))
for old, new in pairs:
    if s.count(old) != 1:
        raise SystemExit(f"anchor count {s.count(old)} != 1: {old[:70]!r}")
    s = s.replace(old, new)
s = s.replace("VERSION = 'V25.1 LITE A20'", "VERSION = 'V25.1 LITE A21'").replace("DISPLAY_VERSION = 'V25.1 A20'", "DISPLAY_VERSION = 'V25.1 A21'")
p.write_text(s, encoding="utf-8")
print("a21 applied")
