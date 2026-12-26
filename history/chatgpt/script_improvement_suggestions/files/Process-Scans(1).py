#!/usr/bin/env python3
"""
Process-Scans.py  (v3)
----------------------
Point this at a FOLDER of raw ACAS/Nessus CSV exports. It classifies each file by
CONTENT (not just filename), shows the plan and PAUSES for confirmation, detects
duplicate files, then aggregates vulnerability scans together and compliance scans
together into a richly-tabbed POA&M workbook.

Conservation of rows: every input data row lands in exactly one visible bin -
Vulnerabilities / Compliance POA&M / Passed-Excluded / Needs Review - and the
Ingest Manifest reconciles Rows In == Vuln + POA&M + Passed + Review per file.

Noise tolerated: admin preamble above the table, ragged rows, vulns with no CVE,
compliance with no Cross References (CAT -> "Unknown - REVIEW"), blank/spacer rows,
COMBO exports (routed per row), extra columns, and unreadable junk files (flagged).

Workbook tabs produced:
  ReadMe & Guidance | Ingest Manifest | Validation | Dashboard |
  Compliance Summary | Compliance POA&M (All) | Compliance - <Platform> (per stack) |
  Vulnerabilities (All) | [Passed Evidence, with --include-passed] | Needs Review

Usage:
    python Process-Scans.py
    python Process-Scans.py --input-dir "C:\\Users\\kolaw\\Downloads"
    python Process-Scans.py --dry-run
    python Process-Scans.py --yes
    python Process-Scans.py --include-passed        # add a PASSED/Low evidence tab
    python Process-Scans.py --list-exceptions

Needs: Python 3 + openpyxl  (pip install openpyxl)
"""
import argparse, csv, glob, hashlib, os, re, sys
from collections import defaultdict, Counter
from datetime import datetime, date

DEFAULT_DIR = r"C:\Users\kolaw\Downloads"
COMPLIANCE_PLUGIN_IDS = {"21156", "21157", "24760", "66758"}
OUT_PREFIXES = ("POAM_Aggregated", "Master_POAM")
PCOLOR = {"RHEL": "C00000", "Windows": "2E75B6", "Database": "548235",
          "Network": "ED7D31", "Application": "7030A0", "Other": "808080"}

KNOWN_HEADERS = {
    "plugin","plugin id","pluginid","plugin name","name","severity","risk","risk factor",
    "ip address","ip","dns name","dns","netbios name","host","host id","asset","asset uuid",
    "cve","cves","cross references","cross reference","cross-references","synopsis","description",
    "solution","steps to remediate","plugin output","output","first discovered","first seen",
    "last observed","last seen","patch publication date","family","plugin family","type",
    "plugin type","protocol","port","cvss","cvss v3.0 base score","cvss base score","vpr",
    "compliance result","result","stig id","stig-id","rule id","rule-id","cci","audit file",
    "see also","exploit?","exploit","exploit available","vuln-id","vuln id","state","repository","check",
}

# ----------------------------- robust reading -----------------------------
def find_header(rows, scan=30):
    best_i, best_score = 0, -1
    for i in range(min(scan, len(rows))):
        cells = [(c or "").strip().lower() for c in rows[i]]
        nb = [c for c in cells if c]
        score = sum(1 for c in nb if c in KNOWN_HEADERS)
        if "plugin name" in cells or "plugin" in cells: score += 1
        if "cross references" in cells or "cve" in cells: score += 1
        if score > best_score: best_score, best_i = score, i
    found = best_score >= 3
    preamble = [", ".join((c or "").strip() for c in r if (c or "").strip()) for r in rows[:best_i]]
    return (best_i if found else 0), (rows[best_i] if rows else []), [p for p in preamble if p], found

def read_table(path):
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        rows = list(csv.reader(fh))
    if not rows: return [], [], [], False, 0
    off, headers, pre, found = find_header(rows)
    headers = [(h or f"col{j}").strip() for j, h in enumerate(headers)]
    recs = []
    for r in rows[off + 1:]:
        r = list(r) + [""] * (len(headers) - len(r))
        recs.append({headers[j]: r[j] for j in range(len(headers))})
    return headers, recs, pre, found, len(headers)

def col(headers, *names):
    low = {h.lower().strip(): h for h in headers}
    for n in names:
        if n.lower() in low: return low[n.lower()]
    return None

def cols_map(h):
    return {
        "plugin": col(h, "Plugin", "Plugin ID"), "name": col(h, "Plugin Name", "Name"),
        "sev": col(h, "Severity", "Risk Factor", "Risk"), "ip": col(h, "IP Address", "IP"),
        "dns": col(h, "DNS Name", "DNS"), "host": col(h, "Host ID", "Host", "NetBIOS Name", "Asset"),
        "cve": col(h, "CVE", "CVEs"), "xref": col(h, "Cross References", "Cross Reference", "Cross-References"),
        "pout": col(h, "Plugin Output", "Output"), "result": col(h, "Compliance Result", "Result"),
        "first": col(h, "First Discovered", "First Seen"), "last": col(h, "Last Observed", "Last Seen"),
        "patch": col(h, "Patch Publication Date"), "exploit": col(h, "Exploit?", "Exploit", "Exploit Available"),
        "family": col(h, "Family", "Plugin Family"), "typ": col(h, "Type", "Plugin Type"),
        "solution": col(h, "Solution", "Steps to Remediate"), "desc": col(h, "Description"),
        "accept": col(h, "Accept Risk Comment", "Risk Acceptance"), "check": col(h, "Check", "Check Text"),
    }

def gv(rec, cm, key):
    c = cm.get(key)
    return (rec.get(c) or "").strip() if c else ""

def excerpt(s, n=280):
    return re.sub(r"\s+", " ", (s or "")).strip()[:n]

# ----------------------------- parsing -----------------------------
def parse_cat(x):
    m = re.search(r"CAT\s*[#|:]?\s*(III|II|I)\b", x or "", re.I)
    return f"CAT {m.group(1).upper()}" if m else "Unknown"

def xref_field(x, label, valpat):
    m = re.search(label + r"\s*[#|:]?\s*(" + valpat + r")", x or "", re.I)
    return m.group(1) if m else ""

def has_compliance_markers(x, p, plugin):
    if re.search(r"CAT\s*[#|:]?\s*(III|II|I)\b", x or "", re.I): return True
    if re.search(r"(Rule-ID|STIG-ID|Vuln-ID)\s*[#|:]", x or "", re.I): return True
    if re.search(r"(DISA_Benchmark|auditFile)\s*[#|:]", x or "", re.I): return True
    if re.search(r"Check Name:|Policy Value:|Manual Review Required|Result:\s*(PASSED|FAILED|WARNING)", p or "", re.I): return True
    if (plugin or "").strip() in COMPLIANCE_PLUGIN_IDS: return True
    return False

def resolve_result(sev, rc, p):
    r = (rc or "").upper()
    if r in ("FAILED", "WARNING", "PASSED"): return {"FAILED":"FAILED","WARNING":"MANUAL","PASSED":"PASSED"}[r]
    m = re.search(r"Result:\s*(PASSED|FAILED|WARNING)", p or "", re.I)
    if m: return {"FAILED":"FAILED","WARNING":"MANUAL","PASSED":"PASSED"}[m.group(1).upper()]
    s = (sev or "").lower()
    if s == "high": return "FAILED"
    if s == "medium": return "MANUAL"
    if s in ("low", "info", "informational"): return "PASSED"
    return "UNKNOWN"

def to_date(s):
    s = (s or "").strip()
    for fmt in ("%Y-%m-%d","%m/%d/%Y","%d-%b-%Y","%Y/%m/%d","%b %d, %Y","%b %d %Y"):
        try: return datetime.strptime(s, fmt).date()
        except ValueError: pass
    return None

def raw_preview(rec):
    return " | ".join(f"{k}={v}" for k, v in rec.items() if (v or "").strip())[:120] or "(empty)"

