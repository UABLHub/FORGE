"""Replay the exact A27L slice without weakening the earlier A27J replay check."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "tools/patches/a27l_signal_scans.py"
SPEC = importlib.util.spec_from_file_location("a27l_patch", PATCH)
P = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P)


def recover():
    recovered = {}
    for name, (before, after, anchors) in P.PATCHES.items():
        final = (ROOT / name).read_text(encoding="utf-8")
        # Undo the isolated A27L2 experiment before checking this earlier exact patch.
        exp_path = ROOT / "tools/patches/a27l2_materialization.py"
        exp_spec = importlib.util.spec_from_file_location("a27l_experiment", exp_path)
        exp = importlib.util.module_from_spec(exp_spec)
        exp_spec.loader.exec_module(exp)
        if name in exp.PATCHES:
            eb, ea, em = exp.PATCHES[name]
            assert exp.digest(final) == ea
            for old, new in reversed(em):
                assert final.count(new) == 1
                final = final.replace(new, old, 1)
            assert exp.digest(final) == eb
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
