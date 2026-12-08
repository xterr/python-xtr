"""Reaching the manager of the trusted browsers only when a sign-in needs it.

The manager refuses to be built without the secret its validators are hashed
with — a setting only the application supplies, checked where it is used.
What holds a manager for every request of a firewall, or for every sign-in, is
handed this stand-in instead: it builds the manager the first time one of its
methods is called, so a deployment that left the secret unset still serves its
login page, and only a sign-in weighing a browser meets the error naming the
setting.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .trusted_device_manager_interface import TrustedDeviceManagerInterface

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface

__all__ = ["LazyTrustedDeviceManager", "trusted_device_manager_on_first_use"]


@final
class LazyTrustedDeviceManager(TrustedDeviceManagerInterface):
    """Stands in for the manager a locator holds, building it the first time it is used.

    Every method asks the manager it stands for, built on the first call and
    kept for the next; nothing is built before, so whatever holds this one
    is built, and serves, whether or not the manager could be.
    """

    __slots__ = ("_manager", "_trusted_device_managers")

    def __init__(
        self,
        trusted_device_managers: ServiceLocator[TrustedDeviceManagerInterface],
    ) -> None:
        """Stand in for the manager ``trusted_device_managers`` holds under no qualifier."""
        self._trusted_device_managers = trusted_device_managers
        self._manager: TrustedDeviceManagerInterface | None = None

    @override
    async def can_set_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
    ) -> bool:
        """Ask the manager whether ``user`` may trust the browser of ``request``."""
        manager = await self._manager_built()
        return await manager.can_set_trusted_device(user, request, firewall_name)

    @override
    async def add_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        *,
        realm: str = "default",
    ) -> None:
        """Have the manager trust the browser of ``request`` for ``user``."""
        manager = await self._manager_built()
        await manager.add_trusted_device(user, request, firewall_name, realm=realm)

    @override
    async def is_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        *,
        realm: str = "default",
    ) -> bool:
        """Ask the manager whether the browser of ``request`` is trusted for ``user``."""
        manager = await self._manager_built()
        return await manager.is_trusted_device(user, request, firewall_name, realm=realm)

    @override
    async def forget(self, device: TrustedDeviceInterface) -> None:
        """Have the manager stop trusting ``device``."""
        manager = await self._manager_built()
        await manager.forget(device)

    @override
    async def forget_all(self, user_identifier: str, *, realm: str = "default") -> None:
        """Have the manager stop trusting every browser ``user_identifier`` trusted."""
        manager = await self._manager_built()
        await manager.forget_all(user_identifier, realm=realm)

    @override
    def __repr__(self) -> str:
        """Name the type; the manager it stands for may not even be built."""
        return f"{type(self).__name__}()"

    async def _manager_built(self) -> TrustedDeviceManagerInterface:
        """Return the manager, built the first time it is asked for.

        Registered under no qualifier, which is the key the locator holds it
        under.
        """
        if self._manager is None:
            self._manager = await self._trusted_device_managers.get(None)
        return self._manager


def trusted_device_manager_on_first_use(
    trusted_device_managers: ServiceLocator[TrustedDeviceManagerInterface],
) -> TrustedDeviceManagerInterface:
    """Return the manager ``trusted_device_managers`` holds, built the first time it is used."""
    return LazyTrustedDeviceManager(trusted_device_managers)
