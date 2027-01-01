"""A27J parameter/security contract, Info routing, and severity color tests.
Native Excel, privacy firewall and parameter edit/refresh are still Dev A/B requirements.
"""
import re
from pathlib import PureWindowsPath

import pytest

from test_rules import _load_generator, vuln, comp
from test_a27b_parity_emulated_m import m_d3

G = _load_generator()


def test_source_literal_parameter_is_the_only_folder_binding_and_changes_only_parameter():
    a = PureWindowsPath(r'C:\Dev Mirror #(')
    b = PureWindowsPath(r'\\server\share\Production imports')
    c = PureWindowsPath(r'C:\ACAS\Literal #(lf) and #(cr)')
    qa = G.build_pq_queries(a)
    qb = G.build_pq_queries(b)
    assert qa["pInputFolder"] == r'"C:\Dev Mirror #(#)(" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'
    assert qb["pInputFolder"] == r'"\\server\share\Production imports" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'
    qc = G.build_pq_queries(c)
    # A path may contain the literal characters '#(lf)' and '#(cr)' in Windows;
    # they must not be interpreted by M as line breaks.
    assert qc["pInputFolder"] == r'"C:\ACAS\Literal #(#)(lf) and #(#)(cr)" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'
    # Double quotes exist on some non-Windows test filesystems; M escapes them as "".
    assert G.build_pq_queries('/tmp/path "quoted" #(tab)')["pInputFolder"] == '"/tmp/path ""quoted"" #(#)(tab)"' + G._A27J_PARAMETER_META
    assert qa["qry_RawSource"] == qc["qry_RawSource"]
    assert list(qa).index("pInputFolder") < list(qa).index("qry_RawSource")
    assert qa["qry_RawSource"] == qb["qry_RawSource"]  # path changes never mutate Raw formula
    assert "Files = Folder.Files(pInputFolder)" in qa["qry_RawSource"]
    assert "InputFolder = " not in qa["qry_RawSource"]
    assert "Dev Mirror" not in qa["qry_RawSource"]
    assert "Excel.CurrentWorkbook" not in qa["qry_RawSource"]
    assert not re.search(r"(?<![A-Za-z0-9_])(fx[A-Z]\w*|qry_\w+)", qa["qry_RawSource"])
    assert len(G.LITE_OUTPUT_LOADS) == 6 and "pInputFolder" not in G.LITE_OUTPUT_LOADS
    assert G._a27j_literal_parameter(qa["pInputFolder"])
    assert "Folder.Files" not in qa["pInputFolder"]
    assert "Excel.CurrentWorkbook" not in qa["pInputFolder"]
    assert not G._a27j_literal_parameter('Excel.CurrentWorkbook(){0}[Content]' + G._A27J_PARAMETER_META)
    assert not G._a27j_literal_parameter('"C:\\" & qry_Path' + G._A27J_PARAMETER_META)
    assert not G._a27j_literal_parameter('let x = "C:\\" in x' + G._A27J_PARAMETER_META)
    checks = G._clean_build_integrity_gate()
    assert checks["rawsource_firewall_safe"] and checks["no_query_mixes_sources_and_query_references"]


@pytest.mark.parametrize("raw_severity", ["Info", "INFORMATIONAL", "None", "0"])
def test_identified_vulnerability_info_not_a_poam(raw_severity):
    raw = vuln("161691", raw_severity)
    raw["CVE"] = "CVE-2022-30190"
    normalized = G.normalize_rows([raw], {}, {})[0]
    assert normalized["Plugin ID"] == "161691" and normalized["CVE"] == raw["CVE"]
    assert normalized["SourceFamily"] == "Vulnerability"
    assert normalized["Severity"] == "Info"
    assert normalized["ExpectedRoute"] == "Source Pivot Only"
    assert normalized["RouteStatus"] == "Informational Only"
    assert normalized["RouteReason"] == G.A27J_INFO_VULN_REASON
    assert not normalized["DueDate"]
    # Independent post-family M port from generated query anchors verifies the exact branch, not just Python.
    family, kind, status, expected, reason = m_d3(raw, "Vulnerability", "161691", raw["CVE"], "Info")
    assert (family, kind, status, expected, reason) == ("Vulnerability", "Vulnerability", "Informational Only",
                                                       "Source Pivot Only", G.A27J_INFO_VULN_REASON)
    data, _ = G.build_lifecycle_tables([normalized], [], [])
    assert data["Source Pivot"] == [normalized]
    assert not any(data[k] for k in ("Vulnerability POAM", "Compliance POAM", "Application POAM",
                                     "Compliance Baseline", "Needs Classification"))


