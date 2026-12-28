"""Writes testdata/FORGE_A26A_INPUT_SAFETY/inputs: a synthetic Dev-box corpus for a26a input safety.

Every value is synthetic (documentation IP ranges, *.example.test hosts). Run once; the files are
committed byte-exact (testdata/** -text). Each file exercises one input-safety rule in BOTH lanes, so a
native refresh on the Dev box compares Power Query against the Python reference for exactly these cases:

  01 Windows-1252 bytes (accented outputs that must stay two POAM rows)      -> Imported_CP1252
  02 UTF-16 LE with BOM                                                        -> Imported_UTF16LE
  03 three report-title lines above the header                                -> Imported_HEADERLINE4
  04 NUL / ESC / VT / FF in output, output starting with "=" (text, not formula)
  05 Plugin Text of 140,000 characters (csv field limit; Plugin Output capped with a marker)
  06 one output on 1,500 hosts (Host (IP) / EvidenceVariantKeyList capped with "; ... (+N more)")
  07 the data rows of 03 again, byte-different (counted as overlapping rows; counts unchanged)
  08 Last Observed two years older than the other files (counted as a stale file)

Usage: python tools/make_a26a_input_safety_fixture.py
"""
import csv
import io
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "testdata" / "FORGE_A26A_INPUT_SAFETY" / "inputs"
H = ["Plugin ID", "Plugin Name", "Family", "Severity", "IP Address", "DNS Name", "Plugin Text",
     "First Discovered", "Last Observed", "Synopsis", "Solution", "CVE"]


def row(plugin, host, ip, text, sev="High", last="2026-12-01", cve=""):
    return [str(plugin), f"Synthetic plugin {plugin}", "General", sev, ip, host, text, "2026-11-01", last,
            f"Synthetic synopsis {plugin}", "Apply synthetic update", cve or f"CVE-2026-{plugin:05d}"]


def csv_text(rows, header=H):
    s = io.StringIO(newline="")
    w = csv.writer(s, lineterminator="\r\n")
    w.writerow(header)
    w.writerows(rows)
    return s.getvalue()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = {}
    files["01-cp1252-accented.csv"] = csv_text([
        row(260001, "edge-a1.example.test", "192.0.2.11", "user caf\u00e9 \u201cA\u201d \u2013 1"),
        row(260001, "edge-a2.example.test", "192.0.2.12", "user caf\u00e8 \u201cA\u201d \u2013 1"),
    ]).encode("cp1252")
    files["02-utf16le-bom.csv"] = b"\xff\xfe" + csv_text([
        row(260002, "edge-b1.example.test", "192.0.2.21", "Installed : pkg-1.0\nFixed : 1.1"),
        row(260002, "edge-b2.example.test", "192.0.2.22", "Installed : pkg-1.0\nFixed : 1.1"),
    ]).encode("utf-16-le")
    preamble_rows = [row(260003, "edge-c1.example.test", "192.0.2.31", "preamble case output"),
                     row(260003, "edge-c2.example.test", "192.0.2.32", "preamble case output")]
    files["03-preamble-3-lines.csv"] = ("Vulnerability Detail List\r\nGenerated: Dec 27, 2026 22:00 EST\r\n"
                                        "Repository: Synthetic\r\n" + csv_text(preamble_rows)).encode("utf-8")
    files["04-control-chars-and-formula-text.csv"] = csv_text([
        row(260004, "edge-d1.example.test", "192.0.2.41", "banner\x1b[0m\x00x\x0bline\x0cpage"),
        row(260005, "edge-d2.example.test", "192.0.2.42", "=== SSH banner ==="),
        row(260006, "edge-d3.example.test", "192.0.2.43", '=HYPERLINK("http://example.test","x")'),
    ]).encode("utf-8-sig")
    files["05-oversize-plugin-text.csv"] = csv_text([
        row(260007, "edge-e1.example.test", "192.0.2.51", "P" * 140_000),
        row(260008, "edge-e2.example.test", "192.0.2.52", "small output"),
    ]).encode("utf-8-sig")
    files["06-1500-hosts-one-output.csv"] = csv_text([
        row(260009, f"edge-h{i:05d}.example.test", f"2001:db8::{i:x}", "Same output on every host")
        for i in range(1, 1501)]).encode("utf-8-sig")
    files["07-overlap-of-03.csv"] = csv_text(preamble_rows).encode("utf-8-sig")
    files["08-stale-last-observed.csv"] = csv_text([
        row(260010, "edge-f1.example.test", "198.51.100.10", "stale output", last="2024-12-01"),
    ]).encode("utf-8-sig")
    for name, data in files.items():
        (OUT / name).write_bytes(data)
    print(f"wrote {len(files)} files to {OUT}")


if __name__ == "__main__":
    main()
