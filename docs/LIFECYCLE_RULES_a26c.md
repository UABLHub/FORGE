> **Superseded by `docs/LIFECYCLE_RULES_a27a.md` (RC2, a27a).** D5 replaced the 3-character IDs and rank suffixes,
> D6 removed Reopened, and B3 changed MatchStatus. Kept for history only.

# FORGE Lite lifecycle rules (a26c, RC1)

These rules apply to the Python lane (`build_lifecycle_tables`, `a26c_lifecycle`, `assign_stable_poam_ids`)
and the Power Query lane (`fxPOAMLifecycle`, `fxAssignPOAMIds`, `fxPOAMIdCode`, `fxBaselineClosureVerified`,
`qry_ComplianceBaseline`) identically. Source of the decisions: `docs/DECISIONS_2026-12-28.md` (D0, D1, D2, D2b).
FORGE has no history. The only inputs are this month's exports, the operator tables (Manual State,
Baseline Seed, Parameters) and the run date (the refresh date in prod).

## 1. POAM ID (D2)

`<prefix>-<ref>-<code>`

- prefix: `VUL` (Vulnerability POAM), `COMP` (Compliance POAM), `APP` (Application POAM).
- ref: Plugin ID. COMP uses the Control Reference, or the Plugin ID when it has none. Sanitized: every run of
  characters outside `A-Z a-z 0-9 . _ -` becomes one `_`, upper-cased, cut at 40 characters, `NOREF` if empty.
- code: a hash of the row's **stable identity**, not of POAMRowKey:
  `SourceFamily | Plugin ID | Control Reference (Compliance only, else empty) | norm_output(Plugin Output)`
  (SourceFamily is the first segment of FindingKey; norm_output is the same per-host output text the
  grouping uses). It leaves out Severity, CVE and title, because Tenable plugin feed updates re-rate
  severity, add CVEs and edit synopses: POAMRowKey then changes, the POAM ID does not. On the mirror the
  stable identity is unique on every output row exactly where POAMRowKey is (560/560, 123/123; edge
  fixture too), so no extra field is needed. FindingKey and POAMRowKey themselves are unchanged.
  Hash, over the identity's UTF-16 code units: `h = (h * 100003 + unit) mod 34359738337`
  (2^35 - 31, prime), starting at 0. Every intermediate is below 2^53, so M's doubles are exact.
  The 7-character code is h in Crockford base32 (`0123456789ABCDEFGHJKMNPQRSTVWXYZ`), **least significant
  digit first**. The ID normally uses the first 3 characters.
- Collisions, within one POAM table: rows with the same `<prefix>-<ref>-<3 chars>` use 5 characters; those
  that still share 5 use all 7; rows with the same full hash get `-1`, `-2`... by ordinal (UTF-16) POAMRowKey
  order. Only the colliding rows change. IDs stay unique: the code segment never contains `-`, so two equal
  IDs need an equal ref and code (a rank suffix could only clash after 100 or more full-hash collisions).
- The ID depends on the row's own Plugin ID / Control Reference and POAMRowKey, never on row order, run date
  or other rows (except colliding rows). Row order is unchanged (the existing ordinal sort).
- Cost (M): computed on the grouped output rows only (560 + 123 + 0 on the mirror, average key 170 characters,
  ~113k accumulator steps), never on the 10,923 source rows. Estimated < 1 s natively over the three POAM loads.
- The mirror has no collisions (all 683 IDs use 3 characters).
- The ID changes only if the Plugin ID, the Control Reference (Compliance) or the normalized output changes.
  If two POAM rows ever share a stable identity (the same plugin and output under two severities in one
  scan), the full-hash rule gives them `-1`/`-2` by POAMRowKey order: IDs stay unique.
- Both lanes assign the ID on the grouped rows before Manual State is matched (row order does not matter).

## 2. Status on POAM rows

Values: `New`, `Open`, `Reopened`, `In Progress`, `Closed – pending verification`, `Closure not confirmed`.
The Baseline keeps `Closed`. The first rule that applies wins:

1. **Valid closure request**: the matched Manual State row's Status starts with `Closed` (case-insensitive, so a
   copied `Closed – pending verification` also counts) **and** every check passes:
   - Compliance POAM only: Justification is not blank and not `PASSED`;
   - Admin Comments/Evidence is not blank (after the Manual State carry);
   - ClosureDate is present, is a date (a date cell, `yyyy-mm-dd`, `m/d/yyyy` or `Mon d, yyyy`; the
     fxParseDate rules), and is not after the run date.
   Then: if the row's Last Observed (latest Last Observed of its source rows) is after ClosureDate →
   `Closure not confirmed`; otherwise → `Closed – pending verification` (the row stays on its POAM).
2. **Rejected closure request** (Closed but a check fails): the computed status (rule 5), and ClosureCheck
   shows the reasons.
3. Manual State Status `In Progress` → `In Progress`.
4. Manual State Status `Open` → `Open`.
5. Computed (anything else, including no Manual State row and the legacy `Open (New)`):
   - Compliance POAM row whose Baseline identity (`CTRL|<control>|PLUGIN|<plugin>`, else `FINDING|<FindingKey>`)
     is in tblBaselineSeed → `Reopened`;
   - else the earliest parsed First Observed of the row's source rows is on or after run date − NewWindowDays
     → `New`;
   - else `Open` (also when no First Observed date parses).

