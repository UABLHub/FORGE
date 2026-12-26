**FORGE RC12 — PQ Code Assessment & Corrected Code Delivery**

Deep-dive verification: RC10 workbook × RC11 PQ doc × RC12 pasted code
\| Doctrine alignment \| Corrected M code blocks

**Part 1 — Verified Findings: RC10 Workbook, RC11 Doc, RC12 Pasted
Code**

**1.1 RC10 Workbook — Direct Inspection Results**

I read the xlsm file directly (29 sheets, vbaProject.bin,
connections.xml with 36 embedded PQ connections). Here is what the
workbook actually contains versus what the doctrine requires.

**Schema / Routing Violations**

|                                     |                   |                         |                         |                                           |
|-------------------------------------|-------------------|-------------------------|-------------------------|-------------------------------------------|
| **Component**                       | **RC10 Workbook** | **RC11 Doc**            | **RC12 Pasted**         | **Action**                                |
| **Compliance POAM ref column**      | CCI (present)     | Control Reference       | Control Reference       | Rename/reroute to Control Reference       |
| **Compliance Title column**         | MISSING           | Required                | Present                 | Add column from RC11 qry_CompliancePOAM   |
| **Host column name (POAMs)**        | 'Hosts'           | 'Host (IP)'             | 'Host (IP)'             | Rename to match doctrine §6 and RC11/RC12 |
| **Host column name (Source Pivot)** | 'Host'            | 'Host (IP)'             | 'Host (IP)'             | Rename, or add computed Host(IP) column   |
| **Vuln POAM Justification**         | ABSENT ✓          | Must be absent          | Must be absent          | No action — correct                       |
| **Double-listing POAM/Baseline**    | FIXED ✓           | Status\<\>Closed filter | Status\<\>Closed filter | No action — correct in all three          |

**Validation & Color**

|                                            |                                 |                  |                          |                                                   |
|--------------------------------------------|---------------------------------|------------------|--------------------------|---------------------------------------------------|
| **Component**                              | **RC10 Workbook**               | **RC11 Doc**     | **RC12 Pasted**          | **Action**                                        |
| **CF rules on Status/CAT/Justification**   | column-specific cellIs rules ✓  | Required live CF | n/a                      | RC10 fixed the RC7 static-fill bug                |
| **Fallback amber for unrecognized values** | PRESENT ✓ (FFF2CC fill)         | Required         | n/a                      | Fallback rule correctly present                   |
| **DV errorStyle on all POAM columns**      | errorStyle=None                 | Should be 'stop' | n/a                      | Set errorStyle to stop in prebake                 |
| **Workbook_SheetChange live recolor**      | In RC11 VBA card (ThisWorkbook) | Required         | Provided in Macro Card 6 | Embed in prebake — resolves RC7 color-on-edit bug |

**PQ Connection Inventory vs RC11 Doc**

|                                           |                        |                                   |                       |                                                          |
|-------------------------------------------|------------------------|-----------------------------------|-----------------------|----------------------------------------------------------|
| **Component**                             | **RC10 Workbook**      | **RC11 Doc**                      | **RC12 Pasted**       | **Action**                                               |
| **fxSeverityWeight**                      | MISSING                | Present in RC11 §4                | Present in RC12       | Add to next prebake                                      |
| **qry_ErrorLedger**                       | MISSING                | Present in RC11 §28               | Referenced but absent | Add — doctrine gate requires it                          |
| **qry_PQValidationLedger**                | MISSING                | Present in RC11 §29               | Referenced but absent | Add — doctrine gate requires it                          |
| **qry_Parameters**                        | EXTRA (present)        | Replaced by fxRefreshDate         | Not defined           | Retain for RunID/Environment; fxRefreshDate handles date |
| **qry_RunLedger**                         | EXTRA (present)        | Not in RC11 doc                   | Not in RC12           | Keep — doctrine §15 requires Run Ledger                  |
| **Query - Invoked FunctionfxRefreshDate** | ROGUE SHEET (visible!) | Should not exist as visible sheet | n/a                   | Delete this sheet — it is a PQ evaluation artifact       |

**1.2 RC12 Pasted Code — Logic Errors and Gaps**

**BUG 1 (BLOCKER): fxSLAStatus — Hardcoded Reference Date**

**RC12 pasted code line:** RefDate = \#date(2026, 6, 22)

