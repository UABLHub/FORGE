"""a27b (RC2 track F2): inputs, Python/M parity and routing. Both lanes.

Closes (RC1 cross-review, history/reviews/rc1_review/CONSOLIDATED.md):
  B5  / R2 B1  surrogate-safe cut guards (fxNormOutput 500, fxMakeFindingKey 180, fxCapText) without
               Character.ToNumber on a lone UTF-16 half (fxPOAMIdCode is F1's).
  B6  / ChatGPT B05  one header-precedence contract, independent of column order and file.
  B7  / ChatGPT B06, R1 M2  the full D3 decision table (no Plugin ID and no CVE).
  MAJOR R3-3 / R1 MAJOR-4  header line = most header names in 100 lines; NOHEADER / NOIDCOLUMN / NOROWS in
               ImportStatus (both lanes); ZERO_ROUTED + all of them in GATE_RESULT input_safety.import_warnings.
  MAJOR ChatGPT M08  UTF-8 with a literal U+FFFD stays UTF-8; a stray NUL is not UTF-16.
  MAJOR ChatGPT M07  reserved metadata headers in an export become "<name> (export)" in both lanes.
  MAJOR ChatGPT M05  canonical registry covers every looked-up name (Last Observed/Seen/Found, Endpoint, Line Number).
  MAJOR R2 M2 / ChatGPT M06  Baseline host/evidence unions keep "(+N more)" and the cell limit.
  MAJOR R4 F5  clean files are parsed from the binary with the detected encoding.
  MINOR R2 m1 (date digits), m2 (UTF-16 ordinal everywhere), m3 (culture-free Text.Upper outside F1's functions),
        m4 (NewWindowDays), R4 F6 (CVE prefilter), R3-4 (Baseline route reconciliation by FindingKey).
Rules: docs/PARITY_RULES_a27b.md. The appended code is in a27b_block.py.txt beside this script.

Usage: python tools/patches/a27b_inputs_parity_routing.py src/forge_lite.py
Applies to 747336c (RC1 = A25G + a26a..a26e). Refuses a second run. Does not bump VERSION.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

if "a27b" in s:
    sys.exit("a27b: already applied")


def replace_once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        sys.exit(f"a27b: anchor '{what}' count {n} != 1")
    return text.replace(old, new)


# R2 m1: dates read ASCII digits only (M fxParseDate num, same rule).
s = replace_once(s,
    "    def num(x: str) -> Optional[int]:\n"
    "        try:\n"
    "            return int(x)\n"
    "        except Exception:\n"
    "            return None\n",
    "    def num(x: str) -> Optional[int]:\n"
    "        # a27b (R2 m1): ASCII digits only, as M fxParseDate; int() would also take ' 7', '+7', '1_0' or other scripts' digits.\n"
    "        return int(x) if x and x.isascii() and x.isdigit() else None\n",
    "parse_date num")

# R2 m2: POAM host and evidence lists sort by UTF-16 units (M Comparer.Ordinal), not code points.
s = replace_once(s,
    "        hosts = join_capped(sorted(set((safe_text(g.get('Host (IP)')) for g in grp if safe_text(g.get('Host (IP)'))))))\n"
    "        evs = join_capped(sorted(set((g.get('EvidenceVariantKey', '') for g in grp if g.get('EvidenceVariantKey')))))\n",
    "        # a27b (R2 m2): ordinal = UTF-16 code units, as M Comparer.Ordinal\n"
    "        hosts = join_capped(sorted(set((safe_text(g.get('Host (IP)')) for g in grp if safe_text(g.get('Host (IP)')))), key=_a27b_u16key))\n"
    "        evs = join_capped(sorted(set((g.get('EvidenceVariantKey', '') for g in grp if g.get('EvidenceVariantKey'))), key=_a27b_u16key))\n",
    "aggregate host/evidence sort")
s = replace_once(s,
    "    ordered = sorted(rows, key=lambda r: (-weight.get(safe_text(r.get('Severity')).upper(), 0),\n"
    "                                          safe_text(r.get('Plugin ID')), safe_text(r.get('POAMRowKey'))))\n",
    "    ordered = sorted(rows, key=lambda r: (-weight.get(safe_text(r.get('Severity')).upper(), 0),  # a27b: UTF-16 ordinal\n"
    "                                          _a27b_u16key(safe_text(r.get('Plugin ID'))), _a27b_u16key(safe_text(r.get('POAMRowKey')))))\n",
    "_lite_vuln_ordered sort")

# R4 F6 + R2 m2: CVE list prefilter and ordinal sort.
s = replace_once(s,
    "    text = safe_text(value)\n"
    "    if not text:\n"
    "        return ''\n"
    "    table = {ord(c): ' ' for c in _A26B_CVE_DELIMS}\n",
    "    text = safe_text(value)\n"
    "    if not text or 'cve-' not in text.translate(_A26B_ASCII_LOW):  # a27b (R4 F6): no CVE- head, no token\n"
    "        return ''\n"
    "    table = {ord(c): ' ' for c in _A26B_CVE_DELIMS}\n",
    "_a26b_cve_list prefilter")
s = replace_once(s, "    return '; '.join(sorted(found))\n", "    return '; '.join(sorted(found, key=_a27b_u16key))\n", "_a26b_cve_list sort")

# D3 decision table needs the row (content test).
s = replace_once(s,
    "        cls = _a26b_unclassified_reroute(_v25_classify_raw(rr, sev, cve, control, plugin, remediation), sev, plugin, cve)\n",
    "        cls = _a26b_unclassified_reroute(_v25_classify_raw(rr, sev, cve, control, plugin, remediation), sev, plugin, cve, rr)  # a27b: D3 table\n",
    "D3 call site")

# Clean-build integrity gate: a27b checks.
gate_anchor = "    checks.update(_a26c_integrity_checks(q))\n"
s = replace_once(s, gate_anchor, gate_anchor + "    checks.update(_a27b_integrity_checks(q))\n", "integrity a26c line")

# The rules (appended before main so they override earlier definitions by name).
BLOCK = Path(__file__).with_name("a27b_block.py.txt").read_text(encoding="utf-8")
s = replace_once(s, "\ndef main():\n", "\n" + BLOCK.rstrip("\n") + "\n\n\ndef main():\n", "def main")

p.write_text(s, encoding="utf-8")
print("a27b applied")
