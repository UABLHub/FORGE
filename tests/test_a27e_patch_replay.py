"""Patch distribution safety: an already patched tree must never be patched again."""
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_a27e_replay_refuses_already_patched_tree_without_changes(tmp_path):
    for name in ("src/forge_lite.py", "tools/dev_workflow_gate.py"):
        dst = tmp_path / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, dst)
    paths = [tmp_path / name for name in ("src/forge_lite.py", "tools/dev_workflow_gate.py")]
    before = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "patches" / "a27e_pq_health_imports.py"), str(tmp_path)],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode != 0, r.stdout + r.stderr
    # Later releases (A27F+) change the version line, so A27E reports a base mismatch instead; both refuse.
    assert "refused" in (r.stdout + r.stderr).lower()
    assert [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths] == before
