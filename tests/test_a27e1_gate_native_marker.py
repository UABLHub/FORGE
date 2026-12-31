"""a27e1: zero-row marker uses the insert row first; Refresh return; Raw Source must load."""
import ast
import inspect
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import dev_workflow_gate as gate  # noqa: E402


class Body:
    def __init__(self):
        self.value = None

    def ClearContents(self):
        self.value = None

    def Cells(self, i, j):
        assert (i, j) == (1, 1)
        body = self

        class C:
            Row, Column = 2, 1

            @property
            def Value(self):
                return body.value

            @Value.setter
            def Value(self, v):
                body.value = v
        return C()

    @property
    def Value(self):
        return self.value


class InsertRowLO:
    """Empty query table: ListRows.Add and Resize are refused, the insert-row write expands it."""
    def __init__(self):
        self.DataBodyRange = None
        lo = self

        def add():
            raise RuntimeError("This can't be done on a table that has an external data range")
        self.ListRows = SimpleNamespace(Add=add)

        class InsertCell:
            @property
            def Value(self):
                return None

            @Value.setter
            def Value(self, v):
                lo.DataBodyRange = Body()
                lo.DataBodyRange.value = v

        class Rng:
            Rows = SimpleNamespace(Count=2)
            Columns = SimpleNamespace(Count=3)

            def Cells(self, i, j):
                assert (i, j) == (2, 1)
                return InsertCell()

            def Resize(self, *a):
                raise RuntimeError("resize refused")
        self.Range = Rng()

    def Resize(self, *a):
        raise RuntimeError("resize refused")


def _helpers(lo, marker, report):
    ns = {"table": lambda *_: lo, "order": [("qry_NeedsClassification", "Needs Classification", "tblNeedsClassification")],
          "report": report, "sentinel_value": marker, "sentinel_origins": {}}
    child = ast.parse(inspect.getsource(gate.child)).body[0]
    for name in ("body_values", "clear_tables"):
        node = next(n for n in child.body if isinstance(n, ast.FunctionDef) and n.name == name)
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<gate helper>", "exec"), ns)
    return ns


def test_marker_planted_via_insert_row_when_listrows_add_is_refused():
    lo, report = InsertRowLO(), {"errors": []}
    marker = gate.SENTINEL + "a27e1"
    ns = _helpers(lo, marker, report)
    assert ns["clear_tables"](None, sentinel=True) == {"qry_NeedsClassification": True}
    assert lo.DataBodyRange.Value == marker
    assert report["errors"] == []


def test_refresh_return_rule_and_raw_source_rule_in_source():
    src = inspect.getsource(gate)
    assert "if result is False:" in src and "result not in (True, 1)" not in src
    assert "is nonempty when the build saw input files" in src


def test_patch_refuses_second_run():
    p = subprocess.run([sys.executable, str(ROOT / "tools" / "patches" / "a27e1_gate_native_marker.py"), str(ROOT)],
                       capture_output=True, text=True)
    assert p.returncode == 1 and "already applied" in p.stderr


def test_raw_source_zero_is_hard_when_build_saw_files_even_if_python_predicts_zero():
    import copy
    from gate_fixture import EXP, complete_report
    exp = dict(EXP, qry_RawSource=0)
    r = complete_report()
    r.setdefault("build_input_safety", {})["input_files"] = 3
    for ph in gate.PHASES:
        r["native_health_by_phase"][ph]["qry_RawSource"]["rows"] = 0
        r["native_health_by_phase"][ph]["qry_RawSource"]["source_data_rows"] = 0
        if ph == gate.PHASES[2]:
            r["tests"][ph]["counts"]["qry_RawSource"] = 0
        else:
            next(s for s in r["tests"][ph] if s["query"] == "qry_RawSource")["rows"] = 0
    res = gate.verdict(r, exp, 180, 2400, gate.A24_ORDER, gate.CONNECTION_ONLY, strict_phase=True)
    assert any("nonempty when the build saw input files" in c["check"] for c in gate.hard_failures(res))
    r2 = copy.deepcopy(r)
    r2["build_input_safety"]["input_files"] = 0
    res2 = gate.verdict(r2, exp, 180, 2400, gate.A24_ORDER, gate.CONNECTION_ONLY, strict_phase=True)
    assert not any("nonempty when the build saw input files" in c["check"] for c in gate.hard_failures(res2))
    assert all(any(f"native Raw Source contains at least one imported data row ({ph})" == c["check"]
                   for c in gate.hard_failures(res2)) for ph in gate.PHASES)
