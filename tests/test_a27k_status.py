"""A27K scanner lifecycle boundaries (Python behavior, generated M anchors; native fixture still required)."""
import datetime as dt
from pathlib import Path

import pytest

from test_rules import _load_generator, vuln


G = _load_generator()


def inspector(resource, status, severity="HIGH", cve="CVE-2026-12345", ip="192.0.2.10"):
    return {
        "Resource Type": resource,
        "Resource ID": "arn:aws:test:resource/example",
        "Resource Private Ipv4": ip,
        "Vulnerability Id": cve,
        "Title": "Synthetic package issue",
        "Severity": severity,
        "Status": status,
        "Package Names": "libexample",
        "Package Installed Version": "1.0",
        "Fixed in Version": "2.0",
        "First Observed": "2026-01-01",
        "SourceFile": "inspector.csv",
    }


@pytest.mark.parametrize("resource,sheet", [
    ("AWS_EC2_INSTANCE", "Vulnerability POAM"),
    ("AWS_ECR_CONTAINER_IMAGE", "Application POAM"),
    ("AWS_LAMBDA_FUNCTION", "Application POAM"),
])
@pytest.mark.parametrize("status,route_status,lifecycle", [
    ("SUPPRESSED", "Routed", "Suppressed"),
    (" supPressed ", "Routed", "Suppressed"),
    ("CLOSED", "Closed by scan", "Closed"),
    ("ACTIVE", "Routed", "Open (New)"),
])
def test_inspector_own_status_end_to_end(resource, sheet, status, route_status, lifecycle):
    norm = G.normalize_rows([inspector(resource, status)], {}, {})
    row = norm[0]
    assert row["Status"] == lifecycle
    assert row["RouteStatus"] == route_status
    data, _ = G.build_lifecycle_tables(norm, [])
    if lifecycle == "Closed":
        assert row["ExpectedRoute"] == "Source Pivot Only"
        assert row["RouteReason"] == "Closed by AWS Inspector"
        assert not data[sheet]
        assert not data["Route Reconciliation"]
    else:
        assert row["ExpectedRoute"] == sheet
        assert len(data[sheet]) == 1
        if lifecycle == "Suppressed":
            poam = data[sheet][0]
            assert poam["Status"] == "Suppressed"
            assert poam["SLAStatus"] != "Closed" and poam["DueDate"]
            assert "Suppressed in AWS Inspector" in poam["Flags"]


def test_scanner_suppression_beats_info_route_for_known_ec2():
    norm = G.normalize_rows([inspector("AWS_EC2_INSTANCE", "SUPPRESSED", severity="INFORMATIONAL")], {}, {})
    assert norm[0]["ExpectedRoute"] == "Vulnerability POAM"
    data, _ = G.build_lifecycle_tables(norm, [])
    row = data["Vulnerability POAM"][0]
    assert row["Status"] == "Suppressed" and row["Severity"] == "Info"
    assert not row["DueDate"] and row["SLAStatus"] == "No Due Date"


def test_closed_inspector_unknown_resource_is_not_a_classification_work_item():
    norm = G.normalize_rows([inspector("AWS_OTHER_RESOURCE", "CLOSED")], {}, {})
    r = norm[0]
    assert r["ExpectedRoute"] == "Source Pivot Only" and r["RouteStatus"] == "Closed by scan"
    assert r["RowFlag"] == "OK"
    assert "Actionable finding requires classification" not in r["FlagReason"]
    data, _ = G.build_lifecycle_tables(norm, [])
    assert not data["Needs Classification"]


def test_no_untrusted_suppressed_from_other_scanner_or_manual_state():
    norm = G.normalize_rows([dict(vuln("12345", "High"), Status="SUPPRESSED")], {}, {})
    row = norm[0]
    assert row["Status"] != "Suppressed"
    data, _ = G.build_lifecycle_tables(norm, [], [
        {"POAMRowKey": row["POAMRowKey"], "Status": "Suppressed", "Admin Comments/Evidence": "Notes from old export"}
    ])
    poam = data["Vulnerability POAM"][0]
    assert poam["Status"] != "Suppressed"
    assert poam["Admin Comments/Evidence"] == "Notes from old export"
    assert "Suppressed in AWS Inspector" not in poam["Flags"]


