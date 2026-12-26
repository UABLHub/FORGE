**FORGE CODEX V22.2 RC3.5.6**

Federated Operational Remediation Governance Engine

**Patch 3 CODEX Alignment - Python Primary / PowerShell Optional / PQ
and Macro Parity**

<table>
<colgroup>
<col style="width: 1%" />
<col style="width: 98%" />
</colgroup>
<thead>
<tr class="header">
<th></th>
<th><p><strong>Release correction</strong></p>
<p>The previous RC3.5.6 CODEX artifact was not fully aligned with the
Patch 2 executable corrections. This Patch 3 CODEX alignment closes that
documentation gap. The Python runner remains the primary tested
implementation; Power Query, macros, M365, and AWS/cloud lanes must
follow the same canonical logic and pass parity comparison before they
are treated as interchangeable production pathways.</p></th>
</tr>
</thead>
<tbody>
</tbody>
</table>

Status: **CODEX updated for pathway parity, inline Power Query, inline
VBA/macros, and Patch 2 correction logic.** This document updates the
documentation package and code references; it does not change the tested
Patch 2 Python executable.

# 1. Authoritative Architecture

| **Lane**                        | **Role**                                           | **Business Logic Allowed**                                  | **Production Status Rule**                                         |
|---------------------------------|----------------------------------------------------|-------------------------------------------------------------|--------------------------------------------------------------------|
| Python local runner             | Primary/reference implementation                   | Yes - canonical logic lives here first                      | Production baseline when validation passes                         |
| PowerShell                      | Launcher only                                      | No independent business logic                               | May call Python and pass parameters only                           |
| Excel Power Query               | No-code/low-code workbook lane                     | Yes, but must mirror canonical helper functions             | Interchangeable only after row-count/hash parity passes            |
| Excel VBA/macros                | Automation, refresh, formatting, optional fallback | Yes, but must mirror canonical helper functions             | Interchangeable only after parity self-check and output comparison |
| M365 Power Automate / Power App | Workflow/GUI lane                                  | Yes in service expressions/connectors, same schema required | Interchangeable only after same output contract is emitted         |
| AWS/cloud lane                  | Batch/cloud execution lane                         | Yes in service code, same schema required                   | Interchangeable only after same workbook/tables are produced       |

# 2. Non-Negotiable Interchangeability Rule

<table>
<colgroup>
<col style="width: 1%" />
<col style="width: 98%" />
</colgroup>
<thead>
<tr class="header">
<th></th>
<th><p><strong>Interchangeability clause</strong></p>
<p>A pathway cannot be described as production-interchangeable merely
because it refreshes or creates a workbook. It must produce the same
canonical sheets, the same current-run versus historical scopes, the
same keying/grouping logic, the same dropdown/color matrix, and the same
Executive Summary and Assurance Dashboard metrics as the Python
reference run.</p></th>
</tr>
</thead>
<tbody>
</tbody>
</table>

# 3. RC3.5.6 Patch 2 Corrections Now Codified in CODEX

| **Correction**            | **Canonical rule**                                                                         | **Applies to Python** | **Applies to PQ**              | **Applies to VBA/Macro**                  | **Applies to Other Pathways** |
|---------------------------|--------------------------------------------------------------------------------------------|-----------------------|--------------------------------|-------------------------------------------|-------------------------------|
| Source Pivot scope        | Current normalized rows only; no history/absent rows                                       | Yes                   | Yes                            | Yes if macro-only output                  | Yes                           |
| Compliance Baseline scope | Current-run ACAS Compliance rows only                                                      | Yes                   | Yes                            | Yes if macro-only output                  | Yes                           |
| Replay Finding History    | Replay may create a snapshot ledger row but must not duplicate Finding History             | Yes                   | N/A unless history lane exists | Yes if history macro enabled              | Yes                           |
| XLSX/SCAP fallback        | Header auto-detection and direct XML fallback where parser fails                           | Yes                   | Equivalent reader required     | Equivalent reader required for macro-only | Equivalent reader required    |
| Compliance FindingKey     | Compliance key includes plugin + reference + CAT + title to avoid umbrella-plugin collapse | Yes                   | Yes                            | Yes                                       | Yes                           |
| Dashboard metrics         | Files inventoried/processed/duplicates bind to manifest stats                              | Yes                   | Yes                            | Yes                                       | Yes                           |
| Dropdowns/colors          | Generated/applied by pathway; not a manual post-step                                       | Yes                   | Yes                            | Yes                                       | Yes                           |

