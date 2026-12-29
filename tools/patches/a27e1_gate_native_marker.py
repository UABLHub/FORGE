#!/usr/bin/env python3
"""A27E.1 (D9 gate follow-up; tools/dev_workflow_gate.py only, generator unchanged).
Replay on rc2/a27e-int after A27E (d1cdb96). No external dependencies.
Usage: python tools/patches/a27e1_gate_native_marker.py [repository-root]
1. T3 marker on a zero-row query table: write into the table's own insert row first
   (lo.Range.Cells(2,1), the write the A25C gate made natively with 0-row tables),
   then ListRows.Add, then Resize. The marker must still land inside DataBodyRange.
2. QueryTable.Refresh: only an explicit False return is an error (exceptions still are).
3. Raw Source must load rows whenever the build saw input files (hard), even when the
   Python lane predicts 0 rows.
Refuses a second run and any base it does not recognise.
"""
import sys
from pathlib import Path

TAG = "# a27e1"
ANCHORS = (
    ("                    if lo.DataBodyRange is None:\n"
     "                        try:\n"
     "                            lo.ListRows.Add()\n"
     "                        except Exception:\n"
     "                            if lo.DataBodyRange is None:\n",
     "                    if lo.DataBodyRange is None:  # a27e1: insert-row write first (proven natively in A25C)\n"
     "                        try:\n"
     "                            lo.Range.Cells(2, 1).Value = sentinel_value\n"
     "                        except Exception:\n"
     "                            pass\n"
     "                    if lo.DataBodyRange is None:\n"
     "                        try:\n"
     "                            lo.ListRows.Add()\n"
     "                        except Exception:\n"
     "                            if lo.DataBodyRange is None:\n"),
    ("                if result not in (True, 1):\n",
     "                if result is False:  # a27e1: only an explicit False is a failed refresh\n"),
    ("    def count_health(label, q, actual, predicted):\n"
     "        valid = isinstance(actual, int) and not isinstance(actual, bool) and actual >= 0\n"
     "        add(f\"{label} {q} has readable nonnegative row count\", valid, actual)\n"
     "        if isinstance(predicted, int) and predicted > 0:\n",
     "    _a27e1_files = (rep.get(\"build_input_safety\") or {}).get(\"input_files\") if isinstance(rep.get(\"build_input_safety\"), dict) else None\n"
     "    _a27e1_raw_needed = isinstance(_a27e1_files, int) and not isinstance(_a27e1_files, bool) and _a27e1_files > 0  # a27e1\n"
     "\n"
     "    def count_health(label, q, actual, predicted):\n"
     "        valid = isinstance(actual, int) and not isinstance(actual, bool) and actual >= 0\n"
     "        add(f\"{label} {q} has readable nonnegative row count\", valid, actual)\n"
     "        if q == \"qry_RawSource\" and _a27e1_raw_needed and not (isinstance(predicted, int) and predicted > 0):  # a27e1\n"
     "            add(f\"{label} {q} is nonempty when the build saw input files\", valid and actual > 0,\n"
     "                f\"Excel {actual}; input files {_a27e1_files}\")\n"
     "        if isinstance(predicted, int) and predicted > 0:\n"),
)


def main():
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
    target = root / "tools" / "dev_workflow_gate.py"
    try:
        text = target.read_text(encoding="utf-8").replace("\r\n", "\n")
        if TAG in text:
            raise ValueError("already applied: a27e1")
        if 'GATE_SCHEMA = "forge-dev-gate/3"' not in text:
            raise ValueError("base is not the A27E gate")
        for i, (old, new) in enumerate(ANCHORS, 1):
            if text.count(old) != 1:
                raise ValueError(f"anchor {i} not present exactly once")
            text = text.replace(old, new, 1)
    except (OSError, ValueError) as exc:
        print(f"a27e1 refused: {exc}", file=sys.stderr)
        return 1
    target.write_text(text, encoding="utf-8", newline="\n")
    print("a27e1 applied: tools/dev_workflow_gate.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
