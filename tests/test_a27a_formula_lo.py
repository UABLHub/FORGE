"""a27a B3: the MatchStatus formula, evaluated by a spreadsheet engine (LibreOffice), equals the Python
expectation the Dev gate uses, for every outcome, including rows edited, added or sorted after the refresh and
an ID-only orphan next to an empty Application POAM (R5 MAJOR-1). Skipped without LibreOffice."""
import sys
from pathlib import Path

import openpyxl
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import es_recalc_helper as recalc  # noqa: E402
from test_a27a_matching import (CONFLICT, CONFLICT_ID, G, LEGACY, MATCHED, NLD, REFRESH, STILL, closed, comp, ms_row,  # noqa: E402
                                norm, one, py, vuln)

pytestmark = pytest.mark.skipif(recalc.soffice() is None, reason="LibreOffice not installed")


def _world():
    m1 = norm([vuln("400001", "High", host="h1", output="o1"), vuln("400002", "High", host="h2", output="o2"),
               vuln("400003", "High", host="h3", output="o3"), vuln("51192", "Medium", host="h5", output="port 443"),
               vuln("51192", "Medium", host="h5", output="port 8443"), vuln("400006", "High", host="h6", output="six"),
               comp("900041", "High", "FAILED", output="Result: FAILED", host="hc")])
    d1 = py(m1, [])
    v = lambda p, o=None: one(d1, "Vulnerability POAM", **({"Plugin ID": p} if o is None else {"Plugin ID": p, "Plugin Output": o}))
    c = d1["Compliance POAM"][0]
    m2 = norm([vuln("400001", "High", host="h1", output="o1"), vuln("400002", "High", host="h2", output="o2"),
               vuln("400003", "High", host="h3", output="o3 changed"), vuln("51192", "Medium", host="h5", output="port 443"),
               vuln("51192", "Medium", host="h5", output="port 8443"), vuln("400006", "High", host="h6", output="six"),
               comp("900041", "Low", "PASSED", output="Result: PASSED", host="hc")])
    d2 = py(m2, [])
    manual = [
        ms_row(v("400001"), keys=False, Status="In Progress"),                                    # Matched (ID + identity)
        dict(ms_row(v("400002"), ident=False, pid=False), POAMRowKey=v("400002")["FindingKey"] + "|POAM|OLD"),  # legacy
        ms_row(v("400003"), **closed()),                                                         # Still detected
        {"FindingKey": v("51192", "port 443")["FindingKey"], "POAMRowKey": v("51192", "port 443")["FindingKey"] + "|POAM|X",
         "Host (IP)": v("51192", "port 443")["Host (IP)"]},                                     # ambiguous legacy -> Conflict
        {"POAM ID": "  " + one(d2, "Vulnerability POAM", **{"Plugin ID": "400006"})["POAM ID"] + " "},  # ID only -> identity missing
        {"POAM ID": "VUL-499999-ABCDEFGH"},                                                       # ID-only orphan (R5 MAJOR-1)
        {"FindingKey": "Vulnerability|1|gone", "POAMRowKey": "Vulnerability|1|gone|POAM|X", "Host (IP)": "z"},  # NLD
        {},                                                                                       # blank
        ms_row(c, keys=False, Justification="Compensating Control", **closed()),                   # Baseline: Matched
        ms_row(v("400001"), keys=False, Status="Closed"),                                         # duplicate of row 1 -> both Conflict
    ]
    return m2, manual


def _lo_statuses(tmp_path, data, manual):
    wb = G.create_base_workbook(data, [], manual, "LO", "TEST", "", "", [])
    src = tmp_path / "ms.xlsx"
    wb.save(src)
    lo = recalc.recalc(src, tmp_path / "lo")
    got = openpyxl.load_workbook(lo, data_only=True)
    ws = got["Manual State"]
    hdr = [x.value for x in ws[1]]
    col = hdr.index("MatchStatus")
    vals = [ws.cell(i + 2, col + 1).value or "" for i in range(len(manual))]
    first = len(G._a26c_layout_headers()) + 2
    counts = {ws.cell(r, first).value: ws.cell(r, first + 1).value for r in range(2, 14)}
    return vals, counts


def test_matchstatus_formula_equals_python_for_every_outcome(tmp_path):
    src, manual = _world()
    data = py(src, manual)
    want = G.manual_state_match_report(manual, data)["aligned_statuses"]
    assert want == [CONFLICT, LEGACY, STILL, CONFLICT, CONFLICT_ID, NLD, NLD, "", MATCHED, CONFLICT]
    got, counts = _lo_statuses(tmp_path, data, manual)
    assert got == want
    assert counts["Manual State rows in use"] == 9
    assert counts["Conflict - not applied (fix the row)"] == 4 and counts["Still detected - ID changed (re-link)"] == 1
    assert counts["Closures verified (Baseline)"] == 1


def test_rows_sorted_or_added_after_refresh_say_refresh_needed(tmp_path):
    """MatchStatus must not report a match it cannot vouch for: after a sort, the applied tokens point at other
    content (fingerprint mismatch) and an added row whose key is on a POAM was never seen by Power Query."""
    src, manual = _world()
    manual = manual[:9]                      # no duplicate: row 1 applied
    data = py(src, manual)
    assert G.manual_state_match_report(manual, data)["aligned_statuses"][0] == MATCHED
    r = one(data, "Vulnerability POAM", **{"Plugin ID": "400006"})
    moved = [manual[6], manual[1], manual[2], manual[3], manual[4], manual[5], manual[0], manual[7], manual[8],
             {"POAMRowKey": r["POAMRowKey"], "AssignedTo": "added after refresh"}]
    want = G.manual_state_match_report(moved, data)["aligned_statuses"]
    assert want[0] == REFRESH and want[6] == REFRESH and want[9] == REFRESH and want[1] == LEGACY
    got, _ = _lo_statuses(tmp_path, data, moved)
    assert got == want
