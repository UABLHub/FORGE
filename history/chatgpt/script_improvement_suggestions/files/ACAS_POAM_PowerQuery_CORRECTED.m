// ============================================================================
// ACAS POA&M - CORRECTED consolidated Power Query (M) - v17.1
// One-paste install: Data > Get Data > Blank Query > Advanced Editor is per-query;
// to load ALL at once use Home > Advanced Editor on a query named "Section1"
// is NOT how Excel works - instead create the 6 queries below (names matter) OR
// use the seed-and-swap baker to embed this whole script.
//
// WHAT THIS FIXES vs the shipped .pq set:
//  * qry_RawScans took columns from the FIRST file only -> here Table.Combine
//    unions all per-file schemas (mixed vuln/compliance folders no longer break).
//  * qry_NormalizedFindings only added SourceType -> here it ALSO extracts
//    CAT (via "CAT #"), CCI, STIG-ID, Rule-ID, Vuln-ID, Result, Platform, Host,
//    IP, FirstObserved, Severity, and builds the FindingKey.
//  * FindingKey now MATCHES the Python exactly:
//       VUL|<Platform>|<Plugin>|<CVE or PluginName>
//       COMP|<Platform>|<STIG-ID>|<Rule-ID>|<CAT>
//    (shipped M used no platform for vuln, and the ENTIRE Cross References blob
//     for compliance -> unstable keys that never reconcile with Python.)
//  * Compliance POA&M inclusion filter added (keep FAILED/MANUAL only), matching
//    the Python and the DoD rule. Shipped qry_AllCompliance kept PASSED too.
//  * DueDate = earliest FirstObserved + SLA, and SLAStatus bands, computed in M
//    (shipped M computed neither).
// ============================================================================

section Section1;

// ---- helpers -------------------------------------------------------------
shared fnSlaDays = (severity as nullable text, cat as nullable text) as nullable number =>
    if cat <> null and cat <> "" then
        (if cat = "CAT I" then 30 else if cat = "CAT II" then 90 else if cat = "CAT III" then 180 else null)
    else
        (let s = Text.Proper(severity ?? "") in
         if s = "Critical" or s = "High" then 21 else if s = "Medium" then 45
         else if s = "Low" or s = "Info" then 180 else null);

shared fnPlatform = (fileName as nullable text) as text =>
    let n = Text.Lower(fileName ?? "") in
    if Text.Contains(n,"rhel") or Text.Contains(n,"linux") then "RHEL"
    else if Text.Contains(n,"win") then "Windows"
    else if Text.Contains(n,"db") or Text.Contains(n,"database") or Text.Contains(n,"sql") or Text.Contains(n,"oracle") then "Database"
    else if Text.Contains(n,"container") or Text.Contains(n,"registry") then "Container"
    else if Text.Contains(n,"app") then "Application"
    else if Text.Contains(n,"network") or Text.Contains(n,"cisco") then "Network"
    else "Other";

shared fnToken = (crBlob as nullable text, marker as text) as text =>
    // robust token extraction from the Cross References blob, e.g. "STIG-ID #WN22-00-000070,"
    let cr = (crBlob ?? "") & ",",
        raw = Text.BetweenDelimiters(cr, marker, ",")
    in Text.Trim(raw);

shared fnDate = (v as any) as nullable date =>
    let s = Text.From(v) in
    if s = "" then null else
    try Date.From(s) otherwise (try Date.FromText(s) otherwise (try DateTime.Date(DateTime.FromText(s)) otherwise null));

// ---- 1. configuration ----------------------------------------------------
shared qry_Config = let
    Source = Excel.CurrentWorkbook(){[Name="tblConfiguration"]}[Content],
    Typed  = Table.TransformColumnTypes(Source,{{"Setting", type text},{"Value", type text}})
in Typed;

