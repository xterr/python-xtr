"""What a passkey page is rendered from."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["PasskeyManagementContext"]


@final
@dataclass(frozen=True, slots=True)
class PasskeyManagementContext:
    """Everything a page needs to let a signed-in user manage their passkeys.

    The markup and the script are the application's own: this carries the
    user's passkeys as the list route answers them, the data the page hands
    the browser's signal calls, and where each route is mounted — every route
    found by the endpoint it calls, wherever the routes file put it. The route
    rendering the page receives it through
    :class:`~xtr_security_webauthn.decorator.passkey_management.PasskeyManagement`.

    Attributes:
        passkeys: The user's passkeys, as the list route answers each.
        signal: What the browser's signal calls take — the relying party, the
            user's handle and names, every passkey still accepted — or
            ``None`` for a user who never registered one here.
        paths: Where each route is mounted, by its name — ``None`` for one no
            routes file includes.
    """

    passkeys: tuple[Mapping[str, object], ...] = ()
    signal: Mapping[str, object] | None = None
    paths: Mapping[str, str | None] = field(default_factory=dict[str, str | None])
