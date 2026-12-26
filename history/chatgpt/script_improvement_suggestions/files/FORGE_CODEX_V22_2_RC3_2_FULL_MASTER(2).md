**FORGE CODEX V22.2 RC3.2  
**Full Operational Remediation Governance Engine  
**Monday Full-Solution Test Master and Implementation Codex  
**Local Excel + Power Query + Macro-Assisted Workflow + Macro-Only
Alternative + Future AI Assist

| **Field**             | **Value**                                                                                                                                                                                                                       |
|-----------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Document ID           | FORGE-CODEX-V22.2-RC3.2-FULL-MASTER                                                                                                                                                                                             |
| Purpose               | Self-contained implementation master for Monday testing. Restores step-by-step procedures, inline M query and VBA code, color matrix, local operating models, implementation pathways, future roadmap, and AI assist component. |
| Production constraint | No Python assumption. PowerShell is no-admin enablement only. Excel Desktop and Power Query are the baseline; macros require .xlsm when used.                                                                                   |
| Packaging rule        | All core M query and macro code must appear inline under the relevant procedure and also in the all-in-one code TXT. Individual files may exist as convenience only.                                                            |
| Generated             | 2026-06-13                                                                                                                                                                                                                      |

# 1. Executive Decision Record

| **Decision Area**          | **RC3.2 Decision**                                                                                                                                    |
|----------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------|
| Implementation pathways    | Four pathways: Local Excel Desktop, M365 Power Automate, M365 Power App GUI, and AWS-Centric. Local Excel contains operating models A, B1, B2, and C. |
| PowerShell                 | Enablement layer only. It can prepare folders, create manifests, archive outputs, and support refresh operations without admin rights.                |
| Python                     | Optional enablement only where installed/approved. Not assumed for production.                                                                        |
| Color palette matrix       | Permanent CODEX standard. It remains moving forward.                                                                                                  |
| Manual State               | Default table in Lite and full FORGE. Optional by logic; if missing, outputs still load with default operational values.                              |
| Lite History               | Default scaffold. Persistent append behavior requires macro-assisted mode or archive strategy.                                                        |
| Compliance Baseline        | Current-run Compliance Baseline is available in Lite. Full repository across runs remains future/full FORGE.                                          |
| Application POAM           | Streamlined operational POAM. Expanded scanner-specific fields remain in Source Pivot. Supports flexible CSV/XLSX/XLSM application scan ingestion.    |
| PPSM                       | Current PPSM Pivot is available from port/service discovery CSV/XLSX/XLSM. Authorization comparison remains future until a baseline exists.           |
| eMASS                      | eMASS Export Preview is macro-assisted and on-demand. Site-specific template binding is future until exact official headers are provided.             |
| Future remediation watcher | Future component. Daily/check-on-open and offline feed import will populate remediation when released and flag the remediation cell.                  |
| AI Assist                  | Future cross-cutting advisory layer for mapping, summarization, remediation intelligence, validation, dashboard explanation, and eMASS drafting.      |

# 2. Implementation Pathways vs Operating Models

<table>
<colgroup>
<col style="width: 1%" />
<col style="width: 98%" />
</colgroup>
<thead>
<tr class="header">
<th></th>
<th><strong>Architecture correction<br />
</strong>The former “Python plus PowerShell Hybrid” and “Excel Power
Query Only” entries are no longer separate implementation pathways. They
are operating/enablement models inside the Local Excel Desktop pathway.
All pathways must interoperate and land on the same canonical FORGE
outputs.</th>
</tr>
</thead>
<tbody>
</tbody>
</table>

## 2.1 FORGE implementation pathways

| **Pathway** | **Name**                    | **Role**                                                                                                                              | **Interop target**                                                                   |
|-------------|-----------------------------|---------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------|
| 1           | Local Excel Desktop Pathway | Primary no-admin local workbook pathway. Supports Power Query-only, macro-assisted, macro-led, and macro-only local operating models. | Same canonical FORGE tables and POAM outputs.                                        |
| 2           | M365 Power Automate Pathway | Workflow automation, approval routing, scheduled actions, notifications, file movement, SharePoint/OneDrive integration.              | Consumes/publishes the same FORGE export tables and manual-state/history structures. |
| 3           | M365 Power App GUI Pathway  | GUI/front-end for POAM actions, evidence intake, status updates, dashboards, and review queues.                                       | Writes back to Manual State/Risk/eMASS-ready structures using canonical keys.        |
| 4           | AWS-Centric Pathway         | Cloud-native ingestion/storage/automation for AWS Inspector, S3, Lambda/EventBridge, Athena/QuickSight-style analytics.               | Maps cloud/app data to Source Pivot and Application POAM schema.                     |

## 2.2 Local Excel Desktop operating models

| **Model** | **Name**                              | **Primary engine**          | **Artifact** | **Use case**                                                                                               | **Expected result**                                                                                                  |
|-----------|---------------------------------------|-----------------------------|--------------|------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------|
| A         | Power Query Only                      | Power Query                 | .xlsx        | Baseline no-admin/no-macro/no-Python model.                                                                | Raw Source, Source Pivot, POAMs, current-run baseline/pivots. Manual edits are limited unless maintained externally. |
| B1        | Power Query Primary with Macro Assist | Power Query + VBA           | .xlsm        | PQ transforms; macros apply visuals, buttons, manual state, history append, eMASS preview, and dashboards. | Same outputs as A plus state preservation, workflow, and dashboards.                                                 |
| B2        | Macro-Led Workflow with PQ Staging    | VBA orchestrates; PQ stages | .xlsm        | Macro button captures state, refreshes PQ, reapplies state, routes, exports, and updates dashboards.       | Same outputs as B1 but operated through macro control buttons.                                                       |
| C         | Macro-Only Alternative                | VBA                         | .xlsm        | Use if PQ is blocked/unreliable but macros are approved.                                                   | Same outputs, but VBA must perform ingestion, mapping, POAM writing, state, and dashboards.                          |

## 

<table>
<colgroup>
<col style="width: 2%" />
<col style="width: 97%" />
</colgroup>
<thead>
<tr class="header">
<th></th>
<th><strong>Interoperability rule<br />
</strong>A, B1, B2, C, M365, and AWS pathways must produce or consume
the same canonical tables: Raw Source, Source Pivot, Vulnerability POAM,
Compliance POAM, Application POAM, Compliance Baseline, PPSM Pivot,
Manual State, Lite History, eMASS Export Preview, and dashboard source
tables.</th>
</tr>
</thead>
<tbody>
</tbody>
</table>

# 3. Component Inventory: Available, Partial, Future

| **Component**              | **Current RC3.2 status**           | **Test action for Monday**                                                                                       |
|----------------------------|------------------------------------|------------------------------------------------------------------------------------------------------------------|
| Raw Source                 | Available                          | Test CSV, XLSX, and XLSM ingestion. Confirm FORGE workbooks/temp files excluded.                                 |
| Source Pivot               | Available                          | Confirm all scanner-specific richness appears here, not bloated into POAMs. Test view buttons in macro mode.     |
| Vulnerability POAM         | Available                          | Confirm streamlined operational fields, color/dropdowns, manual-state join, and evidence-variant grouping.       |
| Compliance POAM            | Available / needs visual hardening | Confirm Severity Result cells are colored and centered even when no severity dropdown is used.                   |
| Application POAM           | Available / expanding              | Test app scan XLSX/XLSM, AWS Inspector-like exports, ACAS web application scans, and unknown scanner quarantine. |
| Compliance Baseline        | Available current-run              | Test as optional/on-demand; no full historical repository expectation yet.                                       |
| PPSM Pivot                 | Available discovery pivot          | Test port scan files if available. If no port scan, it should return empty quickly.                              |
| Manual State               | Available / hardening              | Confirm Status and analyst fields persist after refresh in macro-assisted mode.                                  |
| Lite History               | Partial / macro-assisted           | Confirm setup guidance exists. Persistent append requires macro-assisted mode or archive strategy.               |
| eMASS Export Preview       | Available macro-assisted           | Build preview on demand only. It must not block core workbook save/refresh.                                      |
| Executive Dashboard        | Partial/full future                | Test dashboard data source structure and macro refresh. Full trend dashboard is full FORGE.                      |
| Risk Registry              | Future scaffold                    | Accepted Risk/Technical Dependency routing should be documented; full registry integration future.               |
| Future Remediation Watcher | Future                             | Document daily/check-on-open and offline feed import behavior. Not active unless implemented.                    |
| FORGE AI Assist            | Future                             | Document as cross-cutting advisory layer for mapping, remediation, eMASS narratives, dashboards, and validation. |

# 4. Permanent Visual Standards and Color Palette Matrix Visual Standards and Dropdown Matrix

| **Group**     | **Value**                | **Fill**   | **Font**   |
|---------------|--------------------------|------------|------------|
| Severity      | **Critical**             | **800000** | **FFFFFF** |
| Severity      | **High**                 | **FF0000** | **FFFFFF** |
| Severity      | **Medium**               | **FFC000** | **FFFFFF** |
| Severity      | **Low**                  | **00B050** | **FFFFFF** |
| Severity      | **Info**                 | **808080** | **FFFFFF** |
| CAT           | **CAT I**                | **FF0000** | **FFFFFF** |
| CAT           | **CAT II**               | **FFC000** | **FFFFFF** |
| CAT           | **CAT III**              | **00B050** | **FFFFFF** |
| CAT           | **Unknown**              | **808080** | **FFFFFF** |
| SLA Status    | **OVERDUE**              | **FF0000** | **FFFFFF** |
| SLA Status    | **Due Soon**             | **800000** | **FFFFFF** |
| SLA Status    | **Near Due**             | **FFC000** | **FFFFFF** |
| SLA Status    | **On Track**             | **00B050** | **FFFFFF** |
| SLA Status    | **No Due Date**          | **808080** | **FFFFFF** |
| Status        | **NEW-Open**             | **FF0000** | **FFFF00** |
| Status        | **Open**                 | **FF0000** | **FFFFFF** |
| Status        | **In Progress**          | **5B9BD5** | **FFFFFF** |
| Status        | **Pending Validation**   | **FFC000** | **FFFFFF** |
| Status        | **Reopened**             | **C00000** | **FFFFFF** |
| Status        | **Needs Review**         | **ED7D31** | **FFFFFF** |
| Status        | **Closed**               | **808080** | **FFFFFF** |
| Justification | **Accepted Risk**        | **7030A0** | **FFFFFF** |
| Justification | **False Positive**       | **A64D79** | **FFFFFF** |
| Justification | **Not Applicable**       | **BFBFBF** | **FFFFFF** |
| Justification | **Remediated**           | **808080** | **FFFFFF** |
| Justification | **Superseded**           | **808080** | **FFFFFF** |
| Justification | **Technical Dependency** | **FFC000** | **FFFFFF** |

## 4.1 Dropdown values

| **Column**    | **Values**                                                                                         | **Applies to**                                                                                              |
|---------------|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------|
| Status        | NEW-Open, Open, In Progress, Pending Validation, Reopened, Needs Review, Closed                    | Vulnerability POAM, Compliance POAM, Application POAM, Manual State, Source Pivot where visible.            |
| Justification | Blank, Remediated, Accepted Risk, False Positive, Not Applicable, Superseded, Technical Dependency | Compliance POAM, Application POAM, Compliance Baseline, Manual State, Risk/Decision tabs.                   |
| Severity      | Critical, High, Medium, Low, Info                                                                  | Vulnerability, Application, correction fields, Source Pivot. Compliance Severity (Result) colors by prefix. |
| CAT           | CAT I, CAT II, CAT III, Unknown                                                                    | Compliance POAM, Compliance Baseline, Source Pivot.                                                         |
| SLA Status    | OVERDUE, Due Soon, Near Due, On Track, No Due Date                                                 | System/generated but controlled values for validation/formatting.                                           |

# 4.2 Row and Cell Indicator Flags 

