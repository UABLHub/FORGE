"""a27a: Manual State matching fixtures (D5, D1, D2b, R1 MAJOR-1, ChatGPT M01/M02, B3/B4) in both lanes.

Every fixture runs the Python lane (prod semantics: G._a27a_core, no Dev rewrite) and the emulated M lane
(tests/a27a_memu.py, written from the generated M) and requires identical cells. The expected values are the
business rules, stated next to each assertion ("why"), not whatever a lane prints.
Synthetic data only (documentation-style hosts).
"""
import datetime as dt
import random
from pathlib import Path

import pytest

from a27a_memu import M as MEmu
from test_rules import _load_generator, comp, vuln

G = _load_generator()
Q = G.build_pq_queries(Path("."))
EM = MEmu(Q, G.norm_output)
TODAY = dt.date(2026, 12, 28)
PENDING = "Closed \u2013 pending verification"
MATCHED, LEGACY, NLD = "Matched", "Matched by finding + host", "No longer detected"
CONFLICT, CONFLICT_ID = "Conflict \u2013 not applied", "Conflict \u2013 identity missing, not applied"
STILL, REFRESH = "Still detected \u2013 ID changed", "Refresh needed"
HIDDEN = ("ManualStateRow", "ManualStateLink", "ManualStateNotes")


def norm(rows):
    return G.normalize_rows([dict(r) for r in rows], {}, {})


def py(src, manual, seed=()):
    return G._a27a_core(src, list(seed), [dict(m) for m in manual], TODAY, 35)[0]


def _blank(v):
    return "" if v is None else v


def _strip_dup(flags):
    f = str(flags or "")
    for s in ("; " + G.A27A_DUP_FLAG, G.A27A_DUP_FLAG):
        f = f.replace(s, "")
    return f


def m_lane(src, manual, seed=()):
    """Emulated Power Query on the same source rows: grouping as pinned by the parity tests, then the M ID
    assignment, matcher, overlay, Baseline matcher and closure check."""
    pre = G._a27a_core(src, list(seed), [], TODAY, 35)[0]
    ms = EM.manual_state(manual, G.MANUAL_STATE_HEADERS)
    targets = {}
    claims = {}
    for sheet, prefix, uc in G.A27A_KINDS:
        rows = [dict({k: v for k, v in r.items() if k not in ("POAM ID", "StableIdentity", "_DupId") + HIDDEN},
                     Flags=_strip_dup(r.get("Flags"))) for r in pre[sheet]]
        targets[prefix] = EM.assign_ids(rows, prefix, uc, G.A27A_DUP_FLAG)
        claims[prefix] = EM.resolve(targets[prefix], ms, prefix)
    cur_keys = {G._a27a_base_key(r) for r in src if r.get("ExpectedRoute") == "Compliance Baseline"}
    base = [dict(r, _BaselineKey=G._a27a_base_key(r), _HasCurrent=G._a27a_base_key(r) in cur_keys) for r in pre["Compliance Baseline"]]
    claims["BASE"] = EM.resolve_baseline(base, ms, EM.open_checks(src))
    matches = EM.collect(claims)
    out = {sheet: EM.overlay(targets[prefix], matches[prefix]) for sheet, prefix, _uc in G.A27A_KINDS}
    out["Compliance Baseline"] = EM.baseline_closure(base, matches["BASE"], TODAY, G.parse_date)
    return out


CARRY = ("AssignedTo", "Milestones and Updates", "Admin Comments/Evidence", "TargetCompletion", "Justification")


