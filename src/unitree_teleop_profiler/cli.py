"""CLI entrypoint for Unitree Teleop Latency & Sync Profiler."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import List, Optional

from .profiler import build_demo_jsonl, profile_teleop_file, profile_teleop_jsonl_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="unitree-teleop-profile",
        description="Zero-dependency Unitree G1/R1/Go2 teleop latency, frame-drop, skew & 50 Hz compliance profiler.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_prof = sub.add_parser("profile", help="Profile a JSONL or CSV teleop timestamp telemetry file.")
    p_prof.add_argument("--input", "-i", required=True, help="Path to .jsonl or .csv telemetry log.")
    p_prof.add_argument("--target-hz", type=float, default=50.0, help="Target teleop control rate in Hz (default 50.0).")
    p_prof.add_argument("--max-p99-ms", type=float, default=50.0, help="Max allowed E2E p99 latency in ms.")
    p_prof.add_argument("--max-drop-pct", type=float, default=2.0, help="Max allowed frame drop rate percentage.")
    p_prof.add_argument("--max-skew-p95-ms", type=float, default=20.0, help="Max allowed vision-action skew p95 in ms.")
    p_prof.add_argument("--min-compliance-pct", type=float, default=90.0, help="Min control-period compliance percentage.")
    p_prof.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as REJECT.")
    p_prof.add_argument("--format", choices=["text", "json"], default="text")
    p_prof.add_argument("--out", help="Optional output file path.")

    p_demo = sub.add_parser("demo", help="Profile a built-in healthy 10-frame 50 Hz teleop sample.")
    p_demo.add_argument("--format", choices=["text", "json"], default="text")
    p_demo.add_argument("--out", help="Optional output file path.")
    return parser


def _emit(payload: str, out_path: Optional[str]) -> None:
    if out_path:
        dest = Path(out_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "demo":
            report = profile_teleop_jsonl_text(build_demo_jsonl(), source_name="demo_50hz.jsonl")
            strict_fail = False
        else:
            report = profile_teleop_file(
                args.input,
                target_hz=args.target_hz,
                max_p99_ms=args.max_p99_ms,
                max_drop_rate_pct=args.max_drop_pct,
                max_skew_p95_ms=args.max_skew_p95_ms,
                min_compliance_pct=args.min_compliance_pct,
            )
            strict_fail = bool(args.strict and report.status == "WARN")
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    output = json.dumps(report.to_dict(), indent=2, ensure_ascii=False) if args.format == "json" else report.to_text()
    _emit(output, getattr(args, "out", None))

    if report.status == "REJECT" or strict_fail:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
