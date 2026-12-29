"""A27H: a lone xlPending after Refresh All (nothing refreshing) ends the wait and is advisory (D9)."""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_a27g_t3_refresh import FakeT3  # noqa: E402
from gate_fixture import EXP, complete_report, gate  # noqa: E402


def test_pending_forever_with_nothing_refreshing_completes_after_grace():
    h = FakeT3(calc=lambda t: 2, budget=600)
    assert h.run() is True, h.t3
    assert h.t3["calculation_pending_unresolved"] is True and h.t3["calc_nudges"] >= 1
    assert h.t3["completion_verified"] and not h.t3["timed_out"] and h.t3["still_refreshing"] == []
    inspect_at = next(x for x in h.log if x[0] == "inspect")[1]
    assert gate.CALC_PENDING_GRACE <= inspect_at < 600
    assert h.kinds().count("drain") == 1  # CalculateUntilAsyncQueriesDone once, not per probe
    h.assert_main_thread_only()


def test_pending_that_clears_is_ordinary_completion():
    h = FakeT3(calc=lambda t: 2 if t < 10 else 0, budget=600)
    assert h.run() is True
    assert h.t3["calculation_pending_unresolved"] is False and h.t3["calculation_state"] == gate.XL_CALC_DONE


def test_pending_while_a_table_still_refreshes_is_never_accepted():
    h = FakeT3(busy=lambda t: True, calc=lambda t: 2, budget=300)
    assert h.run() is False  # run_refresh_all reports failure, it does not raise
    assert h.t3["timed_out"] is True and not h.t3.get("calculation_pending_unresolved")
    assert not h.t3["completion_verified"] and "inspect" not in h.kinds()


def test_calculating_state_is_never_accepted():
    h = FakeT3(calc=lambda t: 1, budget=300)
    assert h.run() is False  # run_refresh_all reports failure, it does not raise
    assert h.t3["timed_out"] is True and not h.t3.get("calculation_pending_unresolved")
    assert not h.t3["completion_verified"] and "inspect" not in h.kinds()


def _verdict(mutate):
    r = complete_report()
    mutate(r)
    res = gate.verdict(r, EXP, 180, 2400, gate.A24_ORDER, gate.CONNECTION_ONLY, strict_phase=True)
    return {c["check"]: c for c in res}


def test_verdict_lone_pending_is_advisory_but_other_states_stay_hard():
    def pending(r):
        r["tests"]["T3_refresh_all"].update(calculation_state=2, calculation_pending_unresolved=True, calc_nudges=60)
        r["exec_summary_by_phase"]["T3_refresh_all"].update(calculation_state=2)
    c = _verdict(pending)
    assert c["T3 final calculation state is xlDone"]["severity"] == "advisory"
    assert c["Executive Summary recalculated after T3_refresh_all"]["severity"] == "advisory"
    assert not [x for x in gate.hard_failures(list(c.values()))]

    def pending_without_flag(r):
        r["tests"]["T3_refresh_all"].update(calculation_state=2)
    c = _verdict(pending_without_flag)
    assert c["T3 final calculation state is xlDone"]["severity"] == "hard" and not c["T3 final calculation state is xlDone"]["pass"]

    def calculating(r):
        r["exec_summary_by_phase"]["T3_refresh_all"].update(calculation_state=1)
    c = _verdict(calculating)
    assert c["Executive Summary recalculated after T3_refresh_all"]["severity"] == "hard"
    assert not c["Executive Summary recalculated after T3_refresh_all"]["pass"]

    def errors_still_hard(r):
        r["tests"]["T3_refresh_all"].update(calculation_state=2, calculation_pending_unresolved=True)
        r["exec_summary_by_phase"]["T3_refresh_all"].update(calculation_state=2, used_range_error_cells=1)
    c = _verdict(errors_still_hard)
    bad = [x["check"] for x in gate.hard_failures(list(c.values()))]
    assert any("no actual Excel error cells (T3_refresh_all" in b for b in bad), bad


def test_patch_refuses_second_run():
    p = subprocess.run([sys.executable, str(ROOT / "tools" / "patches" / "a27h_calc_pending.py"), str(ROOT)],
                       capture_output=True, text=True, timeout=30)
    assert p.returncode == 1 and "already applied" in p.stderr