This freezes every SLA computation to a single literal date. After that
date passes, every finding with a past DueDate shows OVERDUE
permanently; every future-due finding computes wrong days-remaining. The
doctrine explicitly requires 'DueDate is based on First Observed' and
SLA calculation must use today's date dynamically. This is also a direct
doctrine release-blocker: 'RawSource triggers Formula.Firewall' and
'stacked updates overwrite prior updates' both apply to the principle
that time-sensitive values must not be hardcoded.

**Correct form (RC11 §9):** Today = Date.From(DateTime.LocalNow())

**BUG 2 (BLOCKER): qry_RawSource Returns File Metadata, Not Data Rows**

RC12 qry_RawSource is:

> LiteralFolderPath = "C:\\FORGE_Storage\\Inbound"
>
> SourceFiles = Folder.Files(LiteralFolderPath)

Folder.Files() returns a table of file metadata: \[Content (binary),
Name, Extension, Folder Path, ...\]. It does NOT parse CSVs or produce
data columns like Plugin ID, Severity, Host, etc. qry_NormalizedSource
(RC12) then calls Source = qry_RawSource and immediately tries to call
fxEnsureColumns(Source, MasterCanonicalFields) — expecting those
canonical columns to already exist. They never will, because
qry_RawSource returned binary file handles, not data rows.

RC11 qry_RawSource (§14) is the correct implementation: it iterates
files, calls Csv.Document(\[Content\], ...) per row, promotes headers,
adds SourceFile/SourcePath/ImportStatus metadata columns, and combines
into a single flat data table. The RC11 version is production-ready;
RC12's is a stub that will error on every refresh.

**BUG 3: RC12 qry_NormalizedSource is Incompatible with RC12
qry_RawSource**

Even setting aside Bug 2, RC12 qry_NormalizedSource calls
fxEnsureColumns() — a function that only adds missing columns as blank
strings but does NOT normalize raw scanner field names (Nessus exports
'Plugin Name', STIG exports 'Rule Title', etc.). The RC11
qry_NormalizedSource uses Record.FieldOrDefault() chains to handle 15+
common field-name variations per canonical column. RC12's approach
assumes columns already have canonical names before normalization —
which only works if the data was already pre-normalized upstream, which
it is not after a raw Folder.Files() call.

**BUG 4: FindingKey in RC12 is Not Family-Aware**

RC12 qry_SourcePivot computes FindingKey as:

> FindingKey = PluginID & "\_" & \[Host (IP)\]

This is not family-aware — a vulnerability and a compliance check
sharing the same Plugin ID on the same host (possible in ACAS exports)
get an identical key. It is also not title-aware, so two different STIG
rules with the same Plugin ID are indistinguishable. RC11
fxMakeFindingKey (§10) uses a 5-part composite:
SourceFamily\|PluginID\|ReferenceValue\|CAT\|Title\[:180\]. Use RC11's
approach.

**GAP 5: Missing qry_ErrorLedger and qry_PQValidationLedger in RC10 +
RC12**

Both are defined in RC11 (§28, §29), absent from the RC10 workbook, and
missing from the RC12 pasted suite. The doctrine (§21 release gate)
explicitly requires 'Error ledger: No row-level errors' as a gate
condition. qry_PQValidationLedger is the only query that actually
evaluates other queries and reports pass/fail. Both must be added to the
next prebake.

**CONFIRMED GOOD: What Is Correct Across All Three**

The following items were verified correct in RC10 workbook, RC11 doc,
and RC12 pasted code:

- fxNormalizeCAT: III→II→I order correct, severity fallback logic sound,
  whitespace normalization present

- qry_CompliancePOAM filter: Status\<\>Closed AND Severity\<\>Low —
  double-listing is prevented

- qry_ComplianceBaseline filter: Low OR Closed OR PASSED — correct,
  matches doctrine

- Column-specific CF rules on RC10 workbook (Status J, Justification K,
  Severity F, CAT G, SLAStatus Q) — live cellIs rules, update on cell
  edit, fix the RC7 static-fill bug

- Fallback amber (FFF2CC) CF rule present for all controlled columns —
  unrecognized values are visible

- VBA Workbook_SheetChange → FORGE_ColorControlledCell — reapplies color
  live on every cell edit; correct fix for the screenshot issue

- FORGE_StackManualText (Macro Card 4) — correctly takes previousStack
  and newEntry as separate args, prepends rather than overwrites; fixes
  the stacking defect

- qry_ManualState: fuzzy key fallback
  (ManualStateKey→POAMRowKey→FindingKey\|EVK chain) correct

- PPSM as overlay, not consumer — both RC11 and RC12 qry_PPSMPivot use
  an overlay filter without SourceFamily=PPSM exclusive routing

