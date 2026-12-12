"""``webauthn:credentials:remove``: remove one passkey of a user, even their last."""

from __future__ import annotations

from typing import Annotated, final

from xtr_console import Argument, ConsoleStyle, ExitCode, as_command, escape
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.util import decoded_base64url

from xtr_security_webauthn.enrollment.passkey_inventory import (  # noqa: TC001 -- the container hydrates this constructor at runtime
    PasskeyInventory,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501, TC001 -- a module path cannot wrap; the container hydrates this constructor at runtime
    PublicKeyCredentialUserEntityRepositoryInterface,
)

from ._registry import WEBAUTHN_COMMANDS

__all__ = ["RemoveCredentialCommand"]


@as_command("webauthn:credentials:remove", registry=WEBAUTHN_COMMANDS)
@final
class RemoveCredentialCommand:
    """Removes one passkey of a user, as an administrator does.

    The tool for a passkey lost or stolen. It removes through the same
    inventory as the user's own removal — under the user's lock, announced on
    the family's :class:`~xtr_security_http.event.FactorChangedEvent` — but
    keeps no last way in: it removes the user's last passkey too, and warns
    that it did — a user who signs in no other way is then locked out until
    they are given a way back. Every session signed in with the passkey ends at
    its next request.
    """

    __slots__ = ("_passkey_inventory", "_user_entity_repository")

    def __init__(
        self,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        passkey_inventory: PasskeyInventory,
    ) -> None:
        """Find the user through ``user_entity_repository``; remove through the inventory."""
        self._user_entity_repository = user_entity_repository
        self._passkey_inventory = passkey_inventory

    async def __call__(
        self,
        io: ConsoleStyle,
        realm: Annotated[str, Argument(help="The realm the user's passkeys sign in to.")],
        user: Annotated[str, Argument(help="The identifier of the user holding the passkey.")],
        credential_id: Annotated[
            str, Argument(help="The passkey's credential id, base64url, as the listing shows it.")
        ],
    ) -> int:
        """Remove one passkey a user holds in a realm."""
        whose = f'"{escape(user)}" in the realm "{escape(realm)}"'
        if await self._user_entity_repository.find_one_by_user_identifier(realm, user) is None:
            io.error(f"No passkey was ever registered for {whose}.")
            return ExitCode.FAILURE
        raw = decoded_base64url(credential_id)
        removal = (
            None
            if raw is None
            else await self._passkey_inventory.remove(
                realm, InMemoryUser(user), raw, keep_last_way_in=False
            )
        )
        if removal is None or removal.outcome != "removed":
            io.error(f'{whose} holds no passkey "{escape(credential_id)}".')
            return ExitCode.FAILURE
        if removal.last_passkey:
            io.warning(
                f"That was the last passkey {whose} held: unless they sign in some other way, "
                "they can no longer sign in."
            )
        io.success(
            f'The passkey "{escape(credential_id)}" of {whose} is removed; every session it '
            "signed in ends at its next request."
        )

        return ExitCode.SUCCESS
