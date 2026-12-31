#!/usr/bin/env python3
"""FORGE A27J deterministic synthetic A/B workload. No real scan data.

Generate 10,000 CSV records in a fresh destination, each with 20–60 CRLF
lines inside quoted Plugin Text and commas/quotes (no blank physical lines).
Only RFC 5737 documentation addresses; no real endpoint names.
"""
import argparse
import csv
import hashlib
from pathlib import Path

HEADERS = ("Plugin ID", "Plugin Name", "Severity", "IP Address", "CVE",
           "Synopsis", "Plugin Text", "Solution", "First Discovered", "Last Observed")
NETWORKS = ("192.0.2", "198.51.100", "203.0.113")


def fixture_row(i):
    n = 20 + i % 41
    plugin = 810000 + i % 500
    ip = f"{NETWORKS[(i // 254) % len(NETWORKS)]}.{1 + i % 254}"
    # Same plugin/declared variant has identical evidence independent of host.
    # The header-like continuation is intentionally NOT a record start.
    lines = [f'Synthetic evidence check {plugin}, observed line "{j+1:02d}"' for j in range(n)]
    if n > 25:
        lines[10] = "Plugin ID,Plugin Name,Severity,IP Address,Plugin Text,CVE,Description"
    return (str(plugin), f"Synthetic vulnerability {plugin}", ("Critical","High","Medium","Low")[i % 4],
            ip, f"CVE-2026-{10000+i%500}", f"Synthetic synopsis {plugin}", "\r\n".join(lines),
            "Synthetic test recommendation", "2026-12-01", "2026-12-29")


def generate(dest, rows=10000, files=5):
    dest=Path(dest)
    if rows < 1 or files < 1 or files > rows:
        raise ValueError("Require 1 <= files <= rows")
    dest.mkdir(parents=True,exist_ok=True)
    if any(dest.iterdir()):
        raise ValueError("Destination must be empty; no other CSVs may enter the A/B fixture")
    results=[]
    for f in range(files):
        path=dest/f"synthetic_multiline_{f+1:02d}.csv"
        start,stop=rows*f//files,rows*(f+1)//files
        with path.open("w",newline="",encoding="utf-8") as stream:
            w=csv.writer(stream,lineterminator="\r\n",quoting=csv.QUOTE_MINIMAL)
            w.writerow(HEADERS)
            w.writerows(fixture_row(i) for i in range(start,stop))
        results.append((path.name,stop-start,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest()))
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",type=Path)
    p.add_argument("--rows",type=int,default=10000)
    p.add_argument("--files",type=int,default=5)
    args=p.parse_args()
    for name,rows,size,sha in generate(args.destination,args.rows,args.files):
        print(f"{name} {rows} rows {size} bytes SHA256={sha}")


if __name__=="__main__":
    main()
