"""a26c D2: stable POAM IDs. Python lane, an emulated-M port (doubles, UTF-16 code units), collisions."""
import math
import random
import re
from collections import defaultdict
from pathlib import Path

import pytest

from test_rules import _load_generator, comp, vuln

G = _load_generator()
Q = G.build_pq_queries(Path("."))


def anchor(name, *snippets):
    for s in snippets:
        assert s in Q[name], f"M anchor moved in {name}: {s!r} (re-check the emulation)"


# ---------------------------------------------------------------- emulated M
def m_text_to_list(t):
    """Text.ToList: one element per UTF-16 code unit (.NET char)."""
    b = t.encode("utf-16-le", "surrogatepass")
    return [b[i] | (b[i + 1] << 8) for i in range(0, len(b), 2)]


def m_id_code(key):
    anchor("fxPOAMIdCode", "P = 34359738337", "Number.Mod(s * 100003 + Character.ToNumber(ch), P)",
           'A = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"', "{0, 1, 2, 3, 4, 5, 6}",
           "Number.Mod(Number.IntegerDivide(h, Number.Power(32, i)), 32)")
    P = float(int(re.search(r"P = (\d+)", Q["fxPOAMIdCode"]).group(1)))
    B = float(int(re.search(r"s \* (\d+) \+", Q["fxPOAMIdCode"]).group(1)))
    t = "" if key is None else str(key)
    s = 0.0  # M numbers are IEEE doubles
    for c in m_text_to_list(t):
        x = s * B + float(c)
        assert x < 2.0 ** 53, "intermediate not exact in a double"
        s = math.fmod(x, P)
    A = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
    return "".join(A[int(math.fmod(math.floor(s / math.pow(32.0, i)), 32.0))] for i in (0, 1, 2, 3, 4, 5, 6))


def m_id_ref(value):
    anchor("fxPOAMIdRef", 'Text.Remove(t, {"A".."Z", "a".."z", "0".."9", ".", "_", "-"})',
           "Text.SplitAny(t, bad)", 'Text.Start(Text.Upper(Text.Combine(parts, "_")), 40)', '"NOREF"')
    t = "" if value is None else str(value).strip()
    allowed = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-")
    bad = "".join(ch for ch in t if ch not in allowed)
    parts = [t] if bad == "" else re.split("[" + re.escape("".join(sorted(set(bad)))) + "]", t)
    parts = [p for p in parts if p != ""]
    joined = "_".join(parts).upper()[:40]
    return joined or "NOREF"


def m_id_key(r, use_control):
    """fxAssignPOAMIds _IdKey: family | Plugin ID | Control Reference (Compliance) | fxNormOutput(Plugin Output).
    fxNormOutput = Python norm_output is pinned by the a25g whitespace tests."""
    anchor("fxAssignPOAMIds", 'Text.Combine({Text.BeforeDelimiter(fxSafeText([FindingKey]), "|"), fxSafeText([#"Plugin ID"]), '
           'if useControl then fxSafeText([#"Control Reference"]) else "", fxNormOutput([#"Plugin Output"])}, "|")',
           'fxPOAMIdCode([_IdKey])')
    s = lambda v: "" if v is None else str(v).strip()
    return "|".join([s(r.get("FindingKey")).split("|", 1)[0], s(r.get("Plugin ID")),
                     s(r.get("Control Reference")) if use_control else "", G.norm_output(r.get("Plugin Output", ""))])