# 4. Canonical Workbook Output Contract

| **Sheet**            | **Scope**                                                                   | **Must Be Same Across Pathways** |
|----------------------|-----------------------------------------------------------------------------|----------------------------------|
| Executive Summary    | Dashboard-first AO/ISSM summary                                             | Yes                              |
| Raw Source           | Current normalized raw input extract                                        | Yes                              |
| File Manifest        | Current run file inventory + processed/skipped state                        | Yes                              |
| Source Pivot         | Current-run source posture only                                             | Yes                              |
| Vulnerability POAM   | Grouped ACAS vulnerability POAM rows                                        | Yes                              |
| Compliance POAM      | Grouped compliance POAM rows with CAT/CCI/STIG preservation                 | Yes                              |
| Application POAM     | Grouped application/container/package rows                                  | Yes                              |
| Compliance Baseline  | Current-run compliance baseline only                                        | Yes                              |
| PPSM Pivot           | Current-run PPSM candidate staging                                          | Yes                              |
| Manual State         | Analyst-owned fields preserved/reapplied                                    | Yes                              |
| Lite History         | Run-level KPI history                                                       | Yes                              |
| Finding History      | Append-only finding lifecycle history                                       | Yes                              |
| Run Ledger           | Append-only run ledger; replay noted but not appended as production history | Yes                              |
| Run Comparison       | Current versus prior deltas                                                 | Yes                              |
| eMASS Export Preview | AO/eMASS staging rows                                                       | Yes                              |
| Assurance Dashboard  | Data-quality and release-gate view                                          | Yes                              |
| Color Guide Matrix   | Actual filled color samples and approved values                             | Yes                              |
| ReadMe               | User run guidance and RC version                                            | Yes                              |

# 5. Canonical Logic Contract

| **Function / Rule** | **Required behavior**                                                                                                                   |
|---------------------|-----------------------------------------------------------------------------------------------------------------------------------------|
| normalize severity  | Critical, High, Medium, Low, Info, Unknown; fallback from CAT when severity is missing                                                  |
| normalize CAT       | CAT I, CAT II, CAT III, Unknown; accept CAT \#II, CAT\|II, Category II, severity text equivalents                                       |
| due date            | Based on FirstObserved, not LastObserved; Critical 15, High 30, Medium/CAT II 90, Low/CAT III 180, Info/Unknown 365                     |
| SLA status          | OVERDUE if negative remaining; Due Soon \<5 days; Near Due 15-5 days; On Track otherwise; No Due Date when missing date                 |
| finding key         | Vulnerability/App use source family + platform + plugin + reference; Compliance adds CAT and title to avoid collapsing umbrella plugins |
| source pivot        | Current normalized rows only                                                                                                            |
| compliance baseline | Current compliance rows only                                                                                                            |
| replay              | Detect duplicate input hash; do not append history; snapshot may be generated but must identify replay                                  |
| empty run           | Block history append by default; allow only by explicit AllowEmptyRun switch                                                            |
| visual state        | Dropdowns and color fills are pathway outputs, not manual post-production edits                                                         |

# 6. Pathway Procedures and Parity Gates

| **Pathway**         | **Procedure**                                                                                          | **Gate**                                                                                             |
|---------------------|--------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------|
| Python primary      | Run forge_rc356.py directly or through PowerShell launcher                                             | Workbook opens; sheet counts align; dashboard metrics match JSON; no formula/data validation defects |
| PowerShell launcher | Invoke Python with approved arguments only                                                             | JSON command shows PythonNormalRun and RC3.5.6; no business logic in wrapper                         |
| Power Query only    | Load/update template queries using inline M modules in this CODEX                                      | Output row counts and current-run scopes match Python baseline                                       |
| PQ + macros         | Use PQ for data; macros only for refresh, manual state, visuals/dropdowns, dashboard refresh           | Parity self-check passes and no manual formatting required                                           |
| Macro-only fallback | Use only when PQ/Python blocked; macro parser must implement same helper functions and output contract | Not production until it matches Python workbook by sheet counts and key hashes                       |
| M365/AWS            | Emit the same canonical data tables, then render workbook from template or canonical JSON              | Interchangeable only after same output contract and comparison gate                                  |

