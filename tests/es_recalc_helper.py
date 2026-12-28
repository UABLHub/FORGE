"""a26d test helper: recalculate a built workbook's Executive Summary with LibreOffice.

The static build leaves Raw Source as a one-row placeholder (Power Query loads it natively),
so the helper first writes the Raw Source columns the formulas read (SourceFile, SourcePath,
ImportStatus, SourceRow) from the Python lane's own import, exactly as qry_RawSource emits them.
LibreOffice then evaluates every formula independently of FORGE's Python numbers.
"""
import shutil
import subprocess
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.worksheet.table import Table


def soffice():
    return shutil.which("soffice") or shutil.which("libreoffice")


def fill_raw_source(g, workbook: Path, input_dir: Path, dest: Path) -> Path:
    raw, manifest = g.load_source_rows(input_dir)
    # a27c: qry_RawSource stamps every row of a file with that file's decode status (e.g. Imported_NOHEADER).
    status = {(m.get("SourcePath"), m.get("SourceFile")): m.get("RowImportStatus") or m.get("ImportStatus") for m in manifest}
    wb = load_workbook(workbook)
    idx = wb.sheetnames.index("Raw Source")
    wb.remove(wb["Raw Source"])
    ws = wb.create_sheet("Raw Source", idx)
    cols = ["SourceFile", "SourcePath", "ImportStatus", "SourceRow"]
    ws.append(cols)
    for r in raw:
        ws.append([r.get("SourceFile"), r.get("SourcePath"),
                   r.get("ImportStatus") or status.get((r.get("SourcePath"), r.get("SourceFile"))) or "Imported", r.get("SourceRow")])
    ws.add_table(Table(displayName="tblRawSource", ref=f"A1:D{max(ws.max_row, 2)}"))
    wb.save(dest)
    return dest


def recalc(src: Path, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    profile = out_dir / "lo_profile"
    # R5 minor: Path.as_uri() is a valid file URL on Windows too (file:///C:/...), unlike "file://" + path.
    subprocess.run([soffice(), f"-env:UserInstallation={profile.resolve().as_uri()}", "--headless", "--calc",
                    "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", str(out_dir), str(src)],
                   check=True, capture_output=True, timeout=600)
    return out_dir / src.name


def computed_summary(g, recalculated: Path):
    """{metric: (BuildValue, value LibreOffice computed in the Executive Summary cell)}."""
    wb = load_workbook(recalculated, read_only=True, data_only=True)
    try:
        rows = list(wb[g.ES_SOURCE_SHEET].iter_rows(values_only=True))
        hdr = list(rows[0][:len(g.ES_REGISTRY_HEADERS)])
        reg = [dict(zip(hdr, r)) for r in rows[1:] if r and r[0]]
        ws = wb[g.ES_SHEET]
        cells = {}
        for row in ws.iter_rows():
            for c in row:
                if hasattr(c, "coordinate"):
                    cells[c.coordinate] = c.value
        return {r["MetricKey"]: (r["BuildValue"], cells.get(r["Cell"]), r["LiveValue"]) for r in reg}
    finally:
        wb.close()
