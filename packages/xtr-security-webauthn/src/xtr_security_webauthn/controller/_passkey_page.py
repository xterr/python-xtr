"""Reading what a passkey page is rendered from, for the request rendering it.

The page itself is the application's: this reads, for the signed-in user of the
request, the list the list route answers — through the same guard, so the page
and the routes never disagree on who may see what.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

from ._passkey_guard import current_credential_of

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_dependency_injection import ServiceLocator
    from xtr_http_message_contracts import ServerRequestInterface

    from xtr_security_webauthn.decorator.passkey_management_context import (
        PasskeyManagementContext,
    )
    from xtr_security_webauthn.enrollment.passkey_inventory import PasskeyInventory

    from ._passkey_guard import PasskeyGuard

__all__ = ["PasskeyPage"]


@final
class PasskeyPage:
    """Reads what a passkey page shows the signed-in user of a request.

    Built per request, as the controllers are.
    """

    __slots__ = ("_guard", "_inventories")

    def __init__(self, guard: PasskeyGuard, inventories: ServiceLocator[PasskeyInventory]) -> None:
        """Read through ``guard``, the passkeys through the service the locator holds.

        Args:
            guard: Checks the request as the routes do.
            inventories: Holds the service listing a user's passkeys.
        """
        self._guard = guard
        self._inventories = inventories

    @override
    def __repr__(self) -> str:
        """Name the type."""
        return f"{type(self).__name__}()"

    async def context_of(
        self, request: ServerRequestInterface, paths: Mapping[str, str | None]
    ) -> PasskeyManagementContext:
        """Return what the page shows the signed-in user of ``request``.

        Args:
            request: The request rendering the page, carrying the state bag
                the firewall parked its session on.
            paths: Where each route is mounted, by its name.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        # Read here, not at import: the marker reading this page imports this
        # module, and the marker's package holds the context.
        from xtr_security_webauthn.decorator.passkey_management_context import (  # noqa: PLC0415 -- see the comment above
            PasskeyManagementContext,
        )

        signed_in = await self._guard.signed_in(request)
        if signed_in is None:
            return PasskeyManagementContext(paths=paths)
        user, token, firewall = signed_in
        inventory = await self._inventories.get(None)
        listing = await inventory.listing(
            firewall.realm, user, current=current_credential_of(token)
        )
        passkeys = cast("list[Mapping[str, object]]", listing["passkeys"])
        signal = cast("Mapping[str, object] | None", listing["signal"])
        return PasskeyManagementContext(passkeys=tuple(passkeys), signal=signal, paths=paths)
