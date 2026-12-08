"""Reaching the manager of the trusted browsers only when a sign-in needs it.

The manager refuses to be built without the secret its validators are hashed
with — a setting only the application supplies, checked where it is used. What
holds the manager for every request of a firewall, or for every sign-in, takes
it as the manager itself or as an async function building it, called the first
time a browser is weighed: a deployment that left the secret unset still serves
its login page.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .trusted_device_manager_interface import TrustedDeviceManagerInterface

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

__all__ = ["manager_provider"]


def manager_provider(
    given: TrustedDeviceManagerInterface | Callable[[], Awaitable[TrustedDeviceManagerInterface]],
) -> Callable[[], Awaitable[TrustedDeviceManagerInterface]]:
    """Return an async function giving the manager ``given`` is or builds."""
    if isinstance(given, TrustedDeviceManagerInterface):
        manager = given

        async def provide() -> TrustedDeviceManagerInterface:
            return manager

        return provide
    # Anything not a manager is the function building one, as the signature says.
    return given