| **Field** | **Value**                          | **Fill** | **Font** | **Bold** | **Notes**                                       |
|-----------|------------------------------------|----------|----------|----------|-------------------------------------------------|
| Flag      | ⚠ Reachability or credential issue | ED7D31   | FFFFFF   | Yes      | Visible icon/row marker, helper columns hidden. |
| Flag      | ! New remediation available        | FFC000   | FFFFFF   | Yes      | Exclamation marker on Remediation Steps cell.   |

# 5. Monday Full-Solution Test Plan

| **Test Area**               | **Procedure**                                                                                 | **Expected result**                                                                                                         |
|-----------------------------|-----------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------|
| Baseline ACAS vulnerability | Place standard ACAS vulnerability CSV/XLSX/XLSM in ScanFolder. Refresh core queries.          | Raw Source and Source Pivot classify as ACAS Vulnerability; Vulnerability POAM populates.                                   |
| Baseline ACAS compliance    | Place standard compliance export. Refresh core queries.                                       | Compliance POAM populates failed/manual findings; Compliance Baseline captures current-run evidence.                        |
| Application scans           | Place AWS Inspector-like, app scanner, or ACAS web app XLSX/XLSM/CSV. Refresh.                | Source Pivot retains scanner-specific fields; Application POAM uses streamlined fields. Unknown schemas show Needs Mapping. |
| PPSM / port scan            | Place port scan/service discovery export if available. Refresh PPSM only or optional queries. | PPSM Pivot populates or returns typed empty quickly when no port scan exists. No POAM pollution.                            |
| Manual State                | Change Status/Assigned/Target/Milestones in POAM, run macro-assisted refresh.                 | Values are captured into Manual State and reapplied after refresh.                                                          |
| Lite History                | Run macro-assisted append after refresh.                                                      | Snapshot rows append with Run ID/date if Lite History table exists.                                                         |
| eMASS Preview               | Click Build eMASS Preview after POAMs load.                                                   | Preview tab maps rows; copy range is available; eMASS module remains inconsequential until clicked.                         |
| Dashboard macros            | Run dashboard update after refresh.                                                           | KPI stamps refresh; slicers/buttons update views; macro does not alter finding logic.                                       |
| Visual macros               | Run visual macro.                                                                             | Headers centered, dropdown cells centered, colors align to matrix, no green default table style.                            |

# 6. Implementation Procedures with Inline Code

<table>
<colgroup>
<col style="width: 1%" />
<col style="width: 98%" />
</colgroup>
<thead>
<tr class="header">
<th></th>
<th><strong>Code placement rule<br />
</strong>Each procedure below includes the relevant M query or VBA macro
code inline. The same code is also included in the standalone all-in-one
TXT for easier copy/paste.</th>
</tr>
</thead>
<tbody>
</tbody>
</table>

## 6.1 Procedure: Prepare ScanFolder and wide ingestion

- Create or confirm ScanFolder, normally C:\ACAS\Run01.

- Place supported input files: .csv, .xlsx, .xlsm. Do not place FORGE
  output workbooks in the scan folder.

- Create Power Query named qry_RawSource_WideIngest.

- Load Raw Source to the Raw Source worksheet at A1. Output tabs should
  be blank before Load To A1.

- Confirm SourceFile, SourceExtension, SourceSheet, and SourceTable are
  present for Excel inputs.

**Inline code: POWER QUERY: qry_RawSource_WideIngest**

> let  
> // FORGE CODEX RC3.1 - qry_RawSource_WideIngest  
> // Accepts CSV, XLSX, and XLSM files from ScanFolder. Does not execute
> macros in source XLSM files.  
> ScanFolder = "C:\ACAS\Run01",  
> SourceFiles = try Folder.Files(ScanFolder) otherwise \#table(type
> table \[Content=binary, Name=text,  
> Extension=text, Folder Path=text, Date modified=any\], {}),  
> KeepFiles = Table.SelectRows(SourceFiles, each  
> let n = Text.Lower(\[Name\]), e = Text.Lower(\[Extension\]) in  
> List.Contains({".csv", ".xlsx", ".xlsm"}, e)  
> and not Text.StartsWith(n, "~\$")  
> and not Text.Contains(n, "forge_lite")  
> and not Text.Contains(n, "forge_poam")  
> and not Text.Contains(n, "forge_codex")  
> ),  
> CleanText = (v as any) as text =\> if v = null then "" else
> Text.Trim(Text.From(v)),  
> CsvToTable = (bin as binary) as table =\>  
> let raw = try Csv.Document(bin, \[Delimiter=",", Encoding=65001,
> QuoteStyle=QuoteStyle.Csv\])  
> otherwise \#table({},{}),  
> promoted = try Table.PromoteHeaders(raw, \[PromoteAllScalars=true\])
> otherwise raw  
> in promoted,  
> ExcelToTables = (bin as binary, fileName as text, ext as text) as
> table =\>  
> let wb = try Excel.Workbook(bin, true, true) otherwise \#table(type
> table \[Name=text, Data=table,  
> Item=text, Kind=text, Hidden=logical\],{}),  
> usable = Table.SelectRows(wb, each (\[Kind\] = "Sheet" or \[Kind\] =
> "Table") and (\[Hidden\] \<\>  
> true)),  
> expanded = Table.AddColumn(usable, "WithSource", each  
> let t0 = \[Data\],  
> t1 = if Table.HasColumns(t0, "SourceFile") then t0 else
> Table.AddColumn(t0,  
> "SourceFile", each fileName, type text),  
> t2 = if Table.HasColumns(t1, "SourceSheet") then t1 else
> Table.AddColumn(t1,  
> "SourceSheet", each \[Item\], type text),  
> t3 = if Table.HasColumns(t2, "SourceTable") then t2 else
> Table.AddColumn(t2,  
> "SourceTable", each \[Name\], type text),  
> t4 = if Table.HasColumns(t3, "SourceExtension") then t3 else
> Table.AddColumn(t3,  
> "SourceExtension", each ext, type text)  
> in t4),  
> out = if Table.RowCount(expanded)=0 then \#table(type table
> \[SourceFile=text,  
> SourceSheet=text, SourceTable=text, SourceExtension=text\],{}) else
> Table.Combine(expanded\[WithSource\])  
> in out,  
> AddTables = Table.AddColumn(KeepFiles, "Extracted", each  
> let ext = Text.Lower(\[Extension\]), fn = \[Name\], fp = \[Folder
> Path\],  
> t0 = if ext = ".csv" then CsvToTable(\[Content\]) else
> ExcelToTables(\[Content\], fn, ext),  
> t1 = if Table.HasColumns(t0, "SourceFile") then t0 else
> Table.AddColumn(t0, "SourceFile",  
> each fn, type text),  
> t2 = if Table.HasColumns(t1, "SourcePath") then t1 else
> Table.AddColumn(t1, "SourcePath",  
> each fp, type text),  
> t3 = if Table.HasColumns(t2, "SourceExtension") then t2 else
> Table.AddColumn(t2,  
> "SourceExtension", each ext, type text)  
> in t3),  
> Empty = \#table(type table \[SourceFile=text, SourcePath=text,
> SourceExtension=text, SourceSheet=text,  
> SourceTable=text\],{}),  
> Combined = if Table.RowCount(AddTables)=0 then Empty else
> Table.Combine(AddTables\[Extracted\])  
> in  
> Combined

## 6.2 Procedure: Build Source Pivot and classifier

- Create Power Query named qry_SourcePivot_Normalized.

- Use Source Pivot as the investigative source of truth.

- Keep expanded scanner-specific fields here, including app scanner, AWS
  Inspector, ACAS web app, PPSM/port fields, request/response,
  CVE/CWE/OWASP, scanner and scan type.

- Do not push every scanner-specific field into the operational POAM
  tabs.

**Inline code: POWER QUERY: qry_SourcePivot_Normalized**

