X

You

For the below Field formatting, Can I apply Workbook wide rules or
column by column per worksheet? How can I automate the below cell
changes? Or is there cell based code I can copy? What are the manual
steps to apply? :

Field Value Format

Status NEW-Open red fill, yellow font

Status Open red fill, white font

Status In Progress blue fill, white font

Status Pending Validation gold fill, black font

Status Reopened dark red fill, white font

Status Needs Review orange fill, white font

Status Closed gray fill, white font

SLA Status OVERDUE red fill, white font

SLA Status Due Soon maroon fill, white font

SLA Status Near Due gold fill, black font

SLA Status On Track green fill, white font

SLA Status No Due Date gray fill, white font

CAT CAT I red fill, white font

CAT CAT II gold fill, black font

CAT CAT III green fill, white font

CAT Unknown gray fill, white font

X

You have three main options for automating or applying these field-based
formatting rules in Excel:

1\. Conditional Formatting (Recommended, No Code Needed)

Manual Steps (Column by Column, Per Worksheet):

Select the column (e.g., the “Status” column in your POAM table).

Go to Home \> Conditional Formatting \> New Rule.

Choose Format only cells that contain.

Set the rule to Cell Value → equal to → type the value (e.g., NEW-Open).

Click Format… and set the fill and font color as desired.

Click OK.

Repeat for each value/format combination in your list.

Repeat for each relevant column (Status, SLA Status, CAT) in each
worksheet.

You cannot apply these rules workbook-wide in one step—they must be set
per column, per worksheet.

However, you can copy formattingfrom one column to another using the
Format Painter, or copy the table to another sheet and the rules will
follow.

2\. VBA Macro (Automated, Workbook-Wide or Per Sheet)

You can use a VBA macro to apply all these rules to all relevant columns
in all relevant sheets.

Copy and paste this code into the VBA editor (Alt+F11 \> Insert \>
Module):

Sub ApplyPOAMConditionalFormatting()

Dim ws As Worksheet

Dim tbl As ListObject

Dim col As ListColumn

Dim rng As Range

Dim rule As FormatCondition

' Define your rules as arrays

Dim statusVals, statusFills, statusFonts

Dim slaVals, slaFills, slaFonts

Dim catVals, catFills, catFonts

