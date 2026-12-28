"""Build diagnostics and the COM timeout default (build/gate review, 2026-12-28).

1. The COM helper prints every checkpoint, with its error text, to forge_com_helper_stdout.log in
   the %TEMP% stage folder, and that file was never copied out. The parent console samples the
   progress file every 0.75 s, so it drops most checkpoints and all error details: the A22 log
   shows VISUALS_CF_FAILED with no reason. Both helper logs are now copied to the output folder as
   build_com_checkpoints.log and build_com_stderr.log, on success, failure and timeout.
2. --com-timeout defaulted to 300 s. The watchdog counts seconds since the last *new* checkpoint,
   and one table refresh (qry_NormalizedSource) takes ~390 s with privacy levels on, so a build run
   by hand without --com-timeout is killed mid-refresh. Default is now 1800 (what the runner passes).
3. An exception outside the fallback rule (VISUALS_CF_FAILED) is recorded in cf_fallback_failures
   too, not only in the progress log.
Routing, M and Python lanes are unchanged.

Usage: python tools/patches/a25_build_diagnostics.py src/forge_lite.py
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def once(old, new, what):
    global s
    if s.count(old) != 1:
        raise SystemExit(f"a25: anchor for {what} found {s.count(old)} times, expected 1")
    s = s.replace(old, new)


if "_copy_com_helper_logs" in s:
    raise SystemExit("a25: already applied")

once("def excel_com_embed(xlsx_path: Path, input_dir: Path, out_dir: Path, run_id: str,",
     '''def _copy_com_helper_logs(helper_dir: Path, out_dir: Path) -> List[str]:
    """Copy the COM helper's full checkpoint log (every stage, with error text) to the output folder."""
    copied: List[str] = []
    for src_name, dst_name in (('forge_com_helper_stdout.log', 'build_com_checkpoints.log'),
                               ('forge_com_helper_stderr.log', 'build_com_stderr.log')):
        try:
            src = helper_dir / src_name
            if src.exists():
                out_dir.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, out_dir / dst_name)
                copied.append(str(out_dir / dst_name))
        except Exception:
            pass
    return copied


def excel_com_embed(xlsx_path: Path, input_dir: Path, out_dir: Path, run_id: str,''', "excel_com_embed def")

once("""                    result['helper_stdout'] = stdout[-4000:] if stdout else ''
                    result['helper_stderr'] = stderr[-4000:] if stderr else ''
                    return result""",
     """                    result['helper_stdout'] = stdout[-4000:] if stdout else ''
                    result['helper_stderr'] = stderr[-4000:] if stderr else ''
                    result['helper_logs'] = _copy_com_helper_logs(helper_dir, out_dir)
                    return result""", "timeout return")

once("""        res.setdefault('last_checkpoint', last_progress)
        if not res.get('success'):
            return res""",
     """        res.setdefault('last_checkpoint', last_progress)
        res['helper_logs'] = _copy_com_helper_logs(helper_dir, out_dir)
        if not res.get('success'):
            return res""", "helper result")

once("""                mark('VISUALS_CF_FAILED', sheet=ws.Name, column=h, error=str(exc)[:200])""",
     """                _CF_FALLBACK_FAILURES.append({'sheet': ws.Name, 'column': h, 'error': 'VISUALS_CF_FAILED: ' + str(exc)[:200]})
                mark('VISUALS_CF_FAILED', sheet=ws.Name, column=h, error=str(exc)[:200])""", "CF outer failure")

once("    ap.add_argument('--com-timeout', type=int, default=300)",
     "    ap.add_argument('--com-timeout', type=int, default=1800, help='Seconds without a new COM checkpoint before the build is stopped (one table refresh takes ~390 s with privacy levels on).')",
     "--com-timeout default")

p.write_text(s, encoding="utf-8")
print("a25 applied")
