"""A27G: execute workflow-gate helpers with fake Excel/COM, not Power Query.

T3 must checkpoint before a potentially blocking COM call, keep its heartbeat alive across
ordinary Windows file locks, wait for async work genuinely to finish, and fail without
positive completion evidence. These tests do not certify native Excel.
"""
import ast
import inspect
import json
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from gate_fixture import EXP, complete_report, gate


P3 = gate.PHASES[2]
ORDER = gate.A24_ORDER
FIRST = ORDER[0][0]


def failed(rep):
    return [c["check"] for c in gate.hard_failures(gate.verdict(
        rep, EXP, 180, 2400, ORDER, gate.CONNECTION_ONLY, strict_phase=True))]


class FakeClock:
    """Monotonic clock with deterministic advancement; no real sleep in barrier tests."""

    def __init__(self, now=0):
        self.now = now
        self.sleeps = []

    def monotonic(self):
        return self.now

    def time(self):
        return 10000 + self.now

    def sleep(self, seconds):
        assert seconds >= 0
        self.sleeps.append(seconds)
        self.now += seconds


def extract_child_helpers(names, ns):
    """Execute actual nested child functions with fake dependencies, never a copied implementation."""
    child = ast.parse(inspect.getsource(gate.child)).body[0]
    for name in names:
        found = [n for n in ast.walk(child) if isinstance(n, ast.FunctionDef) and n.name == name]
        assert len(found) == 1, name
        exec(compile(ast.Module(body=found, type_ignores=[]), "<real gate child helper>", "exec"), ns)
    return ns


def test_total_budget_uses_original_refresh_start_not_latest_heartbeat():
    # Repeated healthy heartbeats refresh inactivity only; they cannot reset the T3 hard deadline.
    start = 500
    for now in (510, 530, 550, 560):
        assert not gate.timeout_reason(now, now - 0.1, start, 15, 60)
    assert "hard budget" in gate.timeout_reason(560.001, 560, start, 15, 60)
    assert "STALLED" in gate.timeout_reason(540, 500, start, 15, 60)


@pytest.mark.parametrize("mutation", [
    lambda t: t.update(error="RefreshAll COM failed"),
    lambda t: t.update(still_refreshing=[FIRST]),
    lambda t: t.update(probe_errors=["QueryTable.Refreshing unreadable"]),
    lambda t: t.update(sentinel_left=[FIRST]),
    lambda t: t["sentinel_planted"].update({FIRST: False}),
    lambda t: t.update(seconds=2401),
])
def test_t3_failure_evidence_is_never_downgraded_to_advisory(mutation):
    rep = complete_report()
    mutation(rep["tests"][P3])
    assert failed(rep), "native T3 failures are hard"


def test_heartbeat_survives_repeated_windows_replace_locks_and_recovers(tmp_path, monkeypatch):
    """Force actual atomic_json retries to exhaust once, then recover on a later heartbeat."""
    clock = FakeClock()
    main_progress = tmp_path / "main-progress.json"
    heartbeat = tmp_path / "heartbeat.json"
    main_progress.write_text('{"stage":"main-thread mark"}', encoding="utf-8")
    real_replace = Path.replace
    attempts = []

    def fail_first_replaces(path, target):
        attempts.append(str(target))
        # More failures than the atomic writer's per-attempt retry budget.
        if len(attempts) <= 15:
            raise PermissionError("simulated Win32 sharing violation")
        return real_replace(path, target)

    monkeypatch.setattr(Path, "replace", fail_first_replaces)
    monkeypatch.setattr(gate.time, "sleep", clock.sleep)

    class Stop:
        n = 0

        def is_set(self):
            return self.n >= 4

        def wait(self, n):
            self.n += 1
            clock.sleep(n)
            return self.is_set()

    gate.refresh_heartbeat(heartbeat, Stop(), 0, interval=1, clock=clock.monotonic, writer=gate.atomic_json)
    assert len(attempts) > 15
    assert isinstance(json.loads(heartbeat.read_text(encoding="utf-8")), dict)
    assert json.loads(main_progress.read_text(encoding="utf-8")) == {"stage": "main-thread mark"}
    assert all(p == str(heartbeat) for p in attempts), attempts


