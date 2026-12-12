"""The dev commands run under a console, built with the services a test hands over.

The command classes are built as a container builds them — their constructor
given every service by name — so a test chooses the kernel's environment and
project directory, and hands over stores it reads back or doubles that fail
when touched.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

from xtr_console import Application, CommandInvokerInterface, CommandTester

from xtr_security_webauthn.command import WebauthnDevAssertCommand, WebauthnDevRegisterCommand
from xtr_security_webauthn.command._registry import WEBAUTHN_COMMANDS

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Mapping

    from xtr_console.command import CommandArguments, CommandDescriptor, CommandSignature

__all__ = ["Untouchable", "dev_command_tester"]

_DECLARED = (WebauthnDevRegisterCommand, WebauthnDevAssertCommand)
"""The dev commands, declared into the package's registry by being imported."""


@final
class _BuildingInvoker(CommandInvokerInterface):
    """Builds a command class with the services handed over, by parameter name."""

    def __init__(self, services: Mapping[str, object]) -> None:
        self._services = services

    @override
    async def invoke(
        self,
        command: CommandDescriptor,
        signature: CommandSignature,
        arguments: CommandArguments,
    ) -> object:
        del signature
        command_type = cast("type", command.target)
        # The arguments come parsed off the command line, typed only as objects.
        call = cast("Callable[..., Awaitable[object]]", command_type(**self._services))
        return await call(*arguments.args, **arguments.kwargs)


@final
class Untouchable:
    """A service that fails the test as soon as anything of it is used."""

    def __init__(self, name: str) -> None:
        self._name = name

    def __getattr__(self, attribute: str) -> object:
        message = f"The {self._name} was touched: {attribute}."
        raise AssertionError(message)


def dev_command_tester(command: str, services: Mapping[str, object]) -> CommandTester:
    """Return a tester of ``command``, its class built with ``services``."""
    application = Application("test", commands=WEBAUTHN_COMMANDS, catch_exceptions=False)
    application.use_invoker(_BuildingInvoker(services))
    return CommandTester(application, command, width=400)
