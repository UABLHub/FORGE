"""Replay the exact A27K slice without weakening the earlier A27J replay check."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
from test_a27k1_early_exit import recover_previous

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "tools/patches/a27k_inspector.py"
SPEC = importlib.util.spec_from_file_location("a27k_patch", PATCH)
P = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P)


def recover():
    recovered = {}
    for name, (before, after, anchors) in P.PATCHES.items():
        final = (ROOT / name).read_text(encoding="utf-8")
        final = recover_previous(name, final)
        assert P.digest(final) == after
        current = final
        for old, new in reversed(anchors):
            assert current.count(new) == 1
            current = current.replace(new, old, 1)
        assert P.digest(current) == before
        recovered[name] = (current, final)
    return recovered


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_replay_exact_and_refuses_second(tmp_path, newline):
    expected = recover()
    for name, (base, final) in expected.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(base, encoding="utf-8", newline=newline)

    def run():
        return subprocess.run([sys.executable, str(PATCH), str(tmp_path)], capture_output=True, text=True, timeout=30)

    result = run()
    assert result.returncode == 0, result.stderr
    for name, (_, final) in expected.items():
        assert (tmp_path / name).read_bytes() == final.encode("utf-8")
    result = run()
    assert result.returncode != 0 and "already applied" in result.stderr
    for name, (_, final) in expected.items():
        assert (tmp_path / name).read_bytes() == final.encode("utf-8")


def test_tampered_source_refuses_without_writes(tmp_path):
    expected = recover()
    paths = {}
    for name, (base, _) in expected.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(base + ("\n# tampered\n" if name == "src/forge_lite.py" else ""), encoding="utf-8")
        paths[path] = path.read_bytes()
    result = subprocess.run([sys.executable, str(PATCH), str(tmp_path)], capture_output=True, text=True, timeout=30)
    assert result.returncode != 0 and "base hash differs" in result.stderr
    assert all(p.read_bytes() == value for p, value in paths.items())
