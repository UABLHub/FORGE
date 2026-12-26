# **ACAS POA&M Solution Technical Rulebook**

## **1. Finding Layers**

### **Finding History**

This is the evidence layer.

Granularity:

One row per host / IP / finding instance

Required keys:

InstanceKey = Platform \| Host \| IP \| FindingKey

Example:

RHEL\|rhel-01\|10.0.0.5\|VUL\|RHEL\|26917\|CVE-2020-26917

### **Grouped Finding / POA&M Layer**

This is the operational layer.

Granularity:

One row per FindingKey

Vulnerability key:

FindingKey = VUL \| Platform \| PluginID \| CVE

If CVE is blank:

FindingKey = VUL \| Platform \| PluginID \| PluginName

Compliance key:

FindingKey = COMP \| Platform \| STIGID \| RuleID \| CAT

Do **not** use a hash-only FindingKey as the primary visible key. It is
harder to troubleshoot.

# **2. CAT Parsing Logic**

Compliance CAT must be parsed from ACAS / Nessus Cross References.

Common patterns:

CAT \#I

CAT \#II

CAT \#III

CAT\|I

CAT\|II

CAT\|III

CAT I

CAT II

CAT III

Correct parsing order matters.

Always check:

CAT III

CAT II

CAT I

in that order.

Why:

CAT I

is a substring of:

CAT II

CAT III

Bad logic can misclassify CAT III as CAT I.

### **Power Query logic concept**

****if Text.Contains(cr, "CAT \#III") or Text.Contains(cr, "CAT\|III")
or Text.Contains(cr, "CAT III") then "CAT III"

else if Text.Contains(cr, "CAT \#II") or Text.Contains(cr, "CAT\|II") or
Text.Contains(cr, "CAT II") then "CAT II"

else if Text.Contains(cr, "CAT \#I") or Text.Contains(cr, "CAT\|I") or
Text.Contains(cr, "CAT I") then "CAT I"

else "Unknown"

### **Python logic concept**

****for cat in ("III", "II", "I"):

if re.search(rf"CAT\s\*\[#\|:\]?\s\*{cat}\b", cross_refs, re.I):

return f"CAT {cat}"

return "Unknown"

If CAT is missing:

CAT = Unknown

Route to Needs Review

Do not default to CAT II



# **3. Compliance Result Logic**

Compliance files can represent results several ways.

Inputs may include:

Severity = High

Severity = Medium

Severity = Low

Plugin Output contains Result: FAILED

Plugin Output contains Result: WARNING

Plugin Output contains Result: PASSED

### **Required interpretation**

| **ACAS / SCAP Signal**           | **Internal Result** | **POA&M Eligible?**       |
|----------------------------------|---------------------|---------------------------|
| Result: FAILED                   | FAILED              | Yes                       |
| Severity = High compliance row   | FAILED              | Yes                       |
| Result: WARNING                  | MANUAL              | Yes                       |
| Severity = Medium compliance row | MANUAL              | Yes                       |
| Result: PASSED                   | PASSED              | No, unless Include Passed |
| Severity = Low compliance row    | PASSED / Evidence   | No, unless Include Passed |
| Unknown result                   | UNKNOWN             | Needs Review              |

## **Medium Compliance Handling**

This is important.

For compliance scans:

Medium usually means Manual Check / Warning

It should not be discarded.

It should become:

Result = MANUAL

POA&M Eligible = Yes

Status = Open unless carried forward

Why:

Manual checks often persist from SCAP to SCAP because they are not
automatically verifiable. Their analyst notes, accepted risk status,
milestones, and evidence must carry forward by FindingKey.

# **4. SLA / Due Date Rules**

## **Vulnerability SLA**

| **Severity** | **SLA Days** |
|--------------|--------------|
| Critical     | 21           |
| High         | 21           |
| Medium       | 45           |
| Low          | 180          |
| Info         | 180          |

## **Compliance SLA**

