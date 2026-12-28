"""A24: remove two redundant Excel worksheet loads, preserve normalization/routing.

Keep both M query definitions and every operator output. Python static reference
retains its diagnostic snapshot, but a native build clears those two hidden
surfaces before adding queries; no stale worksheet table masquerades as live.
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

# Retire only the direct worksheet loads. The query definitions remain mandatory.
sub("'qry_NormalizedSource': ('Normalized Source', 'tblNormalizedSource'), ", "")
sub(", 'qry_RouteReconciliation': ('Route Reconciliation', 'tblRouteReconciliation')}", "}")
sub("OUTPUT_LOADS = LITE_OUTPUT_LOADS\n", """LITE_CONNECTION_ONLY_OUTPUTS = {
    'qry_NormalizedSource': ('Normalized Source', 'tblNormalizedSource'),
    'qry_RouteReconciliation': ('Route Reconciliation', 'tblRouteReconciliation'),
}
OUTPUT_LOADS = LITE_OUTPUT_LOADS
""")
sub("required = set(OUTPUT_LOADS) | {", "required = set(OUTPUT_LOADS) | set(LITE_CONNECTION_ONLY_OUTPUTS) | {")
sub('checks["required_queries_present"] = all(name in q for name in LITE_OUTPUT_LOADS)',
    'checks["required_queries_present"] = all(name in q for name in (*LITE_OUTPUT_LOADS, *LITE_CONNECTION_ONLY_OUTPUTS))')
# Preserve the anti-firewall gate even for the retired table names.
sub("loaded_tables = [tbl for (_sheet, tbl) in LITE_OUTPUT_LOADS.values()]", "loaded_tables = [tbl for (_sheet, tbl) in (*LITE_OUTPUT_LOADS.values(), *LITE_CONNECTION_ONLY_OUTPUTS.values())]")
sub("def _excel_com_embed_inline(", """def _clear_connection_only_surfaces_com(wb, mark):
    # Python reference retains the full diagnostic snapshot, but native Excel must
    # not refresh or display stale, static tables for unbound intermediate queries.
    for qname, (sheet_name, table_name) in LITE_CONNECTION_ONLY_OUTPUTS.items():
        ws = wb.Worksheets(sheet_name)
        for idx in range(ws.ListObjects.Count, 0, -1):
            ws.ListObjects(idx).Delete()
        ws.UsedRange.Clear()
        ws.Range('A1').Value = 'CONNECTION ONLY - ' + qname
        ws.Range('A2').Value = 'No live worksheet table. Inspect the query in Power Query Editor on demand.'
        mark('CONNECTION_ONLY_SURFACE_READY', query=qname, sheet=sheet_name)


def _exclude_intermediate_refresh_connections_com(wb):
    # Queries.Add normally only creates a definition. If Excel also creates an
    # independent connection, exclude it from Refresh All (references still work).
    names = set(LITE_CONNECTION_ONLY_OUTPUTS)
    for conn in wb.Connections:
        name = str(conn.Name)
        if name in names or name in {'Query - ' + q for q in names}:
            conn.RefreshWithRefreshAll = False
            if bool(conn.RefreshWithRefreshAll):
                raise RuntimeError('Intermediate connection still participates in Refresh All: ' + name)


