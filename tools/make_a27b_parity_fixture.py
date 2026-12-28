"""Writes testdata/FORGE_A27B_PARITY_EDGE/inputs: a synthetic Dev-box corpus for a27b (inputs, parity, routing).

Every value is synthetic (documentation IP ranges 192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24; *.example.test).
The files are committed byte-exact (testdata/** -text). Each file exercises one a27b rule in BOTH lanes, so a native
refresh with -InputDir pointed here compares Power Query against the Python reference for exactly these cases.
Expected results and the business rule behind each: testdata/FORGE_A27B_PARITY_EDGE/README.md.

Usage: python tools/make_a27b_parity_fixture.py
"""
import csv
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "testdata" / "FORGE_A27B_PARITY_EDGE"
OUT = ROOT / "inputs"
EMOJI = "\U0001F600"
VH = ["Scanner", "Plugin ID", "Plugin Name", "Severity", "Host", "IP Address", "Plugin Output", "Solution", "First Observed"]


def csv_text(header, rows):
    s = io.StringIO(newline="")
    w = csv.writer(s, lineterminator="\r\n")
    w.writerow(header)
    w.writerows(rows)
    return s.getvalue()


def vrow(plugin, host, ip, output, name=None, sev="High"):
    return ["Tenable.sc", str(plugin), name or f"Synthetic plugin {plugin}", sev, host, ip, output, "Apply synthetic update",
            "2026-11-02"]


def units(s):
    return len(s.encode("utf-16-le", "surrogatepass")) // 2


