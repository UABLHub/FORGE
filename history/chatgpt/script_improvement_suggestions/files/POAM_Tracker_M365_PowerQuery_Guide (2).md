**M365 / Power Query Implementation Guide**

*Building the Master POA&M & Vulnerability Tracker with no scripting —
Power Query, Excel Tables, PivotTables, and Power Automate*

This guide builds the same tracker as the Master_POAM_Tracker workbook,
but entirely with native Microsoft 365 capabilities — for environments
where Python or other scripting is prohibited. The heavy lifting
(ingesting raw ACAS/Nessus CSV exports, separating vulnerability from
compliance findings, and extracting the true STIG category) is done in
Power Query (the Get & Transform engine built into Excel). Aging,
mandate, and status logic live as Excel Table formulas. Summaries are
native PivotTables. Optional automation uses Power Automate.

**Note:** Power Query and Power Automate are Microsoft 365 low-code
tools, not scripting. The one place true scripting (Office Scripts /
TypeScript) would normally appear is auto-refresh; Step 9 gives a
no-scripting alternative so the whole solution stays compliant with a
no-scripting policy.

Architecture at a glance

- ACAS / Tenable.sc exports raw CSVs (vulnerability scans and compliance
  scans) to one central drop folder — a SharePoint document library or a
  network folder.

- Power Query reads the whole folder, combines the files, separates Vuln
  vs Compliance, and parses the true STIG CAT out of the Cross Reference
  field.

- The cleaned data loads into an Excel Table (the Raw Data master).
  Table formulas add Finding Key, Days Open, Mitigation Mandate, Mandate
  Due Date, and Mandate Status.

- A small merge query attaches manual notes (POC, status, AO memo) by
  Finding Key so they survive every refresh.

- PivotTables and PivotCharts produce the Vulnerability, Compliance, and
  Dashboard views.

- Power Automate optionally watches the folder and emails the team when
  new scans land, and emails leadership on a schedule.

Before you start

- Confirm the raw export contains a way to tell the two scan types apart
  — ideally a Type column (values like active/passive/agent vs
  compliance) or the engine Plugin IDs (21156 Windows, 21157 Unix/Linux,
  24760 Cisco/Network, 66758 SCAP/OVAL). If neither is present, adjust
  the ACAS report template to include the Type column.

- Confirm the Cross Reference field is included in the compliance export
  — that is where the CAT level lives.

- Decide where the drop folder lives. SharePoint/OneDrive is preferred
  because Power Automate can trigger on it.

- Excel 2016+ or Microsoft 365 (Power Query is built in under Data \>
  Get Data).

Build sequence

Step 1 — Create the central drop folder

Designate one folder for all raw .csv exports (e.g., a SharePoint
library named ACAS-Scan-Drop). Point ACAS/Tenable.sc scheduled exports
at it. Keep vulnerability and compliance exports in the same folder; the
queries below sort them out.

Step 2 — Vulnerability query (From Folder)

In Excel: Data \> Get Data \> From File \> From Folder, point at the
drop folder, then Transform Data to open the Power Query Editor. Replace
the generated steps with the M below (Home \> Advanced Editor). This
combines every CSV, keeps the non-compliance rows, and tags them.

let

Source = Folder.Files("C:\ACAS\Drop"),

CsvFiles = Table.SelectRows(Source, each \[Extension\] = ".csv"),

AddData = Table.AddColumn(CsvFiles, "Data", each

Csv.Document(\[Content\], \[Delimiter=",", Encoding=65001,
QuoteStyle=QuoteStyle.Csv\])),

Promote = Table.AddColumn(AddData, "Tbl", each

Table.PromoteHeaders(\[Data\], \[PromoteAllScalars=true\])),

Combined = Table.Combine(Promote\[Tbl\]),

// keep everything that is NOT a compliance row

VulnOnly = Table.SelectRows(Combined, each

Text.Lower(Record.FieldOrDefault(\_, "Type", "")) \<\> "compliance"),

Tagged = Table.AddColumn(VulnOnly, "Scan Type", each "Vuln", type text)

in

Tagged

**If there is no Type column:** swap the VulnOnly line for a Plugin-ID
test — keep rows whose Plugin is NOT one of the compliance engines:

VulnOnly = Table.SelectRows(Combined, each

not List.Contains({"21156","21157","24760","66758"},

Text.From(Record.FieldOrDefault(\_, "Plugin", "")))),

Step 3 — Compliance query and the STIG-CAT fix

Create a second query the same way (or right-click the first query \>
Duplicate). This keeps only compliance rows and adds the True STIG
Severity column by reading the Cross Reference text. This is the step
that is clumsy in plain Excel and clean in Power Query.

let

Source = Folder.Files("C:\ACAS\Drop"),

CsvFiles = Table.SelectRows(Source, each \[Extension\] = ".csv"),

AddData = Table.AddColumn(CsvFiles, "Data", each

Csv.Document(\[Content\], \[Delimiter=",", Encoding=65001,
QuoteStyle=QuoteStyle.Csv\])),