> let  
> // FORGE CODEX RC3.1 - qry_SourcePivot_Normalized  
> // Expanded source-of-truth. Keep scanner-specific richness here; keep
> POAMs streamlined.  
> Raw = try qry_RawSource_WideIngest otherwise \#table(type table
> \[SourceFile=text\], {}),  
> Cols = Table.ColumnNames(Raw),  
> Pick = (r as record, aliases as list) as text =\>  
> let vals = List.Transform(aliases, each try Record.Field(r, \_)
> otherwise null),  
> txts = List.Select(List.Transform(vals, each if \_ = null then ""
> else  
> Text.Trim(Text.From(\_))), each \_ \<\> "")  
> in if List.Count(txts)=0 then "" else txts{0},  
> Upper = (t as text) as text =\> Text.Upper(Text.Trim(t)),  
> AddRecord = Table.AddColumn(Raw, "FORGE", each  
> let r = \_,  
> srcFile = Pick(r,{"SourceFile"}),  
> scanner0 = Pick(r,{"Scanner","Tool","Product","Assessment
> Tool","Source"}),  
> scanType0 = Pick(r,{"Scan Type","Assessment Type","Policy","Scan
> Policy","Template","Source  
> Type"}),  
> pluginId = Pick(r,{"Plugin ID","PluginID","Plugin","QID","Finding
> ID","findingArn","Name"}),  
> pluginName = Pick(r,{"Plugin Name","Finding  
> Title","Title","Name","Vulnerability","Issue","Synopsis"}),  
> cve = Pick(r,{"CVE","CVEs","Vulnerability  
> ID","VulnerabilityId","vulnerabilityId","Name","Finding ID"}),  
> severity = Upper(Pick(r,{"Severity","Risk","vendorSeverity","Inspector
> Severity","CVSS  
> Severity"})),  
> status = Pick(r,{"Status","Finding
> Status","findingStatus","Result","Compliance Result"}),  
> sourceStatus = status,  
> host = Pick(r,{"Host","Hostname","DNS Name","NetBIOS Name","FQDN"}),  
> ip = Pick(r,{"IP","IP Address","IPv4","Host IP"}),  
> resource = Pick(r,{"Resource","Asset ID","AssetID","Resource  
> ID","resourceId","ARN","findingArn","URL","Application
> URL","Endpoint"}),  
> app = Pick(r,{"Application","Application Name","App
> Name","Project","Project  
> Name","Repository","Service","Image Repository"}),  
> appUrl = Pick(r,{"Application URL","URL","URI","Target URL","Web
> URL","Endpoint"}),  
> package = Pick(r,{"Vulnerable package","Package","Package
> Name","Component","Affected  
> Component","Installed Package"}),  
> fixed = Pick(r,{"Fixed in","Fixed Version","fixedVersion"}),  
> remediation = Pick(r,{"Remediation","Recommendation","Solution","Fix
> Text","Remediation  
> Steps"}),  
> evidence = Pick(r,{"Plugin Output","Evidence","Description","Finding  
> Details","Details","Output","HTTP Request","Request","Response"}),  
> cci = Pick(r,{"CCI","CCI ID"}),  
> stig = Pick(r,{"STIG ID","STIG","Benchmark"}),  
> rule = Pick(r,{"Rule ID","RuleID","Rule"}),  
> cwe = Pick(r,{"CWE","CWE ID","Weakness"}),  
> owasp = Pick(r,{"OWASP","OWASP Category","OWASP Top 10"}),  
> sourceText = Text.Combine({srcFile, scanner0, scanType0, pluginName,
> evidence}, " "),  
> isPort = Text.Contains(Upper(sourceText), "PORT") or  
> List.Contains({"11219","10335","14272","34220"}, pluginId),  
> isCompliance = cci \<\> "" or stig \<\> "" or rule \<\> "" or
> Text.Contains(Upper(sourceText),  
> "COMPLIANCE") or Text.Contains(Upper(sourceText), "STIG"),  
> isApp = app \<\> "" or appUrl \<\> "" or cwe \<\> "" or owasp \<\> ""
> or  
> Text.Contains(Upper(sourceText), "WEB APPLICATION") or
> Text.Contains(Upper(sourceText), "INSPECTOR"),  
> sourceFamily = if isPort then "ACAS Port Scan" else if isApp then
> "Application Scanner" else  
> if isCompliance then "ACAS Compliance" else "ACAS Vulnerability",  
> sourceFormat = if isPort then "PPSM Discovery" else if isApp then
> "Application Vulnerability"  
> else if isCompliance then "Compliance" else "Vulnerability",  
> scanner = if scanner0 \<\> "" then scanner0 else if
> Text.Contains(Upper(sourceText),  
> "INSPECTOR") then "AWS Inspector" else if isApp then "Application
> Scanner" else "ACAS",  
> scanType = if scanType0 \<\> "" then scanType0 else sourceFormat,  
> appDisplay = Text.Trim(Text.Combine(List.Select({app, appUrl}, each \_
> \<\> ""), " \| ")),  
> assetDisplay = Text.Trim(Text.Combine(List.Select({host, ip,
> resource}, each \_ \<\> ""), " \|  
> ")),  
> sev = if severity = "CRITICAL" or severity = "HIGH" or severity =
> "MEDIUM" or severity =  
> "LOW" or severity = "INFO" or severity = "INFORMATIONAL" then if
> severity="INFORMATIONAL" then "Info"  
> else Text.Proper(severity) else "Info",  
> reachPlugin =  
> List.Contains({"102094","110723","110385","21745","24786","10428","26917","91822"},
> pluginId),  
> reachText = Text.Contains(Upper(evidence), "PERMISSION DENIED") or  
> Text.Contains(Upper(evidence), "FAILED CREDENTIAL") or
> Text.Contains(Upper(evidence), "ACCESS DENIED") or  
> Text.Contains(Upper(evidence), "INSUFFICIENT PRIVILEGE") or
> Text.Contains(Upper(evidence), "NOT  
> REACHABLE"),  
> rowFlag = if reachPlugin or reachText then "⚠" else "",  
> mapping = if sourceFamily="Application Scanner" and pluginName="" and
> evidence="" then "Needs  
> Mapping" else "Mapped",  
> view = if sourceFamily="ACAS Port Scan" then "PPSM - Ports" else if
> sourceFamily="Application  
> Scanner" then "Application" else if sourceFamily="ACAS Compliance"
> then "Compliance" else  
> "Vulnerability",  
> remediationOut = if remediation\<\>"" then remediation else if
> fixed\<\>"" and package\<\>"" then  
> "Upgrade " & package & " to " & fixed & "." else if fixed\<\>"" then
> "Upgrade to " & fixed & "." else "",  
> findingId = if cve\<\>"" then cve else pluginId,  
> findingKey = if sourceFamily="Application Scanner" then "APP\|" &
> scanner & "\|" & package &  
> "\|" & findingId else if sourceFamily="ACAS Compliance" then "COMP\|"
> & pluginId & "\|" & cci & "\|" & rule  
> else if sourceFamily="ACAS Port Scan" then "PPSM\|" & pluginId & "\|"
> & assetDisplay else "VUL\|" & pluginId  
> & "\|" & findingId,  
> evKey =
> Text.Start(Text.Upper(Text.Remove(evidence,{"#(cr)","#(lf)","#(tab)"})),500)  
> in \[SourceFamily=sourceFamily, SourceFormat=sourceFormat,
> Scanner=scanner, ScanType=scanType,  
> Application=appDisplay, Asset=assetDisplay, PluginID=pluginId,
> FindingTitle=pluginName,  
> FindingIdentifier=findingId, CVE=cve, Severity=sev,
> SourceStatus=sourceStatus, AffectedComponent=package,  
> FixedVersion=fixed, RemediationSteps=remediationOut,
> Evidence=evidence, CCI=cci, STIGID=stig,  
> RuleID=rule, CWE=cwe, OWASP=owasp, RowFlag=rowFlag,
> MappingStatus=mapping, ViewPreset=view,  
> FindingKey=findingKey, EvidenceVariantKey=evKey\]),  
> Expanded = Table.ExpandRecordColumn(AddRecord, "FORGE",
> {"SourceFamily","SourceFormat","Scanner","Sca  
> nType","Application","Asset","PluginID","FindingTitle","FindingIdentifier","CVE","Severity","SourceStatus  
> ","AffectedComponent","FixedVersion","RemediationSteps","Evidence","CCI","STIGID","RuleID","CWE","OWASP",  
> "RowFlag","MappingStatus","ViewPreset","FindingKey","EvidenceVariantKey"})  
> in  
> Expanded

## 6.3 Procedure: Optional Manual State table

- Create Manual State as a default tab/table, but make it optional by
  logic.

- If the table is missing, queries must use a typed empty fallback and
  still refresh.

- Use FindingKey plus EvidenceVariantKey as the default join key.

- Macro-assisted mode captures/reapplies analyst fields around refresh.

**Inline code: POWER QUERY: qry_ManualState_Optional**

> let  
> // FORGE CODEX RC3.1 - qry_ManualState_Optional  
> // Optional by logic. If tblManualState is deleted or empty,
> downstream POAMs still work.  
> Empty = \#table(type table \[FindingKey=text, EvidenceVariantKey=text,
> Status=text, Justification=text,  
> AssignedTo=text, TargetCompletion=nullable date,
> ActualCompletion=nullable date, LastModified=nullable  
> date, MilestonesUpdates=text, AdminCommentsEvidence=text\], {}),  
> Source = try
> Excel.CurrentWorkbook(){\[Name="tblManualState"\]}\[Content\]
> otherwise Empty,  
> Rename = Table.RenameColumns(Source, {{"Assigned
> To","AssignedTo"},{"Target  
> Completion","TargetCompletion"},{"Actual
> Completion","ActualCompletion"},{"Last  
> Modified","LastModified"},{"Milestones and
> Updates","MilestonesUpdates"},{"Admin Comments and  
> Evidence","AdminCommentsEvidence"}}, MissingField.Ignore),  
> Ensure = List.Accumulate(Table.ColumnNames(Empty), Rename, (s,c)=\> if
> Table.HasColumns(s,c) then s  
> else Table.AddColumn(s,c, each null)),  
> Typed = Table.TransformColumnTypes(Table.SelectColumns(Ensure,
> Table.ColumnNames(Empty),  
> MissingField.UseNull), {{"FindingKey", type
> text},{"EvidenceVariantKey", type text},{"Status", type  
> text},{"Justification", type text},{"AssignedTo", type
> text},{"TargetCompletion", type  
> date},{"ActualCompletion", type date},{"LastModified", type
> date},{"MilestonesUpdates", type  
> text},{"AdminCommentsEvidence", type text}})  
> in  
> Typed

## 6.4 Procedure: Application POAM streamlined output

- Route application, AWS Inspector-like, ACAS web application, and other
  app scanner findings to Application POAM.

- Application POAM uses streamlined headers only: POAM ID, Scanner, Scan
  Type, Application, Asset, Plugin ID, Finding Title, Finding
  Identifier, Severity, Status, Source Status, Affected Component,
  Remediation Steps, Evidence, Due Date, SLA Status, Assigned To, Target
  Completion, Actual Completion, Last Modified, Milestones and Updates,
  Admin Comments and Evidence, FindingKey, EvidenceVariantKey.

- Keep all expanded scanner details in Source Pivot.

- If Remediation is blank but Fixed Version exists, write Upgrade
  affected component to \[Fixed Version\].

**Inline code: POWER QUERY: qry_ApplicationPOAM_Streamlined**

> let  
> // FORGE CODEX RC3.1 - qry_ApplicationPOAM_Streamlined  
> Src = try qry_SourcePivot_Normalized otherwise \#table(type table
> \[SourceFamily=text\], {}),  
> Manual = try qry_ManualState_Optional otherwise \#table(type table
> \[FindingKey=text,  
> EvidenceVariantKey=text\], {}),  
> AppRows = Table.SelectRows(Src, each \[SourceFamily\] = "Application
> Scanner" and \[MappingStatus\] \<\>  
> "Needs Mapping"),  
> Grouped = Table.Group(AppRows,
> {"Scanner","ScanType","Application","PluginID","FindingTitle","Finding  
> Identifier","Severity","SourceStatus","AffectedComponent","RemediationSteps","Evidence","FindingKey","Evi  
> denceVariantKey"}, {{"Asset", each
> Text.Combine(List.Distinct(List.RemoveNulls(\[Asset\])), "; "), type  
> text}}),  
> JoinManual = Table.NestedJoin(Grouped,
> {"FindingKey","EvidenceVariantKey"}, Manual,  
> {"FindingKey","EvidenceVariantKey"}, "Manual", JoinKind.LeftOuter),  
> ExpandManual = Table.ExpandTableColumn(JoinManual, "Manual",
> {"Status","AssignedTo","TargetCompletion  
> ","ActualCompletion","LastModified","MilestonesUpdates","AdminCommentsEvidence"},
> {"Status_m","Assigned  
> To","Target Completion","Actual Completion","Last
> Modified","Milestones and Updates","Admin Comments and  
> Evidence"}),  
> StatusDefault = Table.AddColumn(ExpandManual, "Status", each if
> \[Status_m\] = null or \[Status_m\] = ""  
> then "NEW-Open" else \[Status_m\]),  
> Due = Table.AddColumn(StatusDefault, "Due Date", each try  
> Date.AddDays(Date.From(DateTime.LocalNow()), 30) otherwise null, type
> date),  
> SLA = Table.AddColumn(Due, "SLA Status", each "On Track", type
> text),  
> AddIndex = Table.AddIndexColumn(SLA, "Index", 1, 1, Int64.Type),  
> POAMID = Table.AddColumn(AddIndex, "POAM ID", each "APP-" &
> Text.PadStart(Text.From(\[Index\]),4,"0"),  
> type text),  
> Select = Table.SelectColumns(POAMID, {"POAM
> ID","Scanner","ScanType","Application","Asset","PluginID"  
> ,"FindingTitle","FindingIdentifier","Severity","Status","SourceStatus","AffectedComponent","RemediationSt  
> eps","Evidence","Due Date","SLA Status","Assigned To","Target
> Completion","Actual Completion","Last  
> Modified","Milestones and Updates","Admin Comments and
> Evidence","FindingKey","EvidenceVariantKey"},  
> MissingField.UseNull),  
> Rename = Table.RenameColumns(Select, {{"ScanType","Scan
> Type"},{"PluginID","Plugin  
> ID"},{"FindingTitle","Finding Title"},{"FindingIdentifier","Finding
> Identifier"},{"SourceStatus","Source  
> Status"},{"AffectedComponent","Affected
> Component"},{"RemediationSteps","Remediation Steps"}})  
> in  
> Rename

## 6.5 Procedure: Compliance Baseline and PPSM Pivot

- Compliance Baseline is current-run evidence, not the full historical
  repository.

- Compliance POAM includes failed/manual/actionable items; Compliance
  Baseline can include pass/fail/manual evidence.

- PPSM Pivot starts from discovered ports/services. If no authorized
  baseline exists, do not create POAM items by default.

- PPSM authorization comparison remains future until a baseline exists.

**Inline code: POWER QUERY: qry_ComplianceBaseline_CurrentRun and
qry_PPSMPivot_CurrentRun**

> let  
> // FORGE CODEX RC3.1 - qry_ComplianceBaseline_CurrentRun  
> Src = try qry_SourcePivot_Normalized otherwise \#table(type table
> \[SourceFamily=text\], {}),  
> Rows = Table.SelectRows(Src, each \[SourceFamily\] = "ACAS
> Compliance"),  
> Output = Table.SelectColumns(Rows,
> {"SourceFile","SourceFamily","Scanner","ScanType","Asset","PluginI  
> D","FindingTitle","CCI","STIGID","RuleID","Severity","SourceStatus","Evidence","RemediationSteps","Findin  
> gKey","EvidenceVariantKey"}, MissingField.UseNull)  
> in  
> Output  
>   
> // qry_PPSMPivot_CurrentRun  
> let  
> Src = try qry_SourcePivot_Normalized otherwise \#table(type table
> \[SourceFamily=text\], {}),  
> PortRows = Table.SelectRows(Src, each \[SourceFamily\] = "ACAS Port
> Scan"),  
> Output = Table.SelectColumns(PortRows,
> {"SourceFile","Scanner","ScanType","Asset","PluginID","Finding  
> Title","Evidence","SourceStatus","MappingStatus","ViewPreset","FindingKey","EvidenceVariantKey"},  
> MissingField.UseNull)  
> in  
> Output

## 6.6 Procedure: Macro-assisted refresh and visuals

- Save workbook as .xlsm before relying on macros to persist.

- Run capture/manual-state before refresh, refresh core queries, wait
  for completion, reapply state, apply visuals, and update dashboard
  stamps.

- Do not run eMASS code during normal formatting unless eMASS Preview is
  intentionally clicked.

- All headers and dropdown fields must be centered; colored dropdown
  fields should be bold.

**Inline code: VBA: Option B Core Visuals and Refresh**

> Option Explicit  
> ' FORGE CODEX RC3.1 - Option B macro-assisted workflow core module  
> ' Save workbook as .xlsm before installing this module. This module
> intentionally keeps eMASS separate.  
>   
> Public Sub FORGE_Refresh_Core()  
> Application.ScreenUpdating = False  
> Application.EnableEvents = False  
> FORGE_CaptureManualState  
> ThisWorkbook.RefreshAll  
> On Error Resume Next  
> Application.CalculateUntilAsyncQueriesDone  
> On Error GoTo 0  
> FORGE_ReapplyManualState  
> FORGE_ApplyVisualsAndDropdowns  
> Application.EnableEvents = True  
> Application.ScreenUpdating = True  
> End Sub  
>   
> Public Sub FORGE_ApplyVisualsAndDropdowns()  
> Dim ws As Worksheet, lo As ListObject  
> For Each ws In ThisWorkbook.Worksheets  
> For Each lo In ws.ListObjects  
> lo.TableStyle = "TableStyleMedium2"  
> FormatHeader lo  
> FormatField lo, "Status"  
> FormatField lo, "SLA Status"  
> FormatField lo, "Severity"  
> FormatField lo, "Severity (Result)"  
> FormatField lo, "Justification"  
> FormatField lo, "Source Status"  
> AddValidation lo, "Status", "NEW-Open,Open,In Progress,Pending
> Validation,Reopened,Needs  
> Review,Closed"  
> AddValidation lo, "SLA Status", "OVERDUE,Due Soon,Near Due,On Track,No
> Due Date"  
> AddValidation lo, "Severity", "Critical,High,Medium,Low,Info"  
> AddValidation lo, "Justification", "Remediated,Accepted Risk,False
> Positive,Not  
> Applicable,Superseded,Technical Dependency"  
> AddReachabilityFlagIcon lo  
> Next lo  
> Next ws  
> End Sub  
>   
> Private Sub FormatHeader(lo As ListObject)  
> With lo.HeaderRowRange  
> .HorizontalAlignment = xlCenter  
> .VerticalAlignment = xlCenter  
> .WrapText = True  
> .Font.Bold = True  
> End With  
> End Sub  
>   
> Private Sub FormatField(lo As ListObject, colName As String)  
> On Error GoTo SafeExit  
> Dim rng As Range, c As Range, v As String  
> Set rng = lo.ListColumns(colName).DataBodyRange  
> If rng Is Nothing Then Exit Sub  
> rng.HorizontalAlignment = xlCenter  
> rng.VerticalAlignment = xlCenter  
> rng.Font.Bold = True  
> For Each c In rng.Cells  
> v = UCase\$(Trim\$(CStr(c.Value)))  
> If InStr(v, "CRITICAL") \> 0 Or InStr(v, "OVERDUE") \> 0 Or InStr(v,
> "OPEN") \> 0 Then Paint c,  
> RGB(192,0,0), RGB(255,255,255)  
> If InStr(v, "HIGH") \> 0 Then Paint c, RGB(255,0,0),
> RGB(255,255,255)  
> If InStr(v, "MEDIUM") \> 0 Or InStr(v, "NEAR DUE") \> 0 Or InStr(v,
> "PENDING") \> 0 Or InStr(v,  
> "TECHNICAL") \> 0 Then Paint c, RGB(255,192,0), RGB(255,255,255)  
> If InStr(v, "LOW") \> 0 Or InStr(v, "ON TRACK") \> 0 Then Paint c,
> RGB(0,176,80), RGB(255,255,255)  
> If InStr(v, "INFO") \> 0 Or InStr(v, "NO DUE") \> 0 Or InStr(v,
> "CLOSED") \> 0 Then Paint c,  
> RGB(128,128,128), RGB(255,255,255)  
> If v = "NEW-OPEN" Then Paint c, RGB(255,0,0), RGB(255,255,0)  
> If InStr(v, "ACCEPTED RISK") \> 0 Then Paint c, RGB(112,48,160),
> RGB(255,255,255)  
> Next c  
> SafeExit:  
> End Sub  
>   
> Private Sub Paint(c As Range, fillColor As Long, fontColor As Long)  
> ... \[truncated in procedure view; full code is included in the All
> Inline Code TXT and appendix section  
> below\]

## 6.7 Procedure: Manual State, Lite History, and dashboards

- Manual State is current decision memory used by POAM refresh.

- Lite History is timeline/snapshot memory and does not directly prevent
  status reset.

- Dashboard macros update views, stamps, slicers, and chart source
  refreshes without changing finding logic.

**Inline code: VBA: Option B Manual State, Lite History, Dashboards**

> Option Explicit  
> ' FORGE CODEX RC3.1 - Manual State, Lite History, and dashboard/button
> enablement  
>   
> Public Sub FORGE_CaptureManualState()  
> ' Captures current POAM analyst fields into tblManualState before
> query refresh.  
> Dim outWs As Worksheet, tbl As ListObject  
> Set outWs = EnsureSheet("Manual State")  
> Set tbl = EnsureTable(outWs, "tblManualState",  
> Array("FindingKey","EvidenceVariantKey","Status","Assigned To","Target
> Completion","Actual  
> Completion","Last Modified","Milestones and Updates","Admin Comments
> and Evidence"))  
> ' Implementation pattern: loop through Vulnerability POAM, Compliance
> POAM, Application POAM; upsert  
> by FindingKey+EvidenceVariantKey.  
> End Sub  
>   
> Public Sub FORGE_ReapplyManualState()  
> ' Reapplies captured values after refresh. Use only after queries
> complete.  
> ' Implementation pattern: read tblManualState into dictionary, loop
> through POAM tables, set analyst  
> fields.  
> End Sub  
>   
> Public Sub FORGE_AppendLiteHistory()  
> ' Appends post-refresh snapshot. Optional by logic; if Lite History
> tab is missing, recreate it.  
> Dim ws As Worksheet  
> Set ws = EnsureSheet("Lite History")  
> ' Append RunID, Timestamp, SourceTab, POAM ID, FindingKey,
> EvidenceVariantKey, Status, Severity, SLA  
> Status.  
> End Sub  
>   
> Public Sub FORGE_EnableDashboardButtons()  
> ' Adds macro-assisted buttons. PQ-only users can ignore this module.  
> AddButton "Source Pivot", "All Findings", "FORGE_View_All", 10, 10  
> AddButton "Source Pivot", "Vulnerabilities",
> "FORGE_View_Vulnerabilities", 110, 10  
> AddButton "Source Pivot", "Compliance", "FORGE_View_Compliance", 235,
> 10  
> AddButton "Source Pivot", "Application", "FORGE_View_Application",
> 350, 10  
> AddButton "Source Pivot", "PPSM", "FORGE_View_PPSM", 470, 10  
> AddButton "Source Pivot", "Needs Mapping", "FORGE_View_NeedsMapping",
> 560, 10  
> AddButton "Dashboard", "Refresh Core", "FORGE_Refresh_Core", 10, 10  
> AddButton "Dashboard", "Append History", "FORGE_AppendLiteHistory",
> 130, 10  
> AddButton "Dashboard", "Build eMASS Preview",
> "FORGE_Build_EMASS_Preview", 260, 10  
> End Sub  
>   
> Private Sub AddButton(sheetName As String, caption As String,
> macroName As String, leftPos As Double,  
> topPos As Double)  
> On Error Resume Next  
> Dim ws As Worksheet, shp As Shape  
> Set ws = EnsureSheet(sheetName)  
> Set shp = ws.Shapes.AddShape(msoShapeRoundedRectangle, leftPos,
> topPos, 105, 24)  
> shp.TextFrame.Characters.Text = caption  
> shp.Fill.ForeColor.RGB = RGB(31,78,121)  
> shp.TextFrame.Characters.Font.Color = vbWhite  
> shp.TextFrame.Characters.Font.Bold = True  
> shp.OnAction = macroName  
> End Sub  
>   
> Public Sub FORGE_View_All(): ApplySourcePivotFilter "": End Sub  
> Public Sub FORGE_View_Vulnerabilities(): ApplySourcePivotFilter
> "Vulnerability": End Sub  
> Public Sub FORGE_View_Compliance(): ApplySourcePivotFilter
> "Compliance": End Sub  
> Public Sub FORGE_View_Application(): ApplySourcePivotFilter
> "Application": End Sub  
> Public Sub FORGE_View_PPSM(): ApplySourcePivotFilter "PPSM": End Sub  
> Public Sub FORGE_View_NeedsMapping(): ApplySourcePivotFilter "Needs
> Mapping": End Sub  
>   
> Private Sub ApplySourcePivotFilter(viewText As String)  
> On Error GoTo Done  
> Dim lo As ListObject, idx As Long  
> Set lo = ThisWorkbook.Worksheets("Source Pivot").ListObjects(1)  
> idx = lo.ListColumns("ViewPreset").Index  
> If viewText = "" Then lo.AutoFilter.ShowAllData Else
> lo.Range.AutoFilter Field:=idx, Criteria1:="=\*"  
> & viewText & "\*"  
> Done:  
> End Sub  
>   
> Private Function EnsureSheet(name As String) As Worksheet  
> On Error Resume Next  
> Set EnsureSheet = ThisWorkbook.Worksheets(name)  
> If EnsureSheet Is Nothing Then Set EnsureSheet =  
> ThisWorkbook.Worksheets.Add(After:=ThisWorkbook.Worksheets(ThisWorkbook.Worksheets.Count)):  
> EnsureSheet.Name = name  
> End Function  
>   
> ... \[truncated in procedure view; full code is included in the All
> Inline Code TXT and appendix section  
> below\]

## 6.8 Procedure: eMASS Preview and Macro-Only scaffold

- eMASS Preview is on-demand and inconsequential until invoked.

- Build a preview tab aligned to eMASS concepts for copy/paste into the
  official template.

- Macro-only scaffold is for Option C only, where VBA replaces PQ as the
  parser/transform layer.

**Inline code: VBA: eMASS and Option C Macro-Only Scaffold**

> Option Explicit  
> ' FORGE CODEX RC3.1 - eMASS Preview and Macro-Only alternative
> scaffold  
>   
> Public Sub FORGE_Build_EMASS_Preview()  
> ' On-demand only. This module should never block normal refresh or
> save.  
> Dim ws As Worksheet  
> Set ws = EnsureSheetLocal("eMASS Export")  
> ws.Cells.Clear  
> Dim headers As Variant  
> headers = Array("Ready for eMASS","eMASS Status","Vulnerability
> Description","Source Identifying  
> Vulnerability","Resources","Scheduled Completion Date","Completion
> Date","Milestone  
> Description","Mitigation","Comments","External UID","Source
> Tab","Source POAM ID")  
> Dim i As Long  
> For i = LBound(headers) To UBound(headers): ws.Cells(1, i+1).Value =
> headers(i): Next i  
> ' Loop visible rows from Vulnerability POAM, Compliance POAM,
> Application POAM and map values.  
> ' Required field checks should populate Ready for eMASS and Missing
> Field comments.  
> ws.ListObjects.Add xlSrcRange, ws.Range("A1").CurrentRegion, , xlYes  
> ws.ListObjects(1).Name = "tblEMASSExportPreview"  
> End Sub  
>   
> Public Sub FORGE_Copy_EMASS_Export_Range()  
> On Error GoTo Fail  
> ThisWorkbook.Worksheets("eMASS
> Export").ListObjects("tblEMASSExportPreview").Range.Copy  
> MsgBox "eMASS preview range copied. Paste values into the official
> eMASS template.", vbInformation  
> Exit Sub  
> Fail:  
> MsgBox "Build eMASS Preview first.", vbExclamation  
> End Sub  
>   
> Private Function EnsureSheetLocal(name As String) As Worksheet  
> On Error Resume Next  
> Set EnsureSheetLocal = ThisWorkbook.Worksheets(name)  
> If EnsureSheetLocal Is Nothing Then Set EnsureSheetLocal =  
> ThisWorkbook.Worksheets.Add(After:=ThisWorkbook.Worksheets(ThisWorkbook.Worksheets.Count)):  
> EnsureSheetLocal.Name = name  
> End Function  
>   
> ' Option C Macro-Only alternative scaffold. Use only when Power Query
> is blocked or rejected.  
> Public Sub FORGE_MacroOnly_BuildAll()  
> ' 1. Enumerate CSV/XLSX/XLSM files in ScanFolder.  
> ' 2. Read each file into Raw Source sheet.  
> ' 3. Normalize headers into Source Pivot.  
> ' 4. Build Vul, Compliance, Application, PPSM, Baseline, Dashboard.  
> ' 5. Apply visuals/dropdowns and append history.  
> MsgBox "Macro-only scaffold installed. Full parser implementation
> requires site-specific hardening.",  
> vbInformation  
> End Sub

## 6.9 Procedure: PowerShell enablement

- PowerShell may be used without admin rights for folder prep, file
  manifests, backups, archive snapshots, hashes, and launch support.

- PowerShell must not be required for baseline workbook functionality.

- PowerShell is not a pathway; it supports Local Excel operating models.

**Inline code: POWERSHELL: Optional No-Admin Helper**

> \# FORGE CODEX RC3.1 - Optional no-admin PowerShell helper  
> \# This does not replace Power Query. It prepares a manifest and
> backup using PowerShell only.  
> param(  
> \[string\]\$ScanFolder = "C:\ACAS\Run01",  
> \[string\]\$OutFolder = "C:\ACAS\FORGE_Backups"  
> )  
> New-Item -ItemType Directory -Force -Path \$OutFolder \| Out-Null  
> \$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"  
> Get-ChildItem -Path \$ScanFolder -File -Include \*.csv,\*.xlsx,\*.xlsm
> \| Select-Object Name, Extension,  
> Length, LastWriteTime, FullName \|  
> Export-Csv -Path (Join-Path \$OutFolder
> "FORGE_FileManifest\_\$timestamp.csv") -NoTypeInformation  
> Compress-Archive -Path (Join-Path \$ScanFolder "\*") -DestinationPath
> (Join-Path \$OutFolder  
> "FORGE_ScanFolder_Backup\_\$timestamp.zip") -Force  
> Write-Host "FORGE manifest and backup complete: \$OutFolder"

# 7. Future Capability Roadmap

| **Capability**                      | **Current RC3.2 status** | **Future target**                                                                                                        |
|-------------------------------------|--------------------------|--------------------------------------------------------------------------------------------------------------------------|
| Daily remediation watcher           | Future                   | Scheduled or workbook-open remediation lookup against configured feed/cache; flag new remediations.                      |
| Offline remediation feed import     | Future                   | High-side-compatible import of vendor/Tenable/Red Hat/advisory files without internet.                                   |
| Current-run Compliance Baseline     | Available now            | Used for current scan evidence and Monday testing.                                                                       |
| Full Compliance Baseline Repository | Future full FORGE        | Persistent baseline across runs, systems, and prior states.                                                              |
| PPSM Pivot                          | Available now            | Discovery pivot from port scan data.                                                                                     |
| PPSM authorization baseline         | Future                   | Compare discovered ports/services against authorized PPSM baseline.                                                      |
| Application POAM                    | Available / expanding    | Support AWS Inspector, ACAS web app, and other app scanners with flexible mapping.                                       |
| eMASS Export Preview                | Available macro-assisted | Preview/copy eMASS-ready rows.                                                                                           |
| eMASS template binding              | Future                   | Bind directly to site-specific official eMASS template once exact headers are provided.                                  |
| Executive Dashboard                 | Partial / full future    | Full trend, SLA, severity, compliance, app, PPSM, eMASS readiness views.                                                 |
| Risk Registry integration           | Future scaffold          | Route Accepted Risk and Technical Dependency records with evidence package.                                              |
| FORGE AI Assist                     | Future cross-cutting     | Advisory layer for mapping, remediation, eMASS narratives, dashboard explanation, validation, and offline summarization. |

## 7.1 Future Remediation Watcher

<table>
<colgroup>
<col style="width: 1%" />
<col style="width: 98%" />
</colgroup>
<thead>
<tr class="header">
<th></th>
<th><strong>Future remediation watcher<br />
</strong>If Remediation Steps are blank, unknown, or marked as no vendor
fix, FORGE will support a scheduled or workbook-open remediation watch.
The watcher will compare open findings against configured local caches,
approved online feeds, and imported offline advisory files. Supported
sources may include vendor advisories, Nessus/Tenable plugin updates,
Red Hat CVE/RHSA/OVAL data, and other approved remediation feeds. When a
fix is found, FORGE will populate or update Remediation Steps and flag
the remediation cell with an exclamation indicator so the AO, ISSO,
ISSM, or remediation team can see that new remediation guidance is
available. Current status: future capability unless remediation feed
configuration, offline import, or approved online lookup is
implemented.</th>
</tr>
</thead>
<tbody>
</tbody>
</table>

**Inline pseudocode: Future Remediation Watcher**

> For each open finding where Remediation Steps are blank, unknown, or
> no vendor fix:  
> Build lookup key from CVE, Plugin ID, package/component, scanner,
> platform, and source identifiers.  
> Check configured local cache and approved offline advisory files.  
> If online lookup is approved, check configured vendor/Tenable/Red
> Hat/NVD sources.  
> If remediation is found:  
> Populate Remediation Steps.  
> Add exclamation marker to remediation cell.  
> Write update note to Lite History or Remediation Watch Log.  
> Else:  
> Leave existing remediation value unchanged.

## 7.2 Future FORGE AI Assist

| **AI capability**        | **Purpose**                                                                                                                  |
|--------------------------|------------------------------------------------------------------------------------------------------------------------------|
| Smart schema mapping     | Recommend mappings for unfamiliar CSV/XLSX/XLSM scanners into Source Pivot/Application POAM fields.                          |
| POAM narrative drafting  | Summarize long evidence into concise AO/eMASS-ready statements while preserving source evidence.                             |
| Remediation intelligence | Summarize vendor/Tenable/Red Hat/offline advisory updates and propose remediation wording.                                   |
| Dashboard interpretation | Explain severity, SLA, compliance, app, PPSM, trend, and eMASS readiness views in plain language.                            |
| Validation assistant     | Identify unmapped files, blank remediation, broken formatting, missing dropdowns, slow optional queries, and routing issues. |
| Offline/high-side mode   | Operate against imported advisory bundles or approved enterprise AI/local model services without requiring internet.         |

## 

<table>
<colgroup>
<col style="width: 1%" />
<col style="width: 98%" />
</colgroup>
<thead>
<tr class="header">
<th></th>
<th><strong>FORGE AI Assist<br />
</strong>FORGE AI Assist is a future advisory layer across the Local
Excel, M365, and AWS pathways. It will support unknown scanner mapping,
remediation intelligence, eMASS narrative drafting, dashboard
interpretation, test validation, and offline advisory summarization. It
will not replace AO approval, authoritative source evidence, Manual
State, or POAM governance.</th>
</tr>
</thead>
<tbody>
</tbody>
</table>

# 8. Dropped Components Backport and Monday Validation Matrix

| **Component**              | **Why it was dropped/missed**               | **Backport requirement**                                                   | **Monday validation**                                       |
|----------------------------|---------------------------------------------|----------------------------------------------------------------------------|-------------------------------------------------------------|
| Five pathway logic         | Excel/Python split caused confusion.        | Restore as four implementation pathways with Local Excel operating models. | Confirm CODEX structure matches this section.               |
| Color palette matrix       | Missing from newer CODEX versions.          | Keep permanently as section 4.                                             | Check matrix and macro colors.                              |
| Step-by-step procedures    | Prior version too summary-level.            | Every major implementation step must include nuance and inline code.       | Follow procedures from ScanFolder to POAM to eMASS preview. |
| Alternate pathways         | A/B/C not fully captured.                   | Define A, B1/B2, C under Local Excel pathway.                              | Confirm no Python required in A/B.                          |
| Future AI Assist           | Missing roadmap component.                  | Add as cross-cutting future solution component.                            | Confirm AI section appears in roadmap.                      |
| Future remediation watcher | Needed for blank/no vendor fix remediation. | Document future daily/check-on-open and offline feed import.               | Confirm capability is marked future, not current.           |
| Application POAM           | Too Inspector-specific.                     | Flexible scanner mapping with streamlined POAM fields.                     | Test example XLSX and unknown app exports.                  |
| PPSM Pivot                 | No baseline existed.                        | Build discovery pivot now; auth comparison future.                         | Test empty/port-scan behavior.                              |
| eMASS Preview              | Previously too integrated.                  | Make on-demand and inconsequential until invoked.                          | Run core refresh with no eMASS blockage.                    |

# 9. Appendix A: Full Inline Code Bundle

<table>
<colgroup>
<col style="width: 1%" />
<col style="width: 98%" />
</colgroup>
<thead>
<tr class="header">
<th></th>
<th><strong>Appendix note<br />
</strong>The appendix repeats the full inline code bundle for copy/paste
continuity. In the working kit, the standalone all-in-one TXT is the
preferred code source, while the procedures above show code in
context.</th>
</tr>
</thead>
<tbody>
</tbody>
</table>

### POWER QUERY: qry_RawSource_WideIngest

> let  
> // FORGE CODEX RC3.1 - qry_RawSource_WideIngest  
> // Accepts CSV, XLSX, and XLSM files from ScanFolder. Does not execute
> macros in source XLSM files.  
> ScanFolder = "C:\ACAS\Run01",  
> SourceFiles = try Folder.Files(ScanFolder) otherwise \#table(type
> table \[Content=binary, Name=text,  
> Extension=text, Folder Path=text, Date modified=any\], {}),  
> KeepFiles = Table.SelectRows(SourceFiles, each  
> let n = Text.Lower(\[Name\]), e = Text.Lower(\[Extension\]) in  
> List.Contains({".csv", ".xlsx", ".xlsm"}, e)  
> and not Text.StartsWith(n, "~\$")  
> and not Text.Contains(n, "forge_lite")  
> and not Text.Contains(n, "forge_poam")  
> and not Text.Contains(n, "forge_codex")  
> ),  
> CleanText = (v as any) as text =\> if v = null then "" else
> Text.Trim(Text.From(v)),  
> CsvToTable = (bin as binary) as table =\>  
> let raw = try Csv.Document(bin, \[Delimiter=",", Encoding=65001,
> QuoteStyle=QuoteStyle.Csv\])  
> otherwise \#table({},{}),  
> promoted = try Table.PromoteHeaders(raw, \[PromoteAllScalars=true\])
> otherwise raw  
> in promoted,  
> ExcelToTables = (bin as binary, fileName as text, ext as text) as
> table =\>  
> let wb = try Excel.Workbook(bin, true, true) otherwise \#table(type
> table \[Name=text, Data=table,  
> Item=text, Kind=text, Hidden=logical\],{}),  
> usable = Table.SelectRows(wb, each (\[Kind\] = "Sheet" or \[Kind\] =
> "Table") and (\[Hidden\] \<\>  
> true)),  
> expanded = Table.AddColumn(usable, "WithSource", each  
> let t0 = \[Data\],  
> t1 = if Table.HasColumns(t0, "SourceFile") then t0 else
> Table.AddColumn(t0,  
> "SourceFile", each fileName, type text),  
> t2 = if Table.HasColumns(t1, "SourceSheet") then t1 else
> Table.AddColumn(t1,  
> "SourceSheet", each \[Item\], type text),  
> t3 = if Table.HasColumns(t2, "SourceTable") then t2 else
> Table.AddColumn(t2,  
> "SourceTable", each \[Name\], type text),  
> t4 = if Table.HasColumns(t3, "SourceExtension") then t3 else
> Table.AddColumn(t3,  
> "SourceExtension", each ext, type text)  
> in t4),  
> out = if Table.RowCount(expanded)=0 then \#table(type table
> \[SourceFile=text,  
> SourceSheet=text, SourceTable=text, SourceExtension=text\],{}) else
> Table.Combine(expanded\[WithSource\])  
> in out,  
> AddTables = Table.AddColumn(KeepFiles, "Extracted", each  
> let ext = Text.Lower(\[Extension\]), fn = \[Name\], fp = \[Folder
> Path\],  
> t0 = if ext = ".csv" then CsvToTable(\[Content\]) else
> ExcelToTables(\[Content\], fn, ext),  
> t1 = if Table.HasColumns(t0, "SourceFile") then t0 else
> Table.AddColumn(t0, "SourceFile",  
> each fn, type text),  
> t2 = if Table.HasColumns(t1, "SourcePath") then t1 else
> Table.AddColumn(t1, "SourcePath",  
> each fp, type text),  
> t3 = if Table.HasColumns(t2, "SourceExtension") then t2 else
> Table.AddColumn(t2,  
> "SourceExtension", each ext, type text)  
> in t3),  
> Empty = \#table(type table \[SourceFile=text, SourcePath=text,
> SourceExtension=text, SourceSheet=text,  
> SourceTable=text\],{}),  
> Combined = if Table.RowCount(AddTables)=0 then Empty else
> Table.Combine(AddTables\[Extracted\])  
> in  
> Combined

### POWER QUERY: qry_SourcePivot_Normalized

> let  
> // FORGE CODEX RC3.1 - qry_SourcePivot_Normalized  
> // Expanded source-of-truth. Keep scanner-specific richness here; keep
> POAMs streamlined.  
> Raw = try qry_RawSource_WideIngest otherwise \#table(type table
> \[SourceFile=text\], {}),  
> Cols = Table.ColumnNames(Raw),  
> Pick = (r as record, aliases as list) as text =\>  
> let vals = List.Transform(aliases, each try Record.Field(r, \_)
> otherwise null),  
> txts = List.Select(List.Transform(vals, each if \_ = null then ""
> else  
> Text.Trim(Text.From(\_))), each \_ \<\> "")  
> in if List.Count(txts)=0 then "" else txts{0},  
> Upper = (t as text) as text =\> Text.Upper(Text.Trim(t)),  
> AddRecord = Table.AddColumn(Raw, "FORGE", each  
> let r = \_,  
> srcFile = Pick(r,{"SourceFile"}),  
> scanner0 = Pick(r,{"Scanner","Tool","Product","Assessment
> Tool","Source"}),  
> scanType0 = Pick(r,{"Scan Type","Assessment Type","Policy","Scan
> Policy","Template","Source  
> Type"}),  
> pluginId = Pick(r,{"Plugin ID","PluginID","Plugin","QID","Finding
> ID","findingArn","Name"}),  
> pluginName = Pick(r,{"Plugin Name","Finding  
> Title","Title","Name","Vulnerability","Issue","Synopsis"}),  
> cve = Pick(r,{"CVE","CVEs","Vulnerability  
> ID","VulnerabilityId","vulnerabilityId","Name","Finding ID"}),  
> severity = Upper(Pick(r,{"Severity","Risk","vendorSeverity","Inspector
> Severity","CVSS  
> Severity"})),  
> status = Pick(r,{"Status","Finding
> Status","findingStatus","Result","Compliance Result"}),  
> sourceStatus = status,  
> host = Pick(r,{"Host","Hostname","DNS Name","NetBIOS Name","FQDN"}),  
> ip = Pick(r,{"IP","IP Address","IPv4","Host IP"}),  
> resource = Pick(r,{"Resource","Asset ID","AssetID","Resource  
> ID","resourceId","ARN","findingArn","URL","Application
> URL","Endpoint"}),  
> app = Pick(r,{"Application","Application Name","App
> Name","Project","Project  
> Name","Repository","Service","Image Repository"}),  
> appUrl = Pick(r,{"Application URL","URL","URI","Target URL","Web
> URL","Endpoint"}),  
> package = Pick(r,{"Vulnerable package","Package","Package
> Name","Component","Affected  
> Component","Installed Package"}),  
> fixed = Pick(r,{"Fixed in","Fixed Version","fixedVersion"}),  
> remediation = Pick(r,{"Remediation","Recommendation","Solution","Fix
> Text","Remediation  
> Steps"}),  
> evidence = Pick(r,{"Plugin Output","Evidence","Description","Finding  
> Details","Details","Output","HTTP Request","Request","Response"}),  
> cci = Pick(r,{"CCI","CCI ID"}),  
> stig = Pick(r,{"STIG ID","STIG","Benchmark"}),  
> rule = Pick(r,{"Rule ID","RuleID","Rule"}),  
> cwe = Pick(r,{"CWE","CWE ID","Weakness"}),  
> owasp = Pick(r,{"OWASP","OWASP Category","OWASP Top 10"}),  
> sourceText = Text.Combine({srcFile, scanner0, scanType0, pluginName,
> evidence}, " "),  
> isPort = Text.Contains(Upper(sourceText), "PORT") or  
> List.Contains({"11219","10335","14272","34220"}, pluginId),  
> isCompliance = cci \<\> "" or stig \<\> "" or rule \<\> "" or
> Text.Contains(Upper(sourceText),  
> "COMPLIANCE") or Text.Contains(Upper(sourceText), "STIG"),  
> isApp = app \<\> "" or appUrl \<\> "" or cwe \<\> "" or owasp \<\> ""
> or  
> Text.Contains(Upper(sourceText), "WEB APPLICATION") or
> Text.Contains(Upper(sourceText), "INSPECTOR"),  
> sourceFamily = if isPort then "ACAS Port Scan" else if isApp then
> "Application Scanner" else  
> if isCompliance then "ACAS Compliance" else "ACAS Vulnerability",  
> sourceFormat = if isPort then "PPSM Discovery" else if isApp then
> "Application Vulnerability"  
> else if isCompliance then "Compliance" else "Vulnerability",  
> scanner = if scanner0 \<\> "" then scanner0 else if
> Text.Contains(Upper(sourceText),  
> "INSPECTOR") then "AWS Inspector" else if isApp then "Application
> Scanner" else "ACAS",  
> scanType = if scanType0 \<\> "" then scanType0 else sourceFormat,  
> appDisplay = Text.Trim(Text.Combine(List.Select({app, appUrl}, each \_
> \<\> ""), " \| ")),  
> assetDisplay = Text.Trim(Text.Combine(List.Select({host, ip,
> resource}, each \_ \<\> ""), " \|  
> ")),  
> sev = if severity = "CRITICAL" or severity = "HIGH" or severity =
> "MEDIUM" or severity =  
> "LOW" or severity = "INFO" or severity = "INFORMATIONAL" then if
> severity="INFORMATIONAL" then "Info"  
> else Text.Proper(severity) else "Info",  
> reachPlugin =  
> List.Contains({"102094","110723","110385","21745","24786","10428","26917","91822"},
> pluginId),  
> reachText = Text.Contains(Upper(evidence), "PERMISSION DENIED") or  
> Text.Contains(Upper(evidence), "FAILED CREDENTIAL") or
> Text.Contains(Upper(evidence), "ACCESS DENIED") or  
> Text.Contains(Upper(evidence), "INSUFFICIENT PRIVILEGE") or
> Text.Contains(Upper(evidence), "NOT  
> REACHABLE"),  
> rowFlag = if reachPlugin or reachText then "⚠" else "",  
> mapping = if sourceFamily="Application Scanner" and pluginName="" and
> evidence="" then "Needs  
> Mapping" else "Mapped",  
> view = if sourceFamily="ACAS Port Scan" then "PPSM - Ports" else if
> sourceFamily="Application  
> Scanner" then "Application" else if sourceFamily="ACAS Compliance"
> then "Compliance" else  
> "Vulnerability",  
> remediationOut = if remediation\<\>"" then remediation else if
> fixed\<\>"" and package\<\>"" then  
> "Upgrade " & package & " to " & fixed & "." else if fixed\<\>"" then
> "Upgrade to " & fixed & "." else "",  
> findingId = if cve\<\>"" then cve else pluginId,  
> findingKey = if sourceFamily="Application Scanner" then "APP\|" &
> scanner & "\|" & package &  
> "\|" & findingId else if sourceFamily="ACAS Compliance" then "COMP\|"
> & pluginId & "\|" & cci & "\|" & rule  
> else if sourceFamily="ACAS Port Scan" then "PPSM\|" & pluginId & "\|"
> & assetDisplay else "VUL\|" & pluginId  
> & "\|" & findingId,  
> evKey =
> Text.Start(Text.Upper(Text.Remove(evidence,{"#(cr)","#(lf)","#(tab)"})),500)  
> in \[SourceFamily=sourceFamily, SourceFormat=sourceFormat,
> Scanner=scanner, ScanType=scanType,  
> Application=appDisplay, Asset=assetDisplay, PluginID=pluginId,
> FindingTitle=pluginName,  
> FindingIdentifier=findingId, CVE=cve, Severity=sev,
> SourceStatus=sourceStatus, AffectedComponent=package,  
> FixedVersion=fixed, RemediationSteps=remediationOut,
> Evidence=evidence, CCI=cci, STIGID=stig,  
> RuleID=rule, CWE=cwe, OWASP=owasp, RowFlag=rowFlag,
> MappingStatus=mapping, ViewPreset=view,  
> FindingKey=findingKey, EvidenceVariantKey=evKey\]),  
> Expanded = Table.ExpandRecordColumn(AddRecord, "FORGE",
> {"SourceFamily","SourceFormat","Scanner","Sca  
> nType","Application","Asset","PluginID","FindingTitle","FindingIdentifier","CVE","Severity","SourceStatus  
> ","AffectedComponent","FixedVersion","RemediationSteps","Evidence","CCI","STIGID","RuleID","CWE","OWASP",  
> "RowFlag","MappingStatus","ViewPreset","FindingKey","EvidenceVariantKey"})  
> in  
> Expanded

### POWER QUERY: qry_ManualState_Optional

> let  
> // FORGE CODEX RC3.1 - qry_ManualState_Optional  
> // Optional by logic. If tblManualState is deleted or empty,
> downstream POAMs still work.  
> Empty = \#table(type table \[FindingKey=text, EvidenceVariantKey=text,
> Status=text, Justification=text,  
> AssignedTo=text, TargetCompletion=nullable date,
> ActualCompletion=nullable date, LastModified=nullable  
> date, MilestonesUpdates=text, AdminCommentsEvidence=text\], {}),  
> Source = try
> Excel.CurrentWorkbook(){\[Name="tblManualState"\]}\[Content\]
> otherwise Empty,  
> Rename = Table.RenameColumns(Source, {{"Assigned
> To","AssignedTo"},{"Target  
> Completion","TargetCompletion"},{"Actual
> Completion","ActualCompletion"},{"Last  
> Modified","LastModified"},{"Milestones and
> Updates","MilestonesUpdates"},{"Admin Comments and  
> Evidence","AdminCommentsEvidence"}}, MissingField.Ignore),  
> Ensure = List.Accumulate(Table.ColumnNames(Empty), Rename, (s,c)=\> if
> Table.HasColumns(s,c) then s  
> else Table.AddColumn(s,c, each null)),  
> Typed = Table.TransformColumnTypes(Table.SelectColumns(Ensure,
> Table.ColumnNames(Empty),  
> MissingField.UseNull), {{"FindingKey", type
> text},{"EvidenceVariantKey", type text},{"Status", type  
> text},{"Justification", type text},{"AssignedTo", type
> text},{"TargetCompletion", type  
> date},{"ActualCompletion", type date},{"LastModified", type
> date},{"MilestonesUpdates", type  
> text},{"AdminCommentsEvidence", type text}})  
> in  
> Typed

### POWER QUERY: qry_ApplicationPOAM_Streamlined

> let  
> // FORGE CODEX RC3.1 - qry_ApplicationPOAM_Streamlined  
> Src = try qry_SourcePivot_Normalized otherwise \#table(type table
> \[SourceFamily=text\], {}),  
> Manual = try qry_ManualState_Optional otherwise \#table(type table
> \[FindingKey=text,  
> EvidenceVariantKey=text\], {}),  
> AppRows = Table.SelectRows(Src, each \[SourceFamily\] = "Application
> Scanner" and \[MappingStatus\] \<\>  
> "Needs Mapping"),  
> Grouped = Table.Group(AppRows,
> {"Scanner","ScanType","Application","PluginID","FindingTitle","Finding  
> Identifier","Severity","SourceStatus","AffectedComponent","RemediationSteps","Evidence","FindingKey","Evi  
> denceVariantKey"}, {{"Asset", each
> Text.Combine(List.Distinct(List.RemoveNulls(\[Asset\])), "; "), type  
> text}}),  
> JoinManual = Table.NestedJoin(Grouped,
> {"FindingKey","EvidenceVariantKey"}, Manual,  
> {"FindingKey","EvidenceVariantKey"}, "Manual", JoinKind.LeftOuter),  
> ExpandManual = Table.ExpandTableColumn(JoinManual, "Manual",
> {"Status","AssignedTo","TargetCompletion  
> ","ActualCompletion","LastModified","MilestonesUpdates","AdminCommentsEvidence"},
> {"Status_m","Assigned  
> To","Target Completion","Actual Completion","Last
> Modified","Milestones and Updates","Admin Comments and  
> Evidence"}),  
> StatusDefault = Table.AddColumn(ExpandManual, "Status", each if
> \[Status_m\] = null or \[Status_m\] = ""  
> then "NEW-Open" else \[Status_m\]),  
> Due = Table.AddColumn(StatusDefault, "Due Date", each try  
> Date.AddDays(Date.From(DateTime.LocalNow()), 30) otherwise null, type
> date),  
> SLA = Table.AddColumn(Due, "SLA Status", each "On Track", type
> text),  
> AddIndex = Table.AddIndexColumn(SLA, "Index", 1, 1, Int64.Type),  
> POAMID = Table.AddColumn(AddIndex, "POAM ID", each "APP-" &
> Text.PadStart(Text.From(\[Index\]),4,"0"),  
> type text),  
> Select = Table.SelectColumns(POAMID, {"POAM
> ID","Scanner","ScanType","Application","Asset","PluginID"  
> ,"FindingTitle","FindingIdentifier","Severity","Status","SourceStatus","AffectedComponent","RemediationSt  
> eps","Evidence","Due Date","SLA Status","Assigned To","Target
> Completion","Actual Completion","Last  
> Modified","Milestones and Updates","Admin Comments and
> Evidence","FindingKey","EvidenceVariantKey"},  
> MissingField.UseNull),  
> Rename = Table.RenameColumns(Select, {{"ScanType","Scan
> Type"},{"PluginID","Plugin  
> ID"},{"FindingTitle","Finding Title"},{"FindingIdentifier","Finding
> Identifier"},{"SourceStatus","Source  
> Status"},{"AffectedComponent","Affected
> Component"},{"RemediationSteps","Remediation Steps"}})  
> in  
> Rename

### POWER QUERY: qry_ComplianceBaseline_CurrentRun and qry_PPSMPivot_CurrentRun

> let  
> // FORGE CODEX RC3.1 - qry_ComplianceBaseline_CurrentRun  
> Src = try qry_SourcePivot_Normalized otherwise \#table(type table
> \[SourceFamily=text\], {}),  
> Rows = Table.SelectRows(Src, each \[SourceFamily\] = "ACAS
> Compliance"),  
> Output = Table.SelectColumns(Rows,
> {"SourceFile","SourceFamily","Scanner","ScanType","Asset","PluginI  
> D","FindingTitle","CCI","STIGID","RuleID","Severity","SourceStatus","Evidence","RemediationSteps","Findin  
> gKey","EvidenceVariantKey"}, MissingField.UseNull)  
> in  
> Output  
>   
> // qry_PPSMPivot_CurrentRun  
> let  
> Src = try qry_SourcePivot_Normalized otherwise \#table(type table
> \[SourceFamily=text\], {}),  
> PortRows = Table.SelectRows(Src, each \[SourceFamily\] = "ACAS Port
> Scan"),  
> Output = Table.SelectColumns(PortRows,
> {"SourceFile","Scanner","ScanType","Asset","PluginID","Finding  
> Title","Evidence","SourceStatus","MappingStatus","ViewPreset","FindingKey","EvidenceVariantKey"},  
> MissingField.UseNull)  
> in  
> Output

### VBA: Option B Core Visuals and Refresh

> Option Explicit  
> ' FORGE CODEX RC3.1 - Option B macro-assisted workflow core module  
> ' Save workbook as .xlsm before installing this module. This module
> intentionally keeps eMASS separate.  
>   
> Public Sub FORGE_Refresh_Core()  
> Application.ScreenUpdating = False  
> Application.EnableEvents = False  
> FORGE_CaptureManualState  
> ThisWorkbook.RefreshAll  
> On Error Resume Next  
> Application.CalculateUntilAsyncQueriesDone  
> On Error GoTo 0  
> FORGE_ReapplyManualState  
> FORGE_ApplyVisualsAndDropdowns  
> Application.EnableEvents = True  
> Application.ScreenUpdating = True  
> End Sub  
>   
> Public Sub FORGE_ApplyVisualsAndDropdowns()  
> Dim ws As Worksheet, lo As ListObject  
> For Each ws In ThisWorkbook.Worksheets  
> For Each lo In ws.ListObjects  
> lo.TableStyle = "TableStyleMedium2"  
> FormatHeader lo  
> FormatField lo, "Status"  
> FormatField lo, "SLA Status"  
> FormatField lo, "Severity"  
> FormatField lo, "Severity (Result)"  
> FormatField lo, "Justification"  
> FormatField lo, "Source Status"  
> AddValidation lo, "Status", "NEW-Open,Open,In Progress,Pending
> Validation,Reopened,Needs  
> Review,Closed"  
> AddValidation lo, "SLA Status", "OVERDUE,Due Soon,Near Due,On Track,No
> Due Date"  
> AddValidation lo, "Severity", "Critical,High,Medium,Low,Info"  
> AddValidation lo, "Justification", "Remediated,Accepted Risk,False
> Positive,Not  
> Applicable,Superseded,Technical Dependency"  
> AddReachabilityFlagIcon lo  
> Next lo  
> Next ws  
> End Sub  
>   
> Private Sub FormatHeader(lo As ListObject)  
> With lo.HeaderRowRange  
> .HorizontalAlignment = xlCenter  
> .VerticalAlignment = xlCenter  
> .WrapText = True  
> .Font.Bold = True  
> End With  
> End Sub  
>   
> Private Sub FormatField(lo As ListObject, colName As String)  
> On Error GoTo SafeExit  
> Dim rng As Range, c As Range, v As String  
> Set rng = lo.ListColumns(colName).DataBodyRange  
> If rng Is Nothing Then Exit Sub  
> rng.HorizontalAlignment = xlCenter  
> rng.VerticalAlignment = xlCenter  
> rng.Font.Bold = True  
> For Each c In rng.Cells  
> v = UCase\$(Trim\$(CStr(c.Value)))  
> If InStr(v, "CRITICAL") \> 0 Or InStr(v, "OVERDUE") \> 0 Or InStr(v,
> "OPEN") \> 0 Then Paint c,  
> RGB(192,0,0), RGB(255,255,255)  
> If InStr(v, "HIGH") \> 0 Then Paint c, RGB(255,0,0),
> RGB(255,255,255)  
> If InStr(v, "MEDIUM") \> 0 Or InStr(v, "NEAR DUE") \> 0 Or InStr(v,
> "PENDING") \> 0 Or InStr(v,  
> "TECHNICAL") \> 0 Then Paint c, RGB(255,192,0), RGB(255,255,255)  
> If InStr(v, "LOW") \> 0 Or InStr(v, "ON TRACK") \> 0 Then Paint c,
> RGB(0,176,80), RGB(255,255,255)  
> If InStr(v, "INFO") \> 0 Or InStr(v, "NO DUE") \> 0 Or InStr(v,
> "CLOSED") \> 0 Then Paint c,  
> RGB(128,128,128), RGB(255,255,255)  
> If v = "NEW-OPEN" Then Paint c, RGB(255,0,0), RGB(255,255,0)  
> If InStr(v, "ACCEPTED RISK") \> 0 Then Paint c, RGB(112,48,160),
> RGB(255,255,255)  
> Next c  
> SafeExit:  
> End Sub  
>   
> Private Sub Paint(c As Range, fillColor As Long, fontColor As Long)  
> c.Interior.Color = fillColor  
> c.Font.Color = fontColor  
> c.Font.Bold = True  
> End Sub  
>   
> Private Sub AddValidation(lo As ListObject, colName As String,
> listText As String)  
> On Error Resume Next  
> Dim rng As Range  
> Set rng = lo.ListColumns(colName).DataBodyRange  
> If rng Is Nothing Then Exit Sub  
> rng.Validation.Delete  
> rng.Validation.Add Type:=xlValidateList, AlertStyle:=xlValidAlertStop,
> Formula1:=listText  
> End Sub  
>   
> Private Sub AddReachabilityFlagIcon(lo As ListObject)  
> On Error Resume Next  
> Dim idCol As Long, flagCol As Long, r As Long  
> idCol = lo.ListColumns("POAM ID").Index  
> flagCol = lo.ListColumns("RowFlag").Index  
> For r = 1 To lo.DataBodyRange.Rows.Count  
> If CStr(lo.DataBodyRange.Cells(r, flagCol).Value) \<\> "" Then  
> lo.DataBodyRange.Cells(r, idCol).Value = "⚠ " &
> Replace(CStr(lo.DataBodyRange.Cells(r,  
> idCol).Value), "⚠ ", "")  
> End If  
> Next r  
> End Sub

### VBA: Option B Manual State, Lite History, Dashboards

> Option Explicit  
> ' FORGE CODEX RC3.1 - Manual State, Lite History, and dashboard/button
> enablement  
>   
> Public Sub FORGE_CaptureManualState()  
> ' Captures current POAM analyst fields into tblManualState before
> query refresh.  
> Dim outWs As Worksheet, tbl As ListObject  
> Set outWs = EnsureSheet("Manual State")  
> Set tbl = EnsureTable(outWs, "tblManualState",  
> Array("FindingKey","EvidenceVariantKey","Status","Assigned To","Target
> Completion","Actual  
> Completion","Last Modified","Milestones and Updates","Admin Comments
> and Evidence"))  
> ' Implementation pattern: loop through Vulnerability POAM, Compliance
> POAM, Application POAM; upsert  
> by FindingKey+EvidenceVariantKey.  
> End Sub  
>   
> Public Sub FORGE_ReapplyManualState()  
> ' Reapplies captured values after refresh. Use only after queries
> complete.  
> ' Implementation pattern: read tblManualState into dictionary, loop
> through POAM tables, set analyst  
> fields.  
> End Sub  
>   
> Public Sub FORGE_AppendLiteHistory()  
> ' Appends post-refresh snapshot. Optional by logic; if Lite History
> tab is missing, recreate it.  
> Dim ws As Worksheet  
> Set ws = EnsureSheet("Lite History")  
> ' Append RunID, Timestamp, SourceTab, POAM ID, FindingKey,
> EvidenceVariantKey, Status, Severity, SLA  
> Status.  
> End Sub  
>   
> Public Sub FORGE_EnableDashboardButtons()  
> ' Adds macro-assisted buttons. PQ-only users can ignore this module.  
> AddButton "Source Pivot", "All Findings", "FORGE_View_All", 10, 10  
> AddButton "Source Pivot", "Vulnerabilities",
> "FORGE_View_Vulnerabilities", 110, 10  
> AddButton "Source Pivot", "Compliance", "FORGE_View_Compliance", 235,
> 10  
> AddButton "Source Pivot", "Application", "FORGE_View_Application",
> 350, 10  
> AddButton "Source Pivot", "PPSM", "FORGE_View_PPSM", 470, 10  
> AddButton "Source Pivot", "Needs Mapping", "FORGE_View_NeedsMapping",
> 560, 10  
> AddButton "Dashboard", "Refresh Core", "FORGE_Refresh_Core", 10, 10  
> AddButton "Dashboard", "Append History", "FORGE_AppendLiteHistory",
> 130, 10  
> AddButton "Dashboard", "Build eMASS Preview",
> "FORGE_Build_EMASS_Preview", 260, 10  
> End Sub  
>   
> Private Sub AddButton(sheetName As String, caption As String,
> macroName As String, leftPos As Double,  
> topPos As Double)  
> On Error Resume Next  
> Dim ws As Worksheet, shp As Shape  
> Set ws = EnsureSheet(sheetName)  
> Set shp = ws.Shapes.AddShape(msoShapeRoundedRectangle, leftPos,
> topPos, 105, 24)  
> shp.TextFrame.Characters.Text = caption  
> shp.Fill.ForeColor.RGB = RGB(31,78,121)  
> shp.TextFrame.Characters.Font.Color = vbWhite  
> shp.TextFrame.Characters.Font.Bold = True  
> shp.OnAction = macroName  
> End Sub  
>   
> Public Sub FORGE_View_All(): ApplySourcePivotFilter "": End Sub  
> Public Sub FORGE_View_Vulnerabilities(): ApplySourcePivotFilter
> "Vulnerability": End Sub  
> Public Sub FORGE_View_Compliance(): ApplySourcePivotFilter
> "Compliance": End Sub  
> Public Sub FORGE_View_Application(): ApplySourcePivotFilter
> "Application": End Sub  
> Public Sub FORGE_View_PPSM(): ApplySourcePivotFilter "PPSM": End Sub  
> Public Sub FORGE_View_NeedsMapping(): ApplySourcePivotFilter "Needs
> Mapping": End Sub  
>   
> Private Sub ApplySourcePivotFilter(viewText As String)  
> On Error GoTo Done  
> Dim lo As ListObject, idx As Long  
> Set lo = ThisWorkbook.Worksheets("Source Pivot").ListObjects(1)  
> idx = lo.ListColumns("ViewPreset").Index  
> If viewText = "" Then lo.AutoFilter.ShowAllData Else
> lo.Range.AutoFilter Field:=idx, Criteria1:="=\*"  
> & viewText & "\*"  
> Done:  
> End Sub  
>   
> Private Function EnsureSheet(name As String) As Worksheet  
> On Error Resume Next  
> Set EnsureSheet = ThisWorkbook.Worksheets(name)  
> If EnsureSheet Is Nothing Then Set EnsureSheet =  
> ThisWorkbook.Worksheets.Add(After:=ThisWorkbook.Worksheets(ThisWorkbook.Worksheets.Count)):  
> EnsureSheet.Name = name  
> End Function  
>   
> Private Function EnsureTable(ws As Worksheet, tableName As String,
> headers As Variant) As ListObject  
> On Error Resume Next  
> Set EnsureTable = ws.ListObjects(tableName)  
> If Not EnsureTable Is Nothing Then Exit Function  
> Dim i As Long  
> For i = LBound(headers) To UBound(headers): ws.Cells(1, i+1).Value =
> headers(i): Next i  
> Set EnsureTable = ws.ListObjects.Add(xlSrcRange,
> ws.Range(ws.Cells(1,1), ws.Cells(2,  
> UBound(headers)+1)), , xlYes)  
> EnsureTable.Name = tableName  
> End Function

### VBA: eMASS and Option C Macro-Only Scaffold

> Option Explicit  
> ' FORGE CODEX RC3.1 - eMASS Preview and Macro-Only alternative
> scaffold  
>   
> Public Sub FORGE_Build_EMASS_Preview()  
> ' On-demand only. This module should never block normal refresh or
> save.  
> Dim ws As Worksheet  
> Set ws = EnsureSheetLocal("eMASS Export")  
> ws.Cells.Clear  
> Dim headers As Variant  
> headers = Array("Ready for eMASS","eMASS Status","Vulnerability
> Description","Source Identifying  
> Vulnerability","Resources","Scheduled Completion Date","Completion
> Date","Milestone  
> Description","Mitigation","Comments","External UID","Source
> Tab","Source POAM ID")  
> Dim i As Long  
> For i = LBound(headers) To UBound(headers): ws.Cells(1, i+1).Value =
> headers(i): Next i  
> ' Loop visible rows from Vulnerability POAM, Compliance POAM,
> Application POAM and map values.  
> ' Required field checks should populate Ready for eMASS and Missing
> Field comments.  
> ws.ListObjects.Add xlSrcRange, ws.Range("A1").CurrentRegion, , xlYes  
> ws.ListObjects(1).Name = "tblEMASSExportPreview"  
> End Sub  
>   
> Public Sub FORGE_Copy_EMASS_Export_Range()  
> On Error GoTo Fail  
> ThisWorkbook.Worksheets("eMASS
> Export").ListObjects("tblEMASSExportPreview").Range.Copy  
> MsgBox "eMASS preview range copied. Paste values into the official
> eMASS template.", vbInformation  
> Exit Sub  
> Fail:  
> MsgBox "Build eMASS Preview first.", vbExclamation  
> End Sub  
>   
> Private Function EnsureSheetLocal(name As String) As Worksheet  
> On Error Resume Next  
> Set EnsureSheetLocal = ThisWorkbook.Worksheets(name)  
> If EnsureSheetLocal Is Nothing Then Set EnsureSheetLocal =  
> ThisWorkbook.Worksheets.Add(After:=ThisWorkbook.Worksheets(ThisWorkbook.Worksheets.Count)):  
> EnsureSheetLocal.Name = name  
> End Function  
>   
> ' Option C Macro-Only alternative scaffold. Use only when Power Query
> is blocked or rejected.  
> Public Sub FORGE_MacroOnly_BuildAll()  
> ' 1. Enumerate CSV/XLSX/XLSM files in ScanFolder.  
> ' 2. Read each file into Raw Source sheet.  
> ' 3. Normalize headers into Source Pivot.  
> ' 4. Build Vul, Compliance, Application, PPSM, Baseline, Dashboard.  
> ' 5. Apply visuals/dropdowns and append history.  
> MsgBox "Macro-only scaffold installed. Full parser implementation
> requires site-specific hardening.",  
> vbInformation  
> End Sub

### POWERSHELL: Optional No-Admin Helper

> \# FORGE CODEX RC3.1 - Optional no-admin PowerShell helper  
> \# This does not replace Power Query. It prepares a manifest and
> backup using PowerShell only.  
> param(  
> \[string\]\$ScanFolder = "C:\ACAS\Run01",  
> \[string\]\$OutFolder = "C:\ACAS\FORGE_Backups"  
> )  
> New-Item -ItemType Directory -Force -Path \$OutFolder \| Out-Null  
> \$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"  
> Get-ChildItem -Path \$ScanFolder -File -Include \*.csv,\*.xlsx,\*.xlsm
> \| Select-Object Name, Extension,  
> Length, LastWriteTime, FullName \|  
> Export-Csv -Path (Join-Path \$OutFolder
> "FORGE_FileManifest\_\$timestamp.csv") -NoTypeInformation  
> Compress-Archive -Path (Join-Path \$ScanFolder "\*") -DestinationPath
> (Join-Path \$OutFolder  
> "FORGE_ScanFolder_Backup\_\$timestamp.zip") -Force  
> Write-Host "FORGE manifest and backup complete: \$OutFolder"

### RC3.2 UPDATE: Pathway and AI Assist Notes

> FORGE implementation pathways are not the same as local workbook
> operating models.  
> Pathway 1 is the Local Excel Desktop Pathway. It supports four
> operating models:  
> A Power Query Only baseline (.xlsx, no admin, no macros, no Python)  
> B1 Power Query primary with macro assist (.xlsm)  
> B2 Macro-led workflow with Power Query staging (.xlsm)  
> C Macro-only alternative (.xlsm)  
> PowerShell is an enablement layer that can support A, B1/B2, or C. It
> is not a pathway.  
> Python is optional enablement only where available. It is not assumed
> for production.  
>   
> Future FORGE AI Assist is a cross-cutting future solution component.
> It does not replace FORGE source  
> tables,  
> manual approval, or AO evidence. It will support schema mapping,
> remediation intelligence, eMASS  
> narrative assist,  
> dashboard explanation, offline advisory summarization, and validation
> review.

### FUTURE WATCHER PSEUDOCODE: Remediation Watcher

> For each open finding where Remediation Steps are blank, unknown, or
> no vendor fix:  
> Build lookup key from CVE, Plugin ID, package/component, scanner,
> platform, and source identifiers.  
> Check configured local cache and approved offline advisory files.  
> If online lookup is approved, check configured vendor/Tenable/Red
> Hat/NVD sources.  
> If remediation is found:  
> Populate Remediation Steps.  
> Add exclamation marker to remediation cell.  
> Write update note to Lite History or Remediation Watch Log.  
> Else:  
> Leave existing remediation value unchanged.

### VBA: Dashboard Enablement Macro Sketch

> Sub FORGE_UpdateDashboards()  
> 'Macro-assisted dashboard update. Does not change finding logic.  
> 'Expected dashboards: Executive Dashboard, Assurance Dashboard, eMASS
> Readiness, PPSM Summary,  
> Application Risk.  
> Application.ScreenUpdating = False  
> On Error GoTo CleanFail  
> Call FORGE_ApplyVisualStandards  
> Call FORGE_RefreshDashboardStamps  
> Call FORGE_UpdateDashboardSlicers  
> Call FORGE_RebuildEmassPreview  
> CleanExit:  
> Application.ScreenUpdating = True  
> Exit Sub  
> CleanFail:  
> MsgBox "Dashboard update stopped: " & Err.Description, vbExclamation,
> "FORGE Dashboard"  
> Resume CleanExit  
> End Sub  
>   
> Sub FORGE_RefreshDashboardStamps()  
> 'Update visible Last Refresh / Run ID / Source Folder stamps where
> named ranges exist.  
> On Error Resume Next  
> Range("FORGE_LastRefresh").Value = Now  
> Range("FORGE_RuntimeMode").Value = "Power Query + Macro-Assisted
> Workflow"  
> Range("FORGE_CodeVersion").Value = "V22.2 RC3.2"  
> On Error GoTo 0  
> End Sub