class Background:
    def __init__(self, mode="normal"):
        self.mode = mode
        self.value = False
        self.sets = []

    @property
    def BackgroundQuery(self):
        if self.mode == "unsupported":
            raise AttributeError("BackgroundQuery unsupported for this connection")
        return self.value

    @BackgroundQuery.setter
    def BackgroundQuery(self, value):
        self.sets.append(value)
        if self.mode == "unsupported":
            raise RuntimeError("COM property not writable")
        if self.mode != "sticky":  # fake COM accepts the setter, but fails to change the property
            self.value = value


def test_background_query_opt_in_is_read_back_and_unsupported_properties_are_reported():
    calls = []
    qt0, db0 = Background(), Background("sticky")
    qt1, db1 = Background("sticky"), Background("unsupported")
    qt0.WorkbookConnection = SimpleNamespace(OLEDBConnection=db0)
    qt1.WorkbookConnection = SimpleNamespace(OLEDBConnection=db1)
    q1, q2 = ORDER[:2]
    tables = {q1[2]: SimpleNamespace(QueryTable=qt0), q2[2]: SimpleNamespace(QueryTable=qt1)}
    res = gate.configure_background_queries(None, [q1, q2], lambda w,s,t: tables[t],
                                           lambda stage, **kw: calls.append((stage, kw)), enable=True)
    assert set(res) == {q1[0], q2[0]}
    assert res[q1[0]]["query_table"]["before"] is False and res[q1[0]]["query_table"]["after"] is True
    assert res[q1[0]]["oledb"]["after"] is False     # read-back, not claiming setter success
    assert res[q2[0]]["query_table"]["after"] is False
    assert res[q2[0]]["oledb"]["errors"]
    assert qt0.sets == [True] and qt1.sets == [True] and db0.sets == [True]
    assert calls, "COM access is bracketed by progress checkpoints"
    qt, db = Background(), Background()
    qt.WorkbookConnection = SimpleNamespace(OLEDBConnection=db)
    initial = gate.configure_background_queries(None, [q1], lambda *_: SimpleNamespace(QueryTable=qt),
                                               lambda *a, **k: None, enable=False)
    assert qt.sets == db.sets == []
    assert initial[q1[0]]["query_table"]["before"] is False
    assert initial[q1[0]]["query_table"]["after"] is False


class FakeT3:
    """Test harness for the real RefreshAll orchestrator, using only fake COM objects.

    busy/calc are functions of monotonic time; no fake thread touches COM.
    All reads and calls log thread identity so a background COM call is visible.
    """

    def __init__(self, busy=lambda t: False, calc=lambda t: 0, *, launch_error=False,
                 drain_error=False, launch_seconds=0, drain_seconds=0, budget=30):
        self.clock = FakeClock()
        self.main = threading.get_ident()
        self.log = []
        self.checkpoints = []
        self.t3 = {}
        self.budget = budget
        self._busy, self._calc = busy, calc
        self.launch_error, self.drain_error = launch_error, drain_error
        self.launch_seconds, self.drain_seconds = launch_seconds, drain_seconds
        h = self

        class Qt:
            @property
            def Refreshing(self):
                value = h._busy(h.clock.now)
                h.record("refreshing", value)
                return value

        class Excel:
            @property
            def CalculationState(self):
                value = h._calc(h.clock.now)
                h.record("calc", value)
                return value

            def Calculate(self):  # a27h: the pending-state nudge calls Application.Calculate once
                h.record("calculate")
                if getattr(h, "calculate_error", False):
                    raise RuntimeError("Calculate failed")
                hook = getattr(h, "on_calculate", None)
                if hook:
                    hook()

            def CalculateUntilAsyncQueriesDone(self):
                h.record("drain")
                h.clock.now += h.drain_seconds
                if h.drain_error:
                    raise RuntimeError("CalculateUntilAsyncQueriesDone failed")

        class Wb:
            def RefreshAll(self):
                h.record("launch")
                # A pre-launch checkpoint must exist before the potentially blocking call.
                assert h.checkpoints
                h.clock.now += h.launch_seconds
                if h.launch_error:
                    raise RuntimeError("RefreshAll failed")

        self.qt = Qt()
        self.qt.WorkbookConnection = SimpleNamespace(OLEDBConnection=SimpleNamespace(Refreshing=False))
        self.excel, self.wb = Excel(), Wb()

    def record(self, kind, value=None):
        self.log.append((kind, self.clock.now, value, threading.get_ident()))

    def checkpoint(self, stage, **kw):
        from copy import deepcopy
        self.checkpoints.append((stage, self.clock.now, kw, deepcopy(self.t3), threading.get_ident()))

    def table(self, wb, sheet, name):
        assert wb is self.wb
        return SimpleNamespace(QueryTable=self.qt)

    def inspect(self, *args, **kwargs):
        self.record("inspect")
        self.t3.update({"counts": {FIRST: 5}, "sentinel_left": [], "bindings_after": {}})

    def run(self, **kwargs):
        return gate.run_refresh_all(self.wb, self.excel, ORDER[:1], self.table, self.t3,
                                    self.checkpoint, self.budget,
                                    inspect=self.inspect, clock=self.clock.monotonic,
                                    sleep=self.clock.sleep, **kwargs)

    def kinds(self):
        return [x[0] for x in self.log]

    def assert_main_thread_only(self):
        assert all(row[-1] == self.main for row in self.log)
        assert all(row[-1] == self.main for row in self.checkpoints)


