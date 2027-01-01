# FORGE Lite: prod test runbook (updated for A27J)

Written by Gemini (2026-12-29) and reviewed by Claude. A27J updates the input-folder instructions; use an A27J workbook only after Dev verification and approval. A27E–A27F baked the input folder into the Raw Source query; editing Lite Config never changed its source.
Prod setup: Excel desktop, Power Query only, no Python, no macros, privacy levels on. Client data never leaves prod.

## 1. Steps
1. Copy `FORGE_V25_1_LITE_A27J_R01_PROD.xlsx` into a local working folder. If you can, avoid a synced OneDrive root. Put the fresh ACAS (Tenable.sc) CSV exports in their own input folder. Keep any other CSVs out of it, and close any of the exports that are open.
2. Optional: turn on Fast Data Load (Data > Get Data > Query Options > Global > Data Load). This is a per-user setting and isn't saved in the workbook.
3. Open the workbook. Set the Power Query **text parameter `pInputFolder`** (the Lite Config row is an instruction, not an editable source setting):
   - Data > Queries & Connections; edit `qry_RawSource` to open Power Query Editor.
   - On the editor's Home tab, select **Manage Parameters** > Manage Parameters. Select `pInputFolder` and enter the full source folder path (for example `C:\FORGE_In\2026-12`) in **Current Value**, without quotes. Click OK, then **Close & Load**. If this triggers a refresh, apply the privacy prompts in step 5 and time the later Refresh All separately.
   - Alternatively, use **Data > Get Data > Data Source Settings > Change Source** (available options vary by Excel build); if this accepts the changed folder, verify that `pInputFolder` also holds the intended folder and that `qry_RawSource` still uses `Folder.Files(pInputFolder)`. If not, use Manage Parameters. Do not hand-edit M or change connection-only queries to sheet loads.
   - Verify parameter persistence after Save and Reopen. During native validation, use a copied mirror folder at a different path so that the original baked path does not accidentally make the test pass. Confirm privacy ON and macros absent.
4. Open Data > **Queries & Connections**. Leave it docked so you can see the six loaded queries, the connection-only transformations, and the literal-only parameter. Do not load the parameter or supporting queries into sheets.
5. Start a stopwatch, then click Data > **Refresh All**. The first time, Excel asks for privacy levels:
   - Input folder (File/Folder): **Organizational** > Save.
   - Current workbook: **Organizational** > Save.
   - Never choose "Ignore privacy levels" or Public.
   - If it asks for credentials: Windows > use my current credentials > Connect.
6. Excel reports query errors in three places: a warning icon in the Queries & Connections pane (hover over it for the text), a pop-up dialog (copy the message before you close it), and the status bar. A failed query shows "Download failed" or "Load failed".

## 2. Pass/fail checks after the refresh
| Check | PASS | FAIL |
|---|---|---|
| Query status | All 6 loaded queries show "N rows loaded". Normalized Source and Route Reconciliation show "Connection only". | Any error icon, "Download failed", or a refresh that hangs |
| Row counts | Raw Source has rows. The other sheets have counts that make sense for the input. A count of 0 is fine if the input really has none of that kind. | Raw Source has 0 rows, or a POAM sheet drops to 0 when it shouldn't |
| Excel errors | No real error values (#REF!, #N/A, #VALUE!, #NAME?, #DIV/0!) on the Executive Summary or in any table | Any real error value |
| Summary | The Executive Summary totals agree with the table row counts | The summary shows 0 while a table has rows |
| Save and reopen | The file saves and reopens with no repair prompt | "We found a problem with some content" |

Claude's note on the error check: scan text can contain the literal text "#N/A", so a Ctrl+F match is not necessarily an error. A real error value shows Excel's green error triangle and its error tooltip, and IFERROR treats it as an error. Literal text does neither.

### Interpreting the revised A27J outputs

- High severity is orange (black text); Critical remains red. The conditional formatting survives refresh.
- Info vulnerability records are source-only, even when a Plugin ID and scanner CVE are present. Info compliance records still go to Baseline. Scanner-closed Vulnerability/Application records have not been reclassified as informational.
- A scanner-supplied CVE remains in CVE. If absent, context CVEs found in scanner identification/description text are displayed in Referenced CVEs, with CVE Source identifying Scanner, Referenced in text or blank. Context does not supply the finding identifier. Context text is not searched again if a scanner CVE is available.
- The live **Not on any POAM** card subtracts genuine current-run counted source records on the three POAMs, Baseline and Needs Classification from Raw Source rows. The Baseline's historic seed counts do not count as current source records. The separate Info / Closed by scan / Other breakdown is **as of build**, not a live Info count; retargeting or refreshing does not update that text.

## 3. What's safe to report back
- Total refresh time in seconds, from clicking Refresh All until all 6 queries show rows and the status bar is idle
- How many CSVs were in the input folder and their total MB
- The row count for each of the 6 tables
- PASS or FAIL for each check in section 2, and how many error cells you found
- Error messages, with only the error class kept (Formula.Firewall, DataSource.Error, Expression.Error). Replace hostnames, IPs, usernames, client folder names, Plugin Text and finding titles with [REDACTED].
- The Excel build number (File > Account > About Excel) and the Windows region/locale setting

## 4. Failures that only show up in prod
| Cause | What you see | What to do |
|---|---|---|
| Path with spaces, or a UNC share | DataSource.Error "could not find a part of the path", or a failed authentication prompt | Copy the CSVs to a short local path and point `pInputFolder` at it through Manage Parameters |
| File locked (open in another program, or antivirus scanning) | "The process cannot access the file…" | Close the files and wait a few seconds after copying |
| Group policy controls privacy levels | The privacy-level choice is greyed out or locked, and you get Formula.Firewall errors | Report exactly what you see. Your admin controls this setting. |
| Different Excel build or locale | Expression.Error on M functions, or error cells in date or number columns | Report the build number and the locale |
| Stray files in the input folder | Raw Source errors, or non-ACAS rows in the tables | Keep only ACAS exports in the folder |