@pytest.mark.parametrize("raw_status", ["", "ACTIVE", "SUPPRESSED (obsolete)", "SUPPRESSED; CLOSED", "SUPPRESSED_IN_AWS"])
def test_inspector_status_exact_own_column_not_alternate_result(raw_status):
    raw = inspector("AWS_EC2_INSTANCE", raw_status)
    raw["Result"] = "SUPPRESSED"
    norm = G.normalize_rows([raw], {}, {})
    assert norm[0]["Status"] == "Open (New)"
    assert "Suppressed in AWS Inspector" not in norm[0]["Flags"]


def test_scanner_status_grouping_manual_notes_sla_summary_cf_and_dv():
    # Direct normalized fixture isolates trusted status aggregation from Inspector's
    # key/host adapter: one active and one suppressed member of the same POAM row.
    raw = [dict(vuln("12345", "High", "host1", "192.0.2.1"), Status="ACTIVE"),
           dict(vuln("12345", "High", "host2", "192.0.2.2"), Status="SUPPRESSED"),
           dict(vuln("12346", "Info", "host3", "192.0.2.3"), Status="CLOSED")]
    norm = G.normalize_rows(raw, {}, {})
    for r in norm:
        r["SourceProvenance"] = "AWS Inspector"
    G._a27k_apply_inspector_status(raw, norm)
    due = (dt.date.today() - dt.timedelta(days=10)).isoformat()
    for r in norm[:2]:
        r["DueDate"] = due
    assert norm[0]["POAMRowKey"] == norm[1]["POAMRowKey"]
    data, manual = G.build_lifecycle_tables(norm, [], [
        {"POAMRowKey": norm[0]["POAMRowKey"], "Status": "Closed", "AssignedTo": "Alex",
         "Admin Comments/Evidence": "Analyst closure attempt", "ClosureDate": "2026-12-01"}
    ], run_date=dt.date(2026, 12, 31))
    poam = data["Vulnerability POAM"][0]
    assert (poam["Status"], poam["ClosureCheck"]) == ("Suppressed", "Rejected: Suppressed in AWS Inspector")
    assert poam["AssignedTo"] == "Alex" and poam["Admin Comments/Evidence"] == "Analyst closure attempt"
    assert poam["SourceRowCount"] == 2 and "Suppressed in AWS Inspector" in poam["Flags"]
    assert poam["DueDate"] and poam["SLAStatus"] == "OVERDUE"
    assert all(r["RouteResult"] == "PASS" for r in data["Route Reconciliation"])

    wb = G.create_base_workbook(data, [], manual, "A27K", "DEV", "", "", [])
    try:
        registry = {r[0]: r for r in wb[G.ES_SOURCE_SHEET].values}
        assert registry["workload.vulnerability_poam_open_rows"][6] == 1
        assert registry["sla.overdue.all_poams"][6] == 1
        assert "<>Closed" in wb[G.ES_SHEET]["D12"].value
        assert "<>Closed" in wb[G.ES_SHEET]["G15"].value
        assert wb[G.ES_SHEET]["A69"].value == "As of build: Info (source-only) 0 | Closed by scan 1 | Other 0"
        assert G.STATUS_VALUES.index("Suppressed") == G.STATUS_VALUES.index("In Progress") + 1
        assert "Suppressed" in G._DROPDOWN_LISTS["Status"]  # recognized output, not an editable DV
        assert G.COLOR["Suppressed"] == ("536B7A", "FFFFFF")
        assert G._PAINT_VALUE_COLORS["SUPPRESSED"] == (0x536B7A, 0xFFFFFF)
        assert G.COLOR["Suppressed"] != G.COLOR["Closed"]
        lists = [dv.formula1 for dv in wb["Manual State"].data_validations.dataValidation if dv.type == "list"]
        assert lists == ['"Open,In Progress,Closed"']
        for sheet in ("Vulnerability POAM", "Compliance POAM", "Application POAM"):
            ws = wb[sheet]
            assert not any(dv.type == "list" for dv in ws.data_validations.dataValidation)
            rules = [r for cf in ws.conditional_formatting for r in ws.conditional_formatting[cf]
                     if r.formula and r.formula[0] == '"Suppressed"']
            assert len(rules) == 1
            assert rules[0].dxf.fill.fgColor.rgb[-6:] == "536B7A"
            assert rules[0].dxf.font.color.rgb[-6:] == "FFFFFF"
    finally:
        wb.close()


