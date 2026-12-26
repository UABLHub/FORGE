#!/usr/bin/env python3
"""
Process-Scans.py
----------------
Point this at a FOLDER of raw ACAS/Nessus CSV exports. It will:

  1. READ every CSV and CLASSIFY it by content (not just filename):
       - Scan family : Vulnerability (has populated CVE) vs Compliance/SCAP-STIG
                       (has 'Cross References' with CAT tokens, or Family =
                       'Policy Compliance', or a Compliance Result column).
       - Platform    : RHEL / Windows / Database / Application / Network / Other
                       (from STIG-ID prefix, Family, audit-file name, plugin
                       keywords, with the filename only as a hint).
  2. SHOW YOU THE PLAN for every file and PAUSE ("please stand by for
     confirmation"). You can Process, Correct an assignment, Skip a file, or Quit.
  3. On confirmation, AGGREGATE all vulnerability scans together and all
     compliance scans together, parse CAT severity from Cross References, and
     keep ONLY High/FAILED and Medium/MANUAL compliance rows in the POA&M
     (PASSED/Low are excluded from the POA&M but still counted for metrics).
  4. WRITE an aggregated workbook with an audit manifest, the two data sets,
     and a platform-aware dashboard (findings by platform, per-endpoint counts,
     severity / CAT spread, New vs Existing by appearance date, overdue posture).

Usage:
    python Process-Scans.py                         # interactive, folder = Downloads
    python Process-Scans.py --input-dir "C:\\Users\\kolaw\\Downloads"
    python Process-Scans.py --dry-run               # classify + show plan only
    python Process-Scans.py --yes                   # skip the confirmation prompt

Needs: Python 3 + openpyxl  (pip install openpyxl)
"""
import argparse, csv, glob, os, re, sys
from datetime import datetime, date, timedelta

DEFAULT_DIR = r"C:\Users\kolaw\Downloads"
COMPLIANCE_PLUGIN_IDS = {"21156", "21157", "24760", "66758"}
OUT_PREFIXES = ("POAM_Aggregated", "Master_POAM")  # skip our own outputs

# ----------------------------- classification -----------------------------
def sniff(path, max_rows=300):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        rdr = csv.DictReader(fh)
        headers = rdr.fieldnames or []
        rows = []
        for i, r in enumerate(rdr):
            rows.append(r)
            if i + 1 >= max_rows:
                break
    return headers, rows

def col(headers, *names):
    low = {h.lower().strip(): h for h in headers}
    for n in names:
        if n.lower() in low:
            return low[n.lower()]
    return None

def classify_family(headers, rows):
    reasons = []
    xref = col(headers, "Cross References", "Cross Reference", "Cross-References")
    fam = col(headers, "Family", "Plugin Family")
    res = col(headers, "Compliance Result", "Result")
    cve = col(headers, "CVE", "CVEs")
    typ = col(headers, "Type", "Plugin Type")
    plugin = col(headers, "Plugin", "Plugin ID")
    pout = col(headers, "Plugin Output", "Output")

    def anyrow(c, test):
        return bool(c) and any(test(r.get(c) or "") for r in rows)

    comp = 0
    # Real Cross References carry STIG tokens: CAT #II, Rule-ID #SV-..., STIG-ID #..., Vuln-ID #V-..., CCI #CCI-...
    if anyrow(xref, lambda v: re.search(r"CAT\s*[#|:]?\s*(III|II|I)\b", v, re.I)):
        comp += 2; reasons.append("Cross References carry a CAT token (e.g. 'CAT #II')")
    if anyrow(xref, lambda v: re.search(r"(Rule-ID|STIG-ID|Vuln-ID)\s*[#|:]", v, re.I)):
        comp += 2; reasons.append("Cross References carry STIG Rule-ID / STIG-ID / Vuln-ID")
    if anyrow(xref, lambda v: re.search(r"(DISA_Benchmark|auditFile)\s*[#|:]", v, re.I)):
        comp += 1; reasons.append("Cross References reference a DISA benchmark / audit file")
    # Plugin Output of a compliance check has these markers
    if anyrow(pout, lambda v: re.search(r"Check Name:|Policy Value:|Manual Review Required|Result:\s*(PASSED|FAILED|WARNING)", v, re.I)):
        comp += 1; reasons.append("Plugin Output has compliance markers (Check Name / Result / Policy Value)")
    if anyrow(fam, lambda v: "policy compliance" in v.lower()):
        comp += 1; reasons.append("Family = 'Policy Compliance'")
    if anyrow(res, lambda v: v.upper() in ("PASSED", "FAILED", "WARNING")):
        comp += 1; reasons.append("Compliance Result column present")
    if anyrow(typ, lambda v: v.lower() == "compliance"):
        comp += 1; reasons.append("Type = 'compliance'")
    if anyrow(plugin, lambda v: v.strip() in COMPLIANCE_PLUGIN_IDS):
        comp += 1; reasons.append("compliance engine Plugin ID (21156/21157/24760/66758)")

    vuln = 0
    if anyrow(cve, lambda v: re.search(r"CVE-\d{4}-\d+", v)):
        vuln += 2; reasons.append("populated CVE column")
    if anyrow(typ, lambda v: v.lower() in ("active", "passive", "agent")):
        vuln += 1; reasons.append("Type = active/passive/agent")

    if comp == 0 and vuln == 0:
        return "Unknown", reasons
    # STIG signals are decisive: a vuln scan never carries CAT/Rule-ID tokens
    return ("Compliance" if comp >= vuln else "Vulnerability"), reasons

