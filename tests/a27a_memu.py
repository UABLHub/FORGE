"""a27a: an emulated-M port of the generated Power Query functions (anchor-checked against the M text).

Written from the M, not from the Python lane: Text.ToBinary/.NET UTF-16 semantics, NestedJoin order,
List.Distinct, Comparer.Ordinal. Tests compare it with the Python lane; neither copies the other.
Not collected by pytest (no test_ prefix).
"""
import math
import base64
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
        self.old_norm_output = norm_output  # Compatibility argument; A28 evidence port below is independent.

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

    def digest(self, text):
        self.a("fxA28Digest", "Text.ToBinary(value, TextEncoding.Unicode, false)",
               "mods = {1099511627689,1099511627609,1099511627581}, bases = {8191,8179,8167}",
               'Number.Mod(a * bases{i} + b, mods{i})', 'Number.ToText(List.Count(bytes), "0", "en-US")')
        b = dotnet_unicode_bytes(text)
        hs = []
        for base, mod in [(8191, 1099511627689), (8179, 1099511627609), (8167, 1099511627581)]:
            h = 0.0
            for val in b:
                mid = h * base + val
                assert mid < 2**53
                h = math.fmod(mid, mod)
            hs.append(f"{int(h):010X}")
        return f"{len(b)}:" + "".join(hs)

    def component(self, value, limit=1024, evidence=False):
        self.a("fxA28Component", 'n = Text.Length(t)', 'if n > limit then "~A28~H" & fxA28Digest(t)',
               'Text.Contains(t, "|") or Text.StartsWith(t, "~A28~") or Text.StartsWith(t, "NOREF:") or (evidence and n >= 498)',
               'Binary.ToText(Text.ToBinary(t, TextEncoding.Utf8, false), BinaryEncoding.Base64)')
        t = safe(value)
        if len(units(t)) > limit:
            return "~A28~H" + self.digest(t)
        if "|" in t or t.startswith(("~A28~", "NOREF:")) or (evidence and len(units(t)) >= 498):
            return "~A28~B" + base64.b64encode(t.encode("utf-8")).decode("ascii")
        return t

    def uncomponent(self, value):
        self.a("fxA28Uncomponent", 'Text.StartsWith(value,"~A28~B")',
               'Binary.FromText(Text.Middle(value,6),BinaryEncoding.Base64)', 'Text.StartsWith(value,"~A28~H")')
        if value.startswith("~A28~B"):
            try:
                return base64.b64decode(value[6:], validate=True).decode("utf-8")
            except (ValueError, UnicodeError):
                return ""
        return "" if value.startswith("~A28~H") else value

    def norm_output(self, value):
        self.a("fxNormOutput", 'Text.Combine(List.Select(Text.SplitAny(t, ws), each _ <> ""), " ")',
               'fxA28Component(fxAsciiUpper(collapsed),4096,true)')
        return self.component(ascii_upper(" ".join(safe(value).split())), 4096, True)

    def fk_parts(self, key):
        self.a("fxA28FKParts", 'if Text.StartsWith(key,"FK2:") then Text.Middle(key,4) else key')
        return (key[4:] if key.startswith("FK2:") else key).split("|")

    def poam_parts(self, key):
        self.a("fxA28POAMParts", 'if Text.StartsWith(key,"PK2:") then Text.Middle(key,4) else key',
               'Text.PositionOf(k,"|POAM|",Occurrence.Last)', 'HasEvidence=pos>=0')
        k = key[4:] if key.startswith("PK2:") else key
        f, mid, evidence = k.rpartition("|POAM|")
        return (f, evidence, True) if mid else (k, "", False)

    def sid_parts(self, sid):
        self.a("fxA28SIDParts", 'if Text.StartsWith(sid,"SI2:") then Text.Middle(sid,4) else sid')
        return (sid[4:] if sid.startswith("SI2:") else sid).split("|")

    def identity(self, family, plugin, control, ev, title_component):
        self.a("fxA28Identity", 'if raw="" then "NOREF:" & titleComponent else fxA28Component(raw,1024,false)',
               'version = raw="" or Text.StartsWith(p,"~A28~")',
               'Text.Combine({family,p,c,ev},"|")')
        plugin = safe(plugin)
        p = self.component(plugin) if plugin else "NOREF:" + title_component
        c = self.component(control)
        version = not plugin or any(x.startswith("~A28~") for x in (p,c,ev))
        return ("SI2:" if version else "") + "|".join((family,p,c,ev))

    def legacy_ambiguous(self, key, sid):
        self.a("fxA28LegacyAmbiguous", 'sid<>"" and not Text.StartsWith(sid,"SI2:") and',
               'List.Count(s)<>4 or Text.StartsWith(s{1},"NOREF:") or List.AnyTrue(List.Transform(s,each Text.StartsWith(_,"~A28~"))) or Text.Length(List.Last(s))>=498',
               'not Text.StartsWith(key,"PK2:") and not Text.StartsWith(key,"FK2:")',
               'List.Count(Text.Split(k[FK],"|"))<>5 or Text.Contains(k[Ev],"|") or List.AnyTrue(List.Transform(Text.Split(k[FK],"|") & {k[Ev]},each Text.StartsWith(_,"~A28~"))) or Text.Length(k[Ev])>=498')
        s = sid.split("|")
        if sid and not sid.startswith("SI2:") and (len(s) != 4 or s[1].startswith("NOREF:") or any(x.startswith("~A28~") for x in s) or len(units(s[-1])) >= 498):
            return True
        f, ev, _ = self.poam_parts(key)
        return bool(key and not key.startswith(("PK2:", "FK2:"))
                    and (len(f.split("|")) != 5 or "|" in ev or any(x.startswith("~A28~") for x in f.split("|")+[ev]) or len(units(ev)) >= 498))

    def key_identity(self, key, use_control):
        self.a("fxA28KeyIdentity", 'not kp[HasEvidence] or fxA28LegacyAmbiguous(key,"") or List.Count(p)<>5',
               'slot=if plug="" then "NOREF:"&p{4} else plug',
               'version=plug="" or List.AnyTrue(List.Transform({plug,ctl,ev},each Text.StartsWith(_,"~A28~")))')
        f, ev, has = self.poam_parts(key)
        p = self.fk_parts(f)
        if not has or self.legacy_ambiguous(key, "") or len(p) != 5:
            return ""
        plug, ctl = p[1], p[2] if use_control and p[2] != p[1] else ""
        slot = plug or "NOREF:" + p[4]
        version = not plug or any(x.startswith("~A28~") for x in (plug,ctl,ev))
        return ("SI2:" if version else "") + "|".join((p[0],slot,ctl,ev))

    def explicit_key_claim(self, key, sid):
        self.a("fxA28ExplicitKeyClaim", 'p{0}="Compliance" and sp{0}="Compliance"',
               'p{1}=p{2} and p{1}=sp{1} and p{1}=sp{2}',
               'ck=if sameControl then Text.Combine(List.FirstN(sp,3),"|")',
               'implied=fxA28KeyIdentity(k,List.Count(p)>0 and p{0}="Compliance")',
               'Text.Combine({ip{0},ip{1},sp{2},ip{3}},"|")')
        p = self.fk_parts(self.poam_parts(key)[0])
        sp = self.sid_parts(sid)
        same_control = len(p) == 5 and len(sp) == 4 and p[0] == sp[0] == "Compliance" and bool(p[1]) and p[1] == p[2] == sp[1] == sp[2]
        ck = ""
        if same_control:
            ck = "|".join(sp[:3])
        elif len(p) >= 3:
            ck = "|".join([p[0], p[1], p[2] if p[2] != p[1] else ""])
        old = self.key_identity(key, bool(p and p[0] == "Compliance"))
        if old and same_control:
            ip = self.sid_parts(old)
            old = ("SI2:" if old.startswith("SI2:") else "") + "|".join((ip[0], ip[1], sp[2], ip[3]))
        return ck, old

    def manual_key_conflict(self, key, sid):
        self.a("fxA28ManualKeyConflict", 'fxA28ExplicitKeyClaim(k,sid)[OldIdentity]',
               'fxA28LegacyAmbiguous(k,sid) or (sid<>"" and old<>"" and sid<>old)')
        _, old = self.explicit_key_claim(key, sid)
        return self.legacy_ambiguous(key, sid) or bool(sid and old and sid != old)

    def check_key(self, row):
        self.a("fxA28CK", 'Text.Combine({family,fxA28Component(plugin,1024,false),fxA28Component(control,1024,false)}')
        return "|".join((self.fk_parts(safe(row.get("FindingKey")))[0],
                         self.component(row.get("Plugin ID")), self.component(row.get("Control Reference"))))

    def assign_ids(self, rows, prefix, use_control, dup_flag):
        self.a("fxAssignPOAMIds",
               'kp=fxA28POAMParts(fxSafeText([POAMRowKey])), ev=if kp[HasEvidence] then kp[Ev] else fxNormOutput([#"Plugin Output"])',
               'prefix & "-" & fxPOAMIdRef(if useControl and fxSafeText([#"Control Reference"]) <> "" then [#"Control Reference"] else [#"Plugin ID"]) & "-" & fxPOAMIdCode([StableIdentity])',
               "Hashed = Table.Buffer(WithId)", 'Table.Group(Hashed, {"POAM ID"}', "each [_IdN] > 1",
               'if fxSafeText([Flags]) = "" then "' + dup_flag + '" else fxSafeText([Flags]) & "; ' + dup_flag + '"')
        out = []
        for r in rows:
            r = dict(r)
            fk, p = safe(r.get("FindingKey")), safe(r.get("Plugin ID"))
            parts = self.fk_parts(fk)
            _, ev, has = self.poam_parts(safe(r.get("POAMRowKey")))
            r["StableIdentity"] = self.identity(parts[0], p, r.get("Control Reference") if use_control else "",
                                                ev if has else self.norm_output(r.get("Plugin Output")), parts[4] if len(parts)>4 else "")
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
               'KeyIdentity = (k as text) as text => fxA28KeyIdentity(k,useControl)',
               'SidRef = (s as text) as text => let segs=fxA28SIDParts(s)',
               'KeyRef = (k as text) as text => let segs=fxA28FKParts(fxA28POAMParts(k)[FK])',
               'Active = Table.SelectRows(M4, each [_pid] <> "" or [_sidS] <> "" or [_key] <> "")',
               'M6 = Table.AddColumn(M5, "_modern", each [_sidS] <> "" or Text.StartsWith([_pid], "VUL-") or Text.StartsWith([_pid], "COMP-") or Text.StartsWith([_pid], "APP-"), type logical)',
               'if [_modern] or [_key] = "" or fk = "" or List.IsEmpty([_hs]) then "" else fk & Sep & Text.Combine([_hs], ";")',
               'r1 = if [_sid] <> "" then SidRef([_sid]) else "", r2 = if r1 <> "" then r1 else if [_key] <> "" then KeyRef([_key]) else "" in if r2 <> "" then r2 else IdRef([_pid])',
               'if sid <> "" and List.Count(sSid) > 1 then [K = "C", T = List.Distinct(sSid & sId & sKey)]',
               'others = List.RemoveItems(List.Distinct(sId & sKey), {t})',
               'else if sid <> "" and not List.IsEmpty(sId) then [K = "C", T = List.Distinct(sId & sKey)]',
               'else if sid <> "" and r[_sidS] <> "" and not List.IsEmpty(sKey) then [K = "C", T = sKey]',
               '(if List.IsEmpty(sKey) then [K = "M", T = sId]',
               'else if List.Count(sId) = 1 and sKey = sId then [K = "A", T = sId]',
               'else if hasExact then (if List.Count(sKey) = 1 then [K = "A", T = sKey] else [K = "C", T = sKey])',
               'else if not List.IsEmpty(sLeg) then (if List.Count(sLeg) = 1 then [K = "L", T = sLeg] else [K = "C", T = sLeg])',
               'd1 = if (d0[K] = "A" or d0[K] = "L") and List.Contains(DupPks, d0[T]{0}) then [K = "C", T = d0[T]] else d0',
               'each List.IsEmpty(r[_hs]) or List.ContainsAny([_hosts], r[_hs])',
               'if fxA28ManualKeyConflict(r[_key],r[_sidS]) and (d1[K]="A" or d1[K]="L") then [K="C",T=d1[T]] else if d1[K] = "" and not List.IsEmpty(seen) then [K = if fxA28ManualKeyConflict(r[_key],r[_sidS]) then "C" else "S", T = seen] else d1')
        use_control = kind == "COMP"
        sep = "\x1f"

        def seg(l, i):
            return l[i] if len(l) > i else ""

        def key_identity(k):
            return self.key_identity(k, use_control)

        def sid_ref(s):
            segs = self.sid_parts(s)
            plug, ctl = seg(segs, 1), seg(segs, 2)
            return self.ref_of(self.uncomponent(ctl if use_control and ctl else plug))

        def key_ref(k):
            segs = self.fk_parts(self.poam_parts(k)[0])
            plug, ref = seg(segs,1), seg(segs,2)
            ctl = ref if ref != plug else ""
            return self.ref_of(self.uncomponent(ctl if use_control and ctl else plug))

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
            k = safe(m.get("POAMRowKey")) or safe(m.get("ManualStateKey")) or safe(m.get("FindingKey"))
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
                d = ("C", list(dict.fromkeys(s_sid + s_id + s_key)))
            elif sid and len(s_sid) == 1:
                t = s_sid[0]
                others = [x for x in pk([{"_pk": x} for x in s_id + s_key]) if x != t]
                d = ("A", [t]) if not others else ("C", [t] + others)
            elif sid and s_id:
                d = ("C", list(dict.fromkeys(s_id + s_key)))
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
            ambiguous = self.manual_key_conflict(k, sid_s)
            if d[0] in ("A", "L") and ambiguous:
                d = ("C", d[1])
            if d[0] == "" and ref != "":
                seen = pk([s for s in join("_refT", ref, [s for s in slim if s["_refT"] != ""])
                           if not hs or set(s["_hosts"]) & set(hs)])
                if seen:
                    d = ("C" if ambiguous else "S", seen)
            decided.append({"_MSRow": m["_MSRow"], "_MSFp": m["_MSFp"], "_State": m, "K": d[0], "T": d[1]})
        return decided

    def collect(self, by_route):
        """fxA28ResolveGlobalClaims and fxManualDecisionsToTargets.
        
        Model M's expanded decision table, row/target Group and NestedJoin
        operations independently of the production Python resolver.
        """
        self.a("fxA28ResolveGlobalClaims", 'Tag("VUL", fxResolveManualMatches(Targets[VUL], Manual, "VUL"))',
               'Tag("COMP", fxResolveManualMatches(Targets[COMP], Manual, "COMP"))',
               'Tag("APP", fxResolveManualMatches(Targets[APP], Manual, "APP"))',
               'Tag("BASE", fxResolveBaselineMatches(Targets[BASE], Manual, Targets[OpenChecks]))')
        self.a("fxManualDecisionsToTargets", 'each [K] <> "" and [T] <> null',
               'List.Contains({"A","L","C","M"}, [K])',
               'RowStats = Table.Group(Action, {"_MSRow"}',
               'Table.RowCount(Table.Distinct(Table.SelectColumns(_, {"Route","T"}))) > 1',
               'TargetStats = Table.Group(Action, {"Route","T"}',
               'List.Count(List.Distinct([_MSRow])) > 1',
               'List.ContainsAny([K], {"C","M"})', 'then "C" else [K]', '[_MSFp] & "|" & [K2]',
               'Table.Distinct(Table.SelectColumns(_, {"_MSRow","_MSFp","K2"}))',
               '{{"_MSRow",Order.Ascending},{"K2",Order.Ascending}}',
               'Table.NestedJoin(Keys, {"Route","T"}, AppliedOut, {"Route","T"}')
        rows = [dict(d, Route=route, T=t) for route, decided in by_route.items()
                for d in decided if d["K"] != "" for t in d["T"] if t is not None]
        actions = [r for r in rows if r["K"] in ("A", "L", "C", "M")]

        def groups(data, fields):
            grouped = defaultdict(list)
            for r in data:
                grouped[tuple(r[f] for f in fields)].append(r)
            return grouped

        row_stats = {key: any(x["K"] in ("C", "M") for x in g)
                     or len(groups(g, ("Route", "T"))) > 1
                     for key, g in groups(actions, ("_MSRow",)).items()}
        target_stats = {key: any(x["K"] in ("C", "M") for x in g)
                        or len(groups(g, ("_MSRow",))) > 1
                        for key, g in groups(actions, ("Route", "T")).items()}
        for r in rows:
            veto = row_stats.get((r["_MSRow"],), False) or target_stats.get((r["Route"], r["T"]), False)
            r["K2"] = "C" if veto and r["K"] in ("A", "L") else r["K"]
        applied = groups([r for r in rows if r["K2"] in ("A", "L")], ("Route", "T"))
        notes = groups([r for r in rows if r["K2"] in ("C", "M", "S")], ("Route", "T"))
        out = {route: {} for route in by_route}
        for route, target in dict.fromkeys([*applied, *notes]):
            picked = applied.get((route, target), [])
            assert len(picked) <= 1
            p = picked[0] if picked else None
            tokens = sorted({(r["_MSRow"], r["_MSFp"], r["K2"]) for r in notes.get((route, target), [])},
                            key=lambda x: (x[0], x[2]))
            out[route][target] = {
                "ManualStateRow": p["_MSRow"] if p else None,
                "ManualStateLink": p["_MSFp"] + "|" + p["K2"] if p else None,
                "Chosen": p["_State"] if p else None,
                "ManualStateNotes": (";" + ";".join(f"{a}|{b}|{c}" for a,b,c in tokens) + ";") if tokens else "",
            }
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
        self.a("fxA28BaselineTargets", '"_CheckKey", each fxA28CK(fxA28Family(fxSafeText([FindingKey])),[#"Plugin ID"],[#"Control Reference"])',
               'OpenChecks = Table.Buffer(Table.Distinct(Table.SelectColumns(ActiveComp, {"_CheckKey"})))',
               '="Compliance POAM" and fxSafeText(fxRecordFieldOrDefault(_,"Status",""))<>"Closed"')
        return {self.check_key(r)
                for r in src_rows if safe(r.get("ExpectedRoute")) == "Compliance POAM" and safe(r.get("Status")) != "Closed"}

    def resolve_baseline(self, base_rows, manual, open_checks):
        """fxResolveBaselineMatches: independently join both check keys to eligible current rows."""
        self.a("fxResolveBaselineMatches", 'CK3 = (s as text) as text => Text.Combine(List.FirstN(fxA28SIDParts(s) & {"","",""},3),"|")',
               'KeyCK = (k as text,s as text) as text => fxA28ExplicitKeyClaim(k,s)[CK]',
               'JoinKind.LeftAnti', 'Cur = Table.SelectRows(Current, each [_HasCurrent] = true)',
               'fxA28CK(fxA28Family(fxSafeText([FindingKey])),[#"Plugin ID"],[#"Control Reference"])',
               'Table.NestedJoin(Candidates, {"_ckSid"}, Slim, {"_ckT"}, "_BySid", JoinKind.LeftOuter)',
               'Table.NestedJoin(J1, {"_ckKey"}, Slim, {"_ckT"}, "_ByKey", JoinKind.LeftOuter)',
               'List.Count([T]) = 1 and ([_ckSid] = "" or [_ckKey] = "" or [_ckSid] = [_ckKey]) and not fxA28ManualKeyConflict([_key],[_sidS])')
        slim = [(r["_BaselineKey"], self.check_key(r))
                for r in base_rows if r.get("_HasCurrent") is True and self.check_key(r) not in open_checks]
        decided = []
        for m in manual:
            pid = ascii_upper(safe(m.get("POAM ID")))
            sid_s = safe(m.get("StableIdentity"))
            k = safe(m.get("POAMRowKey")) or safe(m.get("ManualStateKey")) or safe(m.get("FindingKey"))
            if not (pid or sid_s or k):
                continue
            sid_ck = "|".join((self.sid_parts(sid_s) + ["", "", ""])[:3]) if sid_s else ""
            key_ck, _ = self.explicit_key_claim(k, sid_s) if k else ("", "")
            by_sid = [bk for bk, c in slim if sid_ck and c == sid_ck]
            by_key = [bk for bk, c in slim if key_ck and c == key_ck]
            targets = list(dict.fromkeys(by_sid + by_key))
            if targets:
                agree = sid_ck == key_ck or not sid_ck or not key_ck
                mark = "A" if len(targets) == 1 and agree and not self.manual_key_conflict(k, sid_s) else "C"
                decided.append({"_MSRow": m["_MSRow"], "_MSFp": m["_MSFp"], "_State": m, "K": mark, "T": targets})
        return decided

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