| **CAT** | **SLA Days**               |
|---------|----------------------------|
| CAT I   | 30                         |
| CAT II  | 90                         |
| CAT III | 180                        |
| Unknown | No Due Date / Needs Review |

## **Due Date Formula**

For grouped POA&M rows:

DueDate = MIN(FirstObserved for all instances under FindingKey) + SLA
Days

Not:

LastObserved

Scan Date

Workbook Created Date

Latest Host FirstObserved

### **Excel formula concept**

Assuming:

Earliest FirstObserved = \[@\[Earliest FirstObserved\]\]

SLADays = \[@\[SLADays\]\]

Formula:

=IF(OR(\[@\[Earliest
FirstObserved\]\]="",\[@SLADays\]=""),"",\[@\[Earliest
FirstObserved\]\]+\[@SLADays\])

DueDate must be a **real Excel date**, not text.

Correct display:

yyyy-mm-dd

Wrong:

'2026-01-15 stored as string



# **5. SLA Status Formula**

Calculate based on:

DaysRemaining = DueDate - TODAY()



| **SLA Status** | **Formula Logic**   | **Color** |
|----------------|---------------------|-----------|
| OVERDUE        | DueDate \< TODAY()  | Red       |
| Due Soon       | 0–5 days remaining  | Maroon    |
| Near Due       | 6–15 days remaining | Amber     |
| On Track       | 16+ days remaining  | Green     |
| No Due Date    | DueDate blank       | Gray      |

### **Excel formula**

****=IF(\[@\[Due Date\]\]="","No Due Date",

IF(\[@\[Due Date\]\]\<TODAY(),"OVERDUE",

IF(\[@\[Due Date\]\]-TODAY()\<=5,"Due Soon",

IF(\[@\[Due Date\]\]-TODAY()\<=15,"Near Due","On Track"))))

For Python snapshot:

def sla_status(due_date, as_of):

if not due_date:

return "No Due Date"

days = (due_date - as_of).days

if days \< 0:

return "OVERDUE"

if days \<= 5:

return "Due Soon"

if days \<= 15:

return "Near Due"

return "On Track"

Recommendation:

DueDate = static date

SLAStatus = live Excel formula where possible



# **6. Required Color Scheme**

## **Severity Colors**

| **Severity** | **Cell Fill**        | **Font** |
|--------------|----------------------|----------|
| Critical     | Dark Maroon \#800000 | White    |
| High         | Red \#FF0000         | White    |
| Medium       | Amber \#FFC000       | Black    |
| Low          | Green \#00B050       | White    |
| Info         | Gray \#808080        | White    |

## **CAT Colors**

| **CAT** | **Cell Fill**  | **Font** |
|---------|----------------|----------|
| CAT I   | Red \#FF0000   | White    |
| CAT II  | Amber \#FFC000 | Black    |
| CAT III | Green \#00B050 | White    |
| Unknown | Gray \#808080  | White    |

## **SLA Status Colors**

| **SLA Status** | **Cell Fill**   | **Font** |
|----------------|-----------------|----------|
| OVERDUE        | Red \#FF0000    | White    |
| Due Soon       | Maroon \#800000 | White    |
| Near Due       | Amber \#FFC000  | Black    |
| On Track       | Green \#00B050  | White    |
| No Due Date    | Gray \#808080   | White    |

## **Workflow Status Colors**

| **Status**           | **Cell Fill**       | **Font** |
|----------------------|---------------------|----------|
| Open                 | Red \#FF0000        | White    |
| In Progress          | Blue \#5B9BD5       | White    |
| Pending Validation   | Amber \#FFC000      | Black    |
| Technical Dependency | Dark Blue \#4472C4  | White    |
| Accepted Risk        | Purple \#7030A0     | White    |
| Closed               | Gray \#808080       | White    |
| Reopened             | Dark Red \#C00000   | White    |
| False Positive       | Mauve \#A64D79      | White    |
| Not Applicable       | Light Gray \#BFBFBF | Black    |
| Needs Review         | Orange \#ED7D31     | White    |