PLAT_PATTERNS = [
    ("RHEL",        [r"rhel", r"red\s*hat", r"\blinux\b", r"centos", r"oracle\s*linux"]),
    ("Windows",     [r"\bwin(dows)?\b", r"\bwn10\b", r"\bwn22\b", r"\bwn16\b", r"ms_windows", r"microsoft windows"]),
    ("Database",    [r"\bdb\b", r"database", r"oracle", r"mssql", r"sql\s*server", r"postgre", r"mysql", r"mongo"]),
    ("Application", [r"\bapp(lication)?\b", r"web\s*server", r"cgi", r"apache", r"tomcat", r"iis", r"nginx"]),
    ("Network",     [r"cisco", r"\bnetwork\b", r"switch", r"router", r"juniper", r"firewall", r"palo\s*alto"]),
]

def classify_platform(fname, headers, rows):
    reasons = []
    text_blobs = []
    # content signals
    sid = col(headers, "STIG ID", "STIG-ID")
    fam = col(headers, "Family", "Plugin Family")
    aud = col(headers, "Audit File")
    name = col(headers, "Plugin Name", "Name")
    for r in rows[:120]:
        for c in (sid, fam, aud, name):
            if c and r.get(c):
                text_blobs.append(str(r.get(c)))
    content = " ".join(text_blobs).lower()

    def score(blob):
        sc = {}
        for plat, pats in PLAT_PATTERNS:
            for p in pats:
                if re.search(p, blob):
                    sc[plat] = sc.get(plat, 0) + 1
        return sc

    content_sc = score(content)
    fname_sc = score(fname.lower())

    plat = None
    if content_sc:
        plat = max(content_sc, key=content_sc.get)
        reasons.append(f"content matches {plat} (e.g. STIG ID / Family / audit file / plugin names)")
    fhint = max(fname_sc, key=fname_sc.get) if fname_sc else None
    if fhint:
        reasons.append(f"filename hints {fhint}")
    conflict = bool(plat and fhint and plat != fhint)
    if not plat:
        plat = fhint or "Other"
        if not fhint:
            reasons.append("no strong platform signal; defaulting to Other")
    return plat, reasons, conflict

def action_text(family):
    if family == "Compliance":
        return ("parse CAT from Cross References; KEEP High/FAILED + Medium/MANUAL, "
                "DROP Passed/Low (counted in metrics only); add to Compliance POA&M (aggregated)")
    if family == "Vulnerability":
        return "normalize and add to Vulnerabilities (aggregated)"
    return "SKIP - could not classify"

# ----------------------------- plan display -----------------------------
def print_plan(manifest):
    print("\n" + "=" * 78)
    print("INGEST PLAN  (review before processing)")
    print("=" * 78)
    for i, m in enumerate(manifest, 1):
        flag = "  <-- FILENAME/CONTENT CONFLICT" if m["conflict"] else ""
        print(f"\n[{i}] {m['file']}")
        print(f"      Detected : {m['family']}  /  {m['platform']}{flag}")
        print(f"      Rows     : {m['rows']}")
        print(f"      Because  : {'; '.join(m['family_reasons'] + m['platform_reasons']) or 'n/a'}")
        print(f"      Action   : {m['action']}")
    nv = sum(1 for m in manifest if m["family"] == "Vulnerability")
    nc = sum(1 for m in manifest if m["family"] == "Compliance")
    ns = sum(1 for m in manifest if m["family"] not in ("Vulnerability", "Compliance"))
    vp = sorted({m["platform"] for m in manifest if m["family"] == "Vulnerability"})
    cp = sorted({m["platform"] for m in manifest if m["family"] == "Compliance"})
    print("\n" + "-" * 78)
    print(f"SUMMARY: {nv} vulnerability file(s) [{', '.join(vp) or '-'}], "
          f"{nc} compliance file(s) [{', '.join(cp) or '-'}], {ns} skipped.")
    print("Vulnerability scans will be aggregated together; compliance scans aggregated together.")
    print("Dashboard metrics will break findings out by platform (RHEL / Windows / Database / ...).")
    print("-" * 78)
    print("\n*** PLEASE STAND BY FOR CONFIRMATION ***")

