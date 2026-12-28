"""--static-only: build the Python static workbook and never start Excel.

--static-fallback still tries the native Excel build first. On a Windows Dev box with Excel, every
pytest build would launch a full COM build. --static-only skips the COM step (it implies
--static-fallback). It changes no rules and touches neither lane's logic."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new):
    global s
    if s.count(old) != 1:
        raise SystemExit(f"anchor not found once: {old[:80]!r}")
    s = s.replace(old, new)


sub("    ap.add_argument('--static-fallback', action='store_true', help='Allow non-production static XLSX fallback when native XLSM/PQ/VBA cannot be produced.')",
    "    ap.add_argument('--static-fallback', action='store_true', help='Allow non-production static XLSX fallback when native XLSM/PQ/VBA cannot be produced.')\n"
    "    ap.add_argument('--static-only', action='store_true', help='Build the static XLSX only and never start Excel (tests, Linux). Implies --static-fallback.')")
sub("    com_result = excel_com_embed(xlsx, Path(args.input_dir), Path(args.out_dir), args.run_id, args.open_after_complete, args.visible, args.com_timeout, Path(metrics['baseline_book']) if metrics.get('baseline_book') else None)",
    "    if getattr(args, 'static_only', False):\n"
    "        args.static_fallback = True\n"
    "        com_result = {'attempted': False, 'success': False, 'status': 'SKIPPED', 'reason': '--static-only: Excel build not attempted'}\n"
    "    else:\n"
    "        com_result = excel_com_embed(xlsx, Path(args.input_dir), Path(args.out_dir), args.run_id, args.open_after_complete, args.visible, args.com_timeout, Path(metrics['baseline_book']) if metrics.get('baseline_book') else None)")
p.write_text(s, encoding="utf-8")
print("a15 applied")