// ---- 2. raw scans (schema-safe union across all CSVs) --------------------
shared qry_RawScans = let
    ScanFolder = qry_Config{[Setting="ScanFolder"]}[Value],
    Files = Table.SelectRows(Folder.Files(ScanFolder), each Text.Lower([Extension]) = ".csv"),
    WithTables = Table.AddColumn(Files, "T", each
        let promoted = Table.PromoteHeaders(
                Csv.Document([Content],[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                [PromoteAllScalars=true]),
            named = [FileName = [Name]]
        in Table.AddColumn(promoted, "SourceFile", each named[FileName], type text)),
    Combined = Table.Combine(WithTables[T])   // unions differing columns -> nulls
in Combined;

// ---- 3. normalize + classify + extract + key -----------------------------
shared qry_NormalizedFindings = let
    Source = qry_RawScans,
    Add = Table.AddColumn(Source, "N", each
        let
            cr   = Text.From(Record.FieldOrDefault(_, "Cross References", "")),
            typ  = Text.Lower(Text.From(Record.FieldOrDefault(_, "Type", ""))),
            cve  = Text.Upper(Text.From(Record.FieldOrDefault(_, "CVE", Record.FieldOrDefault(_, "CVEs","")))),
            pout = Text.From(Record.FieldOrDefault(_, "Plugin Output", Record.FieldOrDefault(_,"Output",""))),
            sev0 = Text.From(Record.FieldOrDefault(_, "Severity", Record.FieldOrDefault(_,"Risk",""))),
            plugin = Text.From(Record.FieldOrDefault(_, "Plugin", Record.FieldOrDefault(_,"Plugin ID",""))),
            pname  = Text.From(Record.FieldOrDefault(_, "Plugin Name", Record.FieldOrDefault(_,"Name",""))),
            host   = Text.From(Record.FieldOrDefault(_, "Host", Record.FieldOrDefault(_,"Host ID",Record.FieldOrDefault(_,"NetBIOS Name","")))),
            ip     = Text.From(Record.FieldOrDefault(_, "IP Address", Record.FieldOrDefault(_,"IP",""))),
            plat   = fnPlatform(Record.FieldOrDefault(_, "SourceFile","")),
            first  = fnDate(Record.FieldOrDefault(_, "First Discovered", Record.FieldOrDefault(_,"First Seen",""))),
            isComp = Text.Contains(cr,"CAT #") or Text.Contains(cr,"STIG-ID") or Text.Contains(cr,"Rule-ID") or Text.Contains(cr,"Vuln-ID") or typ = "compliance",
            isVuln = (not isComp) and (Text.Contains(cve,"CVE-") or typ = "active" or typ = "passive" or typ = "agent"),
            srcType = if isComp then "Compliance" else if isVuln then "Vulnerability" else "Needs Review",
            catTok = fnToken(cr,"CAT #"),
            cat    = if catTok <> "" then "CAT " & catTok else "",
            stig   = fnToken(cr,"STIG-ID #"),
            rule   = fnToken(cr,"Rule-ID #"),
            vid    = fnToken(cr,"Vuln-ID #"),
            cci    = fnToken(cr,"CCI #"),
            result = if Text.Contains(Text.Upper(pout),"RESULT: FAILED") then "FAILED"
                     else if Text.Contains(Text.Upper(pout),"RESULT: WARNING") then "MANUAL"
                     else if Text.Contains(Text.Upper(pout),"RESULT: PASSED") then "PASSED"
                     else if Text.Lower(sev0)="high" then "FAILED"
                     else if Text.Lower(sev0)="medium" then "MANUAL"
                     else if Text.Lower(sev0)="low" then "PASSED" else "UNKNOWN",
            fk = if srcType="Compliance" then "COMP|" & plat & "|" & stig & "|" & rule & "|" & cat
                 else if srcType="Vulnerability" then "VUL|" & plat & "|" & plugin & "|" & (if cve<>"" then cve else pname)
                 else ""
        in [SourceType=srcType, Platform=plat, Plugin=plugin, PluginName=pname, CVE=cve,
            Severity=(if sev0="" then "Info" else sev0), CAT=cat, STIGID=stig, RuleID=rule, VulnID=vid, CCI=cci,
            Result=result, Host=host, IP=ip, FirstObserved=first, FindingKey=fk]),
    Expanded = Table.ExpandRecordColumn(Add, "N",
        {"SourceType","Platform","Plugin","PluginName","CVE","Severity","CAT","STIGID","RuleID","VulnID","CCI","Result","Host","IP","FirstObserved","FindingKey"})
in Expanded;

// ---- 4. grouped vulnerabilities (one row per FindingKey) -----------------
shared qry_AllVulnerabilities = let
    Source = Table.SelectRows(qry_NormalizedFindings, each [SourceType]="Vulnerability"),
    Grouped = Table.Group(Source, {"FindingKey"}, {
        {"Platform", each List.First([Platform]), type text},
        {"Plugin ID", each List.First([Plugin]), type text},
        {"CVE", each List.First([CVE]), type text},
        {"Synopsis", each List.First([PluginName]), type text},
        {"Severity", each List.First([Severity]), type text},
        {"Distinct Host Count", each List.Count(List.Distinct(List.RemoveItems([Host],{""}))), Int64.Type},
        {"Distinct IP Count", each List.Count(List.Distinct(List.RemoveItems([IP],{""}))), Int64.Type},
        {"Hosts", each Text.Combine(List.Distinct(List.RemoveItems([Host],{""})), ", "), type text},
        {"IPs", each Text.Combine(List.Distinct(List.RemoveItems([IP],{""})), ", "), type text},
        {"EarliestFirstObserved", each List.Min(List.RemoveNulls([FirstObserved])), type date}
    }),
    WithDue = Table.AddColumn(Grouped, "DueDate", each
        let d = fnSlaDays([Severity], null) in if d=null or [EarliestFirstObserved]=null then null else Date.AddDays([EarliestFirstObserved], d), type date),
    WithSla = Table.AddColumn(WithDue, "SLAStatus", each
        if [DueDate]=null then "No Due Date"
        else let r = Duration.Days([DueDate] - Date.From(DateTime.LocalNow())) in
             if r<0 then "OVERDUE" else if r<=5 then "Due Soon" else if r<=15 then "Near Due" else "On Track", type text)
in WithSla;

// ---- 5. grouped compliance (POA&M inclusion: FAILED/MANUAL only) ---------
shared qry_AllCompliance = let
    Source = Table.SelectRows(qry_NormalizedFindings, each [SourceType]="Compliance" and ([Result]="FAILED" or [Result]="MANUAL")),
    Grouped = Table.Group(Source, {"FindingKey"}, {
        {"Platform", each List.First([Platform]), type text},
        {"Plugin ID", each List.First([Plugin]), type text},
        {"STIGID", each List.First([STIGID]), type text},
        {"RuleID", each List.First([RuleID]), type text},
        {"CCI", each List.First([CCI]), type text},
        {"CAT", each List.First([CAT]), type text},
        {"Synopsis", each List.First([PluginName]), type text},
        {"Severity", each List.First([Severity]), type text},
        {"Distinct Host Count", each List.Count(List.Distinct(List.RemoveItems([Host],{""}))), Int64.Type},
        {"Distinct IP Count", each List.Count(List.Distinct(List.RemoveItems([IP],{""}))), Int64.Type},
        {"Hosts", each Text.Combine(List.Distinct(List.RemoveItems([Host],{""})), ", "), type text},
        {"IPs", each Text.Combine(List.Distinct(List.RemoveItems([IP],{""})), ", "), type text},
        {"EarliestFirstObserved", each List.Min(List.RemoveNulls([FirstObserved])), type date}
    }),
    WithDue = Table.AddColumn(Grouped, "DueDate", each
        let d = fnSlaDays(null, [CAT]) in if d=null or [EarliestFirstObserved]=null then null else Date.AddDays([EarliestFirstObserved], d), type date),
    WithSla = Table.AddColumn(WithDue, "SLAStatus", each
        if [DueDate]=null then "No Due Date"
        else let r = Duration.Days([DueDate] - Date.From(DateTime.LocalNow())) in
             if r<0 then "OVERDUE" else if r<=5 then "Due Soon" else if r<=15 then "Near Due" else "On Track", type text)
in WithSla;

// ---- 6. executive summary metrics ----------------------------------------
shared qry_ExecutiveSummary = let
    V = qry_AllVulnerabilities, C = qry_AllCompliance,
    Overdue = Table.RowCount(Table.SelectRows(V, each [SLAStatus]="OVERDUE")) + Table.RowCount(Table.SelectRows(C, each [SLAStatus]="OVERDUE")),
    Output = #table({"Metric","Value"},{
        {"Vulnerability POAM Rows", Table.RowCount(V)},
        {"Compliance POAM Rows", Table.RowCount(C)},
        {"Total POAM Work Items", Table.RowCount(V)+Table.RowCount(C)},
        {"OVERDUE Work Items", Overdue}
    })
in Output;