def both(src, manual, seed=()):
    """Python lane == emulated M lane on IDs, flags, carried fields, the Manual State fields the lifecycle reads
    and the hidden link columns; returns (Python data, aligned MatchStatus values)."""
    data = py(src, manual, seed)
    em = m_lane(src, manual, seed)
    headers = {"Vulnerability POAM": G.VULN_HEADERS, "Compliance POAM": G.COMP_HEADERS, "Application POAM": G.APP_HEADERS}
    for sheet, _p, _u in G.A27A_KINDS:
        assert len(data[sheet]) == len(em[sheet]), sheet
        for a, b in zip(data[sheet], em[sheet]):
            # Output columns (M selects VULN_HEADERS etc.) plus the fields fxPOAMLifecycle reads.
            for k in ("POAM ID", "StableIdentity", "Flags", "_ManualStatus", "_ClosureDate") + CARRY + HIDDEN:
                if k in headers[sheet] or k.startswith("_"):
                    assert _blank(a.get(k)) == _blank(b.get(k)), (sheet, k, a.get(k), b.get(k))
    for a, b in zip(data["Compliance Baseline"], em["Compliance Baseline"]):
        for k in ("ClosureCheck", "Admin Comments/Evidence") + HIDDEN:
            assert _blank(a.get(k)) == _blank(b.get(k)), ("Baseline", k, a.get(k), b.get(k))
    return data, G.manual_state_match_report(manual, data)["aligned_statuses"]


def ms_row(r, *, keys=True, ident=True, pid=True, **kw):
    """A Manual State row copied the way the runbook says (POAM ID + StableIdentity, optionally the hidden keys)."""
    m = {}
    if pid:
        m["POAM ID"] = r["POAM ID"]
    if ident:
        m["StableIdentity"] = r["StableIdentity"]
    if keys:
        m.update({"FindingKey": r["FindingKey"], "POAMRowKey": r["POAMRowKey"], "Host (IP)": r["Host (IP)"]})
    m.update(kw)
    return m


def closed(**kw):
    d = {"Status": "Closed", "ClosureDate": "2026-12-20", "Admin Comments/Evidence": "patched CHG-1"}
    d.update(kw)
    return d


def one(data, sheet, **match):
    rows = [r for r in data[sheet] if all(str(r.get(k)) == str(v) for k, v in match.items())]
    assert len(rows) == 1, (sheet, match, len(rows))
    return rows[0]


# ------------------------------------------------------------------ 1. cross-month collision (RC1 B1, R3-1, ChatGPT B01)
def test_cross_month_id_reuse_never_transfers_a_closure(monkeypatch):
    """Month 1 finding A is closed by ID + identity. Month 2: A is gone, a different finding B gets the SAME ID
    (forced: a 40-bit collision). Why: D5 "An ID match whose identity disagrees -> Conflict - not applied";
    B must stay open with none of A's evidence."""
    monkeypatch.setattr(G, "poam_id_code", lambda key: "K7Q4ZZZZ")
    m1 = norm([vuln("200001", "High", host="h1", ip="10.0.0.1", output="Installed version : 1.403")])
    a = py(m1, [])["Vulnerability POAM"][0]
    manual = [ms_row(a, **closed())]
    m2 = norm([vuln("200001", "High", host="h2", ip="10.0.0.2", output="Installed version : 1.1030")])
    data = py(m2, manual)
    b = data["Vulnerability POAM"][0]
    assert b["POAM ID"] == a["POAM ID"] and b["StableIdentity"] != a["StableIdentity"]
    assert b["Status"] != PENDING and b["Admin Comments/Evidence"] != "patched CHG-1" and b["ClosureCheck"] == ""
    assert b["ManualStateRow"] is None and "|C;" in b["ManualStateNotes"]
    assert G.manual_state_match_report(manual, data)["aligned_statuses"] == [CONFLICT]


def test_r3_colliding_outputs_now_have_different_ids_and_b_stays_open():
    """R3's real pair (1.403 / 1.1030 shared the 3-character code) gets different 8-character codes; the month-1
    closure of A does not reach B (B's identity is not A's; nothing else matches)."""
    m1 = norm([vuln("200001", "High", host="h1", ip="10.0.0.1", output="Installed version : 1.403")])
    a = py(m1, [])["Vulnerability POAM"][0]
    m2 = norm([vuln("200001", "High", host="h2", ip="10.0.0.2", output="Installed version : 1.1030")])
    manual = [ms_row(a, **closed())]
    data, st = both(m2, manual)
    b = data["Vulnerability POAM"][0]
    assert b["POAM ID"] != a["POAM ID"] and b["Status"] != PENDING
    # A's host h1 no longer has the plugin: the finding A is gone (D2b verification signal for vulnerabilities).
    assert st == [NLD]


