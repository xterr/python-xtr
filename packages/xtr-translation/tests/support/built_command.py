"""A command built beforehand, as a container builds it, run through the console's tester."""

from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, cast, final, override

from xtr_console import Application, CommandInvokerInterface, CommandTester

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_console.command import CommandArguments, CommandDescriptor, CommandSignature

__all__ = ["command_tester"]


@final
class _BuiltBeforehand(CommandInvokerInterface):
    """Runs the command instance a test built with what a container would have handed it."""

    __slots__ = ("_command",)

    def __init__(self, command: object) -> None:
        self._command = command

    @override
    async def invoke(
        self,
        command: CommandDescriptor,
        signature: CommandSignature,
        arguments: CommandArguments,
    ) -> object:
        del command, signature
        # The arguments come parsed off the command line, typed only as objects.
        call = cast("Callable[..., object]", self._command)
        result = call(*arguments.args, **arguments.kwargs)
        return await result if inspect.isawaitable(result) else result


def command_tester(command: object, name: str) -> CommandTester:
    """Return a tester running ``command`` under ``name``, wide enough to truncate no column."""
    application = Application(catch_exceptions=False)
    application.use_invoker(_BuiltBeforehand(command))
    return CommandTester(application, name, width=200)
