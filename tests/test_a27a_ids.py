"""a27a D5: fixed 8-character POAM IDs from the stable identity, in both lanes.

Expected values come from D5 (docs/DECISIONS_2026-12-28.md): the code depends only on the finding's stable
identity (family | Plugin ID | Control Reference for compliance | normalized output), has a fixed length,
never grows/shrinks and never carries a rank suffix; rows sharing an ID are flagged and never matched.
"""
import random
import re
from pathlib import Path

import pytest

from a27a_memu import M as MEmu, dotnet_unicode_bytes
from test_rules import _load_generator, comp, vuln

G = _load_generator()
Q = G.build_pq_queries(Path("."))
EM = MEmu(Q, G.norm_output)
CROCK = set("0123456789ABCDEFGHJKMNPQRSTVWXYZ")
ID_RE = re.compile(r"^(VUL|COMP|APP)-[A-Z0-9._-]{1,40}-[0-9A-HJKMNP-TV-Z]{8}$")


def lifecycle(norm, manual=(), seed=(), run_date=None):
    import datetime as dt
    return G._a27a_core(norm, list(seed), [dict(m) for m in manual], run_date or dt.date(2026, 12, 28), 35)[0]


# ------------------------------------------------------------------ hash, both lanes
KEYS = ["", "A", "Vulnerability|19506||NESSUS SCAN INFORMATION", "Compliance|1000101|V-220706|\u201cSMART\u201d \u2014 DASH",
        "emoji \U0001F600 key", "\u00e9\u00df\u4e2d", "CJK ext-B \U00020BB7", "x" * 5000, "lone \ud800 high", "lone \udc00 low",
        "reversed \ude00\ud83d pair"]


@pytest.mark.parametrize("key", KEYS)
def test_code_python_equals_emulated_m(key):
    """R2 B1: M hashes Text.ToBinary bytes, so non-BMP text never errors; both lanes give the same 8 digits."""
    code = G.poam_id_code(key)
    assert len(code) == 8 and set(code) <= CROCK
    assert code == EM.id_code(key)


def test_code_random_keys_python_equals_emulated_m():
    rnd = random.Random(2701)
    pool = "ABCxyz0129|-_ ;()\u00a0\u2014\uffff\ufffd\u00e9\u4e2d\U0001F600\U00020BB7"
    for _ in range(600):
        k = "".join(rnd.choice(pool) for _ in range(rnd.randint(0, 400)))
        assert G.poam_id_code(k) == EM.id_code(k), k


def test_python_bytes_equal_dotnet_unicode_encoder():
    """Lone surrogates become U+FFFD like .NET's encoder; pairs stay pairs."""
    for k in KEYS:
        assert list(G._a27a_utf16le(k)) == dotnet_unicode_bytes(k)


def test_hash_constants_are_exact_in_doubles():
    p, b = G.A27A_HASH_PRIME, G.A27A_HASH_BASE
    assert p < 2 ** 40 and (p - 1) * b + 255 < 2 ** 53
    assert all(p % d for d in range(2, 1000)) and b == 8191
    assert G.poam_id_code("") == "00000000"


def test_known_vectors_are_pinned():
    """Pinned so an accidental change to the hash shows up (it would orphan every ID cited outside FORGE)."""
    got = {k: G.poam_id_code(k) for k in ("", "A", "Vulnerability|19506||NESSUS SCAN INFORMATION")}
    assert got[""] == "00000000"
    # By hand: "A" is the bytes 0x41 0x00, so h = (0 * 8191 + 65) * 8191 + 0 = 532415
    # = 16*32^3 + 7*32^2 + 29*32 + 31 -> digits G 7 X Z, padded to 8.
    assert got["A"] == "0000G7XZ"
    assert len(set(got.values())) == 3


def test_neighbouring_outputs_do_not_share_a_code():
    """R3's case (Installed version : 1.403 vs 1.1030 shared a 3-character code): with 40 bits, 3000 sequential
    version strings of one plugin have no code collision."""
    seen = {}
    for i in range(3000):
        ident = "|".join(["Vulnerability", "200001", "", G.norm_output(f"Installed version : 1.{i}")])
        c = G.poam_id_code(ident)
        assert c not in seen, (seen.get(c), ident)
        seen[c] = ident


# ------------------------------------------------------------------ assignment, both lanes
def _pre_id(rows):
    return [{k: v for k, v in r.items() if k not in ("POAM ID", "StableIdentity", "_DupId")} for r in rows]


