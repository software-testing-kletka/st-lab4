from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
USER_PROPS = PROJECT_ROOT / "jmeter" / "user.properties"


def load_props(path: Path = USER_PROPS) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        out[key.strip()] = value.strip()
    return out


def load_run(path: Path) -> pd.DataFrame:
    run = pd.read_csv(path)
    run["timeStamp"] = pd.to_datetime(run["timeStamp"], unit="ms")
    run["elapsed"] = pd.to_numeric(run["elapsed"], errors="coerce")
    run["responseCode"] = run["responseCode"].astype(str)
    run["success"] = run["success"].map(
        lambda v: str(v).lower() in ("true", "1", "yes")
    )
    run["allThreads"] = pd.to_numeric(run.get("allThreads", 1), errors="coerce").fillna(1)
    return run


def is_2xx(code: str) -> bool:
    return code.isdigit() and code.startswith("2")


def summarize_run(run: pd.DataFrame, sla_ms: float | None = None) -> dict[str, Any]:
    n = len(run)
    ok_mask = run["responseCode"].apply(is_2xx)
    ok = run[ok_mask]

    stats: dict[str, Any] = {
        "samples": n,
        "response_codes": run["responseCode"].value_counts().to_dict(),
        "error_pct": round((~ok_mask).sum() / n * 100, 2) if n else 0.0,
        "assert_fail_pct": round((~run["success"]).sum() / n * 100, 2) if n else 0.0,
    }

    if len(ok):
        stats.update(
            {
                "max_rt_ms": float(ok["elapsed"].max()),
                "avg_rt_ms": round(float(ok["elapsed"].mean()), 2),
                "min_rt_ms": float(ok["elapsed"].min()),
                "p95_rt_ms": round(float(ok["elapsed"].quantile(0.95)), 2),
            }
        )
        if sla_ms is not None:
            stats["sla_ms"] = sla_ms
            stats["sla_pass"] = stats["max_rt_ms"] <= sla_ms
            stats["over_sla_count"] = int((ok["elapsed"] > sla_ms).sum())
    else:
        stats["max_rt_ms"] = None
        stats["avg_rt_ms"] = None

    stats["503_pct"] = round((run["responseCode"] == "503").sum() / n * 100, 2) if n else 0.0

    span_s = (run["timeStamp"].max() - run["timeStamp"].min()).total_seconds()
    if span_s > 0:
        stats["throughput_rps"] = round(n / span_s, 3)

    return stats


def print_summary(label: str, stats: dict[str, Any]) -> str:
    lines = [f"=== {label} ===", f"запросов: {stats['samples']}"]
    lines.append(f"коды: {stats['response_codes']}")
    if stats.get("max_rt_ms") is not None:
        lines.append(
            f"RT 2xx: min={stats['min_rt_ms']:.0f} avg={stats['avg_rt_ms']:.0f} "
            f"p95={stats['p95_rt_ms']:.0f} max={stats['max_rt_ms']:.0f} ms"
        )
    if "sla_ms" in stats:
        mark = "OK" if stats.get("sla_pass") else "FAIL"
        lines.append(
            f"SLA {stats['sla_ms']:.0f} ms: {mark} "
            f"({stats.get('over_sla_count', 0)} медленнее)"
        )
    lines.append(f"assert fail: {stats['assert_fail_pct']}%")
    if "throughput_rps" in stats:
        lines.append(f"~{stats['throughput_rps']} req/s")
    return "\n".join(lines)