# ------------------------------------------------------------------ 2. title swap (RC1 B2, ChatGPT B02)
def test_title_and_severity_change_never_swaps_ids_or_notes():
    """Two findings of one plugin; month 2 Tenable renames the plugin and re-rates it, which reorders their
    POAMRowKeys. Why: D5 IDs come from the identity only, so each keeps its ID and its own owner."""
    m1 = norm([vuln("200030", "High", host="h1", ip="10.0.0.1", output="path A"),
               vuln("200030", "High", host="h2", ip="10.0.0.2", output="path B")])
    d1 = py(m1, [])
    ra, rb = one(d1, "Vulnerability POAM", **{"Plugin Output": "path A"}), one(d1, "Vulnerability POAM", **{"Plugin Output": "path B"})
    manual = [ms_row(ra, keys=False, Status="In Progress", AssignedTo="alice"), ms_row(rb, keys=False, Status="In Progress", AssignedTo="bob")]
    up = lambda o, h, ip: dict(vuln("200030", "Critical", host=h, ip=ip, output=o), Synopsis="ZZ renamed", **{"Plugin Name": "ZZ renamed"})
    m2 = norm([up("path B", "h2", "10.0.0.2"), up("path A", "h1", "10.0.0.1")])
    data, st = both(m2, manual)
    na, nb = one(data, "Vulnerability POAM", **{"Plugin Output": "path A"}), one(data, "Vulnerability POAM", **{"Plugin Output": "path B"})
    assert (na["POAM ID"], nb["POAM ID"]) == (ra["POAM ID"], rb["POAM ID"])
    assert na["POAMRowKey"] != ra["POAMRowKey"]
    assert (na["AssignedTo"], nb["AssignedTo"]) == ("alice", "bob")
    assert st == [MATCHED, MATCHED]


def test_two_current_rows_with_one_identity_get_no_manual_state():
    """D5: the same identity twice in one scan (one plugin + output under two severities): both flagged, Manual
    State attaches to neither (even by exact POAMRowKey), and the row says Conflict."""
    src = norm([vuln("200020", "High", output="same", host="h1"), vuln("200020", "Critical", output="same", host="h2")])
    rows = py(src, [])["Vulnerability POAM"]
    manual = [ms_row(rows[0], ident=False, pid=False, Status="In Progress", AssignedTo="carol"),
              ms_row(rows[1], AssignedTo="dave")]
    data, st = both(src, manual)
    assert all(G.A27A_DUP_FLAG in r["Flags"] and r["AssignedTo"] not in ("carol", "dave") for r in data["Vulnerability POAM"])
    assert st == [CONFLICT, CONFLICT]


# ------------------------------------------------------------------ 3. ID vs key / identity disagree
def test_id_and_key_pointing_at_different_findings_is_a_conflict():
    """Why: D5 "ID vs key pointing at different findings -> Conflict - not applied"; neither finding is touched."""
    src = norm([vuln("200040", "High", host="h1", output="one"), vuln("200041", "High", host="h2", output="two")])
    d = py(src, [])
    a, b = d["Vulnerability POAM"][0], d["Vulnerability POAM"][1]
    manual = [{"POAM ID": a["POAM ID"], "POAMRowKey": b["POAMRowKey"], "Status": "In Progress", "AssignedTo": "eve"},
              {"POAM ID": a["POAM ID"], "StableIdentity": b["StableIdentity"], "Status": "In Progress", "AssignedTo": "eve"}]
    data, st = both(src, manual)
    assert all(r["AssignedTo"] != "eve" for r in data["Vulnerability POAM"])
    assert st == [CONFLICT, CONFLICT]
    assert all(";1|" in r["ManualStateNotes"] and ";2|" in r["ManualStateNotes"] for r in data["Vulnerability POAM"])


