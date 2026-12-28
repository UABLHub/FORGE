# FORGE Lite lifecycle rules (a27a, RC2) — supersedes LIFECYCLE_RULES_a26c.md

Decisions: `docs/DECISIONS_2026-12-28.md` D0, D1, D2b, D5, D6 (D5 replaces D2's 3-character format).
Both lanes implement every rule below identically. Python: `assign_stable_poam_ids`, `a26c_lifecycle`,
`a27a_resolve_poam`, `a27a_resolve_baseline`, `manual_state_match_report` (block `tools/patches/a27a_block.py.txt`).
M: `fxPOAMIdCode`, `fxAssignPOAMIds`, `fxResolveManualMatches`, `fxResolveBaselineMatches`,
`fxManualDecisionsToTargets`, `fxOverlayManualState`, `fxBaselineClosure`, `fxClosureReasons`, `fxPOAMLifecycle`,
`qry_ManualState`. The rule FORGE never breaks: **it never silently attaches one finding's owner, evidence or
closure to another finding.** When it cannot tell, it says so on the row and in the counts.

## 1. Stable identity and POAM ID (D5)
- **StableIdentity** = `SourceFamily | plugin slot | Control Reference (Compliance POAM only, else empty) |
  norm_output(Plugin Output)`. The plugin slot is the Plugin ID; a row with no Plugin ID (D3 Unclassified) uses
  `NOREF:` + its title (the FindingKey's 5th segment on, `|` written `/`). Severity, CVE and title (for rows with a
  Plugin ID) are left out: Tenable feed updates change them.
- **POAM ID** = `VUL|COMP|APP - <ref> - <8 Crockford base32>`. ref: Plugin ID (COMP: Control Reference, else Plugin
  ID), runs of characters outside `A-Z a-z 0-9 . _ -` become `_`, ASCII upper case, 40 characters, `NOREF` if empty.
  Code: `h = (h * 8191 + byte) mod 1099511627689` (2^40 − 87) over the identity's UTF-16LE bytes
  (M `Text.ToBinary(t, TextEncoding.Unicode)`; a lone surrogate counts as U+FFFD), from 0; 8 digits, most
  significant first. Every intermediate is below 2^53. Non-BMP text never errors (R2 B1).
- Fixed length: it never grows, shrinks or gets a rank suffix. It changes only when the identity changes (an
  output text change gives a new ID; section 4 reports it).
- Two current rows with the same POAM ID (the same identity twice, e.g. one plugin + output under two
  severities, or a 40-bit collision) are both flagged in Flags (`Duplicate POAM ID – Manual State not applied`) and
  Manual State attaches to neither.
- POAM sheets show StableIdentity (visible; operators copy it). Hidden: ManualStateRow, ManualStateLink,
  ManualStateNotes (section 4). Cost (M): one `List.Accumulate` over ~2 bytes per identity character, on grouped
  rows only, once per refresh (`Table.Buffer` after hashing).

## 2. Status (D1, D6)
`New`, `Open`, `In Progress`, `Closed – pending verification`, `Closure not confirmed`. **No `Reopened`** (D6): a
check that passed and fails again is `New` or `Open`. Baseline Seed never drives status; it only feeds the Dev
companion's Baseline content (a seed check that fails again leaves the Baseline).
Rules are a26c's minus Reopened: valid closure request (Status starts `Closed`; Compliance: Justification not
blank / not `PASSED`; Admin Comments/Evidence; ClosureDate a date not after the run date) → pending, or not
confirmed when Last Observed is after ClosureDate; rejected request → computed status and `Rejected: <reasons>`;
`In Progress`; `Open`; else New (First Observed within NewWindowDays) or Open. Upper case is ASCII-only.

## 3. Manual State matching (D5; per POAM table)
Manual State columns: the 15 legacy ones, ClosureDate, POAM ID, **StableIdentity** (18 operator columns), then
formula columns MatchKey, MatchFingerprint (hidden) and MatchStatus. Power Query reads only the 18.
Per Manual State row (rows with no POAM ID, identity or key are ignored):
- identity = StableIdentity if filled, else the identity its POAMRowKey implies (`FindingKey|POAM|output`), so
  rc87-era rows follow their finding through severity, CVE and title changes;
