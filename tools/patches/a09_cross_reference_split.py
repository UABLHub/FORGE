"""Separate scanner Cross References from CAT provenance in Python, PQ and seed promotion."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f"anchor count {n} != {count}: {old[:100]!r}")
    s = s.replace(old, new)


# Schemas (including normalized output) and CAT provenance extraction.
sub("'CAT Source Field', 'Cross Reference'", "'CAT Source Field', 'CAT Source Value', 'Cross Reference'", 3)
sub('"CAT Source Field","Cross Reference"', '"CAT Source Field","CAT Source Value","Cross Reference"', 8)
sub("row['Cross Reference'] = cat_value",
    """row['CAT Source Value'] = cat_value
            row['Cross Reference'] = get_first(rr, 'Cross References', 'CrossReferences', 'References', 'Reference', 'STIG Reference')""")
sub("best_cat_value = next((g.get('Cross Reference') for g in grp if safe_text(g.get('CAT')) and safe_text(g.get('CAT')).upper() != 'UNKNOWN'), first.get('Cross Reference', ''))",
    """best_cat_value = next((g.get('CAT Source Value') for g in grp if safe_text(g.get('CAT')) and safe_text(g.get('CAT')).upper() != 'UNKNOWN'), first.get('CAT Source Value', ''))
        cross_ref = next((safe_text(g.get('Cross Reference')) for g in grp if safe_text(g.get('Cross Reference'))), '')""")
sub("'Cross Reference': best_cat_value", "'CAT Source Value': best_cat_value, 'Cross Reference': cross_ref")
sub("if h in ('CAT', 'CAT Source Field', 'CAT Source Value', 'Cross Reference'):",
    "if h in ('CAT', 'CAT Source Field', 'CAT Source Value'):")
sub("merged[key]['Cross Reference'] = row.get('Cross Reference', '')",
    "merged[key]['CAT Source Value'] = row.get('CAT Source Value', '')", 2)
# Legacy pre-A3 has CAT Source Value; A3-A8 renamed it to Cross Reference.
# Do not invent raw references from an old CAT source; recover only when provenance proves it.
sub("    for r in rows:\n        out.append({h: r.get(h, '') for h in BASELINE_HEADERS})",
    """    for r in rows:
        if 'CAT Source Value' not in r:
            r['CAT Source Value'] = r.get('Cross Reference', '')
            if safe_text(r.get('CAT Source Field')) not in ('Cross References', 'CrossReferences', 'References', 'Reference', 'STIG Reference'):
                r['Cross Reference'] = ''
        out.append({h: r.get(h, '') for h in BASELINE_HEADERS})""")

# M literals use escaped newlines in the generator.
NL = r"\n"
sub('catSourceValue = catInfo[CATSourceValue],',
    'catSourceValue = catInfo[CATSourceValue],' + NL +
    '            crossRef = fxFirstField(r,{"Cross References","CrossReferences","References","Reference","STIG Reference"}),')
sub('#"Cross Reference"=catSourceValue', '#"CAT Source Value"=catSourceValue, #"Cross Reference"=crossRef')
sub('G8 = Table.AddColumn(G7, "Cross Reference", each fxSafeText(fxRecordFieldOrDefault([_First],"Cross Reference","")))'+',',
    'G7a = Table.AddColumn(G7, "CAT Source Value", each fxSafeText(fxRecordFieldOrDefault([_First],"CAT Source Value",""))),' + NL +
    '    G8 = G7a,')
# Group the raw value independently of CAT source. First non-empty mirrors Python.
sub('"Admin Comments/Evidence","EvidenceVariantKey"},MissingField.UseNull),' + NL + '    Grouped0 = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{{"_First", each Table.FirstN(_,1){0}, type record},{"Host (IP)",',
    '"Admin Comments/Evidence","EvidenceVariantKey"},MissingField.UseNull),' + NL + '    Grouped0 = Table.Group(Filtered,{"FindingKey","POAMRowKey"},{{"_First", each Table.FirstN(_,1){0}, type record},{"_CATFirst", each let valid = Table.SelectRows(_, each fxSafeText([CAT])<>"" and Text.Upper(fxSafeText([CAT]))<>"UNKNOWN") in if Table.IsEmpty(valid) then Table.First(_) else Table.First(valid), type record},{"Cross Reference", each fxFirstText(_,"Cross Reference"), type text},{"Host (IP)",')
# Current grouping and seed merge keep the CAT source pair separate from raw references.
sub('G6 = Table.AddColumn(G5, "CAT", each fxSafeText(fxRecordFieldOrDefault([_First],"CAT","")))',
    'G6 = Table.AddColumn(G5, "CAT", each fxSafeText(fxRecordFieldOrDefault([_CATFirst],"CAT","")))')
sub('G7 = Table.AddColumn(G6, "CAT Source Field", each fxSafeText(fxRecordFieldOrDefault([_First],"CAT Source Field","")))',
    'G7 = Table.AddColumn(G6, "CAT Source Field", each fxSafeText(fxRecordFieldOrDefault([_CATFirst],"CAT Source Field","")))')
sub('G7a = Table.AddColumn(G7, "CAT Source Value", each fxSafeText(fxRecordFieldOrDefault([_First],"CAT Source Value","")))',
    'G7a = Table.AddColumn(G7, "CAT Source Value", each fxSafeText(fxRecordFieldOrDefault([_CATFirst],"CAT Source Value","")))')
sub('{"Cross Reference", each fxFirstText(_,"Cross Reference"), type text},{"Status", each "Closed"',
    '{"CAT Source Value", each fxFirstText(_,"CAT Source Value"), type text},{"Cross Reference", each fxFirstText(_,"Cross Reference"), type text},{"Status", each "Closed"')
sub('{"Cross Reference", type text}', '{"CAT Source Value", type text},{"Cross Reference", type text}', 2)
sub('values = fxSafeColumn(t,"Cross Reference")', 'values = fxSafeColumn(t,"CAT Source Value")')
sub('else fxFirstText(t,"Cross Reference")', 'else fxFirstText(t,"CAT Source Value")')
sub('{"Cross Reference", each BestCATValue(_), type text}', '{"CAT Source Value", each BestCATValue(_), type text},{"Cross Reference", each fxFirstText(_,"Cross Reference"), type text}')
sub('Output = fxEnsureColumns(Seed0, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference"',
    'Migrated = if Table.HasColumns(Seed0,"CAT Source Value") then Seed0 else let' + NL +
    '        WithCAT = Table.AddColumn(Seed0,"CAT Source Value",each fxSafeText(fxRecordFieldOrDefault(_,"Cross Reference","")),type text),' + NL +
    '        WithRaw = Table.AddColumn(WithCAT,"_RawCrossReference",each if List.Contains({"Cross References","CrossReferences","References","Reference","STIG Reference"},fxSafeText(fxRecordFieldOrDefault(_,"CAT Source Field",""))) then fxSafeText(fxRecordFieldOrDefault(_,"Cross Reference","")) else "",type text),' + NL +
    '        Cleaned = Table.RemoveColumns(WithRaw,{"Cross Reference"},MissingField.Ignore)' + NL +
    '        in Table.RenameColumns(Cleaned,{{"_RawCrossReference","Cross Reference"}}),' + NL +
    '    Output = fxEnsureColumns(Migrated, {"Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference"')
# Dev VBA promotion must retain all three values.
sub('headers = Array("Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","Status"',
    'headers = Array("Plugin ID","Control Reference","Compliance Title","Plugin Output","Severity","CAT","CAT Source Field","CAT Source Value","Cross Reference","Status"')
sub('checks["cross_reference_column_named"] = "Cross Reference" in comp_q and "CAT Source Value" not in "".join(q.values())',
    'checks["cross_reference_column_named"] = all(all(col in q.get(name, "") for col in ("Cross Reference", "CAT Source Field", "CAT Source Value")) for name in ("qry_NormalizedSource", "qry_CompliancePOAM", "qry_ComplianceBaseline", "qry_BaselineSeed"))')
sub("VERSION = 'V25.1 LITE A8'", "VERSION = 'V25.1 LITE A9'")
sub("DISPLAY_VERSION = 'V25.1 A8'", "DISPLAY_VERSION = 'V25.1 A9'")
sub("BUILD_NAME = 'FORGE Lite V25.1 A5 - Track A on rc87: known gaps block release; colors as conditional formatting; Info compliance = Passed; CAT Source Value renamed Cross Reference;",
    "BUILD_NAME = 'FORGE Lite V25.1 A9 - Track A on rc87: known gaps block release; colors as conditional formatting; Info compliance = Passed; raw Cross Reference separated from CAT Source Value;")
p.write_text(s, encoding="utf-8")
print("a09 applied")