def test_stored_identity_contradicting_its_key_is_a_conflict():
    src = norm([vuln("200042", "High", host="h1", output="one"), vuln("200043", "High", host="h2", output="two")])
    d = py(src, [])
    a, b = d["Vulnerability POAM"]
    manual = [{"StableIdentity": a["StableIdentity"] + " (edited)", "POAMRowKey": b["POAMRowKey"], "AssignedTo": "eve"}]
    data, st = both(src, manual)
    assert st == [CONFLICT] and all(r["AssignedTo"] != "eve" for r in data["Vulnerability POAM"])


def test_poam_id_alone_is_never_trusted():
    """D5: "never trusted alone". A row with only the POAM ID (no identity, no key) is not applied and says why;
    the same ID backed by the matching key is applied."""
    src = norm([vuln("200050", "High", host="h1", output="x")])
    r = py(src, [])["Vulnerability POAM"][0]
    data, st = both(src, [{"POAM ID": "  " + r["POAM ID"].lower() + " ", "Status": "In Progress", "AssignedTo": "frank"}])
    assert data["Vulnerability POAM"][0]["AssignedTo"] != "frank" and st == [CONFLICT_ID]
    data, st = both(src, [{"POAM ID": r["POAM ID"], "POAMRowKey": r["POAMRowKey"], "AssignedTo": "frank"}])
    assert data["Vulnerability POAM"][0]["AssignedTo"] == "frank" and st == [MATCHED]


def test_pasted_id_with_spaces_and_identity_attaches():
    """R3-7/R2 M1-4: surrounding spaces are trimmed in both lanes; MatchStatus reads PQ's result, so it agrees."""
    src = norm([vuln("200051", "High", host="h1", output="x")])
    r = py(src, [])["Vulnerability POAM"][0]
    data, st = both(src, [{"POAM ID": " " + r["POAM ID"] + "  ", "StableIdentity": r["StableIdentity"] + " ", "AssignedTo": "gina"}])
    assert data["Vulnerability POAM"][0]["AssignedTo"] == "gina" and st == [MATCHED]


# ------------------------------------------------------------------ 4. ambiguous Manual State
def test_two_rows_claiming_one_finding_both_conflict():
    """D5: "two rows claiming one finding -> Conflict". RC1 applied the higher-ranked one and showed both Matched
    (R2 M1-3)."""
    src = norm([vuln("200060", "High", host="h1", output="x")])
    r = py(src, [])["Vulnerability POAM"][0]
    manual = [ms_row(r, keys=False, AssignedTo="hank"), {"POAMRowKey": r["POAMRowKey"], "AssignedTo": "ivy"}]
    data, st = both(src, manual)
    assert data["Vulnerability POAM"][0]["AssignedTo"] not in ("hank", "ivy") and st == [CONFLICT, CONFLICT]


def test_legacy_row_matching_two_findings_is_a_conflict():
    """R2 M1-1: the plugin on two ports (two outputs, same FindingKey and host). An rc87 row whose key is stale
    matches both by finding + host: ambiguous -> Conflict (RC1 said "Matched by finding + host" and applied nothing)."""
    src = norm([vuln("51192", "Medium", host="h1", output="port 443 cert"), vuln("51192", "Medium", host="h1", output="port 8443 cert")])
    rows = py(src, [])["Vulnerability POAM"]
    manual = [{"FindingKey": rows[0]["FindingKey"], "POAMRowKey": rows[0]["FindingKey"] + "|POAM|OLD OUTPUT", "Host (IP)": rows[0]["Host (IP)"],
               "AssignedTo": "jack"}]
    data, st = both(src, manual)
    assert all(r["AssignedTo"] != "jack" for r in data["Vulnerability POAM"]) and st == [CONFLICT]


