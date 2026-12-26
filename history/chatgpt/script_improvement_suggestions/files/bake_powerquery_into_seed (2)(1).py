#!/usr/bin/env python3
r"""
bake_powerquery_into_seed.py  -- inject M code into an Excel workbook's Power Query
(DataMashup) part, so the queries are *baked in* and refreshable on open.

WHY A SEED:  Excel stores Power Query as a binary "DataMashup" part (MS-QDEFF) whose
Metadata/Permissions sub-blocks and the workbook's Queries&Connections wiring are authored
by Excel. The reliable, no-repair-prompt way to bake M from a script is to start from a tiny
ONE-TIME Excel-saved "seed" that already contains the query NAMES (as stubs), then swap the
bodies. This script does exactly that swap, preserving every Excel-authored byte except the
M itself.

USAGE
  python bake_powerquery_into_seed.py --seed Seed.xlsx --m ACAS_POAM_PowerQuery_v17_1_CORRECTED.m --out Baked.xlsx
  python bake_powerquery_into_seed.py --selftest        # proves the byte-surgery round-trips

SEED RECIPE (60 seconds in Excel, once):
  1. New workbook. Insert > Table named  tblConfiguration  with columns Setting | Value | Description
     and two rows: ScanFolder | C:\ACAS\Run01 | ...   and   HistoryWorkbook | C:\ACAS\Reports\... | ...
  2. Data > Get Data > Blank Query.  In Advanced Editor paste:  = "stub"
     Rename it  qry_Config .  Close & Load To... > Only Create Connection.
  3. Repeat step 2 creating these EXACT names (order doesn't matter):
        qry_RawScans, qry_NormalizedFindings, qry_AllVulnerabilities,
        qry_AllCompliance, qry_ExecutiveSummary
     (Connection-only is fine; you can load qry_AllVulnerabilities/qry_AllCompliance to a
      sheet later.)  Save as Seed.xlsx.
  Now run this script. Open Baked.xlsx, Data > Refresh All.  If a privacy prompt appears,
  set the folder/workbook to Organizational/Private and refresh again.
"""
import argparse, base64, io, re, struct, sys, zipfile, shutil, os

U32 = "<I"

def _read_u32(b, off): return struct.unpack_from(U32, b, off)[0], off+4

def parse_datamashup(blob: bytes):
    """Return dict of the 4 length-delimited sections per MS-QDEFF."""
    off = 0
    version, off = _read_u32(blob, off)
    pkg_len, off = _read_u32(blob, off); pkg = blob[off:off+pkg_len]; off += pkg_len
    perm_len, off = _read_u32(blob, off); perm = blob[off:off+perm_len]; off += perm_len
    meta_len, off = _read_u32(blob, off); meta = blob[off:off+meta_len]; off += meta_len
    bind_len, off = _read_u32(blob, off); bind = blob[off:off+bind_len]; off += bind_len
    return {"version": version, "pkg": pkg, "perm": perm, "meta": meta, "bind": bind, "trailer": blob[off:]}

def build_datamashup(d: dict) -> bytes:
    out = io.BytesIO()
    out.write(struct.pack(U32, d["version"]))
    out.write(struct.pack(U32, len(d["pkg"])));  out.write(d["pkg"])
    out.write(struct.pack(U32, len(d["perm"]))); out.write(d["perm"])
    out.write(struct.pack(U32, len(d["meta"]))); out.write(d["meta"])
    out.write(struct.pack(U32, len(d["bind"]))); out.write(d["bind"])
    out.write(d.get("trailer", b""))
    return out.getvalue()

def swap_section1(pkg_zip_bytes: bytes, new_m: str) -> bytes:
    """Replace Formulas/Section1.m inside the inner OPC package, keep all other parts/order."""
    zin = zipfile.ZipFile(io.BytesIO(pkg_zip_bytes))
    names = zin.namelist()
    target = next((n for n in names if n.lower().endswith("section1.m")), None)
    if target is None:
        raise SystemExit("ERROR: inner package has no Formulas/Section1.m (is this a Power Query seed?)")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == target:
                data = new_m.encode("utf-8")
            zout.writestr(item, data)
    return buf.getvalue()

