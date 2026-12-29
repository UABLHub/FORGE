#!/usr/bin/env python3
"""A27H (gate only; generator stays V25.1 LITE A27F). Replays on A27G (5b1d137).

Native evidence (Dev box 2026-12-29 13:16, A27F): T3 RefreshAll returned after 435 s with every
table rewritten (markers gone, exact counts) and the Executive Summary error-free and equal to
Python, but Application.CalculationState stayed 2 (xlPending) for 300 s after CalculateFull.
A27G treats "calculation done" as part of Refresh All completion, so that state would have
waited out the 1,800 s budget and failed.

1. In the T3 completion loop: when no QueryTable or OLEDB connection is refreshing and only the
   calculation state is xlPending, nudge Excel (CalculateUntilAsyncQueriesDone once, then
   Calculate each probe). If it is still xlPending after CALC_PENDING_GRACE seconds of
   continuous, repeatedly probed quiet, stop waiting and record calculation_pending_unresolved.
2. Verdict (D9: hard = Power Query health): a lone xlPending state with nothing refreshing is
   reported as an advisory with its evidence. Quiet is measured from the last drain or idle
   probe; recalc() marks progress every 30 s so the watchdog never sees a silent wait. Still hard: anything refreshing, probe errors,
   timeouts, xlCalculating, recalculation errors, Manual mode, and any real Excel error value.

Usage: python tools/patches/a27h_calc_pending.py [repo-root]. Refuses a second run.
"""
import sys
from pathlib import Path