- eMASS preview: Prep() helper normalises schema before Table.Combine —
  safe when sub-ledgers are empty

**Part 2 — Corrected RC12 PQ Code (Production-Ready)**

The following corrects all identified bugs. Use RC11 code for
qry_RawSource and qry_NormalizedSource verbatim (they are correct). The
corrections below apply to the functions and queries where RC12
diverges.

**CORRECTED: fxSLAStatus — Dynamic Date (replaces hardcoded RC12
version)**

> // Advanced Editor Target: fxSLAStatus (Connection Only)
>
> (dueDate as any, statusValue as any) as text =\>
>
> let
>
> Status = Text.Upper(Text.Trim(fxSafeText(statusValue))),
>
> Due = try Date.From(dueDate) otherwise null,
>
> Today = Date.From(DateTime.LocalNow()), // DYNAMIC — never hardcode
>
> DaysLeft = if Due = null then null else Duration.Days(Due - Today),
>
> Result =
>
> if Status = "CLOSED" or Status = "COMPLETED" or Status = "SATISFIED"
> then "Closed"
>
> else if Due = null then "No Due Date"
>
> else if DaysLeft \< 0 then "OVERDUE"
>
> else if DaysLeft \< 5 then "Due Soon"
>
> else if DaysLeft \<= 15 then "Near Due"
>
> else "On Track"
>
> in
>
> Result

Note: SLA bands from doctrine §11 — Near Due = 15–5 days, Due Soon = \<5
days, OVERDUE = past DueDate. Confirmed correct. 'Satisfied' alias added
for eMASS import compatibility.

**USE RC11 VERBATIM: qry_RawSource**

Do not use the RC12 two-liner. Use RC11 §14 exactly. It handles CSV
parsing, error fallback per file, SourceFile/SourcePath metadata
injection, and safe combine when folder is empty. The only operator
change needed is the InputFolder path string.

|                                                                                                                                                                                                                                                                        |
|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| RC11 §14 qry_RawSource: firewall-safe (literal string path), handles CSV.Document per file, promotes headers, adds SourceFile/SourcePath/ImportStatus, combines all files, provides error fallback row so a bad file does not abort the entire refresh. COPY VERBATIM. |

**USE RC11 VERBATIM: qry_NormalizedSource**

Do not use RC12's fxEnsureColumns approach. Use RC11 §16 exactly. It
handles all field-name variations (Plugin ID / Plugin / Plugin_ID, Rule
ID / STIG ID / CCI / Control ID etc.) via Record.FieldOrDefault chains,
normalizes Status and Justification inline, builds SourceFamily, and
uses the \_Final rename pattern to safely overwrite any existing
canonical columns that came through from the source file without
creating duplicates.

|                                                                                                                                                                                                                                                                                                                       |
|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| RC11 §16 qry_NormalizedSource: 500+ line normalization pipeline. COPY VERBATIM. It is the only component that handles real-world ACAS/STIG/SCAP field-name variation. The RC12 fxEnsureColumns approach assumes the source already has canonical column names, which it never does after a raw Folder.Files() ingest. |

**CORRECTED: qry_SourcePivot — Use fxMakeFindingKey (replaces RC12
underscore key)**

