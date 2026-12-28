"""a27a: an emulated-M port of the generated Power Query functions (anchor-checked against the M text).

Written from the M, not from the Python lane: Text.ToBinary/.NET UTF-16 semantics, NestedJoin order,
List.Distinct, Comparer.Ordinal. Tests compare it with the Python lane; neither copies the other.
Not collected by pytest (no test_ prefix).
"""
import math
import re
from collections import defaultdict


class Anchors:
    def __init__(self, q):
        self.q = q

    def __call__(self, name, *snippets):
        for s in snippets:
            assert s in self.q[name], f"M anchor moved in {name}: {s!r} (re-check the emulation)"


def safe(v):
    """fxSafeText: Text.Trim(Text.From(v)) (whitespace as .NET Char.IsWhiteSpace ~ Python str.strip)."""
    return "" if v is None else str(v).strip()


def ascii_upper(s):
    """fxAsciiUpper: only a-z change."""
    return "".join(chr(ord(c) - 32) if "a" <= c <= "z" else c for c in s)


def units(t):
    """.NET string: UTF-16 code units."""
    b = t.encode("utf-16-le", "surrogatepass")
    return [b[i] | (b[i + 1] << 8) for i in range(0, len(b), 2)]


def dotnet_unicode_bytes(t):
    """Text.ToBinary(t, TextEncoding.Unicode, false): .NET UnicodeEncoding with the replacement fallback;
    a high surrogate followed by a low one is a pair, any other surrogate unit becomes U+FFFD."""
    u = units(t)
    out = []
    i = 0
    while i < len(u):
        c = u[i]
        if 0xD800 <= c <= 0xDBFF and i + 1 < len(u) and 0xDC00 <= u[i + 1] <= 0xDFFF:
            out += [c, u[i + 1]]
            i += 2
            continue
        out.append(0xFFFD if 0xD800 <= c <= 0xDFFF else c)
        i += 1
    b = []
    for c in out:
        b += [c & 0xFF, c >> 8]
    return b


def text_length(v):
    """Text.Length(Text.From(v)): UTF-16 units of the text (numbers as invariant digits)."""
    if v is None:
        return 0
    if isinstance(v, bool):
        return len("true" if v else "false")
    if isinstance(v, float) and v.is_integer():
        return len(str(int(v)))
    return len(units(str(v)))


