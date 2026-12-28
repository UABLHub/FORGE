"""a25: the COM helper's full checkpoint log reaches the output folder; --com-timeout default."""
import importlib.util
import inspect
import sys
from pathlib import Path

GEN = Path(__file__).resolve().parents[1] / "src" / "forge_lite.py"


def load():
    spec = importlib.util.spec_from_file_location("g_a25", str(GEN))
    g = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["x"]
    try:
        spec.loader.exec_module(g)
    except SystemExit:
        pass
    finally:
        sys.argv = argv
    return g


def test_helper_logs_copied_to_out_dir(tmp_path):
    g = load()
    stage, out = tmp_path / "stage", tmp_path / "out"
    stage.mkdir()
    (stage / "forge_com_helper_stdout.log").write_text('[FORGE-COM] {"stage": "VISUALS_CF_FAILED", "error": "x"}\n', encoding="utf-8")
    copied = g._copy_com_helper_logs(stage, out)
    assert copied == [str(out / "build_com_checkpoints.log")]
    assert "VISUALS_CF_FAILED" in (out / "build_com_checkpoints.log").read_text(encoding="utf-8")


def test_helper_logs_copied_on_every_exit_of_the_parent():
    g = load()
    src = inspect.getsource(g.excel_com_embed)
    # once on the watchdog timeout path, once after the helper finished (success or failure)
    assert src.count("_copy_com_helper_logs(helper_dir, out_dir)") == 2


def test_com_timeout_default_covers_one_slow_table():
    src = GEN.read_text(encoding="utf-8")
    assert "ap.add_argument('--com-timeout', type=int, default=1800" in src


def test_outer_cf_failure_is_recorded():
    g = load()
    assert "'VISUALS_CF_FAILED: '" in inspect.getsource(g._apply_table_doctrine_com)
