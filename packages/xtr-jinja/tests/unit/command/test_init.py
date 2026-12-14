from __future__ import annotations

from xtr_jinja import command
from xtr_jinja.command.debug_command import DebugCommand
from xtr_jinja.command.lint_command import LintCommand


def test_every_exported_name_resolves() -> None:
    assert [name for name in command.__all__ if not hasattr(command, name)] == []


def test_it_exports_the_debug_command() -> None:
    assert command.DebugCommand is DebugCommand


def test_it_exports_the_lint_command() -> None:
    assert command.LintCommand is LintCommand
