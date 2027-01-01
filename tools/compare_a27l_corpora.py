#!/usr/bin/env python3
"""Exact, same-date Python-lane A/B cell comparison for synthetic fixtures.

Use with A27J and A27L generators from separate clean checkouts, e.g.
    python tools/compare_a27l_corpora.py --base /path/to/A27J/src/forge_lite.py \
      --candidate src/forge_lite.py --fixture testdata/FORGE_PROD_MIRROR_Run01.zip \
      --fixture testdata/FORGE_A25_EDGE/inputs \
      --fixture testdata/FORGE_A27J_MULTILINE_Run01.zip

This tool does NOT evaluate M, test Power Query privacy, certify Excel, or benchmark
native refresh; it compares Python results before workbook creation including every
normalized cell and all output rows. Only synthetic fixture input is intended.
"""
import argparse
import collections
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
import zipfile


class _DateMeta(type):
    def __instancecheck__(cls, obj):
        return isinstance(obj, datetime.date)


class _DatetimeMeta(type):
    def __instancecheck__(cls, obj):
        return isinstance(obj, datetime.datetime)


def load_module(path, name, run_date):
    spec = importlib.util.spec_from_file_location(name, path.resolve())
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)

    class Date(datetime.date, metaclass=_DateMeta):
        @classmethod
        def today(cls):
            return cls(run_date.year, run_date.month, run_date.day)

    class Datetime(datetime.datetime, metaclass=_DatetimeMeta):
        @classmethod
        def now(cls, tz=None):
            return cls(run_date.year, run_date.month, run_date.day, 12, 0, tzinfo=tz)

        @classmethod
        def today(cls):
            return cls.now()

    # Freeze LastModified, SLA, FirstObserved handling and lifecycle dates;
    # do not change stdlib datetime globals shared by other modules.
    module.dt = SimpleNamespace(date=Date, datetime=Datetime, timedelta=datetime.timedelta)
    return module


def json_value(x):
    if isinstance(x, (datetime.date, datetime.datetime)):
        return x.isoformat()
    if isinstance(x, set):
        return sorted(x, key=str)
    raise TypeError(type(x).__name__)


def encode(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, default=json_value, separators=(",", ":")).encode("utf-8")


def digest(x):
    return hashlib.sha256(encode(x)).hexdigest()


def run(mod, input_dir, run_date):
    start = time.perf_counter()
    raw, _ = mod.load_source_rows(input_dir)
    loaded = time.perf_counter()
    norm = mod.normalize_rows(raw, {}, {})
    normalized = time.perf_counter()
    data, _ = mod.build_lifecycle_tables(norm, [], [], run_date=run_date)
    finish = time.perf_counter()
    tables = {"Raw Source": raw, "Normalized Source": norm, **data}
    return tables, {
        "load_s": round(loaded - start, 3),
        "normalize_s": round(normalized - loaded, 3),
        "group_s": round(finish - normalized, 3),
    }


def exact_diff(left, right):
    fields = collections.Counter()
    examples = []
    missing = object()
    for ix, (a, b) in enumerate(zip(left, right), 1):
        names = sorted(set(a) | set(b), key=str)
        for key in names:
            av, bv = a.get(key, missing), b.get(key, missing)
            same_kind = (type(av) == type(bv) or (isinstance(av, datetime.date) and isinstance(bv, datetime.date)
                         and isinstance(av, datetime.datetime) == isinstance(bv, datetime.datetime)))
            if av == bv and same_kind:
                continue
            # Report counts and hashes, not source evidence text.
            fields[str(key)] += 1
            if len(examples) < 12:
                examples.append({
                    "row": ix, "column": str(key),
                    "base_sha256": "<absent>" if av is missing else digest(av),
                    "candidate_sha256": "<absent>" if bv is missing else digest(bv),
                })
    return {
        "base_rows": len(left), "candidate_rows": len(right),
        "cell_differences_on_paired_rows": sum(fields.values()),
        "different_columns": dict(fields), "examples": examples,
        "base_sha256": digest(left), "candidate_sha256": digest(right),
        "exact": len(left) == len(right) and not fields,
    }


def resolve_fixture(path, extraction):
    if path.is_dir():
        return path.resolve()
    # Defensive extraction: fixture ZIP may never escape its temporary root.
    with zipfile.ZipFile(path) as z:
        for entry in z.infolist():
            target = (extraction / entry.filename).resolve()
            if not target.is_relative_to(extraction.resolve()):
                raise ValueError(f"unsafe ZIP member: {entry.filename!r}")
        z.extractall(extraction)
    children = list(extraction.iterdir())
    return children[0] if len(children) == 1 and children[0].is_dir() else extraction


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, action="append", required=True)
    parser.add_argument("--run-date", type=datetime.date.fromisoformat, default=datetime.date(2026, 12, 31))
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    base = load_module(args.base, "a27l_base", args.run_date)
    candidate = load_module(args.candidate, "a27l_candidate", args.run_date)
    reports = []
    with tempfile.TemporaryDirectory(prefix="forge-a27l-") as td:
        for i, fixture in enumerate(args.fixture):
            input_dir = resolve_fixture(fixture, Path(td) / f"fixture_{i}")
            before, t0 = run(base, input_dir, args.run_date)
            after, t1 = run(candidate, input_dir, args.run_date)
            names = sorted(set(before) | set(after))
            tables = {name: exact_diff(before.get(name, []), after.get(name, [])) for name in names}
            reports.append({
                "fixture": fixture.name,
                "base_python_timing": t0, "candidate_python_timing": t1,
                "tables": tables,
                "exact": set(before) == set(after) and all(t["exact"] for t in tables.values()),
            })
            del before, after
            print(f"{fixture.name}: {'EXACT' if reports[-1]['exact'] else 'DIFFERENT'}", flush=True)
            for name, t in tables.items():
                print(f"  {name}: {t['base_rows']:,}/{t['candidate_rows']:,} rows; "
                      f"{t['cell_differences_on_paired_rows']:,} mismatched paired cells; {t['different_columns']}",
                      flush=True)
            print(f"  Python seconds only: base {t0}, candidate {t1}", flush=True)
    report = {"run_date": args.run_date.isoformat(),
              "base_version": base.VERSION, "candidate_version": candidate.VERSION, "corpora": reports}
    if args.report:
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if all(r["exact"] for r in reports) else 1


if __name__ == "__main__":
    sys.exit(main())