# ----------------------------- classification -----------------------------
def classify_family(headers, recs):
    cm = cols_map(headers); reasons = []
    def anyrow(key, t):
        c = cm.get(key)
        return bool(c) and any(t(r.get(c) or "") for r in recs)
    comp = 0
    if anyrow("xref", lambda v: re.search(r"CAT\s*[#|:]?\s*(III|II|I)\b", v, re.I)):
        comp += 2; reasons.append("Cross References carry a CAT token (e.g. 'CAT #II')")
    if anyrow("xref", lambda v: re.search(r"(Rule-ID|STIG-ID|Vuln-ID)\s*[#|:]", v, re.I)):
        comp += 2; reasons.append("Cross References carry STIG Rule-ID / STIG-ID / Vuln-ID")
    if anyrow("xref", lambda v: re.search(r"(DISA_Benchmark|auditFile)\s*[#|:]", v, re.I)):
        comp += 1; reasons.append("Cross References reference a DISA benchmark / audit file")
    if anyrow("pout", lambda v: re.search(r"Check Name:|Policy Value:|Manual Review Required|Result:\s*(PASSED|FAILED|WARNING)", v, re.I)):
        comp += 1; reasons.append("Plugin Output has compliance markers")
    if anyrow("family", lambda v: "policy compliance" in v.lower()):
        comp += 1; reasons.append("Family = 'Policy Compliance'")
    if anyrow("result", lambda v: v.upper() in ("PASSED","FAILED","WARNING")):
        comp += 1; reasons.append("Compliance Result column present")
    if anyrow("typ", lambda v: v.lower() == "compliance"):
        comp += 1; reasons.append("Type = 'compliance'")
    if anyrow("plugin", lambda v: v.strip() in COMPLIANCE_PLUGIN_IDS):
        comp += 1; reasons.append("compliance engine Plugin ID")
    vuln = 0
    if anyrow("cve", lambda v: re.search(r"CVE-\d{4}-\d+", v)):
        vuln += 2; reasons.append("populated CVE column")
    if anyrow("typ", lambda v: v.lower() in ("active","passive","agent")):
        vuln += 1; reasons.append("Type = active/passive/agent")
    mixed = comp >= 2 and vuln >= 2
    if comp == 0 and vuln == 0: return "Unknown", reasons, False
    return ("Compliance" if comp >= vuln else "Vulnerability"), reasons, mixed

PLAT_PATTERNS = [
    ("RHEL", [r"rhel", r"red\s*hat", r"\blinux\b", r"centos", r"oracle\s*linux", r"\brhsa\b"]),
    ("Windows", [r"\bwin(dows)?\b", r"\bwn10\b", r"\bwn22\b", r"\bwn16\b", r"ms_windows", r"microsoft windows"]),
    ("Database", [r"\bdb\b", r"database", r"oracle", r"mssql", r"sql\s*server", r"postgre", r"mysql", r"mongo", r"sql6"]),
    ("Application", [r"\bapp(lication)?\b", r"web\s*server", r"\bcgi\b", r"apache", r"tomcat", r"\biis\b", r"nginx"]),
    ("Network", [r"cisco", r"\bnetwork\b", r"switch", r"router", r"juniper", r"firewall", r"palo\s*alto"]),
]
def classify_platform(fname, headers, recs):
    cm = cols_map(headers); reasons = []; blob = []
    for r in recs[:150]:
        for key in ("name", "family"):
            c = cm.get(key)
            if c and r.get(c): blob.append(str(r.get(c)))
        for key in ("xref", "pout"):
            c = cm.get(key)
            if c and r.get(c): blob.append(str(r.get(c))[:200])
    content = " ".join(blob).lower()
    def score(b):
        sc = {}
        for plat, pats in PLAT_PATTERNS:
            for p in pats:
                if re.search(p, b): sc[plat] = sc.get(plat, 0) + 1
        return sc
    csc, fsc = score(content), score(fname.lower())
    plat = max(csc, key=csc.get) if csc else None
    if plat: reasons.append(f"content matches {plat}")
    fhint = max(fsc, key=fsc.get) if fsc else None
    if fhint: reasons.append(f"filename hints {fhint}")
    conflict = bool(plat and fhint and plat != fhint)
    if not plat:
        plat = fhint or "Other"
        if not fhint: reasons.append("no strong platform signal; Other")
    return plat, reasons, conflict

def action_text(fam):
    if fam == "Compliance": return "per-row: parse CAT; KEEP High/FAILED + Medium/MANUAL; PASSED->evidence/count; undetermined->Review"
    if fam == "Vulnerability": return "per-row: normalize to Vulnerabilities; no-identifier rows->Review"
    if fam == "Unreadable": return "SKIP - no recognizable header (manual review)"
    if fam == "Duplicate": return "SKIP - duplicate file (identical content)"
    return "SKIP - could not classify"

# ----------------------------- plan / confirm -----------------------------
def print_plan(manifest):
    print("\n" + "=" * 80 + "\nINGEST PLAN  (review before processing)\n" + "=" * 80)
    for i, m in enumerate(manifest, 1):
        flags = []
        if m["conflict"]: flags.append("FILENAME/CONTENT CONFLICT")
        if m.get("mixed"): flags.append("MIXED vuln+compliance (per-row)")
        if m.get("dup_of"): flags.append(f"DUPLICATE of {m['dup_of']}")
        fl = ("  <-- " + "; ".join(flags)) if flags else ""
        print(f"\n[{i}] {m['file']}")
        print(f"      Detected : {m['family']}  /  {m['platform']}{fl}")
        if m.get("preamble"):
            print(f"      Preamble : skipped {len(m['preamble'])} admin row(s) -> {('; '.join(m['preamble']))[:80]}")
        print(f"      Rows in  : {m['rows']}")
        for w in m.get("warnings", []): print(f"      WARNING  : {w}")
        print(f"      Because  : {'; '.join(m['family_reasons'] + m['platform_reasons']) or 'n/a'}")
        print(f"      Action   : {m['action']}")
    nv = sum(1 for m in manifest if m["family"] == "Vulnerability")
    nc = sum(1 for m in manifest if m["family"] == "Compliance")
    ns = sum(1 for m in manifest if m["family"] in ("Unknown","Unreadable","Skipped","Duplicate"))
    print("\n" + "-" * 80)
    print(f"SUMMARY: {nv} vulnerability, {nc} compliance, {ns} skipped/duplicate/unreadable.")
    print("Per-row routing; undetermined rows -> Needs Review. Manifest reconciles every row.")
    print("-" * 80 + "\n\n*** PLEASE STAND BY FOR CONFIRMATION ***")

def correction_loop(manifest):
    plats = ["RHEL","Windows","Database","Application","Network","Other"]
    while True:
        print_plan(manifest)
        ch = input("\n[P]rocess   [C]orrect a file   [S]kip a file   [Q]uit : ").strip().lower()
        if ch == "p": return True
        if ch == "q": return False
        if ch in ("c","s"):
            try:
                idx = int(input("  File number: ").strip()) - 1; assert 0 <= idx < len(manifest)
            except (ValueError, AssertionError): print("  invalid"); continue
            if ch == "s":
                manifest[idx]["family"] = "Skipped"; manifest[idx]["action"] = "SKIP (user)"; continue
            fam = {"v":"Vulnerability","c":"Compliance","k":"Skipped"}.get(input("  Family [V]/[C]/[K]: ").strip().lower())
            if not fam: continue
            manifest[idx]["family"] = fam
            print("  " + ", ".join(f"{n+1}={p}" for n, p in enumerate(plats)))
            try: manifest[idx]["platform"] = plats[int(input("  Platform #: ").strip()) - 1]
            except (ValueError, IndexError): pass
            manifest[idx]["conflict"] = manifest[idx]["mixed"] = False
            manifest[idx]["action"] = action_text(fam)
            manifest[idx]["family_reasons"] = ["set by user"]; manifest[idx]["platform_reasons"] = []
        else: print("  pick P/C/S/Q")

