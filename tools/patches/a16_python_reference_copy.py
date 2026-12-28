"""Keep the Python lane's workbook as *_PYTHON_REFERENCE.xlsx when the native build succeeds.

The Dev workflow gate compares the rows Power Query produces in Excel against this file, column by
column, so Python-to-Power-Query parity is tested on real Excel, not only row counts. Dev evidence
only; it is not a deliverable."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")
old = "    if not com_result.get('success') and args.static_fallback:\n        out_static = "
new = ("    if com_result.get('success'):\n"
       "        try:\n"
       "            py_ref = Path(args.out_dir) / f\"FORGE_{VERSION.replace('.', '_').replace(' ', '_')}_{args.run_id}_PYTHON_REFERENCE.xlsx\"\n"
       "            shutil.copy2(xlsx, py_ref)\n"
       "            com_result['python_reference'] = str(py_ref)\n"
       "        except Exception as exc:\n"
       "            com_result['python_reference_error'] = str(exc)[:300]\n"
       + old)
if s.count(old) != 1:
    raise SystemExit("anchor not found once")
s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
print("a16 applied")