def test_ids_fixed_format_unique_and_same_in_both_lanes():
    norm = G.normalize_rows([vuln("19506", "High", output=f"out {i}", host=f"h{i}") for i in range(40)]
                            + [comp("900001", "High", "FAILED", output=f"Result {i} FAILED", host=f"h{i}") for i in range(10)]
                            + [comp("900002", "High", "FAILED", output="no control", host="hz")], {}, {})
    data = lifecycle(norm)
    for sheet, prefix, use_control in G.A27A_KINDS:
        rows = data[sheet]
        assert all(ID_RE.match(r["POAM ID"]) for r in rows), [r["POAM ID"] for r in rows if not ID_RE.match(r["POAM ID"])]
        assert len({r["POAM ID"] for r in rows}) == len(rows)
        flags = [r.get("Flags", "") for r in rows]
        em = EM.assign_ids(_pre_id([dict(r, Flags=f) for r, f in zip(rows, flags)]), prefix, use_control, G.A27A_DUP_FLAG)
        assert [r["POAM ID"] for r in em] == [r["POAM ID"] for r in rows]
        assert [r["StableIdentity"] for r in em] == [r["StableIdentity"] for r in rows]


def test_compliance_ref_is_control_reference_else_plugin():
    norm = G.normalize_rows([comp("900001", "High", "FAILED", host="h1")], {}, {})
    row = lifecycle(norm)["Compliance POAM"][0]
    assert row["POAM ID"].startswith("COMP-" + G.poam_id_ref(row["Control Reference"]) + "-")
    assert row["StableIdentity"] == "|".join(["Compliance", row["Plugin ID"], row["Control Reference"], G.norm_output(row["Plugin Output"])])


def test_id_ignores_severity_cve_title_hosts_and_order():
    """D5: the identity leaves out what Tenable feed updates change; another finding appearing never changes it
    (RC1 B2: codes grew 3 -> 5 characters when a collision appeared)."""
    base = vuln("200005", "High", output="Installed 5.0", host="h1")
    upd = dict(base, Severity="Critical", CVE="CVE-2026-19999, CVE-2026-20005", Synopsis="New title",
               **{"Plugin Name": "New title", "Host": "h9", "IP Address": "10.0.0.9"})
    a = lifecycle(G.normalize_rows([base], {}, {}))["Vulnerability POAM"][0]
    others = [vuln("200005", "High", output=f"Installed 5.{i}", host=f"x{i}") for i in range(1, 60)]
    b = {r["StableIdentity"]: r for r in lifecycle(G.normalize_rows([upd] + others, {}, {}))["Vulnerability POAM"]}
    assert a["POAMRowKey"] != next(r for r in b.values() if r["Plugin Output"] == "Installed 5.0")["POAMRowKey"]
    assert b[a["StableIdentity"]]["POAM ID"] == a["POAM ID"]
    assert len(a["POAM ID"].rsplit("-", 1)[1]) == 8


def test_output_change_changes_the_id():
    a = lifecycle(G.normalize_rows([vuln("200012", "High", output="Fixed version : 2.0")], {}, {}))["Vulnerability POAM"][0]
    b = lifecycle(G.normalize_rows([vuln("200012", "High", output="Fixed version : 2.1")], {}, {}))["Vulnerability POAM"][0]
    assert a["POAM ID"] != b["POAM ID"] and a["POAM ID"].split("-")[1] == b["POAM ID"].split("-")[1]


def test_same_identity_twice_is_flagged_and_never_ranked():
    """D5: two current findings with the same stable identity (one plugin + output under two severities) share the
    ID, both are flagged, and no rank suffix is invented."""
    norm = G.normalize_rows([vuln("200020", "High", output="same", host="h1"), vuln("200020", "Critical", output="same", host="h2")], {}, {})
    rows = lifecycle(norm)["Vulnerability POAM"]
    assert len(rows) == 2 and rows[0]["POAM ID"] == rows[1]["POAM ID"] and ID_RE.match(rows[0]["POAM ID"])
    assert all(G.A27A_DUP_FLAG in r["Flags"] for r in rows)
    em = EM.assign_ids(_pre_id([dict(r, Flags=r["Flags"].replace("; " + G.A27A_DUP_FLAG, "").replace(G.A27A_DUP_FLAG, "")) for r in rows]),
                       "VUL", False, G.A27A_DUP_FLAG)
    assert [r["Flags"] for r in em] == [r["Flags"] for r in rows] and all(r["_DupId"] for r in em)


