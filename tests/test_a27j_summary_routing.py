"""A27J: truthful live residual, with scan-only source counts and a static breakdown."""
import re
from pathlib import Path
import pytest
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table

from test_rules import _load_generator, vuln, comp
import es_recalc_helper as recalc


G = _load_generator()
KEY = "routing.not_on_any_poam"
INFO_NOTE = "As of build: Info (source-only) 1 | Closed by scan 2 | Other 1"


def fixture():
    rows = [
        vuln("101", "High", "h1", "192.0.2.1"),
        vuln("101", "High", "h2", "192.0.2.2"),
        vuln("102", "Info", "h1", "192.0.2.1"),
        dict(vuln("103", "High", "h1", "192.0.2.1"), Status="Closed"),
        {"Scanner": "SAST", "Project": "app", "CWE": "CWE-20", "Vulnerability Id": "CVE-2026-5555",
         "Severity": "High", "Name": "Closed app", "Status": "Closed"},
        {"Scanner": "SAST", "Project": "app", "CWE": "CWE-20", "Vulnerability Id": "CVE-2026-5556",
         "Severity": "Medium", "Name": "Open app", "Status": "Open"},
        {"Severity": "Medium", "Name": "Needs classification", "IP Address": "192.0.2.1"},
        comp("901", "Info", "PASSED", host="h1", ip="192.0.2.1"),
        comp("901", "Info", "PASSED", host="h2", ip="192.0.2.2"),
        {"ImportStatus": "Imported_NOROWS", "ImportError": "No data rows"},
        comp("902", "High", "FAILED", host="h1", ip="192.0.2.1"),
    ]
    for i, r in enumerate(rows):
        r.update(SourceFile="source.csv", SourceRow=i + 2)
    norm = G.normalize_rows(rows, {}, {})
    # Include old seed counts (including a stale current-only column) on both a
    # currently passing check and one not scanned at all this run.
    current_base = G.make_tables_lite(norm, [])["Compliance Baseline"][0]
    seed = [
        dict(current_base, SourceRowCount=50, CurrentSourceRowCount=200),
        {"Plugin ID": "900", "Control Reference": "AC-3", "Compliance Title": "Old",
         "FindingKey": "old", "SourceRowCount": 777, "CurrentSourceRowCount": 222},
    ]
    data, manual = G.build_lifecycle_tables(norm, seed)
    wb = G.create_base_workbook(data, [], manual, "A27J", "DEV", "", "", seed)
    return rows, norm, data, wb


def test_residual_counts_current_not_seed_or_groups_and_keeps_closed_route():
    _, norm, data, wb = fixture()
    try:
        assert len(data["Source Pivot"]) == 11
        assert [len(data[sheet]) for sheet in ("Vulnerability POAM", "Compliance POAM",
                                               "Application POAM", "Compliance Baseline", "Needs Classification")] == [1, 1, 1, 2, 1]
        assert [(n["ExpectedRoute"], n["Status"]) for n in (norm[3], norm[4])] == [
            ("Vulnerability POAM", "Closed"), ("Application POAM", "Closed")]
        # The two omitted closed records retain their scanner routes.
        assert norm[2]["ExpectedRoute"] == "Source Pivot Only"
        assert norm[7]["ExpectedRoute"] == "Compliance Baseline"
        assert norm[9]["RouteReason"] == G.A27B_REASON_BLANK
        assert data["Vulnerability POAM"][0]["SourceRowCount"] == 2
        base = {r["Plugin ID"]: r for r in data["Compliance Baseline"]}
        assert (base["901"]["SourceRowCount"], base["901"]["CurrentSourceRowCount"]) == (52, 2)
        assert (base["900"]["SourceRowCount"], base["900"]["CurrentSourceRowCount"]) == (777, 0)

        reg = next(r for r in wb[G.ES_SOURCE_SHEET].values if r[0] == KEY)
        assert reg[4] == "B68" and reg[6] == 4
        ws = wb[G.ES_SHEET]
        assert ws["A68"].value == "Not on any POAM"
        assert "Baseline and Needs Classification" in ws["C68"].value
        assert ws["A69"].value == INFO_NOTE and ws["A69"].data_type != "f"
        formula = ws["B68"].value
        assert re.findall(r'INDIRECT\("(tbl\w+)\[([^\]]+)\]"\)', formula) == [
            ("tblRawSource", "SourceFile"), ("tblVulnerabilityPOAM", "SourceRowCount"),
            ("tblCompliancePOAM", "SourceRowCount"), ("tblApplicationPOAM", "SourceRowCount"),
            ("tblComplianceBaseline", "CurrentSourceRowCount"), ("tblNeedsClassification", "FindingKey"),
        ]
        assert "MAX(" not in formula and "IFERROR(" not in formula  # no hidden mismatch/errors
        assert G.es_validate_live_summary(wb) == []
        bl = wb["Compliance Baseline"]
        index = [c.value for c in bl[1]].index("CurrentSourceRowCount") + 1
        assert bl.column_dimensions[get_column_letter(index)].hidden
    finally:
        wb.close()


def test_m_baseline_group_uses_only_scanner_current_and_retains_column():
    q = G.build_pq_queries(Path("inputs"))
    body = q["qry_ComplianceBaseline"]
    assert 'Table.AddColumn(SeedColumns,"_ScannerCurrent",each false,type logical)' in body
    assert 'Table.AddColumn(CurrentColumnsTyped,"_ScannerCurrent",each true,type logical)' in body
    assert '{"CurrentSourceRowCount", each List.Sum({0} & Table.SelectRows(_, each [_ScannerCurrent])[SourceRowCount]), Int64.Type}' in body
    assert '"CurrentSourceRowCount"' in body[body.index("    Output = Table.SelectColumns(Attached,"):]
    assert '"CurrentSourceRowCount"' not in q["qry_RawSource"]  # no new import column
    assert len(G.LITE_OUTPUT_LOADS) == 6


@pytest.mark.skipif(recalc.soffice() is None, reason="LibreOffice not installed")
def test_live_residual_recalculates_after_raw_source_replaced(tmp_path):
    rows, _, _, wb = fixture()
    try:
        # Static preview has only a Raw Source placeholder; populate its real columns
        # as the native query would, then add another source-only diagnostic record.
        idx = wb.sheetnames.index("Raw Source")
        wb.remove(wb["Raw Source"])
        ws = wb.create_sheet("Raw Source", idx)
        ws.append(["SourceFile", "SourcePath", "ImportStatus", "SourceRow"])
        for r in rows + [{"SourceFile": "diagnostic.csv", "SourceRow": 1, "ImportStatus": "Imported_NOROWS"}]:
            ws.append([r.get("SourceFile"), "", r.get("ImportStatus", "Imported"), r.get("SourceRow")])
        ws.add_table(Table(displayName="tblRawSource", ref=f"A1:D{ws.max_row}"))
        path = tmp_path / "changed.xlsx"
        wb.save(path)
    finally:
        wb.close()
    out = recalc.recalc(path, tmp_path / "lo")
    # The live result changes but the static breakdown/build reference must not.
    assert recalc.computed_summary(G, out)[KEY][:2] == (4, 5)
    refreshed = load_workbook(out, data_only=True)
    try:
        assert refreshed[G.ES_SHEET]["A69"].value == INFO_NOTE
    finally:
        refreshed.close()
