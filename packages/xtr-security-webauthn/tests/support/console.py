"""Running this package's commands the way a shell runs them.

Nothing here is a double: a kernel builds the container with the passkey bundle
and the console's, the console bundle assembles the application out of it, and
the tester drives one command through the very invoker an entry point would.
The fixture keeps passkeys in this process, so a test seeds the container's own
stores and reads them back.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from xtr_console import Application
from xtr_console.bundle import ConsoleBundle
from xtr_dependency_injection import Kernel

from tests.support.served_passkeys import PASSKEY_APP
from xtr_security_webauthn.bundle import WebauthnBundle

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Mapping

    from xtr_dependency_injection.bundle.bundle import AnyBundle
    from xtr_service_contracts import ContainerInterface

__all__ = ["console_kernel", "running"]


def console_kernel() -> Kernel:
    """Return a kernel of the passkey application, the console listed."""
    bundles: dict[type[AnyBundle], Mapping[str, bool]] = {
        WebauthnBundle: {"all": True},
        ConsoleBundle: {"all": True},
    }
    return Kernel(PASSKEY_APP, env="test", debug=True, bundles=bundles)


@asynccontextmanager
async def running(kernel: Kernel) -> AsyncGenerator[tuple[Application, ContainerInterface]]:
    """Boot ``kernel`` and yield its console application and its container."""
    async with await kernel.boot() as booted:
        yield await booted.container.get(Application), booted.container
