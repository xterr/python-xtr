"""Registering the console commands, only with the console bundle active.

A command is registered by the console bundle, not by this one: scanning a
command's module has the console read the marker :func:`~xtr_console.as_command`
left on its class and turn the class into a service. The commands need the
console package, which that bundle brings, so nothing here imports them
otherwise. The dev commands, which store passkeys of a virtual authenticator,
are scanned in the ``dev`` environment alone.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["register_commands"]

_COMMANDS: Final = "xtr_security_webauthn.command"
"""The package every command of this one is declared in."""

_MODULES: Final = (
    "list_credentials_command",
    "remove_credential_command",
    "webauthn_disable_command",
)

_DEV_MODULES: Final = (
    "webauthn_dev_register_command",
    "webauthn_dev_assert_command",
)
"""The commands registered in the ``dev`` environment alone."""

_DEV: Final = "dev"


def register_commands(services: ServiceConfigurator, builder: ContainerBuilder) -> None:
    """Scan every command module — the dev ones in ``dev`` alone — for the console to register."""
    modules = _MODULES
    if str(builder.get_parameter("kernel.environment")) == _DEV:
        modules = (*_MODULES, *_DEV_MODULES)
    services.load(*(f"{_COMMANDS}.{module}" for module in modules))
