"""Zero-dependency teleop end-to-end latency, drop-rate, vision-action skew & Hz profiler."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass, field
import io
import json
import math
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence


@dataclass
class TeleopLatencyReport:
    source_name: str
    sample_count: int
    expected_frames: int
    dropped_frames: int
    drop_rate_pct: float
    target_hz: float
    observed_hz: float
    rate_compliance_pct: float
    e2e_latency_p50_ms: float
    e2e_latency_p95_ms: float
    e2e_latency_p99_ms: float
    e2e_latency_max_ms: float
    vision_action_skew_p95_ms: float
    vision_action_skew_max_ms: float
    status: str  # PASS | WARN | REJECT
    warnings: List[str] = field(default_factory=list)
    reject_reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_text(self) -> str:
        lines = [
            f"Unitree Teleop Latency Profile [{self.status}]",
            f"  Source / Samples : {self.source_name} | samples={self.sample_count} (expected={self.expected_frames}, drops={self.dropped_frames}, {self.drop_rate_pct:.2f}%)",
            f"  Control Rate     : observed={self.observed_hz:.2f} Hz vs target={self.target_hz:.2f} Hz | 50Hz/target pass={self.rate_compliance_pct:.2f}%",
            f"  E2E Latency (ms) : p50={self.e2e_latency_p50_ms:.2f} | p95={self.e2e_latency_p95_ms:.2f} | p99={self.e2e_latency_p99_ms:.2f} | max={self.e2e_latency_max_ms:.2f}",
            f"  Vision-Act Skew  : p95={self.vision_action_skew_p95_ms:.2f} ms | max={self.vision_action_skew_max_ms:.2f} ms",
        ]
        for w in self.warnings:
            lines.append(f"  [WARN]   {w}")
        for r in self.reject_reasons:
            lines.append(f"  [REJECT] {r}")
        return "\n".join(lines)


def _percentile(sorted_vals: Sequence[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    rank = (pct / 100.0) * (len(sorted_vals) - 1)
    lo = int(math.floor(rank))
    hi = int(math.ceil(rank))
    if lo == hi:
        return sorted_vals[lo]
    frac = rank - lo
    return sorted_vals[lo] + frac * (sorted_vals[hi] - sorted_vals[lo])


def _extract_ms(row: Dict[str, Any], ms_key: str, s_key: str, row_idx: int, required: bool = True) -> Optional[float]:
    raw_val: Any = None
    scale = 1.0
    if ms_key in row and str(row[ms_key]).strip() != "":
        raw_val = row[ms_key]
        scale = 1.0
    elif s_key in row and str(row[s_key]).strip() != "":
        raw_val = row[s_key]
        scale = 1000.0
    elif not required:
        return None
    else:
        raise ValueError(f"Row {row_idx}: missing required timestamp '{ms_key}' or '{s_key}'.")

    try:
        val = float(raw_val) * scale
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Row {row_idx}: invalid numeric timestamp '{raw_val}'.") from exc
    if not math.isfinite(val):
        raise ValueError(f"Row {row_idx}: non-finite NaN/Inf timestamp (fail-closed).")
    return val


def _extract_seq(row: Dict[str, Any], row_idx: int) -> Optional[int]:
    if "seq" not in row or str(row["seq"]).strip() == "":
        return None
    try:
        raw_f = float(row["seq"])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Row {row_idx}: invalid seq '{row['seq']}'.") from exc
    if not math.isfinite(raw_f) or not raw_f.is_integer():
        raise ValueError(f"Row {row_idx}: seq '{row['seq']}' must be a finite integer.")
    return int(raw_f)


def profile_teleop_rows(
    rows: Iterable[Dict[str, Any]],
    *,
    source_name: str = "stream",
    target_hz: float = 50.0,
    max_p99_ms: float = 50.0,
    warn_p95_ms: float = 30.0,
    max_drop_rate_pct: float = 2.0,
    max_skew_p95_ms: float = 20.0,
    min_compliance_pct: float = 90.0,
) -> TeleopLatencyReport:
    if not math.isfinite(target_hz) or target_hz <= 0.0:
        raise ValueError(f"target_hz must be finite and > 0, got {target_hz}.")

    target_period_ms = 1000.0 / target_hz
    parsed_captures: List[float] = []
    latencies_ms: List[float] = []
    skews_ms: List[float] = []
    seqs: List[int] = []
    warnings: List[str] = []
    rejects: List[str] = []

    prev_capture: Optional[float] = None
    prev_seq: Optional[int] = None
    seq_mode: Optional[bool] = None

    for idx, row in enumerate(rows, start=1):
        t_cap = _extract_ms(row, "t_capture_ms", "t_capture_s", idx, required=True)
        t_act = _extract_ms(row, "t_actuate_ms", "t_actuate_s", idx, required=True)
        t_vis = _extract_ms(row, "t_vision_ms", "t_vision_s", idx, required=False)
        t_action = _extract_ms(row, "t_action_ms", "t_action_s", idx, required=False)
        seq = _extract_seq(row, idx)

        assert t_cap is not None and t_act is not None
        if t_act < t_cap:
            raise ValueError(f"Row {idx}: negative latency t_actuate ({t_act:.3f} ms) < t_capture ({t_cap:.3f} ms).")
        if prev_capture is not None and t_cap <= prev_capture:
            raise ValueError(f"Row {idx}: non-monotonic capture timestamp {t_cap:.3f} <= {prev_capture:.3f} ms.")

        has_seq = seq is not None
        if seq_mode is None:
            seq_mode = has_seq
        elif seq_mode != has_seq:
            raise ValueError(f"Row {idx}: inconsistent presence of 'seq' column across rows.")

        if seq is not None:
            if prev_seq is not None and seq <= prev_seq:
                raise ValueError(f"Row {idx}: non-increasing seq {seq} <= {prev_seq}.")
            seqs.append(seq)
            prev_seq = seq

        parsed_captures.append(t_cap)
        latencies_ms.append(t_act - t_cap)

        if t_vis is not None:
            act_ref = t_action if t_action is not None else t_act
            skews_ms.append(abs(act_ref - t_vis))

        prev_capture = t_cap

    n = len(parsed_captures)
    if n < 2:
        raise ValueError(f"Need at least 2 teleop samples to compute rate/jitter, got {n}.")

    dts = [parsed_captures[i] - parsed_captures[i - 1] for i in range(1, n)]
    span_ms = parsed_captures[-1] - parsed_captures[0]
    observed_hz = ((n - 1) * 1000.0 / span_ms) if span_ms > 0.0 else 0.0

    # Rate compliance: inter-frame intervals within +-25% of target period
    lo_dt = 0.75 * target_period_ms
    hi_dt = 1.25 * target_period_ms
    in_band = sum(1 for dt in dts if lo_dt <= dt <= hi_dt)
    compliance_pct = 100.0 * in_band / len(dts)

    if seqs:
        seq_expected = (seqs[-1] - seqs[0]) + 1
        seq_drops = max(0, seq_expected - n)
        expected_frames = seq_expected
        dropped_frames = seq_drops
    else:
        interval_drops = sum(max(0, int(round(dt / target_period_ms)) - 1) for dt in dts if dt > 1.5 * target_period_ms)
        expected_frames = n + interval_drops
        dropped_frames = interval_drops

    drop_rate_pct = (100.0 * dropped_frames / expected_frames) if expected_frames > 0 else 0.0

    lat_sorted = sorted(latencies_ms)
    p50 = _percentile(lat_sorted, 50.0)
    p95 = _percentile(lat_sorted, 95.0)
    p99 = _percentile(lat_sorted, 99.0)
    lat_max = lat_sorted[-1]

    skew_sorted = sorted(skews_ms)
    skew_p95 = _percentile(skew_sorted, 95.0) if skew_sorted else 0.0
    skew_max = skew_sorted[-1] if skew_sorted else 0.0

    if p99 > max_p99_ms:
        rejects.append(f"E2E latency p99 {p99:.2f} ms > {max_p99_ms:.2f} ms limit.")
    elif p95 > warn_p95_ms:
        warnings.append(f"E2E latency p95 {p95:.2f} ms exceeds {warn_p95_ms:.2f} ms target.")

    if drop_rate_pct > max_drop_rate_pct:
        rejects.append(f"Frame drop rate {drop_rate_pct:.2f}% ({dropped_frames}/{expected_frames}) > {max_drop_rate_pct:.2f}% limit.")
    elif dropped_frames > 0:
        warnings.append(f"Detected {dropped_frames} dropped frame(s) ({drop_rate_pct:.2f}%).")

    if skew_sorted and skew_p95 > max_skew_p95_ms:
        rejects.append(f"Vision-action sync skew p95 {skew_p95:.2f} ms > {max_skew_p95_ms:.2f} ms limit.")

    if compliance_pct < min_compliance_pct:
        rejects.append(f"Target {target_hz:.1f} Hz period compliance {compliance_pct:.2f}% < {min_compliance_pct:.2f}% limit.")
    elif compliance_pct < 98.0:
        warnings.append(f"Target {target_hz:.1f} Hz period compliance {compliance_pct:.2f}% < 98.0%.")

    status = "REJECT" if rejects else ("WARN" if warnings else "PASS")
    return TeleopLatencyReport(
        source_name=source_name,
        sample_count=n,
        expected_frames=expected_frames,
        dropped_frames=dropped_frames,
        drop_rate_pct=round(drop_rate_pct, 3),
        target_hz=round(target_hz, 2),
        observed_hz=round(observed_hz, 3),
        rate_compliance_pct=round(compliance_pct, 3),
        e2e_latency_p50_ms=round(p50, 3),
        e2e_latency_p95_ms=round(p95, 3),
        e2e_latency_p99_ms=round(p99, 3),
        e2e_latency_max_ms=round(lat_max, 3),
        vision_action_skew_p95_ms=round(skew_p95, 3),
        vision_action_skew_max_ms=round(skew_max, 3),
        status=status,
        warnings=warnings,
        reject_reasons=rejects,
    )


def profile_teleop_jsonl_text(text: str, **kwargs: Any) -> TeleopLatencyReport:
    rows: List[Dict[str, Any]] = []
    for line_no, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Line {line_no}: malformed JSONL ({exc}).") from exc
        if not isinstance(obj, dict):
            raise ValueError(f"Line {line_no}: JSONL entry must be a JSON object.")
        rows.append(obj)
    return profile_teleop_rows(rows, **kwargs)


def profile_teleop_csv_text(text: str, **kwargs: Any) -> TeleopLatencyReport:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("Empty CSV header.")
    rows = [dict(r) for r in reader if any(str(v or "").strip() != "" for v in r.values())]
    return profile_teleop_rows(rows, **kwargs)


def profile_teleop_file(path: str | Path, **kwargs: Any) -> TeleopLatencyReport:
    p = Path(path)
    content = p.read_text(encoding="utf-8")
    kwargs.setdefault("source_name", p.name)
    if p.suffix.lower() == ".csv":
        return profile_teleop_csv_text(content, **kwargs)
    return profile_teleop_jsonl_text(content, **kwargs)


def build_demo_jsonl() -> str:
    """Return a clean 10-frame 50 Hz Unitree G1 teleop JSONL sample."""
    lines: List[str] = []
    for i in range(10):
        t_cap = 1000.0 + i * 20.0
        t_vis = t_cap + 4.5
        t_act = t_cap + 9.0 + (i % 3) * 1.2
        lines.append(
            json.dumps(
                {
                    "seq": i + 1,
                    "t_capture_ms": t_cap,
                    "t_vision_ms": t_vis,
                    "t_actuate_ms": t_act,
                }
            )
        )
    return "\n".join(lines) + "\n"