# ----------------------------- per-row processing -----------------------------
def process_file(m, vulns, comps, passed_rows, exceptions):
    headers, recs = m["_headers"], m["_recs"]; cm = cols_map(headers)
    fam_default, src, plat = m["family"], m["file"], m["platform"]
    nv = npo = npa = nex = 0
    for rec in recs:
        if sum(1 for v in rec.values() if (v or "").strip()) <= 1:
            exceptions.append({"SourceFile": src, "Platform": plat, "Reason": "blank / spacer row",
                               "Plugin": "", "Name": "", "Host": "", "IP": "", "Raw": raw_preview(rec)}); nex += 1; continue
        xref = gv(rec, cm, "xref"); pout = gv(rec, cm, "pout"); plugin = gv(rec, cm, "plugin"); cve = gv(rec, cm, "cve")
        rfam = "Compliance" if has_compliance_markers(xref, pout, plugin) else \
               ("Vulnerability" if re.search(r"CVE-\d{4}-\d+", cve) else fam_default)
        if rfam == "Compliance":
            result = resolve_result(gv(rec, cm, "sev"), gv(rec, cm, "result"), pout)
            base = {"SourceFile": src, "Platform": plat, "Plugin": plugin, "Name": gv(rec, cm, "name"),
                    "Severity": gv(rec, cm, "sev"), "Result": result,
                    "CAT": (parse_cat(xref) if parse_cat(xref) != "Unknown" else "Unknown - REVIEW"),
                    "CCI": xref_field(xref, "CCI", r"CCI-\d+"),
                    "STIGID": xref_field(xref, "STIG-ID", r"[A-Za-z0-9\-]+"),
                    "RuleID": xref_field(xref, "Rule-ID", r"SV-[A-Za-z0-9_]+"),
                    "VulnID": xref_field(xref, "Vuln-ID", r"V-\d+"),
                    "Host": gv(rec, cm, "host"), "IP": gv(rec, cm, "ip"), "DNS": gv(rec, cm, "dns"),
                    "First": gv(rec, cm, "first"), "Last": gv(rec, cm, "last"),
                    "Check": gv(rec, cm, "check") or excerpt(pout, 240),
                    "Fix": gv(rec, cm, "solution"), "POut": excerpt(pout, 240),
                    "Desc": gv(rec, cm, "desc"), "Accept": gv(rec, cm, "accept")}
            if result in ("FAILED", "MANUAL"): comps.append(base); npo += 1
            elif result == "PASSED": passed_rows.append(base); npa += 1
            else:
                exceptions.append({"SourceFile": src, "Platform": plat, "Reason": "compliance row - result undetermined",
                                   "Plugin": plugin, "Name": base["Name"], "Host": base["Host"], "IP": base["IP"],
                                   "Raw": raw_preview(rec)}); nex += 1
        elif rfam == "Vulnerability":
            if not (plugin or gv(rec, cm, "name") or cve):
                exceptions.append({"SourceFile": src, "Platform": plat, "Reason": "vuln row - no identifier",
                                   "Plugin": plugin, "Name": gv(rec, cm, "name"), "Host": gv(rec, cm, "host"),
                                   "IP": gv(rec, cm, "ip"), "Raw": raw_preview(rec)}); nex += 1
            else:
                vulns.append({"SourceFile": src, "Platform": plat, "Plugin": plugin, "Name": gv(rec, cm, "name"),
                              "Severity": gv(rec, cm, "sev") or "Info", "CVE": cve, "Exploit": gv(rec, cm, "exploit"),
                              "Host": gv(rec, cm, "host"), "IP": gv(rec, cm, "ip"), "DNS": gv(rec, cm, "dns"),
                              "First": gv(rec, cm, "first"), "Last": gv(rec, cm, "last"), "Patch": gv(rec, cm, "patch"),
                              "Fix": gv(rec, cm, "solution")}); nv += 1
        else:
            exceptions.append({"SourceFile": src, "Platform": plat, "Reason": "unclassified row (no CVE, no STIG/CAT markers)",
                               "Plugin": plugin, "Name": gv(rec, cm, "name"), "Host": gv(rec, cm, "host"),
                               "IP": gv(rec, cm, "ip"), "Raw": raw_preview(rec)}); nex += 1
    m["n_vuln"], m["n_poam"], m["n_passed"], m["n_exc"] = nv, npo, npa, nex
    m["reconciled"] = (nv + npo + npa + nex == m["rows"])

