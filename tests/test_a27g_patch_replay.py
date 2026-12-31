"""A27G gate-only patch: exact LF/CRLF replay, refusal and non-mutation."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "tools" / "patches" / "a27g_t3_refresh_diagnostics.py"


def load_patch():
    spec = importlib.util.spec_from_file_location("a27g_patch", PATCH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def replay(target):
    return subprocess.run([sys.executable, str(PATCH), str(target)], capture_output=True,
                          text=True, timeout=30)


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_a27g_exact_replay_and_second_run_refused(tmp_path, newline):
    p = load_patch()
    patched = (ROOT / p.TARGET).read_text(encoding="utf-8").replace("\r\n", "\n")
    a28 = ROOT / "tools" / "patches" / "a28a_global_claims_evidence.py"
    if a28.exists():
        spec = importlib.util.spec_from_file_location("a28a_patch", a28)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        before, after, anchors = mod.PATCHES[p.TARGET]
        assert p.digest(patched) == after
        for old_text, new_text in reversed(anchors):
            assert patched.count(new_text) == 1
            patched = patched.replace(new_text, old_text, 1)
        assert p.digest(patched) == before
    later = ROOT / "tools" / "patches" / "a27h_calc_pending.py"
    if p.digest(patched) != p.AFTER_SHA256 and later.exists():
        # A27H is applied on top of A27G: undo its anchors to recover the exact A27G output.
        spec = importlib.util.spec_from_file_location("a27h_patch", later)
        h = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(h)
        for old_text, new_text in reversed(h.ANCHORS):
            assert patched.count(new_text) == 1
            patched = patched.replace(new_text, old_text, 1)
    assert p.digest(patched) == p.AFTER_SHA256
    base = patched
    # Recover the exact pre-patch bytes from independently hash-checked reverse anchors.
    for old, new in reversed(p.ANCHORS):
        assert base.count(new) == 1
        base = base.replace(new, old, 1)
    assert p.digest(base) == p.BEFORE_SHA256
    target = tmp_path / p.TARGET
    target.parent.mkdir()
    target.write_text(base, encoding="utf-8", newline=newline)
    generator = tmp_path / "src" / "forge_lite.py"
    generator.parent.mkdir()
    generator.write_bytes(b"must not be changed")
    result = replay(tmp_path)
    assert result.returncode == 0, result.stderr
    assert target.read_bytes() == patched.encode("utf-8")
    result = replay(target)
    assert result.returncode != 0 and "already applied" in result.stderr
    assert target.read_bytes() == patched.encode("utf-8")
    assert generator.read_bytes() == b"must not be changed"


def test_a27g_wrong_base_refused_without_writes(tmp_path):
    target = tmp_path / "dev_workflow_gate.py"
    stale = b"wrong gate source\r\n"
    target.write_bytes(stale)
    result = replay(target)
    assert result.returncode != 0 and "base hash differs" in result.stderr
    assert target.read_bytes() == stale