def test_legacy_reattach_by_host_set_any_order_and_case():
    """R2 M1-2: PQ compares host sets; RC1's formula compared host text and said "No longer detected"."""
    src = norm([vuln("200061", "High", host="a", ip="10.0.0.1", output="new"), vuln("200061", "High", host="b", ip="10.0.0.2", output="new")])
    r = py(src, [])["Vulnerability POAM"][0]
    hosts = "; ".join(reversed([h.strip().upper() for h in r["Host (IP)"].split(";")]))
    manual = [{"FindingKey": r["FindingKey"], "POAMRowKey": r["FindingKey"] + "|POAM|OLD", "Host (IP)": hosts, "AssignedTo": "kim"}]
    data, st = both(src, manual)
    assert data["Vulnerability POAM"][0]["AssignedTo"] == "kim" and st == [LEGACY]


# ------------------------------------------------------------------ 5. split / merge
def test_split_keeps_the_note_on_the_same_identity():
    """Month 1: one output on h1+h2. Month 2: h2's output differs (new identity). The note stays with the original
    identity (h1); the new finding is untouched."""
    m1 = norm([vuln("200070", "High", host="h1", ip="10.0.0.1", output="v1"), vuln("200070", "High", host="h2", ip="10.0.0.2", output="v1")])
    r = py(m1, [])["Vulnerability POAM"][0]
    m2 = norm([vuln("200070", "High", host="h1", ip="10.0.0.1", output="v1"), vuln("200070", "High", host="h2", ip="10.0.0.2", output="v2")])
    data, st = both(m2, [ms_row(r, AssignedTo="lee", Status="In Progress")])
    assert one(data, "Vulnerability POAM", **{"Plugin Output": "v1"})["AssignedTo"] == "lee"
    assert one(data, "Vulnerability POAM", **{"Plugin Output": "v2"})["AssignedTo"] != "lee"
    assert st == [MATCHED]


def test_merge_keeps_one_note_and_reports_the_other_still_detected():
    """Month 1: two outputs (h1, h2), two notes. Month 2: both hosts report v1. Note A applies; note B's identity is
    gone but the plugin is still on its host h2 -> "Still detected - ID changed" (not "No longer detected")."""
    m1 = norm([vuln("200071", "High", host="h1", ip="10.0.0.1", output="v1"), vuln("200071", "High", host="h2", ip="10.0.0.2", output="v2")])
    d1 = py(m1, [])
    ra, rb = one(d1, "Vulnerability POAM", **{"Plugin Output": "v1"}), one(d1, "Vulnerability POAM", **{"Plugin Output": "v2"})
    m2 = norm([vuln("200071", "High", host="h1", ip="10.0.0.1", output="v1"), vuln("200071", "High", host="h2", ip="10.0.0.2", output="v1")])
    data, st = both(m2, [ms_row(ra, AssignedTo="mia"), ms_row(rb, AssignedTo="ned", **closed())])
    row = data["Vulnerability POAM"][0]
    assert row["AssignedTo"] == "mia" and row["Status"] != PENDING
    assert st == [MATCHED, STILL]


# ------------------------------------------------------------------ 8. output text change (R1 MAJOR-1)
def test_output_change_on_same_host_is_still_detected_not_gone():
    """R1 V12: the feed bumped "Fixed version"; h-g1 still has the plugin. A Closed row must not read "No longer
    detected" (the runbook treats that as the scan confirming the fix)."""
    m1 = norm([vuln("200012", "High", host="h-g1", ip="192.0.2.71", output="Installed version : 1.0 Fixed version : 2.0"),
               vuln("200012", "High", host="h-g2", ip="192.0.2.72", output="Installed version : 1.0 Fixed version : 2.0")])
    r = py(m1, [])["Vulnerability POAM"][0]
    m2 = norm([vuln("200012", "High", host="h-g1", ip="192.0.2.71", output="Installed version : 1.0 Fixed version : 2.1"),
               vuln("200012", "High", host="h-g3", ip="192.0.2.73", output="Installed version : 1.0 Fixed version : 2.1")])
    data, st = both(m2, [ms_row(r, **closed())])
    assert data["Vulnerability POAM"][0]["Status"] != PENDING
    assert st == [STILL]
    # The plugin is only on other hosts now: the finding on h-g1/h-g2 is gone.
    m3 = norm([vuln("200012", "High", host="h-g9", ip="192.0.2.79", output="Installed version : 1.0 Fixed version : 2.1")])
    assert both(m3, [ms_row(r, **closed())])[1] == [NLD]


