from __future__ import annotations

import sys

from xtr_clock import MonotonicClock

from xtr_cli import Scaffolder, ServerProcessChecker, command_support


def test_the_scaffolder_runs_real_processes() -> None:
    assert isinstance(command_support.build_scaffolder(), Scaffolder)


def test_the_default_python_is_the_one_running_the_tool() -> None:
    assert command_support.default_python() == f"3.{sys.version_info.minor}"


def test_the_clock_seam_measures_with_a_monotonic_clock() -> None:
    assert isinstance(command_support.build_clock(), MonotonicClock)


def test_the_process_checker_seam_returns_the_checker() -> None:
    assert isinstance(command_support.build_process_checker(), ServerProcessChecker)
