"""A27K: source labels and producer-owned file basenames, with M invariants."""
import re
from pathlib import Path

import pytest
from openpyxl.utils import get_column_letter

from test_rules import _load_generator, vuln, comp

G = _load_generator()
FIELDS = ("Finding Source", "Source File")
# Capture the exact A27J analyst header sequences. Additions are append-only:
# existing columns, including the hidden Manual State links, must not shift.
POAM_HEADER_BASE = {
    "qry_VulnerabilityPOAM": "POAM ID|Plugin ID|CVE|Referenced CVEs|CVE Source|Synopsis|Plugin Output|Severity|RemediationSteps|AssignedTo|Status|ClosureCheck|Milestones and Updates|Host (IP)|TargetCompletion|LastModified|DueDate|SLAStatus|ActualCompletionDate|Admin Comments/Evidence|StableIdentity|Flags|FindingKey|POAMRowKey|EvidenceVariantKeyList|SourceRowCount|ManualStateRow|ManualStateLink|ManualStateNotes",
    "qry_CompliancePOAM": "POAM ID|Plugin ID|Control Reference|Compliance Title|Plugin Output|Severity|CAT|CAT Source Field|CAT Source Value|Cross Reference|Referenced CVEs|CVE Source|Scanner Result|Scanner Result Validation|RemediationSteps|AssignedTo|Status|ClosureCheck|Justification|Milestones and Updates|Host (IP)|TargetCompletion|LastModified|DueDate|SLAStatus|ActualCompletionDate|Admin Comments/Evidence|StableIdentity|Flags|FindingKey|POAMRowKey|EvidenceVariantKeyList|SourceRowCount|ManualStateRow|ManualStateLink|ManualStateNotes",
    "qry_ApplicationPOAM": "POAM ID|Plugin ID|Vulnerability Id|CVE|Referenced CVEs|CVE Source|Synopsis|Plugin Output|Severity|RemediationSteps|AssignedTo|Status|ClosureCheck|Milestones and Updates|Host (IP)|TargetCompletion|LastModified|DueDate|SLAStatus|ActualCompletionDate|Admin Comments/Evidence|StableIdentity|Flags|FindingKey|POAMRowKey|EvidenceVariantKeyList|SourceRowCount|ManualStateRow|ManualStateLink|ManualStateNotes",
    "qry_NeedsClassification": "SourceProvenance|FindingType|ExpectedRoute|RouteStatus|RouteReason|RouteConfidence|Plugin ID|CVE|Referenced CVEs|CVE Source|Vulnerability Id|Control Reference|Synopsis|Compliance Title|Severity|CAT|Host (IP)|RemediationSteps|SourceFile|SourcePath|SourceRow|Flags|FindingKey|POAMRowKey",
}
HEADER_LISTS = {
    "qry_VulnerabilityPOAM": G.VULN_HEADERS,
    "qry_CompliancePOAM": G.COMP_HEADERS,
    "qry_ApplicationPOAM": G.APP_HEADERS,
    "qry_NeedsClassification": G.NEEDS_CLASS_HEADERS,
}


@pytest.mark.parametrize("provenance,acas,expected", [
    ("AWS Inspector", False, "AWS Inspector"),
    ("AWS Inspector", True, "AWS Inspector"),
    ("Vulnerability Scanner", True, "ACAS / Tenable"),
    ("Compliance", True, "ACAS / Tenable"),
    ("Application Security", False, "Application Security"),
    ("Vulnerability Scanner", False, "Vulnerability Scanner"),
    ("Compliance", False, "Compliance"),
    ("Unknown", False, "Unknown"),
    (None, False, "Unknown"),
])
def test_a27k_vendor_labels_truthful(provenance, acas, expected):
    row = {"SourceProvenance": provenance, "_A27KACAS": acas}
    assert G._a27k_provenance_rows([row])[0]["Finding Source"] == expected
    assert "_A27KACAS" not in row


@pytest.mark.parametrize("raw,expected", [
    ("tenable.csv", "tenable.csv"),
    (r"C:\exports\a; b.csv", "a; b.csv"),
    ("/exports/private/report.csv", "report.csv"),
    (r"\\server\share\aws.csv", "aws.csv"),
    (None, ""),
])
def test_a27k_filename_only(raw, expected):
    row = {"SourceFile": raw, "SourcePath": "/must/not/leak", "Source File": "spoofed"}
    assert G._a27k_provenance_rows([row])[0]["Source File"] == expected


