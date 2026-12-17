# Teleop Latency & Sync Gate Specification (ZH / EN)

Offline telemetry rules enforced by `unitree-im-teleop-latency-profiler` (`v1.0.0`).

## 1. End-to-End Latency & Rate Compliance / 端到端延迟与控制周期达标

1. Latency per frame is computed as `t_actuate_ms - t_capture_ms` (`t_actuate >= t_capture` enforced fail-closed).
2. `p50`, `p95`, `p99`, and `max` percentiles use linear interpolation over sorted samples.
3. For target loop rate `target_hz` (`50 Hz` -> `T = 20.0 ms`), an inter-frame interval `dt` passes if `0.75 * T <= dt <= 1.25 * T`.

## 2. Frame Drops & Vision-Action Skew / 丢帧统计与视动同步偏移

1. When integer `seq` is present on every row, `expected_frames = (seq[-1] - seq[0]) + 1` and `dropped_frames = expected_frames - sample_count`.
2. Without `seq`, any interval `dt > 1.5 * T` contributes `round(dt / T) - 1` estimated dropped frames.
3. When `t_vision_ms` (or `t_vision_s`) is provided, sync skew per sample is `|t_action_ms - t_vision_ms|` (falling back to `t_actuate_ms` if `t_action_ms` is omitted).

## 3. Fail-Closed Integrity Checks / 故障即拦截规范

1. Reject immediately (`ValueError`, CLI exit `2`) on `NaN`, `Inf`, non-numeric timestamps, negative latency, non-monotonic `t_capture_ms`, non-increasing `seq`, or `< 2` valid rows.
2. Exit `1` on `REJECT` (or on `WARN` when `--strict` is set).