def correction_loop(manifest):
    plats = ["RHEL", "Windows", "Database", "Application", "Network", "Other"]
    while True:
        print_plan(manifest)
        choice = input("\n[P]rocess as shown   [C]orrect a file   [S]kip a file   [Q]uit : ").strip().lower()
        if choice == "p":
            return True
        if choice == "q":
            return False
        if choice in ("c", "s"):
            try:
                idx = int(input("  File number: ").strip()) - 1
                assert 0 <= idx < len(manifest)
            except (ValueError, AssertionError):
                print("  invalid number"); continue
            if choice == "s":
                manifest[idx]["family"] = "Skipped"
                manifest[idx]["action"] = "SKIP (user)"
                continue
            fam = input("  Family - [V]ulnerability / [C]ompliance / [K]skip : ").strip().lower()
            fam = {"v": "Vulnerability", "c": "Compliance", "k": "Skipped"}.get(fam)
            if not fam:
                print("  unchanged"); continue
            manifest[idx]["family"] = fam
            print("  Platform options: " + ", ".join(f"{n+1}={p}" for n, p in enumerate(plats)))
            try:
                pidx = int(input("  Platform number: ").strip()) - 1
                manifest[idx]["platform"] = plats[pidx]
            except (ValueError, IndexError):
                print("  platform unchanged")
            manifest[idx]["conflict"] = False
            manifest[idx]["action"] = action_text(fam) if fam != "Skipped" else "SKIP (user)"
            manifest[idx]["family_reasons"] = ["set by user"]
            manifest[idx]["platform_reasons"] = ["set by user"]
        else:
            print("  pick P, C, S or Q")

# ----------------------------- normalization -----------------------------
def parse_cat(xref):
    # Real ACAS Cross References format is a comma-separated list of "<framework> #<value>"
    # tokens, e.g. "...,CAT #II,CCI #CCI-000764,Rule-ID #SV-...". CAT severity = the CAT token.
    m = re.search(r"CAT\s*[#|:]?\s*(III|II|I)\b", xref or "", re.IGNORECASE)
    return f"CAT {m.group(1).upper()}" if m else "Unknown"

def xref_field(xref, label, valpat):
    m = re.search(label + r"\s*[#|:]?\s*(" + valpat + r")", xref or "", re.IGNORECASE)
    return m.group(1) if m else ""

def to_date(s):
    s = (s or "").strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d-%b-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None

def vuln_mandate(sev):
    s = (sev or "").lower()
    if s in ("critical", "high"): return 21
    if s == "medium": return 45
    if s in ("low", "info"): return 180
    return ""

def cat_mandate(cat):
    return {"CAT I": 30, "CAT II": 90, "CAT III": 180}.get(cat, "")

def load_vuln(path, platform, sourcefile):
    headers, _ = sniff(path, 1)
    out = []
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        for r in csv.DictReader(fh):
            g = lambda *n: (r.get(col(headers, *n)) or "").strip()
            out.append({
                "SourceFile": sourcefile, "Platform": platform,
                "Plugin": g("Plugin", "Plugin ID"), "Name": g("Plugin Name", "Name"),
                "Severity": g("Severity") or "Info", "CVE": g("CVE", "CVEs"),
                "Exploit": g("Exploit?", "Exploit"), "Host": g("Host ID", "Host", "NetBIOS Name"),
                "IP": g("IP Address", "IP"), "DNS": g("DNS Name", "DNS"),
                "First": g("First Discovered", "First Seen"), "Last": g("Last Observed", "Last Seen"),
                "Patch": g("Patch Publication Date"),
            })
    return out

def resolve_result(sev, result_col, plugin_output):
    """Return FAILED / MANUAL / PASSED using the best available signal."""
    r = (result_col or "").upper()
    if r in ("FAILED", "WARNING", "PASSED"):
        return {"FAILED": "FAILED", "WARNING": "MANUAL", "PASSED": "PASSED"}[r]
    m = re.search(r"Result:\s*(PASSED|FAILED|WARNING)", plugin_output or "", re.IGNORECASE)
    if m:
        return {"FAILED": "FAILED", "WARNING": "MANUAL", "PASSED": "PASSED"}[m.group(1).upper()]
    s = (sev or "").lower()
    if s == "high": return "FAILED"
    if s == "medium": return "MANUAL"
    if s in ("low", "info"): return "PASSED"
    return "UNKNOWN"

