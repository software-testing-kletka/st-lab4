#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt

from jtl_utils import load_props

BASE = Path(__file__).resolve().parents[1]
RESULTS_DIR = BASE / "results"
GRAPHS_DIR = BASE / "graphs"


def parse_thread_count(filename: str) -> int | None:
    m = re.search(r"stress-(\d+)threads", filename)
    return int(m.group(1)) if m else None


def collect_points(results_dir: Path) -> list[tuple[int, float]]:
    points: list[tuple[int, float]] = []
    for path in sorted(results_dir.glob("stress-*threads-metrics.json")):
        threads = parse_thread_count(path.stem.replace("-metrics", ""))
        if threads is None:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        max_rt = data.get("max_rt_ms")
        if max_rt is not None:
            points.append((threads, float(max_rt)))
    return sorted(points)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("-o", "--out", type=Path, default=GRAPHS_DIR / "stress-rt-vs-load.png")
    p.add_argument("--sla", type=float, default=None)
    args = p.parse_args()

    props = load_props()
    sla = args.sla or float(props.get("sla_ms", 510))

    points = collect_points(RESULTS_DIR)
    if not points:
        print("нет stress-*-metrics.json, сначала ant stress", file=sys.stderr)
        return 1

    xs = [x for x, _ in points]
    ys = [y for _, y in points]

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(xs, ys, "o-", linewidth=2, markersize=8, label="max RT")
    ax.axhline(sla, color="red", linestyle="--", label=f"SLA {sla:.0f} ms")
    ax.set_xlabel("threads")
    ax.set_ylabel("max RT, ms")
    ax.set_title("стресс-тест")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=150)
    plt.close(fig)
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
