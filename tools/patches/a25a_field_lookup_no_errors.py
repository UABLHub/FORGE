"""Field lookups in Power Query without raising an error for a missing column (refresh time).

qry_NormalizedSource looks every value up by a list of header aliases (fxFirstField,
fxRecordFieldOrDefault, and three inline lookups in fxInferRemediation). Each lookup was
`try Record.Field(r, name) otherwise null`. On the mirror corpus a row has 29 columns and the
aliases name ~290 fields per row, ~230 of which are absent, so every row raised and caught
~230 errors: about 2.5 million caught errors per evaluation of qry_NormalizedSource, and every
downstream table evaluates it again. Raising an M error is far more expensive than a lookup.

Now each lookup is `try Record.FieldOrDefault(r, name, default) otherwise default`:
  - a missing field returns the default without raising (same value as before);
  - a field that holds null still maps to the default (fxRecordFieldOrDefault) or is dropped
    (fxFirstField), exactly as before;
  - a field whose value is an error is still caught by the outer `try`, as before.
So the output is identical. No rule change; the Python lane is unchanged (it never raised)."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

pairs = [
    # fxFirstField
    ("vals = List.Transform(names, each try Record.Field(r, _) otherwise null),",
     "vals = List.Transform(names, each try Record.FieldOrDefault(r, _, null) otherwise null),", 1),
    # fxRecordFieldOrDefault
    ("val = try Record.Field(r, fieldName) otherwise defaultOut,",
     "val = try Record.FieldOrDefault(r, fieldName, defaultOut) otherwise defaultOut,", 1),
    # fxInferRemediation: DynamicValues, VersionName, CueValues
    ('Safe(try Record.Field(r,_) otherwise "")',
     'Safe(try Record.FieldOrDefault(r,_,"") otherwise "")', 3),
]
for old, new, n in pairs:
    if s.count(old) != n:
        raise SystemExit(f"anchor count {s.count(old)} != {n}: {old[:70]!r}")
    s = s.replace(old, new)

gate_anchor = '    raw_q = q.get("qry_RawSource", "")\n    checks["rawsource_firewall_safe"]'
if s.count(gate_anchor) != 1:
    raise SystemExit("integrity gate anchor not found once")
s = s.replace(gate_anchor,
    '    checks["pq_field_lookups_raise_no_error"] = all(\n'
    '        "Record.FieldOrDefault" in q.get(n, "") and "try Record.Field(r" not in q.get(n, "")\n'
    '        for n in ("fxFirstField", "fxRecordFieldOrDefault", "fxInferRemediation"))\n'
    + gate_anchor)

for a, b in (("VERSION = 'V25.1 LITE A24B'", "VERSION = 'V25.1 LITE A25A'"),
             ("DISPLAY_VERSION = 'V25.1 A24B'", "DISPLAY_VERSION = 'V25.1 A25A'"),
             ("BUILD_NAME = 'FORGE Lite V25.1 A24 - ",
              "BUILD_NAME = 'FORGE Lite V25.1 A25A - PQ field lookups raise no errors; ")):
    if s.count(a) != 1:
        raise SystemExit(f"version anchor count {s.count(a)} != 1: {a}")
    s = s.replace(a, b)
p.write_text(s, encoding="utf-8")
print("a24 applied")