def test_id_only_row_still_detected_uses_the_ids_plugin():
    """A row with only an RC1-format ID (no host): the plugin in the ID is still on the POAM -> Still detected."""
    src = norm([vuln("200001", "High", host="h1", output="now different")])
    assert both(src, [{"POAM ID": "VUL-200001-V18", "Status": "Closed"}])[1] == [STILL]
    assert both(src, [{"POAM ID": "VUL-299999-V18", "Status": "Closed"}])[1] == [NLD]


# ------------------------------------------------------------------ 9. migration from rc87 keys
def test_rc87_rows_reattach_and_survive_a_feed_update():
    """rc87 rows carry FindingKey + POAMRowKey + Host only. (a) unchanged -> exact key; (b) Tenable re-rated,
    re-titled and added a CVE (R1 V6) -> the identity the old POAMRowKey implies still matches; (c) gone -> No
    longer detected; (d) output changed on the same host set -> the A11 finding + host reattach."""
    m1 = norm([vuln("200101", "High", host="h1", output="o1"), vuln("200106", "High", host="h6", output="o6"),
               vuln("200107", "High", host="h7", output="o7"), vuln("200108", "High", host="h8", output="o8")])
    d1 = py(m1, [])
    rc87 = [ms_row(one(d1, "Vulnerability POAM", **{"Plugin ID": p}), ident=False, pid=False, AssignedTo=who)
            for p, who in (("200101", "a1"), ("200106", "bob"), ("200107", "c7"), ("200108", "d8"))]
    upd = dict(vuln("200106", "Critical", host="h6", output="o6"), CVE="CVE-2026-19998, CVE-2026-200106", Synopsis="new title",
               **{"Plugin Name": "new title"})
    m2 = norm([vuln("200101", "High", host="h1", output="o1"), upd, vuln("200108", "High", host="h8", output="o8 changed")])
    data, st = both(m2, rc87)
    assert one(data, "Vulnerability POAM", **{"Plugin ID": "200101"})["AssignedTo"] == "a1"
    assert one(data, "Vulnerability POAM", **{"Plugin ID": "200106"})["AssignedTo"] == "bob"
    assert one(data, "Vulnerability POAM", **{"Plugin ID": "200108"})["AssignedTo"] == "d8"
    assert st == [MATCHED, MATCHED, NLD, LEGACY]


# ------------------------------------------------------------------ 10. migration from RC1 3-character IDs
def test_rc1_rows_with_short_ids_never_use_the_legacy_reattach():
    """RC1 rows carry a 3-character ID. (a) key still current -> applied by key/identity; (b) key stale, same finding
    + host -> NOT reattached by finding + host (ChatGPT M01: a modern ID never falls back), reported Still detected;
    (c) an RC1 ID never equals an 8-character ID, so it can never pick up another finding."""
    m1 = norm([vuln("200201", "High", host="h1", output="o1"), vuln("200202", "High", host="h2", output="o2")])
    d1 = py(m1, [])
    r1, r2 = one(d1, "Vulnerability POAM", **{"Plugin ID": "200201"}), one(d1, "Vulnerability POAM", **{"Plugin ID": "200202"})
    rc1 = [dict(ms_row(r1, ident=False, pid=False), **{"POAM ID": "VUL-200201-K7Q", "AssignedTo": "ola"}),
           dict(ms_row(r2, ident=False, pid=False), **{"POAM ID": "VUL-200202-A4R", "AssignedTo": "pat"})]
    m2 = norm([vuln("200201", "High", host="h1", output="o1"), vuln("200202", "High", host="h2", output="o2 changed")])
    data, st = both(m2, rc1)
    assert one(data, "Vulnerability POAM", **{"Plugin ID": "200201"})["AssignedTo"] == "ola"
    assert one(data, "Vulnerability POAM", **{"Plugin ID": "200202"})["AssignedTo"] != "pat"
    assert st == [MATCHED, STILL]