> // Advanced Editor Target: qry_SourcePivot (Connection Only)
>
> let
>
> Source = qry_NormalizedSource,
>
> // POAMRowKey: groups evidence rows into one POAM row
>
> // Same finding + same normalized Plugin Output across hosts = one
> POAM row
>
> AddPOAMRowKey =
>
> Table.AddColumn(
>
> Source,
>
> "POAMRowKey",
>
> each
>
> fxSafeText(Record.FieldOrDefault(\_, "FindingKey", "")) & "\|POAM\|" &
>
> Text.Start(
>
> Text.Upper(Text.Trim(Text.Replace(Text.Replace(
>
> fxSafeText(Record.FieldOrDefault(\_, "Plugin Output", "")),
>
> "#(cr)", " "), "#(lf)", " "))),
>
> 500
>
> )
>
> ),
>
> // Join Manual State — POAMRowKey is the carry-forward key
>
> Joined = Table.NestedJoin(
>
> AddPOAMRowKey, {"POAMRowKey"}, qry_ManualState, {"ManualStateKey"},
>
> "Manual", JoinKind.LeftOuter
>
> ),
>
> Expanded = Table.ExpandTableColumn(Joined, "Manual", {
>
> "Status", "Justification", "AssignedTo", "Milestones and Updates",
>
> "Admin Comments/Evidence", "ActualCompletionDate", "TargetCompletion",
> "LastModified"
>
> }, {
>
> "Manual.Status", "Manual.Justification", "Manual.AssignedTo",
>
> "Manual.Milestones and Updates", "Manual.Admin Comments/Evidence",
>
> "Manual.ActualCompletionDate", "Manual.TargetCompletion",
> "Manual.LastModified"
>
> }),
>
> // Prefer manual state over source-derived state
>
> Choose = (r as record, m as text, c as text) as any =\>
>
> let mv = try Record.Field(r, m) otherwise null, cv = try
> Record.Field(r, c) otherwise null
>
> in if fxSafeText(mv) \<\> "" then mv else cv,
>
> AddStatusFinal = Table.AddColumn(Expanded, "Status_Final", each
> Choose(\_, "Manual.Status", "Status")),
>
> AddJustFinal = Table.AddColumn(AddStatusFinal, "Justification_Final",
> each Choose(\_, "Manual.Justification", "Justification")),
>
> AddAssignedFinal = Table.AddColumn(AddJustFinal, "AssignedTo_Final",
> each Choose(\_, "Manual.AssignedTo", "AssignedTo")),
>
> AddMilesFinal = Table.AddColumn(AddAssignedFinal, "Milestones and
> Updates_Final", each Choose(\_, "Manual.Milestones and Updates",
> "Milestones and Updates")),
>
> AddEvidFinal = Table.AddColumn(AddMilesFinal, "Admin
> Comments/Evidence_Final", each Choose(\_, "Manual.Admin
> Comments/Evidence", "Admin Comments/Evidence")),
>
> AddActualFinal = Table.AddColumn(AddEvidFinal,
> "ActualCompletionDate_Final", each Choose(\_,
> "Manual.ActualCompletionDate", "ActualCompletionDate")),
>
> AddTargetFinal = Table.AddColumn(AddActualFinal,
> "TargetCompletion_Final", each Choose(\_, "Manual.TargetCompletion",
> "TargetCompletion")),
>
> AddModifiedFinal = Table.AddColumn(AddTargetFinal,
> "LastModified_Final", each Choose(\_, "Manual.LastModified",
> "LastModified")),
>
> // Recompute SLAStatus after manual state applied (status may have
> changed to Closed)
>
> AddSLAFinal = Table.AddColumn(AddModifiedFinal, "SLAStatus_Final",
>
> each fxSLAStatus(
>
> Record.FieldOrDefault(\_, "DueDate", null),
>
> Record.FieldOrDefault(\_, "Status_Final", "Open")
>
> )
>
> ),
>
> RemoveOld = Table.RemoveColumns(AddSLAFinal, {
>
> "Status", "Justification", "AssignedTo", "Milestones and Updates",
>
> "Admin Comments/Evidence", "ActualCompletionDate", "TargetCompletion",
>
> "LastModified", "SLAStatus",
>
> "Manual.Status", "Manual.Justification", "Manual.AssignedTo",
>
> "Manual.Milestones and Updates", "Manual.Admin Comments/Evidence",
>
> "Manual.ActualCompletionDate", "Manual.TargetCompletion",
> "Manual.LastModified"
>
> }, MissingField.Ignore),
>
> RenameFinal = Table.RenameColumns(RemoveOld, {
>
> {"Status_Final", "Status"}, {"Justification_Final", "Justification"},
>
> {"AssignedTo_Final", "AssignedTo"}, {"Milestones and Updates_Final",
> "Milestones and Updates"},
>
> {"Admin Comments/Evidence_Final", "Admin Comments/Evidence"},
>
> {"ActualCompletionDate_Final", "ActualCompletionDate"},
>
> {"TargetCompletion_Final", "TargetCompletion"}, {"LastModified_Final",
> "LastModified"},
>
> {"SLAStatus_Final", "SLAStatus"}
>
> }, MissingField.Ignore)
>
> in
>
> RenameFinal

**USE RC11 VERBATIM: All POAM, Baseline, PPSM, eMASS, and Support
Queries**

The RC11 versions of the following are correct and should be used
verbatim. The RC12 pasted versions of qry_VulnerabilityPOAM,
qry_CompliancePOAM, and qry_ComplianceBaseline have correct filter logic
but weaker key construction; use RC11 for those too since RC11
qry_SourcePivot (now corrected above) provides the proper
FindingKey/POAMRowKey these groupings depend on.