def load_comp(path, platform, sourcefile):
    headers, _ = sniff(path, 1)
    kept, dropped = [], 0
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        for r in csv.DictReader(fh):
            g = lambda *n: (r.get(col(headers, *n)) or "").strip()
            sev = g("Severity") or ""
            xref = g("Cross References", "Cross Reference")
            pout = g("Plugin Output", "Output")
            result = resolve_result(sev, g("Compliance Result", "Result"), pout)
            # Keep FAILED (High) and MANUAL (Medium/WARNING); drop PASSED (Low)
            if result not in ("FAILED", "MANUAL"):
                dropped += 1
                continue
            # Everything below is pulled out of the real Cross References cell
            kept.append({
                "SourceFile": sourcefile, "Platform": platform,
                "Plugin": g("Plugin", "Plugin ID"), "Name": g("Plugin Name", "Name"),
                "Severity": sev, "Result": result,
                "CAT": parse_cat(xref),
                "CCI": xref_field(xref, "CCI", r"CCI-\d+"),
                "STIGID": (xref_field(xref, "STIG-ID", r"[A-Za-z0-9\-]+") or g("STIG ID", "STIG-ID")),
                "RuleID": xref_field(xref, "Rule-ID", r"SV-[A-Za-z0-9_]+"),
                "VulnID": xref_field(xref, "Vuln-ID", r"V-\d+"),
                "Host": g("Host ID", "Host", "NetBIOS Name"),
                "IP": g("IP Address", "IP"), "DNS": g("DNS Name", "DNS"),
                "First": g("First Discovered", "First Seen"), "Last": g("Last Observed", "Last Seen"),
            })
    return kept, dropped

