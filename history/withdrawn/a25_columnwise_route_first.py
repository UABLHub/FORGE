"""A25 — column-oriented / route-first M normalization; A25C rule semantics unchanged.

Schema resolution is once per evaluation, exact-case and first nonblank per row.
Raw columns are injectively mapped into a reserved namespace, retaining original
schema ordering for dynamic remediation and diagnostic text fallbacks. The route
phase omits keys, CAT, remediation and scanner validation; kept rows alone are
enriched. The full diagnostic query remains available, connection-only.
No Python business-rule changes, no changes to grouping or ID ordering.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

def sub(old, new, count=1):
    global s
    if s.count(old) != count:
        raise SystemExit(f"anchor count {s.count(old)} != {count}: {old[:100]!r}")
    s = s.replace(old, new)

sub('    """Repair the RC6 NormalizedSource separator defect and gate known PQ damage.\n\n    RC6 emitted the end of the nested Make function as a record followed immediately\n    by the top-level Normalized binding. M requires a comma between those bindings.\n    Without it, qry_RawSource can load while qry_NormalizedSource and every dependent\n    POAM query fail through Excel COM with generic 0x800A03EC errors.\n    """\n    out = dict(queries)\n    name = \'qry_NormalizedSource\'\n    formula = out.get(name, \'\')\n    marker = \'\\n    Normalized = Table.FromRecords\'\n    pos = formula.find(marker)\n    if pos < 0:\n        raise RuntimeError(\'FORGE PQ static gate: qry_NormalizedSource final Normalized binding was not found.\')\n    prefix = formula[:pos]\n    last_non_ws = len(prefix) - 1\n    while last_non_ws >= 0 and prefix[last_non_ws].isspace():\n        last_non_ws -= 1\n    if last_non_ws < 0 or prefix[last_non_ws] != \']\':\n        raise RuntimeError(\'FORGE PQ static gate: qry_NormalizedSource Make function does not end with the expected record expression.\')\n    if last_non_ws + 1 >= len(prefix) or prefix[last_non_ws + 1:last_non_ws + 2] != \',\':\n        formula = prefix[:last_non_ws + 1] + \',\' + prefix[last_non_ws + 1:] + formula[pos:]\n    out[name] = formula\n\n',
    '    """Validate final A25 formulas and required inventory before Excel COM."""\n    out = dict(queries)\n\n')

sub("        'fxNormalizeCAT', 'fxNormalizeStatus', 'fxInferRemediation'\n",
    "        'fxNormalizeCAT', 'fxNormalizeStatus', 'fxInferRemediation', 'fxA25NormalizeRows'\n")

sub("    repaired = out[name]\n    if ']\\n    Normalized = Table.FromRecords' in repaired:\n        defects.append('qry_NormalizedSource: missing comma before top-level Normalized binding')\n    if '],\\n    Normalized = Table.FromRecords' not in repaired:\n        defects.append('qry_NormalizedSource: repaired Make/Normalized separator not present')\n",
    "    normalizer = out.get('fxA25NormalizeRows', '')\n    if any(token in normalizer for token in ('Table.ToRecords', 'Table.FromRecords', 'Record.Field(', 'fxFirstField(', 'fxRecordFieldOrDefault(')):\n        defects.append('fxA25NormalizeRows: per-record lookup or reconstruction reintroduced')\n    if not all(token in normalizer for token in ('Classified = List.Accumulate(RouteSteps', 'Kept = if wantedRoute', 'Enriched = List.Accumulate')):\n        defects.append('fxA25NormalizeRows: missing column-wise route-first phases')\n")

sub('    return _repair_and_validate_pq_formulas(out)',
    r"""    # A25 preserves all diagnostic columns, but loads only per-route dependencies.
    # The former M Make/record loop is superseded in final formulas, not executed.
    a25_normalizer = r'''(Src as table, wantedRoute as nullable text, openOnly as logical) as table =>
let
    RawNames = Table.ColumnNames(Src),
    RawMappedNames = List.Transform(RawNames, each "A25raw:" & _),
    KnownNames = {"A25raw:CAT","A25raw:STIG Severity","A25raw:CAT Level","A25raw:CAT Category","A25raw:Category","A25raw:Category Code","A25raw:Severity Category","A25raw:Vulnerability Category","A25raw:Risk Category","A25raw:Classification","A25raw:Cross References","A25raw:CrossReferences","A25raw:References","A25raw:Reference","A25raw:CCI Reference","A25raw:Security Control","A25raw:Rule Reference","A25raw:STIG Reference","A25raw:Plugin Output","A25raw:Plugin Text","A25raw:Evidence","A25raw:Output","A25raw:Finding Details","A25raw:Actual Value","A25raw:Description","A25raw:Check Text","A25raw:Rule Description","A25raw:Synopsis","A25raw:Plugin Name","A25raw:Rule Title","A25raw:STIG Rule Title","A25raw:Requirement","A25raw:Fixed in","A25raw:Fixed In","A25raw:Fixed Version","A25raw:Fixed Versions","A25raw:Fixed Version(s)","A25raw:Patched Version","A25raw:Expected Version","A25raw:Minimum Version","A25raw:Required Version","A25raw:Target Version","A25raw:Resolved Version","A25raw:Secure Version","A25raw:Upgrade Version","A25raw:Ref","A25raw:Details","A25raw:Vendor Advisory","A25raw:Compliance Result","A25raw:XCCDF Result","A25raw:Fix Text","A25raw:STIG Fix Text","A25raw:STIG ID","A25raw:CCI","A25raw:CCI ID","A25raw:Rule ID","A25raw:Project","A25raw:Project Name","A25raw:Repository","A25raw:Repo","A25raw:Application URL","A25raw:Code Location","A25raw:CWE","A25raw:Endpoint","A25raw:Line Number","A25raw:Source Family","A25raw:SourceFamily","A25raw:Scan Family","A25raw:SourceFile","A25raw:SourcePath","A25raw:Scanner","A25raw:Scanner Name","A25raw:Tool","A25raw:Product","A25raw:Scan Type","A25raw:ScanType","A25raw:Type","A25raw:Report Type","A25raw:Policy","A25raw:Policy Name","A25raw:Profile","A25raw:Benchmark","A25raw:Family","A25raw:Plugin Family","A25raw:Control Reference","A25raw:Control ID","A25raw:Control Number","A25raw:Requirement ID","A25raw:Check ID","A25raw:Plugin ID","A25raw:Plugin","A25raw:Plugin_ID","A25raw:PluginID","A25raw:Nessus Plugin ID","A25raw:ACAS Plugin ID","A25raw:CVE","A25raw:CVE ID","A25raw:Risk Factor","A25raw:Risk","A25raw:Severity","A25raw:Solution","A25raw:Steps to Remediate","A25raw:Name","A25raw:RemediationSteps","A25raw:Remediation Steps","A25raw:Remediation","A25raw:Recommendation","A25raw:Recommended Remediation","A25raw:Recommended Fix","A25raw:Fix Recommendation","A25raw:Remediation Guidance","A25raw:Resolution","A25raw:Corrective Action","A25raw:Action Required","A25raw:Workaround","A25raw:Fix","A25raw:Vendor Solution","A25raw:Mitigation","A25raw:Mitigation Steps","A25raw:Required Action","A25raw:CVE_ID","A25raw:Title","A25raw:Finding ID","A25raw:Vuln ID","A25raw:Rule_ID","A25raw:Stigid","A25raw:Vuln_ID","A25raw:Tenable Plugin ID","A25raw:QID","A25raw:Scanner Finding ID","A25raw:Vulnerability Id","A25raw:Vulnerability ID","A25raw:Issue ID","A25raw:Rule Key","A25raw:Alert ID","A25raw:Result ID","A25raw:Control Title","A25raw:Check Title","A25raw:Host","A25raw:Hostname","A25raw:DNS Name","A25raw:Asset","A25raw:NetBIOS Name","A25raw:IP","A25raw:IP Address","A25raw:Host IP","A25raw:IPv4","A25raw:Port","A25raw:Port Number","A25raw:Port_Number","A25raw:Protocol","A25raw:Transport","A25raw:Transport Protocol","A25raw:Status","A25raw:Result","A25raw:State","A25raw:Justification","A25raw:Exception","A25raw:Risk Acceptance","A25raw:CVSS","A25raw:CVSS Score","A25raw:Exploit Available","A25raw:Vulnerable package","A25raw:Vulnerable Package","A25raw:Package","A25raw:Package Name","A25raw:Affected Package","A25raw:Fix available","A25raw:Fix Available","A25raw:Exploit available","A25raw:First Observed","A25raw:First Seen","A25raw:First Discovered","A25raw:Published","A25raw:Scan Date","A25raw:Date","A25raw:Application","A25raw:App Name","A25raw:Application Name","A25raw:Technology","A25raw:Database","A25raw:Database Name","A25raw:DB Name","A25raw:DBMS","A25raw:Database Engine","A25raw:DB Engine","A25raw:Database Instance","A25raw:DB Instance","A25raw:Schema","A25raw:SID","A25raw:Service Name","A25raw:Catalog","A25raw:Instance","A25raw:Instance Name","A25raw:Server Instance","A25raw:SourceRow","A25raw:AssignedTo","A25raw:Assigned To","A25raw:Owner","A25raw:Milestones and Updates","A25raw:Milestones","A25raw:Updates","A25raw:TargetCompletion","A25raw:Target Completion","A25raw:Planned Completion Date","A25raw:ActualCompletionDate","A25raw:Actual Completion Date","A25raw:Admin Comments/Evidence","A25raw:Comments"},
    Mapped = Table.TransformColumnNames(Src, each "A25raw:" & _, [Comparer=Comparer.Ordinal]),
    Prepared = Table.SelectColumns(Mapped, List.Union({RawMappedNames, KnownNames}), MissingField.UseNull),
    Active = (names as list) as list => List.Buffer(List.Select(List.Positions(names), each List.Contains(RawNames,names{_},Comparer.Ordinal))),
    Active_alias1 = Active({"Compliance Result","XCCDF Result"}),
    Active_alias2 = Active({"Rule Title","STIG Rule Title"}),
    Active_alias3 = Active({"Check Text"}),
    Active_alias4 = Active({"Fix Text","STIG Fix Text"}),
    Active_alias5 = Active({"STIG ID"}),
    Active_alias6 = Active({"CCI","CCI ID"}),
    Active_alias7 = Active({"Rule ID"}),
    Active_alias8 = Active({"Project","Project Name"}),
    Active_alias9 = Active({"Repository","Repo"}),
    Active_alias10 = Active({"Application URL"}),
    Active_alias11 = Active({"Code Location"}),
    Active_alias12 = Active({"CWE"}),
    Active_alias13 = Active({"Endpoint"}),
    Active_alias14 = Active({"Line Number"}),
    Active_alias15 = Active({"Source Family","SourceFamily","Scan Family"}),
    Active_alias16 = Active({"SourceFile"}),
    Active_alias17 = Active({"SourcePath"}),
    Active_alias18 = Active({"Scanner","Scanner Name","Tool","Product"}),
    Active_alias19 = Active({"Scan Type","ScanType","Type","Report Type"}),
    Active_alias20 = Active({"Policy","Policy Name","Profile","Benchmark"}),
    Active_alias21 = Active({"Family","Plugin Family"}),
    Active_alias22 = Active({"Control Reference","Rule ID","STIG ID","CCI","CCI ID","Control ID","Control Number","Requirement ID","Check ID"}),
    Active_alias23 = Active({"Plugin ID","Plugin","Plugin_ID","PluginID","Nessus Plugin ID","ACAS Plugin ID"}),
    Active_alias24 = Active({"CVE","CVE ID","Plugin Output","Risk Factor","Risk","Severity","Solution","Steps to Remediate"}),
    Active_alias25 = Active({"Cross References","CrossReferences","CCI Reference","References","Ref","Security Control"}),
    Active_alias26 = Active({"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value"}),
    Active_alias27 = Active({"Synopsis","Plugin Name","Name","Description","Check Text"}),
    Active_alias28 = Active({"RemediationSteps","Remediation Steps","Steps to Remediate","Remediation","Solution","Recommendation","Recommended Remediation","Recommended Fix","Fix Recommendation","Remediation Guidance","Resolution","Corrective Action","Action Required","Workaround","Fix Text","STIG Fix Text","Fix","Vendor Solution","Mitigation","Mitigation Steps","Required Action"}),
    Active_alias29 = Active({"CVE","CVE ID","CVE_ID"}),
    Active_alias30 = Active({"Name","Title","Finding ID","Cross References"}),
    Active_alias31 = Active({"Description","Plugin Output"}),
    Active_alias32 = Active({"Control Reference","Rule ID","STIG ID","CCI","CCI ID","Control ID","Control Number","Vuln ID","Requirement ID","Check ID","Rule_ID","Stigid","Vuln_ID"}),
    Active_alias33 = Active({"Plugin ID","Plugin","Plugin_ID","PluginID","ACAS Plugin ID","Nessus Plugin ID","Tenable Plugin ID","QID","Scanner Finding ID"}),
    Active_alias34 = Active({"Vulnerability Id","Vulnerability ID","Issue ID","Finding ID","Scanner Finding ID","Rule Key","Alert ID","Result ID"}),
    Active_alias35 = Active({"Rule Title","STIG Rule Title","Control Title","Check Title","Requirement","Plugin Name","Synopsis","Name","Title"}),
    Active_alias36 = Active({"Synopsis","Plugin Name","Description","Finding Details","Title","Name"}),
    Active_alias37 = Active({"Description","Finding Details"}),
    Active_alias38 = Active({"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Details"}),
    Active_alias39 = Active({"Host","Hostname","DNS Name","Asset","NetBIOS Name"}),
    Active_alias40 = Active({"IP","IP Address","Host IP","IPv4"}),
    Active_alias41 = Active({"Port","Port Number","Port_Number"}),
    Active_alias42 = Active({"Protocol","Transport","Transport Protocol"}),
    Active_alias43 = Active({"Severity","Risk","Risk Factor"}),
    Active_alias44 = Active({"CAT","Category","Severity Category"}),
    Active_alias45 = Active({"Cross References","CrossReferences","References","Reference","STIG Reference"}),
    Active_alias46 = Active({"Status","Compliance Result","Result","State"}),
    Active_alias47 = Active({"Justification","Exception","Risk Acceptance"}),
    Active_alias48 = Active({"Risk","Risk Factor","CVSS","CVSS Score","Exploit Available"}),
    Active_alias49 = Active({"Compliance Result","XCCDF Result","Result"}),
    Active_alias50 = Active({"Vulnerable package","Vulnerable Package","Package","Package Name","Affected Package"}),
    Active_alias51 = Active({"Fixed in","Fixed In","Fix available","Fix Available","Exploit available","Exploit Available"}),
    Active_alias52 = Active({"Plugin Text","Plugin Output"}),
    Active_alias53 = Active({"First Observed","First Seen","First Discovered","Published","Scan Date","Date"}),
    Active_alias54 = Active({"Application","App Name","Application Name","Application URL"}),
    Active_alias55 = Active({"Product","Package","Package Name","Technology"}),
    Active_alias56 = Active({"Database","Database Name","DB Name","DBMS","Database Engine","DB Engine","Database Instance","DB Instance","Schema","SID","Service Name"}),
    Active_alias57 = Active({"SourceFile","Scan Type","Type"}),
    Active_alias58 = Active({"Database Name","DB Name","Database","Schema","Catalog","SID"}),
    Active_alias59 = Active({"Database Instance","DB Instance","Instance","Instance Name","Server Instance","Service Name"}),
    Active_alias60 = Active({"SourceRow"}),
    Active_alias61 = Active({"AssignedTo","Assigned To","Owner"}),
    Active_alias62 = Active({"Milestones and Updates","Milestones","Updates"}),
    Active_alias63 = Active({"TargetCompletion","Target Completion","Planned Completion Date"}),
    Active_alias64 = Active({"ActualCompletionDate","Actual Completion Date"}),
    Active_alias65 = Active({"Admin Comments/Evidence","Comments","Evidence"}),
    First = (values as list, positions as list) as text => let
        limit = List.Count(positions),
        Go = (idx as number) as text => if idx >= limit then "" else
            let v = fxSafeText(try values{positions{idx}} otherwise null) in if v <> "" then v else @Go(idx+1)
        in Go(0),
    ControlFromValues = (rawControl as any, cross as text, evidence as text, title as text) as text =>
        let direct = fxValidControlReference(rawControl)
        in if direct <> "" then direct else fxValidControlReference(Text.Combine({cross,evidence,title}, " ")),
    RouteSteps = {
        {"A25calc:alias1", each First({[#"A25raw:Compliance Result"],[#"A25raw:XCCDF Result"]}, Active_alias1), type text},
        {"A25calc:alias2", each First({[#"A25raw:Rule Title"],[#"A25raw:STIG Rule Title"]}, Active_alias2), type text},
        {"A25calc:alias3", each First({[#"A25raw:Check Text"]}, Active_alias3), type text},
        {"A25calc:alias4", each First({[#"A25raw:Fix Text"],[#"A25raw:STIG Fix Text"]}, Active_alias4), type text},
        {"A25calc:alias5", each First({[#"A25raw:STIG ID"]}, Active_alias5), type text},
        {"A25calc:alias6", each First({[#"A25raw:CCI"],[#"A25raw:CCI ID"]}, Active_alias6), type text},
        {"A25calc:alias7", each First({[#"A25raw:Rule ID"]}, Active_alias7), type text},
        {"A25calc:alias8", each First({[#"A25raw:Project"],[#"A25raw:Project Name"]}, Active_alias8), type text},
        {"A25calc:alias9", each First({[#"A25raw:Repository"],[#"A25raw:Repo"]}, Active_alias9), type text},
        {"A25calc:alias10", each First({[#"A25raw:Application URL"]}, Active_alias10), type text},
        {"A25calc:alias11", each First({[#"A25raw:Code Location"]}, Active_alias11), type text},
        {"A25calc:alias12", each First({[#"A25raw:CWE"]}, Active_alias12), type text},
        {"A25calc:alias13", each First({[#"A25raw:Endpoint"]}, Active_alias13), type text},
        {"A25calc:alias14", each First({[#"A25raw:Line Number"]}, Active_alias14), type text},
        {"A25calc:alias15", each First({[#"A25raw:Source Family"],[#"A25raw:SourceFamily"],[#"A25raw:Scan Family"]}, Active_alias15), type text},
        {"A25calc:alias16", each First({[#"A25raw:SourceFile"]}, Active_alias16), type text},
        {"A25calc:alias17", each First({[#"A25raw:SourcePath"]}, Active_alias17), type text},
        {"A25calc:alias18", each First({[#"A25raw:Scanner"],[#"A25raw:Scanner Name"],[#"A25raw:Tool"],[#"A25raw:Product"]}, Active_alias18), type text},
        {"A25calc:alias19", each First({[#"A25raw:Scan Type"],[#"A25raw:ScanType"],[#"A25raw:Type"],[#"A25raw:Report Type"]}, Active_alias19), type text},
        {"A25calc:alias20", each First({[#"A25raw:Policy"],[#"A25raw:Policy Name"],[#"A25raw:Profile"],[#"A25raw:Benchmark"]}, Active_alias20), type text},
        {"A25calc:alias21", each First({[#"A25raw:Family"],[#"A25raw:Plugin Family"]}, Active_alias21), type text},
        {"A25calc:alias22", each First({[#"A25raw:Control Reference"],[#"A25raw:Rule ID"],[#"A25raw:STIG ID"],[#"A25raw:CCI"],[#"A25raw:CCI ID"],[#"A25raw:Control ID"],[#"A25raw:Control Number"],[#"A25raw:Requirement ID"],[#"A25raw:Check ID"]}, Active_alias22), type text},
        {"A25calc:alias23", each First({[#"A25raw:Plugin ID"],[#"A25raw:Plugin"],[#"A25raw:Plugin_ID"],[#"A25raw:PluginID"],[#"A25raw:Nessus Plugin ID"],[#"A25raw:ACAS Plugin ID"]}, Active_alias23), type text},
        {"A25calc:alias24", each First({[#"A25raw:CVE"],[#"A25raw:CVE ID"],[#"A25raw:Plugin Output"],[#"A25raw:Risk Factor"],[#"A25raw:Risk"],[#"A25raw:Severity"],[#"A25raw:Solution"],[#"A25raw:Steps to Remediate"]}, Active_alias24), type text},
        {"A25calc:alias25", each First({[#"A25raw:Cross References"],[#"A25raw:CrossReferences"],[#"A25raw:CCI Reference"],[#"A25raw:References"],[#"A25raw:Ref"],[#"A25raw:Security Control"]}, Active_alias25), type text},
        {"A25calc:alias26", each First({[#"A25raw:Plugin Output"],[#"A25raw:Plugin Text"],[#"A25raw:Evidence"],[#"A25raw:Output"],[#"A25raw:Finding Details"],[#"A25raw:Actual Value"]}, Active_alias26), type text},
        {"A25calc:alias27", each First({[#"A25raw:Synopsis"],[#"A25raw:Plugin Name"],[#"A25raw:Name"],[#"A25raw:Description"],[#"A25raw:Check Text"]}, Active_alias27), type text},
        {"A25calc:alias29", each First({[#"A25raw:CVE"],[#"A25raw:CVE ID"],[#"A25raw:CVE_ID"]}, Active_alias29), type text},
        {"A25calc:alias30", each First({[#"A25raw:Name"],[#"A25raw:Title"],[#"A25raw:Finding ID"],[#"A25raw:Cross References"]}, Active_alias30), type text},
        {"A25calc:alias31", each First({[#"A25raw:Description"],[#"A25raw:Plugin Output"]}, Active_alias31), type text},
        {"A25calc:alias32", each First({[#"A25raw:Control Reference"],[#"A25raw:Rule ID"],[#"A25raw:STIG ID"],[#"A25raw:CCI"],[#"A25raw:CCI ID"],[#"A25raw:Control ID"],[#"A25raw:Control Number"],[#"A25raw:Vuln ID"],[#"A25raw:Requirement ID"],[#"A25raw:Check ID"],[#"A25raw:Rule_ID"],[#"A25raw:Stigid"],[#"A25raw:Vuln_ID"]}, Active_alias32), type text},
        {"A25calc:alias33", each First({[#"A25raw:Plugin ID"],[#"A25raw:Plugin"],[#"A25raw:Plugin_ID"],[#"A25raw:PluginID"],[#"A25raw:ACAS Plugin ID"],[#"A25raw:Nessus Plugin ID"],[#"A25raw:Tenable Plugin ID"],[#"A25raw:QID"],[#"A25raw:Scanner Finding ID"]}, Active_alias33), type text},
        {"A25calc:alias34", each First({[#"A25raw:Vulnerability Id"],[#"A25raw:Vulnerability ID"],[#"A25raw:Issue ID"],[#"A25raw:Finding ID"],[#"A25raw:Scanner Finding ID"],[#"A25raw:Rule Key"],[#"A25raw:Alert ID"],[#"A25raw:Result ID"]}, Active_alias34), type text},
        {"A25calc:alias35", each First({[#"A25raw:Rule Title"],[#"A25raw:STIG Rule Title"],[#"A25raw:Control Title"],[#"A25raw:Check Title"],[#"A25raw:Requirement"],[#"A25raw:Plugin Name"],[#"A25raw:Synopsis"],[#"A25raw:Name"],[#"A25raw:Title"]}, Active_alias35), type text},
        {"A25calc:alias43", each First({[#"A25raw:Severity"],[#"A25raw:Risk"],[#"A25raw:Risk Factor"]}, Active_alias43), type text},
        {"A25calc:alias46", each First({[#"A25raw:Status"],[#"A25raw:Compliance Result"],[#"A25raw:Result"],[#"A25raw:State"]}, Active_alias46), type text},
        {"A25calc:alias48", each First({[#"A25raw:Risk"],[#"A25raw:Risk Factor"],[#"A25raw:CVSS"],[#"A25raw:CVSS Score"],[#"A25raw:Exploit Available"]}, Active_alias48), type text},
        {"A25calc:alias49", each First({[#"A25raw:Compliance Result"],[#"A25raw:XCCDF Result"],[#"A25raw:Result"]}, Active_alias49), type text},
        {"A25calc:alias50", each First({[#"A25raw:Vulnerable package"],[#"A25raw:Vulnerable Package"],[#"A25raw:Package"],[#"A25raw:Package Name"],[#"A25raw:Affected Package"]}, Active_alias50), type text},
        {"A25calc:alias51", each First({[#"A25raw:Fixed in"],[#"A25raw:Fixed In"],[#"A25raw:Fix available"],[#"A25raw:Fix Available"],[#"A25raw:Exploit available"],[#"A25raw:Exploit Available"]}, Active_alias51), type text},
        {"A25calc:provenance", each let
    explicit = Text.Upper([#"A25calc:alias15"]),
    context = Text.Upper(Text.Combine({
        [#"A25calc:alias16"], [#"A25calc:alias17"],
        [#"A25calc:alias18"],
        [#"A25calc:alias19"],
        [#"A25calc:alias20"],
        [#"A25calc:alias21"]
    }, " ")),
    CompHints = {"STIG","SCAP","CKL","XCCDF","COMPLIANCE","POLICY COMPLIANCE","BENCHMARK","SECURITY CONTENT AUTOMATION","SCC"},
    AppHints = {"SAST","DAST","IAST","XAST","APPSEC","APPLICATION SECURITY","WEB APPLICATION SCAN","WEB APP SCAN","APPLICATION DEPENDENCY","DEPENDENCY ANALYSIS","SOFTWARE COMPOSITION ANALYSIS","DEPENDENCY SCAN","SCA SCAN","SNYK","CHECKMARX","FORTIFY","VERACODE","SEMGREP","BURP","OWASP ZAP","ACUNETIX","INVICTI","SONARQUBE","DEPENDABOT","CONTAINER SCAN","IMAGE SCAN","REGISTRY SCAN","AWS INSPECTOR","AMAZON INSPECTOR"},
    VulnHints = {"ACAS","NESSUS","TENABLE.SC","TENABLE SC","SECURITYCENTER","QUALYS VM","QUALYS VULNERABILITY","INSIGHTVM","NEXPOSE","OPENVAS","GREENBONE","VULNERABILITY SCAN","VULN SCAN","VULNERABILITY_","_VULNERABILITY","VULNERABILITIES"},
    HasAny = (vals as list) as logical => List.AnyTrue(List.Transform(vals, each Text.Contains(context, Text.Upper(_)))),
    compValues = List.Count(List.Select({[#"A25calc:alias1"],[#"A25calc:alias2"],[#"A25calc:alias3"],[#"A25calc:alias4"],[#"A25calc:alias5"],[#"A25calc:alias6"],[#"A25calc:alias7"]}, each _ <> "")),
    validControl = ControlFromValues([#"A25calc:alias22"],[#"A25calc:alias25"],[#"A25calc:alias26"],[#"A25calc:alias27"]),
    appValues = List.Count(List.Select({[#"A25calc:alias8"],[#"A25calc:alias9"],[#"A25calc:alias10"],[#"A25calc:alias11"],[#"A25calc:alias12"],[#"A25calc:alias13"],[#"A25calc:alias14"]}, each _ <> "")),
    appStrong = ([#"A25calc:alias8"] <> "") or ([#"A25calc:alias9"] <> "") or ([#"A25calc:alias10"] <> "") or ([#"A25calc:alias11"] <> "") or ([#"A25calc:alias12"] <> ""),
    plugin = [#"A25calc:alias23"],
    vulnEvidence = [#"A25calc:alias24"],
    out = if List.Contains({"COMPLIANCE","STIG","SCAP"},explicit) then "Compliance"
          else if List.Contains({"APPLICATION","APPSEC","SAST","DAST","IAST","SCA","XAST","APPLICATION SECURITY"},explicit) then "Application Security"
          else if List.Contains({"VULNERABILITY","VULN","ACAS","NESSUS","VULNERABILITY SCANNER"},explicit) then "Vulnerability Scanner"
          else if HasAny(CompHints) then "Compliance"
          else if HasAny(AppHints) then "Application Security"
          else if HasAny(VulnHints) then "Vulnerability Scanner"
          else if validControl <> "" or compValues >= 2 then "Compliance"
          else if appValues >= 2 and appStrong then "Application Security"
          else if plugin <> "" and vulnEvidence <> "" then "Vulnerability Scanner"
          else "Unknown"
in out, type text},
        {"A25calc:cve0", each [#"A25calc:alias29"], type text},
        {"A25calc:cve", each if [#"A25calc:cve0"] <> "" then fxFirstCVE([#"A25calc:cve0"]) else fxFirstCVE(Text.Combine({[#"A25calc:alias30"], [#"A25calc:alias31"]}," ")), type text},
        {"A25calc:rawControl", each [#"A25calc:alias32"], type text},
        {"A25calc:control", each ControlFromValues([#"A25calc:rawControl"],[#"A25calc:alias25"],[#"A25calc:alias26"],[#"A25calc:alias27"]), type text},
        {"A25calc:plugin0", each fxNormalizePluginID([#"A25calc:alias33"]), type text},
        {"A25calc:appId0", each [#"A25calc:alias34"], type text},
        {"A25calc:appId", each if [#"A25calc:appId0"] <> "" and not Text.StartsWith(Text.Upper([#"A25calc:appId0"]),"CVE-") then [#"A25calc:appId0"] else "", type text},
        {"A25calc:title0", each [#"A25calc:alias35"], type text},
        {"A25calc:sev0", each [#"A25calc:alias43"], type text},
        {"A25calc:sev", each fxNormalizeSeverity([#"A25calc:sev0"]), type text},
        {"A25calc:status", each fxNormalizeStatus([#"A25calc:alias46"]), type text},
        {"A25calc:rawResultUpper", each Text.Upper(fxSafeText([#"A25calc:alias46"])), type text},
        {"A25calc:complianceResult", each if [#"A25calc:sev"]="Low" or [#"A25calc:sev"]="Info" then "Passed" else if [#"A25calc:sev"]="Medium" then "Manual" else if [#"A25calc:sev"]="High" or [#"A25calc:sev"]="Critical" then "Failed" else "NeedsReview", type text},
        {"A25calc:resultAgrees", each if [#"A25calc:complianceResult"]="Passed" then List.Contains({"PASS","PASSED","SATISFIED","COMPLIANT"},[#"A25calc:rawResultUpper"]) else if [#"A25calc:complianceResult"]="Manual" then List.Contains({"MANUAL","WARN","WARNING","REVIEW","INFORMATIONAL"},[#"A25calc:rawResultUpper"]) else if [#"A25calc:complianceResult"]="Failed" then List.Contains({"FAIL","FAILED","FAILURE","NONCOMPLIANT","NON-COMPLIANT","NON COMPLIANT","NOT COMPLIANT","UNSATISFIED","NOT SATISFIED","OPEN","OPEN (NEW)"},[#"A25calc:rawResultUpper"]) else true, type logical},
        {"A25calc:resultValidation", each if [#"A25calc:rawResultUpper"]="" then "DERIVED_FROM_SEVERITY" else if [#"A25calc:resultAgrees"] then "PASS" else "CONFLICT", type text},
        {"A25calc:complianceStatusOut", each if [#"A25calc:complianceResult"]="Passed" and [#"A25calc:resultValidation"]<>"CONFLICT" then "Closed" else "Open (New)", type text},
        {"A25calc:riskRaw", each [#"A25calc:alias48"], type text},
        {"A25calc:complianceResultRawProbe", each [#"A25calc:alias49"], type text},
        {"A25calc:actionable", each List.Contains({"Critical","High","Medium","Low"},[#"A25calc:sev"]), type logical},
        {"A25calc:compSignal", each [#"A25calc:control"]<>"" or ([#"A25calc:provenance"]="Compliance" and ([#"A25calc:complianceResultRawProbe"]<>"" or [#"A25calc:title0"]<>"")), type logical},
        {"A25calc:pkgSchema", each [#"A25calc:alias50"]<>"", type logical},
        {"A25calc:fixSchema", each [#"A25calc:alias51"]<>"", type logical},
        {"A25calc:appSignal", each [#"A25calc:provenance"]="Application Security" or ([#"A25calc:pkgSchema"] and [#"A25calc:fixSchema"]), type logical},
        {"A25calc:vulnSignal", each [#"A25calc:cve"]<>"" or ([#"A25calc:actionable"] and ([#"A25calc:plugin0"]<>"" or [#"A25calc:title0"]<>"") and ([#"A25calc:provenance"]="Vulnerability Scanner" or [#"A25calc:riskRaw"]<>"")), type logical},
        {"A25calc:signalCount", each List.Count(List.Select({[#"A25calc:vulnSignal"],[#"A25calc:compSignal"],[#"A25calc:appSignal"]}, each _ = true)), Int64.Type},
        {"A25calc:family", each if [#"A25calc:pkgSchema"] and [#"A25calc:fixSchema"] and not [#"A25calc:compSignal"] then "Application"
                     else if [#"A25calc:provenance"]="Compliance" then "Compliance"
                     else if [#"A25calc:provenance"]="Application Security" then "Application"
                     else if [#"A25calc:provenance"]="Vulnerability Scanner" then if [#"A25calc:vulnSignal"] then "Vulnerability" else "Informational"
                     else if [#"A25calc:signalCount"] > 1 then "Unknown"
                     else if [#"A25calc:compSignal"] then "Compliance"
                     else if [#"A25calc:appSignal"] then "Application"
                     else if [#"A25calc:vulnSignal"] then "Vulnerability"
                     else if [#"A25calc:actionable"] and ([#"A25calc:plugin0"]<>"" or [#"A25calc:appId"]<>"" or [#"A25calc:title0"]<>"") then "Unknown"
                     else "Informational", type text},
        {"A25calc:expected0", each if [#"A25calc:family"]="Vulnerability" then "Vulnerability POAM" else if [#"A25calc:family"]="Application" then "Application POAM" else if [#"A25calc:family"]="Compliance" then "Compliance" else if [#"A25calc:family"]="Unknown" then "Needs Classification" else "Source Pivot Only", type text},
        {"A25calc:expected", each if [#"A25calc:family"]="Compliance" then (if [#"A25calc:complianceResult"]="Passed" and [#"A25calc:resultValidation"]<>"CONFLICT" then "Compliance Baseline" else "Compliance POAM") else [#"A25calc:expected0"], type text}
    },
    Classified = List.Accumulate(RouteSteps, Prepared, (t,s) => Table.AddColumn(t,s{0},s{1},s{2})),
    Kept = if wantedRoute = null then Classified else Table.SelectRows(Classified,
        each [#"A25calc:expected"] = wantedRoute and
            (not openOnly or (if [#"A25calc:family"]="Compliance" then [#"A25calc:complianceStatusOut"] else [#"A25calc:status"]) <> "Closed")),
    Indexed = Table.AddIndexColumn(Kept,"A25Index",0,1,Int64.Type),
    // Original raw order only; no helper fields in full-row fallback or diagnostics.
    // This buffered vector is lazy and only requested for retained rows when needed.
    RawRows = List.Buffer(List.Zip(Table.ToColumns(Table.SelectColumns(Indexed,RawMappedNames)))),
    DynamicPositions = List.Buffer(List.Select(List.Positions(RawNames), each
        let upper = Text.Upper(RawNames{_}) in List.AnyTrue(List.Transform({"REMEDIAT","SOLUTION","RECOMMEND","RESOLUTION","CORRECTIVE","WORKAROUND","FIXED VERSION","FIXED IN","PATCHED VERSION","EXPECTED VERSION","MINIMUM VERSION","REQUIRED VERSION","TARGET VERSION","SECURE VERSION","ACTION REQUIRED"}, each Text.Contains(upper,_))))),
    CATFromValues = (Tier1 as list, Tier2 as list, Tier3 as list) as record =>
let
    Bounded = (v as any) as text => let Raw = " " & Text.Upper(fxSafeText(v)) & " ", Step3 = List.Accumulate(Text.ToList("#|:-,;.()[]/" & Character.FromNumber(92) & "#(tab)#(cr)#(lf)" & Character.FromNumber(11) & Character.FromNumber(12)), Raw, (state,ch) => Text.Replace(state,ch," ")), Collapsed = " " & Text.Combine(List.Select(Text.Split(Step3, " "), each _ <> ""), " ") & " ", C2 = Text.Replace(Collapsed, "CATEGORY", "CAT"), H3 = Text.Contains(C2, " CAT III ") or Text.Contains(C2, " CAT 3 "), H2 = (not H3) and (Text.Contains(C2, " CAT II ") or Text.Contains(C2, " CAT 2 ")), H1 = (not H3) and (not H2) and (Text.Contains(C2, " CAT I ") or Text.Contains(C2, " CAT 1 ")) in if H3 then "CAT III" else if H2 then "CAT II" else if H1 then "CAT I" else "Unknown",
    BoundedLenient = (v as any) as text => let strict = Bounded(v), raw = Text.Trim(Text.Upper(fxSafeText(v))) in if strict <> "Unknown" then strict else if raw = "III" or raw = "3" then "CAT III" else if raw = "II" or raw = "2" then "CAT II" else if raw = "I" or raw = "1" then "CAT I" else "Unknown",
    TryTierLenient = (fields as list) as record => let Ms = List.Transform(fields, each let v = fxSafeText(try _{1} otherwise null) in [Field=_{0}, Value=v, Match=(if v <> "" then BoundedLenient(v) else "Unknown")]), Hs = List.Select(Ms, each _[Match] <> "Unknown") in if List.Count(Hs) > 0 then Hs{0} else [Field="", Value="", Match="Unknown"],
    TryTierStrict = (fields as list) as record => let Ms = List.Transform(fields, each let v = fxSafeText(try _{1} otherwise null) in [Field=_{0}, Value=v, Match=(if v <> "" then Bounded(v) else "Unknown")]), Hs = List.Select(Ms, each _[Match] <> "Unknown") in if List.Count(Hs) > 0 then Hs{0} else [Field="", Value="", Match="Unknown"],
    H1 = TryTierLenient(Tier1),
    H2 = if H1[Match] <> "Unknown" then H1 else TryTierStrict(Tier2),
    H3 = if H2[Match] <> "Unknown" then H2 else TryTierStrict(Tier3)
in
    [CAT = H3[Match], CATSourceField = H3[Field], CATSourceValue = H3[Value]],
    RemediationFromValues = (Explicit as text, VersionValues as list, NamedCueValues as list, GetRawValues as function) as text =>
let
    Safe = (v as any) as text => fxSafeText(v),
    VersionNames = {"Fixed in","Fixed In","Fixed Version","Fixed Versions","Fixed Version(s)","Patched Version","Expected Version","Minimum Version","Required Version","Target Version","Resolved Version","Secure Version","Upgrade Version"},
    DynamicValues = List.Select(List.Transform(DynamicPositions, each let p = _, values = GetRawValues() in [Name=RawNames{p}, Value=Safe(try values{p} otherwise null)]), each [Value]<>""),
    Dynamic = if List.Count(DynamicValues)>0 then DynamicValues{0} else [Name="",Value=""],
    VersionEntries = List.Transform(List.Positions(VersionNames), each {VersionNames{_}, Safe(try VersionValues{_} otherwise null)}),
    VersionPair = List.First(List.Select(VersionEntries, each _{1}<>""), {"",""}),
    VersionValue = VersionPair{1},
    VersionName = VersionPair{0},
    VersionInstruction = (label as text, val as text) as text =>
        let u=Text.Upper(label), v=Text.Trim(val) in
            if v="" then ""
            else if Text.Contains(u,"EXPECTED") then "Update/remediate to the expected version: " & v
            else if Text.Contains(u,"MINIMUM") or Text.Contains(u,"REQUIRED") then "Upgrade/update to at least the required version: " & v
            else if Text.Contains(u,"TARGET") then "Upgrade/update to the target version: " & v
            else if Text.Contains(u,"PATCH") then "Upgrade/update to the patched version: " & v
            else "Upgrade/update to the fixed version: " & v,
    DynamicInstruction = if Dynamic[Value]="" then "" else if Text.Contains(Text.Upper(Dynamic[Name]),"VERSION") or Text.Contains(Text.Upper(Dynamic[Name]),"FIXED IN") then VersionInstruction(Dynamic[Name],Dynamic[Value]) else Dynamic[Value],
    CueTokens = {"REMEDIAT","RESOLUTION","SOLUTION","RECOMMEND","CORRECTIVE ACTION","WORKAROUND","FIXED VERSION","FIXED IN","PATCHED VERSION","EXPECTED VERSION","MINIMUM VERSION","REQUIRED VERSION","TARGET VERSION","SECURE VERSION","UPGRADE TO","UPDATE TO","INSTALL VERSION","APPLY PATCH","APPLY THE PATCH","APPLY UPDATE","APPLY THE UPDATE","SECURITY UPDATE","VENDOR FIX","REMEDIATE TO"},
    HasCue = (t as text) as logical => let u=Text.Upper(t) in List.AnyTrue(List.Transform(CueTokens, each Text.Contains(u,_))),
    CueValues = List.Select(List.Transform(List.Positions(NamedCueValues), each Safe(try NamedCueValues{_} otherwise null)), each _<>"" and HasCue(_)),
    AnyCueValues = List.Select(List.Transform(GetRawValues(), each Safe(_)), each _<>"" and HasCue(_)),
    CueText0 = if List.Count(CueValues)>0 then CueValues{0} else if List.Count(AnyCueValues)>0 then AnyCueValues{0} else "",
    CueLines = List.Select(List.Transform(Lines.FromText(CueText0), each Text.Trim(_)), each _<>""),
    CueLineHits = List.Select(CueLines, each HasCue(_)),
    CueText = if List.Count(CueLineHits)>0 then Text.Start(CueLineHits{0},1200) else if CueText0<>"" then Text.Start(CueText0,1200) else "",
    Result = if Explicit<>"" then Explicit else if DynamicInstruction<>"" then DynamicInstruction else if VersionValue<>"" then VersionInstruction(VersionName,VersionValue) else CueText
in Result,
    EnrichmentSteps = {
        {"A25calc:alias28", each First({[#"A25raw:RemediationSteps"],[#"A25raw:Remediation Steps"],[#"A25raw:Steps to Remediate"],[#"A25raw:Remediation"],[#"A25raw:Solution"],[#"A25raw:Recommendation"],[#"A25raw:Recommended Remediation"],[#"A25raw:Recommended Fix"],[#"A25raw:Fix Recommendation"],[#"A25raw:Remediation Guidance"],[#"A25raw:Resolution"],[#"A25raw:Corrective Action"],[#"A25raw:Action Required"],[#"A25raw:Workaround"],[#"A25raw:Fix Text"],[#"A25raw:STIG Fix Text"],[#"A25raw:Fix"],[#"A25raw:Vendor Solution"],[#"A25raw:Mitigation"],[#"A25raw:Mitigation Steps"],[#"A25raw:Required Action"]}, Active_alias28), type text},
        {"A25calc:alias36", each First({[#"A25raw:Synopsis"],[#"A25raw:Plugin Name"],[#"A25raw:Description"],[#"A25raw:Finding Details"],[#"A25raw:Title"],[#"A25raw:Name"]}, Active_alias36), type text},
        {"A25calc:alias37", each First({[#"A25raw:Description"],[#"A25raw:Finding Details"]}, Active_alias37), type text},
        {"A25calc:alias38", each First({[#"A25raw:Plugin Output"],[#"A25raw:Plugin Text"],[#"A25raw:Evidence"],[#"A25raw:Output"],[#"A25raw:Finding Details"],[#"A25raw:Actual Value"],[#"A25raw:Details"]}, Active_alias38), type text},
        {"A25calc:alias39", each First({[#"A25raw:Host"],[#"A25raw:Hostname"],[#"A25raw:DNS Name"],[#"A25raw:Asset"],[#"A25raw:NetBIOS Name"]}, Active_alias39), type text},
        {"A25calc:alias40", each First({[#"A25raw:IP"],[#"A25raw:IP Address"],[#"A25raw:Host IP"],[#"A25raw:IPv4"]}, Active_alias40), type text},
        {"A25calc:alias41", each First({[#"A25raw:Port"],[#"A25raw:Port Number"],[#"A25raw:Port_Number"]}, Active_alias41), type text},
        {"A25calc:alias42", each First({[#"A25raw:Protocol"],[#"A25raw:Transport"],[#"A25raw:Transport Protocol"]}, Active_alias42), type text},
        {"A25calc:alias44", each First({[#"A25raw:CAT"],[#"A25raw:Category"],[#"A25raw:Severity Category"]}, Active_alias44), type text},
        {"A25calc:alias45", each First({[#"A25raw:Cross References"],[#"A25raw:CrossReferences"],[#"A25raw:References"],[#"A25raw:Reference"],[#"A25raw:STIG Reference"]}, Active_alias45), type text},
        {"A25calc:alias47", each First({[#"A25raw:Justification"],[#"A25raw:Exception"],[#"A25raw:Risk Acceptance"]}, Active_alias47), type text},
        {"A25calc:alias52", each First({[#"A25raw:Plugin Text"],[#"A25raw:Plugin Output"]}, Active_alias52), type text},
        {"A25calc:alias53", each First({[#"A25raw:First Observed"],[#"A25raw:First Seen"],[#"A25raw:First Discovered"],[#"A25raw:Published"],[#"A25raw:Scan Date"],[#"A25raw:Date"]}, Active_alias53), type text},
        {"A25calc:alias54", each First({[#"A25raw:Application"],[#"A25raw:App Name"],[#"A25raw:Application Name"],[#"A25raw:Application URL"]}, Active_alias54), type text},
        {"A25calc:alias55", each First({[#"A25raw:Product"],[#"A25raw:Package"],[#"A25raw:Package Name"],[#"A25raw:Technology"]}, Active_alias55), type text},
        {"A25calc:alias56", each First({[#"A25raw:Database"],[#"A25raw:Database Name"],[#"A25raw:DB Name"],[#"A25raw:DBMS"],[#"A25raw:Database Engine"],[#"A25raw:DB Engine"],[#"A25raw:Database Instance"],[#"A25raw:DB Instance"],[#"A25raw:Schema"],[#"A25raw:SID"],[#"A25raw:Service Name"]}, Active_alias56), type text},
        {"A25calc:alias57", each First({[#"A25raw:SourceFile"],[#"A25raw:Scan Type"],[#"A25raw:Type"]}, Active_alias57), type text},
        {"A25calc:alias58", each First({[#"A25raw:Database Name"],[#"A25raw:DB Name"],[#"A25raw:Database"],[#"A25raw:Schema"],[#"A25raw:Catalog"],[#"A25raw:SID"]}, Active_alias58), type text},
        {"A25calc:alias59", each First({[#"A25raw:Database Instance"],[#"A25raw:DB Instance"],[#"A25raw:Instance"],[#"A25raw:Instance Name"],[#"A25raw:Server Instance"],[#"A25raw:Service Name"]}, Active_alias59), type text},
        {"A25calc:alias60", each First({[#"A25raw:SourceRow"]}, Active_alias60), type text},
        {"A25calc:alias61", each First({[#"A25raw:AssignedTo"],[#"A25raw:Assigned To"],[#"A25raw:Owner"]}, Active_alias61), type text},
        {"A25calc:alias62", each First({[#"A25raw:Milestones and Updates"],[#"A25raw:Milestones"],[#"A25raw:Updates"]}, Active_alias62), type text},
        {"A25calc:alias63", each First({[#"A25raw:TargetCompletion"],[#"A25raw:Target Completion"],[#"A25raw:Planned Completion Date"]}, Active_alias63), type text},
        {"A25calc:alias64", each First({[#"A25raw:ActualCompletionDate"],[#"A25raw:Actual Completion Date"]}, Active_alias64), type text},
        {"A25calc:alias65", each First({[#"A25raw:Admin Comments/Evidence"],[#"A25raw:Comments"],[#"A25raw:Evidence"]}, Active_alias65), type text},
        {"A25calc:allTextValues", each List.Select(List.Transform(RawRows{[A25Index]}, each fxSafeText(_)), each _ <> ""), type list},
        {"A25calc:allText", each Text.Upper(Text.Start(Text.Combine([#"A25calc:allTextValues"], " "), 3000)), type text},
        {"A25calc:synopsis0", each [#"A25calc:alias36"], type text},
        {"A25calc:synopsis", each if Text.StartsWith(Text.Upper([#"A25calc:synopsis0"]),"CVE-") and [#"A25calc:alias37"] <> "" then [#"A25calc:alias37"] else [#"A25calc:synopsis0"], type text},
        {"A25calc:output", each [#"A25calc:alias38"], type text},
        {"A25calc:remed", each if [#"A25calc:alias28"] <> "" then [#"A25calc:alias28"] else RemediationFromValues("", {[#"A25raw:Fixed in"],[#"A25raw:Fixed In"],[#"A25raw:Fixed Version"],[#"A25raw:Fixed Versions"],[#"A25raw:Fixed Version(s)"],[#"A25raw:Patched Version"],[#"A25raw:Expected Version"],[#"A25raw:Minimum Version"],[#"A25raw:Required Version"],[#"A25raw:Target Version"],[#"A25raw:Resolved Version"],[#"A25raw:Secure Version"],[#"A25raw:Upgrade Version"]}, {[#"A25raw:Plugin Output"],[#"A25raw:Cross References"],[#"A25raw:CrossReferences"],[#"A25raw:References"],[#"A25raw:Ref"],[#"A25raw:Description"],[#"A25raw:Finding Details"],[#"A25raw:Evidence"],[#"A25raw:Output"],[#"A25raw:Actual Value"],[#"A25raw:Synopsis"],[#"A25raw:Check Text"],[#"A25raw:Details"],[#"A25raw:Vendor Advisory"]}, () => RawRows{[A25Index]}), type text},
        {"A25calc:host", each [#"A25calc:alias39"], type text},
        {"A25calc:ip", each [#"A25calc:alias40"], type text},
        {"A25calc:hostip", each if [#"A25calc:host"]<>"" and [#"A25calc:ip"]<>"" then [#"A25calc:host"] & " (" & [#"A25calc:ip"] & ")" else if [#"A25calc:host"]<>"" then [#"A25calc:host"] else [#"A25calc:ip"], type text},
        {"A25calc:port", each [#"A25calc:alias41"], type text},
        {"A25calc:proto", each [#"A25calc:alias42"], type text},
        {"A25calc:cat0", each [#"A25calc:alias44"], type text},
        {"A25calc:catInfo", each CATFromValues({{"CAT",[#"A25raw:CAT"]},{"STIG Severity",[#"A25raw:STIG Severity"]},{"CAT Level",[#"A25raw:CAT Level"]},{"CAT Category",[#"A25raw:CAT Category"]},{"Category",[#"A25raw:Category"]},{"Category Code",[#"A25raw:Category Code"]},{"Severity Category",[#"A25raw:Severity Category"]},{"Vulnerability Category",[#"A25raw:Vulnerability Category"]},{"Risk Category",[#"A25raw:Risk Category"]},{"Classification",[#"A25raw:Classification"]}},{{"Cross References",[#"A25raw:Cross References"]},{"CrossReferences",[#"A25raw:CrossReferences"]},{"References",[#"A25raw:References"]},{"Reference",[#"A25raw:Reference"]},{"CCI Reference",[#"A25raw:CCI Reference"]},{"Security Control",[#"A25raw:Security Control"]},{"Rule Reference",[#"A25raw:Rule Reference"]},{"STIG Reference",[#"A25raw:STIG Reference"]}},{{"Plugin Output",[#"A25raw:Plugin Output"]},{"Plugin Text",[#"A25raw:Plugin Text"]},{"Evidence",[#"A25raw:Evidence"]},{"Output",[#"A25raw:Output"]},{"Finding Details",[#"A25raw:Finding Details"]},{"Actual Value",[#"A25raw:Actual Value"]},{"Description",[#"A25raw:Description"]},{"Check Text",[#"A25raw:Check Text"]},{"Rule Description",[#"A25raw:Rule Description"]},{"Synopsis",[#"A25raw:Synopsis"]},{"Plugin Name",[#"A25raw:Plugin Name"]},{"Rule Title",[#"A25raw:Rule Title"]},{"STIG Rule Title",[#"A25raw:STIG Rule Title"]},{"Requirement",[#"A25raw:Requirement"]}}), type record},
        {"A25calc:cat", each [#"A25calc:catInfo"][CAT], type text},
        {"A25calc:catSourceField", each [#"A25calc:catInfo"][CATSourceField], type text},
        {"A25calc:catSourceValue", each [#"A25calc:catInfo"][CATSourceValue], type text},
        {"A25calc:crossRef", each [#"A25calc:alias45"], type text},
        {"A25calc:rawJust", each [#"A25calc:alias47"], type text},
        {"A25calc:complianceJustificationOut", each if [#"A25calc:complianceResult"]="Passed" and [#"A25calc:resultValidation"]<>"CONFLICT" then "PASSED" else fxSafeText([#"A25calc:rawJust"]), type text},
        {"A25calc:findingType", each if [#"A25calc:family"]="Vulnerability" then "Vulnerability" else if [#"A25calc:family"]="Compliance" then "Compliance" else if [#"A25calc:family"]="Application" then "Application" else if [#"A25calc:family"]="Informational" then "Informational" else "Unknown", type text},
        {"A25calc:confidence", each if [#"A25calc:provenance"]<>"Unknown" then "High" else if List.Contains({"Vulnerability","Compliance","Application"},[#"A25calc:family"]) then "Medium" else "Low", type text},
        {"A25calc:routeStatus", each if [#"A25calc:family"]="Unknown" then "Needs Classification" else if [#"A25calc:family"]="Informational" then "Informational Only" else "Routed", type text},
        {"A25calc:routeReason", each if [#"A25calc:provenance"]="Compliance" then "Recognized compliance provenance/schema"
                          else if [#"A25calc:provenance"]="Application Security" then "Recognized AppSec/AST provenance/schema"
                          else if [#"A25calc:provenance"]="Vulnerability Scanner" and [#"A25calc:family"]="Vulnerability" then "Recognized vulnerability-scan provenance with vulnerability properties"
                          else if [#"A25calc:provenance"]="Vulnerability Scanner" then "Scanner informational/enumeration row without vulnerability properties"
                          else if [#"A25calc:signalCount"]>1 then "Conflicting finding-type evidence with unknown provenance"
                          else if [#"A25calc:family"]="Compliance" then "Unknown provenance; valid compliance properties established route"
                          else if [#"A25calc:family"]="Vulnerability" then "Unknown provenance; vulnerability properties established route"
                          else if [#"A25calc:family"]="Application" then "Unknown provenance; AppSec-native properties established route"
                          else if [#"A25calc:family"]="Unknown" then "Actionable finding retained for classification; family not proven"
                          else "No actionable vulnerability/compliance/AppSec route established", type text},
        {"A25calc:scannerResult", each if [#"A25calc:family"]="Compliance" then fxScannerResult([#"A25calc:alias52"]) else "", type text},
        {"A25calc:scannerValidation", each if [#"A25calc:family"]="Compliance" then fxScannerResultValidation([#"A25calc:complianceResult"],[#"A25calc:scannerResult"]) else "", type text},
        {"A25calc:plugin", each if [#"A25calc:plugin0"]<>"" then [#"A25calc:plugin0"] else if [#"A25calc:family"]="Application" and [#"A25calc:appId"]<>"" then [#"A25calc:appId"] else if [#"A25calc:cve"]<>"" then [#"A25calc:cve"] else "", type text},
        {"A25calc:vulnId", each if [#"A25calc:family"]="Application" then [#"A25calc:appId"] else "", type text},
        {"A25calc:displayTitle", each if [#"A25calc:title0"]<>"" then [#"A25calc:title0"] else [#"A25calc:synopsis"], type text},
        {"A25calc:firstObs", each [#"A25calc:alias53"], type text},
        {"A25calc:due", each fxDueDate([#"A25calc:firstObs"],[#"A25calc:sev"],[#"A25calc:family"],[#"A25calc:cat"]), type nullable date},
        {"A25calc:reference", each if [#"A25calc:family"]="Vulnerability" then if [#"A25calc:cve"]<>"" then [#"A25calc:cve"] else [#"A25calc:plugin"] else if [#"A25calc:family"]="Compliance" then if [#"A25calc:control"]<>"" then [#"A25calc:control"] else [#"A25calc:plugin"] else if [#"A25calc:family"]="Application" then if [#"A25calc:appId"]<>"" then [#"A25calc:appId"] else if [#"A25calc:cve"]<>"" then [#"A25calc:cve"] else [#"A25calc:plugin"] else if [#"A25calc:cve"]<>"" then [#"A25calc:cve"] else if [#"A25calc:control"]<>"" then [#"A25calc:control"] else [#"A25calc:plugin"], type text},
        {"A25calc:findKey", each fxMakeFindingKey([#"A25calc:family"],[#"A25calc:plugin"],[#"A25calc:reference"],(if [#"A25calc:family"]="Compliance" then "" else [#"A25calc:sev"]),[#"A25calc:displayTitle"]), type text},
        {"A25calc:poamKey", each [#"A25calc:findKey"] & "|POAM|" & fxNormOutput([#"A25calc:output"]), type text},
        {"A25calc:ev", each fxMakeEvidenceVariantKey([#"A25calc:family"],[#"A25calc:plugin"],[#"A25calc:cve"],[#"A25calc:control"],[#"A25calc:hostip"],[#"A25calc:output"]), type text},
        {"A25calc:appContextText", each Text.Upper(Text.Combine({[#"A25calc:alias54"], [#"A25calc:alias55"], [#"A25calc:output"]}," ")), type text},
        {"A25calc:appContext", each [#"A25calc:alias54"]<>"" or Text.Contains([#"A25calc:appContextText"],"\APPLICATION\") or Text.Contains([#"A25calc:appContextText"],"/APPLICATION/") or Text.Contains([#"A25calc:appContextText"],"BROWSER") or Text.Contains([#"A25calc:appContextText"],"WEB APPLICATION"), type logical},
        {"A25calc:dbFlag", each [#"A25calc:alias56"]<>"" or Text.Contains([#"A25calc:allText"],"SQL SERVER") or Text.Contains([#"A25calc:allText"],"MSSQL") or Text.Contains([#"A25calc:allText"],"ORACLE") or Text.Contains([#"A25calc:allText"],"POSTGRES") or Text.Contains([#"A25calc:allText"],"MYSQL") or Text.Contains([#"A25calc:allText"],"MONGODB"), type logical},
        {"A25calc:dbEngine", each if Text.Contains([#"A25calc:allText"],"SQL SERVER") or Text.Contains([#"A25calc:allText"],"MSSQL") then "SQL Server" else if Text.Contains([#"A25calc:allText"],"ORACLE") then "Oracle" else if Text.Contains([#"A25calc:allText"],"POSTGRES") then "PostgreSQL" else if Text.Contains([#"A25calc:allText"],"MYSQL") then "MySQL" else if Text.Contains([#"A25calc:allText"],"MONGODB") then "MongoDB" else if [#"A25calc:dbFlag"] then "Database" else "", type text},
        {"A25calc:domain", each if [#"A25calc:dbFlag"] then "Database" else if [#"A25calc:appContext"] then "Application" else "General", type text},
        {"A25calc:ppsmOverlay", each if [#"A25calc:port"]<>"" or [#"A25calc:proto"]<>"" or Text.Contains(Text.Upper([#"A25calc:alias57"]),"PPSM") then "TRUE" else "", type text},
        {"A25calc:rowFlag", each if [#"A25calc:scannerValidation"]="CONFLICT" then "WARNING" else if [#"A25calc:resultValidation"]="CONFLICT" then "WARNING" else if [#"A25calc:routeStatus"]="Needs Classification" then "WARNING" else if [#"A25calc:sev"]="Unknown" then "WARNING" else if [#"A25calc:family"]="Compliance" and [#"A25calc:control"]="" then "WARNING" else "OK", type text},
        {"A25calc:flagReason", each if [#"A25calc:scannerValidation"]="CONFLICT" then "Scanner Result/severity conflict (routing unchanged)" else if [#"A25calc:resultValidation"]="CONFLICT" then "Compliance result/severity conflict - actionable routing applied" else if [#"A25calc:routeStatus"]="Needs Classification" then "Actionable finding requires classification" else if [#"A25calc:sev"]="Unknown" then "Unknown severity requires review" else if [#"A25calc:family"]="Compliance" and [#"A25calc:control"]="" then "Compliance finding missing valid Control Reference" else "", type text}
    },
    Needed = if wantedRoute = "Vulnerability POAM" then {"A25calc:alias28","A25calc:alias36","A25calc:alias37","A25calc:alias38","A25calc:alias39","A25calc:alias40","A25calc:alias53","A25calc:alias61","A25calc:alias62","A25calc:alias63","A25calc:alias64","A25calc:alias65","A25calc:synopsis0","A25calc:synopsis","A25calc:output","A25calc:remed","A25calc:host","A25calc:ip","A25calc:hostip","A25calc:catInfo","A25calc:cat","A25calc:plugin","A25calc:displayTitle","A25calc:firstObs","A25calc:due","A25calc:reference","A25calc:findKey","A25calc:poamKey","A25calc:ev"} else
        if wantedRoute = "Compliance POAM" then {"A25calc:alias28","A25calc:alias36","A25calc:alias37","A25calc:alias38","A25calc:alias39","A25calc:alias40","A25calc:alias45","A25calc:alias47","A25calc:alias52","A25calc:alias53","A25calc:alias61","A25calc:alias62","A25calc:alias63","A25calc:alias64","A25calc:alias65","A25calc:synopsis0","A25calc:synopsis","A25calc:output","A25calc:remed","A25calc:host","A25calc:ip","A25calc:hostip","A25calc:catInfo","A25calc:cat","A25calc:catSourceField","A25calc:catSourceValue","A25calc:crossRef","A25calc:rawJust","A25calc:complianceJustificationOut","A25calc:scannerResult","A25calc:scannerValidation","A25calc:plugin","A25calc:displayTitle","A25calc:firstObs","A25calc:due","A25calc:reference","A25calc:findKey","A25calc:poamKey","A25calc:ev"} else
        if wantedRoute = "Application POAM" then {"A25calc:alias28","A25calc:alias36","A25calc:alias37","A25calc:alias38","A25calc:alias39","A25calc:alias40","A25calc:alias53","A25calc:alias61","A25calc:alias62","A25calc:alias63","A25calc:alias64","A25calc:alias65","A25calc:synopsis0","A25calc:synopsis","A25calc:output","A25calc:remed","A25calc:host","A25calc:ip","A25calc:hostip","A25calc:catInfo","A25calc:cat","A25calc:plugin","A25calc:vulnId","A25calc:displayTitle","A25calc:firstObs","A25calc:due","A25calc:reference","A25calc:findKey","A25calc:poamKey","A25calc:ev"} else
        if wantedRoute = "Compliance Baseline" then {"A25calc:alias36","A25calc:alias37","A25calc:alias38","A25calc:alias39","A25calc:alias40","A25calc:alias45","A25calc:alias47","A25calc:alias52","A25calc:alias65","A25calc:synopsis0","A25calc:synopsis","A25calc:output","A25calc:host","A25calc:ip","A25calc:hostip","A25calc:catInfo","A25calc:cat","A25calc:catSourceField","A25calc:catSourceValue","A25calc:crossRef","A25calc:rawJust","A25calc:complianceJustificationOut","A25calc:scannerResult","A25calc:scannerValidation","A25calc:plugin","A25calc:displayTitle","A25calc:reference","A25calc:findKey","A25calc:poamKey","A25calc:ev"} else
        if wantedRoute = "Needs Classification" then {"A25calc:alias28","A25calc:alias36","A25calc:alias37","A25calc:alias38","A25calc:alias39","A25calc:alias40","A25calc:alias60","A25calc:synopsis0","A25calc:synopsis","A25calc:output","A25calc:remed","A25calc:host","A25calc:ip","A25calc:hostip","A25calc:catInfo","A25calc:cat","A25calc:findingType","A25calc:confidence","A25calc:routeStatus","A25calc:routeReason","A25calc:plugin","A25calc:vulnId","A25calc:displayTitle","A25calc:reference","A25calc:findKey","A25calc:poamKey"} else
        List.Transform(EnrichmentSteps, each _{0}),
    Enriched = List.Accumulate(List.Select(EnrichmentSteps, each List.Contains(Needed, _{0})), Indexed, (t,s) => Table.AddColumn(t,s{0},s{1},s{2})),
    OutputSteps = {
        {"SourceFamily", each [#"A25calc:family"], type text},
        {"SourceProvenance", each [#"A25calc:provenance"], type text},
        {"FindingType", each [#"A25calc:findingType"], type text},
        {"TechnicalDomain", each [#"A25calc:domain"], type text},
        {"ExpectedRoute", each [#"A25calc:expected"], type text},
        {"RouteStatus", each [#"A25calc:routeStatus"], type text},
        {"RouteReason", each [#"A25calc:routeReason"], type text},
        {"RouteConfidence", each [#"A25calc:confidence"], type text},
        {"ApplicationContext", each if [#"A25calc:appContext"] then "TRUE" else "", type text},
        {"PPSMOverlay", each [#"A25calc:ppsmOverlay"], type text},
        {"Plugin ID", each [#"A25calc:plugin"], type text},
        {"CVE", each [#"A25calc:cve"], type text},
        {"Vulnerability Id", each [#"A25calc:vulnId"], type text},
        {"Control Reference", each [#"A25calc:control"], type text},
        {"Compliance Title", each [#"A25calc:displayTitle"], type text},
        {"Synopsis", each [#"A25calc:synopsis"], type text},
        {"Plugin Output", each [#"A25calc:output"], type text},
        {"Plugin Output / Evidence", each [#"A25calc:output"], type text},
        {"RemediationSteps", each [#"A25calc:remed"], type text},
        {"Host", each [#"A25calc:host"], type text},
        {"IP", each [#"A25calc:ip"], type text},
        {"Host (IP)", each [#"A25calc:hostip"], type text},
        {"Port", each [#"A25calc:port"], type text},
        {"Protocol", each [#"A25calc:proto"], type text},
        {"Severity", each [#"A25calc:sev"], type text},
        {"CAT", each [#"A25calc:cat"], type text},
        {"CAT Source Field", each [#"A25calc:catSourceField"], type text},
        {"CAT Source Value", each [#"A25calc:catSourceValue"], type text},
        {"Cross Reference", each [#"A25calc:crossRef"], type text},
        {"Scanner Result", each [#"A25calc:scannerResult"], type text},
        {"Scanner Result Validation", each [#"A25calc:scannerValidation"], type text},
        {"First Observed", each [#"A25calc:firstObs"], type text},
        {"DueDate", each [#"A25calc:due"], type nullable date},
        {"Status", each if [#"A25calc:family"]="Compliance" then [#"A25calc:complianceStatusOut"] else [#"A25calc:status"], type text},
        {"Justification", each if [#"A25calc:family"]="Compliance" then [#"A25calc:complianceJustificationOut"] else fxSafeText([#"A25calc:rawJust"]), type text},
        {"SLAStatus", each fxSLAStatus([#"A25calc:due"],if [#"A25calc:family"]="Compliance" then [#"A25calc:complianceStatusOut"] else [#"A25calc:status"]), type text},
        {"Raw Status", each [#"A25calc:alias46"], type text},
        {"Raw Justification", each [#"A25calc:rawJust"], type text},
        {"FindingKey", each [#"A25calc:findKey"], type text},
        {"EvidenceVariantKey", each [#"A25calc:ev"], type text},
        {"POAMRowKey", each [#"A25calc:poamKey"], type text},
        {"Database Technology", each [#"A25calc:dbEngine"], type text},
        {"Database Name", each [#"A25calc:alias58"], type text},
        {"Database Instance", each [#"A25calc:alias59"], type text},
        {"DatabaseOverlay", each if [#"A25calc:dbFlag"] then "TRUE" else "", type text},
        {"RowFlag", each [#"A25calc:rowFlag"], type text},
        {"FlagReason", each [#"A25calc:flagReason"], type text},
        {"SourceFile", each [#"A25calc:alias16"], type text},
        {"SourcePath", each [#"A25calc:alias17"], type text},
        {"SourceRow", each [#"A25calc:alias60"], type text},
        {"LifecycleState", each "Current", type text},
        {"AssignedTo", each [#"A25calc:alias61"], type text},
        {"Milestones and Updates", each [#"A25calc:alias62"], type text},
        {"TargetCompletion", each [#"A25calc:alias63"], type text},
        {"LastModified", each DateTime.LocalNow(), type datetime},
        {"ActualCompletionDate", each [#"A25calc:alias64"], type text},
        {"Admin Comments/Evidence", each [#"A25calc:alias65"], type text}
    },
    Wanted = if wantedRoute = "Vulnerability POAM" then {"ExpectedRoute","Plugin ID","CVE","Synopsis","Plugin Output","RemediationSteps","Host (IP)","Severity","DueDate","Status","SLAStatus","FindingKey","EvidenceVariantKey","POAMRowKey","AssignedTo","Milestones and Updates","TargetCompletion","LastModified","ActualCompletionDate","Admin Comments/Evidence"} else
        if wantedRoute = "Compliance POAM" then {"ExpectedRoute","Plugin ID","Control Reference","Compliance Title","Plugin Output","RemediationSteps","Host (IP)","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","DueDate","Status","Justification","SLAStatus","FindingKey","EvidenceVariantKey","POAMRowKey","AssignedTo","Milestones and Updates","TargetCompletion","LastModified","ActualCompletionDate","Admin Comments/Evidence"} else
        if wantedRoute = "Application POAM" then {"ExpectedRoute","Plugin ID","CVE","Vulnerability Id","Synopsis","Plugin Output","RemediationSteps","Host (IP)","Severity","DueDate","Status","SLAStatus","FindingKey","EvidenceVariantKey","POAMRowKey","AssignedTo","Milestones and Updates","TargetCompletion","LastModified","ActualCompletionDate","Admin Comments/Evidence"} else
        if wantedRoute = "Compliance Baseline" then {"ExpectedRoute","Plugin ID","Control Reference","Compliance Title","Plugin Output","Host (IP)","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Scanner Result","Scanner Result Validation","Justification","FindingKey","EvidenceVariantKey","POAMRowKey","Admin Comments/Evidence"} else
        if wantedRoute = "Needs Classification" then {"SourceProvenance","FindingType","ExpectedRoute","RouteStatus","RouteReason","RouteConfidence","Plugin ID","CVE","Vulnerability Id","Control Reference","Compliance Title","Synopsis","RemediationSteps","Host (IP)","Severity","CAT","FindingKey","POAMRowKey","SourceFile","SourcePath","SourceRow"} else
        List.Transform(OutputSteps, each _{0}),
    WithOutput = List.Accumulate(List.Select(OutputSteps, each List.Contains(Wanted, _{0})), Enriched, (t,s) => Table.AddColumn(t,s{0},s{1},s{2})),
    Output = Table.SelectColumns(WithOutput,Wanted)
in
    Output'''
    # Add the reusable function before its full diagnostic caller; keep other
    # formulas and query ordering intact.
    routed = {}
    for qname, formula in out.items():
        if qname == 'qry_NormalizedSource':
            routed['fxA25NormalizeRows'] = a25_normalizer
            routed[qname] = 'let\n    Src = qry_RawSource,\n    Output = fxA25NormalizeRows(Src, null, false)\nin Output'
        else:
            routed[qname] = formula
    a25_routes = {
        'qry_VulnerabilityPOAM': ('Vulnerability POAM', 'true'),
        'qry_CompliancePOAM': ('Compliance POAM', 'true'),
        'qry_ApplicationPOAM': ('Application POAM', 'true'),
        'qry_ComplianceBaseline': ('Compliance Baseline', 'false'),
        'qry_NeedsClassification': ('Needs Classification', 'false'),
    }
    for qname, (route, open_only) in a25_routes.items():
        old_src = 'Src = qry_NormalizedSource,'
        if routed[qname].count(old_src) != 1:
            raise RuntimeError('A25 route source anchor absent or ambiguous: ' + qname)
        routed[qname] = routed[qname].replace(old_src,
            f'Src = fxA25NormalizeRows(qry_RawSource, "{route}", {open_only}),', 1)
    return _repair_and_validate_pq_formulas(routed)""")

sub('checks["compliance_poam_reads_normalized_query"] = "Src = qry_NormalizedSource" in comp_q and "tblNormalizedSource" not in comp_q',
    'checks["compliance_poam_reads_normalized_query"] = \'Src = fxA25NormalizeRows(qry_RawSource, "Compliance POAM", true)\' in comp_q and "tblNormalizedSource" not in comp_q')

sub('    checks["info_compliance_is_passed"] = \'sev="Low" or sev="Info" then "Passed"\' in q.get("qry_NormalizedSource", "") and compliance_result_from_severity("Info") == "Passed"',
    '    norm_q = q.get("fxA25NormalizeRows", "")\n    checks["info_compliance_is_passed"] = \'[#"A25calc:sev"]="Low" or [#"A25calc:sev"]="Info" then "Passed"\' in norm_q and compliance_result_from_severity("Info") == "Passed"')

sub('and \'scannerValidation = if family="Compliance" then fxScannerResultValidation(complianceResult,scannerResult)\' in q.get("qry_NormalizedSource","")',
    'and \'{"A25calc:scannerValidation", each if [#"A25calc:family"]="Compliance" then fxScannerResultValidation([#"A25calc:complianceResult"],[#"A25calc:scannerResult"])\' in norm_q')

sub('and \'expected = if family="Compliance" then (if complianceResult="Passed" and resultValidation<>"CONFLICT"\' in q.get("qry_NormalizedSource","")',
    'and \'{"A25calc:expected", each if [#"A25calc:family"]="Compliance" then (if [#"A25calc:complianceResult"]="Passed" and [#"A25calc:resultValidation"]<>"CONFLICT"\' in norm_q')

sub('for name in ("qry_NormalizedSource", "qry_CompliancePOAM", "qry_ComplianceBaseline", "qry_BaselineSeed"))',
    'for name in ("fxA25NormalizeRows", "qry_CompliancePOAM", "qry_ComplianceBaseline", "qry_BaselineSeed"))')

sub('for n in ("qry_NormalizedSource","qry_CompliancePOAM","qry_ComplianceBaseline","qry_BaselineSeed"))',
    'for n in ("fxA25NormalizeRows","qry_CompliancePOAM","qry_ComplianceBaseline","qry_BaselineSeed"))')

sub('    checks["output_aliases_include_plugin_text"] = all(\'"Plugin Text"\' in q.get(k, "") for k in ("qry_NormalizedSource",))\n    checks["row_key_output_never_description"] = \'"Actual Value","Details","Description"}\' not in q.get("qry_NormalizedSource", "")',
    '    checks["output_aliases_include_plugin_text"] = \'Active_alias38 = Active({"Plugin Output","Plugin Text","Evidence","Output","Finding Details","Actual Value","Details"})\' in norm_q\n    checks["row_key_output_never_description"] = (\n        checks["output_aliases_include_plugin_text"]\n        and \'{"A25calc:output", each [#"A25calc:alias38"]\' in norm_q\n        and \'fxNormOutput([#"A25calc:output"])\' in norm_q\n        and \'fxMakeEvidenceVariantKey([#"A25calc:family"],[#"A25calc:plugin"],[#"A25calc:cve"],[#"A25calc:control"],[#"A25calc:hostip"],[#"A25calc:output"])\' in norm_q\n    )\n    checks["route_first_columnwise_normalization"] = (\n        \'fxA25NormalizeRows(Src, null, false)\' in q.get("qry_NormalizedSource", "")\n        and norm_q.find(\'Kept = if wantedRoute\') < norm_q.find(\'fxNormOutput(\')\n        and norm_q.find(\'Kept = if wantedRoute\') < norm_q.find(\'fxMakeEvidenceVariantKey(\')\n        and all(token not in norm_q for token in (\'Table.ToRecords\', \'Table.FromRecords\', \'Record.Field(\', \'fxFirstField(\', \'fxRecordFieldOrDefault(\'))\n    )')

sub("VERSION = 'V25.1 LITE A25D'",
    "VERSION = 'V25.1 LITE A25E'")

sub("DISPLAY_VERSION = 'V25.1 A25D'",
    "DISPLAY_VERSION = 'V25.1 A25E'")

sub("BUILD_NAME = 'FORGE Lite V25.1 A25D - amber CF rule passes Operator; PQ host and evidence lists sorted like Python; build diagnostics copied to output; PQ field lookups raise no errors; connection-only diagnostic queries;",
    "BUILD_NAME = 'FORGE Lite V25.1 A25E - column-wise route-first M; amber CF rule passes Operator; PQ host and evidence lists sorted like Python; build diagnostics copied to output; PQ field lookups raise no errors; connection-only diagnostic queries;")

sub('downstream queries reference qry_NormalizedSource (RC8 topology) instead of reading tblNormalizedSource from the sheet; Normalized Source buffered per evaluation; full-row scan capped',
    'downstream queries normalize kept routes using source-query references, never sheet readback; full-row diagnostic scan capped')

# Compile before writing; an anchor or syntax error leaves the source unchanged.
compile(s, str(p), "exec")
p.write_text(s, encoding="utf-8")