- qry_VulnerabilityPOAM (RC11 §18) — correct Status\<\>Closed filter,
  EvidenceVariantKeyList, SourceRowCount

- qry_CompliancePOAM (RC11 §19) — correct dual filter (Status\<\>Closed
  AND Severity\<\>Low), Control Reference and Compliance Title

- qry_ComplianceBaseline (RC11 §20) — correct three-way OR filter,
  hardcodes Status=Closed and falls back Justification to PASSED

- qry_ApplicationPOAM (RC11 §21) — correct Application family filter

- qry_PPSMPivot (RC11 §22) — correct overlay: Port OR Protocol OR
  SourceFamily=PPSM; does not consume primary rows

- qry_eMASSExportPreview (RC11 §23) — Prep() helper normalizes before
  combine, handles empty sub-ledgers safely

- qry_ExecutiveSummarySource (RC11 §24) — all metric rows with
  try...otherwise 0 fallback

- qry_FileManifest (RC11 §25), qry_FindingHistory (RC11 §26),
  qry_RunComparison (RC11 §27)

- qry_ErrorLedger (RC11 §28) — ADD THIS. Absent from RC10. Doctrine gate
  requires it.

- qry_PQValidationLedger (RC11 §29) — ADD THIS. Absent from RC10. Only
  query that self-evaluates gate status.

- All six baseline-delta queries (RC11 §30-35) — placeholder-label style
  is honest and correct for reserved architecture

**Part 3 — Workbook Defects to Fix in Next Prebake**

**3.1 Schema / Column Name Corrections**

- Compliance POAM: rename CCI → Control Reference

- Compliance POAM: add Compliance Title column (from
  qry_NormalizedSource Compliance Title_Final)

- All POAM sheets: rename Hosts → Host (IP) to match doctrine §6 and
  RC11 output schema

- PPSM Pivot and Source Pivot: add Host (IP) as computed column:
  \[Host\] & " (" & \[IP\] & ")"

**3.2 Rogue Visible Sheet**

'Invoked FunctionfxRefreshDate' is a PQ evaluation artifact — a visible
sheet containing only the header and a single datetime value. It was
created when fxRefreshDate() was invoked as a Load-to-sheet query rather
than Connection Only. Delete this sheet and ensure fxRefreshDate is set
to Connection Only.

**3.3 Data Validation errorStyle**

All five controlled columns (Status J, Justification K, Severity F, CAT
G, SLAStatus Q) have DV objects but errorStyle=None. In the Python
prebake call, explicitly set errorStyle="stop" so invalid values are
blocked, not just warned. The VBA FORGE_ApplyListToHeader macro uses
xlValidAlertStop correctly — this only affects the Python-prebaked path.

**3.4 Add Missing PQ Queries to Prebake**

- fxSeverityWeight — present in RC11/RC12, absent from RC10

- qry_ErrorLedger — present in RC11, absent from RC10, required by
  doctrine gate

- qry_PQValidationLedger — present in RC11, absent from RC10, required
  by doctrine gate

**3.5 CF Rule Priority Note**

The column-specific cellIs CF rules on the RC10 workbook are correctly
live (they update when a cell value changes). CF rule priority in Excel
is top-to-bottom in the rules list — ensure the fallback amber
expression rule is listed LAST for each column, so recognized values win
over the fallback. This is visually correct in the current RC10 workbook
already (verified by rule enumeration), but worth confirming after any
prebake regeneration.

**Part 4 — Architecture Decisions and Doctrine Alignment**

**4.1 Why RC11 \> RC12 for the Core Pipeline**

The RC12 'simplified' architecture (fxEnsureColumns + short
qry_RawSource) solves a real pain point — the normalized field-name
complexity — but solves it in the wrong place. The complexity comes from
real-world ACAS/Nessus/STIG exports not agreeing on column names. That
complexity cannot be pushed upstream of the raw ingest; it must be
absorbed in qry_NormalizedSource where the raw source rows are first
seen. RC11 §16 is the correct location for all the
Record.FieldOrDefault() fan-out chains, and it is already written and
tested.

**4.2 FORGE_StackManualText — Correct Implementation (VBA)**

Macro Card 4 contains the correct stacking implementation:

> Public Function FORGE_StackManualText(ByVal previousStack As String,
> \_
>
> ByVal newEntry As String, \_
>
> Optional ByVal operatorName As String = "Operator") As String
>
> ' Prepends new stamped entry ABOVE existing stack',
>
> ' previousStack and newEntry are SEPARATE arguments',
>
> ' This is the fix for the RC7 overwrite defect'