Important:

Apply actual cell fill.

Do not rely on font color only.

Do not allow alternating row banding to override risk cells.



# **7. Conditional Formatting Formulas**

## **Severity**

Apply to Severity column.

=\$F4="Critical"

=\$F4="High"

=\$F4="Medium"

=\$F4="Low"

=\$F4="Info"

## **CAT**

Apply to CAT column.

=\$G4="CAT I"

=\$G4="CAT II"

=\$G4="CAT III"

=\$G4="Unknown"

## **Status**

Apply to Status column.

=\$I4="Open"

=\$I4="In Progress"

=\$I4="Pending Validation"

=\$I4="Technical Dependency"

=\$I4="Accepted Risk"

=\$I4="Closed"

=\$I4="Reopened"

=\$I4="False Positive"

=\$I4="Not Applicable"

=\$I4="Needs Review"

## **SLAStatus**

Apply to SLAStatus column.

=\$Q4="OVERDUE"

=\$Q4="Due Soon"

=\$Q4="Near Due"

=\$Q4="On Track"

=\$Q4="No Due Date"

Column letters must be adjusted per sheet.

Best practice:

Use table structured references where possible.

Use direct fills for current values.

Use conditional formatting for future edits.



# **8. Dropdown Lists**

Dropdowns required for:

Status

Severity

CAT

SLAStatus

## **Status dropdown**

****Open

In Progress

Pending Validation

Technical Dependency

Accepted Risk

Closed

Reopened

False Positive

Not Applicable

Needs Review

## **Severity dropdown**

****Critical

High

Medium

Low

Info

## **CAT dropdown**

****CAT I

CAT II

CAT III

Unknown

## **SLAStatus dropdown**

****OVERDUE

Due Soon

Near Due

On Track

No Due Date

Note:

Severity, CAT, and SLAStatus are normally source-derived or
formula-derived.

Dropdowns exist for controlled correction/testing.

Status is user-controlled.



# **9. Manual Persistence / Comment Stacking**

Manual fields must never be overwritten by refresh.

Protected carry-forward fields:

Assigned To

Status

Milestones and Updates

Target Completion

Actual Completion Date

Admin Comments/Evidence

Staging fields:

New Milestone/Update

New Admin Comment/Evidence

## **Stacking rule**

If user enters a new milestone:

Patched DEV servers

Next run converts it to:

\[2026-06-07\]

Patched DEV servers

\[2026-05-21\]

Previous milestone

Same for Admin Comments/Evidence.

## **Merge rule**

****Current grouped findings

LEFT JOIN historical/manual tracker

ON FindingKey

If FindingKey exists:

carry forward manual fields

If new:

blank manual fields

Status = Open

If disappeared from scan:

retain as Closed/Remediated



# **10. Closed / Remediated Logic**

A finding is closed when:

FindingKey existed in previous active workbook

AND

FindingKey does not exist in current scan

AND

Status was not Accepted Risk / Not Applicable / False Positive

Then set:

Status = Closed

Actual Completion Date = Current Run Date

SLAStatus = Closed / No Active SLA

Recommended extra field:

Closure Reason = Not Observed In Current Scan

Do not delete closed rows.

# **11. Needs Review Logic**

Route to Needs Review if:

Missing Host

Missing IP

Missing FirstObserved

Missing PluginID

Missing Severity

Compliance row missing CAT

Compliance row missing RuleID/STIGID

Bad date

Unknown SourceType

Malformed row

Duplicate/conflicting FindingKey

Needs Review tab must show:

SourceFile

Row Number

Reason

PluginID

PluginName

Host

IP

Raw Severity

Cross References

Plugin Output

Suggested Fix



# **12. Power Query Parity Requirements**

Power Query must match Python exactly.

## **FindingKey parity**

Python and Power Query must both produce:

VUL\|Platform\|PluginID\|CVE

and:

COMP\|Platform\|STIGID\|RuleID\|CAT

