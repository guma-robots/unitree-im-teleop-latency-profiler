"""Public exports for unitree_teleop_profiler."""

from typing import List, Optional

from .profiler import (
    TeleopLatencyReport,
    build_demo_jsonl,
    profile_teleop_csv_text,
    profile_teleop_file,
    profile_teleop_jsonl_text,
)


def cli_main(argv: Optional[List[str]] = None) -> int:
    from .cli import main

    return main(argv)


__all__ = [
    "TeleopLatencyReport",
    "build_demo_jsonl",
    "cli_main",
    "profile_teleop_csv_text",
    "profile_teleop_file",
    "profile_teleop_jsonl_text",
]
__version__ = "1.0.0"