def m_assign_ids(rows, prefix, use_control, code=m_id_code):
    """fxAssignPOAMIds: group by (base, code3), then code5, then code7, then ordinal rank."""
    anchor("fxAssignPOAMIds", 'Table.Group(WithOrd, {"_IdBase", "_IdC3"}', '{"_IdC5"}', '{"_IdCode"}',
           "Comparer.Ordinal(fxSafeText(a[POAMRowKey]), fxSafeText(b[POAMRowKey]))", 'Table.Sort(Combined, {{"_IdOrd", Order.Ascending}})')
    meta = []
    for r in rows:
        ref = r.get("Control Reference") if use_control and str(r.get("Control Reference") or "").strip() else r.get("Plugin ID")
        meta.append((prefix + "-" + m_id_ref(ref) + "-", code(m_id_key(r, use_control))))
    out = [None] * len(rows)
    g3 = defaultdict(list)
    for i, (base, c) in enumerate(meta):
        g3[(base, c[:3])].append(i)
    for (base, c3), idx in g3.items():
        if len(idx) == 1:
            out[idx[0]] = base + c3
            continue
        g5 = defaultdict(list)
        for i in idx:
            g5[meta[i][1][:5]].append(i)
        for c5, i5 in g5.items():
            if len(i5) == 1:
                out[i5[0]] = base + c5
                continue
            g7 = defaultdict(list)
            for i in i5:
                g7[meta[i][1]].append(i)
            for c7, i7 in g7.items():
                if len(i7) == 1:
                    out[i7[0]] = base + c7
                    continue
                ranked = sorted(i7, key=lambda i: str(rows[i]["POAMRowKey"]).strip().encode("utf-16-be", "surrogatepass"))
                for k, i in enumerate(ranked, 1):
                    out[i] = f"{base}{c7}-{k}"
    return out


# ---------------------------------------------------------------- hash and code
KEYS = ["", "A", "Vulnerability|19506|19506|High|Nessus Scan Information|POAM|X",
        "Compliance|1000101|V-220706||Title|POAM|“smart” — dash\u00a0nbsp", "emoji \U0001F600 key", "\u00e9\u00df\u4e2d", "x" * 5000]


@pytest.mark.parametrize("key", KEYS)
def test_hash_python_equals_emulated_m_doubles(key):
    assert G.poam_id_code(key) == m_id_code(key)
    assert len(G.poam_id_code(key)) == 7 and set(G.poam_id_code(key)) <= set(G.A26C_CROCKFORD)


def test_hash_random_keys_python_equals_emulated_m():
    rnd = random.Random(26)
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789|-_ ;()\u00a0\u2014\uffff\U0001F600"
    for _ in range(400):
        key = "".join(rnd.choice(alphabet) for _ in range(rnd.randint(0, 700)))
        assert G.poam_id_code(key) == m_id_code(key)


def test_alphabet_is_crockford_and_hash_bounds():
    assert G.A26C_CROCKFORD == "0123456789ABCDEFGHJKMNPQRSTVWXYZ" and not set("ILOU") & set(G.A26C_CROCKFORD)
    assert G.A26C_HASH_PRIME < 2 ** 35 and (G.A26C_HASH_PRIME - 1) * G.A26C_HASH_BASE + 0xFFFF < 2 ** 53
    assert all(G.A26C_HASH_PRIME % p for p in range(2, 200000))  # trial division sanity (full primality checked offline)


def test_keys_differing_only_at_the_end_do_not_share_a_code():
    codes = [G.poam_id_code(f"Vulnerability|19506|19506|High|T|POAM|HOST-{i:03d}")[:3] for i in range(200)]
    assert len(set(codes)) == 200


def test_known_vectors_are_pinned():
    # Changing these changes every POAM ID in prod: only with a documented migration.
    assert G.poam_id_code("") == "0000000"
    assert G.poam_id_code("A") == "1200000"  # 65 = 2*32 + 1, least significant digit first
    assert G.poam_id_code("Vulnerability|19506|19506|High|Nessus Scan Information|POAM|X") == m_id_code(
        "Vulnerability|19506|19506|High|Nessus Scan Information|POAM|X")


@pytest.mark.parametrize("raw,expected", [("19506", "19506"), (" V-220706 ", "V-220706"), ("AC-2 (1)", "AC-2_1"),
                                          ("SV-1234r5_rule", "SV-1234R5_RULE"), ("", "NOREF"), ("   ", "NOREF"),
                                          ("CCI-000366; V-1", "CCI-000366_V-1"), ("é/ß", "NOREF"), ("a" * 60, "A" * 40),
                                          ("x\U0001F600y", "X_Y")])
def test_ref_sanitizer_both_lanes(raw, expected):
    assert G.poam_id_ref(raw) == expected == m_id_ref(raw)