def test_refreshall_initially_idle_then_delayed_start_is_not_misclassified_as_complete():
    # Fake initially reports no Refreshing flag; queued Excel work starts after one second
    # and takes another five seconds. Waiting for the delayed start and subsequent completion is essential.
    h = FakeT3(busy=lambda t: 0.5 <= t < 6, calc=lambda t: 1 if 0.5 <= t < 6 else 0)
    assert h.run(background=True) is True, h.t3
    assert h.kinds().count("launch") == 1 and h.kinds().count("drain") >= 1
    assert any(x[0] == "refreshing" and x[2] is True for x in h.log), h.log
    assert any(x[0] == "calc" and x[2] == 1 for x in h.log), h.log
    inspect = next(x for x in h.log if x[0] == "inspect")
    assert inspect[1] >= 6, h.log
    assert h.t3["complete"] and h.t3["completion_verified"] and h.t3["async_drain_completed"]
    assert h.t3["calculation_state"] == gate.XL_CALC_DONE
    assert not h.t3["still_refreshing"] and not h.t3["probe_errors"] and not h.t3["timed_out"]
    h.assert_main_thread_only()


def test_calculation_pending_even_if_querytables_are_idle_prevents_premature_inspection():
    h = FakeT3(calc=lambda t: 2 if t < 5 else 0)
    assert h.run() is True, h.t3
    assert any(x[0] == "calc" and x[2] == 2 for x in h.log)
    assert next(x for x in h.log if x[0] == "inspect")[1] >= 5
    h.assert_main_thread_only()


def test_sync_refresh_already_idle_avoids_unnecessary_drain_but_requires_quiet_confirmation():
    h = FakeT3()
    assert h.run() is True
    assert h.kinds().count("launch") == 1 and h.kinds().count("drain") == 0
    assert h.t3["refresh_mode"] == "as_built_sync" and h.t3["async_drain_required"] is False
    assert sum(k == "refreshing" for k in h.kinds()) >= 2, h.log
    assert h.clock.sleeps, "a single all-idle poll is not delayed-start proof"


def test_background_diagnostic_always_drains_even_if_first_poll_idle():
    h = FakeT3()
    assert h.run(background=True) is True
    assert h.kinds().count("launch") == 1 and h.kinds().count("drain") >= 1
    assert h.kinds().index("drain") < h.kinds().index("inspect")
    assert h.t3["refresh_mode"] == "diagnostic_background" and h.t3["async_drain_required"] is True


def test_sync_mode_that_actually_observes_busy_query_drains_and_waits():
    h = FakeT3(busy=lambda t: t < 5)
    assert h.run() is True, h.t3
    assert h.kinds().count("drain") >= 1
    assert next(x for x in h.log if x[0] == "inspect")[1] >= 5.


@pytest.mark.parametrize("settings", [
    {"launch_error": True},
    {"drain_error": True},
    {"launch_seconds": 31},
    {"drain_seconds": 31},
    {"busy": lambda t: True, "budget": 5},
    {"calc": lambda t: 1, "budget": 5},
])
def test_blocked_failed_or_timed_out_refresh_retains_partial_checkpoint(settings):
    h = FakeT3(**settings)
    assert h.run(background=True) is False, h.t3
    assert h.checkpoints
    assert h.t3.get("complete") is not True
    assert h.t3.get("error") or h.t3.get("timed_out") or not h.t3.get("completion_verified")
    # Even a mid-run timeout cannot fabricate positive completion evidence.
    assert h.t3.get("completion_verified") is not True
    assert any(c[2].get("refresh_active") is True for c in h.checkpoints), h.checkpoints
    h.assert_main_thread_only()


