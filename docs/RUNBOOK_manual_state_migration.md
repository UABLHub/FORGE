# Runbook: move Manual State into a new FORGE version (prod)

A new FORGE version reaches prod as a fresh workbook. Your closures, owners, milestones and notes live
only in the **Manual State** table of your current workbook. Copy them across once, then check the counts.
Nothing here needs macros, Python or Dev; the workbook never leaves prod.

## Before you start
- Keep the old workbook open (read-only is fine) and do not delete it until step 5 passes.
- Put this month's exports in the input folder the new workbook uses (Lite Config, InputFolder).

## 1. Copy from the old workbook
1. Open the old workbook, sheet **Manual State** (unhide it if needed: right-click a sheet tab, Unhide).
2. Select the data rows of the table, **from the first column (FindingKey) to Host (IP)**, the first 15 columns.
   If the old table already has ClosureDate and POAM ID, include them (17 columns).
   Do not copy MatchKey, MatchStatus or the count block.
3. Copy (Ctrl+C).

## 2. Paste into the new workbook
1. Open the new workbook, sheet **Manual State**.
2. Click cell **A2** (the first data cell under FindingKey).
3. Paste values: Home > Paste > Paste Values (Ctrl+Alt+V, V, Enter). The table grows to fit, and the
   MatchKey and MatchStatus columns fill in by themselves.
4. If a column header in the old table was in a different order, paste column by column under the
   matching header instead.

## 3. Fill POAM ID (new in RC1, recommended)
Rows from an older version have no POAM ID; they still attach by their keys this month. After the first
refresh, copy each POAM row's POAM ID into the POAM ID cell of its Manual State row (or, for new notes,
always copy the POAM ID with the keys). From then on the note follows the POAM ID, so it survives Tenable
plugin feed updates that re-rate severity, add CVEs or edit titles (those change POAMRowKey, not the ID).
Migration effect: POAM IDs change format once (VUL00001 becomes VUL-<plugin>-<code>); anything that cited an
old ordinal ID must be re-cited once. The new IDs do not change month to month.

## 4. Add closure dates (new in RC1)
A closure now needs **ClosureDate** (the date you fixed it), Status `Closed`, and evidence in
Admin Comments/Evidence (Compliance also needs a Justification other than PASSED). For each Closed row
from the old workbook, type the date you closed it in ClosureDate (yyyy-mm-dd). Without it the POAM row
shows `Rejected: ClosureDate missing` in ClosureCheck.

## 5. Refresh
Data > Refresh All. Wait until Excel is no longer refreshing.

## 6. Check the counts (right of the Manual State table)
| Cell label | What it should show |
|---|---|
| Manual State rows with a key | the number of rows you pasted |
| Reattached to a current row | the rows whose finding is still in this month's scan |
| No longer detected (orphaned) | findings that are gone from the scan; for a Closed row this is the scan confirming the fix |
| Duplicate key - not applied | should be 0; if not, filter MatchStatus for it and keep one row per key |
| Closures rejected (all POAMs) | rows to fix; filter ClosureCheck = Rejected* on each POAM |

Then:
- Reattached + No longer detected + Duplicate key = rows with a key.
- **If almost every row is "No longer detected" after an upgrade, stop**: the new version may build keys
  differently. Keep the old workbook, and send only the counts (not the data) to the FORGE maintainers.
- Spot-check two POAM rows you know: owner, milestones and status carried over.

## 7. Finish
Save the new workbook. Keep the old one until next month's refresh also shows the expected counts.

Only counts and header names may leave prod. Never send keys, hosts or notes.