# ---------------------------------------------------------------- IDs on rows
def _row(output, plugin="19506", family="Vulnerability", ctrl="", sev="High"):
    fk = f"{family}|{plugin}|{ctrl or plugin}|{sev}|T"
    return {"Plugin ID": plugin, "Control Reference": ctrl, "FindingKey": fk, "Plugin Output": output,
            "POAMRowKey": fk + "|POAM|" + G.norm_output(output)}


def _rows(n):
    return [_row(f"output {i}") for i in range(n)]


def test_ids_independent_of_row_order_other_rows_and_run_date():
    rows = _rows(50)
    G.assign_stable_poam_ids(rows, "VUL")
    ids = {r["POAMRowKey"]: r["POAM ID"] for r in rows}
    shuffled = [dict(r) for r in rows]
    random.Random(3).shuffle(shuffled)
    G.assign_stable_poam_ids(shuffled, "VUL")
    assert {r["POAMRowKey"]: r["POAM ID"] for r in shuffled} == ids
    # Removing unrelated rows does not change a surviving row's ID (unless it was in a collision group).
    survivors = [dict(r) for r in rows[25:]]
    G.assign_stable_poam_ids(survivors, "VUL")
    for r in survivors:
        if len(ids[r["POAMRowKey"]].split("-")[-1]) == 3:
            assert r["POAM ID"] == ids[r["POAMRowKey"]]
    assert len(set(ids.values())) == len(ids)
    assert all(re.fullmatch(r"VUL-19506-[0-9A-HJKMNP-TV-Z]{3,7}(-\d+)?", v) for v in ids.values())


def _find_collision(level):
    seen = defaultdict(list)
    i = 0
    while True:
        r = _row(f"c{i}")
        c = G.poam_id_code(G.poam_stable_identity(r))[:level]
        seen[c].append(r)
        if len(seen[c]) == 2:
            return seen[c]
        i += 1


def test_three_char_collision_extends_to_five_for_exactly_those_rows():
    a, b = _find_collision(3)
    code = lambda r: G.poam_id_code(G.poam_stable_identity(r))
    assert code(a)[:5] != code(b)[:5]
    other = _row("unrelated")
    rows = [a, other, b]
    G.assign_stable_poam_ids(rows, "VUL")
    assert rows[0]["POAM ID"] == "VUL-19506-" + code(a)[:5]
    assert rows[2]["POAM ID"] == "VUL-19506-" + code(b)[:5]
    assert rows[1]["POAM ID"] == "VUL-19506-" + code(other)[:3]
    assert [r["POAM ID"] for r in rows] == m_assign_ids(rows, "VUL", False)
    # Same code under a different plugin is not a collision.
    rows2 = [dict(a, **{"Plugin ID": "1"}), dict(b, **{"Plugin ID": "2"})]
    G.assign_stable_poam_ids(rows2, "VUL")
    assert [len(r["POAM ID"].split("-")[-1]) for r in rows2] == [3, 3]


def test_five_char_collision_extends_to_seven():
    a, b = _find_collision(5)
    rows = [a, b]
    G.assign_stable_poam_ids(rows, "VUL")
    assert [r["POAM ID"] for r in rows] == ["VUL-19506-" + G.poam_id_code(G.poam_stable_identity(r)) for r in (a, b)]
    assert [r["POAM ID"] for r in rows] == m_assign_ids(rows, "VUL", False)


def test_full_hash_collision_gets_ordinal_rank_in_both_lanes(monkeypatch):
    rows = [dict(_row(k, plugin="7"), POAMRowKey=k) for k in ("k-b", "k-a", "k-c")]
    monkeypatch.setattr(G, "poam_id_code", lambda key: "ABCDEFG")
    G.assign_stable_poam_ids(rows, "APP")
    assert [r["POAM ID"] for r in rows] == ["APP-7-ABCDEFG-2", "APP-7-ABCDEFG-1", "APP-7-ABCDEFG-3"]
    assert [r["POAM ID"] for r in rows] == m_assign_ids(rows, "APP", False, code=lambda key: "ABCDEFG")


