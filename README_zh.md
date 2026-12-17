# 宇树遥操作端到端延迟与视动同步剖析工具 (`unitree-im-teleop-latency-profiler`)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0_(stdlib_only)-teal.svg)](pyproject.toml)
[![Unit Tests](https://img.shields.io/badge/Unit_Tests-12%2F12_Passing-brightgreen.svg)](tests/test_teleop_profiler.py)

**[English README](README.md) · [中英双语延迟闸门规范](docs/TELEOP_LATENCY_GATES_ZH_EN.md) · [在线项目页](https://guma-robots.github.io/unitree-im-teleop-latency-profiler/)**

零第三方依赖的纯 Python 命令行工具，面向宇树 `G1 / R1 / Go2` 遥操采集与具身数采工程师。直接读取离线 `JSONL` 或 `CSV` 遥操时间戳日志，在进入 VLA / 模仿学习训练前精准计算端到端 `p50 / p95 / p99 / max` 延迟、丢帧率、视觉与动作同步偏移以及 `50 Hz` 控制周期达标率。

## 默认 50 Hz 遥操质检闸门

| 检查指标 | 默认通过阈值 | 告警或拦截动作 |
|---|---|---|
| 端到端延迟（`t_actuate - t_capture`） | `p99 <= 50.0 ms` 且 `p95 <= 30.0 ms` | `p99 > 50 ms` 直接 `REJECT`（退出码 `1`）；`p95 > 30 ms` 触发 `WARN` |
| 帧丢失率（`seq` 跳号或间隔 `> 1.5x` 周期） | `<= 2.0%` | 超过 `2.0%` 直接 `REJECT`；存在单帧丢失触发 `WARN` |
| 视动同步偏移（`\|t_action - t_vision\|`） | `p95 <= 20.0 ms` | `p95 > 20 ms` 直接 `REJECT` |
| 控制周期稳定率（`20 ms ±25%` 窗口内） | `>= 90.0%`（`< 98.0%` 告警） | 低于 `90.0%` 直接 `REJECT` |
| 时间戳完整性（Fail-Closed） | 严格单调递增、非负延迟、无 `NaN/Inf` | 发现时间倒流、负延迟或非法数值立即报错退出（退出码 `2`） |

## 快速上手

只需 Python 3.9+ 标准库即可直接运行：

```bash
git clone https://github.com/guma-robots/unitree-im-teleop-latency-profiler.git
cd unitree-im-teleop-latency-profiler
PYTHONPATH=src python -m unitree_teleop_profiler.cli demo
```

分别实测仓库自带的 `50 Hz` 达标 JSONL 样本与高抖动高丢帧 CSV 样本：

```bash
PYTHONPATH=src python -m unitree_teleop_profiler.cli profile --input examples/healthy_g1_teleop_50hz.jsonl
PYTHONPATH=src python -m unitree_teleop_profiler.cli profile --input examples/jitter_drop_skew_reject.csv --format json
```

运行 12 项单元测试：

```bash
PYTHONPATH=src python -B -m unittest discover -s tests -v
```

## 工程平台与二手机型核验入口

本仓库全部代码均为 MIT 开源离线遥操剖析工具。如需体验数采质检台、运动预览或评估二手机型，可访问以下官方公开站点：

| 平台入口 | 用途说明 | 链接 |
|---|---|---|
| DAQ Center 免登录演示 | 遥操与数采回合质检在线工作台 | [www.lllrobots.com/daq-demo/](https://www.lllrobots.com/daq-demo/) |
| Robots Studio 免登录演示 | 宇树整机与场景配置预览 | [www.lllrobots.com/studio-demo/](https://www.lllrobots.com/studio-demo/) |
| Motion Studio 免登录演示 | 动作编排与轨迹预览 | [www.lllrobots.com/motion-demo/](https://www.lllrobots.com/motion-demo/) |
| 鼓马机器人出海站 | Unitree G1 / R1 / Go2 / B2 / H2 整机出口与集采 | [goomrobot.com](https://goomrobot.com/) |
| 机复宝（广州夏蛙科技） | 48 项二手具身验机与 212 款实时行情 | [robsbao.com](https://robsbao.com/) |
| Hugging Face 基准数据集 | 公开 Unitree Sim2Real 预检数据集卡 | [zbr/unitree-sim2real-preflight-bench](https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench) |

## 联系与维护团队

由上海鼓马机器人有限公司 / 广州夏蛙科技有限公司工程团队维护：
1. 官方邮箱：`hi@lllrobots.com` · `hello@info.robotandpet.com`
2. 咨询热线：`400-160-6010`（鼓马机器人） · `400-110-1606`（机复宝） · WhatsApp `+86 199 0379 9558`
3. 安全问题反馈：见 [SECURITY.md](SECURITY.md)
