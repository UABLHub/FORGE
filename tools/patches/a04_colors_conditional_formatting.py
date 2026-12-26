"""Track A step 6: Severity, CAT, Status, Justification and SLA colors as conditional formatting.

rc87's Excel step painted fixed fills cell by cell from the prebaked values.
After a prod refresh the rows change and the painted fills no longer match
(Severity/CAT colors wrong in prod, 2026-12-15). Conditional-formatting rules
on each whole column are evaluated by Excel after every refresh, need no
macros, and are case-insensitive. Unrecognized values get the fallback amber.
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
start_anchor = "            mark('VISUALS_PAINT_BEGIN', sheet=ws.Name, column=h)\n"
end_anchor = "            mark('VISUALS_PAINT_DONE', sheet=ws.Name, column=h)\n"
if s.count(start_anchor) != 1 or s.count(end_anchor) != 1:
    raise SystemExit("paint block anchors not unique")
a = s.index(start_anchor)
b = s.index(end_anchor) + len(end_anchor)
old_block = s[a:b]
if "group_rng.Interior.Color = _colorref(fg)" not in old_block:
    raise SystemExit("unexpected paint block contents")
new_block = '''            mark('VISUALS_PAINT_BEGIN', sheet=ws.Name, column=h)
            try:
                col_letter = get_column_letter(col)
                cf_rng = ws.Range(ws.Cells(2, col), ws.Cells(ws.Rows.Count, col))
                cf_rng.FormatConditions.Delete()
                allowed_values = [x.strip() for x in _DROPDOWN_LISTS[h].split(',') if x.strip()]
                for v in allowed_values:
                    colors = _PAINT_VALUE_COLORS.get(v.upper())
                    if not colors:
                        continue
                    fc = cf_rng.FormatConditions.Add(Type=1, Operator=3, Formula1='="' + v + '"')
                    fc.Interior.Color = _colorref(colors[0])
                    fc.Font.Color = _colorref(colors[1])
                allowed_expr = ','.join(f'{col_letter}2="{v}"' for v in allowed_values)
                fb = cf_rng.FormatConditions.Add(Type=2, Formula1=f'=AND({col_letter}2<>"",NOT(OR({allowed_expr})))')
                fb.Interior.Color = _colorref(0xFFF2CC)
                fb.Font.Color = _colorref(0x7F6000)
            except Exception as exc:
                mark('VISUALS_CF_FAILED', sheet=ws.Name, column=h, error=str(exc)[:200])
            mark('VISUALS_PAINT_DONE', sheet=ws.Name, column=h)
'''
s = s[:a] + new_block + s[b:]

if "get_column_letter" not in s.split("def ", 1)[0] and "from openpyxl.utils import get_column_letter" not in s:
    raise SystemExit("get_column_letter is not imported at module level")

anchor = '    raw_q = q.get("qry_RawSource", "")\n'
if s.count(anchor) != 1:
    raise SystemExit("gate anchor missing")
s = s.replace(anchor,
    '    _vis_src = inspect.getsource(_apply_table_doctrine_com)\n'
    '    checks["colors_are_conditional_formatting"] = "FormatConditions.Add(Type=1" in _vis_src and "group_rng.Interior.Color" not in _vis_src\n'
    + anchor)
s = s.replace("VERSION = 'V25.1 LITE A3'", "VERSION = 'V25.1 LITE A4'").replace("DISPLAY_VERSION = 'V25.1 A3'", "DISPLAY_VERSION = 'V25.1 A4'")
s = s.replace("BUILD_NAME = 'FORGE Lite V25.1 A3 - Track A steps 1-4 on rc87:", "BUILD_NAME = 'FORGE Lite V25.1 A4 - Track A steps 1-6 on rc87: colors as conditional formatting;")
p.write_text(s, encoding="utf-8")
print("a04 applied")
