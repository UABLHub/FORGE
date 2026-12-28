# Product decisions, Steven, 2026-12-28 01:08 ET

Binding for all three AIs. These close the questions from the 2026-12-28 swarm review.

## D0. The prod workbook never returns to Dev (hard constraint)
It holds real client data that can't leave the client's prod environment. So:
- Every month-to-month memory (closures, justifications, IDs, statuses) must live **in the prod
  workbook** and work with Power Query only: no Python, no macros, privacy on.
- The Dev `--baseline-book` / companion carry-forward is a Dev convenience only. Never design prod
  behaviour around it. (Swarm product finding #4 is closed: by design.)
- Manual State (an operator-typed table) is the memory. Power Query may read it: it is
  entered by people, not loaded by a query, so the no-read-back rule is not broken. Nothing may
  read back a query-loaded table.
- **Key stability is a hard requirement.** If a FORGE version changes how POAMRowKey is built,
  every Manual State row in prod is orphaned, with no way to repair it from Dev. Any key change needs a
  documented migration and a reattach path (as A11 did for rc87–rc89).
- A new FORGE version reaches prod as a fresh template. The operator copies their Manual State
  table into it. That step needs a short runbook, and FORGE must show how many rows reattached and
  how many were orphaned.
- Real-data defects can't be reproduced on Dev from prod files. Diagnostics must be
  count-only or header-only (nothing sensitive), so they can leave prod.

## D1. Closures are scan-verified (option 1A)
- An operator closure (Manual State) marks the row "Closed – pending verification". It stays on its POAM.
- On the next refresh with new exports: if the scan shows the check passing, the row routes to the
  Baseline on its own and carries the closure note ("closure verified"). If the scan still shows it
  failing, the row is flagged "closure not confirmed". Vulnerabilities: closure is verified
  when the finding no longer appears in the scan.
- A rejected closure (missing justification and so on) is always visible: a flag on the row and a count on
  the Executive Summary. Nothing is dropped silently.

## D2. POAM IDs are stable for life (option 2A)
- A finding keeps its ID across months. IDs are never reused. Rows carry real status values.
- **Format (chosen 01:20 ET): Plugin ID plus a short code computed from the finding**, e.g.
  `VUL-19506-K7Q`, `COMP-V-220706-A4R`. It needs no history and no operator step: the same finding gives the same ID
  every month. The code is a deterministic hash of POAMRowKey, implemented identically in Python
  and M (M has no SHA, so use an integer rolling hash that stays under 2^53). FORGE detects
  collisions and lengthens the code when it finds one. Depends on POAMRowKey stability (D0).

## D2b. "No longer detected" comes from Manual State
- Steven's model: Dev is only for development and testing. All operational work (categorizing,
  POAMing, closures) happens in prod, in the same workbook, refreshed each month with new exports.
- A refresh replaces the POAM tables with the new scan's results. Power Query can't see last
  month's rows (that would be a read-back of its own output). So FORGE's only memory of the
  past is what operators typed into Manual State.
- Therefore: any finding with a Manual State row that is absent from the new scan is listed as
  "No longer detected" (with its ID, its last note and its closure status). Findings nobody touched
  that disappear are not listed. No monthly manual step. (Claude's default; Steven may revisit.)

## D3. Unclassified rows are never hidden (option 3C)
- Critical and High with no Plugin ID or CVE go to the Vulnerability POAM with an "Unclassified –
  no Plugin ID" flag and a severity-based due date.
- Medium and below go to Needs Classification. That sheet is visible and its count is on the Executive Summary.

## D4. Severity stays words; numbers are a fallback
- The primary input is the Severity words (Critical/High/Medium/Low/Info).
- Fallback, if numbers ever appear: Tenable's 0–4 scale (0 Info, 1 Low, 2 Medium, 3 High, 4 Critical),
  Nessus Risk Factor "None" = Info. Any row that used the fallback is flagged so it can be seen.
  This replaces the current 1–5 reading, which is wrong whenever it is used.

## Decisions after the RC1 cross-review (Steven, 2026-12-28 ~16:00 ET)
Context: `history/reviews/rc1_review/CONSOLIDATED.md` (5 Claude reviewers, ChatGPT with an independent
verifier, Gemini; unanimous HOLD on RC1 because of lifecycle integrity).

### D5. POAM ID: fixed 8-character code, never trusted alone (supersedes D2's 3-character format)
- Format `VUL-<Plugin ID>-<8 Crockford base32>`, `COMP-<Control Reference or Plugin ID>-<8>`, `APP-<Plugin ID>-<8>`.
  Fixed length: it never grows, shrinks or swaps, and has no rank-based suffix.
- The ID is a display label. Manual State also stores the full stable identity; a Manual State row
  attaches by ID only if its stored identity equals the target's. An ID match whose identity disagrees,
  two rows claiming one finding, or one row matching several findings → **"Conflict – not applied"**,
  visible on the row and counted on the Executive Summary. Never transfer silently.
- Two current findings with the same stable identity → both visibly flagged; no ID is assigned by rank.

### D6. Drop the "Reopened" status
- A compliance check that fails again shows as Open (or New). No monthly paste step.
- Baseline Seed stays only for the Dev companion; prod logic must not depend on it for status.

### D7. Next Dev run: the usual mirror test data only
- Lifecycle (closures, IDs, Manual State matching) is verified here by tests and fixtures, not natively,
  until Steven chooses otherwise. Claude keeps an optional lifecycle fixture ready to run with `-InputDir`.

### D8. Dispositions (False Positive / Risk Accepted): deferred to the next round.

### D9. Priority: a successful Power Query run first; parity later (Steven, 2026-12-28 18:01 ET)
- Pause maintaining parity across the FORGE lanes (Python, Power Query, VBA). The priority is: the
  prebake builds the workbook with every PQ query properly in place; those queries refresh
  successfully on the Dev box; then the same workbook refreshes successfully in prod.
- Gate consequence: Python-vs-PQ parity becomes ADVISORY (reported, never a failure). A run fails only
  on PQ health: a query or refresh error; a loaded table missing, unbound or not refreshed by Refresh All;
  Excel error values in outputs or the summary; privacy off; macros present; time budgets exceeded.
- Lifecycle findings from the RC2 review (V1 M1–M5) and parity minors go to the backlog, after prod.
- Work split: ChatGPT and Gemini do the building and detailed review; Claude's agents do only
  high-level code and logic review; Claude orchestrates.
