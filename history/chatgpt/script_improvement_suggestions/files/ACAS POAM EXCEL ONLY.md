## **Step-by-Step Production Setup Guide (No-Admin/No-Scripting)**

### **Pre-Requisite Action: Neutralize the Firewall Error Natively**

Before writing or running any query code, you must configure Excel to
handle local configuration tables without triggering cross-zone security
errors.

1.  Open a blank workbook or your active template workbook.

2.  On the top ribbon, click the **Data** tab.

3.  Click **Get Data** (left side) \$\rightarrow\$ **Query Options**.

4.  In the left panel of the Options window, scroll down to the
    > **Global** section and click **Privacy**.

5.  In the right panel, change the setting to **"Always ignore Privacy
    > Level settings"**.

6.  In the left panel, look under the **Current Workbook** section and
    > click **Privacy**.

7.  Change this setting to **"Ignore the Privacy Levels and potentially
    > improve performance"**.

8.  Click **OK**.

### **Step 1: Establish the Physical Directory & Configuration Table**

1.  Open your local file explorer and navigate to your secondary storage
    > partition or local user profile.

2.  Create a brand new directory named exactly: C:\ACAS\Run01

3.  Place your raw ACAS/Nessus vulnerability and compliance .csv scan
    > files into this folder. Ensure no other file formats reside here.

4.  Open **ACAS_POAM_Standalone_PowerQuery_Template_v14.xlsx**.

5.  Navigate to the sheet containing your setup configuration table
    > (this table must be formatted as an official Excel Table named
    > exactly tblConfiguration).

6.  Update the row where the Setting column equals ScanFolder to make
    > its Value cell read exactly: C:\ACAS\Run01

### **Step 2: Ingest and Deploy the Upgraded Power Query M Code**

This sequence completely overwrites the basic, failing queries with
advanced, production-grade logic that builds out the complete 22-column
operational data set.

1.  On the Excel ribbon, go to **Data** \$\rightarrow\$ click **Queries
    > & Connections**. A pane will open on the right.

2.  Click **Get Data** \$\rightarrow\$ **From Other Sources**
    > \$\rightarrow\$ **Blank Query**.

3.  The Power Query Editor window will launch. On the top ribbon, click
    > **Advanced Editor**.

4.  Erase any text inside the editor window completely and paste the
    > following master setup query:

Code snippet

let

// Fetch folder path directly from configuration table safely

ConfigTable =
Excel.CurrentWorkbook(){\[Name="tblConfiguration"\]}\[Content\],

FolderRow = Table.SelectRows(ConfigTable, each \[Setting\] =
"ScanFolder"),

ScanFolderPath = FolderRow{0}\[Value\],

// Ingest folder contents natively with blank extension coverage

Source = Folder.Files(ScanFolderPath),

FilterCSVs = Table.SelectRows(Source, each Text.Lower(\[Extension\]) =
".csv" or \[Extension\] = ""),

AddCSVContent = Table.AddColumn(FilterCSVs, "CsvData", each
Csv.Document(\[Content\],\[Delimiter=",", Encoding=65001,
QuoteStyle=QuoteStyle.Csv\])),

PromoteCSVHeaders = Table.AddColumn(AddCSVContent, "ExpandedData", each
Table.PromoteHeaders(\[CsvData\], \[PromoteAllScalars=true\])),

CombineAllScans = Table.Combine(PromoteCSVHeaders\[ExpandedData\]),

// Normalize data streams and separate vulnerabilities from compliance
benchmarks

