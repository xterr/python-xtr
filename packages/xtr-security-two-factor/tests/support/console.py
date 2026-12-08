"""Running this package's commands the way a shell runs them.

Nothing here is a double: a kernel builds the container with the second step's
bundle and the console's, the console bundle assembles the application out of
it, and the tester drives one command through the very invoker an entry point
would.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Final

from xtr_console import Application
from xtr_console.bundle import ConsoleBundle
from xtr_dependency_injection import Kernel

from xtr_security_two_factor.bundle import TwoFactorBundle

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Mapping

    from xtr_dependency_injection.bundle.bundle import AnyBundle
    from xtr_service_contracts import ContainerInterface

__all__ = ["console_kernel", "running"]

_FIXTURE: Final = "tests.fixtures.console_app"


def console_kernel(env: str = "test") -> Kernel:
    """Return a kernel of the console's deployment, built in ``env``, the console listed."""
    bundles: dict[type[AnyBundle], Mapping[str, bool]] = {
        TwoFactorBundle: {"all": True},
        ConsoleBundle: {"all": True},
    }
    return Kernel(_FIXTURE, env=env, debug=True, bundles=bundles)


@asynccontextmanager
async def running(kernel: Kernel) -> AsyncGenerator[tuple[Application, ContainerInterface]]:
    """Boot ``kernel`` and yield its console application and its container."""
    async with await kernel.boot() as booted:
        yield await booted.container.get(Application), booted.container