def test_compliance_uses_control_reference_else_plugin():
    rows = [_row("a", plugin="1000101", family="Compliance", ctrl="V-220706"), _row("b", plugin="1000102", family="Compliance")]
    G.assign_stable_poam_ids(rows, "COMP", use_control=True)
    assert rows[0]["POAM ID"].startswith("COMP-V-220706-") and rows[1]["POAM ID"].startswith("COMP-1000102-")
    assert [r["POAM ID"] for r in rows] == m_assign_ids(rows, "COMP", True)


def test_static_lane_ids_keep_order_and_are_unique():
    norm = G.normalize_rows([vuln("200001", "High", host="a"), vuln("200001", "High", host="b", output="other"),
                             vuln("200002", "Critical"), comp("900001", "High", "FAILED")], {}, {})
    data = G.make_tables_lite(norm, [])
    v = data["Vulnerability POAM"]
    assert [r["Severity"] for r in v] == ["Critical", "High", "High"]  # existing ordinal order kept
    assert [r["POAM ID"] for r in v] == m_assign_ids(v, "VUL", False)
    assert data["Compliance POAM"][0]["POAM ID"].startswith("COMP-AC-01-")  # Rule ID AC-01 is the parsed control
    ids = [r["POAM ID"] for s in ("Vulnerability POAM", "Compliance POAM") for r in data[s]]
    assert len(set(ids)) == len(ids)


def test_m_queries_use_stable_ids_and_no_ordinal_ids():
    for name, call in (("qry_VulnerabilityPOAM", 'RenamedCarry = fxAssignPOAMIds(RenamedCarryNoId, "VUL", false),'),
                       ("qry_CompliancePOAM", 'Grouped = fxAssignPOAMIds(GroupedNoId, "COMP", true),'),
                       ("qry_ApplicationPOAM", 'Grouped = fxAssignPOAMIds(GroupedNoId, "APP", false),')):
        anchor(name, call, "AddID = Indexed,")
        assert Q[name].index("fxAssignPOAMIds(") < Q[name].index("fxResolveManualMatches(")  # IDs before Manual State
        assert "Text.PadStart(Text.From([POAM Index])" not in Q[name]
        # Hashing happens on grouped rows only: never in the source chain.
    assert "fxPOAMIdCode" not in Q["qry_NormalizedSource"] and "fxPOAMIdCode" not in Q["qry_RawSource"]
    for f in ("fxPOAMIdCode", "fxPOAMIdRef", "fxAssignPOAMIds"):
        assert not G._m_balance_errors(Q[f])


def test_plugin_feed_update_keeps_the_id_but_changes_poamrowkey():
    """Tenable re-rates severity, adds a CVE and edits the title: POAMRowKey drifts, the POAM ID does not."""
    before = G.normalize_rows([vuln("200001", "High", output="Vulnerable component found")], {}, {})
    upd = vuln("200001", "Critical", output="Vulnerable component found")
    upd.update({"CVE": "CVE-2026-9999", "Synopsis": "Renamed by plugin update", "Plugin Name": "Renamed"})
    after = G.normalize_rows([upd], {}, {})
    assert before[0]["POAMRowKey"] != after[0]["POAMRowKey"]
    a = G.make_tables_lite(before, [])["Vulnerability POAM"][0]
    b = G.make_tables_lite(after, [])["Vulnerability POAM"][0]
    assert a["POAM ID"] == b["POAM ID"] == m_assign_ids([a], "VUL", False)[0] == m_assign_ids([b], "VUL", False)[0]
    # A different per-host output is a different POAM row and a different ID.
    other = G.make_tables_lite(G.normalize_rows([vuln("200001", "High", output="Other")], {}, {}), [])["Vulnerability POAM"][0]
    assert other["POAM ID"] != a["POAM ID"]


def test_stable_identity_is_unique_wherever_poamrowkey_is_on_the_edge_fixture():
    raw, _ = G.load_source_rows(Path(__file__).resolve().parents[1] / "testdata" / "FORGE_A25_EDGE" / "inputs")
    data = G.make_tables_lite(G.normalize_rows(raw, {}, {}), [])
    for sheet, ctl in (("Vulnerability POAM", False), ("Compliance POAM", True)):
        rows = data[sheet]
        assert len({G.poam_stable_identity(r, ctl) for r in rows}) == len({r["POAMRowKey"] for r in rows}) == len(rows)