NewWindowDays is a tblParameters row (Lite Config sheet), default 35. A value that is not a whole number
from 0 to 3650 uses 35.

SLAStatus: `Closed` for `Closed – pending verification`, else the due-date rule on the row's DueDate (unchanged).

## 3. ClosureCheck column (all three POAMs and the Compliance Baseline)

| Value | Where | Meaning |
|---|---|---|
| (blank) | any | no closure request |
| `Pending verification` | POAM | valid closure; the scan's Last Observed is on or before ClosureDate |
| `Pending verification – scan has no Last Observed` | POAM | valid closure; the export has no Last Observed column, so FORGE can't tell |
| `Not confirmed` | POAM | valid closure; the scan saw it after ClosureDate |
| `Rejected: <reasons>` | POAM | reasons in this order, joined by `; `: `Justification missing or PASSED` (Compliance), `Admin Comments/Evidence missing`, `ClosureDate missing` / `ClosureDate is not a date` / `ClosureDate is in the future` |
| `Closure verified` | Baseline | the check passes in this scan and its Manual State row says Closed; Admin Comments/Evidence carries the Manual State evidence |

Vulnerabilities and applications: closure is verified when the finding is absent from the scan. The Manual
State row then shows `No longer detected` (section 5) with its Status `Closed`.

## 4. Reopened findings (parity H7)

A finding that fails again leaves the Baseline: both lanes drop a seed row whose identity is open on the
Compliance POAM (M: a LeftAnti join of the seed against the open Compliance identities from Normalized
Source), and the POAM row is `Reopened`.

## 5. Manual State matching and the formula view (D2b, migration)

Manual State columns: the 15 existing operator columns, then `ClosureDate` and `POAM ID` (informational,
for "No longer detected"), then two **Excel formula** columns, `MatchKey` (hidden) and `MatchStatus`.
Power Query selects the 17 operator columns by name and never reads the formula columns.

Matching a Manual State row to a POAM or Baseline row (both lanes, per table):
1. its **POAM ID** equals exactly one current row's POAM ID (POAM tables only; the Baseline has no ID);
2. else the exact key (POAMRowKey, else ManualStateKey, else FindingKey);
3. else a unique FindingKey + host-set match (the A11 old-key reattach).
For each target the highest rule wins; two proposals at that rule apply nothing. The POAM ID rule makes
notes survive plugin feed updates; rules 2 and 3 keep existing prod rows (which have no POAM ID) attached.
M implements it with three joins (no per-row table scans).

`MatchStatus` (formula, per row; key = MatchKey):

| Value | Rule |
|---|---|
| (blank) | no key |
| `Matched` | the POAM ID is in a POAM table's POAM ID column (EXACT), or the key is a POAMRowKey (EXACT, case-sensitive) in tblVulnerabilityPOAM, tblCompliancePOAM, tblApplicationPOAM or tblComplianceBaseline |
| `Duplicate key – not applied` | as Matched, but two or more Manual State rows have this POAM ID (or this key, when matched by key) |
| `Matched by finding + host` | no exact key, but FindingKey (EXACT) and Host (IP) (same text, any case) equal a row in those tables |
| `No longer detected` | otherwise |

Known limit: Power Query compares host **sets** (order, case and spacing ignored); the formula compares the
Host (IP) text. A row that Power Query reattached by host set may show `No longer detected` if its Host (IP)
text differs. The Dev build rewrites reattached rows to their current key, so they show `Matched`.

The count block to the right of the table (Excel formulas) shows: rows with a key, reattached, no longer
detected, duplicate keys, closures rejected / pending / not confirmed / verified.

The COM prebake re-applies these formulas after it re-creates the output tables (deleting a table turns
references to it into `#REF!`). The Dev gate compares MatchStatus with the Python build's expectation
(`metrics.manual_state_match.statuses` in the GATE_RESULT JSON).

## 6. Fields for the Executive Summary (W4)

- Rejected closures: `COUNTIF(tbl<Vulnerability|Compliance|Application>POAM[ClosureCheck],"Rejected*")`, summed.
- Pending verification: same with `"Pending verification*"`. Not confirmed: `"Not confirmed"`.
- Closure verified: `COUNTIF(tblComplianceBaseline[ClosureCheck],"Closure verified")`.
- Status counts: `COUNTIF(tbl...POAM[Status],"New")`, `"Reopened"`, `"Closure not confirmed"`, and so on.
- No longer detected: `COUNTIF(tblManualState[MatchStatus],"No longer detected")`.
  Reattached: `COUNTIF(...,"Matched")+COUNTIF(...,"Matched by finding + host")`. Duplicates: `"Duplicate key – not applied"`.
- Python values for the static summary: `manual_state_match_report(manual_rows, data)` → `counts`, `closure_checks`.
- Formulas on other sheets that reference the loaded tables directly need the same COM re-apply step
  (`_a26c_post_load_formulas_com` shows the pattern).
