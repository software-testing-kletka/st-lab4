#!/usr/bin/env python3

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]

MARKERS = {
    "jmeter/load-test.jmx": ["__P(threads,9)", "DurationAssertion", "ConstantTimer", "Lab4 Load Test"],
    "jmeter/stress-test.jmx": ["__P(threads,9)", "Lab4 Stress Test", "ConstantTimer"],
    "jmeter/negative-403.jmx": ["__P(bad_config,99)", "403", "Lab4 Negative 403"],
}


def main() -> int:
    for rel, need in MARKERS.items():
        path = BASE / rel
        ET.parse(path)
        text = path.read_text(encoding="utf-8")
        for token in need:
            if token not in text:
                print(f"fail {rel}: нет {token!r}", file=sys.stderr)
                return 1
        print(f"ok {rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
