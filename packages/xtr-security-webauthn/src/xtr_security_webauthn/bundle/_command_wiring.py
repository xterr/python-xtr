"""Registering the console commands, only with the console bundle active.

A command is registered by the console bundle, not by this one: scanning a
command's module has the console read the marker :func:`~xtr_console.as_command`
left on its class and turn the class into a service. The commands need the
console package, which that bundle brings, so nothing here imports them
otherwise.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceConfigurator

__all__ = ["register_commands"]

_COMMANDS: Final = "xtr_security_webauthn.command"
"""The package every command of this one is declared in."""

_MODULES: Final = (
    "list_credentials_command",
    "remove_credential_command",
    "webauthn_disable_command",
)


def register_commands(services: ServiceConfigurator) -> None:
    """Scan every command module, for the console to register what it declares."""
    services.load(*(f"{_COMMANDS}.{module}" for module in _MODULES))