@pytest.mark.parametrize("key,bad", [
    ("refreshall_returned", False),
    ("refresh_mode", "diagnostic_background"),
    ("async_drain_required", None),
    ("completion_verified", False),
    ("complete", False),
    ("refresh_attempt_finished", False),
    ("calculation_state", 1),
    ("timed_out", True),
])
def test_positive_async_completion_evidence_is_required_for_pass(key, bad):
    r = complete_report()
    assert failed(r) == []
    r["tests"][P3][key] = bad
    assert failed(r)
    del r["tests"][P3][key]
    assert failed(r), f"missing {key} must not be treated as successful"


def test_watchdog_heartbeats_do_not_reset_hard_refresh_deadline():
    """Exercise parent progress-state tracking, including main-thread marks during the barrier."""
    # The parent may first observe a heartbeat rather than the launch mark. Its elapsed seconds
    # must reconstruct the already-spent part of the budget, and newer marks keep that origin.
    started, finished = gate.watchdog_refresh_message(100, None, False,
        {"stage": "REFRESH_ALL_RUNNING", "refresh_active": True, "seconds": 40})
    assert started == 60 and finished is False
    for now, msg in [
        (111, {"stage": "REFRESH_ALL_WAIT", "refresh_active": True, "seconds": 51}),
        (120, {"stage": "REFRESH_ALL_ASYNC_DRAIN", "refresh_active": True, "seconds": 60}),
        (121, {"stage": "REFRESH_ALL_RUNNING", "refresh_active": True, "seconds": 61}),
    ]:
        started, finished = gate.watchdog_refresh_message(now, started, finished, msg)
        assert started == 60 and finished is False
    assert "hard budget" in gate.timeout_reason(121, 121, started, 30, 60)
    # A stale heartbeat delivered after completion must not reopen the original completed run.
    started, finished = gate.watchdog_refresh_message(122, started, finished,
        {"stage": "REFRESH_ALL_COMPLETED", "refresh_active": False, "seconds": 62})
    assert started is None and finished is True
    started, finished = gate.watchdog_refresh_message(123, started, finished,
        {"stage": "REFRESH_ALL_RUNNING", "refresh_active": True, "seconds": 63})
    assert started is None and finished is True


def test_required_async_drain_must_complete_and_diagnostic_background_is_nonqualifying():
    r = complete_report()
    t3 = r["tests"][P3]
    t3.update(async_drain_required=True, async_drain_completed=False)
    assert failed(r)
    t3.update(async_drain_completed=True, refresh_mode="diagnostic_background")
    assert failed(r)


def unreadable(t):
    raise RuntimeError("provider read failed")


@pytest.mark.parametrize("settings", [{"busy": unreadable}, {"calc": unreadable}])
def test_querytable_or_calculation_state_unreadable_is_not_all_idle(settings):
    h = FakeT3(**settings)
    assert h.run() is False, h.t3
    assert not h.t3.get("completion_verified")
    assert h.t3.get("probe_errors"), h.t3


def test_optional_oledb_refreshing_probe_unavailable_does_not_replace_actual_qt_evidence():
    h = FakeT3()

    class OLEDB:
        @property
        def Refreshing(self):
            raise AttributeError("OLEDB Refreshing not supported by provider")

    h.qt.WorkbookConnection.OLEDBConnection = OLEDB()
    assert h.run() is True, h.t3
    assert h.t3["completion_verified"] and not h.t3["probe_errors"]


def test_main_thread_mark_uses_atomic_writer_that_recovers_from_transient_write_and_replace_errors(tmp_path, monkeypatch):
    progress = tmp_path / "main.json"
    clock = FakeClock()
    write_text, replace = Path.write_text, Path.replace
    attempts = {"write": 0, "replace": 0}

    def flaky_write(path, *a, **kw):
        attempts["write"] += 1
        if attempts["write"] <= 2:
            raise PermissionError("sharing violation writing temporary file")
        return write_text(path, *a, **kw)

    def flaky_replace(path, target):
        attempts["replace"] += 1
        if attempts["replace"] <= 3:
            raise PermissionError("sharing violation replacing progress file")
        return replace(path, target)

    monkeypatch.setattr(Path, "write_text", flaky_write)
    monkeypatch.setattr(Path, "replace", flaky_replace)
    monkeypatch.setattr(gate.time, "sleep", clock.sleep)
    ns = extract_child_helpers(["mark"], {"progress": progress, "time": clock, "atomic_json": gate.atomic_json})
    started_at = clock.time()
    ns["mark"]("REFRESH_ALL_ISSUE", seconds=2, refresh_active=True)
    marker = json.loads(progress.read_text(encoding="utf-8"))
    assert marker == {"stage": "REFRESH_ALL_ISSUE", "seconds": 2, "refresh_active": True, "t": started_at}
    assert attempts["write"] > 2 and attempts["replace"] > 3
    assert sorted(p.name for p in tmp_path.iterdir()) == ["main.json"], "no orphan temp files"