Promote = Table.AddColumn(AddData, "Tbl", each

Table.PromoteHeaders(\[Data\], \[PromoteAllScalars=true\])),

Combined = Table.Combine(Promote\[Tbl\]),

CompOnly = Table.SelectRows(Combined, each

Text.Lower(Record.FieldOrDefault(\_, "Type", "")) = "compliance"),

AddCAT = Table.AddColumn(CompOnly, "True STIG Severity", each

let cr = Text.Upper(Text.From(Record.FieldOrDefault(\_, "Cross
References", "")))

in

if Text.Contains(cr, "CAT \#III") or Text.Contains(cr, "CAT\|III") or
Text.Contains(cr, "CAT III") then "CAT III"

else if Text.Contains(cr, "CAT \#II") or Text.Contains(cr, "CAT\|II") or
Text.Contains(cr, "CAT II") then "CAT II"

else if Text.Contains(cr, "CAT \#I") or Text.Contains(cr, "CAT\|I") or
Text.Contains(cr, "CAT I") then "CAT I"

else "Not Found", type text),

Tagged = Table.AddColumn(AddCAT, "Scan Type", each "Compliance", type
text)

in

Tagged

**Real Cross References format:** an ACAS compliance row stores
everything as a comma-separated list of “\<framework\> \#\<value\>”
tokens, e.g. “...,CAT \#II,CCI \#CCI-000764,Rule-ID
\#SV-254244r958482_rule,STIG-ID \#WN22-00-000070,Vuln-ID \#V-254244”.
The CAT severity is the “CAT \#II” token (hash-delimited) — there is no
separate CAT column. The M above also tolerates older “CAT\|II” / “CAT
II” renderings.

**Order matters:** test CAT III, then CAT II, then CAT I. “CAT \#I” is a
substring of both “CAT \#II” and “CAT \#III”, so checking CAT I first
would mislabel everything as CAT I. The order above is correct.

Remember the ACAS mapping these results carry: High = Failed, Medium =
Manual Check, Low = Passed. The True STIG Severity you just parsed is
the audit-relevant category — not the raw ACAS severity.

Step 4 — Append into the Master query

Home \> Append Queries \> Append as New, choose the Vulnerability and
Compliance queries. Power Query lines up matching column names and
stacks the rows. Name the result Master.

let

Master = Table.Combine({Vulnerability, Compliance})

in

Master

Set only the Master query to load to a worksheet (the others can be
Connection only): Close & Load To \> Table, on a sheet named Raw Data.

Step 5 — Enrichment columns (Excel Table formulas)

After Master loads as a Table (say it is named tblMaster), add these
calculated columns by typing the formula into the first data row of a
new column — Excel fills the whole column and re-fills on every refresh.
Structured references keep them readable.

**Finding Key**

=\[@\[Host ID\]\]&"-"&\[@Plugin\]

**Days Open**

=IF(\[@\[First Discovered\]\]="","",

IF(OR(\[@\[Tracking Status\]\]="Closed - Mitigated",\[@\[Tracking
Status\]\]="Risk Accepted"),

\[@\[Last Observed\]\]-\[@\[First Discovered\]\],

TODAY()-\[@\[First Discovered\]\]))

**Mitigation Mandate (Days)**

=IF(\[@\[Scan Type\]\]="Compliance",

IF(\[@\[True STIG Severity\]\]="CAT I",30,

IF(\[@\[True STIG Severity\]\]="CAT II",90,

IF(\[@\[True STIG Severity\]\]="CAT III",180,""))),

IF(OR(\[@Severity\]="Critical",\[@Severity\]="High"),21,

IF(\[@Severity\]="Medium",45,

IF(OR(\[@Severity\]="Low",\[@Severity\]="Info"),180,""))))

**Mandate Due Date**

=IF(OR(\[@\[First Discovered\]\]="",\[@\[Mitigation Mandate
(Days)\]\]=""),"",

\[@\[First Discovered\]\]+\[@\[Mitigation Mandate (Days)\]\])

**Mandate Status**

=IF(\[@\[Tracking Status\]\]="Closed - Mitigated","Closed",

IF(\[@\[Tracking Status\]\]="Risk Accepted","Risk Accepted",

IF(\[@\[Mandate Due Date\]\]="","",

IF(TODAY()\>\[@\[Mandate Due Date\]\],"OVERDUE","On Track"))))

**Tip:** add a Conditional Formatting rule on Mandate Status (OVERDUE =
red, On Track = green) and on Severity / True STIG Severity, so the
colour tracks the recalculated value automatically.

Step 6 — Persist manual notes across refreshes (merge query)

Manual work must never be wiped when new scans import. Keep a separate
Excel Table named tblNotes with columns: Finding Key, POC, Remediation
Status, Target Completion, Notes, AO Memo. Then add a merge query that
joins the master to those notes on Finding Key.

let

Master = tblMaster, // the appended, enriched table

Notes = Excel.CurrentWorkbook(){\[Name="tblNotes"\]}\[Content\],

Merged = Table.NestedJoin(Master, {"Finding Key"},

Notes, {"Finding Key"}, "N", JoinKind.LeftOuter),

Out = Table.ExpandTableColumn(Merged, "N",

{"POC","Remediation Status","Target Completion","Notes","AO Memo"})

in

Out

- New findings appear with blank note fields — ready to assign.

- Findings no longer in the latest scan drop out of the working view
  (supersedence) but remain in tblNotes as history. Keep a separate
  Closed/Historical query filtered to those for audit retention.

- Because notes live in tblNotes keyed by Finding Key, they re-attach to
  the right finding on every refresh.

Step 7 — PivotTables, slicers, and charts

Build the summaries natively now that the data is in a Table. In real
Excel, PivotTables are reliable (the reason the generated workbook used
formula tables is that automated generation cannot create stable pivots
— that constraint does not apply when you build them yourself).

- Vulnerability pivot: Insert \> PivotTable from tblMaster. Report
  Filter = Scan Type (set to Vuln). Rows = Severity. Values = Count of
  Finding Key.

- Compliance pivot: same source. Filter = Scan Type (set to Compliance).
  Rows = True STIG Severity. Values = Count of Finding Key.

- Add Slicers for Host ID, Mandate Status, and KEW? so reviewers can
  filter visually.

- Insert a PivotChart on each (clustered column for severity / CAT, plus
  a pie for the severity mix).

Step 8 — Dashboard

- On a Dashboard sheet, place the PivotCharts and a few KPI cells that
  read the pivots with GETPIVOTDATA (total active, overdue count, KEV
  count).

- Add an aging view: a pivot or COUNTIFS over Days Open in buckets
  (0–30, 31–90, 91–180, 180+) filtered to active findings.

- Connect the slicers to multiple pivots (Slicer \> Report Connections)
  so one click filters the whole dashboard.

Step 9 — Refresh without scripting

Make the workbook self-updating using only native connection settings —
no Office Scripts required:

- Data \> Queries & Connections. Right-click the Master query \>
  Properties.

- Enable “Refresh data when opening the file,” “Refresh every N
  minutes,” and “Enable background refresh.”

- PivotTables: PivotTable Analyze \> Options \> Data \> “Refresh data
  when opening the file” so the pivots follow the query.

Step 10 — Power Automate (optional auto-trigger and email)

Power Automate adds the human-workflow layer without scripting:

- Notify on new scans: a cloud flow with trigger “When a file is created
  (properties only)” on the SharePoint scan-drop library, then “Send an
  email (V2)” to the team with a link to the workbook noting new data
  arrived.

- Scheduled leadership report: a “Recurrence” flow (e.g., weekly) that
  emails the workbook or a summary to leadership for the ConMon cadence.

**On true auto-refresh:** having Power Automate force a recalculated
refresh of an Excel file normally uses the “Run script” (Office Scripts)
action, which is TypeScript. If scripting is prohibited, rely on the
refresh-on-open / refresh-every-N-minutes settings from Step 9 instead,
and use Power Automate only for notification and delivery.

Reference — separating vulnerability vs compliance

| **Method**              | **Vulnerability rows**    | **Compliance rows**              |
|-------------------------|---------------------------|----------------------------------|
| Type column (best)      | active, passive, or agent | compliance                       |
| Plugin ID (bulletproof) | any other Plugin ID       | 21156 / 21157 / 24760 / 66758    |
| Cross Reference         | usually blank or CVE-only | populated with STIG ID, CCI, CAT |

Reference — mitigation mandate timelines

| **Severity / Category** | **Mandate** | **Notes**                                                |
|-------------------------|-------------|----------------------------------------------------------|
| IAVA — Critical / High  | 21 days     | Sooner if directed; can trigger DoDIN quarantine.        |
| IAVB — Medium           | 45 days     | Maintain secure baseline.                                |
| TA — Low / Info         | 180 days\*  | Routine patch cycle (\*value adjustable).                |
| STIG CAT I              | 30 days     | Immediate access / control bypass.                       |
| STIG CAT II             | 90 days     | Potential unauthorized access.                           |
| STIG CAT III            | 180 days    | Degrades C-I-A protection.                               |
| KEV / TASKORD           | 24–72 hrs   | CISA KEV or USCYBERCOM order overrides all of the above. |

Caveats and audit notes

- Large datasets: Power Query scales far better than worksheet formulas.
  If row counts get very large, load Master to the Data Model (Power
  Pivot) and build the PivotTables off the model rather than a worksheet
  Table.

- Separation depends on the export: if it carries neither a Type column
  nor recognizable engine Plugin IDs, fix the ACAS report template — do
  not guess.

- Protect the Raw Data sheet and lock tblNotes structure so manual
  evidence is not corrupted; the merge keeps notes and findings linked.

- POA&M discipline: any finding past its mandate needs a Plan of Action
  & Milestones with compensating controls and a signed AO
  risk-acceptance memo recorded in the AO Memo field.

- Keep the Closed/Historical query and its output — retiring a finding
  from the working view is not the same as deleting evidence; CCRI / RMF
  auditors want the history.
