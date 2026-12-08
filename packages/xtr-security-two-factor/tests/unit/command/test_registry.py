"""The private registry this package's console commands declare into."""

from __future__ import annotations

from xtr_console import CommandsLocator

from xtr_security_two_factor.command._registry import TWO_FACTOR_COMMANDS


def test_the_commands_declare_into_a_registry_of_their_own() -> None:
    assert isinstance(TWO_FACTOR_COMMANDS, CommandsLocator)
