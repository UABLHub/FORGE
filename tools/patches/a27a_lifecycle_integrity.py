"""a27a (RC2 F1): lifecycle integrity. FORGE must never silently attach one finding's owner, evidence or
closure to another finding. Both lanes. Binding decisions: docs/DECISIONS_2026-12-28.md D5, D6 (and D1, D2b).
Exact rules: docs/LIFECYCLE_RULES_a27a.md.

1. POAM ID (D5; RC1 B1/B2, R2 B1): <VUL|COMP|APP>-<ref>-<8 Crockford base32>, the code a 40-bit hash of the
   stable identity (family | Plugin ID | Control Reference for compliance | normalized output):
   h = (h * 8191 + byte) mod (2^40 - 87) over the UTF-16LE bytes (M: Text.ToBinary(t, TextEncoding.Unicode),
   so non-BMP text never errors). Fixed length, no collision extension, no rank suffix. Rows that share an ID
   are flagged ("Duplicate POAM ID - Manual State not applied") and Manual State attaches to none of them.
   POAM tables gain a visible StableIdentity column; Manual State gains a StableIdentity operator column.
2. Manual State matching (D5, ChatGPT M01): identity first (stored, else implied by the row's POAMRowKey),
   cross-checked against the POAM ID and the key; then the exact key; then the A11 finding + host reattach,
   never for a row with a modern POAM ID or a stored identity. An ID with no identity behind it is not
   applied ("Conflict - identity missing"); ambiguous targets, two rows on one finding, and ID / identity / key
   pointing at different findings give "Conflict - not applied". Never applied, always visible and counted.
3. MatchStatus reports what Power Query applied (B3, R2 design): every POAM / Baseline query emits hidden
   ManualStateRow (the applied row's position), ManualStateLink (its fingerprint and rule) and
   ManualStateNotes (conflict / identity-missing / still-detected tokens). The formula reads them with
   COUNTIF/COUNTIFS (no EXACT across tables except a guarded stale-row check) and says "Refresh needed" when
   the row was edited or moved since the refresh. "Still detected - ID changed" (R1 MAJOR-1) when the plugin
   (control) is still on one of the row's hosts under another identity.
4. Closures (B4, ChatGPT M02): the Baseline attaches by family|plugin|control (ID-only compliance closures with
   a stored identity verify; a title change loses nothing), only when the check fails nowhere in this scan;
   ClosureCheck is "Closure verified" or "Rejected: <reasons>" (never verified for a rejected closure);
   the Baseline never rewrites the Manual State row's POAM ID.
5. D6: no Reopened status (Python, M, dropdowns, colours, paint list); the Compliance POAM no longer reads
   Baseline Seed. The seed anti-join stays (Dev companion content only).
6. R1 MAJOR-5: no dropdowns on query-loaded sheets (static and COM); an input note and an A1 comment point to
   Manual State. R4 F1/F3: Table.Buffer on the grouped table the matcher and overlay read, and inside
   fxAssignPOAMIds after hashing.

Usage: python tools/patches/a27a_lifecycle_integrity.py src/forge_lite.py
(The appended code is in a27a_block.py.txt beside this script, kept as plain source for review.)
Applies to 747336c (RC1 = A25G + a26a..a26e). Refuses a second run. Does not bump VERSION.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

if "a27a:" in s or "a27a (RC2 F1)" in s:
    sys.exit("a27a: already applied")
if "_a26c_post_load_formulas_com" not in s or "def a26c_manual_state_formulas" not in s:
    sys.exit("a27a: needs a26c (RC1); this is not 747336c")


def replace_once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        sys.exit(f"a27a: anchor '{what}' count {n} != 1")
    return text.replace(old, new)


# 1. COM visuals: no dropdown on query-loaded sheets (an edit there is lost on refresh); an input note instead.
s = replace_once(s,
    "                rng.Validation.Add(3, 1, 1, _DROPDOWN_LISTS[h])\n"
    "                rng.Validation.IgnoreBlank = True\n"
    "                rng.Validation.InCellDropdown = True\n",
    "                # a27a (R1 MAJOR-5): no dropdown on a query-loaded sheet; a note points to Manual State.\n"
    "                _a27a_input_note_com(rng)\n",
    "COM list validation")

# 2. D6: the legacy VBA paint list no longer knows Reopened.
s = replace_once(s, '"TECHNICAL DEPENDENCY","REOPENED"', '"TECHNICAL DEPENDENCY"', "VBA REOPENED paint case")

# 2b. D6: the legacy (rc9) LifecycleState never says Reopened either (Lite passes no history, so it never fired).
s = replace_once(s,
    "        elif prior_status == 'Closed' and row['Status'] != 'Closed':\n            row['LifecycleState'] = 'Reopened'\n",
    "        elif prior_status == 'Closed' and row['Status'] != 'Closed':\n            row['LifecycleState'] = 'Continuing'  # a27a (D6): no Reopened\n",
    "legacy LifecycleState Reopened")

# 3. The new rules (appended before main so they override earlier definitions by name).
BLOCK = Path(__file__).with_name("a27a_block.py.txt").read_text(encoding="utf-8")
s = replace_once(s, "\ndef main():\n", "\n" + BLOCK.rstrip("\n") + "\n\n\ndef main():\n", "def main")

p.write_text(s, encoding="utf-8")
print("a27a applied")
