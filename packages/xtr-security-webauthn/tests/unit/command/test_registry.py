"""The private registry this package's console commands declare into."""

from __future__ import annotations

from xtr_console import CommandsLocator

from xtr_security_webauthn.command._registry import WEBAUTHN_COMMANDS


def test_the_commands_declare_into_a_registry_of_their_own() -> None:
    assert isinstance(WEBAUTHN_COMMANDS, CommandsLocator)