# ----------------------------- workbook -----------------------------
def build_workbook(out_path, manifest, vulns, comps, passed_rows, exceptions, asof, window, include_passed):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.chart import BarChart, PieChart, Reference
    from openpyxl.chart.series import DataPoint
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.utils import get_column_letter
    F = "Arial"
    navy = PatternFill("solid", fgColor="1F4E78"); lblue = PatternFill("solid", fgColor="D9E1F2")
    green = PatternFill("solid", fgColor="C6EFCE"); red = PatternFill("solid", fgColor="FFC7CE")
    amber = PatternFill("solid", fgColor="FFEB9C"); grey = PatternFill("solid", fgColor="E7E6E6")
    hf = Font(name=F, size=10, bold=True, color="FFFFFF"); tf = Font(name=F, size=14, bold=True, color="FFFFFF")
    bf = Font(name=F, size=10, bold=True); rf = Font(name=F, size=10)
    gtx = Font(name=F, size=10, color="006100"); rtx = Font(name=F, size=10, color="9C0006", bold=True)
    atx = Font(name=F, size=10, color="9C6500"); it9 = Font(name=F, size=9, italic=True, color="595959")
    thin = Side(style="thin", color="BFBFBF"); bd = Border(thin, thin, thin, thin)
    ctr = Alignment(horizontal="center", vertical="center", wrap_text=True)
    lft = Alignment(horizontal="left", vertical="center", wrap_text=True)
    top = Alignment(horizontal="left", vertical="top", wrap_text=True)
    wb = openpyxl.Workbook()

    def hdr(ws, row, names, fill=navy):
        for i, h in enumerate(names, 1):
            c = ws.cell(row=row, column=i, value=h); c.font = hf; c.fill = fill; c.alignment = ctr; c.border = bd

    def add_real_table(ws, name, header_row, last_row, ncols):
        if last_row <= header_row: return
        ref = f"A{header_row}:{get_column_letter(ncols)}{last_row}"
        t = Table(displayName=name, ref=ref)
        t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showFirstColumn=False)
        ws.add_table(t)

    def color_series(ch, colors):
        try:
            s = ch.series[0]
            for i, c in enumerate(colors):
                dp = DataPoint(idx=i); dp.graphicalProperties.solidFill = c; s.dPt.append(dp)
        except Exception:
            pass

    # ============ 1. ReadMe & Guidance ============
    ws = wb.active; ws.title = "ReadMe & Guidance"; ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "1F4E78"
    ws.merge_cells("A1:B1"); c = ws["A1"]; c.value = "POA&M AGGREGATOR — READ ME & GUIDANCE"; c.font = tf; c.fill = navy; c.alignment = ctr
    rows = [
        ("Purpose", "Aggregates ACAS/Nessus vulnerability and SCAP/DISA STIG compliance CSV exports into one audit-ready POA&M workbook with platform-aware metrics."),
        ("Conservation of rows", "Every input row is routed to exactly one bin (Vulnerabilities / Compliance POA&M / Passed / Needs Review). The Ingest Manifest reconciles Rows In == the sum, so nothing is silently dropped."),
        ("Finding Key", "A finding is uniquely identified by Host + Plugin (vuln) or Host + STIG ID (compliance). Used for de-duplication and to carry manual notes across re-imports."),
        ("CAT definitions", "CAT I = critical: direct/immediate loss of confidentiality, integrity or availability (e.g., bypass of security controls). CAT II = high: potential for unauthorized access/compromise. CAT III = medium: degrades protection. Parsed from the Cross References 'CAT #' token, NOT the ACAS Severity column."),
        ("ACAS severity vs result", "On compliance scans the ACAS Severity column encodes the RESULT: High = FAILED, Medium = MANUAL/Warning, Low = PASSED. The true risk category (CAT) is independent and lives in Cross References."),
        ("POA&M inclusion rule", "Only High/FAILED and Medium/MANUAL compliance findings enter the POA&M. PASSED/Low are excluded (counted for pass-rate; listed on the Passed Evidence tab when run with --include-passed)."),
        ("Mandate logic", "Remediation timelines baked into Mandate (Days)/Mandate Due/Mandate Status: vuln Critical/High = 21 days, Medium = 45, Low = 180. Compliance CAT I = 30, CAT II = 90, CAT III = 180. 'OVERDUE' when the as-of date is past the due date. Local AO timelines may be stricter; KEV/TASKORD overrides."),
        ("New vs Existing", "A finding is 'New' if first seen within the new-window (default 30 days) of the latest scan date, else 'Existing'."),
        ("POA&M workflow", "1) Engineering/RMF export ACAS CSVs to a folder.  2) Run the tool; confirm the classification plan.  3) Review the Validation tab and fix data-quality gaps.  4) Work the Compliance POA&M / per-platform tabs (Status, POC, Comments, Target Completion).  5) Lock/retain the workbook as ConMon evidence."),
        ("Tab guide", "Ingest Manifest = what was ingested + reconciliation. Validation = data-quality flags. Dashboard = all charts/metrics. Compliance Summary = Platform x CAT matrix. Compliance POA&M (All) = the working POA&M. Compliance - <Platform> = per tech-stack review. Vulnerabilities (All) = aggregated vulns. Needs Review = quarantined rows to fix and re-import."),
        ("Notes", "Data is normalized from many export shapes; columns are matched case-insensitively and extra columns are ignored. Confirm CAT 'Unknown - REVIEW' rows manually (their Cross References lacked a CAT token)."),
    ]
    r = 3
    for k, v in rows:
        ws.cell(row=r, column=1, value=k).font = bf; ws.cell(row=r, column=1).fill = lblue
        ws.cell(row=r, column=1).alignment = top; ws.cell(row=r, column=1).border = bd
        cc = ws.cell(row=r, column=2, value=v); cc.font = rf; cc.alignment = top; cc.border = bd
        ws.row_dimensions[r].height = max(30, 13 * (len(v) // 95 + 1))
        r += 1
    ws.column_dimensions["A"].width = 22; ws.column_dimensions["B"].width = 116

    # ============ 2. Ingest Manifest ============
    ws = wb.create_sheet("Ingest Manifest"); ws.sheet_view.showGridLines = False
    ws.merge_cells("A1:M1"); c = ws["A1"]; c.value = "INGEST MANIFEST — Classification, Disposition & Reconciliation"; c.font = tf; c.fill = navy; c.alignment = ctr
    ws.merge_cells("A2:M2"); ws["A2"] = f"Generated {datetime.now():%Y-%m-%d %H:%M}  |  As-of: {asof}  |  New-window: {window}d  |  Rows In must equal Vuln + POA&M + Passed + Review"; ws["A2"].font = it9
    hdr(ws, 3, ["File","Family","Platform","Preamble Skipped","Rows In","-> Vuln","-> POA&M","-> Passed","-> Needs Review","Reconciled?","Conflict / Mixed / Dup","Warnings","Classification Basis"])
    r = 4; tot = dict(rows=0, v=0, p=0, pa=0, x=0)
    for m in manifest:
        proc = m["family"] in ("Vulnerability", "Compliance")
        flag = []
        if m["conflict"]: flag.append("CONFLICT")
        if m.get("mixed"): flag.append("MIXED")
        if m.get("dup_of"): flag.append("DUPLICATE")
        vals = [m["file"], m["family"], m["platform"], len(m.get("preamble", [])), m["rows"],
                m.get("n_vuln", 0) if proc else "", m.get("n_poam", 0) if proc else "",
                m.get("n_passed", 0) if proc else "", m.get("n_exc", 0) if proc else "",
                ("YES" if m.get("reconciled") else "NO") if proc else "-",
                ", ".join(flag) or "-", " | ".join(m.get("warnings", [])) or "-",
                "; ".join(m["family_reasons"] + m["platform_reasons"])]
        for i, v in enumerate(vals, 1):
            cell = ws.cell(row=r, column=i, value=v); cell.font = rf; cell.border = bd
            cell.alignment = top if i in (1, 12, 13) else ctr
            if i == 1: cell.fill = lblue; cell.font = bf
            if i == 10 and v == "YES": cell.fill = green; cell.font = gtx
            if i == 10 and v == "NO": cell.fill = red; cell.font = rtx
            if i == 9 and isinstance(v, int) and v > 0: cell.fill = amber; cell.font = atx
            if i == 11 and v != "-": cell.fill = amber; cell.font = atx
        if proc:
            tot["rows"] += m["rows"]; tot["v"] += m.get("n_vuln", 0); tot["p"] += m.get("n_poam", 0)
            tot["pa"] += m.get("n_passed", 0); tot["x"] += m.get("n_exc", 0)
        r += 1
    for i, v in enumerate(["TOTAL (processed)","","","",tot["rows"],tot["v"],tot["p"],tot["pa"],tot["x"],"","","",""], 1):
        cell = ws.cell(row=r, column=i, value=v); cell.font = bf; cell.fill = lblue; cell.border = bd
    ok = (tot["v"] + tot["p"] + tot["pa"] + tot["x"] == tot["rows"])
    ws.cell(row=r + 1, column=1, value=("RECONCILIATION: PASS — every input row accounted for (nothing dropped)." if ok else "RECONCILIATION: FAIL — see Needs Review.")).font = Font(name=F, bold=True, color=("006100" if ok else "9C0006"))
    ws.merge_cells(start_row=r + 1, start_column=1, end_row=r + 1, end_column=13)
    for cl, w in zip("ABCDEFGHIJKLM", [32,13,11,15,9,8,9,9,14,11,18,28,40]): ws.column_dimensions[cl].width = w
    ws.freeze_panes = "A4"

    # helpers for data sheets with formulas + tables
    def L(headers_list, name): return get_column_letter(headers_list.index(name) + 1)

    def write_data_sheet(title, headers_list, rows, kind, tabname, manual_defaults):
        ws = wb.create_sheet(title); ws.sheet_view.showGridLines = False
        last = get_column_letter(len(headers_list))
        ws.merge_cells(f"A1:{last}1"); c = ws["A1"]; c.value = title; c.font = tf; c.fill = navy; c.alignment = ctr
        ws["A2"] = "As-of date:"; ws["A2"].font = bf; ws["B2"] = asof; ws["B2"].number_format = "yyyy-mm-dd"; ws["B2"].font = bf
        ws["C2"] = "New window (days):"; ws["C2"].font = bf; ws["D2"] = window; ws["D2"].font = bf
        hdr(ws, 3, headers_list)
        # precompute formula column letters
        if kind == "vuln":
            FD = L(headers_list, "First Discovered"); SEV = L(headers_list, "Severity")
            AGE = "Age"; DO = "Days Open"; MD = "Mandate (Days)"; DUE = "Mandate Due"; ST = "Mandate Status"
            firstcol = FD
        else:
            FD = L(headers_list, "First Observed"); CATc = L(headers_list, "CAT")
        MDl = L(headers_list, "Mandate (Days)"); DUEl = L(headers_list, "Mandate Due")
        AGEl = L(headers_list, "Age"); DOl = L(headers_list, "Days Open"); STl = L(headers_list, "Mandate Status")
        datecols = [h for h in headers_list if h in ("First Discovered","Last Observed","Patch Pub Date","First Observed","Mandate Due","Target Completion")]
        rr = 4
        for it in rows:
            for j, h in enumerate(headers_list, 1):
                if h in ("Age","Days Open","Mandate (Days)","Mandate Due","Mandate Status"): continue
                val = it.get(h, "")
                if h in ("First Discovered","First Observed"): val = to_date(it.get("First"))
                elif h == "Last Observed": val = to_date(it.get("Last"))
                elif h == "Patch Pub Date": val = to_date(it.get("Patch"))
                elif h == "Status": val = manual_defaults.get("Status", "Open")
                elif h in ("POC","Comments","Target Completion"): val = ""
                cell = ws.cell(row=rr, column=j, value=val); cell.font = rf
                cell.alignment = top if h in ("STIG Rule","Plugin Name","Check Text","Fix Text","Plugin Output (excerpt)","Description","Comments") else ctr
                if h in datecols: cell.number_format = "yyyy-mm-dd"
            # formulas
            ws[f"{AGEl}{rr}"] = f'=IF({FD}{rr}="","",IF({FD}{rr}>=($B$2-$D$2),"New","Existing"))'
            ws[f"{DOl}{rr}"] = f'=IF({FD}{rr}="","",$B$2-{FD}{rr})'; ws[f"{DOl}{rr}"].number_format = "0"
            if kind == "vuln":
                ws[f"{MDl}{rr}"] = (f'=IF(OR({SEV}{rr}="Critical",{SEV}{rr}="High"),21,IF({SEV}{rr}="Medium",45,'
                                    f'IF(OR({SEV}{rr}="Low",{SEV}{rr}="Info"),180,"")))')
            else:
                ws[f"{MDl}{rr}"] = f'=IF({CATc}{rr}="CAT I",30,IF({CATc}{rr}="CAT II",90,IF({CATc}{rr}="CAT III",180,"")))'
            ws[f"{MDl}{rr}"].number_format = "0"
            ws[f"{DUEl}{rr}"] = f'=IF(OR({FD}{rr}="",{MDl}{rr}=""),"",{FD}{rr}+{MDl}{rr})'; ws[f"{DUEl}{rr}"].number_format = "yyyy-mm-dd"
            ws[f"{STl}{rr}"] = f'=IF({DUEl}{rr}="","",IF($B$2>{DUEl}{rr},"OVERDUE","On Track"))'
            for j in range(1, len(headers_list) + 1): ws.cell(row=rr, column=j).border = bd
            rr += 1
        lastrow = rr - 1
        # conditional formatting
        if lastrow >= 4:
            if kind == "vuln":
                sevL = L(headers_list, "Severity")
                for crit, fill, fnt in [('"Critical"', red, rtx), ('"High"', red, rtx), ('"Medium"', amber, atx)]:
                    ws.conditional_formatting.add(f"{sevL}4:{sevL}{lastrow}", CellIsRule(operator="equal", formula=[crit], fill=fill, font=fnt))
            else:
                catL = L(headers_list, "CAT")
                ws.conditional_formatting.add(f"{catL}4:{catL}{lastrow}", CellIsRule(operator="equal", formula=['"CAT I"'], fill=red, font=rtx))
                ws.conditional_formatting.add(f"{catL}4:{catL}{lastrow}", CellIsRule(operator="equal", formula=['"CAT II"'], fill=amber, font=atx))
                ws.conditional_formatting.add(f"{catL}4:{catL}{lastrow}", FormulaRule(formula=[f'ISNUMBER(SEARCH("Unknown",{catL}4))'], fill=amber, font=atx))
            ws.conditional_formatting.add(f"{STl}4:{STl}{lastrow}", CellIsRule(operator="equal", formula=['"OVERDUE"'], fill=red, font=rtx))
            ws.conditional_formatting.add(f"{STl}4:{STl}{lastrow}", CellIsRule(operator="equal", formula=['"On Track"'], fill=green, font=gtx))
        add_real_table(ws, tabname, 3, lastrow, len(headers_list))
        ws.freeze_panes = "A4"
        return ws, lastrow

    # ============ Vulnerabilities (All) ============
    VCOLS = ["SourceFile","Platform","Plugin","Plugin Name","Severity","CVE","Exploit?","Host ID","IP Address","DNS Name",
             "First Discovered","Last Observed","Patch Pub Date","Age","Days Open","Mandate (Days)","Mandate Due","Mandate Status",
             "Fix Text","Status","POC","Comments","Target Completion"]
    wsV, vlast = write_data_sheet("Vulnerabilities (All)", VCOLS, vulns, "vuln", "tblVuln", {"Status": "Open"})
    vwidths = [22,11,9,38,9,16,8,12,13,18,14,13,13,9,9,12,13,13,40,10,14,28,14]
    for i, w in enumerate(vwidths, 1): wsV.column_dimensions[get_column_letter(i)].width = w
    if not vulns:
        wsV.title = "Vulnerabilities (none this run)"; wsV.sheet_properties.tabColor = "808080"
        wsV.cell(row=4, column=1, value="No vulnerability scans were processed in this run.").font = Font(name=F, italic=True, color="9C0006")

    # ============ Compliance POA&M (All) ============
    CCOLS = ["SourceFile","Platform","Plugin","STIG ID","Rule ID","Vuln ID","CCI","STIG Rule","CAT","ACAS Severity","Result",
             "Host ID","IP Address","DNS Name","First Observed","Last Observed","Age","Days Open","Mandate (Days)","Mandate Due","Mandate Status",
             "Check Text","Fix Text","Plugin Output (excerpt)","Description","Accept Risk Comment","Status","POC","Comments","Target Completion"]
    # map record keys -> header names for compliance
    def comp_view(rows):
        out = []
        for it in rows:
            out.append({**it, "STIG Rule": it.get("Name", ""), "ACAS Severity": it.get("Severity", ""),
                        "STIG ID": it.get("STIGID", ""), "Rule ID": it.get("RuleID", ""), "Vuln ID": it.get("VulnID", ""),
                        "Check Text": it.get("Check", ""), "Fix Text": it.get("Fix", ""),
                        "Plugin Output (excerpt)": it.get("POut", ""), "Description": it.get("Desc", ""),
                        "Accept Risk Comment": it.get("Accept", "")})
        return out
    wsC, clast = write_data_sheet("Compliance POA&M (All)", CCOLS, comp_view(comps), "comp", "tblComp", {"Status": "Open"})
    cwidths = [20,11,8,14,16,9,12,40,9,12,9,12,13,16,14,13,9,9,12,13,13,40,34,40,30,22,10,14,28,14]
    for i, w in enumerate(cwidths, 1): wsC.column_dimensions[get_column_letter(i)].width = w

    # ============ Compliance - <Platform> tabs ============
    plats_present = []
    by_plat = defaultdict(list)
    for it in comps: by_plat[it["Platform"]].append(it)
    for plat in ["RHEL","Windows","Database","Application","Network","Other"]:
        if by_plat.get(plat):
            plats_present.append(plat)
            wsp, plast = write_data_sheet(f"Compliance - {plat}", CCOLS, comp_view(by_plat[plat]), "comp", f"tblComp_{plat}", {"Status": "Open"})
            wsp.sheet_properties.tabColor = PCOLOR.get(plat, "808080")
            for i, w in enumerate(cwidths, 1): wsp.column_dimensions[get_column_letter(i)].width = w

    # ============ Passed Evidence (optional) ============
    if include_passed:
        PCOLS = ["SourceFile","Platform","Plugin","STIG ID","CAT","ACAS Severity","Result","Host ID","IP Address","First Observed","Last Observed"]
        ws = wb.create_sheet("Passed Evidence"); ws.sheet_view.showGridLines = False; ws.sheet_properties.tabColor = "70AD47"
        ws.merge_cells("A1:K1"); c = ws["A1"]; c.value = "PASSED / LOW — Compliance Evidence (excluded from POA&M, retained for pass-rate)"; c.font = tf; c.fill = navy; c.alignment = ctr
        hdr(ws, 2, ["Source File","Platform","Plugin","STIG ID","CAT","ACAS Severity","Result","Host ID","IP Address","First Observed","Last Observed"])
        r = 3
        for it in passed_rows:
            vals = [it["SourceFile"], it["Platform"], it["Plugin"], it.get("STIGID",""), it["CAT"], it["Severity"], it["Result"],
                    it["Host"], it["IP"], to_date(it["First"]), to_date(it["Last"])]
            for i, v in enumerate(vals, 1):
                cell = ws.cell(row=r, column=i, value=v); cell.font = rf; cell.border = bd; cell.alignment = ctr
                if i in (10, 11): cell.number_format = "yyyy-mm-dd"
            r += 1
        if not passed_rows: ws.cell(row=3, column=1, value="(no PASSED rows in this run)").font = Font(name=F, italic=True)
        add_real_table(ws, "tblPassed", 2, r - 1, 11)
        for cl, w in zip("ABCDEFGHIJK", [20,11,8,14,9,12,9,12,13,14,14]): ws.column_dimensions[cl].width = w
        ws.freeze_panes = "A3"

    # ============ Needs Review ============
    ws = wb.create_sheet("Needs Review"); ws.sheet_view.showGridLines = False; ws.sheet_properties.tabColor = "BF8F00"
    ws.merge_cells("A1:G1"); c = ws["A1"]; c.value = "NEEDS REVIEW — Quarantined Rows (NOTHING dropped — fix and re-import)"; c.font = tf; c.fill = navy; c.alignment = ctr
    ws.merge_cells("A2:G2"); ws["A2"] = "Every row here was read but could not be auto-routed. Resolve and re-run."; ws["A2"].font = it9
    hdr(ws, 3, ["Source File","Platform","Reason","Plugin","Plugin Name / Rule","Host / IP","Raw (first fields)"])
    r = 4
    for e in exceptions:
        vals = [e["SourceFile"], e.get("Platform",""), e["Reason"], e.get("Plugin",""), e.get("Name",""),
                (e.get("Host","") + (" / " + e.get("IP","") if e.get("IP") else "")), e.get("Raw","")]
        for i, v in enumerate(vals, 1):
            cell = ws.cell(row=r, column=i, value=v); cell.font = rf; cell.border = bd; cell.alignment = top if i in (3,5,7) else ctr
            if i == 3: cell.fill = amber; cell.font = atx
        r += 1
    if not exceptions: ws.cell(row=4, column=1, value="(none — all rows routed cleanly)").font = Font(name=F, italic=True, color="006100")
    add_real_table(ws, "tblReview", 3, r - 1, 7)
    for cl, w in zip("ABCDEFG", [22,11,44,10,40,22,60]): ws.column_dimensions[cl].width = w
    ws.freeze_panes = "A4"

    # ============ Validation ============
    ws = wb.create_sheet("Validation"); ws.sheet_view.showGridLines = False; ws.sheet_properties.tabColor = "C00000"
    ws.merge_cells("A1:F1"); c = ws["A1"]; c.value = "VALIDATION — Data-Quality Flags"; c.font = tf; c.fill = navy; c.alignment = ctr
    ws.merge_cells("A2:F2"); ws["A2"] = "Flags missing/!inconsistent fields and duplicates so they can be fixed before AO review. Counts first, then detail."; ws["A2"].font = it9
    issues = []
    def flag(scope, reason, src, ident, host, ip):
        issues.append((scope, reason, src, ident, host, ip))
    for it in comps:
        if not it.get("STIGID"): flag("Compliance", "Missing STIG ID", it["SourceFile"], it.get("Name","")[:40], it["Host"], it["IP"])
        if "Unknown" in it["CAT"]: flag("Compliance", "Missing/Unparsed CAT", it["SourceFile"], it.get("STIGID","") or it.get("Name","")[:30], it["Host"], it["IP"])
        if not it.get("RuleID"): flag("Compliance", "Missing Rule ID", it["SourceFile"], it.get("STIGID",""), it["Host"], it["IP"])
        if not it["Host"]: flag("Compliance", "Missing Host ID", it["SourceFile"], it.get("STIGID",""), "", it["IP"])
        if not it["IP"]: flag("Compliance", "Missing IP", it["SourceFile"], it.get("STIGID",""), it["Host"], "")
        if not to_date(it["First"]): flag("Compliance", "Missing/!bad First Observed", it["SourceFile"], it.get("STIGID",""), it["Host"], it["IP"])
        if not to_date(it["Last"]): flag("Compliance", "Missing/!bad Last Observed", it["SourceFile"], it.get("STIGID",""), it["Host"], it["IP"])
    for it in vulns:
        if not it["Host"]: flag("Vulnerability", "Missing Host ID", it["SourceFile"], it.get("Plugin",""), "", it["IP"])
        if not it["IP"]: flag("Vulnerability", "Missing IP", it["SourceFile"], it.get("Plugin",""), it["Host"], "")
        if not to_date(it["First"]): flag("Vulnerability", "Missing/!bad First Discovered", it["SourceFile"], it.get("Plugin",""), it["Host"], it["IP"])
    # duplicates
    cdup = Counter((it["Platform"], it["Host"], it.get("STIGID",""), it["CAT"]) for it in comps)
    for key, n in cdup.items():
        if n > 1 and key[2]:
            flag("Compliance", f"Duplicate finding x{n} (Host+STIG ID+CAT)", "(multiple)", key[2], key[1], "")
    vdup = Counter((it["Platform"], it["Host"], it.get("Plugin",""), it.get("CVE","")) for it in vulns)
    for key, n in vdup.items():
        if n > 1 and key[2]:
            flag("Vulnerability", f"Duplicate finding x{n} (Host+Plugin+CVE)", "(multiple)", key[2] + (" " + key[3] if key[3] else ""), key[1], "")
    # summary
    cnt = Counter(i[1] for i in issues)
    ws.cell(row=3, column=1, value="Issue").font = hf; ws.cell(row=3, column=1).fill = navy; ws.cell(row=3, column=1).border = bd; ws.cell(row=3, column=1).alignment = ctr
    ws.cell(row=3, column=2, value="Count").font = hf; ws.cell(row=3, column=2).fill = navy; ws.cell(row=3, column=2).border = bd; ws.cell(row=3, column=2).alignment = ctr
    r = 4
    if cnt:
        for k, v in sorted(cnt.items(), key=lambda x: -x[1]):
            ws.cell(row=r, column=1, value=k).font = rf; ws.cell(row=r, column=1).border = bd; ws.cell(row=r, column=1).alignment = lft
            cc = ws.cell(row=r, column=2, value=v); cc.font = bf; cc.border = bd; cc.alignment = ctr
            cc.fill = (red if v else green); cc.font = (rtx if v else gtx); r += 1
    else:
        ws.cell(row=r, column=1, value="No data-quality issues detected.").font = Font(name=F, italic=True, color="006100"); r += 1
    # detail
    r += 1; ws.cell(row=r, column=1, value="DETAIL (first 300 flags)").font = bf; ws.cell(row=r, column=1).fill = lblue
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6); r += 1
    hdr(ws, r, ["Scope","Issue","Source File","Identifier (STIG/Plugin)","Host ID","IP"]); r += 1
    for scope, reason, src, ident, host, ip in issues[:300]:
        for i, v in enumerate([scope, reason, src, ident, host, ip], 1):
            cell = ws.cell(row=r, column=i, value=v); cell.font = rf; cell.border = bd; cell.alignment = lft
            if i == 2: cell.fill = amber; cell.font = atx
        r += 1
    for cl, w in zip("ABCDEF", [14, 40, 24, 30, 16, 14]): ws.column_dimensions[cl].width = w
    ws.freeze_panes = "A4"

    # ============ Compliance Summary (Platform x CAT) ============
    ws = wb.create_sheet("Compliance Summary"); ws.sheet_view.showGridLines = False
    ws.merge_cells("A1:F1"); c = ws["A1"]; c.value = "COMPLIANCE SUMMARY — POA&M Findings by Platform x CAT"; c.font = tf; c.fill = navy; c.alignment = ctr
    hdr(ws, 3, ["Platform","CAT I","CAT II","CAT III","Unknown","Total"])
    r = 4
    mat = defaultdict(lambda: Counter())
    for it in comps: mat[it["Platform"]][it["CAT"]] += 1
    grand = Counter()
    for plat in ["RHEL","Windows","Database","Application","Network","Other"]:
        if plat not in mat: continue
        c1 = mat[plat]["CAT I"]; c2 = mat[plat]["CAT II"]; c3 = mat[plat]["CAT III"]
        cu = sum(v for k, v in mat[plat].items() if "Unknown" in k); tt = c1 + c2 + c3 + cu
        grand["I"] += c1; grand["II"] += c2; grand["III"] += c3; grand["U"] += cu; grand["T"] += tt
        for i, v in enumerate([plat, c1, c2, c3, cu, tt], 1):
            cell = ws.cell(row=r, column=i, value=v); cell.font = (rf if i == 1 else bf); cell.border = bd; cell.alignment = (lft if i == 1 else ctr)
            if i == 1: cell.fill = lblue
        ws.cell(row=r, column=1).fill = PatternFill("solid", fgColor=PCOLOR.get(plat, "FFFFFF")); ws.cell(row=r, column=1).font = Font(name=F, bold=True, color="FFFFFF")
        r += 1
    for i, v in enumerate(["TOTAL", grand["I"], grand["II"], grand["III"], grand["U"], grand["T"]], 1):
        cell = ws.cell(row=r, column=i, value=v); cell.font = bf; cell.fill = navy; cell.font = Font(name=F, bold=True, color="FFFFFF"); cell.border = bd; cell.alignment = ctr
    for cl, w in zip("ABCDEF", [18, 9, 9, 9, 10, 9]): ws.column_dimensions[cl].width = w
    ws.freeze_panes = "A4"

    # ============ Dashboard ============
    ws = wb.create_sheet("Dashboard"); ws.sheet_view.showGridLines = False; ws.sheet_properties.tabColor = "2E75B6"
    ws.merge_cells("A1:J1"); c = ws["A1"]; c.value = "DASHBOARD — Vulnerability + Compliance Posture (platform-aware)"; c.font = tf; c.fill = navy; c.alignment = ctr
    ws.merge_cells("A2:J2"); ws["A2"] = f"As-of {asof} | New-window {window}d | POA&M excludes PASSED/Low | colors: Windows=blue, RHEL=red, Database=green, Network=orange"; ws["A2"].font = it9
    PLATS = ["RHEL","Windows","Database","Application","Network","Other"]
    VP = "'Vulnerabilities (All)'!$B$4:$B$20000"; VS = "'Vulnerabilities (All)'!$E$4:$E$20000"
    VST = "'Vulnerabilities (All)'!$R$4:$R$20000"; VAGE = "'Vulnerabilities (All)'!$N$4:$N$20000"; VDO = "'Vulnerabilities (All)'!$O$4:$O$20000"
    CP = "'Compliance POA&M (All)'!$B$4:$B$20000"; CCAT = "'Compliance POA&M (All)'!$I$4:$I$20000"; CST = "'Compliance POA&M (All)'!$U$4:$U$20000"
    if not vulns:
        VPname = "'Vulnerabilities (none this run)'"
        VP = VPname + "!$B$4:$B$20000"; VS = VPname + "!$E$4:$E$20000"; VST = VPname + "!$R$4:$R$20000"; VAGE = VPname + "!$N$4:$N$20000"; VDO = VPname + "!$O$4:$O$20000"

    def block(title, ac1, ac2):
        ws.cell(row=ac1, column=ac2, value=title).font = bf; ws.cell(row=ac1, column=ac2).fill = lblue
        ws.merge_cells(start_row=ac1, start_column=ac2, end_row=ac1, end_column=ac2 + 1)

    # Vuln by platform
    block("Vulnerabilities by Platform", 4, 1); hdr(ws, 5, ["Platform","Findings"]); r = 6; vbp = 5
    for p in PLATS:
        ws.cell(row=r, column=1, value=p).font = rf; ws.cell(row=r, column=1).border = bd
        ws.cell(row=r, column=2, value=f'=COUNTIF({VP},"{p}")').font = bf; ws.cell(row=r, column=2).border = bd; r += 1
    vbp_e = r - 1
    # Compliance by platform
    block("Compliance POA&M by Platform", 4, 4); hdr(ws, 5, ["Platform","Findings"]); ws.cell(5,4).value="Platform"; ws.cell(5,5).value="Findings"
    for cc in (4,5):
        cell=ws.cell(5,cc); cell.font=hf; cell.fill=navy; cell.alignment=ctr; cell.border=bd
    rr = 6; cbp = 5
    for p in PLATS:
        ws.cell(row=rr, column=4, value=p).font = rf; ws.cell(row=rr, column=4).border = bd
        ws.cell(row=rr, column=5, value=f'=COUNTIF({CP},"{p}")').font = bf; ws.cell(row=rr, column=5).border = bd; rr += 1
    cbp_e = rr - 1

    # Vuln severity spread
    block("Vulnerability Severity Spread", vbp_e + 2, 1); shr = vbp_e + 3; hdr(ws, shr, ["Severity","Count"]); r = shr + 1; vss = shr
    sev_order = ["Critical","High","Medium","Low"]
    for s in sev_order:
        ws.cell(row=r, column=1, value=s).font = rf; ws.cell(row=r, column=1).border = bd
        ws.cell(row=r, column=2, value=f'=COUNTIF({VS},"{s}")').font = bf; ws.cell(row=r, column=2).border = bd; r += 1
    vss_e = r - 1
    # Compliance CAT spread
    block("Compliance CAT Spread", vbp_e + 2, 4); ws.cell(vbp_e+3,4).value="CAT"; ws.cell(vbp_e+3,5).value="Count"
    for cc in (4,5):
        cell=ws.cell(vbp_e+3,cc); cell.font=hf; cell.fill=navy; cell.alignment=ctr; cell.border=bd
    rr = vbp_e + 4; ccs = vbp_e + 3
    for s in ["CAT I","CAT II","CAT III","Unknown - REVIEW"]:
        ws.cell(row=rr, column=4, value=s).font = rf; ws.cell(row=rr, column=4).border = bd
        f = f'=COUNTIF({CCAT},"{s}")' if "Unknown" not in s else f'=COUNTIF({CCAT},"Unknown*")'
        ws.cell(row=rr, column=5, value=f).font = bf; ws.cell(row=rr, column=5).border = bd; rr += 1
    ccs_e = rr - 1

    # Vuln aging buckets
    block("Vulnerability Aging (Days Open)", vss_e + 2, 1); ahr = vss_e + 3; hdr(ws, ahr, ["Bucket","Count"]); r = ahr + 1; vab = ahr
    buckets = [("0-30", f'=COUNTIFS({VDO},">=0",{VDO},"<=30")'), ("31-90", f'=COUNTIFS({VDO},">30",{VDO},"<=90")'),
               ("91-180", f'=COUNTIFS({VDO},">90",{VDO},"<=180")'), ("180+", f'=COUNTIFS({VDO},">180")')]
    for label, f in buckets:
        ws.cell(row=r, column=1, value=label).font = rf; ws.cell(row=r, column=1).border = bd
        ws.cell(row=r, column=2, value=f).font = bf; ws.cell(row=r, column=2).border = bd; r += 1
    vab_e = r - 1

    # Mandate status by platform (vuln)
    block("Vuln Mandate Status by Platform", vss_e + 2, 4); ws.cell(vss_e+3,4).value="Platform"; ws.cell(vss_e+3,5).value="On Track"; ws.cell(vss_e+3,6).value="Overdue"
    for cc in (4,5,6):
        cell=ws.cell(vss_e+3,cc); cell.font=hf; cell.fill=navy; cell.alignment=ctr; cell.border=bd
    rr = vss_e + 4
    for p in PLATS:
        ws.cell(row=rr, column=4, value=p).font = rf; ws.cell(row=rr, column=4).border = bd
        ws.cell(row=rr, column=5, value=f'=COUNTIFS({VP},"{p}",{VST},"On Track")').font = bf; ws.cell(row=rr, column=5).border = bd
        ws.cell(row=rr, column=6, value=f'=COUNTIFS({VP},"{p}",{VST},"OVERDUE")').font = bf; ws.cell(row=rr, column=6).border = bd; rr += 1

    # Top plugins (compute in python over vulns + comps)
    topcount = Counter()
    for it in vulns: 
        if it.get("Name"): topcount[("Vuln", it["Name"][:48])] += 1
    for it in comps:
        if it.get("Name"): topcount[("STIG", it["Name"][:48])] += 1
    block("Top Findings (by plugin/rule)", vab_e + 2, 1); thr = vab_e + 3; hdr(ws, thr, ["Type","Finding","Count"]); r = thr + 1; tp = thr
    for (typ, name), n in topcount.most_common(10):
        ws.cell(row=r, column=1, value=typ).font = rf; ws.cell(row=r, column=1).border = bd
        ws.cell(row=r, column=2, value=name).font = rf; ws.cell(row=r, column=2).border = bd; ws.cell(row=r, column=2).alignment = lft
        ws.cell(row=r, column=3, value=n).font = bf; ws.cell(row=r, column=3).border = bd; r += 1
    tp_e = r - 1

    # Per endpoint type + KPIs
    hbp = defaultdict(set); fbp = defaultdict(int)
    for v in vulns: hbp[v["Platform"]].add(v["Host"]); fbp[v["Platform"]] += 1
    block("Per Endpoint Type (vuln)", tp_e + 2, 1); phr = tp_e + 3; hdr(ws, phr, ["Platform","Findings","Hosts","Avg/Host"]); r = phr + 1
    for p in PLATS:
        dh = len(hbp.get(p, set())); fn = fbp.get(p, 0)
        for i, v in enumerate([p, fn, dh, (round(fn/dh,1) if dh else 0)], 1):
            cell = ws.cell(row=r, column=i, value=v); cell.font = (rf if i == 1 else bf); cell.border = bd
        r += 1
    kr = r + 1; block("KPIs & Data Quality", kr - 1, 1)
    nrows_in = sum(m["rows"] for m in manifest if m["family"] in ("Vulnerability","Compliance"))
    kpis = [("Vuln findings", f'=COUNTA({VP})'), ("Vuln OVERDUE", f'=COUNTIF({VST},"OVERDUE")'),
            ("Compliance POA&M", f'=COUNTA({CP})'), ("Compliance OVERDUE", f'=COUNTIF({CST},"OVERDUE")'),
            ("Compliance Unknown-CAT", f'=COUNTIF({CCAT},"Unknown*")'), ("Compliance PASSED (excluded)", len(passed_rows)),
            ("Rows quarantined (Review)", len(exceptions)), ("Total input rows", nrows_in)]
    for label, f in kpis:
        ws.cell(row=kr, column=1, value=label).font = rf; ws.cell(row=kr, column=1).border = bd
        cc = ws.cell(row=kr, column=2, value=f); cc.font = bf; cc.border = bd
        if "quarantined" in label and isinstance(f, int) and f > 0: cc.fill = amber; cc.font = atx
        kr += 1

    # charts (colored)
    def mkbar(title, dcol, hrow, erow, lcol, anchor, colors=None):
        ch = BarChart(); ch.type = "col"; ch.legend = None; ch.title = title
        ch.add_data(Reference(ws, min_col=dcol, min_row=hrow, max_row=erow), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=lcol, min_row=hrow + 1, max_row=erow))
        ch.height = 6.0; ch.width = 10.5
        if colors: color_series(ch, colors)
        ws.add_chart(ch, anchor)
    def mkpie(title, dcol, hrow, erow, lcol, anchor, colors=None):
        ch = PieChart(); ch.title = title
        ch.add_data(Reference(ws, min_col=dcol, min_row=hrow, max_row=erow), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=lcol, min_row=hrow + 1, max_row=erow))
        ch.height = 6.0; ch.width = 10.5
        if colors: color_series(ch, colors)
        ws.add_chart(ch, anchor)
    platcolors = [PCOLOR[p] for p in PLATS]
    mkbar("Vulnerabilities by Platform", 2, vbp, vbp_e, 1, "H4", platcolors)
    mkbar("Compliance POA&M by Platform", 5, cbp, cbp_e, 4, "H17", platcolors)
    mkpie("Vuln Severity Mix", 2, vss, vss_e, 1, "H30", ["C00000","ED7D31","FFC000","70AD47"])
    mkbar("Compliance CAT Spread", 5, ccs, ccs_e, 4, "H43", ["C00000","ED7D31","FFC000","808080"])
    mkbar("Vulnerability Aging", 2, vab, vab_e, 1, "H56", ["70AD47","FFC000","ED7D31","C00000"])
    mkbar("Top Findings", 3, tp, tp_e, 2, "H69")
    for cl, w in zip("ABCDEFG", [30, 12, 14, 12, 10, 10, 4]): ws.column_dimensions[cl].width = w

    # order sheets
    order = ["ReadMe & Guidance","Ingest Manifest","Validation","Dashboard","Compliance Summary","Compliance POA&M (All)"]
    order += [f"Compliance - {p}" for p in plats_present]
    order += [wsV.title]
    if include_passed: order += ["Passed Evidence"]
    order += ["Needs Review"]
    existing = [s.title for s in wb._sheets]
    order = [t for t in order if t in existing] + [t for t in existing if t not in order]
    wb._sheets.sort(key=lambda s: order.index(s.title))
    wb.save(out_path)