@pytest.mark.parametrize("sheet,headers,route", [
    ("Vulnerability POAM", G.VULN_HEADERS, "Vulnerability POAM"),
    ("Compliance POAM", G.COMP_HEADERS, "Compliance POAM"),
    ("Application POAM", G.APP_HEADERS, "Application POAM"),
])
def test_a27k_group_sources_whole_ordinal_entries(sheet, headers, route):
    # Model a mixed-source group with identical existing finding/evidence keys.
    # The coverage/adapter tests independently determine whether a scanner row
    # actually reaches a POAM; aggregation must not drop any contributor.
    if route == "Compliance POAM":
        raw = comp("902", "High", "FAILED", host="h1", ip="192.0.2.1")
    elif route == "Application POAM":
        raw = {"Scanner": "SAST", "Project": "app", "CWE": "CWE-20",
               "Vulnerability Id": "CVE-2026-5556", "Severity": "High", "Name": "Open app", "Status": "Open"}
    else:
        raw = vuln("101", "High", "h1", "192.0.2.1")
    template = G.normalize_rows([raw], {}, {})[0]
    assert template["ExpectedRoute"] == route
    names = ["z; report.csv", "\ue000.csv", "\U00010000.csv", "z; report.csv"]
    rows = [dict(template, SourceProvenance=p, SourceFile=f, _A27KACAS=acas)
            for f, p, acas in zip(names, ("AWS Inspector", "Vulnerability Scanner", "Unknown", "AWS Inspector"),
                                   (False, True, False, False))]
    G._a27k_provenance_rows(rows)
    out = G.aggregate(rows, headers, "TEST")
    assert len(out) == 1 and out[0]["SourceRowCount"] == len(rows)
    assert out[0]["Finding Source"] == "ACAS / Tenable; AWS Inspector; Unknown"
    # UTF-16 ordinal compares the supplementary code point's leading surrogate
    # before U+E000; semicolon inside basename is not split into two entries.
    assert out[0]["Source File"] == "z; report.csv; \U00010000.csv; \ue000.csv"


def test_a27k_provenance_cap_limit():
    row = G.normalize_rows([vuln("101", "High", "h1", "192.0.2.1")], {}, {})[0]
    names = [f"{i:04d}" + "x" * 220 + ".csv" for i in range(200)]
    rows = G._a27k_provenance_rows([dict(row, SourceFile=n, _A27KACAS=True) for n in names])
    out = G.aggregate(rows, G.VULN_HEADERS, "TEST")[0]
    result = out["Source File"]
    assert G._a26a_u16len(result) <= G.XL_CELL_LIMIT
    assert result.startswith(names[0]) and result.endswith(" more)")
    assert result == G.join_capped(sorted(names, key=G._a27b_u16key))


def _provenance_queries():
    q = G.build_pq_queries(Path("inputs"))
    assert "fxA27KFindingSource" in q
    return q


def test_a27k_exact_append_only_headers_and_m_aggregation():
    q = _provenance_queries()
    for name, headers in HEADER_LISTS.items():
        assert headers == POAM_HEADER_BASE[name].split("|") + list(FIELDS)
        m = q[name].rsplit("Output = ", 1)[-1]
        fields = re.findall(r'"([^"]+)"', m)
        assert fields == headers
        if name != "qry_NeedsClassification":
            for field in FIELDS:
                assert '{"' + field + '", each fxTextJoin(_,"' + field + '"), type text}' in q[name]
    # Compliance is the only explicit pre-group projection, which must retain both values.
    slim = q["qry_CompliancePOAM"].split("Filtered = ", 1)[1].split("\n", 1)[0]
    assert '"Finding Source","Source File"' in slim
    assert "Comparer.Ordinal" in q["fxTextJoin"] and "fxJoinCapped(" in q["fxTextJoin"]
    assert "Text.Split(" not in q["fxTextJoin"]
    assert len(G.LITE_OUTPUT_LOADS) == 6
    assert not any(f in G.BASELINE_HEADERS for f in FIELDS)


def test_a27k_m_named_helpers_and_filename_no_path():
    q = _provenance_queries()
    n = q["qry_NormalizedSource"]
    assert '#"Finding Source"=fxA27KFindingSource(provenance,acas)' in n
    assert '#"Source File"=fxA27KSourceFilename(fxFirstField(r,{"SourceFile"}))' in n
    assert 'if p = "AWS Inspector" then p else if acas then "ACAS / Tenable"' in q["fxA27KFindingSource"]
    assert 'then p else "Unknown"' in q["fxA27KFindingSource"]
    assert 'Text.Replace(fxSafeText(value), "' + chr(92) + '", "/")' in q["fxA27KSourceFilename"]
    # No evidence scan, table capture, new source access, or new wide-row boundary.
    for fn in ("fxA27KFindingSource", "fxA27KSourceFilename"):
        assert all(tok not in q[fn] for tok in ("Plugin Output", "Table.", "File.Contents", "Excel.CurrentWorkbook", "Folder.Files"))


def test_a27k_static_workbook_columns_visible_after_hidden_manual_state_links():
    rows = [vuln("101", "High", "h1", "192.0.2.1")]
    norm = G.normalize_rows(rows, {}, {})
    assert norm[0]["Finding Source"] == "ACAS / Tenable"
    data, manual = G.build_lifecycle_tables(norm, [], [])
    wb = G.create_base_workbook(data, [], manual, "A27K", "DEV", "", "", [])
    for sheet in ("Vulnerability POAM", "Compliance POAM", "Application POAM", "Needs Classification"):
        ws = wb[sheet]
        labels = [cell.value for cell in ws[1]]
        assert labels[-2:] == list(FIELDS)
        for field in FIELDS:
            assert not ws.column_dimensions[get_column_letter(labels.index(field) + 1)].hidden
        if sheet != "Needs Classification":
            for hidden in G.A27A_HIDDEN:
                assert ws.column_dimensions[get_column_letter(labels.index(hidden) + 1)].hidden