def files():
    f = {}
    # 01 Non-BMP text (emoji, CJK Ext-B) in Plugin Output and in the title, including every cut guard.
    k0 = 32767 - (24 + len("40000"))
    cap = "x" * (k0 - 1) + EMOJI
    cap += "y" * (40000 - units(cap))
    assert units(cap) == 40000
    f["01-vuln-non-bmp.csv"] = csv_text(VH, [
        vrow(270001, "nbmp-a.example.test", "192.0.2.31", "Installed extension: Smile " + EMOJI),
        vrow(270002, "nbmp-b.example.test", "192.0.2.32", "User: \U00020BB7 profile; path C:\\Users\\a\\\U0001F4C1 Docs"),
        vrow(270003, "nbmp-c.example.test", "192.0.2.33", "a" * 499 + EMOJI + " tail after the 500-unit key cut"),
        vrow(270004, "nbmp-d.example.test", "192.0.2.34", "b" * 498 + EMOJI + " pair ends at unit 499"),
        vrow(270005, "nbmp-e.example.test", "192.0.2.35", "title cut probe", name="T" * 179 + EMOJI + " title tail"),
        vrow(270006, "nbmp-f.example.test", "192.0.2.36", cap),
        # One output on two hosts whose names sort differently by code point and by UTF-16 unit (R2 m2).
        vrow(270007, "\uff21-host.example.test", "192.0.2.37", "same output"),
        vrow(270007, EMOJI + "-host.example.test", "192.0.2.38", "same output"),
    ]).encode("utf-8")
    # 02/03 The same duplicate headers in reversed order in two files (B05).
    dh = ["Plugin ID", "Plugin Name", "Severity", "Host", "IP Address", "Solution", "First Observed"]
    f["02-dup-headers-canonical-first.csv"] = csv_text(dh + ["Plugin Output", "PLUGIN OUTPUT"], [
        ["270101", "Synthetic plugin 270101", "High", "dup-a.example.test", "192.0.2.41", "Apply", "2026-11-02",
         "A canonical spelling wins", "A upper-case copy loses"]]).encode("utf-8")
    f["03-dup-headers-upper-first.csv"] = csv_text(dh + ["PLUGIN OUTPUT", "Plugin Output"], [
        ["270102", "Synthetic plugin 270102", "High", "dup-b.example.test", "192.0.2.42", "Apply", "2026-11-02",
         "B upper-case copy loses", "B canonical spelling wins"],
        ["270103", "Synthetic plugin 270103", "High", "dup-c.example.test", "192.0.2.43", "Apply", "2026-11-02",
         "C only the upper-case copy has a value", ""]]).encode("utf-8")
    # 04 The D3 decision table: no Plugin ID and no CVE, every severity; identified Compliance/Application rows; a blank row.
    mh = ["Severity", "Name", "Host", "IP Address", "First Observed", "Rule ID", "CCI", "Compliance Result", "Project",
          "Repository", "CWE", "CVE"]
    def m(sev, name, **kw):
        r = {"Severity": sev, "Name": name, "Host": "d3.example.test", "IP Address": "198.51.100.10", "First Observed": "2026-11-02"}
        r.update(kw)
        return [r.get(h, "") for h in mh]
    f["04-d3-severity-matrix.csv"] = csv_text(mh, [
        m("Critical", "D3 critical no id"),
        m("High", "D3 high no id"),
        m("Medium", "D3 medium no id"),
        m("Low", "D3 low no id"),
        m("Info", "D3 info no id"),
        m("", "D3 no severity no id"),
        [""] * len(mh),
        m("Medium", "D3 identified compliance check", **{"Rule ID": "SV-270401r1_rule", "CCI": "CCI-000366", "Compliance Result": "FAILED"}),
        m("Medium", "D3 identified application finding", Project="synthetic-app", Repository="synthetic-repo", CWE="CWE-79"),
        m("Medium", "D3 medium with a CVE", CVE="CVE-2026-27040"),
    ]).encode("utf-8")
    # 05 An export that carries FORGE's own metadata column names (M07); SourceFile would spoof provenance (STIG).
    rh = ["SourceFile", "ImportStatus", "SourceRow", "__a26b_merge_Plugin Output"] + VH
    f["05-reserved-metadata-headers.csv"] = csv_text(rh, [
        ["STIG_benchmark_export.csv", "ERROR", "999", "temp column value"] + vrow(270501, "res-a.example.test", "192.0.2.51", "reserved headers kept as data"),
    ]).encode("utf-8")
    # 06 Valid UTF-8 holding a literal U+FFFD (M08): stays UTF-8, accents intact.
    f["06-utf8-literal-replacement-char.csv"] = csv_text(VH, [
        vrow(270601, "fffd.example.test", "192.0.2.61", "caf\u00e9 \ufffd already replaced upstream"),
    ]).encode("utf-8")
    # 07 A stray NUL in the second byte (M08): not UTF-16.
    nul = csv_text(["S\x00canner"] + VH[1:], [vrow(270701, "nul.example.test", "192.0.2.71", "stray NUL in the header")])
    f["07-stray-nul-byte.csv"] = nul.encode("utf-8")
    # 08 A preamble line with two header names (R3): the real header (more names) wins.
    f["08-preamble-two-header-words.csv"] = ("Vulnerability Detail List\r\nFilters: ,Severity,Plugin Name\r\nGenerated 2026-12-01\r\n"
                                              + csv_text(VH, [vrow(270801, "pre.example.test", "192.0.2.81", "preamble probe")])).encode("utf-8")
    # 09 A 35-line preamble (R3): beyond the old 30-line window.
    f["09-preamble-35-lines.csv"] = ("".join(f"Report line {i}\r\n" for i in range(35))
                                     + csv_text(VH, [vrow(270901, "long-pre.example.test", "192.0.2.91", "long preamble probe")])).encode("utf-8")
    # 10 Not a scan export (R1 MAJOR-4): NOHEADER, its rows stay visible on Needs Classification.
    f["10-not-a-scan-export.csv"] = csv_text(["Asset Tag", "Owner", "Location"], [["AT-0001", "Ops", "Rack 7"], ["AT-0002", "Ops", "Rack 9"]]).encode("utf-8")
    # 11 A header with scan words but no identity column (NOIDCOLUMN).
    f["11-inventory-without-id-column.csv"] = csv_text(["Host", "IP Address", "Port", "Description"], [
        ["inv.example.test", "203.0.113.11", "443", "Synthetic inventory line"]]).encode("utf-8")
    # 12 Header only, 13 zero bytes (NOROWS: one visible placeholder row each).
    f["12-header-only.csv"] = csv_text(VH, []).encode("utf-8")
    f["13-zero-bytes.csv"] = b""
    # 14 Case variants of looked-up headers (M05): LAST OBSERVED, lowercase endpoint / line number / ip address.
    f["14-header-alias-case.csv"] = csv_text(["PLUGIN ID", "plugin name", "SEVERITY", "host", "ip address", "plugin output",
                                              "LAST OBSERVED", "endpoint", "line number", "First Observed"], [
        ["271401", "Synthetic plugin 271401", "High", "alias.example.test", "192.0.2.141", "alias case probe", "2026-12-01",
         "/synthetic", "12", "2026-11-02"]]).encode("utf-8")
    # 15 One passing check on 1,500 hosts, a second output on one host, and a passing row whose evidence key exceeds
    #    the cell limit (R2 M2, ChatGPT M06, R3-4): the Baseline keeps "(+N more)" and finds both outputs.
    ch = ["Scanner", "Plugin ID", "Rule ID", "CCI", "Rule Title", "Severity", "Compliance Result", "Plugin Output", "Host",
          "IP Address", "First Observed"]
    rows = [["SCC", "271501", "SV-271501r1_rule", "CCI-000366", "Synthetic passing check", "Info", "PASSED",
             "Result: PASSED", f"pass-{i:05d}.example.test", f"203.0.113.{i % 250}", "2026-11-02"] for i in range(1500)]
    rows.append(["SCC", "271501", "SV-271501r1_rule", "CCI-000366", "Synthetic passing check", "Info", "PASSED",
                 "Result: PASSED (second output)", "pass-extra.example.test", "203.0.113.251", "2026-11-02"])
    rows.append(["SCC", "271502", "SV-271502r1_rule", "CCI-000366", "Synthetic passing check, long evidence", "Info", "PASSED",
                 "Result: PASSED " + "z" * 30000, "long-ev.example.test", "203.0.113.252", "2026-11-02"])
    f["15-compliance-baseline-caps.csv"] = csv_text(ch, rows).encode("utf-8")
    return f


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.csv"):
        old.unlink()
    for name, data in files().items():
        (OUT / name).write_bytes(data)
    print(f"wrote {len(files())} files to {OUT}")


if __name__ == "__main__":
    main()