def test_forced_hash_collision_is_flagged(monkeypatch):
    """A 40-bit collision between two different identities (forced here) is flagged like a shared identity."""
    monkeypatch.setattr(G, "poam_id_code", lambda key: "ZZZZZZZZ")
    norm = G.normalize_rows([vuln("200021", "High", output="a", host="h1"), vuln("200021", "High", output="b", host="h2")], {}, {})
    rows = lifecycle(norm)["Vulnerability POAM"]
    assert rows[0]["POAM ID"] == rows[1]["POAM ID"] == "VUL-200021-ZZZZZZZZ"
    assert rows[0]["StableIdentity"] != rows[1]["StableIdentity"]
    assert all(r["_DupId"] and G.A27A_DUP_FLAG in r["Flags"] for r in rows)


@pytest.mark.parametrize("value,expected", [("19506", "19506"), (" V-220706 ", "V-220706"), ("AC-2 (1)", "AC-2_1"),
                                            ("SV-1234r5_rule", "SV-1234R5_RULE"), ("", "NOREF"), ("\u00e9/\u00df", "NOREF"),
                                            ("a" * 60, "A" * 40), ("x\U0001F600y", "X_Y"), ("in-progress i", "IN-PROGRESS_I")])
def test_ref_sanitizer_both_lanes_culture_free(value, expected):
    """fxPOAMIdRef now upper-cases with fxAsciiUpper (R2 m3: Text.Upper under tr-TR turns i into a dotted I)."""
    assert G.poam_id_ref(value) == expected == EM.id_ref(value)


def test_m_assigns_ids_once_and_buffers():
    """R4 F3: the hash runs once (Table.Buffer after hashing); R4 F1: the table the matcher and the overlay read is
    buffered in every POAM query."""
    assert "Hashed = Table.Buffer(WithId)" in Q["fxAssignPOAMIds"]
    assert "Resolve7" not in Q["fxAssignPOAMIds"] and "_IdC3" not in Q["fxAssignPOAMIds"]
    assert 'RenamedCarry = Table.Buffer(fxAssignPOAMIds(RenamedCarryNoId, "VUL", false))' in Q["fxA28VulnerabilityTargets"]
    assert 'Grouped = Table.Buffer(fxAssignPOAMIds(GroupedNoId, "COMP", true))' in Q["fxA28ComplianceTargets"]
    assert 'Grouped = Table.Buffer(fxAssignPOAMIds(GroupedNoId, "APP", false))' in Q["fxA28ApplicationTargets"]
    assert "Character.ToNumber" not in Q["fxPOAMIdCode"]


def test_unclassified_rows_without_plugin_id_use_their_title():
    """F2 fixture 04 / D3+D5: two Unclassified Critical/High rows with no Plugin ID and no output had one identity,
    so RC1 ranked them (VUL-NOREF-...-1/-2), which D5 forbids. The identity's plugin slot is NOREF:<title>: different
    titles -> different IDs, no flag; the same title and output (indistinguishable) -> one ID, both flagged."""
    def u(sev, title, host):
        return dict(vuln("", sev, host=host, output=""), CVE="", Synopsis=title, **{"Plugin Name": title})
    rows = lifecycle(G.normalize_rows([u("Critical", "Unidentified critical | A", "h1"), u("High", "Unidentified high", "h2")], {}, {}))["Vulnerability POAM"]
    assert len(rows) == 2 and len({r["POAM ID"] for r in rows}) == 2
    assert all(ID_RE.match(r["POAM ID"]) and r["POAM ID"].startswith("VUL-NOREF-") and not r["_DupId"] for r in rows)
    assert all(r["StableIdentity"].startswith("SI2:Vulnerability|NOREF:") for r in rows)
    assert {EM.uncomponent(r["StableIdentity"].split("|")[1][len("NOREF:"):]) for r in rows} == {"Unidentified critical | A", "Unidentified high"}
    em = EM.assign_ids(_pre_id(rows), "VUL", False, G.A27A_DUP_FLAG)
    assert [r["POAM ID"] for r in em] == [r["POAM ID"] for r in rows]
    same = lifecycle(G.normalize_rows([u("Critical", "Same", "h1"), u("High", "Same", "h2")], {}, {}))["Vulnerability POAM"]
    assert same[0]["POAM ID"] == same[1]["POAM ID"] and all(r["_DupId"] and "-1" not in r["POAM ID"][-2:] for r in same)
    # The identity an old POAMRowKey implies uses the same slot, so an rc87 row follows the unclassified finding.
    assert G._a27a_key_identity(rows[0]["POAMRowKey"], False) == rows[0]["StableIdentity"]
