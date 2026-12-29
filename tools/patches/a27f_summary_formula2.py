#!/usr/bin/env python3
"""A27F: write the Executive Summary distinct-count formulas with Range.Formula2.

Native Dev run 2026-12-29 10:53 (A27E, 2b812ae): every query loaded and 79 of 86 summary
values matched, but the 7 distinct-count cells (B59-B64, B66) showed #N/A / #VALUE!.
Cause: COM Range.Formula enters a legacy formula, so dynamic-array Excel added implicit
intersection (tbl[[#This Row],[col]]) to MATCH's lookup_value; on the summary sheet there is
no "this row". Range.Formula2 keeps array semantics. Without Formula2 (pre-dynamic-array Excel)
the fallback is FormulaArray (CSE), then Formula. Gemini confirmed the diagnosis natively (sure).

Replay on track-a/rc87-hardening at 2b812ae. Usage: python tools/patches/a27f_summary_formula2.py [repo-root]
Refuses a second run and any base it does not recognise.
"""
import sys
from pathlib import Path

ANCHORS = (
    ("VERSION = 'V25.1 LITE A27E'\nBUILD_NAME = 'FORGE Lite V25.1 A27E - RC2: D9 Power Query health gate,",
     "VERSION = 'V25.1 LITE A27F'\nBUILD_NAME = 'FORGE Lite V25.1 A27F - RC2: summary distinct counts written with Formula2; D9 Power Query health gate,"),
    ("DISPLAY_VERSION = 'V25.1 A27E'", "DISPLAY_VERSION = 'V25.1 A27F'"),
    ("        for addr, formula in formulas.items():\n            ws.Range(addr).Formula = formula\n",
     "        for addr, formula in formulas.items():\n"
     "            try:  # a27f: Formula2 = array semantics; Formula would gain implicit intersection\n"
     "                ws.Range(addr).Formula2 = formula\n"
     "            except Exception:  # Excel without Formula2 (pre-dynamic-array): enter as an array formula\n"
     "                try:\n"
     "                    ws.Range(addr).FormulaArray = formula\n"
     "                except Exception:  # FormulaArray is limited to 255 characters\n"
     "                    ws.Range(addr).Formula = formula\n"),
)


def main():
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
    target = root / "src" / "forge_lite.py"
    try:
        text = target.read_text(encoding="utf-8").replace("\r\n", "\n")
        if "VERSION = 'V25.1 LITE A27F'" in text:
            raise ValueError("already applied: A27F")
        for i, (old, new) in enumerate(ANCHORS, 1):
            if text.count(old) != 1:
                raise ValueError(f"anchor {i} not present exactly once (base must be A27E)")
            text = text.replace(old, new, 1)
    except (OSError, ValueError) as exc:
        print(f"a27f refused: {exc}", file=sys.stderr)
        return 1
    target.write_text(text, encoding="utf-8", newline="\n")
    print("a27f applied: V25.1 LITE A27F (src/forge_lite.py)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
