"""a26c: stable POAM IDs (D2), lifecycle Status values, scan-verified closure (D1), "No longer detected"
(D2b), the reopened-seed parity fix (parity_rules H7) and the Manual State migration counts.

Both lanes. Binding product rules: docs/DECISIONS_2026-12-28.md. Exact rules: docs/LIFECYCLE_RULES_a26c.md.

1. POAM ID = <VUL|COMP|APP>-<ref>-<code>. ref = sanitized Plugin ID (COMP: Control Reference, else Plugin ID);
   code = Crockford base32 of one polynomial hash of the STABLE IDENTITY
   SourceFamily|Plugin ID|Control Reference (Compliance only)|norm_output(Plugin Output) (no Severity, CVE or
   title, which plugin feed updates change; FindingKey/POAMRowKey are unchanged), over UTF-16 code units:
   h = (h * 100003 + unit) mod 34359738337 (2^35 - 31). Every intermediate is below 2^53, so M's doubles are
   exact. Code is the 7 base32 digits of h (most significant first); the ID uses the first 3, and only rows
   whose 3-character ID collides get 5, then 7 characters, then "-<n>" (ordinal POAMRowKey rank). Digits are
   taken least significant first (the 3-character code is h mod 32^3).
   Hashing runs on grouped output rows only (~780 on the mirror), never on source rows.
2. Status on POAM rows: New / Open / Reopened / In Progress (operator) / Closed - pending verification /
   Closure not confirmed. New = earliest First Observed of the row within NewWindowDays (tblParameters,
   default 35) of the run date. Reopened = a Compliance row whose Baseline identity is in tblBaselineSeed.
3. Manual State gains ClosureDate and POAM ID. Matching: POAM ID first, then the exact key, then the
   A11 FindingKey + host reattach (both lanes; M uses joins). Closed + valid closure -> pending
   verification, or Closure not confirmed when the scan's Last Observed is after ClosureDate. A rejected
   closure keeps the computed status and shows "Rejected: <reasons>" in the new ClosureCheck column.
   A Compliance check that now passes carries "Closure verified" and the closure evidence on the Baseline.
4. Manual State gains two Excel formula columns (MatchKey, MatchStatus) and a count block. Power Query
   selects the operator columns only and never reads them. COM rewrites them after the output tables are
   re-created (deleting a ListObject turns references to it into #REF!).
5. qry_ComplianceBaseline anti-joins the seed against the open Compliance POAM identities (H7), as Python does.

Usage: python tools/patches/a26c_lifecycle_stable_ids.py src/forge_lite.py
(The appended code is in a26c_block.py.txt beside this script, kept as plain source for review.)
Applies to A25G (4aa396e). Refuses a second run. Does not bump VERSION.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

if "a26c:" in s:
    sys.exit("a26c: already applied")


def replace_once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        sys.exit(f"a26c: anchor '{what}' count {n} != 1")
    return text.replace(old, new)


# 1. Static build: load prior Manual State first, then build lifecycle tables in one place.
s = replace_once(s,
    "    norm = normalize_rows(raw, {}, {})\n"
    "    data = make_tables_lite(norm, baseline_seed)\n"
    "    prior_manual_state = load_prior_manual_state(baseline_book)\n"
    "    current_poams = [r for sheet in ('Vulnerability POAM', 'Compliance POAM', 'Application POAM') for r in data[sheet]]\n"
    "    migrated_manual_state = apply_manual_state_upgrade(current_poams, prior_manual_state)\n",
    "    norm = normalize_rows(raw, {}, {})\n"
    "    prior_manual_state = load_prior_manual_state(baseline_book)\n"
    "    # a26c: IDs, lifecycle Status, closures and the Manual State reattach in one pass (both lanes' rules).\n"
    "    data, migrated_manual_state = build_lifecycle_tables(norm, baseline_seed, prior_manual_state)\n",
    "static build call site")

# 2. COM prebake: rewrite the Manual State formula columns after the output tables were re-created.
s = replace_once(s,
    "        mark('REFRESH_ALL_DONE')\n",
    "        mark('REFRESH_ALL_DONE')\n"
    "        # a26c: the bindings deleted and re-created the output tables, which turns formulas that\n"
    "        # reference them into #REF!. Re-apply the Manual State formula columns and count block.\n"
    "        _a26c_post_load_formulas_com(wb, mark)\n",
    "COM REFRESH_ALL_DONE")

# 3. Integrity gate: the Compliance POAM may read the operator seed (Reopened), never the loaded Baseline.
s = replace_once(s,
    '    checks["compliance_poam_no_baseline_dependency"] = "qry_BaselineSeed" not in comp_q and "qry_ComplianceBaseline" not in comp_q\n',
    '    # a26c: the Compliance POAM reads the operator seed (tblBaselineSeed via qry_BaselineSeed) to mark\n'
    '    # Reopened rows; it must never read the loaded Compliance Baseline.\n'
    '    checks["compliance_poam_no_baseline_dependency"] = "qry_ComplianceBaseline" not in comp_q and \'Name="tblBaselineSeed"\' not in comp_q\n',
    "integrity compliance_poam_no_baseline_dependency")
gate_anchor = "    failed = [k for k,v in checks.items() if isinstance(v,bool) and not v]\n"
s = replace_once(s, gate_anchor, "    checks.update(_a26c_integrity_checks(q))\n" + gate_anchor, "integrity failed list")

# 4. The new rules (appended before main so they override earlier definitions by name).
BLOCK = Path(__file__).with_name("a26c_block.py.txt").read_text(encoding="utf-8")
s = replace_once(s, "\ndef main():\n", "\n" + BLOCK.rstrip("\n") + "\n\n\ndef main():\n", "def main")

p.write_text(s, encoding="utf-8")
print("a26c applied")
