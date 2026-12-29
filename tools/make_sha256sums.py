"""Write testdata/SHA256SUMS for every file under testdata/ (sha256sum -c format, '/' paths).

Run after changing any test data (for example after regenerating FORGE_A25_EDGE/expected_python.json):
    python tools/make_sha256sums.py
tests/test_a27c_release.py fails while the file is stale or incomplete.
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMS = ROOT / "testdata" / "SHA256SUMS"


def entries(root=ROOT):
    # Sort by the "/" path string: Windows Path objects sort case-insensitively, Linux ones do not.
    files = sorted((p for p in (root / "testdata").rglob("*") if p.is_file() and p.name != "SHA256SUMS"),
                   key=lambda p: p.relative_to(root).as_posix())
    return [(hashlib.sha256(p.read_bytes()).hexdigest(), p.relative_to(root).as_posix()) for p in files]


def render(root=ROOT):
    return "".join(f"{h}  {rel}\n" for h, rel in entries(root))


if __name__ == "__main__":
    SUMS.write_bytes(render().encode("ascii"))
    print(f"wrote {SUMS} ({len(entries())} files)")
    sys.exit(0)