## **Compliance POA&M filter**

Power Query must include only:

FAILED

MANUAL

unless Include Passed is enabled.

Do not include PASSED compliance rows in Compliance POAM.

## **Mixed-schema handling**

Power Query cannot expand columns based only on the first file.

It must combine heterogeneous schemas safely.

Wrong:

Table.ColumnNames(FirstFile)

Better:

Table.Combine(ListOfTables)

with alias fallback columns added later.

# **13. Executive Summary Requirements**

Executive Summary must include:

## **Metadata section**

****Environment Name

System Owner

ISSO

ISSM

RunID

Workbook Created

As Of Date

Scan Sources

Scan Versions

## **KPI section**

****Total Current Findings

Vulnerability POAM Rows

Compliance POAM Rows

Critical

High

Medium

Low

CAT I

CAT II

CAT III

OVERDUE

Due Soon

Near Due

On Track

Closed

Needs Review

## **Required charts**

****Findings by Platform

Severity Distribution

Compliance CAT Distribution

SLA Status

Overdue by Platform

Aging Buckets

Top Findings by Host Count

Trend: FindingRows and OVERDUE

Every chart must:

Have a title

Have populated source range

Have correct source columns

Avoid text fields as series

Specific fix:

Overdue by Platform chart

must source only:

Platform + OverdueCount

Trend chart should only plot:

FindingRows

OVERDUE

not all numeric columns.

# **14. Validation Gates**

Validation must be computed, not self-attested.

Required validation counts:

FormulaErrorCount

DuplicateFindingKeyCount

MissingDueDateCount

MissingSeverityCount

MissingCATCount

NeedsReviewCount

UntitledChartCount

EmptyChartSourceCount

DropdownMissingCount

ConditionalFormatMissingCount

TabColorMissingCount

TextDateCount

ClosedFindingsCount

ReopenedFindingsCount

A PASS row should be based on actual calculation.

Example:

FormulaErrorCount = 0 → PASS

TextDateCount = 0 → PASS

UntitledChartCount = 0 → PASS



# **15. Error Handling**

Every pathway must handle:

Missing input folder

Empty input folder

Bad CSV

Duplicate file

Missing required column

Workbook open / locked

Missing Python

Missing openpyxl

Missing Power Query

Missing worksheet

Renamed header

Deleted table

Permission denied

User-facing error example:

ERROR: Master workbook is locked.

Close ACAS_POAM_Master.xlsx in Excel and rerun.

No data was written. Staging file preserved at:

C:\ACAS\Reports\\staging\RUN-001.xlsx



# **16. Overwrite Protection**

Always write to staging first.

Correct flow:

Create temp workbook

Validate workbook

Save as staging file

If validation passes:

replace final workbook

Else:

preserve staging and abort

Never overwrite the only historical workbook directly.

# **17. Required Tabs**

Every pathway should produce equivalent tabs.

Executive Summary

Vulnerability POAM

Compliance POAM

ReadMe

Finding History

All Vulnerabilities

All Compliance

All Current Findings Pivot Source

Trend History

Import History

Ingest Manifest

Needs Review

Validation

Visual Validation

Color Legend

Manual Input Tables

Executive Summary Source

Optional platform tabs:

Vulnerability - Windows

Vulnerability - RHEL

Vulnerability - Database

Vulnerability - Container

Vulnerability - Registry

Vulnerability - Application

Vulnerability - Cloud

Vulnerability - Network

Compliance - Windows

Compliance - RHEL

Compliance - Database

Compliance - Container

Compliance - Application

Compliance - Cloud

Compliance - Network



# **18. Method-Agnostic Standard**

Whether using:

Python

Power Query

Power Automate

Power Apps

AWS

the output must match:

Same FindingKey

Same InstanceKey

Same DueDate

Same SLAStatus

Same POAM rows

Same Needs Review rows

Same Executive Summary KPIs

Same validation logic

Same colors

Same dropdowns

Same historical retention


