"""Summarise a JMeter CSV results file (.jtl) into a Markdown table.

Usage: python scripts/summarize_results.py results/results.jtl [--max-error-pct 5] [--out summary.md]

Prints per-request statistics (samples, average, median, 90th/95th percentile,
min/max, error %, throughput) and exits with code 1 if the overall error rate
is above the allowed limit, so CI fails when the API is unhealthy.
"""
import argparse
import csv
import statistics
import sys
from collections import defaultdict


def percentile(values, pct):
    if not values:
        return 0
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, round(pct / 100 * len(ordered) + 0.5) - 1))
    return ordered[k]


def row_stats(label, rows):
    elapsed = [int(r["elapsed"]) for r in rows]
    errors = sum(1 for r in rows if r["success"].lower() != "true")
    start = min(int(r["timeStamp"]) for r in rows)
    end = max(int(r["timeStamp"]) + int(r["elapsed"]) for r in rows)
    duration_s = max((end - start) / 1000, 0.001)
    return {
        "label": label,
        "samples": len(rows),
        "avg": round(statistics.mean(elapsed)),
        "median": round(statistics.median(elapsed)),
        "p90": percentile(elapsed, 90),
        "p95": percentile(elapsed, 95),
        "min": min(elapsed),
        "max": max(elapsed),
        "error_pct": round(100 * errors / len(rows), 2),
        "throughput": round(len(rows) / duration_s, 2),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("jtl")
    parser.add_argument("--max-error-pct", type=float, default=5.0)
    parser.add_argument("--out")
    args = parser.parse_args()

    with open(args.jtl, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        print("No samples found in", args.jtl)
        return 1

    by_label = defaultdict(list)
    for r in rows:
        by_label[r["label"]].append(r)

    stats = [row_stats(label, rs) for label, rs in sorted(by_label.items())]
    total = row_stats("TOTAL", rows)

    header = "| Request | Samples | Avg (ms) | Median | 90th pct | 95th pct | Min | Max | Error % | Throughput (req/s) |"
    sep = "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
    lines = ["## JMeter load test summary", "", header, sep]
    for s in stats + [total]:
        name = f"**{s['label']}**" if s["label"] == "TOTAL" else s["label"]
        lines.append(
            f"| {name} | {s['samples']} | {s['avg']} | {s['median']} | {s['p90']} | {s['p95']} | "
            f"{s['min']} | {s['max']} | {s['error_pct']} | {s['throughput']} |"
        )
    passed = total["error_pct"] <= args.max_error_pct
    lines += ["", f"Error-rate threshold: {args.max_error_pct}% → **{'PASS' if passed else 'FAIL'}**"]
    report = "\n".join(lines) + "\n"

    print(report)
    if args.out:
        with open(args.out, "a", encoding="utf-8") as f:
            f.write(report)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