def test_m_scanner_only_status_and_grouped_lifecycle_anchors():
    q = G.build_pq_queries(Path("."))
    n = q["qry_NormalizedSource"]
    assert 'inspectorScanStatus = if inspector then fxAsciiUpper(fxFirstField(r,{"Status"})) else ""' in n
    assert 'if inspectorScanStatus="SUPPRESSED" then "Suppressed" else if inspectorScanStatus="CLOSED" then "Closed"' in n
    assert 'infoVuln = family="Vulnerability" and sev="Info" and inspectorScanStatus<>"SUPPRESSED"' in n
    assert 'if inspectorScanStatus="CLOSED" then "Source Pivot Only"' in n
    assert 'if inspectorScanStatus="CLOSED" then "Closed by scan"' in n
    assert 'if inspectorScanStatus="SUPPRESSED" then "Suppressed in AWS Inspector"' in n
    for name in ("qry_VulnerabilityPOAM", "qry_CompliancePOAM", "qry_ApplicationPOAM"):
        assert '{"_InspectorSuppressed", each List.Contains(fxSafeColumn(_,"Status"),"Suppressed"), type logical}' in q[name]
        assert '"Status",""))<>"Closed"' in q[name]
    life = q["fxPOAMLifecycle"]
    assert 'suppressed = r[_InspectorSuppressed] = true' in life
    assert 'valid = closeReq and not suppressed and List.IsEmpty(reasons)' in life
    assert 'status = if suppressed then "Suppressed"' in life
    assert 'check = if suppressed then (if closeReq then "Rejected: Suppressed in AWS Inspector" else "")' in life
    assert 'fxSLAStatus([DueDate]' in life
    assert '"Suppressed"' not in q["fxNormalizeStatus"]  # arbitrary raw/Manual State statuses cannot manufacture it


def test_native_cf_emits_suppressed_rule_and_excludes_it_from_amber_fallback():
    """Exercise the real formatting routine with a COM double, not just map membership."""
    from types import SimpleNamespace as NS
    calls = []

    class Conditions:
        def Delete(self):
            pass

        def Add(self, *args, **kwargs):
            rule = NS(Interior=NS(), Font=NS())
            calls.append((args, kwargs, rule))
            return rule

    class Validation:
        def Delete(self):
            pass

        def Add(self, *args, **kwargs):
            pass

    class Collection:
        def __init__(self, obj, count=1):
            self.obj, self.Count = obj, count

        def __call__(self, *args):
            return self.obj

        def __iter__(self):
            return iter([self.obj])

    column, row = NS(), NS()
    cells = NS(Value="Status", Column=1)
    range_ = NS(Validation=Validation(), FormatConditions=Conditions())
    lo = NS(HeaderRowRange=NS(Cells=[cells], Interior=NS(), Font=NS()), Range=NS(Row=1, Rows=NS(Count=2)))
    ws = NS(Name="Vulnerability POAM", ListObjects=Collection(lo), Rows=Collection(row, 1048576),
            Columns=Collection(column), Cells=lambda *args: None, Range=lambda *args: range_, Application=NS(ReferenceStyle=1))
    assert G._apply_table_doctrine_com(ws) == []
    chosen = [r for _, kw, r in calls if kw.get("Formula1") == '="Suppressed"']
    assert len(chosen) == 1
    assert chosen[0].Interior.Color == G._colorref(0x536B7A)
    assert chosen[0].Font.Color == G._colorref(0xFFFFFF)
    amber = [kw["Formula1"] for _, kw, _ in calls if kw.get("Type") == 2]
    assert len(amber) == 1 and 'RC="Suppressed"' in amber[0]