# ----------------------------- main -----------------------------
def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""): h.update(chunk)
    return h.hexdigest()

def main():
    ap = argparse.ArgumentParser(description="Classify, confirm, and aggregate ACAS scan exports (noise-tolerant, audit-ready).")
    ap.add_argument("--input-dir", default=DEFAULT_DIR); ap.add_argument("--out-dir", default=DEFAULT_DIR)
    ap.add_argument("--yes", action="store_true"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--include-passed", action="store_true"); ap.add_argument("--list-exceptions", action="store_true")
    ap.add_argument("--new-window-days", type=int, default=30)
    args = ap.parse_args()

    files = [f for f in sorted(glob.glob(os.path.join(args.input_dir, "*.csv")))
             if not os.path.basename(f).startswith(OUT_PREFIXES)]
    if not files:
        print(f"No CSV files found in {args.input_dir}"); sys.exit(1)

    print(f"Scanning folder: {args.input_dir}\nFound {len(files)} CSV file(s). Hashing + reading + classifying...")
    seen_hash = {}; manifest = []
    for f in files:
        base = os.path.basename(f)
        h = md5(f); dup_of = seen_hash.get(h)
        headers, recs, pre, found, ncols = read_table(f)
        warnings = []
        if dup_of:
            proceed = True
            if not args.yes and not args.dry_run:
                ans = input(f"\nDUPLICATE: '{base}' is byte-identical to '{dup_of}'. Process it anyway? [y/N]: ").strip().lower()
                proceed = ans == "y"
            else:
                proceed = False
            if not proceed:
                manifest.append({"path": f, "file": base, "family": "Duplicate", "platform": "Other", "rows": len(recs),
                                 "family_reasons": [f"identical content to {dup_of}"], "platform_reasons": [], "conflict": False,
                                 "mixed": False, "preamble": pre, "dup_of": dup_of, "warnings": ["byte-identical duplicate — skipped"],
                                 "action": action_text("Duplicate"), "_headers": headers, "_recs": recs})
                continue
            warnings.append(f"byte-identical to {dup_of} — processed on user confirmation")
        seen_hash.setdefault(h, base)
        if not found:
            manifest.append({"path": f, "file": base, "family": "Unreadable", "platform": "Other", "rows": len(recs),
                             "family_reasons": ["no recognizable header row"], "platform_reasons": [], "conflict": False,
                             "mixed": False, "preamble": pre, "warnings": ["no recognizable column header in first 30 lines — manual review"],
                             "action": action_text("Unreadable"), "_headers": headers, "_recs": recs})
            continue
        fam, freasons, mixed = classify_family(headers, recs)
        plat, preasons, conflict = classify_platform(base, headers, recs)
        cm = cols_map(headers)
        if fam == "Vulnerability" and not cm.get("cve"): warnings.append("vulnerability scan but no CVE column — rows kept, CVE blank")
        if fam == "Compliance" and not cm.get("xref"): warnings.append("compliance scan but no Cross References — CAT will be 'Unknown - REVIEW'")
        if ncols > 28: warnings.append(f"{ncols} columns (more than typical) — unrecognized columns ignored")
        if fam == "Unknown": warnings.append("no strong vuln/compliance signals — rows -> Needs Review unless corrected")
        manifest.append({"path": f, "file": base, "family": fam, "platform": plat, "rows": len(recs),
                         "family_reasons": freasons, "platform_reasons": preasons, "conflict": conflict, "mixed": mixed,
                         "preamble": pre, "warnings": warnings, "action": action_text(fam), "_headers": headers, "_recs": recs})

    if args.dry_run:
        print_plan(manifest); print("\n(dry run — nothing processed)"); return
    if args.yes:
        print_plan(manifest); print("\n--yes supplied: proceeding.")
    elif not correction_loop(manifest):
        print("Aborted. Nothing written."); return

    vulns, comps, passed_rows, exceptions, alldates = [], [], [], [], []
    for m in manifest:
        if m["family"] in ("Vulnerability", "Compliance"):
            process_file(m, vulns, comps, passed_rows, exceptions)
            alldates += [to_date(x["Last"]) for x in vulns + comps]
        else:
            m["n_vuln"] = m["n_poam"] = m["n_passed"] = m["n_exc"] = 0
    asof = max([d for d in alldates if d], default=date.today())
    os.makedirs(args.out_dir, exist_ok=True)
    out_path = os.path.join(args.out_dir, f"POAM_Aggregated_{asof:%Y%m%d}.xlsx")
    build_workbook(out_path, manifest, vulns, comps, passed_rows, exceptions, asof, args.new_window_days, args.include_passed)

    routed = len(vulns) + len(comps) + len(passed_rows) + len(exceptions)
    rows_in = sum(m["rows"] for m in manifest if m["family"] in ("Vulnerability","Compliance"))
    print(f"\nDONE.\n  Vulnerability findings : {len(vulns)}\n  Compliance POA&M rows  : {len(comps)}  (PASSED/Low excluded: {len(passed_rows)})")
    print(f"  Needs Review (quarantine): {len(exceptions)}")
    print(f"  RECONCILIATION         : rows in {rows_in} == routed {routed} -> {'PASS' if rows_in == routed else 'FAIL'}")
    print(f"  As-of (scan) date      : {asof}\n  Workbook               : {out_path}")
    if args.list_exceptions and exceptions:
        print("\n  Quarantined rows:")
        for e in exceptions[:50]: print(f"   - [{e['SourceFile']}] {e['Reason']}: {e.get('Raw','')[:70]}")

if __name__ == "__main__":
    main()
