#!/usr/bin/env python3

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
RESULTS_DIR = BASE / "results"
HW_PRICE = {1: 2300, 2: 3100, 3: 3900}


def main() -> int:
    passed: list[tuple[int, int]] = []
    for cfg, price in sorted(HW_PRICE.items()):
        path = RESULTS_DIR / f"load-config-{cfg}-metrics.json"
        if not path.exists():
            continue
        if json.loads(path.read_text(encoding="utf-8")).get("sla_pass"):
            passed.append((price, cfg))

    if passed:
        print(min(passed)[1])
        return 0

    best_cfg, best_rt = None, float("inf")
    for cfg in HW_PRICE:
        path = RESULTS_DIR / f"load-config-{cfg}-metrics.json"
        if not path.exists():
            continue
        rt = json.loads(path.read_text(encoding="utf-8")).get("max_rt_ms")
        if rt is not None and rt < best_rt:
            best_rt, best_cfg = rt, cfg

    if best_cfg is not None:
        print(f"SLA никто не прошёл, берём config={best_cfg} (мин. RT)", file=sys.stderr)
        print(best_cfg)
        return 0

    print("1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
