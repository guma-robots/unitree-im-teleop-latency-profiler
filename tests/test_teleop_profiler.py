import json
from pathlib import Path
import tempfile
import unittest

from unitree_teleop_profiler import (
    build_demo_jsonl,
    cli_main,
    profile_teleop_csv_text,
    profile_teleop_jsonl_text,
)


def _make_jsonl(rows: list[dict]) -> str:
    return "\n".join(json.dumps(r) for r in rows) + "\n"


class TestTeleopProfiler(unittest.TestCase):
    def test_01_demo_jsonl_passes_50hz(self) -> None:
        report = profile_teleop_jsonl_text(build_demo_jsonl(), source_name="demo")
        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.sample_count, 10)
        self.assertEqual(report.dropped_frames, 0)
        self.assertAlmostEqual(report.observed_hz, 50.0, places=2)
        self.assertAlmostEqual(report.rate_compliance_pct, 100.0, places=2)

    def test_02_seconds_csv_input_supported(self) -> None:
        csv_text = "seq,t_capture_s,t_vision_s,t_actuate_s\n"
        for i in range(6):
            t = 10.0 + i * 0.02
            csv_text += f"{i+1},{t:.4f},{t+0.004:.4f},{t+0.011:.4f}\n"
        report = profile_teleop_csv_text(csv_text, source_name="sec.csv")
        self.assertEqual(report.status, "PASS")
        self.assertAlmostEqual(report.e2e_latency_p50_ms, 11.0, places=2)
        self.assertAlmostEqual(report.vision_action_skew_p95_ms, 7.0, places=2)

    def test_03_high_p99_latency_rejected(self) -> None:
        rows = [
            {"seq": i + 1, "t_capture_ms": i * 20.0, "t_actuate_ms": i * 20.0 + (75.0 if i == 9 else 12.0)}
            for i in range(10)
        ]
        report = profile_teleop_jsonl_text(_make_jsonl(rows))
        self.assertEqual(report.status, "REJECT")
        self.assertGreater(report.e2e_latency_p99_ms, 50.0)
        self.assertTrue(any("E2E latency p99" in r for r in report.reject_reasons))

    def test_04_frame_drop_rate_exceeding_threshold_rejected(self) -> None:
        # seq jumps from 2 to 6 -> 3 dropped frames out of 8 expected (37.5%)
        seqs = [1, 2, 6, 7, 8]
        rows = [{"seq": s, "t_capture_ms": s * 20.0, "t_actuate_ms": s * 20.0 + 10.0} for s in seqs]
        report = profile_teleop_jsonl_text(_make_jsonl(rows))
        self.assertEqual(report.status, "REJECT")
        self.assertEqual(report.dropped_frames, 3)
        self.assertEqual(report.expected_frames, 8)
        self.assertTrue(any("drop rate" in r.lower() for r in report.reject_reasons))

    def test_05_small_drop_rate_triggers_warn_when_within_limit(self) -> None:
        # 1 drop out of 60 frames = 1.667% <= 2.0%, rest strictly 20ms apart
        seqs = [i for i in range(1, 61) if i != 30]
        rows = [{"seq": s, "t_capture_ms": s * 20.0, "t_actuate_ms": s * 20.0 + 10.0} for s in seqs]
        report = profile_teleop_jsonl_text(_make_jsonl(rows))
        self.assertEqual(report.status, "WARN")
        self.assertEqual(report.dropped_frames, 1)

    def test_06_vision_action_skew_rejected(self) -> None:
        rows = [
            {
                "seq": i + 1,
                "t_capture_ms": i * 20.0,
                "t_vision_ms": i * 20.0 - 25.0,
                "t_action_ms": i * 20.0 + 8.0,
                "t_actuate_ms": i * 20.0 + 12.0,
            }
            for i in range(8)
        ]
        report = profile_teleop_jsonl_text(_make_jsonl(rows))
        self.assertEqual(report.status, "REJECT")
        self.assertGreater(report.vision_action_skew_p95_ms, 20.0)
        self.assertTrue(any("skew" in r.lower() for r in report.reject_reasons))

    def test_07_50hz_period_jitter_rejected(self) -> None:
        # Alternating 6ms and 34ms steps -> outside +-25% of 20ms (15..25ms)
        t = 0.0
        rows = []
        for i in range(8):
            rows.append({"seq": i + 1, "t_capture_ms": t, "t_actuate_ms": t + 8.0})
            t += 6.0 if i % 2 == 0 else 34.0
        report = profile_teleop_jsonl_text(_make_jsonl(rows))
        self.assertEqual(report.status, "REJECT")
        self.assertLess(report.rate_compliance_pct, 90.0)

    def test_08_negative_latency_fails_closed(self) -> None:
        rows = [
            {"seq": 1, "t_capture_ms": 100.0, "t_actuate_ms": 110.0},
            {"seq": 2, "t_capture_ms": 120.0, "t_actuate_ms": 115.0},
        ]
        with self.assertRaises(ValueError):
            profile_teleop_jsonl_text(_make_jsonl(rows))

    def test_09_nan_timestamp_fails_closed(self) -> None:
        csv_text = "seq,t_capture_ms,t_actuate_ms\n1,100,110\n2,nan,130\n"
        with self.assertRaises(ValueError):
            profile_teleop_csv_text(csv_text)

    def test_10_non_monotonic_capture_or_seq_fails_closed(self) -> None:
        rows = [
            {"seq": 1, "t_capture_ms": 100.0, "t_actuate_ms": 110.0},
            {"seq": 2, "t_capture_ms": 95.0, "t_actuate_ms": 115.0},
        ]
        with self.assertRaises(ValueError):
            profile_teleop_jsonl_text(_make_jsonl(rows))

        rows_seq = [
            {"seq": 5, "t_capture_ms": 100.0, "t_actuate_ms": 110.0},
            {"seq": 5, "t_capture_ms": 120.0, "t_actuate_ms": 130.0},
        ]
        with self.assertRaises(ValueError):
            profile_teleop_jsonl_text(_make_jsonl(rows_seq))

    def test_11_interval_drop_detection_without_seq(self) -> None:
        rows = [
            {"t_capture_ms": 0.0, "t_actuate_ms": 10.0},
            {"t_capture_ms": 20.0, "t_actuate_ms": 30.0},
            {"t_capture_ms": 80.0, "t_actuate_ms": 90.0},  # 60ms = 2 dropped frames
            {"t_capture_ms": 100.0, "t_actuate_ms": 110.0},
        ]
        report = profile_teleop_jsonl_text(_make_jsonl(rows))
        self.assertEqual(report.dropped_frames, 2)
        self.assertEqual(report.status, "REJECT")

    def test_12_cli_demo_profile_strict_and_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "warn_teleop.jsonl"
            out_json = Path(tmp) / "report.json"
            seqs = [i for i in range(1, 61) if i != 20]
            p.write_text(
                _make_jsonl([{"seq": s, "t_capture_ms": s * 20.0, "t_actuate_ms": s * 20.0 + 10.0} for s in seqs]),
                encoding="utf-8",
            )
            self.assertEqual(cli_main(["demo"]), 0)
            self.assertEqual(cli_main(["profile", "--input", str(p), "--format", "json", "--out", str(out_json)]), 0)
            payload = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(payload["status"], "WARN")
            self.assertEqual(payload["dropped_frames"], 1)
            self.assertEqual(cli_main(["profile", "--input", str(p), "--strict"]), 1)


if __name__ == "__main__":
    unittest.main()
