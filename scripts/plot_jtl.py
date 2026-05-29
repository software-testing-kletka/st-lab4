#!/usr/bin/env python3

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from jtl_utils import is_2xx, load_props, load_run, print_summary, summarize_run

BASE = Path(__file__).resolve().parents[1]


def chart_latency(run: pd.DataFrame, sla_ms: float | None, out: Path, title: str) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    t0 = run["timeStamp"].min()

    for name, chunk in run.groupby("label"):
        ax.scatter(
            (chunk["timeStamp"] - t0).dt.total_seconds(),
            chunk["elapsed"],
            label=name,
            alpha=0.8,
            s=50,
        )

    if sla_ms is not None:
        ax.axhline(sla_ms, color="red", linestyle="--", label=f"SLA {sla_ms:.0f} ms")

    ax.set_xlabel("t, с")
    ax.set_ylabel("elapsed, ms")
    ax.set_title(title)
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def chart_codes(run: pd.DataFrame, out: Path, title: str) -> None:
    counts = run["responseCode"].value_counts()
    labels = [str(c)[:17] + "..." if len(str(c)) > 20 else str(c) for c in counts.index]

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(range(len(counts)), counts.values, color="steelblue", edgecolor="navy")
    ax.set_xticks(range(len(counts)))
    ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("шт.")
    ax.set_title(title)
    for bar, n in zip(bars, counts.values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), str(n), ha="center", va="bottom", fontsize=9)
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def chart_threads(run: pd.DataFrame, sla_ms: float | None, out: Path, title: str) -> None:
    if run["allThreads"].nunique() <= 1:
        return

    fig, ax1 = plt.subplots(figsize=(10, 5))
    t0 = run["timeStamp"].min()
    sec = (run["timeStamp"] - t0).dt.total_seconds()

    ax1.plot(sec, run["allThreads"], color="green", marker="o", label="threads")
    ax1.set_xlabel("t, с")
    ax1.set_ylabel("threads", color="green")
    ax1.tick_params(axis="y", labelcolor="green")

    ax2 = ax1.twinx()
    ok = run[run["responseCode"].apply(is_2xx)]
    ax2.scatter(sec.loc[ok.index], ok["elapsed"], color="blue", alpha=0.7, label="elapsed 2xx")
    if sla_ms is not None:
        ax2.axhline(sla_ms, color="red", linestyle="--", label=f"SLA {sla_ms:.0f} ms")
    ax2.set_ylabel("ms", color="blue")
    ax2.tick_params(axis="y", labelcolor="blue")

    ax1.set_title(title)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8)
    ax1.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def main() -> int:
    p = argparse.ArgumentParser(description="графики по JTL")
    p.add_argument("jtl", type=Path)
    p.add_argument("-o", "--prefix", type=Path, default=None)
    p.add_argument("--sla", type=float, default=None)
    args = p.parse_args()

    if not args.jtl.exists():
        print(f"нет файла: {args.jtl}", file=sys.stderr)
        return 1

    props = load_props()
    sla = args.sla or (float(props["sla_ms"]) if "sla_ms" in props else None)

    run = load_run(args.jtl)
    print(print_summary(args.jtl.stem, summarize_run(run, sla_ms=sla)))
    print()

    prefix = args.prefix or (BASE / "graphs" / args.jtl.stem)
    prefix.parent.mkdir(parents=True, exist_ok=True)

    title = args.jtl.name
    files = [
        Path(f"{prefix}-response-time.png"),
        Path(f"{prefix}-response-codes.png"),
        Path(f"{prefix}-threads-rt.png"),
    ]
    chart_latency(run, sla, files[0], title)
    chart_codes(run, files[1], title)
    chart_threads(run, sla, files[2], title)

    for f in files:
        if f.exists():
            print(f)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