# ----------------------------- workbook -----------------------------
def build_workbook(out_path, manifest, vulns, comps, comp_dropped, asof, window):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.formatting.rule import CellIsRule
    from openpyxl.chart import BarChart, PieChart, Reference
    from openpyxl.utils import get_column_letter

    F = "Arial"
    navy = PatternFill("solid", fgColor="1F4E78"); midb = PatternFill("solid", fgColor="2E75B6")
    lblue = PatternFill("solid", fgColor="D9E1F2"); green = PatternFill("solid", fgColor="C6EFCE")
    red = PatternFill("solid", fgColor="FFC7CE"); amber = PatternFill("solid", fgColor="FFEB9C")
    hf = Font(name=F, size=10, bold=True, color="FFFFFF"); tf = Font(name=F, size=14, bold=True, color="FFFFFF")
    bf = Font(name=F, size=10, bold=True); rf = Font(name=F, size=10)
    gtx = Font(name=F, size=10, color="006100"); rtx = Font(name=F, size=10, color="9C0006", bold=True)
    atx = Font(name=F, size=10, color="9C6500")
    thin = Side(style="thin", color="BFBFBF"); bd = Border(thin, thin, thin, thin)
    ctr = Alignment(horizontal="center", vertical="center", wrap_text=True)
    lft = Alignment(horizontal="left", vertical="center", wrap_text=True)
    wb = openpyxl.Workbook()

    def hdr(ws, row, names, fill=navy):
        for i, h in enumerate(names, 1):
            c = ws.cell(row=row, column=i, value=h); c.font = hf; c.fill = fill; c.alignment = ctr; c.border = bd

    # ---------- Ingest Manifest ----------
    ws = wb.active; ws.title = "Ingest Manifest"; ws.sheet_view.showGridLines = False
    ws.merge_cells("A1:I1"); c = ws["A1"]; c.value = "INGEST MANIFEST — Classification & Disposition (audit record)"
    c.font = tf; c.fill = navy; c.alignment = ctr
    ws["A2"] = f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}  |  As-of (scan) date: {asof}  |  New-finding window: {window} days"
    ws["A2"].font = Font(name=F, size=9, italic=True, color="595959"); ws.merge_cells("A2:I2")
    hdr(ws, 3, ["File", "Detected Family", "Platform", "Rows In", "Kept in POA&M/Vuln", "Conflict?", "Classification Basis", "Action", "Status"])
    r = 4
    for m in manifest:
        vals = [m["file"], m["family"], m["platform"], m["rows"], m.get("kept", ""),
                "YES" if m["conflict"] else "no", "; ".join(m["family_reasons"] + m["platform_reasons"]),
                m["action"], m.get("status", "processed" if m["family"] in ("Vulnerability", "Compliance") else "skipped")]
        for i, v in enumerate(vals, 1):
            cell = ws.cell(row=r, column=i, value=v); cell.font = rf; cell.border = bd
            cell.alignment = lft if i in (1, 7, 8) else ctr
            if i == 1: cell.fill = lblue; cell.font = bf
            if i == 2 and v == "Vulnerability": cell.fill = lblue
            if i == 6 and v == "YES": cell.fill = amber; cell.font = atx
            if i == 9 and v == "skipped": cell.fill = red; cell.font = rtx
        r += 1
    for cl, w in zip("ABCDEFGHI", [34, 16, 12, 9, 16, 10, 46, 42, 12]):
        ws.column_dimensions[cl].width = w
    ws.freeze_panes = "A4"

    # ---------- helper to write a data sheet ----------
    def data_sheet(title, headers_list, rows, build_row, asof_cell_needed=True):
        ws = wb.create_sheet(title); ws.sheet_view.showGridLines = False
        last = get_column_letter(len(headers_list))
        ws.merge_cells(f"A1:{last}1"); c = ws["A1"]; c.value = title
        c.font = tf; c.fill = navy; c.alignment = ctr
        ws["A2"] = "As-of date:"; ws["A2"].font = bf
        ws["B2"] = asof; ws["B2"].number_format = "yyyy-mm-dd"; ws["B2"].font = bf
        ws["C2"] = "New window (days):"; ws["C2"].font = bf; ws["D2"] = window; ws["D2"].font = bf
        hdr(ws, 3, headers_list)
        rr = 4
        for item in rows:
            build_row(ws, rr, item)
            for i in range(1, len(headers_list) + 1):
                cell = ws.cell(row=rr, column=i); cell.border = bd
                if cell.font is None or cell.font.name != F:
                    cell.font = rf
            rr += 1
        ws.freeze_panes = "A4"
        return ws, rr - 1

    # ---------- Vulnerabilities (All) ----------
    vcols = ["SourceFile", "Platform", "Plugin", "Plugin Name", "Severity", "CVE", "Exploit?",
             "Host ID", "IP Address", "DNS Name", "First Discovered", "Last Observed",
             "Patch Pub Date", "Age", "Days Open", "Mandate (Days)", "Mandate Due", "Mandate Status"]
    def vrow(ws, rr, it):
        first = to_date(it["First"]); last = to_date(it["Last"])
        vals = [it["SourceFile"], it["Platform"], it["Plugin"], it["Name"], it["Severity"] or "Info",
                it["CVE"], it["Exploit"], it["Host"], it["IP"], it["DNS"],
                first, last, to_date(it["Patch"])]
        for i, v in enumerate(vals, 1):
            cell = ws.cell(row=rr, column=i, value=v); cell.font = rf
            cell.alignment = lft if i in (4,) else ctr
            if i in (11, 12, 13): cell.number_format = "yyyy-mm-dd"
        ws.cell(row=rr, column=14, value=f'=IF(K{rr}="","",IF(K{rr}>=($B$2-$D$2),"New","Existing"))')
        ws.cell(row=rr, column=15, value=f'=IF(K{rr}="","",$B$2-K{rr})').number_format = "0"
        ws.cell(row=rr, column=16, value=(f'=IF(OR(E{rr}="Critical",E{rr}="High"),21,IF(E{rr}="Medium",45,'
                                          f'IF(OR(E{rr}="Low",E{rr}="Info"),180,"")))')).number_format = "0"
        ws.cell(row=rr, column=17, value=f'=IF(OR(K{rr}="",P{rr}=""),"",K{rr}+P{rr})').number_format = "yyyy-mm-dd"
        ws.cell(row=rr, column=18, value=f'=IF(Q{rr}="","",IF($B$2>Q{rr},"OVERDUE","On Track"))')
    wsV, vlast = data_sheet("Vulnerabilities (All)", vcols, vulns, vrow)
    if vlast >= 4:
        wsV.conditional_formatting.add(f"E4:E{vlast}", CellIsRule(operator="equal", formula=['"Critical"'], fill=red, font=rtx))
        wsV.conditional_formatting.add(f"E4:E{vlast}", CellIsRule(operator="equal", formula=['"High"'], fill=red, font=rtx))
        wsV.conditional_formatting.add(f"E4:E{vlast}", CellIsRule(operator="equal", formula=['"Medium"'], fill=amber, font=atx))
        wsV.conditional_formatting.add(f"R4:R{vlast}", CellIsRule(operator="equal", formula=['"OVERDUE"'], fill=red, font=rtx))
        wsV.conditional_formatting.add(f"R4:R{vlast}", CellIsRule(operator="equal", formula=['"On Track"'], fill=green, font=gtx))
    for cl, w in zip("ABCDEFGHIJKLMNOPQR", [22,11,9,40,9,16,8,12,13,22,14,13,13,9,9,12,13,13]):
        wsV.column_dimensions[cl].width = w

    # ---------- Compliance POA&M (All) ----------
    ccols = ["SourceFile", "Platform", "Plugin", "STIG Rule", "ACAS Severity", "Result", "CAT",
             "STIG ID", "Host ID", "IP Address", "DNS Name", "First Discovered", "Last Observed",
             "Age", "Days Open", "Mandate (Days)", "Mandate Due", "Mandate Status"]
    def crow(ws, rr, it):
        first = to_date(it["First"]); last = to_date(it["Last"])
        vals = [it["SourceFile"], it["Platform"], it["Plugin"], it["Name"], it["Severity"], it["Result"],
                it["CAT"], it["STIGID"], it["Host"], it["IP"], it["DNS"], first, last]
        for i, v in enumerate(vals, 1):
            cell = ws.cell(row=rr, column=i, value=v); cell.font = rf
            cell.alignment = lft if i in (4,) else ctr
            if i in (12, 13): cell.number_format = "yyyy-mm-dd"
        ws.cell(row=rr, column=14, value=f'=IF(L{rr}="","",IF(L{rr}>=($B$2-$D$2),"New","Existing"))')
        ws.cell(row=rr, column=15, value=f'=IF(L{rr}="","",$B$2-L{rr})').number_format = "0"
        ws.cell(row=rr, column=16, value=f'=IF(G{rr}="CAT I",30,IF(G{rr}="CAT II",90,IF(G{rr}="CAT III",180,"")))').number_format = "0"
        ws.cell(row=rr, column=17, value=f'=IF(OR(L{rr}="",P{rr}=""),"",L{rr}+P{rr})').number_format = "yyyy-mm-dd"
        ws.cell(row=rr, column=18, value=f'=IF(Q{rr}="","",IF($B$2>Q{rr},"OVERDUE","On Track"))')
    wsC, clast = data_sheet("Compliance POA&M (All)", ccols, comps, crow)
    if clast >= 4:
        wsC.conditional_formatting.add(f"G4:G{clast}", CellIsRule(operator="equal", formula=['"CAT I"'], fill=red, font=rtx))
        wsC.conditional_formatting.add(f"G4:G{clast}", CellIsRule(operator="equal", formula=['"CAT II"'], fill=amber, font=atx))
        wsC.conditional_formatting.add(f"F4:F{clast}", CellIsRule(operator="equal", formula=['"FAILED"'], fill=red, font=rtx))
        wsC.conditional_formatting.add(f"R4:R{clast}", CellIsRule(operator="equal", formula=['"OVERDUE"'], fill=red, font=rtx))
    for cl, w in zip("ABCDEFGHIJKLMNOPQR", [22,11,9,42,12,9,9,16,12,13,22,14,13,9,9,12,13,13]):
        wsC.column_dimensions[cl].width = w

    # ---------- Dashboard ----------
    ws = wb.create_sheet("Dashboard"); ws.sheet_view.showGridLines = False
    ws.merge_cells("A1:J1"); c = ws["A1"]; c.value = "AGGREGATED DASHBOARD — Vulnerability + Compliance, by Platform"
    c.font = tf; c.fill = navy; c.alignment = ctr
    ws.merge_cells("A2:J2"); ws["A2"] = f"As-of (scan) date: {asof}   |   New-finding window: {window} days   |   Compliance POA&M excludes PASSED/Low (counted in pass-rate below)."
    ws["A2"].font = Font(name=F, size=9, italic=True, color="595959")
    PLATS = ["RHEL", "Windows", "Database", "Application", "Network", "Other"]
    VP = f"'Vulnerabilities (All)'!$B$4:$B$5000"; VS = f"'Vulnerabilities (All)'!$E$4:$E$5000"
    VST = f"'Vulnerabilities (All)'!$R$4:$R$5000"; VAGE = f"'Vulnerabilities (All)'!$N$4:$N$5000"
    CP = f"'Compliance POA&M (All)'!$B$4:$B$5000"; CCAT = f"'Compliance POA&M (All)'!$G$4:$G$5000"
    CST = f"'Compliance POA&M (All)'!$R$4:$R$5000"; CAGE = f"'Compliance POA&M (All)'!$N$4:$N$5000"

    # Vulns by platform
    r = 4; ws.cell(row=r, column=1, value="Vulnerabilities by Platform").font = bf
    ws.cell(row=r, column=1).fill = lblue; ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    r += 1; hdr(ws, r, ["Platform", "Findings"]); vbp_hdr = r; r += 1; vbp_start = r
    for p in PLATS:
        ws.cell(row=r, column=1, value=p).font = rf; ws.cell(row=r, column=1).border = bd
        ws.cell(row=r, column=2, value=f'=COUNTIF({VP},"{p}")').font = bf; ws.cell(row=r, column=2).border = bd
        r += 1
    vbp_end = r - 1

    # Compliance by platform
    cbp_anchor = vbp_hdr
    ws.cell(row=cbp_anchor - 1, column=4, value="Compliance POA&M by Platform").font = bf
    ws.cell(row=cbp_anchor - 1, column=4).fill = lblue; ws.merge_cells(start_row=cbp_anchor - 1, start_column=4, end_row=cbp_anchor - 1, end_column=5)
    hdr(ws, cbp_anchor, ["Platform", "Findings"]); 
    rr = cbp_anchor + 1; cbp_start = rr
    for p in PLATS:
        ws.cell(row=rr, column=4, value=p).font = rf; ws.cell(row=rr, column=4).border = bd
        ws.cell(row=rr, column=5, value=f'=COUNTIF({CP},"{p}")').font = bf; ws.cell(row=rr, column=5).border = bd
        rr += 1
    cbp_end = rr - 1

    # Vuln severity spread
    r = vbp_end + 2; ws.cell(row=r, column=1, value="Vulnerability Severity Spread").font = bf
    ws.cell(row=r, column=1).fill = lblue; ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    r += 1; hdr(ws, r, ["Severity", "Count"]); vss_hdr = r; r += 1; vss_start = r
    for s in ["Critical", "High", "Medium", "Low"]:
        ws.cell(row=r, column=1, value=s).font = rf; ws.cell(row=r, column=1).border = bd
        ws.cell(row=r, column=2, value=f'=COUNTIF({VS},"{s}")').font = bf; ws.cell(row=r, column=2).border = bd
        r += 1
    vss_end = r - 1

    # Compliance CAT spread
    rr = vss_hdr; ws.cell(row=rr - 1, column=4, value="Compliance CAT Spread (POA&M)").font = bf
    ws.cell(row=rr - 1, column=4).fill = lblue; ws.merge_cells(start_row=rr - 1, start_column=4, end_row=rr - 1, end_column=5)
    hdr(ws, rr, ["CAT", "Count"]); rr += 1; ccat_start = rr
    for s in ["CAT I", "CAT II", "CAT III"]:
        ws.cell(row=rr, column=4, value=s).font = rf; ws.cell(row=rr, column=4).border = bd
        ws.cell(row=rr, column=5, value=f'=COUNTIF({CCAT},"{s}")').font = bf; ws.cell(row=rr, column=5).border = bd
        rr += 1
    ccat_end = rr - 1

    # Per-endpoint-type table (distinct hosts computed in Python -> values)
    r = vss_end + 2
    ws.cell(row=r, column=1, value="Per Endpoint Type").font = bf; ws.cell(row=r, column=1).fill = lblue
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4); r += 1
    hdr(ws, r, ["Platform", "Vuln Findings", "Distinct Hosts", "Avg / Host"]); r += 1
    # distinct hosts per platform from vulns
    from collections import defaultdict
    hosts_by_plat = defaultdict(set); finds_by_plat = defaultdict(int)
    for v in vulns:
        hosts_by_plat[v["Platform"]].add(v["Host"]); finds_by_plat[v["Platform"]] += 1
    for p in PLATS:
        dh = len(hosts_by_plat.get(p, set())); fn = finds_by_plat.get(p, 0)
        ws.cell(row=r, column=1, value=p).font = rf
        ws.cell(row=r, column=2, value=fn).font = bf
        ws.cell(row=r, column=3, value=dh).font = bf
        ws.cell(row=r, column=4, value=(round(fn / dh, 1) if dh else 0)).font = bf
        for i in range(1, 5): ws.cell(row=r, column=i).border = bd
        r += 1

    # New vs Existing + overdue + pass-rate KPIs
    r += 1; ws.cell(row=r, column=1, value="Posture & Aging").font = bf; ws.cell(row=r, column=1).fill = lblue
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2); r += 1
    kpis = [
        ("Vuln findings (total)", f'=COUNTA({VP})'),
        ("Vuln New", f'=COUNTIF({VAGE},"New")'),
        ("Vuln Existing", f'=COUNTIF({VAGE},"Existing")'),
        ("Vuln OVERDUE", f'=COUNTIF({VST},"OVERDUE")'),
        ("Compliance POA&M (total)", f'=COUNTA({CP})'),
        ("Compliance New", f'=COUNTIF({CAGE},"New")'),
        ("Compliance OVERDUE", f'=COUNTIF({CST},"OVERDUE")'),
        ("Compliance checks PASSED (excluded)", str(comp_dropped)),
    ]
    for label, f in kpis:
        ws.cell(row=r, column=1, value=label).font = rf; ws.cell(row=r, column=1).border = bd
        cc = ws.cell(row=r, column=2, value=(int(f) if f.isdigit() else f)); cc.font = bf; cc.border = bd
        r += 1

    # charts
    ch = BarChart(); ch.type = "col"; ch.title = "Vulnerabilities by Platform"; ch.legend = None
    ch.add_data(Reference(ws, min_col=2, min_row=vbp_hdr, max_row=vbp_end), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=vbp_start, max_row=vbp_end))
    ch.height = 6.5; ch.width = 11; ws.add_chart(ch, "G4")

    ch2 = BarChart(); ch2.type = "col"; ch2.title = "Compliance POA&M by Platform"; ch2.legend = None
    ch2.add_data(Reference(ws, min_col=5, min_row=cbp_anchor, max_row=cbp_end), titles_from_data=True)
    ch2.set_categories(Reference(ws, min_col=4, min_row=cbp_start, max_row=cbp_end))
    ch2.height = 6.5; ch2.width = 11; ws.add_chart(ch2, "G19")

    pie = PieChart(); pie.title = "Vuln Severity Mix"
    pie.add_data(Reference(ws, min_col=2, min_row=vss_hdr, max_row=vss_end), titles_from_data=True)
    pie.set_categories(Reference(ws, min_col=1, min_row=vss_start, max_row=vss_end))
    pie.height = 6.5; pie.width = 11; ws.add_chart(pie, "G34")

    ch3 = BarChart(); ch3.type = "col"; ch3.title = "Compliance CAT Spread"; ch3.legend = None
    ch3.add_data(Reference(ws, min_col=5, min_row=ccat_start - 1, max_row=ccat_end), titles_from_data=True)
    ch3.set_categories(Reference(ws, min_col=4, min_row=ccat_start, max_row=ccat_end))
    ch3.height = 6.5; ch3.width = 11; ws.add_chart(ch3, "G49")

    for cl, w in zip("ABCDEF", [30, 14, 14, 12, 12, 4]):
        ws.column_dimensions[cl].width = w

    wb.save(out_path)

