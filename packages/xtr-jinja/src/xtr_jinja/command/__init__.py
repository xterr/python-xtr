"""Console commands, loaded by the bundle when a console bundle is active."""

from __future__ import annotations

from .debug_command import DebugCommand
from .lint_command import LintCommand

__all__ = ["DebugCommand", "LintCommand"]
