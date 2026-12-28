"""a27a R1 MAJOR-5 and contracts: no dropdowns on query-loaded sheets (static and COM), a note pointing to
Manual State, hidden link columns, the operator columns, and the a27a integrity checks."""
import inspect
import subprocess
import sys
from pathlib import Path

import openpyxl

from test_rules import COMP_HEADERS, GEN, VULN_HEADERS, _load_generator, comp, static_workbook, vuln, write_csv

G = _load_generator()
Q = G.build_pq_queries(Path("."))
POAM_SHEETS = ("Vulnerability POAM", "Compliance POAM", "Application POAM", "Compliance Baseline")


def _build(tmp_path):
    inp, out = tmp_path / "in", tmp_path / "out"
    inp.mkdir()
    write_csv(inp / "v.csv", VULN_HEADERS, [vuln("19506", "High")])
    write_csv(inp / "c.csv", COMP_HEADERS, [comp("900001", "High", "FAILED"), comp("900002", "Low", "PASSED")])
    r = subprocess.run([sys.executable, "-B", str(GEN), "--input-dir", str(inp), "--out-dir", str(out), "--run-id", "UI",
                        "--environment", "TEST", "--static-only"], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    return openpyxl.load_workbook(static_workbook(out))


def test_query_loaded_sheets_have_no_dropdowns_but_a_note(tmp_path):
    wb = _build(tmp_path)
    for s in POAM_SHEETS:
        ws = wb[s]
        dvs = ws.data_validations.dataValidation
        assert dvs and all(dv.type in (None, "none") for dv in dvs), [(dv.type, dv.formula1) for dv in dvs]
        assert any(dv.showInputMessage and "Manual State" in (dv.prompt or "") for dv in dvs)
        assert ws["A1"].comment is not None and "Manual State" in ws["A1"].comment.text
        hdr = [c.value for c in ws[1]]
        for h in G.A27A_HIDDEN:
            assert ws.column_dimensions[openpyxl.utils.get_column_letter(hdr.index(h) + 1)].hidden, (s, h)
        if s != "Compliance Baseline":
            assert not ws.column_dimensions[openpyxl.utils.get_column_letter(hdr.index("StableIdentity") + 1)].hidden
        assert len(ws.conditional_formatting) > 0   # colours and the amber rule stay
    ms = wb["Manual State"]
    assert any(dv.type == "list" and "In Progress" in dv.formula1 for dv in ms.data_validations.dataValidation)
    hdr = [c.value for c in ms[1]]
    assert hdr[:len(G.MANUAL_STATE_HEADERS) + 3] == G.MANUAL_STATE_HEADERS + ["MatchKey", "MatchFingerprint", "MatchStatus"]
    assert G.MANUAL_STATE_HEADERS[-3:] == ["ClosureDate", "POAM ID", "StableIdentity"]
    assert G.MANUAL_STATE_HEADERS[:15][0] == "FindingKey" and len(G.MANUAL_STATE_HEADERS) == 18   # old 15/17-column blocks paste in place


def test_com_visuals_add_an_input_note_not_a_list():
    src = inspect.getsource(G._apply_table_doctrine_com)
    assert "_a27a_input_note_com(rng)" in src and "rng.Validation.Add(3, 1, 1" not in src

    class V:
        def __init__(self):
            self.calls, self.attrs = [], {}

        def Delete(self):
            self.calls.append("Delete")

        def Add(self, *a, **k):
            self.calls.append(("Add", a, k))

        def __setattr__(self, k, v):
            if k in ("calls", "attrs"):
                object.__setattr__(self, k, v)
            else:
                self.attrs[k] = v

    class R:
        Validation = V()
    G._a27a_input_note_com(R)
    assert ("Add", (0, 1, 1), {}) in R.Validation.calls
    assert R.Validation.attrs["ShowInput"] is True and "Manual State" in R.Validation.attrs["InputMessage"]


def test_com_reapplies_formulas_and_poam_notes():
    log, marks = [], []

    class Rng:
        def __init__(self, addr):
            self.addr = addr

        def __setattr__(self, k, v):
            if k in ("Formula", "Value"):
                log.append((self.addr, k, v))
            object.__setattr__(self, k, v)

        def ClearComments(self):
            pass

        def AddComment(self, text):
            log.append((self.addr, "Comment", text))

    class LO:
        def ListColumns(self, name):
            return type("LC", (), {"DataBodyRange": Rng(name)})()

    class WS:
        def __init__(self, name):
            self.name = name

        def ListObjects(self, name):
            return LO()

        def Range(self, addr):
            return Rng(self.name + "!" + addr if addr == "A1" else addr)

    class WB:
        def Worksheets(self, name):
            return WS(name)
    G._a26c_post_load_formulas_com(WB(), lambda stage, **kw: marks.append(stage))
    f = G.a26c_manual_state_formulas()
    assert all((c, "Formula", f[c]) in log for c in ("MatchKey", "MatchFingerprint", "MatchStatus"))
    assert marks == ["A26C_MANUAL_STATE_FORMULAS_DONE"]
    assert all((s + "!A1", "Comment", G.A27A_POAM_NOTE) in log for s in POAM_SHEETS)


def test_formulas_contract():
    f = G.a26c_manual_state_formulas()
    st = f["MatchStatus"]
    assert "INDIRECT" not in st and "_xlfn" not in st and len(st) < 8000
    for t in ("tblVulnerabilityPOAM", "tblCompliancePOAM", "tblApplicationPOAM", "tblComplianceBaseline"):
        assert f"COUNTIFS({t}[ManualStateRow]," in st and f"COUNTIF({t}[ManualStateNotes]," in st
    assert "EXACT(tblVulnerabilityPOAM[POAM ID]" not in st and "tblComplianceBaseline[POAMRowKey]" not in st
    for name, body in Q.items():
        assert all(c not in body for c in G.A26C_MANUAL_FORMULA_HEADERS), name


def test_a27a_integrity_checks_all_pass():
    checks = G._a26c_integrity_checks(Q)
    assert checks and all(v is True for v in checks.values()), {k: v for k, v in checks.items() if v is not True}
    gate = G._clean_build_integrity_gate()
    assert gate["release_status"] == "RELEASABLE_PENDING_DEV_BOX_GATES"