def _excel_com_embed_inline(""")
sub("""        try:
            wb.Queries.FastCombine = True
        except Exception:
            pass
        mark('WORKBOOK_OPEN_DONE', sheets=int(wb.Worksheets.Count))

        queries = build_pq_queries(input_dir, baseline_book)""",
    """        # Enforce privacy before the first native load, not only at SaveAs.
        wb.Queries.FastCombine = False
        if bool(wb.Queries.FastCombine):
            raise RuntimeError('Power Query privacy could not be enabled before binding.')
        mark('WORKBOOK_OPEN_DONE', sheets=int(wb.Worksheets.Count))
        _clear_connection_only_surfaces_com(wb, mark)

        queries = build_pq_queries(input_dir, baseline_book)""")
sub("        mark('LOAD_BINDINGS_DONE', added_tables=added_tables, added_connections=added_connections)",
    """        _exclude_intermediate_refresh_connections_com(wb)
        mark('LOAD_BINDINGS_DONE', added_tables=added_tables, added_connections=added_connections)""")
# Static-reference metadata: gate must select the plan explicitly from this build,
# not infer it by seeing which tables happen to be present.
sub("    metrics['hidden_support_sheets'] = list(HIDDEN_SHEETS)\n    return (xlsx, metrics)",
    """    metrics['hidden_support_sheets'] = list(HIDDEN_SHEETS)
    metrics['loaded_query_outputs'] = {q: list(target) for q, target in LITE_OUTPUT_LOADS.items()}
    metrics['connection_only_queries'] = {q: list(target) for q, target in LITE_CONNECTION_ONLY_OUTPUTS.items()}
    return (xlsx, metrics)""")
# Update the health tracker to exactly the six native loaded surfaces; reveal
# that the Executive Summary metrics and Python diagnostic snapshot are static.
sub("    ws['A2'] = 'Federated Operational Remediation Governance Engine — full V25 normalization/routing engine in the Lite single-run distribution profile'\n",
    """    ws['A2'] = 'Federated Operational Remediation Governance Engine — full V25 normalization/routing engine in the Lite single-run distribution profile'
    ws['A44'] = 'PQ Refresh Tracker - loaded table health (not a parity verdict)'
    for r, (q, (sheet, table)) in enumerate(LITE_OUTPUT_LOADS.items(), start=46):
        ws.cell(r, 1).value = q
        ws.cell(r, 2).value = sheet + ' / ' + table
        ws.cell(r, 3).value = f'=IFERROR(ROWS({table}[#All])-1,"NOT LOADED")'
        ws.cell(r, 4).value = 'Physical table rows'
        ws.cell(r, 5).value = f'=IF(ISNUMBER(C{r}),"LOADED","CHECK PQ")'
    for r, (q, (sheet, _table)) in enumerate(LITE_CONNECTION_ONLY_OUTPUTS.items(), start=52):
        for c, value in enumerate((q, sheet, 'CONNECTION ONLY', 'Inspect query on demand', 'NOT A LOAD'), start=1):
            ws.cell(r, c).value = value
    for c, value in enumerate(('qry_ExecutiveSummarySource', 'Executive Summary Source', 'STATIC SNAPSHOT', 'Live summary pending', 'NOT A LOAD'), start=1):
        ws.cell(54, c).value = value
    ws['H45'] = '=IF(COUNTIF(E46:E51,"CHECK PQ")=0,"LOADED TABLES PRESENT","CHECK PQ")'
""")
# Native OOXML validation: reject reintroduced standalone refreshes or worksheet
# bindings on the retired diagnostic sheets; ordinary unbound query definitions
# and optionally disabled connections are allowed.
sub("""        sheet_parts = _forge_sheet_parts(z)
        for query_name, (sheet_name, table_name) in required_outputs.items():""",
    """        sheet_parts = _forge_sheet_parts(z)
        for retired_q, (retired_sheet, retired_table) in LITE_CONNECTION_ONLY_OUTPUTS.items():
            if retired_q in required_outputs:
                continue
            part = sheet_parts.get(retired_sheet)
            if part and any(rel["type"].lower().endswith("/table") for rel in _forge_relationships(z, part)):
                result["errors"].append(f"Connection-only diagnostic sheet still has a table: {retired_sheet}.")
            if "xl/connections.xml" in names:
                for conn in ET.fromstring(z.read("xl/connections.xml")).findall(f".//{{{_SS_NS}}}connection"):
                    connection_text = connections.get(conn.attrib.get("id", ""), "")
                    if re.search(r"(?<![A-Za-z0-9_])" + re.escape(retired_q) + r"(?![A-Za-z0-9_])", connection_text, flags=re.I):
                        if conn.attrib.get("refreshWithRefreshAll", "1").lower() not in ("0", "false"):
                            result["errors"].append(f"Connection-only query independently participates in Refresh All: {retired_q}.")
        for query_name, (sheet_name, table_name) in required_outputs.items():""")
# Validate six bindings in the actual copied _PROD package as well as XLSM.
sub("            res['release_package'] = release_package_check(final_release)",
    """            res['release_package'] = release_package_check(final_release)
            prod_pq_gate = validate_native_pq_package(final_release, OUTPUT_LOADS)
            res['release_package']['native_pq_package_gate'] = prod_pq_gate
            res['release_package']['ok'] = bool(res['release_package']['ok'] and prod_pq_gate['status'] == 'PASS')""")
sub("VERSION = 'V25.1 LITE A23'", "VERSION = 'V25.1 LITE A24'")
sub("BUILD_NAME = 'FORGE Lite V25.1 A23 -", "BUILD_NAME = 'FORGE Lite V25.1 A24 - connection-only diagnostic queries; ")
sub("DISPLAY_VERSION = 'V25.1 A23'", "DISPLAY_VERSION = 'V25.1 A24'")
# Avoid unnecessary formatting of empty diagnostic sheets; correct obsolete prose.
sub('"Needs Classification", "Route Reconciliation", "Raw Source", "Normalized Source", "Executive Summary Source"]',
    '"Needs Classification", "Raw Source", "Executive Summary Source"]')
sub('Every former consumer now reads tblNormalizedSource directly.',
    'Every former consumer now references qry_NormalizedSource directly.')
sub('Normalized Source buffered once; full-row scan capped',
    'Normalized Source buffered per evaluation; full-row scan capped')
sub('connection-only diagnostic queries;  Track A', 'connection-only diagnostic queries; Track A')
# Reuse the successfully parsed connection XML instead of reparsing malformed XML.
sub('        connections: Dict[str, str] = {}\n        if "xl/connections.xml" in names:',
    '        connections: Dict[str, str] = {}\n        conn_root = None\n        if "xl/connections.xml" in names:')
sub('            if "xl/connections.xml" in names:\n                for conn in ET.fromstring(z.read("xl/connections.xml")).findall(f".//{{{_SS_NS}}}connection"):',
    '            if conn_root is not None:\n                for conn in conn_root.findall(f".//{{{_SS_NS}}}connection"):')
compile(s, str(p), 'exec')
p.write_text(s, encoding="utf-8")