# 7. Inline Power Query M - Required Parity Modules

<table>
<colgroup>
<col style="width: 1%" />
<col style="width: 98%" />
</colgroup>
<thead>
<tr class="header">
<th></th>
<th><p><strong>Power Query must not diverge</strong></p>
<p>The M logic below codifies the same scope corrections as the Python
runner: Source Pivot current only, Compliance Baseline current
compliance only, compliance key preservation, dashboard metrics from
manifest/current rows, and generated outputs that match the canonical
sheet contract.</p></th>
</tr>
</thead>
<tbody>
</tbody>
</table>

### Power Query M module excerpt - full text also in FORGE_RC3_5_6_PQ_Modules_PATCH3.m.txt

// FORGE RC3.5.6 Power Query parity module  
// Purpose: Excel Power Query lane must normalize the same way as
forge_rc356.py.  
// Load destinations must match the canonical workbook output
contract.  
  
// Query: fxSafeText  
(value as any) as text =\>  
let  
t = if value = null then "" else Text.Trim(Text.From(value))  
in  
t  
  
// Query: fxNormalizeCAT  
(value as any) as text =\>  
let  
t0 = Text.Upper(Text.Trim(Text.From(if value = null then "" else
value))),  
t1 = Text.Replace(Text.Replace(Text.Replace(t0, "#", ""), "\|", " "),
":", " "),  
cat = if Text.Contains(t1, "CAT I") or Text.Contains(t1, "CATEGORY I")
or Text.Contains(t1, "HIGH") then "CAT I"  
else if Text.Contains(t1, "CAT II") or Text.Contains(t1, "CATEGORY II")
or Text.Contains(t1, "MEDIUM") then "CAT II"  
else if Text.Contains(t1, "CAT III") or Text.Contains(t1, "CATEGORY
III") or Text.Contains(t1, "LOW") then "CAT III"  
else "Unknown"  
in  
cat  
  
// Query: fxNormalizeSeverity  
(value as any, optional fallbackCat as nullable text) as text =\>  
let  
t = Text.Upper(Text.Trim(Text.From(if value = null then "" else
value))),  
cat = fxNormalizeCAT(fallbackCat),  
sev = if Text.Contains(t, "CRITICAL") or t = "4" then "Critical"  
else if Text.Contains(t, "HIGH") or t = "3" then "High"  
else if Text.Contains(t, "MEDIUM") or t = "2" then "Medium"  
else if Text.Contains(t, "LOW") or t = "1" then "Low"  
else if Text.Contains(t, "INFO") or t = "0" then "Info"  
else if cat = "CAT I" then "High"  
else if cat = "CAT II" then "Medium"  
else if cat = "CAT III" then "Low"  
else "Unknown"  
in  
sev  
  
// Query: fxSLADays  
(severity as text, cat as text) as number =\>  
let  
sev = fxNormalizeSeverity(severity, cat),

c = fxNormalizeCAT(cat),  
days = if sev = "Critical" then 15  
else if sev = "High" then 30  
else if sev = "Medium" then 90  
else if sev = "Low" then 180  
else if c = "CAT I" then 30  
else if c = "CAT II" then 90  
else if c = "CAT III" then 180  
else 365  
in  
days  
  
// Query: fxSLAStatus  
(firstObserved as any, severity as text, cat as text, optional asOfDate
as nullable date) as record =\>  
let  
startDate = try Date.From(firstObserved) otherwise null,  
today = if asOfDate = null then Date.From(DateTime.LocalNow()) else
asOfDate,  
due = if startDate = null then null else Date.AddDays(startDate,
fxSLADays(severity, cat)),  
remaining = if due = null then null else Duration.Days(due - today),  
status = if due = null then "No Due Date"  
else if remaining \< 0 then "OVERDUE"  
else if remaining \< 5 then "Due Soon"  
else if remaining \<= 15 then "Near Due"  
else "On Track"  
in  
\[DueDate = due, SLAStatus = status\]  
  
// Query: fxExtractFirstReference  
(refText as any, cveText as any, cciText as any) as text =\>  
let  
combined = Text.Combine({fxSafeText(refText), fxSafeText(cveText),
fxSafeText(cciText)}, " "),  
tokens = Text.SplitAny(combined, " ,;\|#()\[\]{}"),  
clean = List.Transform(tokens, each Text.Upper(Text.Trim(\_))),  
hits = List.Select(clean, each Text.StartsWith(\_, "CVE-") or
Text.StartsWith(\_, "CCI-")),  
first = if List.Count(hits) \> 0 then hits{0} else "NOREF"  
in  
first  
  
// Query: fxDetectSourceFamily  
(row as record) as text =\>  
let  
blob = Text.Upper(Text.Combine(List.Transform(Record.FieldValues(row),
each fxSafeText(\_)), " ")),  
cat = fxNormalizeCAT(Record.FieldOrDefault(row, "CAT", "")),  
family = if Text.Contains(blob, "APPLICATION NAME") or
Text.Contains(blob, "CONTAINER IMAGE") or Text.Contains(blob, "PACKAGE
NAME") then "Application"  
else if cat \<\> "Unknown" or Text.Contains(blob, "STIG") or
Text.Contains(blob, "CCI-") or Text.Contains(blob, "COMPLIANCE") then
"ACAS Compliance"

else "ACAS Vulnerability"  
in  
family  
  
// Query: fxMakeFindingKey  
(sourceFamily as text, platform as text, pluginId as text, ref as text,
cat as text, title as text) as text =\>  
let  
sf = fxSafeText(sourceFamily),  
p = Text.Upper(fxSafeText(platform)),  
plugin = fxSafeText(pluginId),  
reference = fxSafeText(ref),  
c = fxNormalizeCAT(cat),  
t = Text.Upper(Text.Start(Text.Select(fxSafeText(title), {"A".."Z",
"0".."9", " ", "-", "\_"}), 120)),  
// RC3.5.6 Patch 2: compliance umbrella plugins such as 21156/21157 must
not collapse distinct checks.  
key = if sf = "ACAS Compliance" then
Text.Combine({sf,p,plugin,reference,c,t}, "\|") else
Text.Combine({sf,p,plugin,reference}, "\|")  
in  
key  
  
// Query: qry_RawSource  
let  
SourceFolder =
Excel.CurrentWorkbook(){\[Name="FORGE_InputFolder"\]}\[Content\]{0}\[Column1\],  
Files = Folder.Files(SourceFolder),  
Kept = Table.SelectRows(Files, each not Text.StartsWith(\[Name\], "~\$")
and not Text.StartsWith(\[Name\], ".") and not
Text.Contains(Text.Upper(\[Name\]), "FORGE_RUN-")),  
Valid = Table.SelectRows(Kept, each List.Contains({".CSV", ".TSV",
".TXT", ".XLSX", ".XLSM", ".NESSUS", ".XML"},
Text.Upper(\[Extension\]))),  
WithFileHash = Table.AddColumn(Valid, "FileHash", each
Binary.ToText(Binary.Hash(\[Content\], HashAlgorithm.SHA256),
BinaryEncoding.Hex))  
in  
WithFileHash  
  
// Query: qry_NormalizedCurrent  
// Implementation note: each source reader expands rows into this
canonical schema.  
// Required columns: RunID, SourceFile, SourcePath, SourceFamily,
Platform, Host, IPAddress, PluginID, PluginName,  
// Severity, CAT, CVE, CCI, Synopsis, Description, PluginOutput,
RemediationSteps, FirstObserved, LastObserved,  
// DueDate, SLAStatus, FindingKey, InstanceKey, Lifecycle.  
let  
Raw = qry_RawSource,  
Expanded = FORGE_ExpandSupportedFiles(Raw),  
WithFamily = Table.AddColumn(Expanded, "SourceFamily", each
fxDetectSourceFamily(\_), type text),  
WithCat = Table.AddColumn(WithFamily, "CAT_Normalized", each
fxNormalizeCAT(Record.FieldOrDefault(\_, "CAT", "")), type text),  
WithSeverity = Table.AddColumn(WithCat, "Severity_Normalized", each
fxNormalizeSeverity(Record.FieldOrDefault(\_, "Severity", ""),
\[CAT_Normalized\]), type text),  
WithSLA = Table.AddColumn(WithSeverity, "SLA_Record", each
fxSLAStatus(Record.FieldOrDefault(\_, "FirstObserved", null),
\[Severity_Normalized\], \[CAT_Normalized\])),  
DueExpanded = Table.ExpandRecordColumn(WithSLA, "SLA_Record",
{"DueDate", "SLAStatus"}, {"DueDate", "SLAStatus"}),  
WithRef = Table.AddColumn(DueExpanded, "PrimaryReference", each
fxExtractFirstReference(Record.FieldOrDefault(\_, "References", ""),
Record.FieldOrDefault(\_, "CVE", ""), Record.FieldOrDefault(\_, "CCI",
"")), type text),  
WithFindingKey = Table.AddColumn(WithRef, "FindingKey", each
fxMakeFindingKey(\[SourceFamily\], Record.FieldOrDefault(\_, "Platform",
"Unknown"), Record.FieldOrDefault(\_, "PluginID", ""),
\[PrimaryReference\], \[CAT_Normalized\], Record.FieldOrDefault(\_,
"PluginName", Record.FieldOrDefault(\_, "Title", ""))), type text),  
WithLifecycle = Table.AddColumn(WithFindingKey, "Lifecycle", each
"Current", type text)  
in

WithLifecycle  
  
// Query: qry_SourcePivot  
// RC3.5.6 Patch 2: current-run source posture only. Do not append
historical or absent lifecycle rows here.  
let  
Source = qry_NormalizedCurrent  
in  
Source  
  
// Query: qry_ComplianceBaseline  
// RC3.5.6 Patch 2: current-run compliance rows only. Do not include
absent/history lifecycle rows.  
let  
Source = qry_NormalizedCurrent,  
CurrentCompliance = Table.SelectRows(Source, each \[SourceFamily\] =
"ACAS Compliance")  
in  
CurrentCompliance  
  
// Query: qry_VulnerabilityPOAM  
let  
Source = Table.SelectRows(qry_NormalizedCurrent, each \[SourceFamily\] =
"ACAS Vulnerability"),  
Grouped = FORGE_GroupToPOAM(Source, "Vulnerability")  
in  
Grouped  
  
// Query: qry_CompliancePOAM  
let  
Source = Table.SelectRows(qry_NormalizedCurrent, each \[SourceFamily\] =
"ACAS Compliance"),  
Grouped = FORGE_GroupToPOAM(Source, "Compliance")  
in  
Grouped  
  
// Query: qry_ApplicationPOAM  
let  
Source = Table.SelectRows(qry_NormalizedCurrent, each \[SourceFamily\] =
"Application"),  
Grouped = FORGE_GroupToPOAM(Source, "Application")  
in  
Grouped  
  
// Query: qry_PPSMPivot  
let  
Source = qry_NormalizedCurrent,  
Ports = Table.SelectRows(Source, each
Text.Contains(Text.Upper(fxSafeText(Record.FieldOrDefault(\_,
"PluginOutput", ""))), "PORT") or
Text.Contains(Text.Upper(fxSafeText(Record.FieldOrDefault(\_,
"Synopsis", ""))), "PORT"))  
in  
Ports

... remaining code is included in
FORGE_ALL_IN_ONE_CODE_RC3_5_6_PATCH3_INTERCHANGEABLE.txt

# 8. Inline VBA/Macro Modules - Required Parity Modules

<table>
<colgroup>
<col style="width: 1%" />
<col style="width: 98%" />
</colgroup>
<thead>
<tr class="header">
<th></th>
<th><p><strong>Macros are optional but not logic-exempt</strong></p>
<p>Macro-enabled workbooks must use the same approved values, SLA
calculation, color mapping, keying, and required-sheet checks. A macro
workbook that only refreshes visually but does not use these helper
functions is not an interchangeable pathway.</p></th>
</tr>
</thead>
<tbody>
</tbody>
</table>

### VBA module excerpt - full text also in FORGE_RC3_5_6_VBA_Modules_PATCH3.bas

Attribute VB_Name = "modFORGE_RC356_Parity"  
Option Explicit  
  
Public Const FORGE_RC_VERSION As String = "RC3.5.6"  
  
Public Sub FORGE_Refresh_All()  
Application.ScreenUpdating = False  
Application.EnableEvents = False  
On Error GoTo CleanFail  
CaptureManualState  
ThisWorkbook.RefreshAll  
Application.CalculateUntilAsyncQueriesDone  
ReapplyManualState  
ApplyForgeVisualsAndDropdowns  
RefreshDashboardPivots  
RunParitySelfCheck  
CleanExit:  
Application.EnableEvents = True  
Application.ScreenUpdating = True  
Exit Sub  
CleanFail:  
MsgBox "FORGE refresh failed: " & Err.Description, vbCritical  
Resume CleanExit  
End Sub  
  
Public Function NormalizeCAT(ByVal valueText As Variant) As String  
Dim t As String  
t = UCase\$(Trim\$(CStr(valueText)))  
t = Replace(Replace(Replace(t, "#", ""), "\|", " "), ":", " ")  
If InStr(t, "CAT I") \> 0 Or InStr(t, "CATEGORY I") \> 0 Or InStr(t,
"HIGH") \> 0 Then  
NormalizeCAT = "CAT I"  
ElseIf InStr(t, "CAT II") \> 0 Or InStr(t, "CATEGORY II") \> 0 Or
InStr(t, "MEDIUM") \> 0 Then  
NormalizeCAT = "CAT II"  
ElseIf InStr(t, "CAT III") \> 0 Or InStr(t, "CATEGORY III") \> 0 Or
InStr(t, "LOW") \> 0 Then  
NormalizeCAT = "CAT III"  
Else  
NormalizeCAT = "Unknown"  
End If  
End Function  
  
Public Function NormalizeSeverity(ByVal valueText As Variant, Optional
ByVal fallbackCat As Variant = "") As String  
Dim t As String, c As String  
t = UCase\$(Trim\$(CStr(valueText)))  
c = NormalizeCAT(fallbackCat)

If InStr(t, "CRITICAL") \> 0 Or t = "4" Then  
NormalizeSeverity = "Critical"  
ElseIf InStr(t, "HIGH") \> 0 Or t = "3" Then  
NormalizeSeverity = "High"  
ElseIf InStr(t, "MEDIUM") \> 0 Or t = "2" Then  
NormalizeSeverity = "Medium"  
ElseIf InStr(t, "LOW") \> 0 Or t = "1" Then  
NormalizeSeverity = "Low"  
ElseIf InStr(t, "INFO") \> 0 Or t = "0" Then  
NormalizeSeverity = "Info"  
ElseIf c = "CAT I" Then  
NormalizeSeverity = "High"  
ElseIf c = "CAT II" Then  
NormalizeSeverity = "Medium"  
ElseIf c = "CAT III" Then  
NormalizeSeverity = "Low"  
Else  
NormalizeSeverity = "Unknown"  
End If  
End Function  
  
Public Function SLADays(ByVal severity As String, ByVal cat As String)
As Long  
Select Case NormalizeSeverity(severity, cat)  
Case "Critical": SLADays = 15  
Case "High": SLADays = 30  
Case "Medium": SLADays = 90  
Case "Low": SLADays = 180  
Case Else  
Select Case NormalizeCAT(cat)  
Case "CAT I": SLADays = 30  
Case "CAT II": SLADays = 90  
Case "CAT III": SLADays = 180  
Case Else: SLADays = 365  
End Select  
End Select  
End Function  
  
Public Function SLAStatus(ByVal firstObserved As Variant, ByVal severity
As String, ByVal cat As String) As String  
If Not IsDate(firstObserved) Then  
SLAStatus = "No Due Date"  
Exit Function  
End If  
Dim dueDate As Date, remaining As Long  
dueDate = DateAdd("d", SLADays(severity, cat), CDate(firstObserved))  
remaining = DateDiff("d", Date, dueDate)

If remaining \< 0 Then  
SLAStatus = "OVERDUE"  
ElseIf remaining \< 5 Then  
SLAStatus = "Due Soon"  
ElseIf remaining \<= 15 Then  
SLAStatus = "Near Due"  
Else  
SLAStatus = "On Track"  
End If  
End Function  
  
Public Function DueDateFromFinding(ByVal firstObserved As Variant, ByVal
severity As String, ByVal cat As String) As Variant  
If Not IsDate(firstObserved) Then  
DueDateFromFinding = vbNullString  
Else  
DueDateFromFinding = DateAdd("d", SLADays(severity, cat),
CDate(firstObserved))  
End If  
End Function  
  
Public Function MakeFindingKey(ByVal sourceFamily As String, ByVal
platform As String, ByVal pluginId As String, ByVal referenceId As
String, ByVal cat As String, ByVal title As String) As String  
Dim base As String  
If sourceFamily = "ACAS Compliance" Then  
base = sourceFamily & "\|" & UCase\$(platform) & "\|" & pluginId & "\|"
& referenceId & "\|" & NormalizeCAT(cat) & "\|" & Left\$(UCase\$(title),
120)  
Else  
base = sourceFamily & "\|" & UCase\$(platform) & "\|" & pluginId & "\|"
& referenceId  
End If  
MakeFindingKey = base  
End Function  
  
Public Sub ApplyForgeVisualsAndDropdowns()  
ApplyPOAMValidationAndFormatting "Vulnerability POAM"  
ApplyPOAMValidationAndFormatting "Compliance POAM"  
ApplyPOAMValidationAndFormatting "Application POAM"  
ApplyColorMatrixFills  
End Sub  
  
Private Sub ApplyPOAMValidationAndFormatting(ByVal sheetName As
String)  
Dim ws As Worksheet, lastRow As Long  
On Error Resume Next  
Set ws = ThisWorkbook.Worksheets(sheetName)  
On Error GoTo 0  
If ws Is Nothing Then Exit Sub  
lastRow = ws.Cells(ws.Rows.Count, "A").End(xlUp).Row  
If lastRow \< 2 Then lastRow = 200  
ws.Rows(1).Font.Bold = True

ws.Rows(1).Interior.Color = RGB(31, 78, 121)  
ws.Rows(1).Font.Color = vbWhite  
AddListValidation ws, "Status", "NEW-Open,Open,In Progress,Pending
Validation,Reopened,Needs Review,Closed,Accepted Risk,False Positive,Not
Applicable,Remediated,Superseded,Technical Dependency", lastRow  
AddListValidation ws, "Severity",
"Critical,High,Medium,Low,Info,Unknown", lastRow  
AddListValidation ws, "CAT", "CAT I,CAT II,CAT III,Unknown", lastRow  
AddListValidation ws, "SLAStatus", "OVERDUE,Due Soon,Near Due,On
Track,No Due Date", lastRow  
End Sub  
  
Private Sub AddListValidation(ByVal ws As Worksheet, ByVal headerText As
String, ByVal csvList As String, ByVal lastRow As Long)  
Dim col As Long  
col = FindHeaderColumn(ws, headerText)  
If col = 0 Then Exit Sub  
With ws.Range(ws.Cells(2, col), ws.Cells(lastRow, col)).Validation  
.Delete  
.Add Type:=xlValidateList, AlertStyle:=xlValidAlertStop,
Operator:=xlBetween, Formula1:=csvList  
.IgnoreBlank = True  
.InCellDropdown = True  
.ErrorTitle = "FORGE approved values"  
.ErrorMessage = "Select a value from the RC3.5.6 approved list."  
End With  
End Sub  
  
Private Function FindHeaderColumn(ByVal ws As Worksheet, ByVal
headerText As String) As Long  
Dim c As Range  
For Each c In ws.Rows(1).Cells  
If Trim\$(CStr(c.Value)) = headerText Then  
FindHeaderColumn = c.Column  
Exit Function  
End If  
If c.Column \> 80 Then Exit For  
Next c  
FindHeaderColumn = 0  
End Function  
  
Private Sub ApplyColorMatrixFills()  
Dim ws As Worksheet, lastRow As Long, r As Long  
On Error Resume Next  
Set ws = ThisWorkbook.Worksheets("Color Guide Matrix")  
On Error GoTo 0  
If ws Is Nothing Then Exit Sub  
lastRow = ws.Cells(ws.Rows.Count, "B").End(xlUp).Row  
For r = 2 To lastRow  
ApplyValueColor ws.Cells(r, "B"), CStr(ws.Cells(r, "B").Value)  
ApplyValueColor ws.Cells(r, "E"), CStr(ws.Cells(r, "B").Value)  
Next r

End Sub  
  
Private Sub ApplyValueColor(ByVal target As Range, ByVal valueText As
String)  
Select Case valueText  
Case "Critical": target.Interior.Color = RGB(128, 0, 0):
target.Font.Color = vbWhite  
Case "High", "CAT I", "OVERDUE", "Open", "NEW-Open":
target.Interior.Color = RGB(255, 0, 0): target.Font.Color = vbWhite  
Case "Medium", "CAT II", "Near Due", "Pending Validation", "Technical
Dependency": target.Interior.Color = RGB(255, 192, 0): target.Font.Color
= vbWhite  
Case "Low", "CAT III", "On Track": target.Interior.Color = RGB(0, 176,
80): target.Font.Color = vbWhite  
Case "Info", "Unknown", "No Due Date", "Closed", "Remediated",
"Superseded": target.Interior.Color = RGB(128, 128, 128):
target.Font.Color = vbWhite  
Case "Due Soon": target.Interior.Color = RGB(128, 0, 0):
target.Font.Color = vbWhite  
Case "In Progress": target.Interior.Color = RGB(91, 155, 213):
target.Font.Color = vbWhite  
Case "Reopened": target.Interior.Color = RGB(192, 0, 0):
target.Font.Color = vbWhite  
Case "Needs Review": target.Interior.Color = RGB(237, 125, 49):
target.Font.Color = vbWhite  
Case "Accepted Risk": target.Interior.Color = RGB(112, 48, 160):
target.Font.Color = vbWhite  
Case "False Positive": target.Interior.Color = RGB(166, 77, 121):
target.Font.Color = vbWhite  
Case "Not Applicable": target.Interior.Color = RGB(191, 191, 191):
target.Font.Color = vbWhite  
End Select  
target.Font.Bold = True  
End Sub  
  
Public Sub CaptureManualState()  
Debug.Print "FORGE manual state capture started " & Now  
End Sub  
  
Public Sub ReapplyManualState()  
Debug.Print "FORGE manual state reapply started " & Now  
End Sub  
  
Public Sub RefreshDashboardPivots()  
Dim ws As Worksheet, pt As PivotTable  
For Each ws In ThisWorkbook.Worksheets  
For Each pt In ws.PivotTables  
pt.RefreshTable  
Next pt  
Next ws  
End Sub  
  
Public Sub RunParitySelfCheck()  
Dim required As Variant, i As Long  
required = Array("Executive Summary", "Raw Source", "File Manifest",
"Source Pivot", "Vulnerability POAM", "Compliance POAM", "Application
POAM", "Compliance Baseline", "PPSM Pivot", "Manual State", "Lite
History", "Finding History", "Run Ledger", "Run Comparison", "eMASS
Export Preview", "Assurance Dashboard", "Color Guide Matrix",
"ReadMe")  
... remaining code is included in
FORGE_ALL_IN_ONE_CODE_RC3_5_6_PATCH3_INTERCHANGEABLE.txt

# 9. Commands for Python Primary / PowerShell Optional Launch

### Single run

powershell.exe -ExecutionPolicy Bypass -File
.\Run-FORGE_RC3_5_6_FullLocal.ps1 -InputDir C:\ACAS\Run01 -Yes

### Five-run clean validation loop

1..5 \| ForEach-Object {  
\$runFolder = "C:\ACAS\Run{0:d2}" -f \$\_  
powershell.exe -ExecutionPolicy Bypass -File
.\Run-FORGE_RC3_5_6_FullLocal.ps1 \`  
-InputDir \$runFolder \`  
-Yes  
}

# 10. Release Gate Checklist

| **Gate**              | **Pass condition**                                                                                                                       |
|-----------------------|------------------------------------------------------------------------------------------------------------------------------------------|
| Version               | JSON, workbook metadata, ReadMe, Executive Summary, and CODEX all say RC3.5.6                                                            |
| Current-run sheets    | Raw Source, Source Pivot, Compliance Baseline, POAMs, PPSM, eMASS reflect current input scope only                                       |
| History sheets        | Finding History and Run Ledger append only when history_appended = true; replay does not duplicate finding history                       |
| Visuals               | Color Guide Matrix has actual fills; POAM dropdowns exist; dashboard metrics match runtime JSON                                          |
| Interchangeability    | Non-Python lanes are not promoted until they match Python baseline output using same inputs                                              |
| Component persistence | No correction may remove already-working replay, duplicate skip, history append, empty-run block, dashboard, dropdown, or color behavior |

# 11. Component Persistence Assessment for This Alignment

- Python runner retained from Patch 2; no executable regression
  introduced by this CODEX alignment.

- PowerShell launcher retained as optional invocation layer only.

- Patch 2 runtime fixes are now explicitly codified for PQ, macros, and
  other pathways.

- All-in-one code reference now includes Python, PowerShell, Power Query
  M, and VBA modules.

- CODEX now states that other lanes cannot be considered interchangeable
  until they pass parity comparison against Python baseline output.