TAG = "# a27h"
ANCHORS = (
    ("XL_CALC_AUTOMATIC, XL_CALC_DONE = -4105, 0\n",
     "XL_CALC_AUTOMATIC, XL_CALC_DONE = -4105, 0\n"
     "XL_CALC_PENDING = 2  # a27h\n"
     "CALC_PENDING_GRACE = 120  # a27h: seconds of quiet (nothing refreshing) before accepting xlPending\n"),
    ("        idle = probe(\"initial\")\n",
     "        idle = probe(\"initial\")\n"
     "        pending_since = None  # a27h\n"
     "        t3[\"calculation_pending_unresolved\"] = False\n"
     "        t3[\"calc_nudges\"] = 0\n"),
    ("            else:\n"
     "                point(\"REFRESH_ALL_WAIT\")\n"
     "                sleep(min(2.0, max(0.0, deadline - clock())))\n"
     "                idle = probe(\"wait\")\n",
     "            else:\n"
     "                if (not t3[\"still_refreshing\"] and t3.get(\"calculation_state\") == XL_CALC_PENDING\n"
     "                        and (not t3[\"async_drain_required\"] or t3[\"async_drain_completed\"])):  # a27h\n"
     "                    if pending_since is None:\n"
     "                        pending_since = clock()\n"
     "                    point(\"REFRESH_ALL_CALC_PENDING_NUDGE\", nudges=t3[\"calc_nudges\"])\n"
     "                    try:\n"
     "                        if t3[\"calc_nudges\"] == 0:\n"
     "                            excel.CalculateUntilAsyncQueriesDone()\n"
     "                        excel.Calculate()\n"
     "                    except Exception as exc:\n"
     "                        t3[\"calc_nudge_error\"] = str(exc)[:300]\n"
     "                    t3[\"calc_nudges\"] += 1\n"
     "                    if clock() - pending_since >= CALC_PENDING_GRACE:\n"
     "                        idle = probe(\"pending_final\")\n"
     "                        if not idle and not t3[\"still_refreshing\"] and t3.get(\"calculation_state\") == XL_CALC_PENDING:\n"
     "                            t3[\"calculation_pending_unresolved\"] = True\n"
     "                            point(\"REFRESH_ALL_CALC_PENDING_UNRESOLVED\", nudges=t3[\"calc_nudges\"])\n"
     "                            break\n"
     "                        continue\n"
     "                else:\n"
     "                    pending_since = None\n"
     "                point(\"REFRESH_ALL_WAIT\")\n"
     "                sleep(min(2.0, max(0.0, deadline - clock())))\n"
     "                idle = probe(\"wait\")\n"),
    ("    add(\"T3 final calculation state is xlDone\", t3.get(\"calculation_state\") == XL_CALC_DONE, str(t3.get(\"calculation_state\")))\n",
     "    if (t3.get(\"calculation_state\") == XL_CALC_PENDING and t3.get(\"calculation_pending_unresolved\") is True\n"
     "            and t3.get(\"still_refreshing\") == [] and not t3.get(\"probe_errors\")):  # a27h: D9 advisory\n"
     "        advisory(\"T3 final calculation state is xlDone\", False,\n"
     "                 f\"xlPending after {t3.get('calc_nudges')} nudges with nothing refreshing; error {t3.get('calc_nudge_error')}\")\n"
     "    else:\n"
     "        add(\"T3 final calculation state is xlDone\", t3.get(\"calculation_state\") == XL_CALC_DONE, str(t3.get(\"calculation_state\")))\n"),
    ("            add(f\"Executive Summary recalculated after {label}\", \"error\" not in got and got.get(\"calculation_state\") == XL_CALC_DONE\n"
     "                and got.get(\"calculation_mode\") == XL_CALC_AUTOMATIC, json.dumps({k: got.get(k) for k in (\"calculation_mode\", \"calculation_state\", \"seconds\", \"error\")}))\n",
     "            _rc = json.dumps({k: got.get(k) for k in (\"calculation_mode\", \"calculation_state\", \"seconds\", \"error\")})\n"
     "            if (\"error\" not in got and got.get(\"calculation_mode\") == XL_CALC_AUTOMATIC\n"
     "                    and got.get(\"calculation_state\") == XL_CALC_PENDING):  # a27h: lone xlPending is advisory (D9)\n"
     "                advisory(f\"Executive Summary recalculated after {label}\", False, _rc)\n"
     "            else:\n"
     "                add(f\"Executive Summary recalculated after {label}\", \"error\" not in got and got.get(\"calculation_state\") == XL_CALC_DONE\n"
     "                    and got.get(\"calculation_mode\") == XL_CALC_AUTOMATIC, _rc)\n"),
    ("                t3[\"async_drain_completed\"] = True\n"
     "                point(\"REFRESH_ALL_ASYNC_DRAIN_DONE\")\n",
     "                t3[\"async_drain_completed\"] = True\n"
     "                pending_since = None  # a27h: quiet is measured after the last drain\n"
     "                point(\"REFRESH_ALL_ASYNC_DRAIN_DONE\")\n"),
    ("                point(\"REFRESH_ALL_QUIET_WAIT\")\n",
     "                pending_since = None  # a27h: an idle probe ends any pending interval\n"
     "                point(\"REFRESH_ALL_QUIET_WAIT\")\n"),
    ("            while int(excel.CalculationState) != XL_CALC_DONE and time.monotonic() - t0 < 300:\n"
     "                time.sleep(0.5)\n",
     "            next_mark = time.monotonic() + 30  # a27h: keep the watchdog informed during the wait\n"
     "            while int(excel.CalculationState) != XL_CALC_DONE and time.monotonic() - t0 < 300:\n"
     "                time.sleep(0.5)\n"
     "                if time.monotonic() >= next_mark:\n"
     "                    mark(\"RECALC_WAIT\", test=label, seconds=round(time.monotonic() - t0))\n"
     "                    next_mark += 30\n"),
)


def main():
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
    target = root / "tools" / "dev_workflow_gate.py"
    try:
        text = target.read_text(encoding="utf-8").replace("\r\n", "\n")
        if "XL_CALC_PENDING = 2  # a27h" in text:
            raise ValueError("already applied: a27h")
        if "def run_refresh_all(" not in text:
            raise ValueError("base is not the A27G gate")
        for i, (old, new) in enumerate(ANCHORS, 1):
            if text.count(old) != 1:
                raise ValueError(f"anchor {i} not present exactly once")
            text = text.replace(old, new, 1)
    except (OSError, ValueError) as exc:
        print(f"a27h refused: {exc}", file=sys.stderr)
        return 1
    target.write_text(text, encoding="utf-8", newline="\n")
    print("a27h applied: tools/dev_workflow_gate.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