NormalizeStreams = Table.AddColumn(CombineAllScans, "SourceType", each

let

CrossRef = Text.Upper(Text.From(Record.FieldOrDefault(\_, "Cross
References", ""))),

RowType = Text.Lower(Text.From(Record.FieldOrDefault(\_, "Type", ""))),

CveID = Text.Upper(Text.From(Record.FieldOrDefault(\_, "CVE", "")))

in

if Text.Contains(CrossRef, "CAT \#") or Text.Contains(CrossRef,
"STIG-ID") or RowType = "compliance" then "Compliance"

else if Text.Contains(CveID, "CVE-") or RowType = "active" or RowType =
"passive" then "Vulnerability"

else "Needs Review", type text)

in

NormalizeStreams

5.    
    > Click **Done**. On the right-hand properties panel, rename this
    > query exactly to: qry_MasterIngest

6.  In the top-left corner of the ribbon, click the drop-down arrow
    > under **Close & Load** \$\rightarrow\$ select **Close & Load
    > To...**

7.  In the configuration popup, select **Only Create Connection**. **Do
    > not** check "Add this data to the Data Model". Click **OK**.

#### **Generate the Operational Vulnerability POA&M Pipeline**

1.  Go to **Data** \$\rightarrow\$ **Get Data** \$\rightarrow\$ **From
    > Other Sources** \$\rightarrow\$ **Blank Query**. Click **Advanced
    > Editor**.

2.  Erase the text and paste the following operational production code:

Code snippet

let

// Source data from the master normalized ingest engine

SourceData = qry_MasterIngest,

FilterVulns = Table.SelectRows(SourceData, each \[SourceType\] =
"Vulnerability"),

// Build deterministic structural tracking key

AddFindingKey = Table.AddColumn(FilterVulns, "FindingKey", each "VUL\|"
& Text.From(Record.FieldOrDefault(\_, "Plugin", "")) & "\|" &
Text.From(Record.FieldOrDefault(\_, "CVE", "")), type text),

// Aggregate distinct multi-host vulnerability records into operational
lines

GroupFindings = Table.Group(AddFindingKey, {"FindingKey"}, {

{"Plugin ID", each List.First(List.RemoveNulls(Table.Column(\_,
"Plugin"))), type text},

{"Synopsis", each List.First(List.RemoveNulls(Table.Column(\_,
"Synopsis"))), type text},

{"Plugin Output", each List.First(List.RemoveNulls(Table.Column(\_,
"Plugin Output"))), type text},

{"Severity", each List.First(List.RemoveNulls(Table.Column(\_,
"Severity"))), type text},

{"RemediationSteps", each List.First(List.RemoveNulls(Table.Column(\_,
"Solution"))), type text},

{"Distinct Host Count", each List.Count(List.Distinct(Table.Column(\_,
"Host"))), Int64.Type},

{"Hosts", each
Text.Combine(List.Distinct(List.Transform(Table.Column(\_, "Host"),
Text.From)), ", "), type text},

{"Earliest FirstObserved", each List.Min(Table.Column(\_, "First
Observed")), type text}

}),

// Generate sequential unique tracking IDs for the operational worksheet

AddIndex = Table.AddIndexColumn(GroupFindings, "Index", 1, 1,
Int64.Type),

GeneratePOAMID = Table.AddColumn(AddIndex, "POAM ID", each "VUL-" &
Text.PadStart(Text.From(\[Index\]), 5, "0"), type text),

// Create static placeholders ensuring perfect alignment with the
22-column schema

AddCCI = Table.AddColumn(GeneratePOAMID, "CCI", each "N/A - VULN", type
text),

AddCAT = Table.AddColumn(AddCCI, "CAT", each if \[Severity\] =
"Critical" or \[Severity\] = "High" then "CAT I" else if \[Severity\] =
"Medium" then "CAT II" else "CAT III", type text),

// Safe link initialization for manual entries that will be preserved by
formulas later

AddAssignedTo = Table.AddColumn(AddCAT, "AssignedTo", each "", type
text),

AddStatus = Table.AddColumn(AddAssignedTo, "Status", each "Open", type
text),

AddMilestones = Table.AddColumn(AddStatus, "Milestones and Updates",
each "", type text),

AddNewMilestone = Table.AddColumn(AddMilestones, "New Milestone/Update",
each "", type text),

AddTargetCompletion = Table.AddColumn(AddNewMilestone,
"TargetCompletion", each "", type text),

AddLastModified = Table.AddColumn(AddTargetCompletion, "LastModified",
each "", type text),

AddDueDate = Table.AddColumn(AddLastModified, "DueDate", each "", type
text),

AddSLAStatus = Table.AddColumn(AddDueDate, "SLAStatus", each "", type
text),

AddActualCompletionDate = Table.AddColumn(AddSLAStatus,
"ActualCompletionDate", each "", type text),

AddAdminComments = Table.AddColumn(AddActualCompletionDate, "Admin
Comments/Evidence", each "", type text),

AddNewAdminComment = Table.AddColumn(AddAdminComments, "New Admin
Comment/Evidence", each "", type text),

// Enforce explicit structural layout matching the target production
template exactly

FinalSchemaOrder = Table.SelectColumns(AddNewAdminComment, {

"POAM ID", "Plugin ID", "CCI", "Synopsis", "Plugin Output", "Severity",
"CAT", "RemediationSteps",

"AssignedTo", "Status", "Milestones and Updates", "New
Milestone/Update", "Hosts", "Distinct Host Count",

"TargetCompletion", "LastModified", "DueDate", "SLAStatus",
"ActualCompletionDate",

"Admin Comments/Evidence", "New Admin Comment/Evidence", "FindingKey"

})

in

FinalSchemaOrder

3.    
    > Click **Done**. Rename this query exactly to:
    > qry_VulnerabilityPOAM

4.  Click **Close & Load To...** \$\rightarrow\$ select **Only Create
    > Connection**. Click **OK**.

#### **Generate the Operational Compliance POA&M Pipeline**

1.  Go to **Data** \$\rightarrow\$ **Get Data** \$\rightarrow\$ **From
    > Other Sources** \$\rightarrow\$ **Blank Query**. Click **Advanced
    > Editor**.

2.  Erase the text and paste the following compliance parsing code:

Code snippet

let

// Source data from master normalized ingest engine

SourceData = qry_MasterIngest,

FilterCompliance = Table.SelectRows(SourceData, each \[SourceType\] =
"Compliance"),

// Parse strict STIG Category levels using descending validation
matching (III -\> II -\> I)

ExtractTrueCAT = Table.AddColumn(FilterCompliance, "TrueSTIGSeverity",
each

let

CrossRefText = Text.Upper(Text.From(Record.FieldOrDefault(\_, "Cross
References", "")))

in

if Text.Contains(CrossRefText, "CAT \#III") or
Text.Contains(CrossRefText, "CAT\|III") or Text.Contains(CrossRefText,
"CAT III") then "CAT III"

else if Text.Contains(CrossRefText, "CAT \#II") or
Text.Contains(CrossRefText, "CAT\|II") or Text.Contains(CrossRefText,
"CAT II") then "CAT II"

else if Text.Contains(CrossRefText, "CAT \#I") or
Text.Contains(CrossRefText, "CAT\|I") or Text.Contains(CrossRefText,
"CAT I") then "CAT I"

else "CAT II", type text), // Default to CAT II if field structure is
ambiguous

// Build deterministic structural tracking key for compliance items

AddFindingKey = Table.AddColumn(ExtractTrueCAT, "FindingKey", each
"COMP\|" & Text.From(Record.FieldOrDefault(\_, "Plugin", "")) & "\|" &
Text.From(Record.FieldOrDefault(\_, "STIG ID", "")), type text),

// Aggregate distinct multi-host compliance failures into operational
lines

GroupFindings = Table.Group(AddFindingKey, {"FindingKey"}, {

{"Plugin ID", each List.First(List.RemoveNulls(Table.Column(\_,
"Plugin"))), type text},

{"Synopsis", each List.First(List.RemoveNulls(Table.Column(\_, "Plugin
Name"))), type text},

{"Plugin Output", each List.First(List.RemoveNulls(Table.Column(\_,
"Plugin Output"))), type text},

{"Severity", each List.First(List.RemoveNulls(Table.Column(\_,
"Severity"))), type text},

{"RemediationSteps", each List.First(List.RemoveNulls(Table.Column(\_,
"Solution"))), type text},

{"CAT",\_ = List.First(Table.Column(\_, "TrueSTIGSeverity")), type
text},

{"CCI", each List.First(List.RemoveNulls(Table.Column(\_, "CCI"))), type
text},

{"Distinct Host Count", each List.Count(List.Distinct(Table.Column(\_,
"Host"))), Int64.Type},

{"Hosts", each
Text.Combine(List.Distinct(List.Transform(Table.Column(\_, "Host"),
Text.From)), ", "), type text},

{"Earliest FirstObserved", each List.Min(Table.Column(\_, "First
Observed")), type text}

}),

// Generate sequential unique tracking IDs for the compliance worksheet

AddIndex = Table.AddIndexColumn(GroupFindings, "Index", 1, 1,
Int64.Type),

GeneratePOAMID = Table.AddColumn(AddIndex, "POAM ID", each "CMP-" &
Text.PadStart(Text.From(\[Index\]), 5, "0"), type text),

// Create static placeholders matching the exact structural layout

AddAssignedTo = Table.AddColumn(GeneratePOAMID, "AssignedTo", each "",
type text),

AddStatus = Table.AddColumn(AddAssignedTo, "Status", each "Open", type
text),

AddMilestones = Table.AddColumn(AddStatus, "Milestones and Updates",
each "", type text),

AddNewMilestone = Table.AddColumn(AddMilestones, "New Milestone/Update",
each "", type text),

AddTargetCompletion = Table.AddColumn(AddNewMilestone,
"TargetCompletion", each "", type text),

AddLastModified = Table.AddColumn(AddTargetCompletion, "LastModified",
each "", type text),

AddDueDate = Table.AddColumn(AddLastModified, "DueDate", each "", type
text),

AddSLAStatus = Table.AddColumn(AddDueDate, "SLAStatus", each "", type
text),

AddActualCompletionDate = Table.AddColumn(AddSLAStatus,
"ActualCompletionDate", each "", type text),

AddAdminComments = Table.AddColumn(AddActualCompletionDate, "Admin
Comments/Evidence", each "", type text),

AddNewAdminComment = Table.AddColumn(AddAdminComments, "New Admin
Comment/Evidence", each "", type text),

// Enforce explicit structural layout matching the target production
template exactly

FinalSchemaOrder = Table.SelectColumns(AddNewAdminComment, {

"POAM ID", "Plugin ID", "CCI", "Synopsis", "Plugin Output", "Severity",
"CAT", "RemediationSteps",

"AssignedTo", "Status", "Milestones and Updates", "New
Milestone/Update", "Hosts", "Distinct Host Count",

"TargetCompletion", "LastModified", "DueDate", "SLAStatus",
"ActualCompletionDate",

"Admin Comments/Evidence", "New Admin Comment/Evidence", "FindingKey"

})

in

FinalSchemaOrder

3.    
    > Click **Done**. Rename this query exactly to: qry_CompliancePOAM

4.  Click **Close & Load To...** \$\rightarrow\$ select **Only Create
    > Connection**. Click **OK**.

### **Step 3: Critical Mapping Strategy to Existing Worksheets**

To map query outputs into existing workbook tables without altering the
underlying data model structure, you must follow this precise
mouse-click routing sequence. This prevents Excel from creating unwanted
duplicate sheets or throwing an unhandled Possible Data Loss error.

1.  Navigate to the pre-existing **Vul POAM** worksheet tab built inside
    > **ACAS_POAM_Standalone_PowerQuery_Template_v14.xlsx**.

2.  Select cell **A3** (or the exact top-left header cell where the
    > structural tracker data grid must start).

3.  Look at the right-side **Queries & Connections** pane. Locate
    > qry_VulnerabilityPOAM.

4.  Right-click qry_VulnerabilityPOAM \$\rightarrow\$ click **Load
    > To...**

5.  In the option popup window, choose **Table**.

6.  Under *"Where do you want to put the data?"*, select **Existing
    > worksheet**.

7.  Ensure the absolute coordinates point directly to your selected
    > sheet and cell (e.g., ='Vul POAM'!\$A\$3).

8.  **CRITICAL ARCHITECTURAL GUARDRAIL:** Clear or uncheck the box
    > labeled **"Add this data to the Data Model"**. This completely
    > avoids the memory bloat and worksheet corruption bugs encountered
    > during yesterday's staging tests.

9.  Click **OK**. The table will load instantly, placing the 22 columns
    > across the sheet.

10. Move to the **Compliance POAM** worksheet tab, click cell **A3**,
    > right-click qry_CompliancePOAM in the connections pane, and repeat
    > steps 5 through 9 exactly.

### **Step 4: Deploying Production-Grade Excel Table Formulas**

Power Query outputs a flat, uncalculated text stream. To turn these
blocks into dynamic compliance trackers, you must write native Excel
Table formulas directly into the empty columns.

Because the data is loaded as an official Excel Table, typing a formula
into the first data cell (Row 4) will automatically scale down the
entire column.

Move your cursor to the **Vul POAM** sheet, click cell **Q4** (DueDate),
and type the following formula to build automated SLA timeline
structures:

#### **Formula for Column Q (DueDate)**

Excel

=IF(\[@\[Severity\]\]="Critical", A4+21, IF(\[@\[Severity\]\]="High",
A4+21, IF(\[@\[Severity\]\]="Medium", A4+45, A4+180)))

*(Note: Replace A4 with a dynamic reference to the true underlying
earliest discovery date column or host telemetry field as deployed from
the raw asset matrix).*

#### **Formula for Column R (SLAStatus)**

Move your cursor to cell **R4** (SLAStatus) and type the following
structural logic formula:

Excel

=IF(\[@\[Status\]\]="Closed - Mitigated", "Closed",
IF(\[@\[Status\]\]="Risk Accepted", "Risk Accepted",
IF(\[@\[DueDate\]\]="", "", IF(TODAY()\>\[@\[DueDate\]\], "OVERDUE", "On
Track"))))

### **Step 5: Setting Up the Persistent Analyst Annotation Loop**

To prevent analyst entries (such as ownership assignments, milestone
updates, and mitigation history) from being wiped out or scrambled when
a new scan file imports, you must establish an independent **Manual
Annotation Layer**.

1.  Navigate to a fresh worksheet tab and name it **Analyst Notes**.

2.  Create an official Excel Table by typing the following headers into
    > row 1:  
    > FindingKey \| AssignedTo \| Operational Status \| Historical
    > Milestones \| Admin Notes

3.  Highlight the headers and empty row 2, press **Ctrl + T**, check the
    > box for *"My table has headers"*, and click **OK**.

4.  Click on the newly created table, go to the top ribbon tab **Table
    > Design**, and change the Table Name on the far left to exactly:
    > tblNotes

5.  Return to your **Vul POAM** worksheet. Click on cell **I4**
    > (AssignedTo) and drop in a native lookup equation to pull manual
    > comments safely into the display grid:

=IFERROR(VLOOKUP(\[@\[FindingKey\]\], tblNotes, 2, FALSE), "")

6. Click on cell \*\*J4\*\* (\`Status\`) and insert the following
lookup validation rule:

\`\`\`excel

=IFERROR(VLOOKUP(\[@\[FindingKey\]\], tblNotes, 3, FALSE), "Open")

7.    
    > Click on cell **K4** (Milestones and Updates) and implement the
    > following live historical tracking loop:

8.  Excel

=IFERROR(VLOOKUP(\[@\[FindingKey\]\], tblNotes, 4, FALSE), "")

9.  

8. Click on cell \*\*T4\*\* (\`Admin Comments/Evidence\`) and deploy
the data connector:

\`\`\`excel

=IFERROR(VLOOKUP(\[@\[FindingKey\]\], tblNotes, 5, FALSE), "")

> **Analyst Workflow Rule:** Operational risk managers and cyber
> analysts will never type manual updates directly into the **Vul POAM**
> or **Compliance POAM** tabs, as those sheets represent automated view
> lenses. Instead, analysts copy the FindingKey of interest, paste it
> into **tblNotes**, and update parameters there. On the next data
> refresh cycle, those annotations will automatically follow the
> vulnerability across the workbook.

## **Solution Advancement: M365 Integration & Power Automate Pipeline**

To scale this zero-scripting architecture into a multi-user automated
baseline, teams can integrate Microsoft 365 Cloud workflows. This
eliminates manual file handling without requiring administrative tools
or code execution engines.

 \[ Tenable / ACAS Server \]

│

▼ Scheduled Automated SFTP Export

\[ SharePoint Document Library \] ◄─── \[ Power Automate Cloud Flow \]

│ │

│ Native M-Query Link │ Automated Email Alert

▼ ▼

\[ Master Excel POA&M Tool \] \[ Cybersecurity Team Info \]

### **1. Centralized Cloud Drop Zones**

Instead of pointing your Power Query engine at a fragile local path like
C:\ACAS\Run01, establish a secure corporate SharePoint Document Library
named ACAS-Scan-Drop.

Inside Excel, update your tblConfiguration path parameter to point
directly to the corporate SharePoint cloud URL. Power Query will query
the cloud directory natively using standard HTTPS authorization headers,
completely bypassing local workstation drive dependency.

### **2. Automated Event Triggers via Power Automate Cloud**

You can build a low-code automation sequence using native enterprise
M365 entitlements:

- **Trigger:** Set a Power Automate flow to trigger **"When a file is
  > created (properties only)"**, targeting the ACAS-Scan-Drop
  > SharePoint library.

- **Action Engine:** Add a step to execute **"Send an email (V2)"** via
  > Outlook to the cybersecurity engineering team. The system will
  > automatically inject details like file name, size, and timestamp,
  > alerting analysts that a new data payload is staged and ready for
  > evaluation.

- **Executive Reporting Sync:** Create a secondary time-based
  > **"Recurrence"** flow configured to run every Friday morning. It can
  > automatically pull the master metrics dashboard sheet from the
  > workbook, convert it into a native PDF, and email it directly to
  > senior leadership for continuous monitoring reviews.

## **Caveats, Guardrails, and Recovery Runbook**

- **The Domain Macro Restriction Policy:** This entire framework
  > intentionally uses zero macros (.xlsm components) to ensure
  > compatibility with strict security domains that block VBA execution.
  > Do not attempt to embed macro logic to automate sheet switching;
  > rely strictly on native Power Query engine triggers and standard
  > cross-sheet formulas.

- **Data Model Isolation Warning:** If an analyst accidentally checks
  > the box to add data streams to the Data Model during maintenance,
  > immediately close the file without saving. If saved, immediately
  > execute the manual recovery runbook detailed below to prevent
  > workbook corruption.

### **Emergency Runbook: Rebuilding Stripped XML & Corrupted Cell Formatting**

If Excel crashes or strips out conditional formatting rules due to
structural corruption or software updates, execute these steps manually
to restore visual tracking engines:

1.  Navigate to the **Vul POAM** tab. Highlight the entire tracking
    > column **R** (SLAStatus).

2.  On the top ribbon home menu, click **Conditional Formatting**
    > \$\rightarrow\$ **New Rule**.

3.  Select **"Format only cells that contain"**.

4.  In the rule editor drop-down boxes, change the selection criteria
    > parameters to read:  
    > Cell Value \$\rightarrow\$ equal to \$\rightarrow\$ type exactly:
    > ="OVERDUE"

5.  Click the **Format** button \$\rightarrow\$ navigate to the **Fill**
    > tab \$\rightarrow\$ select a dark crimson red background palette.
    > Go to the **Font** tab \$\rightarrow\$ select white text. Click
    > **OK**.

6.  Click **New Rule** again on column **R**. Set parameters to:  
    > Cell Value \$\rightarrow\$ equal to \$\rightarrow\$ type exactly:
    > ="On Track"

7.  Click **Format** \$\rightarrow\$ Fill tab \$\rightarrow\$ select a
    > soft muted green background option. Click **OK**.

8.  To recover from a broken file connector error, open the right-side
    > query manager pane, right-click qry_MasterIngest, select
    > **Advanced Editor**, verify line 3 points cleanly to your active
    > configuration parameter, and click **Refresh All**. All underlying
    > operational dependencies will re-align automatically.
