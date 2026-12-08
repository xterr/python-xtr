"""What trusts a browser to skip the second step, tells a trusted one, and forgets them."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface

__all__ = ["TrustedDeviceManagerInterface"]


@runtime_checkable
class TrustedDeviceManagerInterface(Protocol):
    """Trusts the browser a second step was finished on, and tells it apart later.

    Every method weighs the realm the user's second factors are kept under —
    the firewall's, ``default`` unless one names another. What the browser
    is given travels as a cookie staged on the request, written onto whatever
    response is finally sent.
    """

    async def can_set_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
    ) -> bool:
        """Tell whether ``user`` may trust the browser of ``request`` on ``firewall_name``.

        Asynchronous, as every other question to the manager: a manager may
        read a store to answer, and one built only when first asked is built
        here.
        """
        ...

    async def add_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        *,
        realm: str = "default",
    ) -> None:
        """Trust the browser of ``request`` for ``user``, and stage its cookie."""
        ...

    async def is_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        *,
        realm: str = "default",
    ) -> bool:
        """Tell whether the browser of ``request`` is trusted for ``user`` on ``firewall_name``.

        Honouring the browser changes its cookie, so a copy of the one it
        presented is worth nothing afterwards.
        """
        ...

    async def forget(self, device: TrustedDeviceInterface) -> None:
        """Stop trusting ``device``."""
        ...

    async def forget_all(self, user_identifier: str, *, realm: str = "default") -> None:
        """Stop trusting every browser ``user_identifier`` trusted in ``realm``."""
        ...
