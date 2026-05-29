#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jtl_utils import load_props, load_run, print_summary, summarize_run

BASE = Path(__file__).resolve().parents[1]


def main() -> int:
    p = argparse.ArgumentParser(description="JTL → консоль + JSON")
    p.add_argument("jtl", nargs="+", type=Path)
    p.add_argument("-o", "--out-dir", type=Path, default=BASE / "results")
    p.add_argument("--sla", type=float, default=None)
    args = p.parse_args()

    props = load_props()
    sla = args.sla or (float(props["sla_ms"]) if "sla_ms" in props else None)

    reports: dict[str, dict] = {}
    for path in args.jtl:
        if not path.exists():
            print(f"нет файла: {path}", file=sys.stderr)
            return 1
        stats = summarize_run(load_run(path), sla_ms=sla)
        name = path.stem
        reports[name] = stats
        print(print_summary(name, stats))
        print()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for name, stats in reports.items():
        out = args.out_dir / f"{name}-metrics.json"
        out.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
        print(out)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