- key = POAMRowKey, else ManualStateKey, else FindingKey;
- **modern** = it has a stored identity or a POAM ID starting `VUL-`/`COMP-`/`APP-` (RC1 IDs included).

Decision (first that applies):
1. identity matches 2+ rows → **Conflict**.
2. identity matches 1 row T: applied, unless its POAM ID or its key points at another row → **Conflict** (all).
3. identity matches nothing but the POAM ID matches a row → **Conflict** (the ID points at another finding).
4. stored identity matches nothing but the key matches a row → **Conflict**.
5. no identity, POAM ID matches: key matches the same single row → applied; key elsewhere → **Conflict**; no key →
   **Conflict – identity missing** (an ID is never trusted alone).
6. exact key → applied.
7. legacy A11 reattach (same FindingKey and host set, any order/case), only if the row is **not modern** (ChatGPT
   M01) → applied as "finding + host"; 2+ rows → **Conflict**.
Then: a target that is a shared-ID row → **Conflict**; 2+ rows applied to one target → all **Conflict**.
Otherwise, if nothing applied: the row's plugin (Compliance: control) — from its identity, key or POAM ID — is on a
row of this table on one of its hosts (any host if it has none) → **Still detected – ID changed** (R1 MAJOR-1).

## 4. MatchStatus reports what Power Query applied (B3)
Each POAM and the Baseline query writes, per target row: ManualStateRow (the applied row's position in
tblManualState, 1-based), ManualStateLink (`<fingerprint>|A` or `|L`), ManualStateNotes (`;<n>|<fingerprint>|C;`
conflict, `M` identity missing, `S` still detected). Fingerprint = Excel LEN of POAM ID, StableIdentity,
POAMRowKey, ManualStateKey, FindingKey, Host (IP) (raw cells) and the POAM ID itself when 1–40 characters.
MatchStatus (first that applies): blank row → blank; `Matched`; `Matched by finding + host`; `Conflict – not
applied`; `Conflict – identity missing, not applied`; `Still detected – ID changed`; tokens at this position with
another fingerprint, or this row's POAM ID / key is on a POAM table but Power Query never saw it → `Refresh needed`
(sorted, edited or added since the refresh); else `No longer detected`.
COUNTIF/COUNTIFS on the hidden columns; EXACT only in the last, guarded stale-key branch. LibreOffice, 1,000
Manual State × 5,000 POAM rows: 0.7 s full recalculation (RC1 formula on the same book: 3.5 s), 0.00 s per edit.

## 5. Compliance Baseline (D1, B4, ChatGPT M02)
A row attaches to a Baseline row from this scan whose `family|plugin|control` equals the row's (from its stored
identity, else its key), when that check fails nowhere in this scan (no open Compliance POAM source row with that
check). 2+ Baseline rows or 2+ Manual State rows → Conflict. Scanner state stays (Status `Closed`, Justification
`PASSED`). If the applied row says Closed: its evidence is carried and ClosureCheck = `Closure verified` when the
closure is valid (section 2 rules, Compliance), else `Rejected: <reasons>` — a rejected closure is never verified.
ClosureCheck comes only from this month's Manual State (never from the seed). The Dev rewrite never changes a row
applied to the Baseline (its COMP ID and identity stay; RC1 wrote BASE00001).

## 6. Dev rewrite (A11 path, Dev companion only)
A row applied to a POAM row takes that row's POAMRowKey, ManualStateKey, FindingKey, Host (IP), POAM ID and
StableIdentity; the tables are rebuilt from the rewritten rows (what the workbook and Power Query see).

## 7. Query-loaded sheets (R1 MAJOR-5)
No dropdowns on the POAM and Baseline sheets (an edit there is lost on refresh). Operator-looking columns show an
input note, and cell A1 a comment: "edit in Manual State". Colour rules and the amber unrecognized-value rule stay.