def find_datamashup_part(zf: zipfile.ZipFile):
    for n in zf.namelist():
        if n.startswith("customXml/") and n.lower().endswith(".xml"):
            txt = zf.read(n).decode("utf-8", "replace")
            if "DataMashup" in txt:
                return n, txt
    return None, None

def bake(seed_path, m_path, out_path):
    new_m = open(m_path, encoding="utf-8").read()
    if os.path.abspath(seed_path) != os.path.abspath(out_path):
        shutil.copyfile(seed_path, out_path)
    # read part
    with zipfile.ZipFile(out_path) as zf:
        part_name, xml = find_datamashup_part(zf)
        all_items = [(i, zf.read(i.filename)) for i in zf.infolist()]
    if not part_name:
        raise SystemExit("ERROR: no customXml DataMashup part found. The seed must be saved by Excel "
                         "AFTER creating at least one Power Query (Get Data > Blank Query).")
    m = re.search(r"(<DataMashup\b[^>]*>)(.*?)(</DataMashup>)", xml, re.S)
    if not m:
        raise SystemExit("ERROR: <DataMashup> element not found in " + part_name)
    blob = base64.b64decode(m.group(2))
    d = parse_datamashup(blob)
    d["pkg"] = swap_section1(d["pkg"], new_m)
    new_blob = build_datamashup(d)
    new_xml = xml[:m.start(2)] + base64.b64encode(new_blob).decode("ascii") + xml[m.end(2):]
    # rewrite zip with replaced part
    tmp = out_path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info, data in all_items:
            if info.filename == part_name:
                data = new_xml.encode("utf-8")
            zout.writestr(info, data)
    os.replace(tmp, out_path)
    # verify round-trip
    with zipfile.ZipFile(out_path) as zf:
        _, xml2 = find_datamashup_part(zf)
    blob2 = base64.b64decode(re.search(r"<DataMashup\b[^>]*>(.*?)</DataMashup>", xml2, re.S).group(1))
    pkg2 = parse_datamashup(blob2)["pkg"]
    s1 = zipfile.ZipFile(io.BytesIO(pkg2)).read(
        next(n for n in zipfile.ZipFile(io.BytesIO(pkg2)).namelist() if n.lower().endswith("section1.m"))
    ).decode("utf-8")
    ok = ("shared qry_NormalizedFindings" in s1) and ("CAT #" in s1)
    print(f"Baked -> {out_path}")
    print(f"Verify: Section1.m re-extracted, contains corrected queries = {ok} ({len(s1)} chars)")
    if not ok:
        sys.exit("WARNING: round-trip verification did not find expected query text.")

def selftest():
    # construct a minimal *synthetic* DataMashup (NOT Excel-validated; just to prove byte surgery)
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="m" ContentType="application/x-ms-m"/></Types>')
        z.writestr("Config/Package.xml", '<Package xmlns="http://schemas.microsoft.com/DataMashup/2014/PackageMetadata"><Version>2.0</Version></Package>')
        z.writestr("Formulas/Section1.m", "section Section1;\nshared Old = 1;\n")
    d = {"version":0, "pkg":inner.getvalue(), "perm":b"<PermissionList/>", "meta":b"\x00\x00\x00\x00", "bind":b"", "trailer":b""}
    blob = build_datamashup(d)
    # wrap as the customXml would
    xml = '<?xml version="1.0" encoding="utf-8"?><DataMashup xmlns="http://schemas.microsoft.com/DataMashup">' + base64.b64encode(blob).decode() + '</DataMashup>'
    seed = "._selftest_seed.xlsx"
    with zipfile.ZipFile(seed, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/></Types>')
        z.writestr("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>')
        z.writestr("customXml/item1.xml", xml)
    newm = "section Section1;\nshared qry_NormalizedFindings = \"CAT #II token\";\n"
    open("._selftest.m","w").write(newm)
    bake(seed, "._selftest.m", "._selftest_baked.xlsx")
    for f in (seed, "._selftest.m", "._selftest_baked.xlsx"):
        try: os.remove(f)
        except OSError: pass
    print("SELFTEST PASSED: parse -> swap Section1.m -> reassemble -> re-extract round-trips correctly.")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed"); ap.add_argument("--m"); ap.add_argument("--out")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: selftest()
    elif a.seed and a.m and a.out: bake(a.seed, a.m, a.out)
    else: ap.error("provide --seed --m --out, or --selftest")