class M:
    """The generated M functions, emulated. `q` is build_pq_queries' output."""

    def __init__(self, q, norm_output):
        self.q = q
        self.a = Anchors(q)
        self.norm_output = norm_output   # fxNormOutput = Python norm_output is pinned by a25g/a26b tests

    # ---------------------------------------------------------------- IDs
    def id_code(self, key):
        self.a("fxPOAMIdCode", "P = 1099511627689", "Binary.ToList(Text.ToBinary(t, TextEncoding.Unicode, false))",
               "List.Accumulate(b, 0, (s, x) => Number.Mod(s * 8191 + x, P))", 'A = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"',
               "{7, 6, 5, 4, 3, 2, 1, 0}", "Number.Mod(Number.IntegerDivide(h, Number.Power(32, i)), 32)")
        P = 1099511627689.0
        s = 0.0  # M numbers are doubles
        for x in dotnet_unicode_bytes("" if key is None else str(key)):
            y = s * 8191.0 + float(x)
            assert y < 2.0 ** 53, "intermediate not exact in a double"
            s = math.fmod(y, P)
        A = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
        return "".join(A[int(math.fmod(math.floor(s / math.pow(32.0, i)), 32.0))] for i in (7, 6, 5, 4, 3, 2, 1, 0))

    def id_ref(self, value):
        self.a("fxPOAMIdRef", 'Text.Remove(t, {"A".."Z", "a".."z", "0".."9", ".", "_", "-"})', "Text.SplitAny(t, bad)",
               'Text.Start(fxAsciiUpper(Text.Combine(parts, "_")), 40)', '"NOREF"')
        t = safe(value)
        allowed = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-")
        parts, cur = [], ""
        for ch in t:
            if ch in allowed:
                cur += ch
            else:
                parts.append(cur)
                cur = ""
        parts.append(cur)
        joined = ascii_upper("_".join(p for p in parts if p != ""))
        joined = "".join(chr(c) for c in units(joined)[:40]) if joined else ""
        return joined or "NOREF"

    def assign_ids(self, rows, prefix, use_control, dup_flag):
        self.a("fxAssignPOAMIds",
               'let fk = fxSafeText([FindingKey]), p = fxSafeText([#"Plugin ID"]) in Text.Combine({Text.BeforeDelimiter(fk, "|"), if p <> "" then p else "NOREF:" & Text.Combine(List.Skip(Text.Split(fk, "|"), 4), "/"), if useControl then fxSafeText([#"Control Reference"]) else "", fxNormOutput([#"Plugin Output"])}, "|")',
               'prefix & "-" & fxPOAMIdRef(if useControl and fxSafeText([#"Control Reference"]) <> "" then [#"Control Reference"] else [#"Plugin ID"]) & "-" & fxPOAMIdCode([StableIdentity])',
               "Hashed = Table.Buffer(WithId)", 'Table.Group(Hashed, {"POAM ID"}', "each [_IdN] > 1",
               'if fxSafeText([Flags]) = "" then "' + dup_flag + '" else fxSafeText([Flags]) & "; ' + dup_flag + '"')
        out = []
        for r in rows:
            r = dict(r)
            fk, p = safe(r.get("FindingKey")), safe(r.get("Plugin ID"))
            r["StableIdentity"] = "|".join([fk.split("|", 1)[0], p if p != "" else "NOREF:" + "/".join(fk.split("|")[4:]),
                                            safe(r.get("Control Reference")) if use_control else "", self.norm_output(r.get("Plugin Output"))])
            ref_src = r.get("Control Reference") if use_control and safe(r.get("Control Reference")) else r.get("Plugin ID")
            r["POAM ID"] = prefix + "-" + self.id_ref(ref_src) + "-" + self.id_code(r["StableIdentity"])
            out.append(r)
        counts = defaultdict(int)
        for r in out:
            counts[r["POAM ID"]] += 1
        for r in out:
            r["_DupId"] = counts[r["POAM ID"]] > 1
            if r["_DupId"]:
                r["Flags"] = dup_flag if safe(r.get("Flags")) == "" else safe(r.get("Flags")) + "; " + dup_flag
        return out

    # ---------------------------------------------------------------- Manual State
    def manual_state(self, rows, headers):
        """qry_ManualState: SelectColumns(MANUAL_STATE_HEADERS), _MSRow, _MSFp, then the ManualStateKey rewrite."""
        self.a("qry_ManualState", 'Indexed = Table.AddIndexColumn(Ensured, "_MSRow", 1, 1, Int64.Type)',
               "RawLen = (v as any) as number => if v = null then 0 else Text.Length(Text.From(v))",
               '{pl, RawLen([StableIdentity]), RawLen([POAMRowKey]), RawLen([ManualStateKey]), RawLen([FindingKey]), RawLen([#"Host (IP)"])}, Text.From), ".") & "." & (if pl > 0 and pl <= 40 then Text.From(p) else "")',
               'AddKey = Table.AddColumn(Fingerprinted, "_ManualStateKey", each if fxSafeText(fxRecordFieldOrDefault(_, "ManualStateKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "ManualStateKey", "")) else if fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) <> "" then fxSafeText(fxRecordFieldOrDefault(_, "POAMRowKey", "")) else fxSafeText(fxRecordFieldOrDefault(_, "FindingKey", ""))')
        out = []
        for i, m in enumerate(rows):
            r = {h: m.get(h) for h in headers}
            r["_MSRow"] = i + 1
            p = r.get("POAM ID")
            pl = text_length(p)
            lens = [pl] + [text_length(r.get(h)) for h in ("StableIdentity", "POAMRowKey", "ManualStateKey", "FindingKey", "Host (IP)")]
            content = ("" if p is None else (str(int(p)) if isinstance(p, float) and p.is_integer() else str(p))) if 0 < pl <= 40 else ""
            r["_MSFp"] = ".".join(str(x) for x in lens) + "." + content
            r["ManualStateKey"] = safe(r.get("ManualStateKey")) or safe(r.get("POAMRowKey")) or safe(r.get("FindingKey"))
            out.append(r)
        return out

    @staticmethod
    def host_sig(v):
        toks = [ascii_upper(t.strip()) for t in safe(v).split(";")]
        return sorted(set(t for t in toks if t != ""), key=lambda s: units(s))   # Comparer.Ordinal

    def ref_of(self, v):
        return "" if safe(v) == "" else self.id_ref(v)

    def resolve(self, current, manual, kind):
        """fxResolveManualMatches + fxManualDecisionsToTargets."""
        self.a("fxResolveManualMatches", 'useControl = kind = "COMP"', 'Sep = "#(001F)"',
               'KeyIdentity = (k as text) as text => if not Text.Contains(k, "|POAM|") then "" else',
               'pos = Text.PositionOf(k, "|POAM|", Occurrence.Last)', 'ctl = if useControl and ref <> plug then ref else ""',
               'Text.Combine({segs{0}, if plug <> "" then plug else "NOREF:" & Text.Combine(List.Skip(segs, 4), "/"), ctl, Text.Middle(k, pos + 6)}, "|")',
               'Active = Table.SelectRows(M4, each [_pid] <> "" or [_sidS] <> "" or [_key] <> "")',
               'M6 = Table.AddColumn(M5, "_modern", each [_sidS] <> "" or Text.StartsWith([_pid], "VUL-") or Text.StartsWith([_pid], "COMP-") or Text.StartsWith([_pid], "APP-"), type logical)',
               'if [_modern] or [_key] = "" or fk = "" or List.IsEmpty([_hs]) then "" else fk & Sep & Text.Combine([_hs], ";")',
               'r1 = if [_sid] <> "" then SidRef([_sid]) else "", r2 = if r1 <> "" then r1 else if [_key] <> "" then KeyRef([_key]) else "" in if r2 <> "" then r2 else IdRef([_pid])',
               'if sid <> "" and List.Count(sSid) > 1 then [K = "C", T = sSid]',
               'others = List.RemoveItems(List.Distinct(sId & sKey), {t})',
               'else if sid <> "" and not List.IsEmpty(sId) then [K = "C", T = sId]',
               'else if sid <> "" and r[_sidS] <> "" and not List.IsEmpty(sKey) then [K = "C", T = sKey]',
               '(if List.IsEmpty(sKey) then [K = "M", T = sId]',
               'else if List.Count(sId) = 1 and sKey = sId then [K = "A", T = sId]',
               'else if hasExact then (if List.Count(sKey) = 1 then [K = "A", T = sKey] else [K = "C", T = sKey])',
               'else if not List.IsEmpty(sLeg) then (if List.Count(sLeg) = 1 then [K = "L", T = sLeg] else [K = "C", T = sLeg])',
               'd1 = if (d0[K] = "A" or d0[K] = "L") and List.Contains(DupPks, d0[T]{0}) then [K = "C", T = d0[T]] else d0',
               'each List.IsEmpty(r[_hs]) or List.ContainsAny([_hosts], r[_hs])',
               'if d1[K] = "" and not List.IsEmpty(seen) then [K = "S", T = seen] else d1')
        use_control = kind == "COMP"
        sep = "\x1f"

        def seg(l, i):
            return l[i] if len(l) > i else ""

        def key_identity(k):
            if "|POAM|" not in k:
                return ""
            pos = k.rfind("|POAM|")
            segs = k[:pos].split("|")
            plug, ref = seg(segs, 1), seg(segs, 2)
            ctl = ref if use_control and ref != plug else ""
            return "|".join([segs[0], plug if plug != "" else "NOREF:" + "/".join(segs[4:]), ctl, k[pos + 6:]])

        def sid_ref(s):
            segs = s.split("|")
            plug, ctl = seg(segs, 1), seg(segs, 2)
            return self.ref_of(ctl if use_control and ctl != "" else plug)

        def key_ref(k):
            segs = k.split("|")
            if len(segs) < 2:
                return ""
            plug, ref = segs[1], seg(segs, 2)
            ctl = ref if ref != plug else ""
            return self.ref_of(ctl if use_control and ctl != "" else plug)

        def id_ref(p):
            if not p.startswith(kind + "-"):
                return ""
            a, b = p.find("-"), p.rfind("-")
            return p[a + 1:b] if b > a else ""

        slim = []
        for r in current:
            hosts = self.host_sig(r.get("Host (IP)"))
            ctl = r.get("Control Reference")
            slim.append({"_pk": safe(r.get("POAMRowKey")), "_id": ascii_upper(safe(r.get("POAM ID"))), "_sidT": safe(r.get("StableIdentity")),
                         "_hosts": hosts, "_fh": safe(r.get("FindingKey")) + sep + ";".join(hosts),
                         "_refT": self.ref_of(ctl if use_control and safe(ctl) != "" else r.get("Plugin ID")), "_DupId": r.get("_DupId") is True})
        dup_pks = [s["_pk"] for s in slim if s["_DupId"]]

        def join(col, val, rows=slim):
            return [s for s in rows if s[col] == val]    # NestedJoin: matching rows, table order

        def pk(rows):
            out = []
            for s in rows:
                if s["_pk"] not in out:
                    out.append(s["_pk"])
            return out

        decided = []
        for m in manual:
            pid = ascii_upper(safe(m.get("POAM ID")))
            sid_s = safe(m.get("StableIdentity"))
            k = safe(m.get("POAMRowKey")) or safe(m.get("ManualStateKey"))
            if not (pid or sid_s or k):
                continue
            sid = sid_s if sid_s else (key_identity(k) if k else "")
            modern = sid_s != "" or pid.startswith("VUL-") or pid.startswith("COMP-") or pid.startswith("APP-")
            hs = self.host_sig(m.get("Host (IP)"))
            fk = safe(m.get("FindingKey"))
            fh_key = "" if (modern or k == "" or fk == "" or not hs) else fk + sep + ";".join(hs)
            r1 = sid_ref(sid) if sid else ""
            r2 = r1 if r1 else (key_ref(k) if k else "")
            ref = r2 if r2 else id_ref(pid)
            s_id = pk(join("_id", pid, [s for s in slim if s["_id"] != ""])) if pid else []
            s_sid = pk(join("_sidT", sid)) if sid else []
            s_key = pk(join("_pk", k)) if k else []
            s_leg = pk(join("_fh", fh_key)) if fh_key else []
            if sid and len(s_sid) > 1:
                d = ("C", s_sid)
            elif sid and len(s_sid) == 1:
                t = s_sid[0]
                others = [x for x in pk([{"_pk": x} for x in s_id + s_key]) if x != t]
                d = ("A", [t]) if not others else ("C", [t] + others)
            elif sid and s_id:
                d = ("C", s_id)
            elif sid and sid_s and s_key:
                d = ("C", s_key)
            elif not sid and s_id:
                if not s_key:
                    d = ("M", s_id)
                elif len(s_id) == 1 and s_key == s_id:
                    d = ("A", s_id)
                else:
                    d = ("C", pk([{"_pk": x} for x in s_id + s_key]))
            elif s_key:
                d = ("A", s_key) if len(s_key) == 1 else ("C", s_key)
            elif s_leg:
                d = ("L", s_leg) if len(s_leg) == 1 else ("C", s_leg)
            else:
                d = ("", [])
            if d[0] in ("A", "L") and d[1][0] in dup_pks:
                d = ("C", d[1])
            if d[0] == "" and ref != "":
                seen = pk([s for s in join("_refT", ref, [s for s in slim if s["_refT"] != ""])
                           if not hs or set(s["_hosts"]) & set(hs)])
                if seen:
                    d = ("S", seen)
            decided.append({"_MSRow": m["_MSRow"], "_MSFp": m["_MSFp"], "_State": m, "K": d[0], "T": d[1]})
        return self.collect(decided)

    def collect(self, decided):
        """fxManualDecisionsToTargets."""
        self.a("fxManualDecisionsToTargets", 'each [K] <> "" and [T] <> null', 'Counts = Table.Group(Applies, {"T"}',
               'then "C" else [K]', '[_MSFp] & "|" & [K2]',
               '{{"_MSRow", Order.Ascending}, {"K2", Order.Ascending}}) in ";" & Text.Combine(List.Transform(List.Zip({s[_MSRow], s[_MSFp], s[K2]}), each Text.From(_{0}) & "|" & _{1} & "|" & _{2}), ";") & ";"')
        rows = [dict(d, T=t) for d in decided if d["K"] != "" for t in d["T"]]
        n = defaultdict(int)
        for r in rows:
            if r["K"] in ("A", "L"):
                n[r["T"]] += 1
        out = {}
        for r in rows:
            k2 = "C" if r["K"] in ("A", "L") and n[r["T"]] > 1 else r["K"]
            o = out.setdefault(r["T"], {"ManualStateRow": None, "ManualStateLink": None, "Chosen": None, "toks": set()})
            if k2 in ("A", "L"):
                o.update(ManualStateRow=r["_MSRow"], ManualStateLink=r["_MSFp"] + "|" + k2, Chosen=r["_State"])
            else:
                o["toks"].add((r["_MSRow"], r["_MSFp"], k2))
        for o in out.values():
            toks = sorted(o.pop("toks"), key=lambda x: (x[0], x[2]))
            o["ManualStateNotes"] = (";" + ";".join(f"{a}|{b}|{c}" for a, b, c in toks) + ";") if toks else ""
        return out

    def overlay(self, current, matches):
        """fxOverlayManualState (carry fields, _ManualStatus, _ClosureDate, hidden link columns)."""
        self.a("fxOverlayManualState", 'CarryFields = {"AssignedTo", "Justification", "Milestones and Updates", "Admin Comments/Evidence", "ActualCompletionDate", "TargetCompletion", "LastModified"}',
               'if fxSafeText(v) <> "" then v else _{1}', 'fxAsciiUpper(fxSafeText(Record.FieldOrDefault(_, "Status", "")))',
               'Names & {"_ManualStatus", "_ClosureDate", "ManualStateRow", "ManualStateLink", "ManualStateNotes"}')
        carry = ["AssignedTo", "Justification", "Milestones and Updates", "Admin Comments/Evidence", "ActualCompletionDate", "TargetCompletion", "LastModified"]
        out = []
        for r in current:
            r = dict(r)
            mt = matches.get(r.get("POAMRowKey")) if matches else None
            st = mt["Chosen"] if mt else None
            for f in carry:
                if f in r and st is not None and safe(st.get(f)) != "":
                    r[f] = st.get(f)
            r["_ManualStatus"] = "" if st is None else ascii_upper(safe(st.get("Status")))
            r["_ClosureDate"] = None if st is None else st.get("ClosureDate")
            r["ManualStateRow"] = mt["ManualStateRow"] if mt else None
            r["ManualStateLink"] = mt["ManualStateLink"] if mt else None
            r["ManualStateNotes"] = mt["ManualStateNotes"] if mt else None
            out.append(r)
        return out

    def open_checks(self, src_rows):
        """qry_ComplianceBaseline ActiveComp / OpenChecks: check keys of open Compliance POAM source rows."""
        self.a("qry_ComplianceBaseline", '"_CheckKey", each Text.BeforeDelimiter(fxSafeText([FindingKey]), "|") & "|" & fxSafeText([#"Plugin ID"]) & "|" & fxSafeText([#"Control Reference"])',
               'OpenChecks = Table.Buffer(Table.Distinct(Table.SelectColumns(ActiveComp, {"_CheckKey"})))',
               '="Compliance POAM" and fxSafeText(fxRecordFieldOrDefault(_,"Status",""))<>"Closed"')
        return {safe(r.get("FindingKey")).split("|", 1)[0] + "|" + safe(r.get("Plugin ID")) + "|" + safe(r.get("Control Reference"))
                for r in src_rows if safe(r.get("ExpectedRoute")) == "Compliance POAM" and safe(r.get("Status")) != "Closed"}

    def resolve_baseline(self, base_rows, manual, open_checks):
        """fxResolveBaselineMatches on the merged Baseline rows (with _BaselineKey and _HasCurrent)."""
        self.a("fxResolveBaselineMatches", 'CK3 = (s as text) as text => Text.Combine(List.FirstN(Text.Split(s, "|") & {"", "", ""}, 3), "|")',
               'if List.Count(segs) < 3 then "" else Text.Combine({segs{0}, segs{1}, if segs{2} <> segs{1} then segs{2} else ""}, "|")',
               'JoinKind.LeftAnti', 'Cur = Table.SelectRows(Current, each [_HasCurrent] = true)',
               'Text.BeforeDelimiter(fxSafeText([FindingKey]), "|") & "|" & fxSafeText([#"Plugin ID"]) & "|" & fxSafeText([#"Control Reference"])',
               'each if List.Count([T]) = 1 then "A" else "C"')
        slim = [(r["_BaselineKey"], safe(r.get("FindingKey")).split("|", 1)[0] + "|" + safe(r.get("Plugin ID")) + "|" + safe(r.get("Control Reference")))
                for r in base_rows if r.get("_HasCurrent") is True]
        decided = []
        for m in manual:
            pid = ascii_upper(safe(m.get("POAM ID")))
            sid_s = safe(m.get("StableIdentity"))
            k = safe(m.get("POAMRowKey")) or safe(m.get("ManualStateKey"))
            if not (pid or sid_s or k):
                continue
            if sid_s:
                ck = "|".join((sid_s.split("|") + ["", "", ""])[:3])
            elif k:
                segs = k.split("|")
                ck = "" if len(segs) < 3 else "|".join([segs[0], segs[1], segs[2] if segs[2] != segs[1] else ""])
            else:
                ck = ""
            if ck == "" or ck in open_checks:
                continue
            t = []
            for bk, c in slim:
                if c == ck and bk not in t:
                    t.append(bk)
            if t:
                decided.append({"_MSRow": m["_MSRow"], "_MSFp": m["_MSFp"], "_State": m, "K": "A" if len(t) == 1 else "C", "T": t})
        return self.collect(decided)

    def baseline_closure(self, base_rows, matches, run_date, parse_date):
        """fxBaselineClosure (+ fxClosureReasons)."""
        self.a("fxBaselineClosure", 'Text.StartsWith(fxAsciiUpper(fxSafeText(Record.FieldOrDefault([_M], "Status", ""))), "CLOSED")',
               'if [_Closed] and fxSafeText(Record.FieldOrDefault([_M], "Admin Comments/Evidence", "")) <> "" then Record.FieldOrDefault([_M], "Admin Comments/Evidence", "") else [#"Admin Comments/Evidence"]',
               'fxClosureReasons(true, Record.FieldOrDefault([_M], "Justification", null), [_Admin], Record.FieldOrDefault([_M], "ClosureDate", null), runDate)',
               'if List.IsEmpty(reasons) then "Closure verified" else "Rejected: " & Text.Combine(reasons, "; ")')
        self.a("fxClosureReasons", 'just = if isCompliance then fxAsciiUpper(fxSafeText(justification)) else ""',
               'if isCompliance and (just = "" or just = "PASSED") then "Justification missing or PASSED" else ""',
               'if a = "" then "Admin Comments/Evidence missing" else ""',
               'if cdText = "" then "ClosureDate missing" else if cd = null then "ClosureDate is not a date" else if cd > runDate then "ClosureDate is in the future" else ""')
        out = []
        for r in base_rows:
            r = dict(r)
            mt = matches.get(r["_BaselineKey"]) if matches else None
            st = mt["Chosen"] if mt else None
            closed = st is not None and ascii_upper(safe(st.get("Status"))).startswith("CLOSED")
            if closed and safe(st.get("Admin Comments/Evidence")) != "":
                r["Admin Comments/Evidence"] = st.get("Admin Comments/Evidence")
            check = ""
            if closed:
                just = ascii_upper(safe(st.get("Justification")))
                cd_text = safe(st.get("ClosureDate"))
                cd = None if cd_text == "" else parse_date(st.get("ClosureDate"))
                reasons = [x for x in ["Justification missing or PASSED" if just in ("", "PASSED") else "",
                                       "Admin Comments/Evidence missing" if safe(r.get("Admin Comments/Evidence")) == "" else "",
                                       "ClosureDate missing" if cd_text == "" else "ClosureDate is not a date" if cd is None
                                       else "ClosureDate is in the future" if cd > run_date else ""] if x]
                check = "Closure verified" if not reasons else "Rejected: " + "; ".join(reasons)
            r["ClosureCheck"] = check
            r["ManualStateRow"] = mt["ManualStateRow"] if mt else None
            r["ManualStateLink"] = mt["ManualStateLink"] if mt else None
            r["ManualStateNotes"] = mt["ManualStateNotes"] if mt else None
            out.append(r)
        return out
