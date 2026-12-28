# Runbook: Manual State in prod (monthly use, and moving to a new FORGE version)

Updated for RC2 (a27a). Rules: `docs/LIFECYCLE_RULES_a27a.md`.

Manual State is the workbook's only memory: owners, milestones, statuses, closures and notes live there.
The POAM and Compliance Baseline sheets are rebuilt by every Refresh All: **anything typed on them is lost**.
Those sheets have no dropdowns and show a note ("edit in Manual State") to remind you.
Nothing here needs macros, Python or Dev; the workbook never leaves prod.

## A. Every month: record work on a finding
1. On the POAM sheet, find the finding. Copy its **POAM ID** and its **StableIdentity** (the column just
   before Flags). If you can, also copy FindingKey, POAMRowKey and Host (IP) (hidden columns: right-click the
   column headers, Unhide). The ID and the identity are what make the row follow the finding; the keys help an
   older row and are optional.
2. On **Manual State**, go to the first empty row of the table and paste values (Ctrl+Alt+V, V) into the matching
   columns: POAM ID, StableIdentity (and the keys if you copied them).
3. Type Status (`Open`, `In Progress` or `Closed`), AssignedTo, Milestones and Updates, Admin Comments/Evidence.
   For a closure also type **ClosureDate** (the date you fixed it), the evidence, and for Compliance a
   Justification other than PASSED.
4. One Manual State row per finding. Two rows for one finding are both refused (Conflict).
5. Data > Refresh All. Read **MatchStatus** on your row (section D). MatchStatus shows what the last Refresh All
   applied; after you sort, add or edit rows it says `Refresh needed` until you refresh again.

## B. Move Manual State into a new FORGE version
1. Keep the old workbook open (read-only is fine) until step B5 passes. Put this month's exports in the input
   folder the new workbook uses (Lite Config, InputFolder).
2. In the old workbook, sheet **Manual State**, select the data rows from the first column (FindingKey) through
   the last operator column: Host (IP) (15 columns, A25G and earlier), POAM ID (17, RC1) or StableIdentity (18, RC2).
   Do not copy MatchKey, MatchFingerprint, MatchStatus or the count block. Copy.
3. In the new workbook, sheet **Manual State**, click **A2** and paste values (Ctrl+Alt+V, V, Enter). The table
   grows; the formula columns fill in by themselves. If an old header order differs, paste column by column.
4. Closures from before RC1 need **ClosureDate** (yyyy-mm-dd); without it the closure shows
   `Rejected: ClosureDate missing`.
5. Data > Refresh All, then check the counts (section C).
6. After the first refresh, for each row, copy the current **POAM ID and StableIdentity** from its POAM row into
   it (section A step 1). Older rows still attach by their keys, but only rows with an identity are safe from
   key changes.

What changes between versions:
- **POAM IDs changed format once in RC2**: `VUL-<plugin>-<8 characters>` (RC1 used 3, sometimes 5 or 7, plus a
  rank). Anything that cited an RC1 or older ID (eMASS, tickets) must be re-cited once; RC2 IDs then stay fixed
  as long as the scanner's output text for the finding stays the same.
- An RC1 row with only its old POAM ID (no keys, no identity) cannot attach; it shows `Still detected – ID
  changed` if the plugin is still on the POAM, else `No longer detected`. Re-link it (section A step 1).
- A row from A25G or earlier whose old POAMRowKey has an accented or other non-ASCII letter after `|POAM|` cannot
  match by key (keys are now ASCII upper case). It reattaches by finding + host; if it shows
  `No longer detected` while the finding is on the POAM, paste the current POAMRowKey (or better, the POAM ID and
  StableIdentity). (ChatGPT M03; `docs/PARITY_RULES_a27b.md` §7.)

## C. The counts (right of the Manual State table)
| Label | Meaning |
|---|---|
| Manual State rows in use | rows with a POAM ID, identity or key |
| Reattached to a current row | `Matched` + `Matched by finding + host` |
| No longer detected | the finding is gone from this scan. For a vulnerability with a valid closure this is the scan confirming the fix (D1/D2b). |
| Still detected - ID changed (re-link) | the scanner changed the finding's output text, so its ID changed; the plugin is still on the row's host. Copy the new POAM ID and StableIdentity into the row. **Not** a confirmed fix. |
| Conflict - not applied (fix the row) | FORGE refused to guess (section D). Nothing was applied. |
| Refresh needed | the row was sorted, added or edited after the last refresh |
| Closures rejected / pending / not confirmed | ClosureCheck on the POAM sheets |
| Closures verified (Baseline) / rejected (Baseline) | ClosureCheck on the Compliance Baseline |

Rows in use = Reattached + No longer detected + Still detected + Conflict + Refresh needed.
**If almost every row is `No longer detected` after an upgrade, stop**: keep the old workbook, and send only the
counts (not the data) to the FORGE maintainers. Spot-check two POAM rows you know: owner, milestones and status.

## D. MatchStatus values and what to do
| MatchStatus | Meaning | What to do |
|---|---|---|
| `Matched` | applied by identity, by the POAM ID backed by the key, or by the exact key | nothing |
| `Matched by finding + host` | an old row (no ID, no identity) reattached by finding and host | copy POAM ID + StableIdentity into it |
| `Conflict – not applied` | two rows claim one finding; or the row's ID, identity and key point at different findings; or the finding appears twice in the scan (`Duplicate POAM ID` in Flags) | keep one row per finding and make its ID, identity and keys come from the same POAM row |
| `Conflict – identity missing, not applied` | only a POAM ID; an ID is never trusted alone | add the StableIdentity (or POAMRowKey) from the POAM row |
| `Still detected – ID changed` | see section C | re-link |
| `Refresh needed` | edited, sorted or added since the refresh | Refresh All |
| `No longer detected` | the finding is not in this scan | for a closure: done (vulnerability) or see the Baseline (compliance) |

A Compliance closure is verified on the **Compliance Baseline** when the check passes in this scan and fails on
no host: ClosureCheck `Closure verified`. A rejected closure (missing date, evidence or justification) shows
`Rejected: …` there instead, never `Closure verified`. There is no "Reopened" status: a check that fails again is
New or Open.

## E. Finish
Save the workbook. When moving versions, keep the old workbook until next month's refresh also shows the
expected counts. Only counts and header names may leave prod. Never send keys, hosts or notes.