def test_real_heartbeat_thread_stays_off_com_and_final_checkpoint_survives_refresh_failure(tmp_path, monkeypatch):
    """The actual heartbeat worker runs while a main-thread COM call is blocked."""
    h = FakeT3()
    hb_file = tmp_path / "heartbeat.json"
    ready = threading.Event()
    writer_threads = []
    original = gate.refresh_heartbeat

    def heartbeat_writer(path, message):
        writer_threads.append(threading.get_ident())
        gate.atomic_json(path, message)
        ready.set()

    def short_heartbeat(path, stop, started, **kw):
        return original(path, stop, started, interval=0.01, writer=heartbeat_writer, **kw)

    def fail_after_heartbeat():
        h.record("launch")
        assert ready.wait(timeout=2), "heartbeat failed to write while the COM call was blocked"
        launch_checkpoint = h.checkpoints[-1]
        assert launch_checkpoint[2]["refresh_active"] is True
        assert launch_checkpoint[3]["refreshall_returned"] is False
        assert launch_checkpoint[3]["complete"] is False
        raise RuntimeError("simulated RefreshAll COM call failure")

    monkeypatch.setattr(gate, "refresh_heartbeat", short_heartbeat)
    h.wb.RefreshAll = fail_after_heartbeat
    assert h.run(heartbeat_path=hb_file) is False, h.t3
    h.assert_main_thread_only()
    assert writer_threads and all(t != h.main for t in writer_threads)
    last = h.checkpoints[-1]
    assert last[2]["refresh_active"] is False
    assert last[3]["complete"] is False
    assert last[3]["error"] and "simulated RefreshAll" in last[3]["error"]
    assert json.loads(hb_file.read_text(encoding="utf-8"))["refresh_active"] is False


def test_oledb_busy_even_when_querytable_idle_requires_drain():
    h = FakeT3()

    class OLEDB:
        @property
        def Refreshing(self):
            value = h.clock.now < 3
            h.record("oledb", value)
            return value

    h.qt.WorkbookConnection.OLEDBConnection = OLEDB()
    assert h.run() is True, h.t3
    assert h.t3["async_drain_required"] and h.t3["async_drain_completed"]
    assert h.kinds().count("drain") >= 1
    assert next(x for x in h.log if x[0] == "inspect")[1] >= 3
    h.assert_main_thread_only()


def test_actual_child_t3_checkpoint_persists_partial_state_before_mark(tmp_path):
    """Exercise extracted t3_checkpoint, including save-before-progress and active elapsed time."""
    partial = tmp_path / "partial.json"
    clock = FakeClock(now=6)
    t3 = {"refresh_active": True, "refresh_started_monotonic": 1, "complete": False,
          "refreshall_returned": False, "sentinel_planted": {FIRST: True}}
    report = {"tests": {P3: t3}}
    events = []

    def save_report():
        gate.atomic_json(partial, report)
        events.append("save_report")

    def mark(stage, **kw):
        events.append("mark")
        persisted = json.loads(partial.read_text(encoding="utf-8"))["tests"][P3]
        assert persisted["checkpoint"]["stage"] == stage
        assert persisted["complete"] is False
        assert persisted["checkpoint"]["seconds"] == kw["seconds"]

    ns = extract_child_helpers(["t3_checkpoint"], {
        "time": clock, "t3": t3, "report": report, "save_report": save_report, "mark": mark})
    ns["t3_checkpoint"]("REFRESH_ALL_ISSUE")
    assert events == ["save_report", "mark"]
    state = json.loads(partial.read_text(encoding="utf-8"))["tests"][P3]
    assert state["checkpoint"]["seconds"] == 5
    assert state["checkpoint"]["refresh_active"] is True
    assert state["refreshall_returned"] is False
    assert state["sentinel_planted"][FIRST] is True