# ------------------------------------------------------------------ Dev rewrite (A11 path) and the M02 rule
def test_dev_rewrite_writes_id_and_identity_and_never_baseline_ids():
    """The Dev companion rewrite gives an applied row its current keys, POAM ID and StableIdentity; a row applied
    to the Baseline keeps its COMP ID (ChatGPT M02: RC1 overwrote it with BASE00001)."""
    fail = norm([comp("900021", "High", "FAILED", output="Result: FAILED", host="h1"), vuln("200301", "High", host="h1", output="o")])
    d1 = py(fail, [])
    c, v = d1["Compliance POAM"][0], d1["Vulnerability POAM"][0]
    manual = [ms_row(c, Justification="False Positive", **closed()), ms_row(v, ident=False, pid=False, AssignedTo="q")]
    passing = norm([comp("900021", "Low", "PASSED", output="Result: PASSED", host="h1"), vuln("200301", "High", host="h1", output="o")])
    data, migrated = G.build_lifecycle_tables(passing, [], manual, run_date=TODAY)
    assert migrated[0]["POAM ID"] == c["POAM ID"] and migrated[0]["StableIdentity"] == c["StableIdentity"]
    assert migrated[1]["POAM ID"] == v["POAM ID"] and migrated[1]["StableIdentity"] == v["StableIdentity"]
    assert data["Compliance Baseline"][0]["ClosureCheck"] == "Closure verified"
    assert G.manual_state_match_report(migrated, data)["aligned_statuses"] == [MATCHED, MATCHED]


# ------------------------------------------------------------------ fuzz: both lanes on random worlds
def _world(rnd):
    plugins = ["300001", "300002", "300003"]
    outs = ["o1", "o2", "o3"]
    hosts = [("h1", "10.0.0.1"), ("h2", "10.0.0.2"), ("h3", "10.0.0.3")]
    sevs = ["High", "Critical", "Medium"]
    vrows = [vuln(rnd.choice(plugins), rnd.choice(sevs), *rnd.choice(hosts), output=rnd.choice(outs)) for _ in range(rnd.randint(0, 7))]
    crows = [comp(rnd.choice(["900001", "900002"]), rnd.choice(["High", "Low"]), rnd.choice(["FAILED", "PASSED"]), output=rnd.choice(outs),
                  host=rnd.choice(hosts)[0]) for _ in range(rnd.randint(0, 5))]
    return vrows + crows


def test_both_lanes_agree_on_random_worlds():
    rnd = random.Random(27)
    for _ in range(150):
        m1 = norm(_world(rnd))
        d1 = py(m1, [])
        pool = [r for s in ("Vulnerability POAM", "Compliance POAM") for r in d1[s]]
        manual = []
        for _ in range(rnd.randint(0, 6)):
            if pool and rnd.random() < 0.8:
                r = rnd.choice(pool)
                m = ms_row(r, keys=rnd.random() < 0.6, ident=rnd.random() < 0.6, pid=rnd.random() < 0.7)
                if rnd.random() < 0.2:
                    m["POAMRowKey"] = rnd.choice(pool)["POAMRowKey"]
                if rnd.random() < 0.2:
                    m["POAM ID"] = rnd.choice(pool)["POAM ID"]
                if rnd.random() < 0.15:
                    m["Host (IP)"] = "; ".join(reversed(str(r["Host (IP)"]).split("; ")))
            else:
                m = {"POAM ID": rnd.choice(["", "VUL-300001-ABC", "COMP-X-00000000"]), "FindingKey": rnd.choice(["", "Vulnerability|300001"])}
            m.update(rnd.choice([{}, closed(), {"Status": "In Progress", "AssignedTo": "z"}, closed(Justification="False Positive")]))
            manual.append(m)
        both(norm(_world(rnd)) if rnd.random() < 0.5 else m1, manual)
