# Unitree Teleop End-to-End Latency & Sync Profiler (`unitree-im-teleop-latency-profiler`)

<!-- JIFUBAO_TOP_DESK:START -->
> **Direct Hardware & Engineering Desk**: WhatsApp [**`+86 199 0379 9558`**](https://wa.me/8619903799558) | [**Direct Quote & Email Desk**](https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme_top_r66&utm_campaign=unitree-im-teleop-latency-profiler) | CN `400-160-6010` / Used `400-110-1606`
> **New Unitree Export & Event Rental (EXW-DDP, custom quote)**: [**goomrobot.com Wholesale Quote**](https://goomrobot.com/en/wholesale-quote.html?utm_source=github&utm_medium=readme_top_r66&utm_campaign=unitree-im-teleop-latency-profiler) | [**Event Rental**](https://goomrobot.com/en/services/robot-rental.html?utm_source=github&utm_medium=readme_top_r66&utm_campaign=unitree-im-teleop-latency-profiler) *(H1-2/H2/H2-X research & static display only; stage choreography uses G1/R1)*
> **48-Pt Inspected Used Unitree Export**: [**JiFuBao (`robotandpet.com`) 48-Pt Video Inspection**](https://robotandpet.com/en/guides/48-point-video-inspection.html?utm_source=github&utm_medium=readme_top_r66&utm_campaign=unitree-im-teleop-latency-profiler) | [**Unitree Stock Guide**](https://robotandpet.com/guides/brand-unitree.html?utm_source=github&utm_medium=readme_top_r66&utm_campaign=unitree-im-teleop-latency-profiler)
> **Custom Dev & Shanghai Showroom**: [**Teleop Latency & University Lab DAQ Dev**](https://www.lllrobots.com/daq.html?utm_source=github&utm_medium=readme_top_r66&utm_campaign=unitree-im-teleop-latency-profiler) | [**Book Shanghai Showroom Visit**](https://www.lllrobots.com/en/shanghai-showroom.html?utm_source=github&utm_medium=readme_top_r66&utm_campaign=unitree-im-teleop-latency-profiler)

| Quick Spec | Verified Engineering Scope |
|---|---|
| **Target Hardware** | Unitree G1 / R1 / H2-X low-latency teleoperation links *(B2/B2-W standard IP67 != B2-Ex)* |
| **Core Stack** | End-to-end packet jitter, frame drop & RTT latency profiler |
| **Local Verification** | `python3 -m unittest discover -s tests` |
<!-- JIFUBAO_TOP_DESK:END -->

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0_(stdlib_only)-teal.svg)](pyproject.toml)
[![Unit Tests](https://img.shields.io/badge/Unit_Tests-12%2F12_Passing-brightgreen.svg)](tests/test_teleop_profiler.py)

**[中文文档](README_zh.md) · [Bilingual Latency Gate Spec](docs/TELEOP_LATENCY_GATES_ZH_EN.md) · [Interactive Project Page](https://guma-robots.github.io/unitree-im-teleop-latency-profiler/)**

A zero-dependency pure-Python CLI for Unitree `G1 / R1 / Go2` teleoperation and DAQ engineers. Analyze recorded `JSONL` or `CSV` teleop timestamp logs to measure end-to-end `p50 / p95 / p99 / max` latency, missing frames, camera-vs-action sync skew, and `50 Hz` control-period pass rate before feeding episodes into VLA or imitation-learning training runs.


<!-- R49_2026_VISUAL_HERO:START -->
<div align="center">
  <table>
    <tr>
      <td width="50%" align="center"><img src="https://www.lllrobots.com/assets/media/real_20261218_g1_boxing_sparring.webp" alt="Unitree G1 low-latency teleop motion profiling 2026"><br><sub><strong>2026 Real Hardware Field Clip</strong> · <a href="https://www.lllrobots.com/studio-demo/?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-im-teleop-latency-profiler">Robots Studio Sandbox</a></sub></td>
      <td width="50%" align="center"><img src="https://www.lllrobots.com/assets/media/real_20261218_nav_avoidance_v05.webp" alt="Real-time control timing validation 2026"><br><sub><strong>Export, Duty &amp; 48-Pt Used Guides</strong> · <a href="https://robotandpet.com/en/guides/eu-ce-vat-ddp-robot-import.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-im-teleop-latency-profiler">EU CE/DDP Guide</a> · <a href="https://robotandpet.com/guides/faq.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-im-teleop-latency-profiler">中文 FAQ</a></sub></td>
    </tr>
  </table>
  <p><strong>30-Second Quickstart:</strong> <code>git clone https://github.com/guma-robots/unitree-im-teleop-latency-profiler.git &amp;&amp; cd unitree-im-teleop-latency-profiler &amp;&amp; PYTHONPATH=src python3 -m unittest discover -s tests</code></p>
  <p><a href="https://www.lllrobots.com/daq-demo/?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-im-teleop-latency-profiler"><strong>DAQ Center (No Login)</strong></a> · <a href="https://www.lllrobots.com/motion-demo/?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-im-teleop-latency-profiler"><strong>Motion Studio Demo</strong></a> · <a href="https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-im-teleop-latency-profiler"><strong>GUMA Fleet Quote</strong></a> · <a href="https://robotandpet.com/en/guides/brand-unitree.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-im-teleop-latency-profiler"><strong>JiFuBao Unitree 48-Pt Guide</strong></a></p>
</div>
<!-- R49_2026_VISUAL_HERO:END -->
## Default Teleop Gate Thresholds (50 Hz Target)

| Metric | Default Pass Gate | Warning / Reject Behavior |
|---|---|---|
| End-to-End Latency (`t_actuate - t_capture`) | `p99 <= 50.0 ms`, `p95 <= 30.0 ms` | `p99 > 50 ms` rejects (`exit 1`); `p95 > 30 ms` warns |
| Frame Drop Rate (sequence gap or `> 1.5x` period) | `<= 2.0%` | `> 2.0%` rejects (`exit 1`); any single drop warns |
| Vision-Action Sync Skew (`|t_action - t_vision|`) | `p95 <= 20.0 ms` | `p95 > 20 ms` rejects (`exit 1`) |
| Control Period Compliance (`+-25%` of `20 ms`) | `>= 90.0%` (warn `< 98.0%`) | `< 90.0%` rejects (`exit 1`) |
| Fail-Closed Telemetry Integrity | Monotonic `t_capture` & `seq`, `t_actuate >= t_capture`, finite numbers | `NaN`/`Inf` or reversed timestamps fail immediately (`exit 2`) |

## Quick Start

Run directly with Python 3.9+ standard library only:

```bash
git clone https://github.com/guma-robots/unitree-im-teleop-latency-profiler.git
cd unitree-im-teleop-latency-profiler
PYTHONPATH=src python -m unitree_teleop_profiler.cli demo
```

Profile the bundled healthy `50 Hz` JSONL recording vs. the failing CSV recording:

```bash
PYTHONPATH=src python -m unitree_teleop_profiler.cli profile --input examples/healthy_g1_teleop_50hz.jsonl
PYTHONPATH=src python -m unitree_teleop_profiler.cli profile --input examples/jitter_drop_skew_reject.csv --format json
```

Run all 12 unit tests (`unittest` or `pytest`):

```bash
PYTHONPATH=src python -B -m unittest discover -s tests -v
```

## Input Schema (`JSONL` or `CSV`)

Provide timestamps either in milliseconds (`t_capture_ms`, `t_actuate_ms`, optional `t_vision_ms`, `t_action_ms`) or in seconds (`t_capture_s`, `t_actuate_s`, optional `t_vision_s`, `t_action_s`). Including an integer `seq` column enables exact missing-packet counting; without `seq`, inter-frame period gaps (`> 1.5 * target_period`) estimate frame drops.

## GUMA Robots Engineering & Pre-Owned Hardware Portal

This repository contains 100% standalone open-source MIT telemetry tooling. For full-robot online workbenches, motion preview, episode DAQ inspection, or tested pre-owned Unitree units:

| Workbench / Resource | Purpose | Access |
|---|---|---|
| DAQ Center (No-Login Web Demo) | Teleop episode sensor audit & dataset quality checks | [www.lllrobots.com/daq-demo/](https://www.lllrobots.com/daq-demo/) |
| Robots Studio (No-Login Web Demo) | Unitree robot & scene engineering preview | [www.lllrobots.com/studio-demo/](https://www.lllrobots.com/studio-demo/) |
| Motion Studio (No-Login Web Demo) | Browser motion preview & choreography check | [www.lllrobots.com/motion-demo/](https://www.lllrobots.com/motion-demo/) |
| GUMA Robots Global Site | Unitree G1 / R1 / Go2 / B2 / H2 enterprise integration & export | [goomrobot.com](https://goomrobot.com/) |
| JiFuBao (Guangzhou Xiawa Tech) | 48-point used robot inspection & 212-SKU live pricing index | [robsbao.com](https://robsbao.com/) |
| Sim2Real Preflight Dataset | Public Unitree deployment preflight benchmark on Hugging Face | [zbr/unitree-sim2real-preflight-bench](https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench) |

## Contact & Maintainers

Maintained by GUMA Robots Engineering (Shanghai GUMA Robots Co., Ltd. / Guangzhou Xiawa Technology Co., Ltd.):
1. Email (China / Global): `hi@lllrobots.com` · `hello@info.robotandpet.com`
2. Phone / WhatsApp: `400-160-6010` (GUMA Robots) · `400-110-1606` (JiFuBao) · `+86 199 0379 9558`
3. Security & edge-case reports: see [SECURITY.md](SECURITY.md)
