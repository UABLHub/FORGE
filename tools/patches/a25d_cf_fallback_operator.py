"""a25d: the amber 'unexpected value' conditional-format rule is actually added.

The A25C Dev run (2026-12-28 06:39) recorded the real COM error for all 15 columns:
(-2147352567 DISP_E_EXCEPTION, inner -2147352561 = 0x8002000F DISP_E_PARAMNOTOPTIONAL).
FormatConditions.Add(Type=2, Formula1=...) leaves out Operator. Late-bound pywin32 cannot skip
that positional argument, while the colour rules that do work pass Operator=3. Excel ignores Operator
for xlExpression (Type=2). Now: try the same call with Operator=3, then positional, then the old form;
keep the first that works, and record every failure. This has failed on every build since A16.
Usage: python tools/patches/a25d_cf_fallback_operator.py src/forge_lite.py
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")

old = """                    fb = cf_rng.FormatConditions.Add(Type=2, Formula1=f'=AND(RC<>"",NOT(OR({allowed_expr})))')
                    fb.Interior.Color = _colorref(0xFFF2CC)"""
new = """                    fb_formula = f'=AND(RC<>"",NOT(OR({allowed_expr})))'
                    fb, fb_errors = None, []
                    # a25d: pass Operator (ignored for xlExpression); late-bound COM cannot skip it.
                    for fb_try in (lambda: cf_rng.FormatConditions.Add(Type=2, Operator=3, Formula1=fb_formula),
                                   lambda: cf_rng.FormatConditions.Add(2, 3, fb_formula),
                                   lambda: cf_rng.FormatConditions.Add(Type=2, Formula1=fb_formula)):
                        try:
                            fb = fb_try()
                            break
                        except Exception as fb_try_exc:
                            fb_errors.append(str(fb_try_exc)[:160])
                    if fb is None:
                        raise RuntimeError('all FormatConditions.Add forms failed: ' + ' | '.join(fb_errors))
                    fb.Interior.Color = _colorref(0xFFF2CC)"""
n = s.count(old)
if n != 1:
    sys.exit(f"a25d: anchor count {n} != 1 (already applied?)")
s = s.replace(old, new)

gate_anchor = '    checks["pq_list_joins_sorted_like_python"] = all('
if s.count(gate_anchor) != 1:
    sys.exit("a25d: integrity-gate anchor not found exactly once")
s = s.replace(gate_anchor,
              '    checks["cf_fallback_passes_operator"] = "Add(Type=2, Operator=3, Formula1=fb_formula)" in _vis_src\n'
              + gate_anchor)
for a, b in (("VERSION = 'V25.1 LITE A25C'", "VERSION = 'V25.1 LITE A25D'"),
             ("DISPLAY_VERSION = 'V25.1 A25C'", "DISPLAY_VERSION = 'V25.1 A25D'"),
             ("BUILD_NAME = 'FORGE Lite V25.1 A25C - ", "BUILD_NAME = 'FORGE Lite V25.1 A25D - amber CF rule passes Operator; ")):
    if s.count(a) != 1:
        sys.exit(f"a25d: version anchor count != 1: {a}")
    s = s.replace(a, b)
p.write_text(s, encoding="utf-8")
print("a25d applied")
