"""Fallback colour rule without any dependence on the active cell (Dev run A22: VISUALS_CF_FAILED,
6 rules on Severity where 7 are expected).

The amber 'unexpected value' rule was added as an A1 formula (X2...). That needed the sheet
activated and X2 selected, and the add still failed in the A22 build. It is now added while Excel
is in R1C1 reference style, where RC means 'this cell' wherever the active cell is, and the style
is restored afterwards. A failure is recorded per sheet/column in the build result
(cf_fallback_failures) rather than only in the progress log."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
old = """                allowed_expr = ','.join(f'{col_letter}2="{v}"' for v in allowed_values)
                # Excel reads relative references in a COM-added rule from the active cell.
                try:
                    ws.Activate()
                    ws.Cells(2, col).Select()
                except Exception as sel_exc:
                    mark('VISUALS_CF_ANCHOR_FAILED', sheet=ws.Name, column=h, error=str(sel_exc)[:200])
                    raise
                fb = cf_rng.FormatConditions.Add(Type=2, Formula1=f'=AND({col_letter}2<>"",NOT(OR({allowed_expr})))')
                fb.Interior.Color = _colorref(0xFFF2CC)
                fb.Font.Color = _colorref(0x7F6000)
"""
new = """                # R1C1 style: RC is the cell itself, independent of the active cell or selection.
                allowed_expr = ','.join(f'RC="{v}"' for v in allowed_values)
                app = ws.Application
                prior_style = app.ReferenceStyle
                try:
                    app.ReferenceStyle = -4150
                    fb = cf_rng.FormatConditions.Add(Type=2, Formula1=f'=AND(RC<>"",NOT(OR({allowed_expr})))')
                    fb.Interior.Color = _colorref(0xFFF2CC)
                    fb.Font.Color = _colorref(0x7F6000)
                except Exception as fb_exc:
                    _CF_FALLBACK_FAILURES.append({'sheet': ws.Name, 'column': h, 'error': str(fb_exc)[:200]})
                    mark('VISUALS_CF_FALLBACK_FAILED', sheet=ws.Name, column=h, error=str(fb_exc)[:200])
                finally:
                    try:
                        app.ReferenceStyle = prior_style
                    except Exception:
                        pass
"""
if s.count(old) != 1:
    raise SystemExit("cf anchor not found once")
s = s.replace(old, new)
anchor = "def _apply_table_doctrine_com("
if s.count(anchor) != 1:
    raise SystemExit("function anchor not found once")
s = s.replace(anchor, "_CF_FALLBACK_FAILURES: List[Dict[str, Any]] = []\n\n\n" + anchor)
old2 = "            'release_package': release_package_check(release_path),\n"
if s.count(old2) != 1:
    raise SystemExit("result anchor not found once")
s = s.replace(old2, old2 + "            'cf_fallback_failures': list(_CF_FALLBACK_FAILURES),\n")
old3 = '    checks["cf_fallback_anchored_on_first_data_cell"] = "ws.Cells(2, col).Select()" in _vis_src'
if s.count(old3) != 1:
    raise SystemExit("gate anchor not found once")
s = s.replace(old3, '    checks["cf_fallback_independent_of_active_cell"] = "app.ReferenceStyle = -4150" in _vis_src and ".Select()" not in _vis_src')
s = s.replace("VERSION = 'V25.1 LITE A22'", "VERSION = 'V25.1 LITE A23'").replace("DISPLAY_VERSION = 'V25.1 A22'", "DISPLAY_VERSION = 'V25.1 A23'")
p.write_text(s, encoding="utf-8")
print("a23 applied")