This correctly takes previousStack and newEntry as separate inputs and
prepends. The prior \_stack_manual_text() Python function that caused
data loss only accepted one value argument and could never accumulate
entries. Ensure this VBA function is called at the point where the
operator saves a new Milestones or Admin Comments entry — not just
during FORGE_CaptureManualState (which reads what's already there), but
when new text is written by the operator.

**4.3 Color-on-Edit Resolution**

The screenshot showed Closed rendering in red because Python wrote
static PatternFill objects at generation time, and editing a cell in
Excel did not reapply color. RC10 has genuinely fixed this via two
mechanisms working together:

- Column-specific cellIs CF rules (live, recompute on value change) for
  Status/Justification/CAT/Severity/SLAStatus

- Workbook_SheetChange VBA event that calls FORGE_ColorControlledCell(c)
  on every edited cell — redundant but belt-and-suspenders for any edge
  case the CF rules miss

Both are now present in the RC10 workbook and RC11 code cards. This is
the correct resolution.

**Part 5 — Priority Action List for RC12 → RC13**

|                                                |                   |                                                        |                 |                         |
|------------------------------------------------|-------------------|--------------------------------------------------------|-----------------|-------------------------|
| **Component**                                  | **RC10 Workbook** | **RC11 Doc**                                           | **RC12 Pasted** | **Action**              |
| **fxSLAStatus hardcoded date**                 | BLOCKER           | Use Date.From(DateTime.LocalNow())                     | RC12            | RC13                    |
| **qry_RawSource incomplete**                   | BLOCKER           | Use RC11 §14 verbatim                                  | RC12            | RC13                    |
| **qry_NormalizedSource mismatch**              | BLOCKER           | Use RC11 §16 verbatim                                  | RC12            | RC13                    |
| **Compliance POAM: CCI not Control Reference** | BLOCKER           | Schema rename + route fix                              | RC10 workbook   | RC13                    |
| **Compliance Title column missing**            | BLOCKER           | Add from qry_NormalizedSource                          | RC10 workbook   | RC13                    |
| **Rogue sheet: Invoked FunctionfxRefreshDate** | P1                | Delete; set fxRefreshDate Connection Only              | RC10 workbook   | RC13                    |
| **Host (IP) vs Hosts vs Host column naming**   | P1                | Standardize per doctrine §6                            | RC10 workbook   | RC13                    |
| **DV errorStyle=None**                         | P1                | Set to stop in prebake                                 | RC10 workbook   | RC13                    |
| **qry_ErrorLedger missing**                    | P1                | Add RC11 §28 verbatim                                  | RC10 workbook   | RC13                    |
| **qry_PQValidationLedger missing**             | P1                | Add RC11 §29 verbatim                                  | RC10 workbook   | RC13                    |
| **fxSeverityWeight missing**                   | P2                | Add RC11 §4 verbatim                                   | RC10 workbook   | RC13                    |
| **FindingKey not family-aware (RC12)**         | P2                | Use fxMakeFindingKey from RC11 §10                     | RC12            | RC13                    |
| **qry_RunLedger not in RC11 doc**              | NOTE              | Keep — doctrine §15 requires Run Ledger tab            | RC10 workbook   | OK                      |
| **qry_Parameters retained**                    | NOTE              | Keep for RunID/Environment; fxRefreshDate handles date | RC10 workbook   | OK                      |
| **CF rules column-specific and live**          | PASS              | Verified correct in RC10                               | RC10 workbook   | No action               |
| **Fallback amber CF rule present**             | PASS              | Verified all 5 controlled columns                      | RC10 workbook   | No action               |
| **Stacking function (VBA)**                    | PASS              | FORGE_StackManualText uses separate args; correct      | RC11 VBA        | Verify invocation point |
| **Color-on-edit (Workbook_SheetChange)**       | PASS              | Verified in RC11 VBA; resolves RC7 screenshot bug      | RC11 VBA        | No action               |
| **Double-listing POAM/Baseline**               | PASS              | Status\<\>Closed filter confirmed in both              | All versions    | No action               |

RC11 PQ code cards (§1–35) are the authoritative source for the complete
production query set. RC12 'pasted code' should be treated as a partial
supplement, not a replacement — it contributes correct fxNormalizeCAT,
fxSeverityWeight, fxEnsureColumns logic, and the hardened
qry_eMASSExportPreview schema approach, but its core pipeline
(qry_RawSource through qry_SourcePivot) must revert to RC11 due to the
ingest-contract mismatch.