def test_info_compliance_stays_baseline_and_high_vulnerability_stays_poam():
    passed = comp("900001", "Info", "PASSED")
    raw = [passed, vuln("161691", "High"), vuln("161691", "Info")]
    n = G.normalize_rows(raw, {}, {})
    assert n[0]["ExpectedRoute"] == "Compliance Baseline" and n[0]["RouteStatus"] == "Routed"
    assert n[1]["ExpectedRoute"] == "Vulnerability POAM"
    assert n[2]["ExpectedRoute"] == "Source Pivot Only"
    queries = G.build_pq_queries("inputs")
    # Compliance's existing pass/validation route remains active (not blanket ignore all Info).
    assert 'sev="Low" or sev="Info" then "Passed"' in queries["qry_NormalizedSource"]
    assert 'expected = if family="Compliance" then (if complianceResult="Passed" and resultValidation<>"CONFLICT" then "Compliance Baseline"' in queries["qry_NormalizedSource"]
    data, _ = G.build_lifecycle_tables(n, [], [])
    assert len(data["Compliance Baseline"]) == len(data["Vulnerability POAM"]) == 1


def test_color_maps_and_worksheet_severity_cf_match_and_config_is_not_editable_source():
    from openpyxl.utils import get_column_letter
    data, state = G.build_lifecycle_tables(G.normalize_rows([vuln("1234", "High")], {}, {}), [], [])
    wb = G.create_base_workbook(data, [], state, "A27J", "TEST", "", "", [])
    try:
        assert G.COLOR["High"] == ("ED7D31", "000000")
        assert G._PAINT_VALUE_COLORS["HIGH"] == (0xED7D31, 0x000000)
        assert G.COLOR["Critical"] == ("C00000", "FFFFFF")
        # WCAG luminance contrast of black text on orange.
        linear = lambda x: x / 12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4
        lum = sum(w * linear(v/255) for w, v in zip((0.2126, 0.7152, 0.0722), (0xed, 0x7d, 0x31)))
        assert (lum + 0.05)/0.05 > 4.5
        for sheet in ("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline"):
            ws = wb[sheet]
            sev = get_column_letter([c.value for c in ws[1]].index("Severity")+1)
            high = [rule for cf in ws.conditional_formatting if str(cf.sqref).startswith(sev+"2:")
                    for rule in ws.conditional_formatting[cf] if rule.formula == ['"High"']]
            assert len(high) == 1
            assert high[0].dxf.fill.fgColor.rgb.endswith("ED7D31")
            assert high[0].dxf.font.color.rgb.endswith("000000")
        cfg = {r[0]: r[1] for r in wb["Lite Config"].iter_rows(min_row=2, max_col=2, values_only=True)}
        assert "InputFolder" not in cfg
        assert "pInputFolder" in cfg["InputFolder (set in Power Query)"]
        assert "Manage Parameters" in cfg["InputFolder (set in Power Query)"]
        assert "not a setting" in cfg["InputFolder (set in Power Query)"]
    finally:
        wb.close()


@pytest.mark.parametrize("windows_path, expected", [
    ("C:/ACAS/Run01", r"C:\ACAS\Run01"),
    ("//server/share/ACAS/Run01", r"\\server\share\ACAS\Run01"),
])
def test_windows_parameter_default_canonicalizes_forward_slash_path(windows_path, expected):
    # Path(args.input_dir).resolve() is a WindowsPath on the native builder.
    # PureWindowsPath exercises that same native string representation on Linux too.
    import os
    from pathlib import Path
    path = Path(windows_path) if os.name == "nt" else PureWindowsPath(windows_path)
    assert str(path) == expected
    queries = G.build_pq_queries(path)
    assert queries["pInputFolder"] == '"' + expected + '"' + G._A27J_PARAMETER_META
    assert "/" not in queries["pInputFolder"].split('"')[1]
    assert "Folder.Files(pInputFolder)" in queries["qry_RawSource"]
    assert expected not in queries["qry_RawSource"]
