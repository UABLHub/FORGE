"""A27F: summary distinct-count formulas are entered with Formula2 (native run 2026-12-29 showed #N/A/#VALUE!)."""
import inspect
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import forge_lite as fl  # noqa: E402


class Rng:
    def __init__(self, log, addr, has_formula2=True):
        self.__dict__.update(log=log, addr=addr, has2=has_formula2)

    def __setattr__(self, name, value):
        if name in ("Formula2", "FormulaArray") and not self.has2:
            raise AttributeError(name)
        self.log.append((self.addr, name, value))


def _apply(has_formula2):
    log = []
    ws = type("WS", (), {"Range": lambda self, a: Rng(log, a, has_formula2)})()
    wb = type("WB", (), {"Worksheets": lambda self, n: ws})()
    formulas = {f"B{i}": f"=1+{i}" for i in range(len(fl.A27C_DIRECT_METRIC_KEYS))}
    fl._a27c_post_load_summary_formulas_com(wb, formulas)
    return log, formulas


def test_distinct_formulas_use_formula2():
    log, formulas = _apply(True)
    assert {(a, n) for a, n, _ in log} == {(a, "Formula2") for a in formulas}


def test_falls_back_to_formula_without_formula2():
    log, formulas = _apply(False)
    assert {(a, n) for a, n, _ in log} == {(a, "Formula") for a in formulas}


def test_version_and_patch_refuses_second_run():
    assert fl.VERSION == "V25.1 LITE A28A"
    target = ROOT / "src" / "forge_lite.py"
    before = target.read_bytes()
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "patches" / "a27f_summary_formula2.py"), str(ROOT)],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 1 and "a27f refused:" in r.stderr
    assert "already applied" in r.stderr or "base must be A27E" in r.stderr
    assert target.read_bytes() == before