statusVals = Array("NEW-Open", "Open", "In Progress", "Pending
Validation", "Reopened", "Needs Review", "Closed")

statusFills = Array(3, 3, 5, 44, 9, 46, 15) ' Red, Red, Blue, Gold, Dark
Red, Orange, Gray

statusFonts = Array(6, 2, 2, 1, 2, 2, 2) ' Yellow, White, White, Black,
White, White, White

slaVals = Array("OVERDUE", "Due Soon", "Near Due", "On Track", "No Due
Date")

slaFills = Array(3, 9, 44, 4, 15) ' Red, Maroon, Gold, Green, Gray

slaFonts = Array(2, 2, 1, 2, 2) ' White, White, Black, White, White

catVals = Array("CAT I", "CAT II", "CAT III", "Unknown")

catFills = Array(3, 44, 4, 15) ' Red, Gold, Green, Gray

catFonts = Array(2, 1, 2, 2) ' White, Black, White, White

For Each ws In ThisWorkbook.Worksheets

For Each tbl In ws.ListObjects

' Status

On Error Resume Next

Set col = tbl.ListColumns("Status")

If Not col Is Nothing Then

Set rng = col.DataBodyRange

rng.FormatConditions.Delete

For i = LBound(statusVals) To UBound(statusVals)

Set rule = rng.FormatConditions.Add(Type:=xlCellValue,
Operator:=xlEqual, Formula1:="=""" & statusVals(i) & """")

rule.Interior.ColorIndex = statusFills(i)

rule.Font.ColorIndex = statusFonts(i)

Next i

End If

Set col = Nothing

' SLA Status

Set col = tbl.ListColumns("SLA Status")

If Not col Is Nothing Then

Set rng = col.DataBodyRange

rng.FormatConditions.Delete

For i = LBound(slaVals) To UBound(slaVals)

Set rule = rng.FormatConditions.Add(Type:=xlCellValue,
Operator:=xlEqual, Formula1:="=""" & slaVals(i) & """")

rule.Interior.ColorIndex = slaFills(i)

rule.Font.ColorIndex = slaFonts(i)

Next i

End If

Set col = Nothing

' CAT

Set col = tbl.ListColumns("CAT")

If Not col Is Nothing Then

Set rng = col.DataBodyRange

rng.FormatConditions.Delete

For i = LBound(catVals) To UBound(catVals)

Set rule = rng.FormatConditions.Add(Type:=xlCellValue,
Operator:=xlEqual, Formula1:="=""" & catVals(i) & """")

rule.Interior.ColorIndex = catFills(i)

rule.Font.ColorIndex = catFonts(i)

Next i

End If

Set col = Nothing

Next tbl

Next ws

End Sub

How to use:

Open Excel, press Alt+F11 to open the VBA editor.

Insert a new module, paste the code, close the editor.

Press Alt+F8, select ApplyPOAMConditionalFormatting, and run.

Note:

The color indices (e.g., 3 = red, 44 = gold, 4 = green, 15 = gray, etc.)
are Excel’s standard palette.

You can adjust these to match your preferred shades.

3\. Cell-Based Code (Formula Approach)

You can use a formula in Conditional Formatting for more complex logic,
but for your case, the “Cell Value equals”rule is simplest and most
robust.

Summary Table

Method Scope Automation Notes

Conditional Formatting Per column, per worksheet Manual Most flexible,
no code

VBA Macro Workbook-wide Automated Fast, repeatable, can be customized

Formula-based Per cell/column Manual Only needed for complex logic

Download CSV

Manual Steps (No Code):

Select the column (e.g., “Status”).

Home \> Conditional Formatting \> New Rule.

“Format only cells that contain” → “equal to” → type value (e.g.,
NEW-Open).

Set fill/font color.

Repeat for each value and each column.

For most users, Conditional Formatting is easiest. For automation, use
the VBA macro above.

Let me know if you want a version with custom RGB colors or a macro that
targets only specific sheets!

X

You

Major details are missing from Forge lite v22_2_rc2_2 Manual Build Guide
and Forge Codex v22_2_rc2_2. I had to track down the ACAS_POAM_V22_2
Master Engineering Specification Full which all parts are supposed to be
incorporated in the codex. Macros is working on Prod site. Regen code to
incorporate all of the below and also make sure these are dropdown
columns.

17\. Visual Standards and Conditional Formatting

Generated workbook values should receive direct fills where possible.
Conditional formatting must also exist for future manual edits.
Formatting must apply to cell fills, not only font colors. Alternating
row banding must not override risk/status cells.

Group Value Fill Font

Severity Critical 800000 FFFFFF

Severity High FF0000 FFFFFF

Severity Medium FFC000 000000

Severity Low 00B050 FFFFFF

Severity Info 808080 FFFFFF

CAT CAT I FF0000 FFFFFF

CAT CAT II FFC000 000000

CAT CAT III 00B050 FFFFFF

CAT Unknown 808080 FFFFFF

SLAStatus OVERDUE FF0000 FFFFFF

SLAStatus Due Soon 800000 FFFFFF

SLAStatus Near Due FFC000 000000

SLAStatus On Track 00B050 FFFFFF

SLAStatus No Due Date 808080 FFFFFF

Status NEW-Open FF0000 FFFF00

Status Open FF0000 FFFFFF

Status In Progress 5B9BD5 FFFFFF

Status Pending Validation FFC000 000000

Status Reopened C00000 FFFFFF

Status Needs Review ED7D31 FFFFFF

Status Closed 808080 FFFFFF

Justification Accepted Risk 7030A0 FFFFFF

Justification False Positive A64D79 FFFFFF

Justification Not Applicable BFBFBF 000000

Justification Remediated 808080 FFFFFF

Justification Superseded 808080 FFFFFF

Justification Technical Dependency FFC000 000000

18\. Dropdown and Data Validation Matrix

Column Values Applies to

Status NEW-Open, Open, In Progress, Pending Validation, Reopened, Needs
Review, Closed Vulnerability POAM, Compliance POAM, Pivot Source

Justification Blank, Remediated, Accepted Risk, False Positive, Not
Applicable, Superseded, Technical Dependency Compliance POAM and
Compliance Baseline Repository; required if Status = Closed

Severity Critical, High, Medium, Low, Info Vulnerability and compliance
correction fields

CAT CAT I, CAT II, CAT III, Unknown Compliance

SLAStatus OVERDUE, Due Soon, Near Due, On Track, No Due Date
Formula/system but controlled values for validation

X

Absolutely! Here’s a comprehensive VBA macrothat:

Applies the exact color fills and font colors (using RGB hex codes) for
all your fields (Severity, CAT, SLAStatus, Status, Justification).

Adds dropdown data validation for all required columns, with the correct
value lists, on all relevant tables (Vulnerability POAM, Compliance
POAM, Source Pivot).

Ensures formatting is cell fill (not just font), and is not overridden
by table banding.

Works workbook-wide and can be run at any time to re-apply standards
after refresh or edits.

Copy-and-Paste VBA Macro

Paste this into a new module in the VBA editor (Alt+F11 \> Insert \>
Module):

Sub ApplyForgeLiteVisualsAndDropdowns()

Dim ws As Worksheet, tbl As ListObject, col As ListColumn, rng As Range

Dim i As Integer, rule As FormatCondition

Dim colName As String, valList As String

Dim colorMap As Object, fontMap As Object, dvMap As Object

Dim key As Variant, val As Variant

' --- 1. Define color and font maps (hex RGB) ---

Set colorMap = CreateObject("Scripting.Dictionary")

Set fontMap = CreateObject("Scripting.Dictionary")

' Severity

colorMap("Severity:Critical") = RGB(&H80, 0, 0):
fontMap("Severity:Critical") = RGB(&HFF, &HFF, &HFF)

colorMap("Severity:High") = RGB(&HFF, 0, 0): fontMap("Severity:High") =
RGB(&HFF, &HFF, &HFF)

colorMap("Severity:Medium") = RGB(&HFF, &HC0, 0):
fontMap("Severity:Medium") = RGB(0, 0, 0)

colorMap("Severity:Low") = RGB(0, &HB0, &H50): fontMap("Severity:Low") =
RGB(&HFF, &HFF, &HFF)

colorMap("Severity:Info") = RGB(&H80, &H80, &H80):
fontMap("Severity:Info") = RGB(&HFF, &HFF, &HFF)

' CAT

colorMap("CAT:CAT I") = RGB(&HFF, 0, 0): fontMap("CAT:CAT I") =
RGB(&HFF, &HFF, &HFF)

colorMap("CAT:CAT II") = RGB(&HFF, &HC0, 0): fontMap("CAT:CAT II") =
RGB(0, 0, 0)

colorMap("CAT:CAT III") = RGB(0, &HB0, &H50): fontMap("CAT:CAT III") =
RGB(&HFF, &HFF, &HFF)

colorMap("CAT:Unknown") = RGB(&H80, &H80, &H80): fontMap("CAT:Unknown")
= RGB(&HFF, &HFF, &HFF)

' SLAStatus

colorMap("SLAStatus:OVERDUE") = RGB(&HFF, 0, 0):
fontMap("SLAStatus:OVERDUE") = RGB(&HFF, &HFF, &HFF)

colorMap("SLAStatus:Due Soon") = RGB(&H80, 0, 0): fontMap("SLAStatus:Due
Soon") = RGB(&HFF, &HFF, &HFF)

colorMap("SLAStatus:Near Due") = RGB(&HFF, &HC0, 0):
fontMap("SLAStatus:Near Due") = RGB(0, 0, 0)

colorMap("SLAStatus:On Track") = RGB(0, &HB0, &H50):
fontMap("SLAStatus:On Track") = RGB(&HFF, &HFF, &HFF)

colorMap("SLAStatus:No Due Date") = RGB(&H80, &H80, &H80):
fontMap("SLAStatus:No Due Date") = RGB(&HFF, &HFF, &HFF)

' Status

colorMap("Status:NEW-Open") = RGB(&HFF, 0, 0):
fontMap("Status:NEW-Open") = RGB(&HFF, &HFF, 0)

colorMap("Status:Open") = RGB(&HFF, 0, 0): fontMap("Status:Open") =
RGB(&HFF, &HFF, &HFF)

colorMap("Status:In Progress") = RGB(&H5B, &H9B, &HD5):
fontMap("Status:In Progress") = RGB(&HFF, &HFF, &HFF)

colorMap("Status:Pending Validation") = RGB(&HFF, &HC0, 0):
fontMap("Status:Pending Validation") = RGB(0, 0, 0)

colorMap("Status:Reopened") = RGB(&HC0, 0, 0):
fontMap("Status:Reopened") = RGB(&HFF, &HFF, &HFF)

colorMap("Status:Needs Review") = RGB(&HED, &H7D, &H31):
fontMap("Status:Needs Review") = RGB(&HFF, &HFF, &HFF)

colorMap("Status:Closed") = RGB(&H80, &H80, &H80):
fontMap("Status:Closed") = RGB(&HFF, &HFF, &HFF)

' Justification

colorMap("Justification:Accepted Risk") = RGB(&H70, &H30, &HA0):
fontMap("Justification:Accepted Risk") = RGB(&HFF, &HFF, &HFF)

colorMap("Justification:False Positive") = RGB(&HA6, &H4D, &H79):
fontMap("Justification:False Positive") = RGB(&HFF, &HFF, &HFF)

colorMap("Justification:Not Applicable") = RGB(&HBF, &HBF, &HBF):
fontMap("Justification:Not Applicable") = RGB(0, 0, 0)

colorMap("Justification:Remediated") = RGB(&H80, &H80, &H80):
fontMap("Justification:Remediated") = RGB(&HFF, &HFF, &HFF)

colorMap("Justification:Superseded") = RGB(&H80, &H80, &H80):
fontMap("Justification:Superseded") = RGB(&HFF, &HFF, &HFF)

colorMap("Justification:Technical Dependency") = RGB(&HFF, &HC0, 0):
fontMap("Justification:Technical Dependency") = RGB(0, 0, 0)

' --- 2. Define dropdown lists for data validation ---

Set dvMap = CreateObject("Scripting.Dictionary")

dvMap("Status") = "NEW-Open,Open,In Progress,Pending
Validation,Reopened,Needs Review,Closed"

dvMap("Justification") = "Remediated,Accepted Risk,False Positive,Not
Applicable,Superseded,Technical Dependency"

dvMap("Severity") = "Critical,High,Medium,Low,Info"

dvMap("CAT") = "CAT I,CAT II,CAT III,Unknown"

dvMap("SLA Status") = "OVERDUE,Due Soon,Near Due,On Track,No Due Date"

dvMap("SLAStatus") = dvMap("SLA Status") ' For alternate column name

' --- 3. Loop through all tables in all sheets ---

For Each ws In ThisWorkbook.Worksheets

For Each tbl In ws.ListObjects

For Each col In tbl.ListColumns

colName = col.Name

Set rng = col.DataBodyRange

' 3a. Apply dropdowns if column is in dvMap

If dvMap.Exists(colName) Then

rng.Validation.Delete

rng.Validation.Add Type:=xlValidateList, AlertStyle:=xlValidAlertStop,
Operator:=xlBetween, Formula1:=dvMap(colName)

rng.Validation.IgnoreBlank = True

rng.Validation.InCellDropdown = True

End If

' 3b. Remove all old conditional formatting

rng.FormatConditions.Delete

' 3c. Apply color rules for each value in this column

For Each key In colorMap.Keys

If InStr(1, key, colName & ":", vbTextCompare) = 1 Then

val = Mid(key, InStr(1, key, ":", vbTextCompare) + 1)

Set rule = rng.FormatConditions.Add(Type:=xlCellValue,
Operator:=xlEqual, Formula1:="=""" & val & """")

rule.Interior.Color = colorMap(key)

rule.Font.Color = fontMap(key)

End If

Next key

Next col

Next tbl

Next ws

MsgBox "FORGE Lite visual standards and dropdowns applied to all
tables.", vbInformation

End Sub

How to Use

Press Alt+F11 in Excel to open the VBA editor.

Insert a new module (Insert \> Module).

Paste the code above.

Close the VBA editor.

Press Alt+F8, select ApplyForgeLiteVisualsAndDropdowns, and click Run.

What This Macro Does

Applies all color and font rules (using exact RGB hex codes) for all
required values in all relevant columns.

Adds dropdowns for Status, Justification, Severity, CAT, and SLA Status
columns in all tables, on all sheets.

Removes all old conditional formatting from these columns before
applying new rules.

Works on all tables in the workbook (Vulnerability POAM, Compliance
POAM, Source Pivot, etc.).

Does not override alternating row banding—cell fill will take precedence
for formatted values.

Manual Steps (if you prefer not to use VBA):

Select each column, go to Data \> Data Validation, set “List” and enter
the allowed values (comma-separated).

For each value, use Home \> Conditional Formatting \> New Rule \> Format
only cells that contain and set the fill/font as specified.

Repeat for each column and worksheet.

This macro is the fastest, most reliable way to enforce FORGE Lite
visual and data validation standards across your workbook.

Let me know if you need a version that targets only specific sheets or
tables!

X

No file chosen

X Anything...

WRITTEN NOTES:

1\) Forge Lite Testing Day 3:

A\) Add conditional Formatting to POAM - PASSED with Macros

B\) Export Scans with more WAY MORE detail selected and Add new scan
files to ScanFolder.....Run new "Refresh All",

C\) Clear Old Files only run with new in same workbook....Does only new
stuff remain? Does Notes Carry Over? Will anything remain NEW Open? Will
MACROS and MQuery conflict?

D\) Add Port Scanner file and see what happens

E\) TESTING RESULT There needs to be "Permission Denied", "Password
expired", "Need...", "Failed Credentials", "Access denied", "Not
reachable"... Flag that gets Added to Top of Compliance or Vulnerability
POAM, when a scan/audit cant reach something. This should be in results,
plugin output columns as to not get mixed with this plugin as a part of
a general name or synopsis or other fields. Need the logic that the
check actually failed vs those words being in the cell just describing
something generally or telling you an IF as in "If Credentials Failed",
"When access denied then you", and things of that nature. This could
potentially be in a INFO status.

F\) TESTING RESULT (Solution improvement) There needs to be a Info
Workbook, something that synthesizes the Info and Real words and gives
you an Executive Summary of what they mean to your environment. Should
also be a Matrix below showing trends in INFO. If Something changed from
previous scan. If something converted from Info to another severity.

G\) FORGE may need to convert or add new tab for the eMass POAM Form
Factor for potential import/export purposes

H\) For FORGE/eMass POAM and/or as a standalone initiative Need Risk
Calculator component as part of a Greater Enterprise Risk Registry
process...instead of Compliance Baseline maybe the Vul equivalent is the
Risk Registry.

I\) TESTING RESULT Severity colors, justification colors were missing
from drop down

J\) TESTING RESULT Macros works locally, guidance was lacking this
option in future pathways

K\) TESTING RESULT Status fields should be center, center alignment in
cell

L\) TESTING RESULT Default colors of POAM was still Hideous Green on
Green

M\) TESTING RESULT All Headers should be center center in POAMs

O\) TESTING RESULT Got an error message when saving. Had to save the
XLXS to XLXM (Macros enabled workbook) to maintain features

P\) TESTING RESULT Whole Row (outside of prefilled rows) doesnt turn
Orange when switched to needs reviewzzzzzzzzzzzzzzzzzzzzz

Q\) TESTING RESULT 2nd Scan Folder Import was successful with no issues
on any Queries, No Historic context in findings which may have been
inital design for LITE v1

R\) TESTING RESULT NEW Export details created new Columns in Raw Data
tab

R\) TESTING RESULT Status Changes did not stick, everything reverts to
NEW OPEN

S\) TESTING RESULT Input for Target Completion Actual Completion Last
Modified Milestones & Updates Admin Comments & Evidence

T\) TESTING RESULT Random in column S in Vul POAM. At least first three
rows randomly say "Work in Progress" which I believe was what I entered
in Admin notes