# ----------------------------- main -----------------------------
def main():
    ap = argparse.ArgumentParser(description="Classify, confirm, and aggregate ACAS scan exports into a POA&M workbook.")
    ap.add_argument("--input-dir", default=DEFAULT_DIR)
    ap.add_argument("--out-dir", default=DEFAULT_DIR)
    ap.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    ap.add_argument("--dry-run", action="store_true", help="classify and show the plan only")
    ap.add_argument("--new-window-days", type=int, default=30)
    args = ap.parse_args()

    files = [f for f in sorted(glob.glob(os.path.join(args.input_dir, "*.csv")))
             if not os.path.basename(f).startswith(OUT_PREFIXES)]
    if not files:
        print(f"No CSV files found in {args.input_dir}"); sys.exit(1)

    print(f"Scanning folder: {args.input_dir}\nFound {len(files)} CSV file(s). Reading and classifying...")
    manifest = []
    for f in files:
        headers, rows = sniff(f)
        fam, freasons = classify_family(headers, rows)
        plat, preasons, conflict = classify_platform(os.path.basename(f), headers, rows)
        # count actual CSV records (multi-line quoted fields must not inflate the count)
        with open(f, newline="", encoding="utf-8-sig", errors="replace") as fh:
            total = max(sum(1 for _ in csv.reader(fh)) - 1, 0)
        manifest.append({"path": f, "file": os.path.basename(f), "family": fam, "platform": plat,
                         "rows": total, "family_reasons": freasons, "platform_reasons": preasons,
                         "conflict": conflict, "action": action_text(fam)})

    if args.dry_run:
        print_plan(manifest)
        print("\n(dry run — nothing processed)")
        return
    if args.yes:
        print_plan(manifest)
        print("\n--yes supplied: proceeding without prompt.")
    else:
        if not correction_loop(manifest):
            print("Aborted. Nothing written."); return

    # process
    vulns, comps, comp_dropped = [], [], 0
    alldates = []
    for m in manifest:
        if m["family"] == "Vulnerability":
            rows = load_vuln(m["path"], m["platform"], m["file"])
            vulns += rows; m["kept"] = len(rows); m["status"] = "processed"
            alldates += [to_date(x["Last"]) for x in rows]
        elif m["family"] == "Compliance":
            kept, dropped = load_comp(m["path"], m["platform"], m["file"])
            comps += kept; comp_dropped += dropped; m["kept"] = len(kept); m["status"] = "processed"
            alldates += [to_date(x["Last"]) for x in kept]
        else:
            m["kept"] = 0; m["status"] = "skipped"

    asof = max([d for d in alldates if d], default=date.today())
    os.makedirs(args.out_dir, exist_ok=True)
    out_path = os.path.join(args.out_dir, f"POAM_Aggregated_{asof.strftime('%Y%m%d')}.xlsx")
    build_workbook(out_path, manifest, vulns, comps, comp_dropped, asof, args.new_window_days)

    print(f"\nDONE.\n  Vulnerability findings aggregated : {len(vulns)}")
    print(f"  Compliance POA&M rows (High/Med)  : {len(comps)}   (PASSED/Low excluded: {comp_dropped})")
    print(f"  As-of (scan) date                 : {asof}")
    print(f"  Workbook                          : {out_path}")

if __name__ == "__main__":
    main()
