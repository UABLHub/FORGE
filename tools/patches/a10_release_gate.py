"""Release blockers are explicit, top level, and prevent state certification."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding="utf-8")


def sub(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f"anchor count {n} != {count}: {old[:100]!r}")
    s = s.replace(old, new)


sub("def _clean_build_integrity_gate() -> Dict[str, Any]:",
    """# Explicit release-gap contract: a missing/unrecognized status fails closed.
_RELEASE_GAP_RESOLVED = {
    "compliance_baseline_carryforward": "seed_merge_active",
    "executive_summary_route_exceptions_kpi": "cross_table_reference_active",
    "executive_summary_live_pq": "live_pq_bound",
}


def release_blockers_for_checks(checks: Dict[str, Any]) -> List[str]:
    return sorted(name for name, resolved in _RELEASE_GAP_RESOLVED.items()
                  if checks.get(name) != resolved)


def _clean_build_integrity_gate() -> Dict[str, Any]:""")
sub('    blockers = sorted(k for k, v in checks.items() if isinstance(v, str) and (\'TEMPORARY\' in v or \'disabled\' in v.lower()))',
    '    blockers = release_blockers_for_checks(checks)')
sub("    final_path = com_result.get('xlsm') if com_result.get('success') else str(xlsx)\n    if com_result.get('success') and metrics.get('baseline_book'):",
    """    final_path = com_result.get('xlsm') if com_result.get('success') else str(xlsx)
    release_blockers = list(integrity["release_blockers"])
    if not com_result.get('success'):
        release_blockers.append("native_build_not_certified")
    release_blockers = sorted(set(release_blockers))
    release_status = "NOT_RELEASABLE" if release_blockers else "RELEASABLE_PENDING_DEV_BOX_GATES"
    if metrics.get('baseline_book') and release_blockers:
        # Never persist over the operator's last good companion on a blocked build.
        metrics['state_commit'] = ('SKIPPED_NATIVE_BUILD_NOT_CERTIFIED'
                                   if not com_result.get('success')
                                   else 'SKIPPED_RELEASE_BLOCKERS')
    elif com_result.get('success') and metrics.get('baseline_book'):""")
sub("    elif metrics.get('baseline_book'):\n        metrics['state_commit'] = 'SKIPPED_NATIVE_BUILD_NOT_CERTIFIED'\n", "")
sub("            metrics['state_commit_error'] = str(exc)\n",
    """            metrics['state_commit_error'] = str(exc)
            release_blockers = sorted(set(release_blockers + ["baseline_state_commit_failed"]))
            release_status = "NOT_RELEASABLE"
""")
sub("    result = {'version': VERSION, 'profile': PROFILE_NAME, 'build': BUILD_NAME,",
    "    result = {'release_status': release_status, 'release_blockers': release_blockers, 'version': VERSION, 'profile': PROFILE_NAME, 'build': BUILD_NAME,")
sub("VERSION = 'V25.1 LITE A9'", "VERSION = 'V25.1 LITE A10'")
sub("DISPLAY_VERSION = 'V25.1 A9'", "DISPLAY_VERSION = 'V25.1 A10'")
sub("BUILD_NAME = 'FORGE Lite V25.1 A9 - Track A on rc87: known gaps block release;",
    "BUILD_NAME = 'FORGE Lite V25.1 A10 - Track A on rc87: explicit top-level release gate and baseline commit guard;")
p.write_text(s, encoding="utf-8")
print("a10 applied")
